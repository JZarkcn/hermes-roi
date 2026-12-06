"""Tests for share.gif (M2 acceptance).

Covers the task-board acceptance:
* PIL decodes the encoder's output and every frame matches the source
  index-grid pixel-for-pixel (small synthetic set + large repeating
  pattern that grows the LZW dictionary, incl. delay/loop metadata)
* >= 8 self-drawn icons with sane geometry invariants (no duplicates,
  no blank icons, '#.' rows, reasonable fill, straight runs)
* animation frame sequences: rise builds bottom-up then holds; flash
  pulses on fixed geometry; single-frame animation is static ink
* determinism: byte-identical encode twice + cross-process double run
  with fresh interpreters (hash-seed-independent encoder)
* container contract: GIF89a header, NETSCAPE2.0 loop only for
  multi-frame, GIF trailer

Run:  python3 tests/test_share_gif.py
"""
from __future__ import annotations

import io
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image  # noqa: E402  (dev-only: M2 verifier, not runtime)

from share import gif  # noqa: E402

PALETTE = [(0, 0, 0), (255, 0, 0), (0, 0, 255)]


def expect_flat(grid, palette=None):
    palette = palette or PALETTE
    return [
        tuple(palette[idx]) for row in grid for idx in row
    ]


def decode_frames(data: bytes) -> list:
    """PIL-decoded flat RGB lists per frame (seek per frame so info and
    canvas composite are correct)."""
    im = Image.open(io.BytesIO(data))
    out = []
    for i in range(im.n_frames):
        im.seek(i)
        out.append(list(im.convert("RGB").getdata()))
    return out


