"""hermes-roi v0.4 share — deterministic SVG render core (M1, M7 meme card).

Pure functions, zero dependencies, zero I/O, no clock, no randomness:
the same inputs always produce byte-identical SVG markup. Scope:

* ``PLATFORM_SIZES`` — the three social targets from docs/PROPOSAL-share-v0.4.md
  (X 16:9 1200x675, Instagram 4:5 1080x1350, Xiaohongshu 3:4 1080x1440
  with a 10% top/bottom safe-area inset).
* a self-drawn 5x5 pixel bitmap font (ASCII, uppercase; lowercase folds to
  uppercase) PLUS a self-drawn 20x20 CJK extension (the 19 glyphs the
  Xiaohongshu verdict labels + ladder marker + recovery label need,
  owner decision 2026-12-05: XHS cards carry a Chinese hero headline) —
  rendered as compact SVG <path> runs, no system fonts, no embedded font
  data, per the copyright commitments in the proposal.
* ``watermark_text`` / ``render_watermark`` — the three mandatory elements:
  user-set @handle + plugin name (Hermes ROI) + author (@Jzarkcn).
* ``render_card`` — the M7 MEME card: punchline-first. One tier verdict
  headline (EN, or ZH on XHS), the roast line, ONE hero number (recovery),
  and the LV1→LV4 tier ladder with a YOU marker — the data-card stat rows
  are gone (owner 2026-12-05: 要梗卡，放弃数据卡).
* ``render_ladder`` — the tier ladder strip: four outlined nodes on a
  track, the user's tier filled in tier colour with a YOU/你 marker.
  Straight boxes/lines only (16px-readability lesson: radial geometry
  collapses at icon size, box silhouettes survive).

Layout note: all geometry is emitted in final platform pixels — anchors
are pixel coordinates and the font ``scale`` parameter multiplies the unit
glyph offsets, so ``viewBox`` already expresses the platform size and M3
rasterises at 1:1 (no transform wrappers).
"""
from __future__ import annotations

#: Plugin identity constants used by the watermark (M5 bumps the version).
PLUGIN_NAME = "Hermes ROI"
AUTHOR = "@Jzarkcn"
DEFAULT_VERSION = "0.4"

# --------------------------------------------------------------------------
# Platform size table (proposal §2 hard specs; px sizes are the viewBox).
# M7 meme-card keys: hero_cap / num_cap / roast_cap / icon_px /
# ladder_w / ladder_node (M8: icon_pos gone, one band layout). The data-card keys (line_gap,
# value_cap, big_icon, bg_icon) are gone with the stat rows.
# --------------------------------------------------------------------------
PLATFORM_SIZES = {
    "x": {
        "width": 1200,
        "height": 675,
        "ratio": "16:9",
        "safe_x": 48,
        "safe_y": 48,
        "anim": True,   # X supports GIF natively (loop)
        "file": "twitter.png",
        # Wide card: punchline hero + roast + one number band; the big
        # pictogram rides the number band's right column.
        "wide": True, "hero_cap": 11, "num_cap": 11, "roast_cap": 4,
        "icon_px": 84,
        "ladder_w": 440, "ladder_node": 32,
        "marker_scale": 3, "ladder_label_cap": 3, "num_label_scale": 4,
        "ladder_gap": 64, "stat_scale": 3,
    },
    "ig": {
        "width": 1080,
        "height": 1350,
        "ratio": "4:5",
        "safe_x": 54,
        "safe_y": 68,
        "anim": False,  # IG shows only the first frame of a GIF
        "file": "ig.png",
        # Tall cards: bigger hero; the pictogram is centred in the gap
        # between the ladder and the watermark (identity anchor).
        # M16 (owner 2026-12-06 「留白太多，字太小」): bigger roast,
        # pictogram, stats beside it, full-width number, bigger ladder.
        "hero_cap": 14, "num_cap": 24, "roast_cap": 7,
        "icon_px": 216,
        "ladder_w": 940, "ladder_node": 52,
        "marker_scale": 5, "ladder_label_cap": 5, "num_label_scale": 6,
        "ladder_gap": 56, "stat_scale": 6, "hero_cap_cjk": 9,
    },
    "xhs": {
        "width": 1080,
        "height": 1440,
        "ratio": "3:4",
        "safe_x": 54,
        "safe_y": 144,  # 10% top/bottom inset: keep content out of it
        "anim": False,  # XHS truncates GIF to first frame
        "file": "xhs.png",
        # M16 (owner 2026-12-06 「留白太多，字太小」): bigger roast,
        # pictogram, stats beside it, full-width number, bigger ladder.
        "hero_cap": 14, "num_cap": 24, "roast_cap": 7,
        "icon_px": 216,
        "ladder_w": 940, "ladder_node": 52,
        "marker_scale": 5, "ladder_label_cap": 5, "num_label_scale": 6,
        "ladder_gap": 56, "stat_scale": 6, "hero_cap_cjk": 9,
    },
}

#: Tier identity colours — byte-for-byte the same values as the plugin's
#: TIER_RGB (plugin.js line ~70), so a card and the panel tell one story.
TIER_HEX = {
    "LV1": "#fcd34d",
    "LV2": "#4ade80",
    "LV3": "#fb923c",
    "LV4": "#a78bfa",
    "unknown": "#94a3b8",
}

#: Tier → pictogram name in share/gif.py ICONS (original 7x7 bitmaps).
#: M7 (owner 2026-12-05): LV4 rides the skull — "the money is DEAD". The
#: owner first ruled a tombstone ("一眼墓碑"), but blind card QA read every
#: gravestone variant as a bell/hat/pyramid at 7x7; the skull is the one
#: death symbol that reads instantly at both card sizes (💀 meme shorthand).
#: M10 (owner 2026-12-05): LV1 bolt → trophy — the bolt read as "energy",
#: never "paid off"; the trophy reads as a win at a glance.
#: M12 (owner 2026-12-05): LV3 $ → snail — "slow, keep crawling".
TIER_ICON = {
    "LV1": "trophy", "LV2": "hourglass", "LV3": "snail", "LV4": "skull",
    "unknown": "sprout",
}

#: Brand overline under the badge (plugin identity, no platform logos).
OVERLINE_TEXT = "HERMES ROI · RETURN ON INTELLIGENCE"

#: Badge text next to the pictogram (tier identity; unknown shows ROI).
TIER_TAG = {"unknown": "ROI"}

#: M7 ladder: fixed tier order + per-language strings (XHS carries Chinese;
#: owner decision 2026-12-05). The marker is clamped inside the safe area.
LADDER_ORDER = ("LV1", "LV2", "LV3", "LV4")
LADDER_MARKER = {"default": "YOU", "xhs": "你"}
#: M10 (owner 2026-12-05): nodes say what each step MEANS. Blind QA read the
#: bare LV1..LV4 as a game level, so a highlighted LV4 looked like an
#: achievement while the card said "payback never". The LV number stays in
#: the badge; the ladder speaks plain words, best on the left.
LADDER_LABELS = {
    "default": ("PAID", "SOON", "FAR", "NEVER"),
    "xhs": ("回本了", "马上", "还远", "无期"),
}
NUM_LABEL = {"default": "RECOVERY", "xhs": "回本率"}

#: M16 (2026-12-06): the XHS card is Chinese end to end — an English roast
#: under a Chinese punchline read as two cards glued together, and its
#: four Latin lines crowded the number into the ladder. Same jokes as
#: roi.verdict._TIER_ROASTS, said in Chinese (card text only).
ROAST_ZH = {
    "LV1": "// 照这速度，它已经在给下一台机器攒钱了。",
    "LV2": "// 照这速度，保修卡还没捂热就回本了。",
    "LV3": "// 照这速度，唯一在升值的只有你的耐心。",
    "LV4": "// 照这速度，下一块显卡都会比它先退休。",
    "unknown": "// 还没有速度可言，先让它多跑几天。",
}

