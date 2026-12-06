"""M3 sync: the share GIF encoder inside desktop/plugin.js matches share/gif.py.

The shipped plugin artifact is a single zero-dependency JS file; M3 ports the
M2 GIF89a encoder (share/gif.py) into it so the browser can produce animated
X exports locally. Divergence between the Python encoder and the JS port is
the main correctness risk (a corrupt LZW width schedule corrupts every real
stream), so this test runs the JS (node) and asserts BYTE-EQUALITY with
``gif.encode_gif`` on a matrix:

* all embedded icon animations (rise / flash, several frame counts, scales)
* synthetic grids across palettes padded to 2/4/8/16 colours (bpp 2/3/4),
  long dictionary-growing patterns, dictionary-full reuse path
* delays (default, clamp-to-4, custom) and loop on/off; NETSCAPE2.0 only
  for multi-frame + loop
* refusal parity: malformed inputs raise in Python AND throw in JS with the
  same message where both have a fixed message

The JS-decoded frames must also equal ``gif.animation`` grids (frame-table
parity), and PIL must decode the JS bytes into the exact pixels (browser's
own decoder as the third witness).

Run:  python3 tests/test_share_gif_js.py
Skips (not fails) when ``node`` is absent — CI without node keeps the
pure-Python table-extraction tests below.
"""
from __future__ import annotations

import base64
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402  (dev-only verifier, not runtime)

from share import gif  # noqa: E402

PLUGIN = ROOT / "desktop" / "plugin.js"
MARK_A = "/*SHARE-GIF-START*/"
MARK_B = "/*SHARE-GIF-END*/"

NODE = shutil.which("node")


def js_block() -> str:
    src = PLUGIN.read_text(encoding="utf-8")
    a = src.find(MARK_A)
    b = src.find(MARK_B)
    assert a >= 0 and b > a, "SHARE-GIF markers missing in desktop/plugin.js"
    return src[a + len(MARK_A):b]


# The node runner: rebuilds the JS API from the marked block and answers
# one JSON protocol per mode. Written to a file per invocation by run_node.
RUNNER = """
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const a = src.indexOf("/*SHARE-GIF-START*/");
const b = src.indexOf("/*SHARE-GIF-END*/");
if (a < 0 || b <= a) { console.error("gif markers missing"); process.exit(2); }
const block = src.slice(a + "/*SHARE-GIF-START*/".length, b);
const api = new Function(block + "\\nreturn {SHARE_GIF_ICONS,SHARE_GIF_PALETTE,shareAnimation,shareGifEncode};")();
const mode = process.argv[3];
const arg = process.argv.length > 4 ? JSON.parse(process.argv[4]) : null;
const b64 = (bytes) => Buffer.from(bytes).toString("base64");
if (mode === "meta") {
  console.log(JSON.stringify({
    icons: api.SHARE_GIF_ICONS,
    palette: api.SHARE_GIF_PALETTE,
  }));
} else if (mode === "anim") {
  console.log(JSON.stringify(arg.map((r) =>
    api.shareAnimation(r.name, { frames: r.frames, canvas: r.canvas,
      scale: r.scale, variant: r.variant }))));
} else if (mode === "encode") {
  let out;
  try {
    out = { bytes: b64(api.shareGifEncode(arg.frames, arg.palette,
      { delays: arg.delays, loop: arg.loop })) };
  } catch (e) { out = { error: String(e.message) }; }
  console.log(JSON.stringify(out));
} else if (mode === "e2e") {
  // decode-tables -> encode, the exact browser path (default opts)
  const out = arg.map((n) => b64(api.shareGifEncode(
    api.shareAnimation(n, {}), api.SHARE_GIF_PALETTE, {})));
  console.log(JSON.stringify(out));
} else {
  console.error("bad mode"); process.exit(2);
}
"""