class RoundTrip(unittest.TestCase):
    def test_small_set_pixel_exact(self):
        grids = [
            [[0, 1, 2], [2, 0, 1], [1, 2, 0]],
            [[1, 2, 0], [0, 1, 2], [2, 1, 0]],
            [[2, 0, 2], [1, 1, 1], [0, 2, 1]],
            [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
        ]
        data = gif.encode_gif(grids, PALETTE, delays=(10, 40, 40, 10))
        self.assertEqual(data[:6], b"GIF89a")
        self.assertEqual(data[-1], 0x3B)
        self.assertIn(b"NETSCAPE2.0", data)
        im = Image.open(io.BytesIO(data))
        self.assertEqual(im.n_frames, 4)
        frames = decode_frames(data)
        for grid, decoded in zip(grids, frames):
            self.assertEqual(decoded, expect_flat(grid),
                             f"frame mismatch grid={grid}")
        im2 = Image.open(io.BytesIO(data))
        im2.seek(1)
        self.assertEqual(im2.info["duration"], 400)  # ms; delay 40cs

    def test_large_pattern_pixel_exact(self):
        # Long runs + repeating rows grow the LZW dictionary well past
        # its initial size; a wrong code-width bump or clear placement
        # corrupts this decode in visibly wrong pixels.
        grids = [
            [
                [((x + k + y) % 3 if (x + y) % 5 else k % 3)
                 for x in range(128)]
                for y in range(64)
            ]
            for k in range(4)
        ]
        data = gif.encode_gif(grids, PALETTE)
        frames = decode_frames(data)
        for k, (grid, decoded) in enumerate(zip(grids, frames)):
            self.assertEqual(decoded, expect_flat(grid),
                             f"large frame {k} mismatch")

    def test_dictionary_full_no_clear(self):
        # 16-colour frames with scrambled indices blow the LZW dictionary
        # past 4094 codes: the stream must then REUSE old codes without
        # any mid-stream clear (GIFLIB rule: pair slots cap at 4094, rc
        # freezes at 4097). PIL (a GIFLIB-lineage decoder) must still
        # round-trip every pixel; a wrong clear placement corrupts it.
        palette16 = [(i * 16, 255 - i * 16, i * 8) for i in range(16)]
        grid = [[(x * 131 + y * 17 + x * y) % 16 for x in range(160)]
                for y in range(96)]
        data = gif.encode_gif([grid], palette16)
        decoded = decode_frames(data)
        self.assertEqual(decoded[0], expect_flat(grid, palette16))

    def test_single_frame_no_loop_block(self):
        grid = [[2, 1], [0, 2]]
        data = gif.encode_gif([grid], PALETTE)
        self.assertNotIn(b"NETSCAPE2.0", data)
        im = Image.open(io.BytesIO(data))
        self.assertEqual(im.n_frames, 1)
        self.assertEqual(decode_frames(data)[0], expect_flat(grid))

    def test_loop_false_multiframe_no_block(self):
        grids = [[[0]], [[1]], [[2]]]
        data = gif.encode_gif(grids, PALETTE, loop=False)
        self.assertNotIn(b"NETSCAPE2.0", data)
        self.assertEqual(Image.open(io.BytesIO(data)).n_frames, 3)

    def test_icon_single_frame_default_palette(self):
        frames = gif.animation("heart", frames=1, canvas=(48, 48), scale=3)
        data = gif.encode_gif(frames, gif.DEFAULT_PALETTE)
        im = Image.open(io.BytesIO(data))
        self.assertEqual(im.size, (48, 48))
        bg = tuple(gif.DEFAULT_PALETTE[0])
        ink = tuple(gif.DEFAULT_PALETTE[2])
        got = list(im.convert("RGB").getdata())
        self.assertTrue(all(px in (bg, ink) for px in got))
        self.assertTrue(any(px == ink for px in got))
        self.assertEqual(im.convert("RGB").getpixel((24, 24)), ink)

    def test_five_colour_palette(self):
        # 5 colours -> padded to 8 (3 bpp) and still pixel-exact
        pal5 = [(10, 20, 30), (200, 10, 10), (10, 200, 10),
                (10, 10, 200), (200, 200, 200)]
        grids = [
            [[i % 5 for i in range(16)] for _ in range(3)],
            [[(i + j) % 5 for i in range(16)] for j in range(3)],
        ]
        data = gif.encode_gif(grids, pal5)
        frames = decode_frames(data)
        for grid, decoded in zip(grids, frames):
            self.assertEqual(decoded, expect_flat(grid, pal5))


class Determinism(unittest.TestCase):
    def test_encode_twice_same_bytes(self):
        frames = gif.animation("bolt", frames=6, canvas=(40, 40), scale=2)
        a = gif.encode_gif(frames, gif.DEFAULT_PALETTE)
        b = gif.encode_gif(frames, gif.DEFAULT_PALETTE)
        self.assertEqual(a, b)
        self.assertGreater(len(a), 100)

    def test_cross_process_double_run(self):
        code = (
            "import sys;sys.path.insert(0,sys.argv[1]);"
            "from share import gif;"
            "f=gif.animation('flame',frames=8,canvas=(32,32),scale=2);"
            "print(gif.encode_gif(f,gif.DEFAULT_PALETTE).hex())"
        )
        root = str(Path(__file__).resolve().parents[1])
        outs = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-c", code, root],
                               capture_output=True, text=True, check=True)
            outs.append(r.stdout.strip())
        self.assertEqual(outs[0], outs[1])
        self.assertTrue(outs[0].startswith("47494638"), "GIF89a header hex")