#: M7 hero wrap rule: a headline chunk whose single-line scale would fall
#: below this wraps onto more lines instead of shrinking further — a
#: 5x5-scale-8 glyph is 40px tall (a 20x20 CJK glyph at scale 8 is 160px),
#: below that the punchline stops reading at a glance and wrapping wins.
HERO_MIN_SCALE = 8

#: M7 ladder palette: track + inactive-node ink (dim, never tier colour).
LADDER_TRACK = "#3f4552"
LADDER_DIM = "#5a6170"

WHITE = "#f5f7fa"
MUTED = "#9aa3b2"
VALUE_GREEN = "#7ee787"
#: M6 vision QA: scale-2 #9a9a9a watermark vanished on dark IG/XHS cards.
WM_COLOR = "#b8bfc9"


def platform_size(platform: str) -> tuple[int, int]:
    """(width, height) for one platform key. Raises KeyError on unknown."""
    spec = PLATFORM_SIZES[platform]
    return (spec["width"], spec["height"])


# --------------------------------------------------------------------------
# 5x5 pixel font.  Rows top->bottom, '#' = filled pixel, '.' = empty.
# Self-drawn geometric letterforms (proposal §5: original, no 3rd-party
# font data).  Cells advance width+1 units; lines advance 7 units.
# --------------------------------------------------------------------------
_GLYPHS: dict[str, list[str]] = {
    " ": ["....."] * 5,
    "A": [".###.", "#...#", "#####", "#...#", "#...#"],
    "B": ["####.", "#...#", "####.", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#####", "#....", "#####"],
    "F": ["#####", "#....", "#####", "#....", "#...."],
    "G": [".####", "#....", "#.###", "#...#", ".###."],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "#####"],
    "J": ["#####", "..#..", "..#..", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#####"],
    "M": ["##.##", "#.#.#", "#.#.#", "#...#", "#...#"],  # peaks, not a top-bar U (brand name!)
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "P": ["#####", "#...#", "#####", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#..#.", "..##."],
    "R": ["#####", "#...#", "#####", "#..#.", "#...#"],
    "S": ["#####", "#....", ".###.", "....#", ".####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#.."],
    "Z": ["#####", "...#.", "..#..", ".#...", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", ".###."],
    "1": ["..#..", "###..", "..#..", "..#..", "#####"],
    "2": ["####.", "....#", "..###.", ".#...", "#####"],
    "3": ["####.", "....#", ".###.", "....#", "####."],
    "4": ["#..#.", "#...#", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "####."],
    "6": [".###.", "#....", "####.", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#.."],
    "8": [".###.", "#...#", ".###.", "#...#", ".###."],
    "9": [".###.", "#...#", ".####", "....#", ".###."],
    ".": [".....", ".....", ".....", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", ".#..."],
    ":": [".....", "..##.", ".....", "..##.", "....."],
    ";": [".....", "..##.", ".....", "..##.", "..#.."],
    "!": ["..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "...#.", "..##.", ".....", "..#.."],
    "'": ["..#..", "..#..", ".....", ".....", "....."],
    '"': ["..#..", "#.#..", ".....", ".....", "....."],
    "(": ["..##.", ".#...", ".#...", ".#...", "..##."],
    ")": [".##..", "...#.", "...#.", "...#.", ".##.."],
    "-": [".....", ".....", "#####", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", "#####"],
    "+": [".....", "..#..", ".###.", "..#..", "....."],
    "=": [".....", ".###.", ".....", ".###.", "....."],
    "@": [".###.", "#...#", "#.###", "#...#", ".###."],
    "#": [".#.#.", "#####", ".#.#.", "#####", ".#.#."],
    "%": ["#...#", "...#.", "..#..", ".#...", "#...#"],  # M10: slash + two detached dots (old read X/K)
    "$": ["#####", "#..#.", ".###.", "..#.#", ".####"],
    "&": [".##..", "#..#.", "#.#..", "#..#.", ".##.#"],
    "*": [".....", "#.#.#", ".###.", "#.#.#", "....."],
    "/": ["....#", "...#.", "..#..", ".#...", "#...."],
    "·": [".....", ".....", "..#..", "..#..", "....."],
}

#: M7 CJK extension — 11x11 bitmaps for exactly the glyphs the XHS
#: verdict copy needs (owner decision 2026-12-05). Source: fusion-pixel-
#: font (缝合像素字体) 12px monospaced zh_hans, (c) TakWolf, SIL Open
#: Font License 1.1. Bitmaps were extracted once from its BDF into this
#: static table — no font file ships and there is no runtime font
#: dependency. OFL permits use/embedding/redistribution with attribution;
#: "Fusion Pixel"/"缝合像素" is a Reserved Font Name, so this derived
#: table carries no rebrand. The ASCII font above remains self-drawn.
#: Fullwidth punctuation folds onto the ASCII bitmaps via _CJK_NORM;
#: anything still unmapped renders as the fallback box (never silently
#: dropped) and the sync test fails loudly.
_CJK_GLYPHS: dict[str, list[str]] = {
    "回": [
        "###########",
        "#.........#",
        "#.........#",
        "#..#####..#",
        "#..#...#..#",
        "#..#...#..#",
        "#..#...#..#",
        "#..#####..#",
        "#.........#",
        "#.........#",
        "###########",
    ],
    "本": [
        ".....#.....",
        ".....#.....",
        "###########",
        "...#.#.#...",
        "...#.#.#...",
        "...#.#.#...",
        "..#..#..#..",
        "..#..#..#..",
        ".#.#####.#.",
        "#....#....#",
        ".....#.....",
    ],
    "了": [
        ".#########.",
        ".........#.",
        "........#..",
        ".......#...",
        "......#....",
        "......#....",
        "......#....",
        "......#....",
        "......#....",
        "......#....",
        "....###....",
    ],
    "太": [
        ".....#.....",
        ".....#.....",
        ".....#.....",
        "###########",
        ".....#.....",
        "....#.#....",
        "....#.#....",
        "...#...#...",
        "...#...#...",
        "..#.#...#..",
        "##...#...##",
    ],
    "强": [
        "###..#####.",
        "..#..#...#.",
        "..#..#####.",
        "###....#...",
        "#...#######",
        "#...#..#..#",
        "###.#..#..#",
        "..#.#######",
        "..#....#...",
        "..#....#.#.",
        "##..#####.#",
    ],
    "马": [
        ".########..",
        "........#..",
        "..#.....#..",
        "..#.....#..",
        "..#.....#..",
        "..#########",
        "..........#",
        "..........#",
        "########..#",
        "..........#",
        ".......###.",
    ],
    "上": [
        ".....#.....",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        ".....#####.",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        "###########",
    ],
    "还": [
        "#..########",
        ".#.....#...",
        "......#....",
        "......#....",
        "##...##.#..",
        ".#..#.#..#.",
        ".#.#..#...#",
        ".#....#....",
        ".#....#....",
        "#.#........",
        "#..########",
    ],
    "差": [
        "...#...#...",
        "###########",
        ".....#.....",
        ".#########.",
        "....#......",
        "###########",
        "...#.......",
        "..########.",
        ".#....#....",
        "#.....#....",
        "..#########",
    ],
    "得": [
        "..#.######.",
        ".#..#....#.",
        "#...######.",
        "..#.#....#.",
        ".#..######.",
        "##.........",
        ".#.########",
        ".#......#..",
        ".#.########",
        ".#..#...#..",
        ".#...#.##..",
    ],
    "远": [
        "#...######.",
        ".#.........",
        "...........",
        "...########",
        "##...#..#..",
        ".#...#..#..",
        ".#..#...#..",
        ".#..#...#.#",
        ".#.#....###",
        "#.#........",
        "#..########",
    ],
    "再": [
        "###########",
        ".....#.....",
        ".#########.",
        ".#...#...#.",
        ".#########.",
        ".#...#...#.",
        ".#...#...#.",
        "###########",
        ".#.......#.",
        ".#.......#.",
        ".#.....###.",
    ],
    "接": [
        ".#.....#...",
        ".#..#######",
        "###..#...#.",
        ".#....#.#..",
        ".#..#######",
        ".##....#...",
        "##..#######",
        ".#....#..#.",
        ".#...#..#..",
        ".#....###..",
        "##..##...##",
    ],
    "厉": [
        ".##########",
        ".#.........",
        ".##########",
        ".#..#......",
        ".#..#......",
        ".#..######.",
        ".#..#....#.",
        ".#..#....#.",
        ".#.#.....#.",
        ".#.#.....#.",
        "#.#....##..",
    ],
    "遥": [
        "#..########",
        ".#..#.#...#",
        ".....#.#.#.",
        "##..#######",
        ".#.#...#...",
        ".#.########",
        ".#.....#...",
        ".#.#...#..#",
        ".#.########",
        "#.#........",
        "#..########",
    ],
    "无": [
        ".#########.",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        "###########",
        "....#.#....",
        "....#.#....",
        "...#..#....",
        "...#..#...#",
        "..#...#...#",
        "##....#####",
    ],
    "期": [
        ".#..#..####",
        "######.#..#",
        ".#..#..#..#",
        ".####..####",
        ".#..#..#..#",
        ".####..#..#",
        ".#..#..####",
        "######.#..#",
        ".......#..#",
        ".#..#.#...#",
        "#....#...##",
    ],
    "数": [
        "#..#.#.#...",
        ".#.##..#...",
        "######.####",
        "..##..#..#.",
        ".#.##..#.#.",
        "#..#.#.#.#.",
        "..#....#.#.",
        "######.#.#.",
        "..#..#..#..",
        "..###..#.#.",
        "##...##...#",
    ],
    "据": [
        ".#..#######",
        ".#..#.....#",
        "###.#.....#",
        ".#..#######",
        ".#..#...#..",
        ".##.#######",
        "##..#...#..",
        ".#..#.#####",
        ".#..#.#...#",
        ".#..#.#...#",
        "##.#..#####",
    ],
    "不": [
        "###########",
        "......#....",
        ".....#.....",
        "....##.....",
        "...#.#.#...",
        "..#..#..#..",
        "##...#...#.",
        ".....#....#",
        ".....#.....",
        ".....#.....",
        ".....#.....",
    ],
    "足": [
        ".#########.",
        ".#.......#.",
        ".#.......#.",
        ".#.......#.",
        ".#########.",
        ".....#.....",
        "..#..#.....",
        "..#..#####.",
        "..#..#.....",
        ".#.###.....",
        "#.....#####",
    ],
    "暂": [
        "..#......##",
        "#####.###..",
        ".#....#....",
        "#.#...#####",
        "#####.#..#.",
        "..#..#...#.",
        ".#########.",
        ".#.......#.",
        ".#########.",
        ".#.......#.",
        ".#########.",
    ],
    "评": [
        "#...#######",
        ".#.....#...",
        "....#..#..#",
        ".....#.#.#.",
        "##.....#...",
        ".#..#######",
        ".#.....#...",
        ".#.....#...",
        ".#.#...#...",
        ".##....#...",
        ".#.....#...",
    ],
    "价": [
        "..#....#...",
        "..#...#.#..",
        ".#...#...#.",
        ".#.##.....#",
        "##...#...#.",
        ".#...#...#.",
        ".#...#...#.",
        ".#...#...#.",
        ".#...#...#.",
        ".#...#...#.",
        ".#..#....#.",
    ],
    "你": [
        "..#.#......",
        "..#.#######",
        ".#..#.....#",
        ".#.#...#..#",
        "##.....#...",
        ".#...#.#.#.",
        ".#...#.#.#.",
        ".#..#..#..#",
        ".#.#...#..#",
        ".#.....#...",
        ".#....##...",
    ],
    "率": [
        ".....#.....",
        "###########",
        ".#...#...#.",
        "..#.#.#.#..",
        ".....#.....",
        ".#..#.#..#.",
        "#..#####..#",
        ".....#.....",
        "###########",
        ".....#.....",
        ".....#.....",
    ],
}

#: Glyph used for characters the pixel font does not carry (includes CJK
#: outside the M7 extension — those render as the fallback box, never
#: silently dropped from a card).
_FALLBACK = ["#####", "#...#", "#.#.#", "#...#", "#####"]

#: Fullwidth punctuation → the ASCII bitmap that carries the same meaning
#: (the pixel font is one grid; ！ draws as !, centred in the CJK run).
_CJK_NORM = {"！": "!"}


_BULK: dict[str, int] | None = None
_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_BULK_CACHE: dict[str, list[str]] = {}


def _bulk_glyph(ch: str) -> list[str] | None:
    """11x11 rows from the packed GB2312 + kana table (share/cjk_bulk.py,
    owner 2026-12-06: Chinese usernames drew boxes). None when absent."""
    global _BULK
    if _BULK is None:
        from .cjk_bulk import CHARS
        _BULK = {c: i for i, c in enumerate(CHARS)}
    i = _BULK.get(ch)
    if i is None:
        return None
    got = _BULK_CACHE.get(ch)
    if got is None:
        from .cjk_bulk import BITS
        v = 0
        for k in BITS[21 * i:21 * i + 21]:
            v = (v << 6) | _B64.index(k)
        v >>= 5
        got = ["".join("#" if (v >> (120 - (r * 11 + c))) & 1 else "."
                       for c in range(11)) for r in range(11)]
        _BULK_CACHE[ch] = got
    return got


def _cell(ch: str) -> list[str]:
    """Bitmap rows for one character. Lookup order (mirrored in JS):
    fullwidth norm → lowercase fold → 5x5 ASCII → CJK table → packed
    GB2312/kana table → fallback."""
    ch = _CJK_NORM.get(ch, ch)
    if "a" <= ch <= "z":
        ch = ch.upper()
    return _GLYPHS.get(ch) or _CJK_GLYPHS.get(ch) or _bulk_glyph(ch) or _FALLBACK


def glyph_rows(ch: str) -> list[str]:
    """Public accessor: the bitmap rows for ``ch`` ('#'/'.' rows)."""
    return list(_cell(ch))


def glyph_set(ch: str) -> list[tuple[int, int]]:
    """(col, row) pairs of filled pixels inside one glyph cell."""
    return [
        (c, r)
        for r, rowstr in enumerate(_cell(ch))
        for c, mark in enumerate(rowstr)
        if mark == "#"
    ]


def _run_height(text: str) -> int:
    """Cell height of a run = tallest glyph in it (0 for empty)."""
    return max((len(_cell(ch)) for ch in text), default=0)


def text_metrics(text: str) -> tuple[int, int]:
    """Pixel width / height of a text run at scale 1 (empty string -> 0,0).

    Width = sum of glyph cell widths + 1-unit gaps between cells (no
    trailing gap). Height = tallest cell in the run (5 for pure ASCII,
    20 for runs carrying CJK).
    """
    if not text:
        return (0, 0)
    width = sum(len(_cell(ch)[0]) + 1 for ch in text) - 1
    return (width, _run_height(text))


def _cjk_px(scale: int) -> int:
    """Scale for CJK cells beside ASCII at ``scale`` in mixed runs: an
    11-row CJK cell at the ASCII scale is 2.2x taller than the 5-row
    letters (a Chinese username dwarfed the watermark). Half, rounded up."""
    # ~0.6x (M16 blind QA: half-size Chinese labels read thin and tiny
    # beside the Latin text; 0.6 keeps CJK and caps visually level).
    return max(1, (scale * 3 + 2) // 5)


def mixed_metrics(text: str, scale: int) -> tuple[int, int]:
    """Pixel (width, height) of ``text`` drawn by render_mixed."""
    if not text:
        return (0, 0)
    w = hgt = 0
    for ch in text:
        rows = _cell(ch)
        s = _cjk_px(scale) if len(rows) > 5 else scale
        w += (len(rows[0]) + 1) * s
        hgt = max(hgt, len(rows) * s)
    return (w - (_cjk_px(scale) if len(_cell(text[-1])) > 5 else scale), hgt)


def render_mixed(text: str, x: int, y: int, *, color: str = "#e8e8e8",
                 scale: int = 1) -> str:
    """Like render_text, but CJK cells use _cjk_px(scale) so mixed
    Latin/CJK runs (usernames, stat lines) keep one visual text size.
    Glyphs are centred vertically in the run's pixel height."""
    _, rh = mixed_metrics(text, scale)
    parts: list[str] = []
    pen = x
    for ch in text:
        rows = _cell(ch)
        s = _cjk_px(scale) if len(rows) > 5 else scale
        top = y + (rh - len(rows) * s) // 2
        for (c, r) in glyph_set(ch):
            parts.append(f"M{pen + c * s} {top + r * s}h{s}v{s}h-{s}z")
        pen += (len(rows[0]) + 1) * s
    if not parts:
        return ""
    return f'<path d="{" ".join(parts)}" fill="{color}"/>'


def render_text(text: str, x: int, y: int, *, color: str = "#e8e8e8",
                scale: int = 1) -> str:
    """Pixel-font text as one SVG <path> anchored at (x, y) top-left.

    Deterministic: glyphs are walked in codepoint order, pixels in
    (row, col) order; integer geometry (scale multiplies unit offsets).
    Mixed-height runs (ASCII beside CJK) centre the shorter glyph
    vertically in the run's cell height.
    """
    rh = _run_height(text)
    parts: list[str] = []
    pen = 0
    for ch in text:
        rows = _cell(ch)
        off = (rh - len(rows)) // 2
        for (c, r) in glyph_set(ch):
            px = x + (pen + c) * scale
            py = y + (off + r) * scale
            parts.append(f"M{px} {py}h{scale}v{scale}h-{scale}z")
        pen += len(rows[0]) + 1
    if not parts:
        return ""
    return (
        f'<path d="{" ".join(parts)}" fill="{color}"/>'
    )


# --------------------------------------------------------------------------
# Watermark (proposal §4: exactly three elements, fixed order)
# --------------------------------------------------------------------------

def watermark_text(username: str, version: str = DEFAULT_VERSION) -> str:
    """The watermark string: @user + plugin name + author handle."""
    user = username.strip().lstrip("@") or "user"
    return f"@{user} · {PLUGIN_NAME} v{version} · by {AUTHOR}"


def render_watermark(username: str, width: int, *, version: str = DEFAULT_VERSION,
                     x: int | None = None, y: int, color: str = "#9a9a9a",
                     scale: int = 1) -> tuple[str, int]:
    """Render the watermark bottom-centred inside the given width.

    Returns (svg markup, y of the line below it).  Centred horizontally:
    centring keeps XHS-style corner conventions a config away for M3.
    """
    text = watermark_text(username, version)
    if x is None:
        w, _ = mixed_metrics(text, scale)
        x = (width - w) // 2
    svg = f'<g id="watermark">{render_mixed(text, x, y, color=color, scale=scale)}</g>'
    return (svg, y + 7 * scale)


# --------------------------------------------------------------------------
# Card composition — M7 meme-card helpers
# --------------------------------------------------------------------------

def _fit_scale(text: str, max_w: int, cap: int) -> int:
    """Largest pixel-font scale (<= cap) whose run fits max_w. Integers only.
    Width-aware: CJK cells are 20 units wide, ASCII 5."""
    w1, _ = text_metrics(text)
    if w1 == 0:
        return cap
    return max(1, min(cap, max_w // w1))


def _has_cjk(text: str) -> bool:
    return any(len(_cell(ch)) > 5 for ch in text)


def _wrap_chunk(chunk: str, budget: int) -> list[str]:
    """Greedy wrap of one headline chunk to ``budget`` scale-1 units.

    Latin chunks wrap on spaces; CJK chunks (no spaces) wrap per character.
    A single word/char wider than the budget stays on its own line (never
    loops). Deterministic: pure integer string geometry.
    """
    if text_metrics(chunk)[0] <= budget:
        return [chunk]
    if " " in chunk.strip():
        words = chunk.split(" ")
        lines: list[str] = []
        cur = ""
        for wd in words:
            cand = f"{cur} {wd}".strip()
            if cur and text_metrics(cand)[0] > budget:
                lines.append(cur)
                cur = wd
            else:
                cur = cand
        if cur:
            lines.append(cur)
        return lines
    lines = []
    cur = ""
    for ch in chunk:
        cand = cur + ch
        if cur and text_metrics(cand)[0] > budget:
            lines.append(cur)
            cur = ch
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


_NO_LINE_START = set("，。、！？：；…）」』》,.!?:;)")


def _wrap_mixed(text: str, max_px: int, scale: int) -> list[str]:
    """Greedy wrap for render_mixed text: CJK characters break anywhere,
    Latin runs break on spaces; widths in real pixels (mixed_metrics)."""
    tokens: list[str] = []
    word = ""
    for ch in text:
        if len(_cell(ch)) > 5 or ch == " ":
            if word:
                tokens.append(word)
                word = ""
            tokens.append(ch)
        else:
            word += ch
    if word:
        tokens.append(word)
    lines: list[str] = []
    cur = ""
    for t in tokens:
        cand = cur + t
        # Kinsoku: closing punctuation never starts a line (a lone "。"
        # under the roast, M16 QA) — it may hang past the edge instead.
        if cur and t in _NO_LINE_START:
            cur = cand
            continue
        if cur and mixed_metrics(cand.rstrip(), scale)[0] > max_px:
            lines.append(cur.rstrip())
            cur = "" if t == " " else t
        else:
            cur = cand
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def _balanced(wrap, text: str, width: int, *rest) -> list[str]:
    """Re-wrap at the narrowest width that keeps the same line count, so
    the last line is never a lone orphan word/char ("DRIES.", "了。")."""
    lines = wrap(text, width, *rest)
    if len(lines) < 2:
        return lines
    lo, hi = 1, width
    while lo < hi:
        mid = (lo + hi) // 2
        if len(wrap(text, mid, *rest)) <= len(lines):
            hi = mid
        else:
            lo = mid + 1
    return wrap(text, lo, *rest)


def _hero_lines(text: str, max_w: int, cap: int) -> tuple[list[str], int]:
    """Split a headline into hero lines; return (lines, common scale).

    M7 rules (owner 2026-12-05):
    * separators: " · " (EN tier tag) → standalone first line; then "·"
      (ZH) and ". " (EN sentence) split the rest into chunks. A chunk that
      carries CJK never grows a trailing "." (the ZH labels end with ！).
    * a chunk whose best single-line scale is >= HERO_MIN_SCALE stays on
      one line; otherwise it wraps (words, or per-char for CJK) so the
      punchline stays big enough to read at a glance.
    * the common scale is the smallest fitted line scale, capped; if
      wrapping would need more than 4 lines the unwrapped layout wins
      (safety valve for pathological inputs).
    """
    text = text.strip()
    if not text:
        return [], cap
    chunks: list[str] = []
    head = text
    if " · " in head:
        h, head = head.split(" · ", 1)
        chunks.append(h.strip())
    for part in head.split("·"):
        for raw in part.split(". "):
            chunk = raw.strip()
            if not chunk:
                continue
            if not chunk.endswith(".") and not _has_cjk(chunk):
                chunk += "."
            chunks.append(chunk)
    if not chunks:
        return [], cap
    singles = [min(cap, max(1, max_w // text_metrics(c)[0])) for c in chunks]
    if min(singles) >= HERO_MIN_SCALE:
        return chunks, min(singles)
    wrapped: list[str] = []
    for c in chunks:
        wrapped.extend(_wrap_chunk(c, max_w // cap))
    if len(wrapped) > 4:
        return chunks, min(singles)
    scales = [min(cap, max(1, max_w // text_metrics(ln)[0])) for ln in wrapped]
    return wrapped, min(scales)


def hero_icon_rows(name: str) -> list[str]:
    """Rows for the big card pictogram: the 12x12 HERO_ICONS drawing when
    one exists (M9), else the 7x7 library icon."""
    from .gif import HERO_ICONS, ICONS
    return HERO_ICONS.get(name) or ICONS.get(name) or ICONS["sprout"]


def hero_icon_box(spec: dict, name: str) -> tuple[int, int]:
    """(pixel scale, side in px) of the big pictogram on one platform."""
    g = len(hero_icon_rows(name))
    scale = max(1, int(spec["icon_px"]) // g)
    return scale, g * scale


def render_icon(name: str, x: int, y: int, *, scale: int = 1,
                color: str = WHITE, hero: bool = False, rows=None) -> str:
    """Original pictogram from share/gif.py as one <path> (or '').
    ``hero=True`` draws the 12x12 HERO_ICONS version when there is one;
    ``rows`` overrides the bitmap (an animation pose from hero_pose)."""
    from .gif import ICONS
    if rows is None:
        rows = hero_icon_rows(name) if hero else (ICONS.get(name) or ICONS["sprout"])
    parts: list[str] = []
    for r, rowstr in enumerate(rows):
        for c, mark in enumerate(rowstr):
            if mark == "#":
                px = x + c * scale
                py = y + r * scale
                parts.append(f"M{px} {py}h{scale}v{scale}h-{scale}z")
    if not parts:
        return ""
    return f'<path d="{" ".join(parts)}" fill="{color}"/>'


# --------------------------------------------------------------------------
# M16 animated card (owner 2026-12-06): the static card with parts moving —
# the pictogram moves, the big number rotates through the user's own stats
# (recovery % → countdown → payback year / profit), and the "you are here"
# ladder node blinks. One timeline, integer frame index → state.
# --------------------------------------------------------------------------

ANIM_DELAY_CS = 12      # GIF frame delay (1/100 s): ~8 fps pixel motion
ANIM_HOLD = 16          # frames each rotating number stays (~1.9 s)
ANIM_POSES = 8          # pictogram loop length (~1 s)


def anim_frame_state(frame: int | None, n_numbers: int) -> dict:
    """What frame ``frame`` shows. None = the static card (pose 0, number
    0, node lit). The number changes every ANIM_HOLD frames; the pose
    cycles every ANIM_POSES; the node is lit for 4 frames, dark for 4."""
    if frame is None:
        return {"stat": 0, "pose": 0, "lit": True}
    n = max(1, n_numbers)
    return {"stat": (frame // ANIM_HOLD) % n, "pose": frame % ANIM_POSES,
            "lit": (frame // 4) % 2 == 0}


def anim_frame_count(n_numbers: int) -> int:
    return ANIM_HOLD * max(1, n_numbers)


#: Sand states for the hourglass loop: full top → flowing → full bottom,
#: then a quarter turn and back to full top (= the bottom state turned
#: over), so the loop has no jump.
HOURGLASS_POSES = {
    "top": [
        "############",
        ".##########.",
        "..########..",
        "...######...",
        "....####....",
        ".....##.....",
        ".....##.....",
        "....#..#....",
        "...#....#...",
        "..#......#..",
        ".#........#.",
        "############",
    ],
    "mid": [
        "############",
        ".#........#.",
        "..#......#..",
        "...######...",
        "....####....",
        ".....##.....",
        ".....##.....",
        "....####....",
        "...#.##.#...",
        "..########..",
        ".##########.",
        "############",
    ],
}


def _rot180(rows: list[str]) -> list[str]:
    return [r[::-1] for r in rows[::-1]]


def _rot90(rows: list[str]) -> list[str]:
    n = len(rows)
    return ["".join(rows[n - 1 - r][c] for r in range(n)) for c in range(len(rows[0]))]


def _shift_rows(rows: list[str], lo: int, hi: int, dx: int) -> list[str]:
    """Shift rows lo..hi-1 by dx columns (cells pushed off the grid drop)."""
    out = []
    for i, r in enumerate(rows):
        if lo <= i < hi and dx > 0:
            r = ("." * dx + r)[:len(r)]
        elif lo <= i < hi and dx < 0:
            r = r[-dx:] + "." * -dx
        out.append(r)
    return out


def hero_pose(name: str, k: int) -> tuple[list[str], int, int, list[tuple[int, int]]]:
    """(rows, dx, dy, sparkle cells) of pictogram ``name`` at pose k.

    Pose 0 is always the static drawing at rest, so the animated card's
    first frame IS the static card. dx/dy shift the whole drawing in icon
    pixels; sparkle cells are icon-grid coordinates (may sit outside 0..11).
    """
    base = hero_icon_rows(name)
    k %= ANIM_POSES
    if name == "trophy":
        # hop + glints at alternating corners: "winner".
        dy = (0, -1, -2, -1, 0, 0, 0, 0)[k]
        glint = {1: (-3, 1), 2: (-3, 1), 3: (14, 0), 4: (14, 0),
                 5: (13, 7), 6: (13, 7)}.get(k)
        sparks: list[tuple[int, int]] = []
        if glint:
            gx, gy = glint
            sparks = [(gx, gy - 1), (gx - 1, gy), (gx, gy), (gx + 1, gy), (gx, gy + 1)]
        return base, 0, dy, sparks
    if name == "hourglass":
        # sand runs top → bottom, then the glass is full on top again.
        top, mid = HOURGLASS_POSES["top"], HOURGLASS_POSES["mid"]
        bot = _rot180(top)
        seq = (mid, mid, bot, bot, bot, top, top, top)  # pose 0 = static
        return seq[k], 0, 0, []
    if name == "snail":
        # crawl: the ground (bottom row dots) slides back under it, the head
        # stretches out and the eye stalk reaches — reads as forward motion
        # and loops cleanly. Pose 0's ground row is the static drawing's.
        ground = "".join("#" if (c + 2 * k) % 8 == 3 else "." for c in range(12))
        rows = base[:11] + [ground]
        if k in (2, 3, 4, 5):
            rows = [r[:10] + ("##" if i >= 9 else "..") + r[10:] if 4 <= i <= 10 else r + ".."
                    for i, r in enumerate(rows)]
            rows[3] = rows[3][:12] + "#."
        return rows, 0, 0, []
    if name == "skull":
        # jaw chatter: teeth + jaw drop two pixels on odd beats.
        if (k // 2) % 2:
            return base[:9] + ["." * 12, "." * 12] + base[9:11], 0, 0, []
        return base, 0, 0, []
    if name == "sprout":
        sway = (0, 0, 1, 1, 0, 0, -1, -1)[k]
        return _shift_rows(base, 0, 6, sway), 0, 0, []
    return base, 0, 0, []


def card_stats(tier: str, *, net_roi: str = "", days_left=None,
               payback_year=None, zh: bool = False) -> list[tuple[str, str]]:
    """The user's own extra numbers for a card (beside the pictogram on the
    tall cards; rotated through the big number on the animated X card).

    LV1: net profit %. LV2-LV4 with a finite projection: days left + the
    payback year. LV4 with no positive pace: payback year "????". Unknown:
    a status line (warming up), no number. Never invents a value.
    """
    if tier == "LV1":
        r = str(net_roi or "").lstrip("+")
        if not r or r.startswith("-"):
            return []
        return [("净赚" if zh else "NET PROFIT", f"+{r}%")]
    if tier == "unknown":
        # Not a number: an honest status, so the empty state reads as
        # deliberate (M16 blind QA: the bare dashes looked like an error).
        return [("状态" if zh else "STATUS", "预热中" if zh else "WARMING UP")]
    if tier not in ("LV2", "LV3", "LV4"):
        return []
    ok_days = isinstance(days_left, int) and not isinstance(days_left, bool) and days_left >= 0
    ok_year = isinstance(payback_year, int) and not isinstance(payback_year, bool)
    if ok_days and ok_year:
        return [("剩余天数" if zh else "DAYS LEFT", str(days_left)),
                ("回本年份" if zh else "PAYBACK YEAR", str(payback_year))]
    if tier == "LV4":
        return [("回本年份" if zh else "PAYBACK YEAR", "????")]
    return []


def _corners(w: int, h: int, color: str) -> str:
    """Pixel bracket corners: 3px thick, 16 long, inset 3."""
    return "".join(
        f'<rect x="{x}" y="{y}" width="{ww}" height="{hh}" fill="{color}"/>'
        for (x, y, ww, hh) in (
            (3, 3, 16, 3), (3, 3, 3, 16),
            (w - 19, 3, 16, 3), (w - 6, 3, 3, 16),
            (3, h - 6, 16, 3), (3, h - 19, 3, 16),
            (w - 19, h - 6, 16, 3), (w - 6, h - 19, 3, 16),
        )
    )


def ladder_label_scale(labels, width: int, node: int, cap: int = 3) -> int:
    """Largest scale (<= cap) at which every node label fits its step.
    Labels draw with render_mixed (CJK cells at half scale, M16)."""
    step = (width - node) // 3
    s = cap
    while s > 1 and max(mixed_metrics(t, s)[0] for t in labels) > step - 16:
        s -= 1
    return s


def ladder_label_height(labels, scale: int) -> int:
    return max(mixed_metrics(t, scale)[1] for t in labels)


def render_ladder(tier: str, x: int, y: int, width: int, *,
                  node: int = 32, label_scale: int = 3,
                  marker: str = "YOU",
                  labels: tuple[str, ...] = LADDER_ORDER,
                  marker_scale: int | None = None,
                  lit: bool = True) -> tuple[str, int]:
    """The LV1→LV4 tier ladder: track + four nodes + YOU marker (M7).

    ``(x, y)`` is the top-left of the node row's first node; ``width`` is
    the full strip width (nodes evenly spaced inside it). The user's tier
    node is filled in tier colour with a ring around it; other nodes are
    dim outlines. The marker sits above the active node (clamped inside
    the strip) and the labels below. Straight boxes/lines only.

    Returns (svg markup, total height incl. marker + labels).
    """
    from .gif import ICONS  # noqa: F401  (keep import side-effect symmetric)
    hexc = TIER_HEX.get(tier, TIER_HEX["unknown"])
    idx = LADDER_ORDER.index(tier) if tier in LADDER_ORDER else -1
    step = (width - node) // 3
    xs = [x + i * step for i in range(4)]
    cy = y + node // 2
    ms = label_scale if marker_scale is None else marker_scale
    marker_h = mixed_metrics(marker, ms)[1] if marker else 0
    parts: list[str] = []
    # track: 3px line through the node centres, first→last
    parts.append(f'<rect x="{xs[0] + node // 2}" y="{cy - 1}" '
                 f'width="{xs[3] + node // 2 - xs[0] - node // 2}" height="3" '
                 f'fill="{LADDER_TRACK}"/>')
    for i, t in enumerate(LADDER_ORDER):
        nx = xs[i]
        if i == idx:
            # active: ring + filled node + tier-coloured label
            parts.append(f'<rect x="{nx - 7}" y="{y - 7}" width="{node + 14}" '
                         f'height="{node + 14}" fill="none" stroke="{hexc}" '
                         f'stroke-width="3"/>')
            # Animated card: the active node blinks (lit=False frames draw
            # it hollow inside the ring) — "you are here".
            if lit:
                parts.append(f'<rect x="{nx}" y="{y}" width="{node}" height="{node}" '
                             f'fill="{hexc}"/>')
            else:
                parts.append(f'<rect x="{nx}" y="{y}" width="{node}" '
                             f'height="{node}" fill="none" stroke="{hexc}" '
                             f'stroke-width="3"/>')
        else:
            parts.append(f'<rect x="{nx}" y="{y}" width="{node}" height="{node}" '
                         f'fill="none" stroke="{LADDER_DIM}" stroke-width="3"/>')
        lab = labels[i]
        lw, _ = mixed_metrics(lab, label_scale)
        lx = nx + (node - lw) // 2
        lx = max(x, min(lx, x + width - lw))  # stay in the strip
        # Labels sit 16px under the node: the active ring reaches 7px +
        # 1.5px stroke below it, so +10 left the label touching the ring
        # (M8 blind QA: 'LV4 label overlaps the box outline').
        parts.append(render_mixed(lab, lx, y + node + 16,
                                  color=hexc if i == idx else MUTED,
                                  scale=label_scale))
    if idx >= 0 and marker:
        mw, _ = mixed_metrics(marker, ms)
        mx = xs[idx] + (node - mw) // 2
        mx = max(x, min(mx, x + width - mw))  # clamp to strip
        # 20px above the node (not 10): the active-node ring reaches 7px +
        # stroke above the node top, so a 10px offset left only ~1.5px of air
        # and the marker read as sitting on the node (M7 QA 2026-12-05).
        # 28px (was 20): blind layout QA saw 'YOU' hugging the ring (~8px).
        parts.append(render_mixed(marker, mx, y - 28 - marker_h,
                                  color=hexc, scale=ms))
    total = 28 + marker_h + 10 + node + 16 + ladder_label_height(labels, label_scale)
    svg = f'<g id="ladder">{"".join(parts)}</g>'
    return (svg, total)


def render_card(platform: str, *, username: str, headline: str = "",
                recovery: str = "", version: str = DEFAULT_VERSION,
                tier: str = "", roast: str = "", icon: str | None = None,
                stats=(), frame: int | None = None) -> str:
    """A meme-first static share-card SVG for one platform key (M7 design).

    Composition (owner 2026-12-05 — 梗卡, the data card is gone): tier-
    colour wash + hairline frame + pixel brackets; LV badge + brand
    overline; the punchline headline (EN label, or the ZH label on XHS)
    auto-scaled with a tier underline; the roast line; ONE hero number
    (recovery % — the 3-decimal precision IS the joke); the LV1→LV4
    ladder with the YOU marker (the viewer's 'what am I?' hook); the big
    tier pictogram; the three-element watermark. All geometry integer,
    deterministic; watermark never omitted.

    ``stats`` (M16): extra (label, value) pairs from card_stats — the tall
    cards list them beside the pictogram; the animated X card rotates
    them through the big number. ``frame`` (M16): None = static card;
    an int = one frame of the animated card (anim_frame_state says what
    moves: pictogram pose, rotating number, blinking ladder node).
    """
    spec = PLATFORM_SIZES[platform]
    w, h = spec["width"], spec["height"]
    sx, sy = spec["safe_x"], spec["safe_y"]
    hexc = TIER_HEX.get(tier, TIER_HEX["unknown"])
    icon = icon or TIER_ICON.get(tier, "sprout")
    # Pixel font is uppercase ASCII; the verdict roast ships mixed-case
    # with an em dash (missing from the 5x5 set) — normalise, never box.
    roast = (roast or "").upper().replace("—", "-")
    zh = platform == "xhs"
    maxw = w - 2 * sx

    defs = (f'<defs><linearGradient id="wash" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{hexc}" stop-opacity="0.32"/>'
            f'<stop offset="0.62" stop-color="{hexc}" stop-opacity="0.10"/>'
            '<stop offset="1" stop-color="#101216" stop-opacity="0"/>'
            "</linearGradient></defs>")
    parts: list[str] = [
        defs,
        f'<rect width="{w}" height="{h}" fill="#101216"/>',
        f'<rect width="{w}" height="{h}" fill="url(#wash)"/>',
        f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" '
        f'stroke="{hexc}" stroke-opacity="0.55" stroke-width="3"/>',
        _corners(w, h, hexc),
    ]

    # Badge + tier text + brand overline (identity strip). Tall cards
    # (M16) use a bigger badge and stack the brand on two lines so it is
    # readable on a phone; the wide X card keeps the one-line strip.
    tall_id = not spec.get("wide")
    badge = 72 if tall_id else 56
    bx, by = sx, sy
    tag = TIER_TAG.get(tier, tier) or ""
    parts.append(f'<rect x="{bx}" y="{by}" width="{badge}" height="{badge}" '
                 f'fill="{hexc}"/>')
    # Badge draws the 12x12 hero drawing (36px / 48px in the box): the 7x7
    # skull read as a ghost/blob even here (M9 blind card QA).
    bis = 4 if tall_id else 3
    parts.append(render_icon(icon, bx + (badge - 12 * bis) // 2,
                             by + (badge - 12 * bis) // 2, scale=bis,
                             color="#101216", hero=True))
    ox = bx + badge + 18
    if tall_id:
        if tag:
            parts.append(render_text(tag, ox, by + (badge - 35) // 2, color=hexc, scale=7))
            ox += (len(tag) * 6 - 1) * 7 + 24
        name, _, rest = OVERLINE_TEXT.partition(" · ")
        parts.append(render_text(name, ox, by + 12, color=WHITE, scale=5))
        parts.append(render_text(rest, ox, by + 12 + 25 + 8, color=MUTED, scale=4))
    else:
        if tag:
            parts.append(render_text(tag, ox, by + 18, color=hexc, scale=4))
            ox += (len(tag) * 6 - 1) * 4 + 18
        parts.append(render_text(OVERLINE_TEXT, ox, by + 20,
                                 color=MUTED, scale=3))

    # Hero: the punchline (tier verdict), auto-scaled; tier underline.
    # Line advance uses each line's REAL cell height (_run_height: 5 for
    # ASCII, 11 for CJK) — a fixed 5 would overlap CJK lines and let the
    # underline cut through the glyphs (M7 QA 2026-12-05).
    y = by + badge + 26
    # The 5x5 set has no em dash: an old unknown label "ONBOARDING — NOT
    # ENOUGH HISTORY..." drew a fallback box. Treat " — " as the tier-tag
    # separator (own first line), any other dash as "-" (M10 X review).
    headline = (headline or "").replace(" — ", " · ").replace("—", "-")
    hcap = int(spec["hero_cap"])
    if _has_cjk(headline):
        # An 11-row CJK cell at the Latin cap is 2.2x taller (154px lines
        # on XHS pushed the number into the ladder, M16).
        hcap = int(spec.get("hero_cap_cjk", hcap))
    hero, hs = _hero_lines(headline, maxw, hcap)
    if spec.get("wide"):
        # Wide card: the hero may use at most two cap-height lines of
        # space, else the number band is starved (the 3-line onboarding
        # headline shrank 0.000% to scale 3). Step the cap down instead.
        budget = 2 * 5 * hcap + 2 * hcap
        for cap in range(hcap, 4, -1):
            hero, hs = _hero_lines(headline, maxw, cap)
            used = sum(_run_height(ln) * hs for ln in hero) + 2 * hs * (len(hero) - 1)
            if used <= budget:
                break
    elif len(hero) > 2 and not _has_cjk(headline):
        # Tall cards (M16): a 3-line Latin punchline crowded the pictogram
        # into the roast; prefer two lines down to scale 9.
        for cap in range(hcap - 1, 8, -1):
            h2, s2 = _hero_lines(headline, maxw, cap)
            if len(h2) <= 2:
                hero, hs = h2, s2
                break
    for ln in hero:
        parts.append(render_text(ln, sx, y, color=WHITE, scale=hs))
        y += _run_height(ln) * hs + 2 * hs
    if hero:
        y -= 2 * hs
    widest = max((text_metrics(ln)[0] for ln in hero), default=0)
    parts.append(f'<rect x="{sx}" y="{y + 8}" width="{max(widest * hs, 60)}" '
                 f'height="6" fill="{hexc}"/>')
    y = y + 8 + 6 + 24

    # Roast line (the joke), tier-coloured, word-wrapped. Tall cards
    # step the scale down from the cap until it fits 4 lines (owner
    # 2026-12-06 「字太小」: IG roast was 25px on a 1350px card).
    tall = not spec.get("wide")
    if roast and _has_cjk(roast):
        # Chinese roast (XHS, M16): mixed run, CJK at half scale.
        rs = int(spec["roast_cap"])
        rlines = _wrap_mixed(roast, maxw, rs)
        while len(rlines) > 3 and rs > 3:
            rs -= 1
            rlines = _wrap_mixed(roast, maxw, rs)
        rlines = _balanced(_wrap_mixed, roast, maxw, rs)
        for ln in rlines:
            lh = mixed_metrics(ln, rs)[1]
            parts.append(render_mixed(ln, sx, y, color=hexc, scale=rs))
            y += lh + 2 * rs
        y += 24 - 2 * rs
    elif roast:
        rcap = int(spec["roast_cap"])
        max_lines = 4 if tall else 3
        rs = rcap
        rlines = _wrap_chunk(roast, maxw // rs)
        while len(rlines) > max_lines and rs > 3:
            rs -= 1
            rlines = _wrap_chunk(roast, maxw // rs)
        if len(rlines) > max_lines:
            rlines = [roast]
            rs = _fit_scale(roast, maxw, rcap)
        else:
            rlines = _balanced(_wrap_chunk, roast, maxw // rs)
        for ln in rlines:
            parts.append(render_text(ln, sx, y, color=hexc, scale=rs))
            y += 5 * rs + 2 * rs
        y += 24 - 2 * rs
    else:
        y += 24
    top_bottom = y

    st = anim_frame_state(frame, len(stats) + 1)
    label = NUM_LABEL["xhs"] if zh else NUM_LABEL["default"]
    if tier not in LADDER_ORDER:
        # No verdict yet: a precise "0.000%" read as a total-failure result
        # (M10 blind QA). Show an honest placeholder instead.
        recovery = "--.---%"
    numbers = [(label, recovery)] + [(str(l), str(v)) for l, v in stats]
    cur_label, cur_value = numbers[st["stat"]] if frame is not None else numbers[0]
    icon_scale, iw = hero_icon_box(spec, icon)
    marker = LADDER_MARKER["xhs"] if zh else LADDER_MARKER["default"]
    marker_h = mixed_metrics(marker, int(spec["marker_scale"]))[1]
    lad_labels = LADDER_LABELS["xhs"] if zh else LADDER_LABELS["default"]
    ladder_w = min(maxw, int(spec["ladder_w"]))
    node = int(spec["ladder_node"])
    lab_scale = ladder_label_scale(lad_labels, ladder_w, node,
                                   cap=int(spec["ladder_label_cap"]))
    lx = (w - (3 * ((ladder_w - node) // 3) + node)) // 2
    # Watermark: scale 4 where it fits (tall cards), else 3 — scale 3 was
    # too small on a phone (M11 blind layout QA). Long usernames step down.
    wm_txt = watermark_text(username, version)
    wms = 3 if spec.get("wide") else 4
    while wms > 2 and mixed_metrics(wm_txt, wms)[0] > maxw:
        wms -= 1
    wm_top = h - sy - 7 * wms
    wm, _ = render_watermark(username, w, version=version,
                             y=wm_top, scale=wms, color=WM_COLOR)
    parts.append(wm)

    # Three bands on every card (M8 recompose, owner 2026-12-05):
    #   top    = identity + punchline + roast (flows from the top)
    #   middle = pictogram + number (side by side on X; stacked on the
    #            tall cards since M16)
    #   bottom = ladder + watermark, anchored to the bottom safe edge.
    # The wide X card puts the ladder BESIDE the number band (M11, owner
    # 「太挤了，利用左右的空间」).
    ladder_block = (28 + marker_h + node + 16
                    + ladder_label_height(lad_labels, lab_scale))
    gap = 72
    lscale = int(spec["num_label_scale"])
    label_h = max(mixed_metrics(lb, lscale)[1] for lb, _ in numbers)
    if spec.get("wide"):
        row_top, row_bot = top_bottom, wm_top - 28
        lx = sx + maxw - ladder_w
        ladder_top = row_top + max(0, (row_bot - row_top - ladder_block) // 2)
        band_right = lx - 80
        avail = row_bot - row_top
    else:
        ladder_top = wm_top - int(spec["ladder_gap"]) - ladder_block
        band_right = sx + maxw
        avail = ladder_top - 24 - top_bottom
    ladder_svg, _ = render_ladder(
        tier, lx, ladder_top + 28 + marker_h, ladder_w,
        node=node, label_scale=lab_scale, marker=marker, labels=lad_labels,
        marker_scale=int(spec["marker_scale"]), lit=st["lit"])
    parts.append(ladder_svg)

    pose_rows, pose_dx, pose_dy, sparks = hero_pose(icon, st["pose"])
    def draw_icon(ix: int, iy: int) -> None:
        parts.append(render_icon(icon, ix + pose_dx * icon_scale,
                                 iy + pose_dy * icon_scale, scale=icon_scale,
                                 color=hexc, hero=True, rows=pose_rows))
        for (c, r) in sparks:
            parts.append(f'<rect x="{ix + c * icon_scale}" y="{iy + r * icon_scale}" '
                         f'width="{icon_scale}" height="{icon_scale}" fill="{hexc}"/>')

    # One number scale for every rotating value, so the band never jumps.
    if spec.get("wide"):
        nx = sx + iw + gap
        vs = min(_fit_scale(v, band_right - nx, int(spec["num_cap"])) for _, v in numbers)
        while vs > 4 and label_h + 12 + _run_height(cur_value) * vs > avail:
            vs -= 1
        num_h = label_h + 12 + 5 * vs
        band_h = max(iw, num_h)
        band_top = row_top + max(0, (avail - band_h) // 2)
        draw_icon(sx, band_top + (band_h - iw) // 2)
        parts.append(f'<rect x="{sx + iw + gap // 2 - 2}" y="{band_top}" '
                     f'width="4" height="{band_h}" fill="{hexc}" '
                     f'fill-opacity="0.45"/>')
        ny = band_top + (band_h - num_h) // 2
    else:
        # Tall (M16, owner 「留白太多，字太小」): row 1 = pictogram | the
        # extra stats (days left, payback year, profit); row 2 = label;
        # row 3 = the number at full card width.
        nx = sx
        vs = min(_fit_scale(v, maxw, int(spec["num_cap"])) for _, v in numbers)
        sub_scale = int(spec["stat_scale"])
        sub = [(str(l), str(v)) for l, v in stats]
        val_scale = sub_scale * 2 - 1
        def sub_rows(l: str, v: str) -> tuple[int, int, int]:
            lh = mixed_metrics(l, sub_scale)[1]
            vh = mixed_metrics(v, val_scale)[1]
            return lh, vh, lh + 10 + vh
        sub_h = sum(sub_rows(l, v)[2] for l, v in sub) + 28 * max(0, len(sub) - 1)
        icon_s = icon_scale
        row1 = max(iw, sub_h)
        num_h = label_h + 16 + 5 * vs
        # Crowded cards (3-line headline + 4-line roast) shrink the number,
        # then the pictogram, before anything may touch the roast/ladder.
        # Shrink order when crowded: pictogram to 14, number to 12,
        # pictogram to 10, number to 6 — the number is the hero.
        while row1 + 56 + num_h > avail and (vs > 6 or icon_s > 6):
            if icon_s > 14:
                icon_s -= 1
            elif vs > 12:
                vs -= 1
            elif icon_s > 10:
                icon_s -= 1
            elif vs > 6:
                vs -= 1
            else:
                icon_s -= 1
            iw = 12 * icon_s
            row1 = max(iw, sub_h)
            num_h = label_h + 16 + 5 * vs
        icon_scale = icon_s
        block = row1 + 40 + num_h
        top = top_bottom + 16 + max(0, (avail - 16 - block) // 2)
        draw_icon(sx, top + (row1 - iw) // 2)
        if sub:
            parts.append(f'<rect x="{sx + iw + gap // 2 - 2}" y="{top}" '
                         f'width="4" height="{row1}" fill="{hexc}" '
                         f'fill-opacity="0.45"/>')
            ty = top + (row1 - sub_h) // 2
            tx = sx + iw + gap
            for l, v in sub:
                lh, vh, rh = sub_rows(l, v)
                parts.append(render_mixed(l, tx, ty, color="#cfd3da", scale=sub_scale))
                parts.append(render_mixed(v, tx, ty + lh + 10, color=hexc, scale=val_scale))
                ty += rh + 28
        ny = top + row1 + 40
    parts.append(render_mixed(cur_label, nx, ny, color="#cfd3da", scale=lscale))
    if frame is not None and len(numbers) > 1:
        # Pager: which of the rotating numbers this is (filled = now),
        # fixed just right of the widest label so it never jumps.
        dot = 3 * lscale + 2
        px = nx + max(mixed_metrics(lb, lscale)[0] for lb, _ in numbers) + 4 * lscale
        py = ny + (label_h - dot) // 2
        for i in range(len(numbers)):
            dx = px + i * (dot + 2 * lscale)
            if i == st["stat"]:
                parts.append(f'<rect x="{dx}" y="{py}" width="{dot}" height="{dot}" fill="{hexc}"/>')
            else:
                parts.append(f'<rect x="{dx + 1}" y="{py + 1}" width="{dot - 2}" height="{dot - 2}" '
                             f'fill="none" stroke="{LADDER_DIM}" stroke-width="2"/>')
    # M10: the number wears the TIER colour (always-green read as good news
    # on LV4 7% / unknown 0% in blind QA). Own group for geometry tests.
    parts.append('<g id="recovery">' + render_text(
        cur_value, nx, ny + label_h + (16 if not spec.get("wide") else 12),
        color=hexc, scale=vs) + "</g>")

    inner = "".join(parts)
    # Whole-card scale wrapper is intentionally absent: viewBox already
    # expresses platform pixels; M3 rasterises at 1:1.
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">{inner}</svg>'
    )
