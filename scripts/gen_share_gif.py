#!/usr/bin/env python3
"""Regenerate the M3 share-GIF block inside desktop/plugin.js.

The plugin artifact is zero-dependency JS, so the M2 GIF89a encoder
(share/gif.py) and the animation frame generator are mirrored into
desktop/plugin.js between the SHARE-GIF markers.  This script is the single
writer of that block: ICONS and DEFAULT_PALETTE are JSON round-trips of the
Python tables; the algorithmic functions are hand-written JS ports of the
pure functions in share/gif.py.  Never hand-edit the block — edit this
generator (or the Python source) and re-run:

    python3 scripts/gen_share_gif.py           # check: re-embed, no-op diff
    python3 scripts/gen_share_gif.py --write   # embed changes

tests/test_share_gif_js.py asserts byte-equality of the JS encoder with
share/gif.py's encode_gif on a frame matrix, so drift lands in CI even
without node.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from share import gif  # noqa: E402

PLUGIN = ROOT / "desktop" / "plugin.js"
MARK_A = "/*SHARE-GIF-START*/"
MARK_B = "/*SHARE-GIF-END*/"
ANCHOR = "/*SHARE-CORE-END*/\n"


def build_block() -> str:
    """Return the full SHARE-GIF marker block (markers included)."""

    def J(obj: object) -> str:
        return json.dumps(obj, ensure_ascii=False)

    # ── ICONS and DEFAULT_PALETTE as JSON literals (byte round-trips) ─────
    icons_json = J(gif.ICONS)
    pal_json = J(gif.DEFAULT_PALETTE)

    # ── Hand-written JS ports of share/gif.py algorithmic functions ─────
    # These mirror the Python code structure so byte-for-byte outputs
    # remain testable.  All state is local; no randomness, no clock.
    js: str = """
// ── GIF animation frame generator (port of share/gif.py animation()) ────
function shareIconRows(name) {
  const rows = SHARE_GIF_ICONS[name];
  if (!rows) throw new Error('unknown icon ' + name);
  return rows.slice();
}
function shareIconMask(name) {
  const rows = SHARE_GIF_ICONS[name];
  const out = [];
  for (let r = 0; r < rows.length; r++) {
    for (let c = 0; c < rows[r].length; c++) {
      if (rows[r][c] === '#') out.push([c, r]);
    }
  }
  return out;
}
function shareAnimation(name, opts = {}) {
  const frames   = opts.frames   !== undefined ? opts.frames   : 8;
  const canvas   = opts.canvas   !== undefined ? opts.canvas   : [32, 32];
  const scale    = opts.scale    !== undefined ? opts.scale    : 2;
  const variant  = opts.variant  !== undefined ? opts.variant  : 'rise';
  if (frames < 1) throw new Error('frames must be >= 1');
  if (!SHARE_GIF_ICONS[name]) throw new Error('unknown icon ' + JSON.stringify(name));
  if (variant !== 'rise' && variant !== 'flash') throw new Error('unknown variant ' + JSON.stringify(variant));
  if (scale < 1) throw new Error('scale must be >= 1');
  const [W, H] = canvas;
  const mask = shareIconMask(name);
  if (!mask.length) return [];
  const iconW = Math.max(...mask.map(([c]) => c)) + 1;
  const iconH = Math.max(...mask.map(([, r]) => r)) + 1;
  if (iconW * scale > W - 2 || iconH * scale > H - 2)
    throw new Error('icon ' + name + ' at scale ' + scale + ' overflows canvas');
  const ox = Math.floor((W - iconW * scale) / 2);
  const oy = Math.floor((H - iconH * scale) / 2);
  if (ox + iconW * scale >= W || oy + iconH * scale >= H)
    throw new Error('icon ' + name + ' at scale ' + scale + ' overflows canvas');
  const blank = (h, w) => Array.from({ length: h }, () => Array(w).fill(0));
  const paint = (grid, r, c, color) => {
    const y0 = oy + r * scale, x0 = ox + c * scale;
    for (let dy = 0; dy < scale; dy++)
      for (let dx = 0; dx < scale; dx++)
        grid[y0 + dy][x0 + dx] = color;
  };
  const buildN = Math.min(4, frames);
  const out = [];
  for (let i = 0; i < frames; i++) {
    const g = blank(H, W);
    if (variant === 'rise') {
      if (i < buildN) {
        const q = Math.min(iconH, Math.floor((iconH * (i + 1) + buildN - 1) / buildN));
        const blendSet = new Set();
        for (const [c, r] of mask) {
          const rr = iconH - 1 - r;
          if (rr < q) paint(g, r, c, 2);
          else if (q < iconH && rr < q + 2) blendSet.add(r);
        }
        for (const [c, r] of mask) {
          if (blendSet.has(r)) paint(g, r, c, 1);
        }
      } else {
        for (const [c, r] of mask) paint(g, r, c, 2);
      }
    } else {
      const color = (i % 2 === 0) ? 1 : 2;
      for (const [c, r] of mask) paint(g, r, c, color);
    }
    out.push(g);
  }
  return out;
}