class Icons(unittest.TestCase):
    def test_at_least_eight_icons(self):
        self.assertGreaterEqual(len(gif.ICONS), 8)
        names = gif.icon_names()
        self.assertEqual(len(names), len(set(names)))

    def test_semantic_coverage(self):
        # ⚡💲🌱🔥❄️💓⏳🏕️ semantics all present by name
        for key in ("bolt", "coin", "sprout", "flame",
                    "snow", "heart", "hourglass", "tent"):
            self.assertIn(key, gif.ICONS)

    def test_geometry_invariants(self):
        seen = set()
        for name, rows in gif.ICONS.items():
            w, h = gif.icon_size(name)
            self.assertEqual((w, h), (7, 7), f"{name} not 7x7")
            self.assertEqual(len(rows), 7)
            for r in rows:
                self.assertEqual(len(r), 7, f"{name} ragged row")
                self.assertTrue(set(r) <= {"#", "."}, f"{name} bad chars")
            mask = tuple(
                (c, r2) for r2, rowstr in enumerate(rows)
                for c, m in enumerate(rowstr) if m == "#"
            )
            self.assertTrue(len(mask) >= 8, f"{name} too sparse")
            self.assertTrue(len(mask) <= 39, f"{name} too dense")
            self.assertNotIn(mask, seen, f"duplicate bitmap for {name}")
            seen.add(mask)
            # straight-run lesson (16px readability): no pure blobs/rings
            best_row = max(r.count("#") for r in rows)
            best_col = max(
                sum(1 for r in rows if r[c] == "#") for c in range(7))
            self.assertGreaterEqual(max(best_row, best_col), 4,
                                    f"{name} lacks a straight run")

    def test_no_duplicate_of_each_other(self):
        # transitive uniqueness already covered; assert set size matches
        masks = {tuple(r) for r in gif.ICONS.values()}
        self.assertEqual(len(masks), len(gif.ICONS))


class HeroIcons(unittest.TestCase):
    """M9: 12x12 big-card pictograms (owner 「先改图标，要更象形」)."""

    def test_grid_and_keys(self):
        from share import render
        for name, rows in gif.HERO_ICONS.items():
            self.assertIn(name, gif.ICONS, f"{name}: no 7x7 sibling")
            self.assertEqual(len(rows), 12, name)
            for r in rows:
                self.assertEqual(len(r), 12, f"{name} ragged row")
                self.assertTrue(set(r) <= {"#", "."}, f"{name} bad chars")
            ink = sum(r.count("#") for r in rows)
            # solid but not a blob (lesson: thin/hollow icons read as noise)
            self.assertGreaterEqual(ink, 40, f"{name} too sparse")
            self.assertLessEqual(ink, 110, f"{name} too dense")
        # every tier pictogram has a big drawing, and they are all distinct
        for tier, icon in render.TIER_ICON.items():
            self.assertIn(icon, gif.HERO_ICONS, tier)
        masks = {tuple(v) for v in gif.HERO_ICONS.values()}
        self.assertEqual(len(masks), len(gif.HERO_ICONS))


