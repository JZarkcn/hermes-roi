#!/usr/bin/env python3
"""Regenerate the M3 share core block inside desktop/plugin.js.

The plugin artifact is zero-dependency JS, so the M1 render core
(share/render.py) is mirrored into desktop/plugin.js between the
SHARE-CORE markers. This script is the single writer of that block:
tables are JSON round-trips of the Python tables; captions mirror
share/copy.py (M14 — formerly extracted from proposal §4b). Never hand-edit the block —
edit this generator (or the Python core) and re-run:

    python3 scripts/gen_share_core.py           # check: re-embed, no-op diff
    python3 scripts/gen_share_core.py --write   # embed changes

tests/test_share_plugin_sync.py asserts byte-equality of the JS output with
share/render.py on a case matrix, so drift lands in CI even without node.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from share import render  # noqa: E402
from share import gif  # noqa: E402  (ICONS 7x7 + HERO_ICONS 12x12, inlined)
from share import copy as share_copy  # noqa: E402  (M14 captions, inlined)
from share import cjk_bulk  # noqa: E402  (M16 packed CJK glyphs, inlined)

PLUGIN = ROOT / "desktop" / "plugin.js"
MARK_A = "/*SHARE-CORE-START*/"
MARK_B = "/*SHARE-CORE-END*/"
ANCHOR = "const tierRGB = (t) => TIER_RGB[t] || TIER_RGB.unknown;\n"


def build_block() -> str:
    def J(obj: object, indent: bool = False) -> str:
        return json.dumps(obj, ensure_ascii=False, indent=0 if indent else None)

    funcs = """