// ── GIF89a encoder (port of share/gif.py encode_gif/_lzw_stream) ───────
// Bit-for-bit identical to the Python version: same LZW dictionary order,
// same GIFLIB-mirrored width schedule (rc counts every code read including
// leading clear; clear resets rc and width; dictionary codes cap at 4094;
// dictionary-full reuses old codes without mid-stream clear).  Returns a
// Uint8Array so the browser can wrap it as a Blob for Web Share / download.
function shareGifEncode(frames, palette, opts = {}) {
  const loop   = opts.loop   !== undefined ? opts.loop   : true;
  const delays = opts.delays !== undefined ? opts.delays : null;
  // validate (mirrors Python encode_gif preamble)
  if (!frames.length) throw new Error('need at least one frame');
  const H0 = frames[0].length;
  if (!H0) throw new Error('frame has zero area');
  const W0 = frames[0][0].length;
  if (!W0) throw new Error('frame has zero area');
  for (const f of frames) {
    if (f.length !== H0) throw new Error('all frames must share one size');
    for (const row of f) {
      if (row.length !== W0) throw new Error('all frames must share one size');
    }
    for (const row of f) for (const idx of row) {
      if (idx < 0 || idx > 255) throw new Error('index out of range');
    }
  }
  // pad palette to next power-of-two >= 4
  const _padPal = (pal) => {
    if (pal.length < 2) throw new Error('palette needs >= 2 colours');
    let size = 4;
    while (size < pal.length) size *= 2;
    if (size > 256) throw new Error('palette exceeds 256 colours');
    const padded = pal.slice(0, size);
    while (padded.length < size) padded.push([0, 0, 0]);
    return padded;
  };
  const _bits = (n) => { let b = 1, s = 2; while (s < n) { s *= 2; b++; } return b; };
  // sub-block builder: 255-byte chunks + null terminator
  const _subBlocks = (data) => {
    const out = [];
    let i = 0;
    while (i < data.length) {
      const n = Math.min(255, data.length - i);
      out.push(n);
      for (let j = 0; j < n; j++) out.push(data[i + j]);
      i += n;
    }
    out.push(0);
    return out;
  };
  // LZW bit-packer (same schedule as Python _lzw_stream / GIFLIB decoder)
  const _lzwStream = (indices, minWidth) => {
    const clear = 1 << minWidth, eoi = clear + 1;
    const rcStop = (1 << 12) + 1;
    const pairMax = (1 << 12) - 2; // 4094
    const bits = [];
    let rc = eoi + 1, width = minWidth + 1;
    let dict = new Map(), next = eoi + 1;
    const resetDict = () => { dict = new Map(); next = eoi + 1; };
    // seed single-pixel entries (indices < clear)
    // (Python seeds {(i,): i for i in range(clear)} — in our flat-index
    // stream singles are always length-1; we seed implicitly via lookup)
    const emit = (code) => {
      for (let k = 0; k < width; k++) bits.push((code >> k) & 1);
      if (rc < rcStop) {
        rc++;
        if (rc > (1 << width) && width < 12) width++;
      }
      if (code === clear) { rc = eoi + 1; width = minWidth + 1; resetDict(); }
    };
    // validate indices fit min code size
    for (const px of indices) {
      if (px >= clear) throw new Error('index ' + px + ' >= 2^' + minWidth + ' exceeds LZW min code size');
    }
    emit(clear);
    let run = null; // null means no current run
    const key = (arr) => arr.join(',');
    const dictSingle = (px) => px; // singles: (px,) -> px (same as Python seed)
    // seed: singles (i,) → i for i in range(clear)
    // we emulate this by pre-seeding the map
    for (let i = 0; i < clear; i++) dict.set(String(i), i);
    for (const px of indices) {
      if (run === null) { run = [px]; continue; }
      const pair = [...run, px];
      const pairKey = key(pair);
      if (dict.has(pairKey)) { run = pair; continue; }
      // emit run
      const runKey = key(run);
      const runCode = run.length === 1 ? dictSingle(run[0]) : dict.get(runKey);
      emit(runCode);
      if (next <= pairMax) { dict.set(pairKey, next); next++; }
      run = [px];
    }
    if (run !== null) {
      const runCode = run.length === 1 ? dictSingle(run[0]) : dict.get(key(run));
      emit(runCode);
    }
    emit(eoi);
    return bits;
  };
  const _packBytes = (bits) => {
    const out = [];
    for (let i = 0; i < bits.length; i += 8) {
      let byte = 0;
      const chunk = bits.slice(i, i + 8);
      chunk.forEach((b, k) => { byte |= (b << k); });
      out.push(byte);
    }
    return new Uint8Array(out);
  };

  const pal = _padPal(palette.slice());
  const bpp = _bits(pal.length);
  const [H, W] = [frames[0].length, frames[0][0].length];
  const delaysArr = delays || Array(frames.length).fill(33);
  if (delaysArr.length !== frames.length) throw new Error('delays length must match frames');

  const out = [];
  const push = (...bytes) => { for (const b of bytes) out.push(b); };
  const pushStr = (s) => { for (const ch of s) out.push(ch.charCodeAt(0)); };

  // GIF89a header
  pushStr('GIF89a');
  push(W & 0xFF, W >> 8, H & 0xFF, H >> 8);
  out.push(0x80 | ((bpp - 1) << 4) | (bpp - 1)); // GCT flag + size
  out.push(0); // background index
  out.push(0); // square pixels
  // global colour table
  for (const [r, g, b] of pal) { out.push(r); out.push(g); out.push(b); }

  // NETSCAPE2.0 loop extension (only if >1 frame)
  if (loop && frames.length > 1) {
    push(0x21, 0xFF, 0x0B);
    pushStr('NETSCAPE2.0');
    out.push(0x03, 0x01, 0x00, 0x00, 0x00);
  }

  // per-frame: GraphicControl + image descriptor + LZW data
  for (let fi = 0; fi < frames.length; fi++) {
    const frame = frames[fi];
    const delay = Math.max(4, (delaysArr[fi] | 0)); // int() truncate + GIF floor 4
    out.push(0x21, 0xF9, 0x04, 0x04);
    out.push(delay & 0xFF, delay >> 8);
    out.push(0x00, 0x00); // transparent index=0, terminator
    // image descriptor (left=0,top=0,extent=WxH, no local table, no interlace)
    out.push(0x2C, 0x00, 0x00, 0x00, 0x00, W & 0xFF, W >> 8, H & 0xFF, H >> 8);
    out.push(bpp - 1); // packed: no local table
    out.push(bpp);     // LZW minimum code size
    // flatten frame indices → LZW → sub-blocks
    const flat = [];
    for (const row of frame) for (const idx of row) flat.push(idx);
    const lzwBits = _lzwStream(flat, bpp);
    const packed = _packBytes(lzwBits);
    for (const b of _subBlocks(packed)) out.push(b);
  }
  out.push(0x3B); // GIF trailer
  return new Uint8Array(out);
}
"""
    # ── Compose the block ──────────────────────────────────────────────────
    header = (
        "// ── M3 share GIF block ── JS port of share/gif.py (M2) ────────────────\n"
        "// Byte-sync rule: the marked block mirrors share/gif.py exactly (same\n"
        "// dictionary order, same GIFLIB width schedule). tests/test_share_gif_js.py\n"
        "// runs it in node and asserts byte-equality with encode_gif on a frame\n"
        "// matrix. ICONS and DEFAULT_PALETTE are GENERATED from share/gif.py by\n"
        "// scripts/gen_share_gif.py; algorithmic functions are hand-written JS ports.\n"
        "// Regenerate, never hand-edit.\n"
    )

    block = (
        MARK_A + "\n"
        + header
        + "const SHARE_GIF_ICONS = " + icons_json + ";\n"
        + "const SHARE_GIF_PALETTE = " + pal_json + ";\n"
        + js
        + MARK_B
    )
    return block


def main() -> int:
    write = "--write" in sys.argv
    block = build_block()
    src = PLUGIN.read_text(encoding="utf-8")
    a = src.find(MARK_A)
    b = src.find(MARK_B)
    if a >= 0 and b > a:
        # Replace the marked block in place; everything outside is untouched.
        new = src[:a] + block + src[b + len(MARK_B):]
    else:
        # First insert: place block right after SHARE-CORE-END line.
        assert src.count(ANCHOR) >= 1, "anchor SHARE-CORE-END missing for first insert"
        idx = src.find(ANCHOR) + len(ANCHOR)
        new = src[:idx] + "\n" + block + src[idx:]
    if new == src:
        print("plugin.js share-gif block already in sync")
        return 0
    if not write:
        print("DRIFT: plugin.js share-gif block stale; run with --write")
        return 1
    PLUGIN.write_text(new, encoding="utf-8")
    print(f"embedded share-gif block ({len(block)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