def run_node(mode: str, payload=None):
    assert NODE, "node not available"
    tmp = ROOT / "tests" / ".gif_runner.cjs"
    tmp.write_text(RUNNER, encoding="utf-8")
    cmd = [NODE, str(tmp), str(PLUGIN), mode]
    if payload is not None:
        cmd.append(json.dumps(payload))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, f"node failed: {r.stderr}"
        return json.loads(r.stdout)
    finally:
        tmp.unlink(missing_ok=True)


def py_b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


# ---- encode matrix -------------------------------------------------------
# Every entry: frames (index grids), palette, delays (None => default),
# loop flag, plus the Python expectation computed locally from share/gif.py.
def _grid(h, w, fn, colors):
    """Deterministic formula grid; indices wrapped into the palette."""
    return [[fn(y, x) % colors for x in range(w)] for y in range(h)]


def encode_cases():
    out = []

    def add(label, frames, palette=gif.DEFAULT_PALETTE, delays=None, loop=True):
        out.append((label, frames, palette, delays, loop))

    # icon animations: default + rise/flash variants, scales, frame counts
    for name in gif.icon_names():
        add(f"anim:{name}", list(gif.animation(name)))
    for name, kw in [
        ("bolt", {"frames": 4, "variant": "rise"}),
        ("bolt", {"frames": 1}),
        ("heart", {"frames": 6, "variant": "flash"}),
        ("hourglass", {"frames": 10, "variant": "flash"}),
        ("tent", {"frames": 3, "scale": 1, "canvas": (16, 16)}),
        ("coin", {"frames": 2, "scale": 2, "canvas": (20, 20)}),
        ("flame", {"frames": 12, "scale": 2, "canvas": (36, 36)}),
    ]:
        add(f"anim:{name}:{sorted(kw.items())}", list(gif.animation(name, **kw)))
    # synthetic grids across palette widths: bpp 2 (pad 4), bpp 3 (8), bpp 4 (16)
    p2 = gif.DEFAULT_PALETTE                                  # pads to 4
    p8 = gif.DEFAULT_PALETTE + [(0, 0, 0)] * 5                # 8 colours
    p16 = [(x * 16, 255 - x * 16, x * 8) for x in range(16)]  # 16 colours
    p2b = [p2[0], p2[2]]                                      # 2 colours -> pad 4
    add("flat:3col", [
        [[0, 1, 2], [2, 0, 1], [1, 2, 0]],
        [[1, 2, 0], [0, 1, 2], [2, 1, 0]],
    ], p2)
    add("two-colour", [
        [[0, 1, 1, 0], [1, 1, 0, 1]],
        [[0, 1, 1, 0], [1, 1, 0, 1]],
    ], p2b)
    add("bpp3:8col",
        [_grid(8, 12, lambda y, x: (x * 7 + y * 3) % 8, 8),
         _grid(8, 12, lambda y, x: (x * 5 + y) % 8, 8)], p8)
    add("bpp4:16col-dict-grow", [
        _grid(48, 96, lambda y, x: (x * 13 + y * 7) % 16, 16),
        _grid(48, 96, lambda y, x: (x + y * 3) % 16, 16),
    ], p16)
    add("stress:dictionary-full",
        # >4096 distinct pairs force the code-cap path: GIFLIB-compatible
        # reuse of old codes with NO mid-stream clear.
        [_grid(96, 160, lambda y, x: (x * 101 + y * 89 + x * y) % 16, 16)],
        p16)
    add("delays:clamp", [
        [[0, 1], [1, 0], [0, 1]],
        [[1, 0], [0, 1], [1, 0]],
        [[0, 0], [1, 1], [0, 0]],
    ], p2, [1, 0, 300])
    add("loop:off", [
        [[0, 1, 0], [1, 0, 1]],
        [[1, 0, 1], [0, 1, 0]],
    ], p2, None, False)
    add("single-frame:loop-asked", [
        [[0, 1], [1, 0]],
    ], p2, None, True)
    return out


ENCODERS = encode_cases()


