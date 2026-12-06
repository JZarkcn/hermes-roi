"""M3 sync: the share core inside desktop/plugin.js must match share/render.py.

The shipped plugin artifact is a single zero-dependency JS file; M3 ports the
M1 render core (pixel font + card + watermark) into it. Divergence between
the Python core and the JS port is the main correctness risk, so this test
runs the JS (node) and asserts BYTE-EQUALITY with ``render.render_card`` /
``render.watermark_text`` on a matrix of inputs — including lowercase
folding, CJK fallback boxes, and '@'/whitespace watermark stripping.

Also asserts:
* the glyph table and platform sizes equal the Python tables exactly
* shareCopy equals share/copy.py share_copy byte for byte (M14 plain
  captions: user's own numbers, no handles, None when nothing honest)

Run:  python3 tests/test_share_plugin_sync.py
Skips (not fails) when ``node`` is absent — CI without node keeps the
string-extraction tests via the pure-Python glyph check below.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from share import render  # noqa: E402

PLUGIN = ROOT / "desktop" / "plugin.js"
MARK_A = "/*SHARE-CORE-START*/"
MARK_B = "/*SHARE-CORE-END*/"
REPO_URL = "https://github.com/JZarkcn/hermes-roi"
# Proposal §4b writes the caption link as the bare domain form; the JS
# constant carries the canonical URL with scheme.
BARE_REPO = "github.com/JZarkcn/hermes-roi"

NODE = shutil.which("node")


def js_block() -> str:
    src = PLUGIN.read_text(encoding="utf-8")
    a = src.find(MARK_A)
    b = src.find(MARK_B)
    assert a >= 0 and b > a, "SHARE-CORE markers missing in desktop/plugin.js"
    return src[a + len(MARK_A):b]


# The node runner: rebuilds the JS API from the marked block and answers
# one JSON protocol per mode. Kept as a template string; written to a file
# per invocation by run_node.
RUNNER = """
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const a = src.indexOf("/*SHARE-CORE-START*/");
const b = src.indexOf("/*SHARE-CORE-END*/");
if (a < 0 || b <= a) { console.error("markers missing"); process.exit(2); }
const block = src.slice(a + "/*SHARE-CORE-START*/".length, b);
const api = new Function(block + "\\nreturn {SHARE_VERSION,SHARE_PLATFORMS,SHARE_GLYPHS,SHARE_FALLBACK,SHARE_REPO_URL,shareWatermarkText,shareRenderCard,shareCopy,shareCardStats,shareAnimFrameCount};")();
const mode = process.argv[3];
if (mode === "api") {
  const users = ["Joe", "@Joe", "  @  x", "", "User", "alice"];
  console.log(JSON.stringify({
    version: api.SHARE_VERSION,
    platforms: api.SHARE_PLATFORMS,
    fallback: api.SHARE_FALLBACK,
    glyphs: api.SHARE_GLYPHS,
    repo: api.SHARE_REPO_URL,
    wm: users.map((u) => api.shareWatermarkText(u)),
  }));
} else if (mode === "card") {
  const req = JSON.parse(process.argv[4]);
  console.log(JSON.stringify(req.map((r) =>
    api.shareRenderCard(r.platform, { username: r.username,
      headline: r.headline || "", recovery: r.recovery || "",
      tier: r.tier || "", roast: r.roast || "", icon: r.icon,
      stats: r.stats || [], frame: r.frame === undefined ? null : r.frame,
      version: "0.4" }))) );
} else if (mode === "stats") {
  const req = JSON.parse(process.argv[4]);
  console.log(JSON.stringify(req.map((r) => api.shareCardStats(r.tier, r))));
} else if (mode === "copy") {
  const req = JSON.parse(process.argv[4]);
  console.log(JSON.stringify(req.map((r) => api.shareCopy(r))));
} else {
  console.error("bad mode"); process.exit(2);
}
"""


def run_node(mode: str, payload=None):
    assert NODE, "node not available"
    tmp = ROOT / "tests" / ".runner.cjs"
    tmp.write_text(RUNNER, encoding="utf-8")
    cmd = [NODE, str(tmp), str(PLUGIN), mode]
    if payload is not None:
        cmd.append(json.dumps(payload))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, f"node failed: {r.stderr}"
        return json.loads(r.stdout)
    finally:
        tmp.unlink(missing_ok=True)


# Card matrix: exercises every platform, lowercase folding, CJK + punctuation
# fallback boxes, empty headline, empty username, '@' and space stripping.
CARD_CASES = [
    # every platform x every tier, with the real verdict copy
] + [
    {"platform": p, "username": "Jzark", "tier": t, "headline": hl,
     "recovery": rc, "roast": ro}
    for p in ("x", "ig", "xhs")
    for t, hl, hz, rc, ro in (
        ("LV1", "PAID OFF. ABSOLUTE LEGEND.", "回本了·太强了！", "112.408%",
         "// At this rate, the receipt is old news — the hardware funds its successor."),
        ("LV2", "ALMOST THERE.", "马上回本！", "91.736%",
         "// At this rate, payback lands before the warranty paperwork dries."),
        ("LV3", "STILL A LONG WAY. KEEP GRINDING.", "还差得远·再接再厉！", "38.217%",
         "// At this rate, patience is the only asset still appreciating."),
        ("LV4", "PAYBACK IS A DISTANT DREAM.", "回本遥遥无期！", "7.052%",
         "// At this rate, your next GPU will retire first."),
        ("unknown", "TOO EARLY TO TELL.", "数据不足·暂不评价", "0.000%",
         "// At this rate, there is no rate yet. Feed it tokens."),
    )
    for hl in ((hz if p == "xhs" else hl),)
] + [
    # edge cases: lowercase folding, '@'/space stripping, empty fields,
    # unknown tier/icon fallbacks, fallback boxes, long names, em dashes
    {"platform": "x", "username": "  @  x", "headline": "m3 sync",
     "tier": "LV2", "recovery": "123456.789%"},
    {"platform": "xhs", "username": "@Joe", "headline": ""},
    {"platform": "ig", "username": "", "headline": "你好 BOXY?! 100%",
     "tier": "nope", "icon": "not-an-icon", "recovery": "1%"},
    {"platform": "ig", "username": "averyveryverylongusername_0123456789",
     "tier": "LV3", "icon": "coin", "headline": "ONBOARDING — NOT ENOUGH HISTORY TO JUDGE.",
     "recovery": "-12.500%", "roast": "// short."},
    # M16: Chinese usernames (packed table), Chinese roast, stats beside
    # the pictogram, and animated frames (pose / number / blink / pager)
    {"platform": "ig", "username": "张三丰", "tier": "LV2", "headline": "ALMOST THERE.",
     "recovery": "91.736%", "roast": "// at this rate, payback lands before the warranty paperwork dries.",
     "stats": [["DAYS LEFT", "42"], ["PAYBACK YEAR", "2027"]]},
    {"platform": "xhs", "username": "@小明 Lee", "tier": "LV3", "headline": "还差得远·再接再厉！",
     "recovery": "38.217%", "roast": "// 照这速度，唯一在升值的只有你的耐心。",
     "stats": [["剩余天数", "1204"], ["回本年份", "2030"]]},
    {"platform": "xhs", "username": "さくら", "tier": "LV4", "headline": "回本遥遥无期！",
     "recovery": "7.052%", "roast": "// 照这速度，下一块显卡都会比它先退休。",
     "stats": [["回本年份", "????"]]},
    {"platform": "ig", "username": "jz", "tier": "LV4", "headline": "PAYBACK IS A DISTANT DREAM.",
     "recovery": "7.052%", "roast": "// at this rate, your next gpu will retire first.",
     "stats": [["PAYBACK YEAR", "????"]]},
] + [
    {"platform": "x", "username": "Jzark", "tier": t, "headline": "ALMOST THERE.",
     "recovery": "91.736%", "roast": "// short.", "stats": st, "frame": f}
    for t, st in (("LV1", [["NET PROFIT", "+12.408%"]]),
                  ("LV2", [["DAYS LEFT", "42"], ["PAYBACK YEAR", "2027"]]),
                  ("LV3", [["DAYS LEFT", "1204"], ["PAYBACK YEAR", "2030"]]),
                  ("LV4", []), ("unknown", []))
    for f in (0, 1, 2, 3, 4, 5, 6, 7, 17, 35)
] + [
    {"platform": "x", "username": "jz", "tier": "LV4",
     "headline": "LV4 · PAYBACK IS A DISTANT DREAM. RETIRE THE GPU FIRST.",
     "roast": "// AT THIS RATE, YOUR NEXT GPU WILL RETIRE FIRST AND THEN THE ONE AFTER IT AND THE ONE AFTER THAT TOO.",
     "recovery": "7.052%"},
]




@unittest.skipIf(NODE is None, "node not installed")
class TestJsMatchesPythonCore(unittest.TestCase):
    def test_tables_equal_python(self):
        api = run_node("api")
        self.assertEqual(api["version"], render.DEFAULT_VERSION)
        self.assertEqual(api["repo"], REPO_URL)
        # JS object == Python dict: same keys, same 5-row bitmap lists.
        self.assertEqual(api["glyphs"], render._GLYPHS)
        self.assertEqual(api["fallback"], render._FALLBACK)
        self.assertEqual(api["platforms"], render.PLATFORM_SIZES)

    def test_watermark_text(self):
        api = run_node("api")
        users = ["Joe", "@Joe", "  @  x", "", "User", "alice"]
        self.assertEqual(
            api["wm"], [render.watermark_text(u) for u in users])

    def test_card_bytes_equal(self):
        js = run_node("card", CARD_CASES)
        for case, got in zip(CARD_CASES, js):
            want = render.render_card(
                case["platform"],
                username=case["username"],
                headline=case.get("headline", ""),
                recovery=case.get("recovery", ""),
                version=render.DEFAULT_VERSION,
                tier=case.get("tier", ""),
                roast=case.get("roast", ""),
                icon=case.get("icon"),
                stats=[tuple(x) for x in case.get("stats", [])],
                frame=case.get("frame"),
            )
            self.assertEqual(got, want, f"byte divergence: {case}")

    def test_card_stats_equal(self):
        cases = [
            {"tier": "LV1", "netRoi": "12.408"}, {"tier": "LV1", "netRoi": "+3.000"},
            {"tier": "LV1", "netRoi": "-1.000"}, {"tier": "LV1"},
            {"tier": "LV2", "daysLeft": 42, "paybackYear": 2027},
            {"tier": "LV3", "daysLeft": 1204, "paybackYear": 2030, "zh": True},
            {"tier": "LV4", "daysLeft": 4000, "paybackYear": 2037},
            {"tier": "LV4"}, {"tier": "LV4", "zh": True},
            {"tier": "LV2", "daysLeft": 42}, {"tier": "LV2", "daysLeft": -1, "paybackYear": 2027},
            {"tier": "unknown", "daysLeft": 1, "paybackYear": 2027},
        ]
        got = run_node("stats", cases)
        want = [[list(x) for x in render.card_stats(
            c["tier"], net_roi=c.get("netRoi", ""), days_left=c.get("daysLeft"),
            payback_year=c.get("paybackYear"), zh=c.get("zh", False))] for c in cases]
        self.assertEqual(got, want)

    def test_js_card_deterministic(self):
        again = run_node("card", CARD_CASES)
        once = run_node("card", CARD_CASES)
        self.assertEqual(again, once)


COPY_CASES = [
    {"tier": "LV1", "recovery": "112.408%"},
    {"tier": "LV2", "recovery": "91.736%", "daysLeft": 42},
    {"tier": "LV2", "recovery": "99.990%", "daysLeft": 1},
    {"tier": "LV2", "recovery": "99.999%", "daysLeft": 0},
    {"tier": "LV3", "recovery": "38.217%"},
    {"tier": "LV4", "recovery": "7.052%"},
    {"tier": "unknown", "recovery": "0.000%"},
    {"tier": "LV2", "recovery": "91.736%"},          # no days -> refuse
    {"tier": "LV2", "recovery": "91.736%", "daysLeft": -3},
    {"tier": "LV1"},                                  # no recovery -> refuse
]


class TestShareCopy(unittest.TestCase):
    """M14 (owner 「都改。说人话」): captions come from share/copy.py, the JS
    mirror is byte-equal, and every caption is honest (user's own numbers,
    no handles, nothing for unknown / missing data)."""

    @unittest.skipIf(NODE is None, "node not installed")
    def test_js_equals_python(self):
        from share.copy import share_copy
        out = run_node("copy", COPY_CASES)
        want = [share_copy(c["tier"], c.get("recovery", ""), c.get("daysLeft"))
                for c in COPY_CASES]
        self.assertEqual(out, want)

    def test_caption_rules(self):
        from share.copy import share_copy, COPY
        for tier in ("LV1", "LV2", "LV3", "LV4"):
            c = share_copy(tier, "12.345%", 42)
            self.assertEqual(set(c), {"x", "ig", "xhs"})
            for plat, text in c.items():
                self.assertIn("12.345%", text, (tier, plat))   # user's number
                self.assertNotIn("@", text)                     # no handles
                self.assertIn(COPY[tier]["emoji"], text)        # card picture
            self.assertIn(BARE_REPO, c["x"])
            self.assertIn(BARE_REPO, c["xhs"])
            self.assertNotIn("github.com", c["ig"])  # IG links don't click
            # X/IG English, XHS Chinese (matches the cards)
            self.assertFalse(any("\u4e00" <= ch <= "\u9fff" for ch in c["x"] + c["ig"]))
            self.assertTrue(any("\u4e00" <= ch <= "\u9fff" for ch in c["xhs"]))
        lv2 = share_copy("LV2", "91.736%", 42)
        self.assertIn("42 days", lv2["x"])
        self.assertIn("42 天", lv2["xhs"])
        self.assertIn("1 day ", share_copy("LV2", "99.990%", 1)["x"])
        self.assertIsNone(share_copy("unknown", "0.000%"))
        self.assertIsNone(share_copy("LV2", "91.736%"))
        self.assertIsNone(share_copy("LV2", "91.736%", -1))
        self.assertIsNone(share_copy("LV2", "91.736%", True))
        self.assertIsNone(share_copy("LV3", ""))


class TestBlockStructure(unittest.TestCase):
    """Runs without node: marker + glyph-table sanity via naive JSON parse."""

    def test_glyph_table_is_json_syncable(self):
        block = js_block()
        m = re.search(r"const SHARE_GLYPHS = (.*?)\nconst SHARE_FALLBACK",
                      block, re.S)
        self.assertIsNotNone(m, "SHARE_GLYPHS literal not found")
        assert m is not None  # pyright narrow
        parsed = json.loads(m.group(1).rstrip().rstrip(";"))
        self.assertEqual(parsed, render._GLYPHS)

    def test_constants_and_functions_present(self):
        block = js_block()
        for needle in ("const SHARE_VERSION =", "const SHARE_PLATFORMS =",
                       "function shareRenderCard", "function shareCopy",
                       "function shareRenderText", "function shareWatermarkText"):
            self.assertIn(needle, block)


if __name__ == "__main__":
    unittest.main(verbosity=2)