class Animations(unittest.TestCase):
    def _sets(self, frame):
        ink = {(x, y) for y, row in enumerate(frame) for x, p in enumerate(row)
               if p == 2}
        blend = {(x, y) for y, row in enumerate(frame) for x, p in enumerate(row)
                 if p == 1}
        rest = {(x, y) for y, row in enumerate(frame) for x, p in enumerate(row)
                if p not in (0, 1, 2)}
        return ink, blend, rest

    def _expect_pixels(self, name, canvas, scale, rr_lo, rr_hi):
        """Geometry of icon rows whose bottom-distance rr is in [lo, hi)."""
        mask = gif._icon_mask(name)
        icon_h = max(r for _, r in mask) + 1
        icon_w = max(c for c, _ in mask) + 1
        w, h = canvas
        ox, oy = (w - icon_w * scale) // 2, (h - icon_h * scale) // 2
        s = set()
        for (c, r) in mask:
            rr = icon_h - 1 - r
            if rr_lo <= rr < rr_hi:
                for dy in range(scale):
                    for dx in range(scale):
                        s.add((ox + c * scale + dx, oy + r * scale + dy))
        return s

    def test_rise_builds_bottom_up(self):
        canvas, scale = (32, 32), 2
        frames = gif.animation("heart", frames=8, canvas=canvas, scale=scale)
        self.assertEqual(len(frames), 8)
        # build quarters: q(i) = ceil((i+1)/4 * 7 rows) = 2,4,6,7
        q = [2, 4, 6, 7]
        for i in range(4):
            ink, blend, rest = self._sets(frames[i])
            self.assertEqual(ink, self._expect_pixels("heart", canvas, scale, 0, q[i]),
                             f"frame {i} ink")
            if q[i] < 7:
                self.assertEqual(blend, self._expect_pixels("heart", canvas, scale,
                                                            q[i], min(7, q[i] + 2)),
                                 f"frame {i} blend band")
            else:
                self.assertEqual(blend, set(), f"frame {i} blend at full")
            self.assertEqual(rest, set())
            # nothing outside ink+blend: all other pixels are bg (0)
            for row in frames[i]:
                self.assertTrue(all(p in (0, 1, 2) for p in row))
        # hold frames == full geometry == frame 3
        full = self._expect_pixels("heart", canvas, scale, 0, 7)
        for i in (4, 5, 6, 7):
            ink, blend, _ = self._sets(frames[i])
            self.assertEqual(ink, full, f"hold frame {i}")
            self.assertEqual(blend, set(), f"hold frame {i}")
        self.assertEqual(frames[3], frames[7])
        # ink strictly increases across build frames 0..3
        sizes = [len(self._sets(f)[0]) for f in frames[:4]]
        self.assertEqual(sizes, sorted(sizes))
        self.assertEqual(len(sizes), len(set(sizes)))

    def test_flash_fixed_geometry(self):
        canvas, scale = (28, 28), 2
        frames = gif.animation("coin", frames=4, canvas=canvas, scale=scale,
                               variant="flash")
        geom = self._expect_pixels("coin", canvas, scale, 0, 7)
        for i, f in enumerate(frames):
            color = 2 if i % 2 else 1
            px = {(x, y) for y, row in enumerate(f) for x, p in enumerate(row)
                  if p == color}
            self.assertEqual(px, geom, f"flash frame {i} geometry")
            other = 1 if color == 2 else 2
            self.assertEqual(
                0, sum(1 for row in f for p in row if p == other))
            self.assertEqual(
                (canvas[0] * canvas[1]) - len(geom),
                sum(1 for row in f for p in row if p == 0))

    def test_single_frame_static_full_icon(self):
        canvas = (32, 32)
        frames = gif.animation("tent", frames=1, canvas=canvas, scale=2)
        self.assertEqual(len(frames), 1)
        full = self._expect_pixels("tent", canvas, 2, 0, 7)
        ink, blend, rest = self._sets(frames[0])
        self.assertEqual(ink, full)
        self.assertEqual(blend, set())
        self.assertEqual(rest, set())

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            gif.animation("heart", frames=0)
        with self.assertRaises(ValueError):
            gif.animation("heart", variant="spin")
        with self.assertRaises(ValueError):
            gif.animation("heart", canvas=(8, 8))
        with self.assertRaises(ValueError):
            gif.animation("nosuch", frames=2)
        with self.assertRaises(ValueError):
            gif.encode_gif([], PALETTE)
        with self.assertRaises(ValueError):
            gif.encode_gif([[[0, 1], [2]]], PALETTE)   # ragged rows
        with self.assertRaises(ValueError):
            gif.encode_gif([[[0], [9]]], PALETTE)      # index >= 3 colours
        with self.assertRaises(ValueError):
            gif.encode_gif([[[0]]], [(0, 0, 0)])       # 1-colour palette
        with self.assertRaises(ValueError):
            gif.encode_gif([[[0]], [[1]]], PALETTE, delays=(10,))  # len mismatch

    def test_encode_animation_decoded_back(self):
        frames = gif.animation("sprout", frames=8, canvas=(36, 36), scale=2)
        data = gif.encode_gif(frames, gif.DEFAULT_PALETTE, delays=(50, 12) * 4)
        im = Image.open(io.BytesIO(data))
        self.assertEqual(im.n_frames, 8)
        decoded = decode_frames(data)
        for i in range(8):
            self.assertEqual(decoded[i], expect_flat(frames[i], gif.DEFAULT_PALETTE),
                             f"frame {i} mismatch")
        im2 = Image.open(io.BytesIO(data))
        im2.seek(1)
        self.assertEqual(im2.info["duration"], 120)  # ms; delay 12cs


if __name__ == "__main__":
    unittest.main(verbosity=2)