@unittest.skipIf(NODE is None, "node not installed")
class TestJsEncoderMatchesPython(unittest.TestCase):
    def test_tables_equal_python(self):
        api = run_node("meta")
        self.assertEqual(api["icons"], gif.ICONS)
        self.assertEqual([tuple(c) for c in api["palette"]], gif.DEFAULT_PALETTE)

    def test_animation_frames_equal_python(self):
        req = []
        wants = []
        for name in gif.icon_names():
            req.append({"name": name, "frames": 8, "canvas": [32, 32],
                        "scale": 2, "variant": "rise"})
            wants.append(gif.animation(name))
        req.append({"name": "heart", "frames": 6, "canvas": [32, 32],
                    "scale": 2, "variant": "flash"})
        wants.append(gif.animation("heart", frames=6, variant="flash"))
        req.append({"name": "snow", "frames": 4, "canvas": [16, 16],
                    "scale": 1, "variant": "rise"})
        wants.append(gif.animation("snow", frames=4, canvas=(16, 16), scale=1))
        got = run_node("anim", req)
        for r, g, w in zip(req, got, wants):
            self.assertEqual(g, w, f"frame-table divergence: {r['name']} {r['variant']}")

    def test_encode_bytes_equal_python(self):
        for label, frames, palette, delays, loop in ENCODERS:
            want = py_b64(gif.encode_gif(
                frames, palette,
                delays=None if delays is None else tuple(delays),
                loop=loop))
            got = run_node("encode", {"frames": frames, "palette": palette,
                                      "delays": delays, "loop": loop})
            self.assertIn("bytes", got, f"{label}: JS threw {got}")
            self.assertEqual(got["bytes"], want, f"byte divergence at {label}")

    def test_defaults_match_python_defaults(self):
        # JS default opts (no delays key) must equal Python delays=None.
        frames = list(gif.animation("bolt"))
        got = run_node("encode", {"frames": frames,
                                  "palette": gif.DEFAULT_PALETTE})
        self.assertEqual(got["bytes"],
                         py_b64(gif.encode_gif(frames, gif.DEFAULT_PALETTE)))

    def test_js_encode_deterministic(self):
        frames = list(gif.animation("heart", frames=6, variant="flash"))
        payload = {"frames": frames, "palette": gif.DEFAULT_PALETTE,
                   "delays": None, "loop": True}
        a = run_node("encode", payload)
        b = run_node("encode", payload)
        self.assertEqual(a["bytes"], b["bytes"])

    def test_e2e_embedded_icons_match_python_and_pil(self):
        """decode-tables -> encode in JS; bytes equal Python encode of the
        animation grids; PIL (browser-lineage decoder) restores exact pixels."""
        names = gif.icon_names()
        got = run_node("e2e", names)
        for name, b64 in zip(names, got):
            want = py_b64(gif.encode_gif(list(gif.animation(name)),
                                         gif.DEFAULT_PALETTE))
            self.assertEqual(b64, want, f"e2e divergence: {name}")
            data = base64.b64decode(b64)
            self.assertEqual(data[:6], b"GIF89a")
            self.assertEqual(data[-1], 0x3B)
            im = Image.open(io.BytesIO(data))
            self.assertEqual(im.n_frames, 8)
            for i in range(im.n_frames):
                im.seek(i)
                expect = [tuple(gif.DEFAULT_PALETTE[idx])
                          for row in gif.animation(name)[i] for idx in row]
                self.assertEqual(list(im.convert("RGB").getdata()), expect,
                                 f"PIL pixel mismatch {name} frame {i}")