let SHARE_BULK_INDEX = null;
const SHARE_BULK_CACHE = new Map();
const SHARE_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function shareBulkGlyph(ch) {
  if (SHARE_BULK_INDEX === null) {
    SHARE_BULK_INDEX = new Map();
    let i = 0;
    for (const c of SHARE_CJK_BULK_CHARS) SHARE_BULK_INDEX.set(c, i++);
  }
  const i = SHARE_BULK_INDEX.get(ch);
  if (i === undefined) return null;
  let got = SHARE_BULK_CACHE.get(ch);
  if (!got) {
    const bits = [];
    for (const k of SHARE_CJK_BULK_BITS.slice(21 * i, 21 * i + 21)) {
      const v = SHARE_B64.indexOf(k);
      for (let b = 5; b >= 0; b--) bits.push((v >> b) & 1);
    }
    got = [];
    for (let r = 0; r < 11; r++) {
      let row = "";
      for (let c = 0; c < 11; c++) row += bits[r * 11 + c] ? "#" : ".";
      got.push(row);
    }
    SHARE_BULK_CACHE.set(ch, got);
  }
  return got;
}
function shareCell(ch) {
  let k = Object.prototype.hasOwnProperty.call(SHARE_CJK_NORM, ch) ? SHARE_CJK_NORM[ch] : ch;
  if (k >= "a" && k <= "z") k = k.toUpperCase();
  return (Object.prototype.hasOwnProperty.call(SHARE_GLYPHS, k) && SHARE_GLYPHS[k])
    || (Object.prototype.hasOwnProperty.call(SHARE_CJK_GLYPHS, k) && SHARE_CJK_GLYPHS[k])
    || shareBulkGlyph(k) || SHARE_FALLBACK;
}
function shareGlyphSet(ch) {
  const out = [];
  const rows = shareCell(ch);
  for (let r = 0; r < rows.length; r++) {
    const rowstr = rows[r];
    for (let c = 0; c < rowstr.length; c++) if (rowstr[c] === "#") out.push([c, r]);
  }
  return out;
}
function shareRunHeight(text) {
  let m = 0;
  for (const ch of text) m = Math.max(m, shareCell(ch).length);
  return m;
}
function shareTextMetrics(text) {
  if (!text) return [0, 0];
  let w = 0;
  for (const ch of text) w += shareCell(ch)[0].length + 1;
  return [w - 1, shareRunHeight(text)];
}
function shareCjkPx(scale) {
  return Math.max(1, Math.floor((scale * 3 + 2) / 5));
}
function shareMixedMetrics(text, scale) {
  if (!text) return [0, 0];
  let w = 0, hgt = 0, last = "";
  for (const ch of text) {
    const rows = shareCell(ch);
    const s = rows.length > 5 ? shareCjkPx(scale) : scale;
    w += (rows[0].length + 1) * s;
    hgt = Math.max(hgt, rows.length * s);
    last = ch;
  }
  return [w - (shareCell(last).length > 5 ? shareCjkPx(scale) : scale), hgt];
}
function shareRenderMixed(text, x, y, opts = {}) {
  const color = opts.color !== undefined ? opts.color : "#e8e8e8";
  const scale = opts.scale !== undefined ? opts.scale : 1;
  const rh = shareMixedMetrics(text, scale)[1];
  const parts = [];
  let pen = x;
  for (const ch of text) {
    const rows = shareCell(ch);
    const s = rows.length > 5 ? shareCjkPx(scale) : scale;
    const top = y + Math.floor((rh - rows.length * s) / 2);
    for (const [c, r] of shareGlyphSet(ch)) parts.push(`M${pen + c * s} ${top + r * s}h${s}v${s}h-${s}z`);
    pen += (rows[0].length + 1) * s;
  }
  if (!parts.length) return "";
  return `<path d="${parts.join(" ")}" fill="${color}"/>`;
}
function shareRenderText(text, x, y, opts = {}) {
  const color = opts.color !== undefined ? opts.color : "#e8e8e8";
  const scale = opts.scale !== undefined ? opts.scale : 1;
  const rh = shareRunHeight(text);
  const parts = [];
  let pen = 0;
  for (const ch of text) {
    const rows = shareCell(ch);
    const off = Math.floor((rh - rows.length) / 2);
    for (const [c, r] of shareGlyphSet(ch)) {
      const px = x + (pen + c) * scale;
      const py = y + (off + r) * scale;
      parts.push(`M${px} ${py}h${scale}v${scale}h-${scale}z`);
    }
    pen += rows[0].length + 1;
  }
  if (!parts.length) return "";
  return `<path d="${parts.join(" ")}" fill="${color}"/>`;
}
function shareWatermarkText(username, version = SHARE_VERSION) {
  const user = username.trim().replace(/^@+/, "") || "user";
  return `@${user} · Hermes ROI v${version} · by @Jzarkcn`;
}
function shareRenderWatermark(username, width, opts = {}) {
  const version = opts.version !== undefined ? opts.version : SHARE_VERSION;
  const color = opts.color !== undefined ? opts.color : "#9a9a9a";
  const scale = opts.scale !== undefined ? opts.scale : 1;
  let x = opts.x;
  const text = shareWatermarkText(username, version);
  if (x === undefined || x === null) {
    const [w] = shareMixedMetrics(text, scale);
    x = Math.floor((width - w) / 2);
  }
  const y = opts.y;
  const svg = `<g id="watermark">${shareRenderMixed(text, x, y, { color, scale })}</g>`;
  return [svg, y + 7 * scale];
}
function shareFitScale(text, maxW, cap) {
  const [w1] = shareTextMetrics(text);
  if (w1 === 0) return cap;
  return Math.max(1, Math.min(cap, Math.floor(maxW / w1)));
}
function shareHasCjk(text) {
  for (const ch of text) if (shareCell(ch).length > 5) return true;
  return false;
}
function shareWrapChunk(chunk, budget) {
  if (shareTextMetrics(chunk)[0] <= budget) return [chunk];
  if (chunk.trim().includes(" ")) {
    const lines = [];
    let cur = "";
    for (const wd of chunk.split(" ")) {
      const cand = `${cur} ${wd}`.trim();
      if (cur && shareTextMetrics(cand)[0] > budget) { lines.push(cur); cur = wd; }
      else cur = cand;
    }
    if (cur) lines.push(cur);
    return lines;
  }
  const lines = [];
  let cur = "";
  for (const ch of chunk) {
    const cand = cur + ch;
    if (cur && shareTextMetrics(cand)[0] > budget) { lines.push(cur); cur = ch; }
    else cur = cand;
  }
  if (cur) lines.push(cur);
  return lines;
}
const SHARE_NO_LINE_START = new Set(Array.from("，。、！？：；…）」』》,.!?:;)"));
function shareRstrip(s) { return s.replace(/\\s+$/, ""); }
function shareWrapMixed(text, maxPx, scale) {
  const tokens = [];
  let word = "";
  for (const ch of text) {
    if (shareCell(ch).length > 5 || ch === " ") {
      if (word) { tokens.push(word); word = ""; }
      tokens.push(ch);
    } else word += ch;
  }
  if (word) tokens.push(word);
  const lines = [];
  let cur = "";
  for (const t of tokens) {
    const cand = cur + t;
    if (cur && SHARE_NO_LINE_START.has(t)) { cur = cand; continue; }
    if (cur && shareMixedMetrics(shareRstrip(cand), scale)[0] > maxPx) {
      lines.push(shareRstrip(cur));
      cur = t === " " ? "" : t;
    } else cur = cand;
  }
  if (cur.trim()) lines.push(shareRstrip(cur));
  return lines;
}
function shareBalanced(wrap, text, width, ...rest) {
  const lines = wrap(text, width, ...rest);
  if (lines.length < 2) return lines;
  let lo = 1, hi = width;
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (wrap(text, mid, ...rest).length <= lines.length) hi = mid;
    else lo = mid + 1;
  }
  return wrap(text, lo, ...rest);
}
function shareHeroLines(text, maxW, cap) {
  text = text.trim();
  if (!text) return [[], cap];
  const chunks = [];
  let head = text;
  const sep = head.indexOf(" · ");
  if (sep >= 0) {
    chunks.push(head.slice(0, sep).trim());
    head = head.slice(sep + 3);
  }
  for (const part of head.split("·")) {
    for (const raw of part.split(". ")) {
      let chunk = raw.trim();
      if (!chunk) continue;
      if (!chunk.endsWith(".") && !shareHasCjk(chunk)) chunk += ".";
      chunks.push(chunk);
    }
  }
  if (!chunks.length) return [[], cap];
  const fit = (ln) => Math.min(cap, Math.max(1, Math.floor(maxW / shareTextMetrics(ln)[0])));
  const singles = chunks.map(fit);
  if (Math.min(...singles) >= SHARE_HERO_MIN_SCALE) return [chunks, Math.min(...singles)];
  const wrapped = [];
  for (const c of chunks) wrapped.push(...shareWrapChunk(c, Math.floor(maxW / cap)));
  if (wrapped.length > 4) return [chunks, Math.min(...singles)];
  return [wrapped, Math.min(...wrapped.map(fit))];
}
function shareHeroIconRows(name) {
  return SHARE_HERO_ICONS[name] || SHARE_ICONS[name] || SHARE_ICONS.sprout;
}
function shareHeroIconBox(spec, name) {
  const g = shareHeroIconRows(name).length;
  const scale = Math.max(1, Math.floor(spec.icon_px / g));
  return [scale, g * scale];
}
function shareRenderIcon(name, x, y, opts = {}) {
  const scale = opts.scale !== undefined ? opts.scale : 1;
  const color = opts.color !== undefined ? opts.color : SHARE_WHITE;
  const rows = opts.rows || (opts.hero ? shareHeroIconRows(name) : (SHARE_ICONS[name] || SHARE_ICONS.sprout));
  const parts = [];
  for (let r = 0; r < rows.length; r++) {
    const rowstr = rows[r];
    for (let c = 0; c < rowstr.length; c++) {
      if (rowstr[c] === "#") {
        const px = x + c * scale, py = y + r * scale;
        parts.push(`M${px} ${py}h${scale}v${scale}h-${scale}z`);
      }
    }
  }
  if (!parts.length) return "";
  return `<path d="${parts.join(" ")}" fill="${color}"/>`;
}
function shareAnimFrameState(frame, nNumbers) {
  if (frame === null || frame === undefined) return { stat: 0, pose: 0, lit: true };
  const n = Math.max(1, nNumbers);
  return { stat: Math.floor(frame / SHARE_ANIM_HOLD) % n, pose: frame % SHARE_ANIM_POSES,
    lit: Math.floor(frame / 4) % 2 === 0 };
}
function shareAnimFrameCount(nNumbers) {
  return SHARE_ANIM_HOLD * Math.max(1, nNumbers);
}
function shareRot180(rows) {
  return rows.slice().reverse().map((r) => Array.from(r).reverse().join(""));
}
function shareRot90(rows) {
  const n = rows.length;
  const out = [];
  for (let c = 0; c < rows[0].length; c++) {
    let s = "";
    for (let r = 0; r < n; r++) s += rows[n - 1 - r][c];
    out.push(s);
  }
  return out;
}
function shareShiftRows(rows, lo, hi, dx) {
  return rows.map((r, i) => {
    if (lo <= i && i < hi && dx > 0) return (".".repeat(dx) + r).slice(0, r.length);
    if (lo <= i && i < hi && dx < 0) return r.slice(-dx) + ".".repeat(-dx);
    return r;
  });
}
function shareHeroPose(name, k) {
  const base = shareHeroIconRows(name);
  k = ((k % SHARE_ANIM_POSES) + SHARE_ANIM_POSES) % SHARE_ANIM_POSES;
  if (name === "trophy") {
    const dy = [0, -1, -2, -1, 0, 0, 0, 0][k];
    const glints = { 1: [-3, 1], 2: [-3, 1], 3: [14, 0], 4: [14, 0], 5: [13, 7], 6: [13, 7] };
    let sparks = [];
    if (glints[k]) {
      const [gx, gy] = glints[k];
      sparks = [[gx, gy - 1], [gx - 1, gy], [gx, gy], [gx + 1, gy], [gx, gy + 1]];
    }
    return [base, 0, dy, sparks];
  }
  if (name === "hourglass") {
    const top = SHARE_HOURGLASS_POSES.top, mid = SHARE_HOURGLASS_POSES.mid;
    const bot = shareRot180(top);
    const seq = [mid, mid, bot, bot, bot, top, top, top];
    return [seq[k], 0, 0, []];
  }
  if (name === "snail") {
    let ground = "";
    for (let c = 0; c < 12; c++) ground += (c + 2 * k) % 8 === 3 ? "#" : ".";
    let rows = base.slice(0, 11).concat([ground]);
    if (k >= 2 && k <= 5) {
      rows = rows.map((r, i) => (4 <= i && i <= 10)
        ? r.slice(0, 10) + (i >= 9 ? "##" : "..") + r.slice(10) : r + "..");
      rows[3] = rows[3].slice(0, 12) + "#.";
    }
    return [rows, 0, 0, []];
  }
  if (name === "skull") {
    if (Math.floor(k / 2) % 2) return [base.slice(0, 9).concat([".".repeat(12), ".".repeat(12)], base.slice(9, 11)), 0, 0, []];
    return [base, 0, 0, []];
  }
  if (name === "sprout") {
    const sway = [0, 0, 1, 1, 0, 0, -1, -1][k];
    return [shareShiftRows(base, 0, 6, sway), 0, 0, []];
  }
  return [base, 0, 0, []];
}
function shareCardStats(tier, opts = {}) {
  const zh = !!opts.zh;
  if (tier === "LV1") {
    const r = String(opts.netRoi || "").replace(/^\\++/, "");
    if (!r || r.startsWith("-")) return [];
    return [[zh ? "净赚" : "NET PROFIT", `+${r}%`]];
  }
  if (tier === "unknown") return [[zh ? "状态" : "STATUS", zh ? "预热中" : "WARMING UP"]];
  if (!["LV2", "LV3", "LV4"].includes(tier)) return [];
  const d = opts.daysLeft, yr = opts.paybackYear;
  const okDays = Number.isInteger(d) && d >= 0;
  const okYear = Number.isInteger(yr);
  if (okDays && okYear) {
    return [[zh ? "剩余天数" : "DAYS LEFT", String(d)], [zh ? "回本年份" : "PAYBACK YEAR", String(yr)]];
  }
  if (tier === "LV4") return [[zh ? "回本年份" : "PAYBACK YEAR", "????"]];
  return [];
}
function shareCorners(w, h, color) {
  return [
    [3, 3, 16, 3], [3, 3, 3, 16],
    [w - 19, 3, 16, 3], [w - 6, 3, 3, 16],
    [3, h - 6, 16, 3], [3, h - 19, 3, 16],
    [w - 19, h - 6, 16, 3], [w - 6, h - 19, 3, 16],
  ].map(([x, y, ww, hh]) => `<rect x="${x}" y="${y}" width="${ww}" height="${hh}" fill="${color}"/>`).join("");
}
function shareLadderLabelScale(labels, width, node, cap = 3) {
  const step = Math.floor((width - node) / 3);
  let s = cap;
  while (s > 1 && Math.max(...labels.map((t) => shareMixedMetrics(t, s)[0])) > step - 16) s -= 1;
  return s;
}
function shareLadderLabelHeight(labels, scale) {
  return Math.max(...labels.map((t) => shareMixedMetrics(t, scale)[1]));
}
function shareRenderLadder(tier, x, y, width, opts = {}) {
  const node = opts.node !== undefined ? opts.node : 32;
  const labelScale = opts.labelScale !== undefined ? opts.labelScale : 3;
  const marker = opts.marker !== undefined ? opts.marker : "YOU";
  const labels = opts.labels || SHARE_LADDER_ORDER;
  const ms = opts.markerScale !== undefined && opts.markerScale !== null ? opts.markerScale : labelScale;
  const lit = opts.lit !== undefined ? opts.lit : true;
  const hexc = SHARE_TIER_HEX[tier] || SHARE_TIER_HEX.unknown;
  const idx = SHARE_LADDER_ORDER.indexOf(tier);
  const step = Math.floor((width - node) / 3);
  const xs = [0, 1, 2, 3].map((i) => x + i * step);
  const cy = y + Math.floor(node / 2);
  const markerH = marker ? shareMixedMetrics(marker, ms)[1] : 0;
  const half = Math.floor(node / 2);
  const parts = [];
  parts.push(`<rect x="${xs[0] + half}" y="${cy - 1}" width="${xs[3] + half - xs[0] - half}" height="3" fill="${SHARE_LADDER_TRACK}"/>`);
  for (let i = 0; i < 4; i++) {
    const nx = xs[i];
    if (i === idx) {
      parts.push(`<rect x="${nx - 7}" y="${y - 7}" width="${node + 14}" height="${node + 14}" fill="none" stroke="${hexc}" stroke-width="3"/>`);
      if (lit) parts.push(`<rect x="${nx}" y="${y}" width="${node}" height="${node}" fill="${hexc}"/>`);
      else parts.push(`<rect x="${nx}" y="${y}" width="${node}" height="${node}" fill="none" stroke="${hexc}" stroke-width="3"/>`);
    } else {
      parts.push(`<rect x="${nx}" y="${y}" width="${node}" height="${node}" fill="none" stroke="${SHARE_LADDER_DIM}" stroke-width="3"/>`);
    }
    const lab = labels[i];
    const [lw] = shareMixedMetrics(lab, labelScale);
    let lx = nx + Math.floor((node - lw) / 2);
    lx = Math.max(x, Math.min(lx, x + width - lw));
    parts.push(shareRenderMixed(lab, lx, y + node + 16, { color: i === idx ? hexc : SHARE_MUTED, scale: labelScale }));
  }
  if (idx >= 0 && marker) {
    const [mw] = shareMixedMetrics(marker, ms);
    let mx = xs[idx] + Math.floor((node - mw) / 2);
    mx = Math.max(x, Math.min(mx, x + width - mw));
    parts.push(shareRenderMixed(marker, mx, y - 28 - markerH, { color: hexc, scale: ms }));
  }
  const total = 28 + markerH + 10 + node + 16 + shareLadderLabelHeight(labels, labelScale);
  return [`<g id="ladder">${parts.join("")}</g>`, total];
}
function shareRenderCard(platform, opts = {}) {
  const spec = SHARE_PLATFORMS[platform];
  const w = spec.width, h = spec.height, sx = spec.safe_x, sy = spec.safe_y;
  const tier = opts.tier || "";
  const hexc = SHARE_TIER_HEX[tier] || SHARE_TIER_HEX.unknown;
  const icon = opts.icon || SHARE_TIER_ICON[tier] || "sprout";
  const roast = (opts.roast || "").toUpperCase().split("—").join("-");
  const zh = platform === "xhs";
  const wide = !!spec.wide;
  const maxw = w - 2 * sx;
  const version = opts.version !== undefined ? opts.version : SHARE_VERSION;
  const username = opts.username || "";
  const stats = opts.stats || [];
  const frame = opts.frame === undefined ? null : opts.frame;
  let recovery = opts.recovery || "";
  const defs = `<defs><linearGradient id="wash" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${hexc}" stop-opacity="0.32"/><stop offset="0.62" stop-color="${hexc}" stop-opacity="0.10"/><stop offset="1" stop-color="#101216" stop-opacity="0"/></linearGradient></defs>`;
  const parts = [
    defs,
    `<rect width="${w}" height="${h}" fill="#101216"/>`,
    `<rect width="${w}" height="${h}" fill="url(#wash)"/>`,
    `<rect x="3" y="3" width="${w - 6}" height="${h - 6}" fill="none" stroke="${hexc}" stroke-opacity="0.55" stroke-width="3"/>`,
    shareCorners(w, h, hexc),
  ];
  const tallId = !wide;
  const badge = tallId ? 72 : 56, bx = sx, by = sy;
  const tag = (Object.prototype.hasOwnProperty.call(SHARE_TIER_TAG, tier) ? SHARE_TIER_TAG[tier] : tier) || "";
  parts.push(`<rect x="${bx}" y="${by}" width="${badge}" height="${badge}" fill="${hexc}"/>`);
  const bis = tallId ? 4 : 3;
  parts.push(shareRenderIcon(icon, bx + Math.floor((badge - 12 * bis) / 2), by + Math.floor((badge - 12 * bis) / 2),
    { scale: bis, color: "#101216", hero: true }));
  let ox = bx + badge + 18;
  if (tallId) {
    if (tag) {
      parts.push(shareRenderText(tag, ox, by + Math.floor((badge - 35) / 2), { color: hexc, scale: 7 }));
      ox += (Array.from(tag).length * 6 - 1) * 7 + 24;
    }
    const sepAt = SHARE_OVERLINE.indexOf(" · ");
    const name = sepAt >= 0 ? SHARE_OVERLINE.slice(0, sepAt) : SHARE_OVERLINE;
    const rest = sepAt >= 0 ? SHARE_OVERLINE.slice(sepAt + 3) : "";
    parts.push(shareRenderText(name, ox, by + 12, { color: SHARE_WHITE, scale: 5 }));
    parts.push(shareRenderText(rest, ox, by + 12 + 25 + 8, { color: SHARE_MUTED, scale: 4 }));
  } else {
    if (tag) {
      parts.push(shareRenderText(tag, ox, by + 18, { color: hexc, scale: 4 }));
      ox += (Array.from(tag).length * 6 - 1) * 4 + 18;
    }
    parts.push(shareRenderText(SHARE_OVERLINE, ox, by + 20, { color: SHARE_MUTED, scale: 3 }));
  }
  let y = by + badge + 26;
  const headline = (opts.headline || "").split(" — ").join(" · ").split("—").join("-");
  let hcap = spec.hero_cap;
  if (shareHasCjk(headline) && spec.hero_cap_cjk !== undefined) hcap = spec.hero_cap_cjk;
  let [hero, hs] = shareHeroLines(headline, maxw, hcap);
  if (wide) {
    const budget = 2 * 5 * hcap + 2 * hcap;
    for (let cap = hcap; cap > 4; cap--) {
      [hero, hs] = shareHeroLines(headline, maxw, cap);
      let used = 2 * hs * (hero.length - 1);
      for (const ln of hero) used += shareRunHeight(ln) * hs;
      if (used <= budget) break;
    }
  } else if (hero.length > 2 && !shareHasCjk(headline)) {
    for (let cap = hcap - 1; cap > 8; cap--) {
      const [h2, s2] = shareHeroLines(headline, maxw, cap);
      if (h2.length <= 2) { hero = h2; hs = s2; break; }
    }
  }
  for (const ln of hero) {
    parts.push(shareRenderText(ln, sx, y, { color: SHARE_WHITE, scale: hs }));
    y += shareRunHeight(ln) * hs + 2 * hs;
  }
  if (hero.length) y -= 2 * hs;
  const widest = Math.max(0, ...hero.map((ln) => shareTextMetrics(ln)[0]));
  parts.push(`<rect x="${sx}" y="${y + 8}" width="${Math.max(widest * hs, 60)}" height="6" fill="${hexc}"/>`);
  y = y + 8 + 6 + 24;
  const tall = !wide;
  if (roast && shareHasCjk(roast)) {
    let rs = spec.roast_cap;
    let rlines = shareWrapMixed(roast, maxw, rs);
    while (rlines.length > 3 && rs > 3) { rs -= 1; rlines = shareWrapMixed(roast, maxw, rs); }
    rlines = shareBalanced(shareWrapMixed, roast, maxw, rs);
    for (const ln of rlines) {
      const lh = shareMixedMetrics(ln, rs)[1];
      parts.push(shareRenderMixed(ln, sx, y, { color: hexc, scale: rs }));
      y += lh + 2 * rs;
    }
    y += 24 - 2 * rs;
  } else if (roast) {
    const rcap = spec.roast_cap;
    const maxLines = tall ? 4 : 3;
    let rs = rcap;
    let rlines = shareWrapChunk(roast, Math.floor(maxw / rs));
    while (rlines.length > maxLines && rs > 3) { rs -= 1; rlines = shareWrapChunk(roast, Math.floor(maxw / rs)); }
    if (rlines.length > maxLines) { rlines = [roast]; rs = shareFitScale(roast, maxw, rcap); }
    else rlines = shareBalanced(shareWrapChunk, roast, Math.floor(maxw / rs));
    for (const ln of rlines) {
      parts.push(shareRenderText(ln, sx, y, { color: hexc, scale: rs }));
      y += 5 * rs + 2 * rs;
    }
    y += 24 - 2 * rs;
  } else { y += 24; }
  const topBottom = y;
  const st = shareAnimFrameState(frame, stats.length + 1);
  const label = zh ? SHARE_NUM_LABEL.xhs : SHARE_NUM_LABEL.default;
  if (SHARE_LADDER_ORDER.indexOf(tier) < 0) recovery = "--.---%";
  const numbers = [[label, recovery]].concat(stats.map(([l, v]) => [String(l), String(v)]));
  const [curLabel, curValue] = frame !== null ? numbers[st.stat] : numbers[0];
  let [iconScale, iw] = shareHeroIconBox(spec, icon);
  const marker = zh ? SHARE_LADDER_MARKER.xhs : SHARE_LADDER_MARKER.default;
  const markerH = shareMixedMetrics(marker, spec.marker_scale)[1];
  const ladLabels = zh ? SHARE_LADDER_LABELS.xhs : SHARE_LADDER_LABELS.default;
  const ladderW = Math.min(maxw, spec.ladder_w);
  const node = spec.ladder_node;
  const labScale = shareLadderLabelScale(ladLabels, ladderW, node, spec.ladder_label_cap);
  let lx = Math.floor((w - (3 * Math.floor((ladderW - node) / 3) + node)) / 2);
  const wmTxt = shareWatermarkText(username, version);
  let wms = wide ? 3 : 4;
  while (wms > 2 && shareMixedMetrics(wmTxt, wms)[0] > maxw) wms -= 1;
  const wmTop = h - sy - 7 * wms;
  const [wm] = shareRenderWatermark(username, w, { version, y: wmTop, scale: wms, color: SHARE_WM_COLOR });
  parts.push(wm);
  const ladderBlock = 28 + markerH + node + 16 + shareLadderLabelHeight(ladLabels, labScale);
  const gap = 72;
  const lscale = spec.num_label_scale;
  const labelH = Math.max(...numbers.map(([lb]) => shareMixedMetrics(lb, lscale)[1]));
  let rowTop = 0, ladderTop, bandRight, avail;
  if (wide) {
    rowTop = topBottom;
    const rowBot = wmTop - 28;
    lx = sx + maxw - ladderW;
    ladderTop = rowTop + Math.max(0, Math.floor((rowBot - rowTop - ladderBlock) / 2));
    bandRight = lx - 80;
    avail = rowBot - rowTop;
  } else {
    ladderTop = wmTop - spec.ladder_gap - ladderBlock;
    bandRight = sx + maxw;
    avail = ladderTop - 24 - topBottom;
  }
  const [ladderSvg] = shareRenderLadder(tier, lx, ladderTop + 28 + markerH, ladderW,
    { node, labelScale: labScale, marker, labels: ladLabels, markerScale: spec.marker_scale, lit: st.lit });
  parts.push(ladderSvg);
  const [poseRows, poseDx, poseDy, sparks] = shareHeroPose(icon, st.pose);
  const drawIcon = (ix, iy) => {
    parts.push(shareRenderIcon(icon, ix + poseDx * iconScale, iy + poseDy * iconScale,
      { scale: iconScale, color: hexc, hero: true, rows: poseRows }));
    for (const [c, r] of sparks) {
      parts.push(`<rect x="${ix + c * iconScale}" y="${iy + r * iconScale}" width="${iconScale}" height="${iconScale}" fill="${hexc}"/>`);
    }
  };
  let nx, ny, vs;
  if (wide) {
    nx = sx + iw + gap;
    vs = Math.min(...numbers.map(([, v]) => shareFitScale(v, bandRight - nx, spec.num_cap)));
    while (vs > 4 && labelH + 12 + shareRunHeight(curValue) * vs > avail) vs -= 1;
    const numH = labelH + 12 + 5 * vs;
    const bandH = Math.max(iw, numH);
    const bandTop = rowTop + Math.max(0, Math.floor((avail - bandH) / 2));
    drawIcon(sx, bandTop + Math.floor((bandH - iw) / 2));
    parts.push(`<rect x="${sx + iw + Math.floor(gap / 2) - 2}" y="${bandTop}" width="4" height="${bandH}" fill="${hexc}" fill-opacity="0.45"/>`);
    ny = bandTop + Math.floor((bandH - numH) / 2);
  } else {
    nx = sx;
    vs = Math.min(...numbers.map(([, v]) => shareFitScale(v, maxw, spec.num_cap)));
    const subScale = spec.stat_scale;
    const sub = stats.map(([l, v]) => [String(l), String(v)]);
    const valScale = subScale * 2 - 1;
    const subRows = (l, v) => {
      const lh = shareMixedMetrics(l, subScale)[1];
      const vh = shareMixedMetrics(v, valScale)[1];
      return [lh, vh, lh + 10 + vh];
    };
    let subH = 28 * Math.max(0, sub.length - 1);
    for (const [l, v] of sub) subH += subRows(l, v)[2];
    let iconS = iconScale;
    let row1 = Math.max(iw, subH);
    let numH = labelH + 16 + 5 * vs;
    while (row1 + 56 + numH > avail && (vs > 6 || iconS > 6)) {
      if (iconS > 14) iconS -= 1;
      else if (vs > 12) vs -= 1;
      else if (iconS > 10) iconS -= 1;
      else if (vs > 6) vs -= 1;
      else iconS -= 1;
      iw = 12 * iconS;
      row1 = Math.max(iw, subH);
      numH = labelH + 16 + 5 * vs;
    }
    iconScale = iconS;
    const block = row1 + 40 + numH;
    const top = topBottom + 16 + Math.max(0, Math.floor((avail - 16 - block) / 2));
    drawIcon(sx, top + Math.floor((row1 - iw) / 2));
    if (sub.length) {
      parts.push(`<rect x="${sx + iw + Math.floor(gap / 2) - 2}" y="${top}" width="4" height="${row1}" fill="${hexc}" fill-opacity="0.45"/>`);
      let ty = top + Math.floor((row1 - subH) / 2);
      const tx = sx + iw + gap;
      for (const [l, v] of sub) {
        const [lh, , rh] = subRows(l, v);
        parts.push(shareRenderMixed(l, tx, ty, { color: "#cfd3da", scale: subScale }));
        parts.push(shareRenderMixed(v, tx, ty + lh + 10, { color: hexc, scale: valScale }));
        ty += rh + 28;
      }
    }
    ny = top + row1 + 40;
  }
  parts.push(shareRenderMixed(curLabel, nx, ny, { color: "#cfd3da", scale: lscale }));
  if (frame !== null && numbers.length > 1) {
    const dot = 3 * lscale + 2;
    const px = nx + Math.max(...numbers.map(([lb]) => shareMixedMetrics(lb, lscale)[0])) + 4 * lscale;
    const py = ny + Math.floor((labelH - dot) / 2);
    for (let i = 0; i < numbers.length; i++) {
      const dx = px + i * (dot + 2 * lscale);
      if (i === st.stat) parts.push(`<rect x="${dx}" y="${py}" width="${dot}" height="${dot}" fill="${hexc}"/>`);
      else parts.push(`<rect x="${dx + 1}" y="${py + 1}" width="${dot - 2}" height="${dot - 2}" fill="none" stroke="${SHARE_LADDER_DIM}" stroke-width="2"/>`);
    }
  }
  parts.push('<g id="recovery">' + shareRenderText(curValue, nx, ny + labelH + (wide ? 12 : 16), { color: hexc, scale: vs }) + "</g>");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${parts.join("")}</svg>`;
}
const SHARE_REPO_URL = "https://github.com/JZarkcn/hermes-roi";
const SHARE_COPY = __COPY__;
const SHARE_COPY_REPO = __REPO__;
const SHARE_COPY_REPO_WORDS = __REPO_WORDS__;
const SHARE_X_TAIL = __X_TAIL__;
const SHARE_IG_TAIL = __IG_TAIL__;
const SHARE_XHS_TAIL = __XHS_TAIL__;
// Mirrors share/copy.py share_copy(): plain captions built from the user's
// own numbers (recovery %, LV2 days left); null when nothing honest to say.
function shareCopy(spec) {
  const tier = (spec && spec.tier) || "";
  const c = SHARE_COPY[tier];
  const recovery = (spec && spec.recovery) || "";
  if (!c || !recovery) return null;
  let days = "", dayword = "days";
  if (tier === "LV2") {
    const d = spec.daysLeft;
    if (!Number.isInteger(d) || d < 0) return null;
    days = String(d);
    dayword = d === 1 ? "day" : "days";
  }
  const en = c.en.split("{rec}").join(recovery).split("{days}").join(days).split("{dayword}").join(dayword);
  const zh = c.zh.split("{rec}").join(recovery).split("{days}").join(days);
  const e = c.emoji;
  return {
    x: `${en} ${e}\n\n` + SHARE_X_TAIL.split("{repo}").join(SHARE_COPY_REPO),
    ig: `${en} ${e}\n\n` + SHARE_IG_TAIL.split("{repo_words}").join(SHARE_COPY_REPO_WORDS),
    xhs: `${c.zh_title} ${e}\n\n${zh}\n\n` + SHARE_XHS_TAIL.split("{repo}").join(SHARE_COPY_REPO),
  };
}
""".replace("__COPY__", J(share_copy.COPY)).replace("__REPO__", J(share_copy.REPO)) \
        .replace("__REPO_WORDS__", J(share_copy.REPO_WORDS)).replace("__X_TAIL__", J(share_copy.X_TAIL)) \
        .replace("__IG_TAIL__", J(share_copy.IG_TAIL)).replace("__XHS_TAIL__", J(share_copy.XHS_TAIL))

    header = (
        "// ── M13 share core ── JS port of share/render.py (meme card) + captions ──\n"
        "// Byte-sync rule: the marked block mirrors share/render.py exactly (same\n"
        "// geometry, same tables). tests/test_share_plugin_sync.py runs it in node and\n"
        "// asserts byte-equality with render.render_card / watermark_text / copy on a\n"
        "// case matrix. The glyph + platform tables are GENERATED from share/render.py\n"
        "// by scripts/gen_share_core.py; captions mirror share/copy.py. Regenerate,\n"
        "// never hand-edit.\n"
    )
    glyphs = J(render._GLYPHS, indent=True).rstrip("\n")
    icons = J(gif.ICONS)
    block = (
        MARK_A + "\n"
        + header
        + 'const SHARE_VERSION = "' + render.DEFAULT_VERSION + '";\n'
        + "const SHARE_PLATFORMS = " + J(render.PLATFORM_SIZES) + ";\n"
        + "const SHARE_GLYPHS = " + glyphs + ";\n"
        + "const SHARE_FALLBACK = " + J(render._FALLBACK) + ";\n"
        + "const SHARE_CJK_GLYPHS = " + J(render._CJK_GLYPHS) + ";\n"
        + "const SHARE_CJK_NORM = " + J(render._CJK_NORM) + ";\n"
        + "const SHARE_ICONS = " + icons + ";\n"
        + "const SHARE_HERO_ICONS = " + J(gif.HERO_ICONS) + ";\n"
        + "const SHARE_TIER_HEX = " + J(render.TIER_HEX) + ";\n"
        + "const SHARE_TIER_ICON = " + J(render.TIER_ICON) + ";\n"
        + "const SHARE_TIER_TAG = " + J(render.TIER_TAG) + ";\n"
        + "const SHARE_LADDER_ORDER = " + J(list(render.LADDER_ORDER)) + ";\n"
        + "const SHARE_LADDER_MARKER = " + J(render.LADDER_MARKER) + ";\n"
        + "const SHARE_LADDER_LABELS = " + J({k: list(v) for k, v in render.LADDER_LABELS.items()}) + ";\n"
        + "const SHARE_NUM_LABEL = " + J(render.NUM_LABEL) + ";\n"
        + "const SHARE_ROAST_ZH = " + J(render.ROAST_ZH) + ";\n"
        + "const SHARE_HOURGLASS_POSES = " + J(render.HOURGLASS_POSES) + ";\n"
        + "const SHARE_ANIM_DELAY_CS = " + str(render.ANIM_DELAY_CS) + ";\n"
        + "const SHARE_ANIM_HOLD = " + str(render.ANIM_HOLD) + ";\n"
        + "const SHARE_ANIM_POSES = " + str(render.ANIM_POSES) + ";\n"
        + "// Packed 11x11 GB2312 + kana glyphs (share/cjk_bulk.py, Fusion Pixel,\n"
        + "// SIL OFL-1.1): user text such as Chinese usernames (M16).\n"
        + "const SHARE_CJK_BULK_CHARS = " + J(cjk_bulk.CHARS) + ";\n"
        + "const SHARE_CJK_BULK_BITS = " + J("".join(cjk_bulk.BITS)) + ";\n"
        + "const SHARE_HERO_MIN_SCALE = " + str(render.HERO_MIN_SCALE) + ";\n"
        + 'const SHARE_LADDER_TRACK = "' + render.LADDER_TRACK + '";\n'
        + 'const SHARE_LADDER_DIM = "' + render.LADDER_DIM + '";\n'
        + 'const SHARE_OVERLINE = "' + render.OVERLINE_TEXT + '";\n'
        + 'const SHARE_WHITE = "' + render.WHITE + '";\n'
        + 'const SHARE_MUTED = "' + render.MUTED + '";\n'
        + 'const SHARE_WM_COLOR = "' + render.WM_COLOR + '";\n'
        + funcs + MARK_B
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
        assert src.count(ANCHOR) == 1, "anchor missing for first insert"
        new = src.replace(ANCHOR, ANCHOR + "\n" + block)
    if new == src:
        print("plugin.js already in sync")
        return 0
    if not write:
        print("DRIFT: plugin.js share core stale; run with --write")
        return 1
    PLUGIN.write_text(new, encoding="utf-8")
    print(f"embedded share core block ({len(block)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
