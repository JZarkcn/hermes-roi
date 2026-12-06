"""Tests for share.render (M7 meme-card acceptance).

Covers:
* three-platform size assertions (table + SVG width/height/viewBox + ratio)
* byte-level determinism, incl. a cross-process double-run under a random
  PYTHONHASHSEED (proves no dict-order / hidden-state leaks) — the XHS card
  carries CJK, so this also pins the fusion-pixel glyph table seed-independently
* watermark three elements (user handle, plugin name, author) present in the
  watermark string and rendered into every card; XHS safe-area check
* font coverage: every glyph the watermark AND the ZH tier labels need is real
  (no fallback box); the CJK table is uniform 11x11 (fusion-pixel, OFL-1.1)
* meme-card geometry: the hero recovery number clears the X icon column; hero
  line advance keys off the real cell height (CJK 11, ASCII 5)
* tier identity: every tier maps to a hex + a pictogram that exists in
  gif.ICONS (LV4 -> skull)

Run:  python3 tests/test_share_render.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from share import render  # noqa: E402

SAMPLE_USER = "alice"
MEME_TIER = "LV3"
MEME_RECOVERY = "42.000%"
MEME_ROAST = "// AT THIS RATE. PATIENCE IS THE ONLY ASSET APPRECIATING."
HEADLINE_EN = "STILL A LONG WAY. KEEP GRINDING."
HEADLINE_ZH = "还差得远·再接再厉！"


def card_svg(platform: str) -> str:
    """A realistic meme card for ``platform`` (XHS carries the ZH headline)."""
    headline = HEADLINE_ZH if platform == "xhs" else HEADLINE_EN
    return render.render_card(platform, username=SAMPLE_USER,
                              headline=headline, recovery=MEME_RECOVERY,
                              tier=MEME_TIER, roast=MEME_ROAST, version="0.4")


class PlatformSizes(unittest.TestCase):
    def test_table_exact(self):
        self.assertEqual(render.platform_size("x"), (1200, 675))
        self.assertEqual(render.platform_size("ig"), (1080, 1350))
        self.assertEqual(render.platform_size("xhs"), (1080, 1440))
        self.assertEqual(render.PLATFORM_SIZES["x"]["ratio"], "16:9")
        self.assertEqual(render.PLATFORM_SIZES["ig"]["ratio"], "4:5")
        self.assertEqual(render.PLATFORM_SIZES["xhs"]["ratio"], "3:4")
        # XHS carries the 10% inset contract
        self.assertEqual(render.PLATFORM_SIZES["xhs"]["safe_y"], 144)

    def test_svg_attributes_match_table(self):
        for key in ("x", "ig", "xhs"):
            w, h = render.platform_size(key)
            svg = card_svg(key)
            self.assertIn(f'width="{w}" height="{h}"', svg)
            self.assertIn(f'viewBox="0 0 {w} {h}"', svg)
            # ratio via cross-multiplication, integer-exact
            self.assertEqual(w * int(render.PLATFORM_SIZES[key]["ratio"].split(":")[1]),
                             h * int(render.PLATFORM_SIZES[key]["ratio"].split(":")[0]))


class Determinism(unittest.TestCase):
    def test_same_bytes_within_process(self):
        for key in ("x", "ig", "xhs"):
            a = card_svg(key).encode("utf-8")
            b = card_svg(key).encode("utf-8")
            self.assertEqual(a, b, f"non-deterministic for {key}")
        t1 = render.render_text("Hermes ROI V0.4", 10, 10, scale=3).encode("utf-8")
        t2 = render.render_text("Hermes ROI V0.4", 10, 10, scale=3).encode("utf-8")
        self.assertEqual(t1, t2)
        self.assertNotEqual(t1, b"")

    def test_cross_process_double_run(self):
        # Fresh interpreters get independent randomised hash seeds; byte
        # equality across both runs proves the renderer is seed-independent.
        # The ZH headline pins the fusion-pixel CJK table across processes.
        code = (
            "import sys;sys.path.insert(0,sys.argv[1]);"
            "from share import render;"
            "print(render.render_card('xhs',username='Alice',"
            "headline='还差得远·再接再厉！',recovery='42.000%',"
            "tier='LV3',roast='// AT THIS RATE.',version='0.4'))"
        )
        root = str(Path(__file__).resolve().parents[1])
        outs = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-c", code, root],
                               capture_output=True, text=True, check=True)
            outs.append(r.stdout)
        self.assertEqual(outs[0], outs[1])
        self.assertIn("viewBox", outs[0])


class Watermark(unittest.TestCase):
    def test_three_elements_in_string(self):
        wm = render.watermark_text("alice")
        self.assertIn("@alice", wm)          # 1) user-set handle
        self.assertIn("Hermes ROI", wm)      # 2) plugin name
        self.assertIn("@Jzarkcn", wm)        # 3) author
        self.assertIn("v0.4", wm)
        # username is honoured verbatim (minus a stray leading @), never a
        # conversation handle: strip/normalise only.
        self.assertTrue(render.watermark_text("@Bob").startswith("@Bob "))
        self.assertEqual(render.watermark_text("alice"),
                         render.watermark_text("alice "))

    def test_rendered_into_every_card(self):
        for key in ("x", "ig", "xhs"):
            svg = card_svg(key)
            self.assertIn('<g id="watermark">', svg)
            self.assertEqual(svg.count('<g id="watermark">'), 1)
            m = re.search(r'<g id="watermark"><path d="(M[^"]+)"', svg)
            self.assertIsNotNone(m, f"watermark path missing for {key}")
            # long path => real glyph data, not an empty d
            self.assertGreater(len(m.group(1)), 200)

    def test_xhs_watermark_inside_safe_area(self):
        svg = card_svg("xhs")
        m = re.search(r'<g id="watermark"><path d="M(\d+) (\d+)', svg)
        self.assertIsNotNone(m)
        y = int(m.group(2))
        spec = render.PLATFORM_SIZES["xhs"]
        self.assertGreaterEqual(y, 0)
        # watermark is ASCII at scale 3 -> 5*3 px tall; keep it off the inset
        self.assertLessEqual(y + 5 * 3, spec["height"] - spec["safe_y"] + 14)


class FontCoverage(unittest.TestCase):
    def test_every_watermark_glyph_is_real(self):
        needed = set(render.watermark_text("user42").upper())
        missing = needed - set(render._GLYPHS)
        self.assertEqual(missing, set(), f"would render as fallback: {missing}")

    def test_metrics_and_fallback(self):
        self.assertEqual(render.text_metrics(""), (0, 0))
        w, h = render.text_metrics("AB")
        self.assertEqual((w, h), (11, 5))   # 5 + gap 1 + 5
        # unknown char uses the fallback box (never silently dropped)
        # (M16: 汉 now has a glyph from the packed GB2312 table; Hangul
        # is outside it.)
        self.assertEqual(render.glyph_rows("한"), render._FALLBACK)
        self.assertEqual(len(render.glyph_rows("汉")), 11)
        # lowercase folds to uppercase
        self.assertEqual(render.glyph_rows("a"), render.glyph_rows("A"))
        self.assertNotEqual(render.render_text("a", 0, 0), "")
        self.assertEqual(render.render_text("a", 0, 0), render.render_text("A", 0, 0))

    def test_no_glyph_collisions(self):
        # Two distinct characters must never share a bitmap (E/F, O/0...):
        # pixel-font readability depends on it.
        seen = {}
        for ch, rows in render._GLYPHS.items():
            if rows == render._FALLBACK:
                continue
            seen.setdefault(tuple(rows), []).append(ch)
            self.assertEqual(len(seen[tuple(rows)]), 1,
                             f"glyph collision {seen[tuple(rows)]} for {ch}")

    def test_e_has_bottom_bar(self):
        # Vision QA 2026-11-23: E was shipped without its bottom bar (read
        # as F).  Regression guard.
        self.assertEqual(render.glyph_rows("E")[4], "#####")
        self.assertNotEqual(render.glyph_rows("E"), render.glyph_rows("F"))

    # ---- M7 fusion-pixel CJK guards -----------------------------------

    def test_cjk_glyph_table_structure(self):
        """Fusion-pixel CJK glyphs are uniform 11x11 cells. The font engine
        reads glyph sizes from the data, so this pins the BDF extraction."""
        self.assertEqual(len(render._CJK_GLYPHS), 26)
        for ch, rows in render._CJK_GLYPHS.items():
            self.assertEqual(len(rows), 11, f"{ch}: not 11 rows")
            self.assertTrue(all(len(r) == 11 for r in rows),
                            f"{ch}: not 11 columns wide")

    def test_zh_label_glyphs_are_real(self):
        """Every CJK char the XHS card can draw (ZH tier labels + ZH number
        label + ZH ladder marker) resolves to a real glyph, never the fallback
        box. Guards the fusion-pixel table against label/table drift."""
        from roi.verdict import _TIER_META_ZH
        chars = set("".join(_TIER_META_ZH.values()))
        chars |= set(render.NUM_LABEL["xhs"])
        chars |= set(render.LADDER_MARKER["xhs"])
        chars |= set("".join(render.LADDER_LABELS["xhs"]))
        bad = sorted(c for c in chars if render._cell(c) == render._FALLBACK)
        self.assertEqual(bad, [], f"CJK chars would render as fallback box: {bad}")

    def test_run_height_cjk_vs_ascii(self):
        """The font engine reports CJK runs as 11 tall, ASCII as 5. Hero line
        advance keys off this (M7 QA 2026-12-05: a fixed 5 overlapped the
        multi-line ZH headlines and let the underline cut through the glyphs)."""
        self.assertEqual(render._run_height("AB"), 5)
        self.assertEqual(render._run_height("回本了"), 11)
        self.assertEqual(render._run_height("回本了A"), 11)  # tallest glyph wins
        self.assertEqual(render._run_height(""), 0)

    # ---- tier identity -------------------------------------------------

    def test_tier_identity_complete(self):
        """Every tier maps to a hex + a pictogram that exists in gif.ICONS."""
        from share.gif import ICONS
        for t in ("LV1", "LV2", "LV3", "LV4", "unknown"):
            self.assertIn(t, render.TIER_HEX)
            self.assertIn(render.TIER_ICON[t], ICONS)

    def test_lv4_icon_is_skull(self):
        # M7 design decision: LV4 ("回本遥遥无期" / payback is a distant
        # dream) rides the skull — "the money is DEAD". The tombstone was
        # ruled first but read as bell/hat at 7x7 (blind card QA), so the
        # skull — the one death symbol legible at both card sizes — won.
        self.assertEqual(render.TIER_ICON["LV4"], "skull")
        from share.gif import ICONS
        self.assertIn("skull", ICONS)

    def test_lv1_icon_is_trophy(self):
        # M10 (owner 2026-12-05 「换成奖杯」): the bolt read as energy, never
        # "paid off"; blind QA read the trophy as a trophy 5/5.
        self.assertEqual(render.TIER_ICON["LV1"], "trophy")

    def test_percent_glyph(self):
        # M10: the old % had a 6-wide row and read as X/K in blind QA.
        rows = render._GLYPHS["%"]
        self.assertTrue(all(len(r) == 5 for r in rows))
        self.assertEqual(rows[0][1:4], "...")   # dots detached from slash
        self.assertEqual(rows[4][1:4], "...")

    def test_ladder_labels_fit_their_step(self):
        """M10: meaning-word ladder labels never collide with a neighbour."""
        for plat, spec in render.PLATFORM_SIZES.items():
            for lang in ("default", "xhs"):
                labels = render.LADDER_LABELS[lang]
                node = int(spec["ladder_node"])
                lw = min(spec["width"] - 2 * spec["safe_x"], int(spec["ladder_w"]))
                sc = render.ladder_label_scale(labels, lw, node)
                step = (lw - node) // 3
                widest = max(render.text_metrics(t)[0] for t in labels) * sc
                self.assertLessEqual(widest, step - 16, (plat, lang))

    def test_recovery_wears_tier_colour(self):
        # M10: always-green read as good news on LV4 7% / unknown 0%.
        for t, hexc in render.TIER_HEX.items():
            svg = render.render_card("xhs", username="u", tier=t,
                                     recovery="7.052%")
            g = svg[svg.index('<g id="recovery">'):]
            self.assertIn(f'fill="{hexc}"', g[:g.index("</g>")])

    def test_unknown_tier_defaults_and_icon_override(self):
        svg = render.render_card("x", username="u", tier="nope")
        self.assertIn(render.TIER_HEX["unknown"], svg)   # slate, not crash
        svg2 = render.render_card("x", username="u", tier="LV1", icon="coin")
        self.assertIn("#fcd34d", svg2)                   # identity stays tier
        self.assertNotEqual(
            render.render_card("x", username="u", tier="LV1"), svg2)  # icon honoured

    def test_roast_normalised_upper_and_dash(self):
        low = render.render_card("x", username="u", tier="LV3",
                                 roast="// At this rate — soon.")
        ref = render.render_card("x", username="u", tier="LV3",
                                 roast="// AT THIS RATE - SOON.")
        self.assertEqual(low, ref)                        # same bytes
        self.assertNotIn("\u2014", low)                   # em dash never drawn

    def test_hero_split_common_scale(self):
        lines, s = render._hero_lines(
            "LV3 · STILL A LONG WAY. KEEP GRINDING.", 1104, 10)
        self.assertEqual(lines, ["LV3", "STILL A LONG WAY.", "KEEP GRINDING."])
        self.assertEqual(s, 10)
        # '·' tier tag folds into a standalone hero line (no separator drawn)
        l2, _ = render._hero_lines("PAID OFF · CHEAP", 400, 11)
        self.assertEqual(l2[0], "PAID OFF")

    def test_hero_empty_headline_still_draws_underline(self):
        svg = render.render_card("ig", username="u", tier="LV2")
        self.assertIn('height="6"', svg)                  # accent structure
        self.assertIn('id="wash"', svg)                   # gradient defined
        self.assertIn('url(#wash)', svg)                  # ...and referenced


class MemeCardQA(unittest.TestCase):
    """Guards for the meme-card vision-QA rounds (shape reads, geometry)."""

    def test_m_glyph_reads_as_m(self):
        # A full-width top bar made the pixel brand read HERUES.
        self.assertEqual(render._GLYPHS["M"][0].count("#"), 4)

    def test_recovery_value_clears_icon(self):
        """M8 geometry guard: every card puts the pictogram in the middle
        band's left column and the number to its right, past the divider —
        the value starts after the icon column and ends inside the safe
        area, on every platform."""
        for plat, spec in render.PLATFORM_SIZES.items():
            w, sx = spec["width"], spec["safe_x"]
            _, iw = render.hero_icon_box(spec, "hourglass")
            svg = render.render_card(plat, username="ice", tier="LV2",
                                     recovery="123456.789%",
                                     headline="ALMOST THERE.")
            paths = re.findall(r'<g id="recovery"><path d="([^"]+)"', svg)
            self.assertTrue(paths, f"{plat}: recovery value not rendered")
            px = [int(m) for p in paths for m in re.findall(r"M(-?\d+) ", p)]
            self.assertLess(max(px), w - sx, plat)       # inside safe area
            if spec.get("wide"):
                self.assertGreater(min(px), sx + iw, plat)   # right of the icon
            else:
                # M16 tall layout: the number runs full width BELOW the
                # pictogram row.
                scale, _ = render.hero_icon_box(spec, "hourglass")
                icon = [p for p in re.findall(r'<path d="([^"]+)" fill="#4ade80"/>', svg)
                        if f"h{scale}v{scale}" in p]
                self.assertTrue(icon, plat)
                icon_bottom = max(int(m) for m in re.findall(r"M-?\d+ (-?\d+)", icon[0])) + scale
                py = [int(m) for p in paths for m in re.findall(r"M-?\d+ (-?\d+)", p)]
                self.assertGreater(min(py), icon_bottom, plat)
                self.assertGreaterEqual(min(px), sx, plat)

    def test_number_band_clears_ladder(self):
        """M8: the number band ends >=24px above the ladder marker, even
        with the longest roast wrapping on the wide card."""
        long_roast = ("// At this rate, the receipt is old news - the "
                      "hardware funds its successor.")
        for plat in render.PLATFORM_SIZES:
            svg = render.render_card(plat, username="ice", tier="LV1",
                                     recovery="112.408%", roast=long_roast,
                                     headline="PAID OFF. ABSOLUTE LEGEND.")
            val = re.findall(r'<g id="recovery"><path d="([^"]+)"', svg)
            vy = max(int(m) for p in val for m in re.findall(r"M-?\d+ (-?\d+)", p))
            start = svg.index('<g id="ladder">')
            ladder = svg[start:svg.index("</g>", start)]
            ys = [int(m) for m in re.findall(r' y="(-?\d+)"', ladder)]
            ys += [int(m) for m in re.findall(r"M-?\d+ (-?\d+)", ladder)]
            ly = min(ys)
            if render.PLATFORM_SIZES[plat].get("wide"):
                # M11: on X the ladder sits BESIDE the band — check the
                # horizontal gap instead (number ends >=40px left of it).
                vx = max(int(m) for p in val for m in re.findall(r"M(-?\d+) ", p))
                lxs = [int(m) for m in re.findall(r' x="(-?\d+)"', ladder)]
                lxs += [int(m) for m in re.findall(r"M(-?\d+) ", ladder)]
                self.assertLess(vx, min(lxs) - 40, plat)
            else:
                self.assertLess(vy, ly - 20, plat)

if __name__ == "__main__":
    unittest.main(verbosity=2)

class AnimatedCardM16(unittest.TestCase):
    """M16 (owner 2026-12-06): the animated card is the static card with
    parts moving — pose 0 is the static drawing, the number rotates through
    the user's own stats, the active ladder node blinks."""

    def test_pose_zero_is_static_drawing(self):
        for name in ("trophy", "hourglass", "snail", "skull", "sprout"):
            rows, dx, dy, sparks = render.hero_pose(name, 0)
            self.assertEqual(rows, render.hero_icon_rows(name), name)
            self.assertEqual((dx, dy, sparks), (0, 0, []), name)

    def test_every_pose_moves_something(self):
        for name in ("trophy", "hourglass", "snail", "skull", "sprout"):
            poses = {repr(render.hero_pose(name, k)) for k in range(render.ANIM_POSES)}
            self.assertGreater(len(poses), 1, name)

    def test_frame_state_timeline(self):
        self.assertEqual(render.anim_frame_state(None, 3), {"stat": 0, "pose": 0, "lit": True})
        self.assertEqual(render.anim_frame_state(render.ANIM_HOLD, 3)["stat"], 1)
        self.assertEqual(render.anim_frame_state(3 * render.ANIM_HOLD, 3)["stat"], 0)
        self.assertFalse(render.anim_frame_state(4, 1)["lit"])
        self.assertEqual(render.anim_frame_count(3), 3 * render.ANIM_HOLD)

    def test_rotating_number_and_blink(self):
        stats = [("DAYS LEFT", "42"), ("PAYBACK YEAR", "2027")]
        kw = dict(username="a", tier="LV2", recovery="91.736%",
                  headline="ALMOST THERE.", stats=stats)
        f0 = render.render_card("x", frame=0, **kw)
        f1 = render.render_card("x", frame=render.ANIM_HOLD, **kw)
        f2 = render.render_card("x", frame=2 * render.ANIM_HOLD, **kw)
        num = lambda svg: re.search(r'<g id="recovery">(.*?)</g>', svg).group(1)
        self.assertEqual(num(f0), num(render.render_card("x", **kw)))
        self.assertEqual(len({num(f0), num(f1), num(f2)}), 3)
        lad = lambda svg: re.search(r'<g id="ladder">(.*?)</g>', svg).group(1)
        self.assertNotEqual(lad(render.render_card("x", frame=0, **kw)),
                            lad(render.render_card("x", frame=4, **kw)))

    def test_card_stats_never_invents(self):
        # unknown: a status line, never a number
        self.assertEqual(render.card_stats("unknown", days_left=3, payback_year=2027),
                         [("STATUS", "WARMING UP")])
        self.assertEqual(render.card_stats("LV2", days_left=3), [])
        self.assertEqual(render.card_stats("LV1", net_roi="-2.000"), [])
        self.assertEqual(render.card_stats("LV4"), [("PAYBACK YEAR", "????")])
        self.assertEqual(render.card_stats("LV1", net_roi="12.408", zh=True), [("净赚", "+12.408%")])

    def test_chinese_username_has_no_boxes(self):
        svg = render.render_card("ig", username="张三丰", tier="LV2", recovery="1%")
        wm = re.search(r'<g id="watermark">(.*?)</g>', svg).group(1)
        boxed = render.render_card("ig", username="한글", tier="LV2", recovery="1%")
        self.assertNotEqual(wm, re.search(r'<g id="watermark">(.*?)</g>', boxed).group(1))
        for ch in "张三丰":
            self.assertNotEqual(render.glyph_rows(ch), render._FALLBACK)