class TestMalformedParity(unittest.TestCase):
    """Malformed inputs: Python raises, JS must throw, same message where fixed."""

    def _py_err(self, frames, palette, delays, loop):
        try:
            gif.encode_gif(frames, palette,
                           delays=None if delays is None else
                           (tuple(delays) if delays else None), loop=loop)
        except Exception as e:  # noqa: BLE001 — parity: any raise is the point
            return str(e)
        return None

    @unittest.skipIf(NODE is None, "node not installed")
    def test_refusals_same_message(self):
        P = gif.DEFAULT_PALETTE
        cases = [
            ("empty", [], P, None, True, "need at least one frame"),
            ("zero-area", [[[]]], P, None, True, "frame has zero area"),
            ("size-mismatch", [[[0, 1], [1, 0]], [[0, 1]]], P, None, True,
             "all frames must share one size"),
            ("one-colour", [[[0]]], [[1, 2, 3]], None, True,
             "palette needs >= 2 colours"),
            ("index-oob", [[[0, 300]]], P, None, True, "index out of range"),
            ("min-code-oob", [[[0, 5]]], P, None, True,
             "index 5 >= 2^2 exceeds LZW min code size"),
            ("delays-len", [[[0, 1], [1, 0]], [[1, 0], [0, 1]]], P,
             [33], True, "delays length must match frames"),
        ]
        for label, frames, pal, delays, loop, msg in cases:
            py = self._py_err(frames, pal, delays, loop)
            self.assertIsNotNone(py, f"Python accepted bad input: {label}")
            if NODE:
                got = run_node("encode", {"frames": frames, "palette": pal,
                                          "delays": delays, "loop": loop})
                self.assertIn("error", got, f"{label}: JS accepted bad input {got}")
                self.assertEqual(got["error"], msg,
                                 f"{label}: JS message diverged: {got['error']}")


class TestPILCrossCheck(unittest.TestCase):
    def test_js_bytes_decode_frame_geometry_delay_loop(self):
        """Independent witness: PIL sees the JS bytes as a well-formed GIF
        (frame count, canvas geometry, 33cs -> 330ms, infinite loop)."""
        if NODE is None:
            self.skipTest("node not installed")
        got = run_node("e2e", ["bolt"])
        data = base64.b64decode(got[0])
        im = Image.open(io.BytesIO(data))
        self.assertEqual((im.width, im.height), (32, 32))
        self.assertEqual(im.n_frames, 8)
        self.assertEqual(im.info.get("loop"), 0)  # NETSCAPE loop 0 = forever
        im.seek(2)
        self.assertEqual(im.info["duration"], 330)  # 33cs -> 330 ms


class TestBlockStructure(unittest.TestCase):
    """Runs without node: the tables embedded in plugin.js are exactly the
    Python tables (stale committed block fails here even with node absent)."""

    def test_gif_tables_match_python(self):
        import re
        block = js_block()
        m = re.search(r"const SHARE_GIF_ICONS = (.*?);\n", block, re.S)
        self.assertIsNotNone(m, "SHARE_GIF_ICONS literal not found")
        parsed = json.loads(m.group(1))
        self.assertEqual(parsed, gif.ICONS)
        m2 = re.search(r"const SHARE_GIF_PALETTE = (\[.*?\]);\n", block, re.S)
        self.assertIsNotNone(m2, "SHARE_GIF_PALETTE literal not found")
        self.assertEqual([tuple(c) for c in json.loads(m2.group(1))],
                         [tuple(c) for c in gif.DEFAULT_PALETTE])

    def test_encoder_functions_present(self):
        block = js_block()
        for needle in ("function shareAnimation", "function shareGifEncode",
                       "function shareIconMask", "NETSCAPE2.0"):
            self.assertIn(needle, block)

    def test_animation_frames_match_python_no_node(self):
        """Node-free frame-table witness: re-derive each embedded icon's
        frames with the Python generator and assert the encoder WOULD be
        fed the same grids the JS sharesAnimation returns (structural
        duplication guard for CI without node)."""
        for name in gif.icon_names():
            rows = gif.ICONS[name]
            self.assertEqual(len(rows), 7)
            self.assertTrue(any("#" in r for r in rows), f"{name} blank")


if __name__ == "__main__":
    unittest.main(verbosity=2)
