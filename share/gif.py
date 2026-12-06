"""hermes-roi v0.4 share — GIF89a encoder + pixel icons + animation (M2).

Pure functions, zero third-party dependencies, zero I/O, no clock, no
randomness: the same inputs always produce byte-identical GIF bytes.

* ``ICONS`` — eight original 7x7 pixel pictograms covering the ⚡💲🌱🔥❄️💓⏳🏕️
  semantics of the proposal: self-drawn straight-line geometry, no emoji
  font data and no third-party pixel sets (copyright commitment,
  docs/PROPOSAL-share-v0.4.md §5; straight lines per the 16px-readability
  lesson from earlier visual QA).
* ``animation`` — deterministic frame sequences (palette-index grids)
  from an icon: 'rise' builds the pictogram bottom-up (blend band marks
  the not-yet-developed rows), 'flash' blinks ink/blend on fixed geometry.
* ``encode_gif`` — GIF89a writer: global colour table, NETSCAPE2.0 loop,
  graphic-control per frame, classic GIF LZW (dictionary reset on
  overflow, periodic clear codes), 255-byte sub-blocks.

Palette contract: index 0 is the background (GIF background index),
``palette[1:]`` are artist colours; the table is padded to the next
power of two (GIF colour tables are 2/4/8/... colours).
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Pixel icon library (7x7, '#' filled / '.' empty)
# --------------------------------------------------------------------------
ICONS: dict[str, list[str]] = {
    "bolt": [       # ⚡ energy saved — bold stepped zig-zag (M7 QA 2026-12-05:
                    # clean diagonal reads as lightning; the old thin neck +
                    # stray left pixels magnified into "broken robot" noise)
        "....##.",
        "...##..",
        "..##...",
        ".#####.",
        "...##..",
        "..##...",
        ".##....",
    ],
    "coin": [       # 💲 ROI money — dollar sign (M7 QA 2026-12-05: blind "what
                    # does this look like?" test on the real card — a square-hole
                    # coin read as button/washer/gem, stacked bands read as
                    # hamburger/server rack; only a real "$" glyph read as
                    # currency at a glance, even small. Key stays "coin" per the
                    # 💲 semantic that test_semantic_coverage pins.)
        "...#...",
        ".#####.",
        "##.#...",
        ".#####.",
        "...#.##",
        ".#####.",
        "...#...",
    ],
    "sprout": [     # 🌱 compounding growth — two leaf clusters + stem + soil
                    # (M7 QA 2026-12-05: the old single top bar read as an I-beam
                    # text cursor; symmetric leaf clusters read as a seedling)
        ".#...#.",
        "###.###",
        ".##.##.",
        "..#.#..",
        "...#...",
        "...#...",
        "#######",
    ],
    "flame": [      # 🔥 burn — flame block, cool core, fuel base
        ".#####.",
        "#######",
        "#..#..#",
        "#..#..#",
        "#..#..#",
        "#######",
        ".#####.",
    ],
    "snow": [       # ❄️ idle credits — straight 6-arm asterisk + hub
        "#..#..#",
        ".#...#.",
        "..#.#..",
        "#######",
        "..#.#..",
        ".#...#.",
        "#..#..#",
    ],
    "heart": [      # 💓 the "like" pulse — stepped heart, notch + apex
        ".#...#.",
        "#######",
        "#######",
        "#######",
        ".#####.",
        "..###..",
        "...#...",
    ],
    "hourglass": [  # ⏳ time running — two caps + clean converging glass (M7 QA:
                    # the old floating inner block read as a "broken safe"; this
                    # two-triangles-meet-the-neck silhouette is the hourglass trope)
        "#######",
        ".#...#.",
        "..#.#..",
        "...#...",
        "..#.#..",
        ".#...#.",
        "#######",
    ],
    "tent": [       # 🏕️ the camp — roof slope, doorway, ground line
        "...#...",
        "..###..",
        ".#####.",
        "#######",
        "...#...",
        "..#.#..",
        "#######",
    ],
    "trophy": [     # 🏆 LV1 paid off (M10, owner 2026-12-05 「换成奖杯」):
                    # blind QA read the 12x12 cup as "trophy" 5/5 where the
                    # bolt read as energy, not payback. Cup + handles, stem,
                    # base — straight runs only.
        "#######",
        "#.###.#",
        ".#####.",
        "..###..",
        "...#...",
        "..###..",
        ".#####.",
    ],
    "snail": [      # 🐌 LV3 still a long way (M12, owner 2026-12-05 「蜗牛」):
                    # the "$" read as money-positive next to "还差得远"; blind
                    # QA read the snail as "slow, patient" — the LV3 mood.
                    # Spiral shell, eye stalk, flat foot.
        ".###...",
        "##.##..",
        "#.#.#.#",
        "##..#.#",
        ".####.#",
        "#######",
        ".......",
    ],
    "skull": [      # 💀 LV4 payback-forever — the money is DEAD (M7 QA
                    # 2026-12-05: blind two-size test on the card's purple
                    # wash — the skull reads "death/loss" instantly at both
                    # 182px and 70px and scales cleanly. It is the 💀 meme
                    # shorthand for "this is dead/over", a perfect fit for
                    # LV4's "payback is a distant dream" roast.)
        "..###..",
        ".#####.",
        "#######",
        "##.#.##",
        "#######",
        "#.#.#.#",
        ".#####.",
    ],
    "tomb": [       # 🪦 LEGACY gravestone — was the LV4 icon, superseded by
                    # skull: blind card QA read every gravestone variant as
                    # bell/hat/pyramid, never a grave. Kept in the library
                    # (like tent/flame/heart/snow, also unmapped) for JS-sync
                    # parity; TIER_ICON maps no tier to it.
        "...#...",
        "..###..",
        ".#####.",
        ".#####.",
        ".#####.",
        ".#####.",
        "#######",
    ],
}

#: M9 hero pictograms (owner 2026-12-05 「先改图标，要更象形」): 12x12
#: originals for the BIG card pictogram only. The 7x7 ICONS stay the
#: source for the LV badge, the GIF frames and the JS mirror, where 16px
#: readability rules; at 84-156px a 7x7 grid could not carry a skull's
#: nose/jaw or a sprout's pot, so blind QA kept misreading them
#: (ghost/alien, tuning fork). Keys match ICONS (``coin`` = dollar).
HERO_ICONS: dict[str, list[str]] = {
    "bolt": [
        "......#####.",
        ".....#####..",
        "....#####...",
        "...#####....",
        "..#########.",
        ".#########..",
        ".....####...",
        "....####....",
        "...####.....",
        "..###.......",
        ".##.........",
        "#...........",
    ],
    "hourglass": [
        # M16: symmetric glass mid-flow (sand top + bottom) — pose 0 of the
        # animated card's sand loop (render.HOURGLASS_POSES["mid"]).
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
    "coin": [
        ".....##.....",
        "...######...",
        "..########..",
        ".###.##.##..",
        ".###.##.....",
        "..#######...",
        "...#######..",
        ".....##.###.",
        "..##.##.###.",
        "..########..",
        "...######...",
        ".....##.....",
    ],
    "skull": [
        "...######...",
        ".##########.",
        "############",
        "##...##...##",
        "##...##...##",
        "##...##...##",
        "#####..#####",
        ".####..####.",
        "..########..",
        "..#.#..#.#..",
        "..########..",
        "............",
    ],
    "sprout": [
        ".......###..",
        "......#####.",
        ".##...######",
        "####..#####.",
        "#####.##....",
        ".####.##....",
        "...####.....",
        ".....##.....",
        "############",
        ".##########.",
        "..########..",
        "..########..",
    ],
    "trophy": [
        "############",
        "#.########.#",
        "#.########.#",
        ".#.######.#.",
        "..########..",
        "...######...",
        "....####....",
        ".....##.....",
        ".....##.....",
        "....####....",
        "..########..",
        "..########..",
    ],
    "snail": [
        "............",
        "...#####....",
        "..#######...",
        ".###...###..",
        ".##.###.##.#",
        ".##.#.#.##.#",
        ".##.#...##.#",
        ".###...###.#",
        "..#######.##",
        "############",
        "############",
        "...#.......#",  # ground dots (M16 crawl loop, pose 0)
    ],
}

#: Artist default palette: [background, blend, ink] — index 1 (blend) is
#: used by the 'rise'/'flash' animations to animate on fixed geometry.
DEFAULT_PALETTE: list[tuple[int, int, int]] = [
    (16, 18, 22),     # #101216 — card bg, matches render.py
    (89, 95, 107),    # blend ink
    (232, 232, 232),  # #e8e8e8 — ink, matches render_text default colour
]


def icon_rows(name: str) -> list[str]:
    """Bitmap rows for one icon; KeyError on unknown names."""
    return list(ICONS[name])


def icon_names() -> list[str]:
    """Icon names, sorted (stable for tests / M3 panel ordering)."""
    return sorted(ICONS.keys())


def icon_size(name: str) -> tuple[int, int]:
    rows = ICONS[name]
    return (max(len(r) for r in rows), len(rows))


def _icon_mask(name: str) -> list[tuple[int, int]]:
    """(col, row) of filled pixels, top-to-bottom row order."""
    return [
        (c, r)
        for r, row in enumerate(ICONS[name])
        for c, mark in enumerate(row)
        if mark == "#"
    ]


def _blank(h: int, w: int) -> list[list[int]]:
    return [[0] * w for _ in range(h)]


def animation(
    name: str,
    *,
    frames: int = 8,
    canvas: tuple[int, int] = (32, 32),
    scale: int = 2,
    variant: str = "rise",
) -> list[list[int]]:
    """Frame sequence of palette indices for one looping animation.

    ``canvas`` is (width, height); the icon is painted at ``scale`` with
    integer-centre anchoring.

    variant 'rise'  — first four frames build the pictogram bottom-up:
      frame k (k=i%4) reveals its k+1 bottom quarters in ink (index 2);
      the two rows just above the reveal line are painted blend (index 1)
      as the "developing" edge.  Frames 4..7 hold the full icon (breath
      before the loop restarts).  Bottom-up matches the growth story.
    variant 'flash' — same geometry every frame; odd frames ink (2),
      even frames blend (1): a deterministic dim↔bright pulse.
    """
    if frames < 1:
        raise ValueError("frames must be >= 1")
    if name not in ICONS:
        raise ValueError(f"unknown icon {name!r}")
    if variant not in ("rise", "flash"):
        raise ValueError(f"unknown variant {variant!r}")
    if scale < 1:
        raise ValueError("scale must be >= 1")
    w, h = canvas
    rows = _icon_mask(name)
    icon_w = max(c for c, _ in rows) + 1
    icon_h = max(r for _, r in rows) + 1
    if icon_w * scale > w - 2 or icon_h * scale > h - 2:
        raise ValueError(f"icon {name} at scale {scale} overflows canvas {canvas}")
    ox, oy = (w - icon_w * scale) // 2, (h - icon_h * scale) // 2
    if ox + icon_w * scale >= w or oy + icon_h * scale >= h:
        raise ValueError(f"icon {name} at scale {scale} overflows canvas {canvas}")

    def paint(grid: list[list[int]], r: int, c: int, color: int) -> None:
        y0, x0 = oy + r * scale, ox + c * scale
        for dy in range(scale):
            for dx in range(scale):
                grid[y0 + dy][x0 + dx] = color

    build_n = min(4, frames)
    out: list[list[int]] = []
    for i in range(frames):
        g = _blank(h, w)
        if variant == "rise":
            if i < build_n:
                # build frame: reveal ceil(q/4 of icon_h) bottom rows in ink;
                # the two rows above the reveal line blend (developing edge)
                q = min(icon_h, (icon_h * (i + 1) + build_n - 1) // build_n)
                blend = set()
                for (c, r) in rows:
                    rr = icon_h - 1 - r  # distance from the bottom row
                    if rr < q:
                        paint(g, r, c, 2)
                    elif q < icon_h and rr < q + 2:
                        blend.add(r)
                for (c, r) in rows:
                    if r in blend:
                        paint(g, r, c, 1)
            else:
                # hold frame: full icon in ink (breath before loop reset)
                for (c, r) in rows:
                    paint(g, r, c, 2)
        else:  # flash
            color = 2 if i % 2 else 1
            for (c, r) in rows:
                paint(g, r, c, color)
        out.append(g)
    return out


# --------------------------------------------------------------------------
# GIF89a encoding
# --------------------------------------------------------------------------

def _pad_palette(palette: list[tuple[int, int, int]]) -> list[tuple[int, int, int]]:
    """Pad to the next power of two, minimum 4 (keeps LZW min width >= 2)."""
    if len(palette) < 2:
        raise ValueError("palette needs >= 2 colours")
    size = 4
    while size < len(palette):
        size *= 2
    if size > 256:
        raise ValueError("palette exceeds 256 colours")
    return list(palette[:size]) + [(0, 0, 0)] * (size - len(palette))


def _bits(palette_len: int) -> int:
    b, size = 1, 2
    while size < palette_len:
        size *= 2
        b += 1
    return b


def _lzw_stream(indices: list[int], min_width: int) -> list[int]:
    """Classic GIF LZW whose width schedule mirrors GIFLIB's decoder
    (DGifDecompressInput/DecompressLine, the ancestor of Pillow's and
    browser decoders') bit-for-bit:

    * code size starts at min_width+1; a running counter rc starts at
      eoi+1 and is incremented for EVERY code read — the leading clear
      counts too — and when rc exceeds (1 << width) (cap 12) the size
      grows for SUBSEQUENT codes. Counting pairs only (the usual
      off-by-one) corrupts every stream that ever grows the dictionary.
    * rc stops at LZ_MAX_CODE+2 (4097): no more bumps, dictionary codes
      cap at 4094 (slot < LZ_MAX_CODE); full dictionary = stop adding
      pairs, old codes stay usable, no mid-stream clear required.
    * emitting a clear resets rc to eoi+1 AND the width — exactly the
      decoder's clear branch.

    Dictionary codes begin at eoi+1 (= clear+2 = 6 for 2bpp): first pair
    slot. Deterministic, no randomness. Returns bits; caller packs
    8/byte LSB-first.
    """
    clear = 1 << min_width
    eoi = clear + 1
    rc_stop = (1 << 12) + 1   # LZ_MAX_CODE + 2
    pair_max = (1 << 12) - 2  # 4094: max assignable dictionary code
    bits: list[int] = []
    state: dict = {}

    def reset_dict() -> None:
        state["dict"] = {(i,): i for i in range(clear)}
        state["next"] = eoi + 1

    def emit(code: int) -> None:
        # 1) emit at current width — the decoder reads first
        for k in range(state["width"]):
            bits.append((code >> k) & 1)
        # 2) mirror the decoder's per-read bookkeeping
        if state["rc"] < rc_stop:
            state["rc"] += 1
            if state["rc"] > (1 << state["width"]) and state["width"] < 12:
                state["width"] += 1
        if code == clear:
            state["rc"] = eoi + 1
            state["width"] = min_width + 1
            reset_dict()

    state["rc"] = eoi + 1
    state["width"] = min_width + 1
    reset_dict()
    for px in indices:
        if px >= clear:
            raise ValueError(
                f"index {px} >= 2^{min_width} exceeds LZW min code size"
            )
    emit(clear)  # counted before the reset — decoder parity
    run: tuple[int, ...] | None = None
    for px in indices:
        if run is None:
            run = (px,)
            continue
        pair = run + (px,)
        if pair in state["dict"]:
            run = pair
            continue
        emit(state["dict"][run])
        if state["next"] <= pair_max:
            # dictionary not full: assign next pair code
            state["dict"][pair] = state["next"]
            state["next"] += 1
        # dictionary full: GIFLIB-compatible — keep reusing old codes
        run = (px,)
    if run is not None:
        emit(state["dict"][run])
    emit(eoi)
    return bits


def _pack_bytes(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for k, b in enumerate(bits[i:i + 8]):
            byte |= b << k
        out.append(byte)
    return bytes(out)


def _sub_blocks(data: bytes) -> bytes:
    parts = []
    i = 0
    while i < len(data):
        n = min(255, len(data) - i)
        parts.append(bytes([n]) + data[i:i + n])
        i += n
    parts.append(b"\x00")
    return b"".join(parts)


def encode_gif(
    frames: list[list[list[int]]],  # each frame = rows of palette indices
    palette: list[tuple[int, int, int]],
    *,
    delays: tuple[int, ...] | None = None,
    loop: bool = True,
) -> bytes:
    """GIF89a bytes from index-grid frames.

    Each frame is a list of rows of palette indices; all frames share one
    (height, width) and are non-empty.  ``delays`` are in 1/100 s per
    frame (default 33 ≈ 30 fps, GIF floor 4).  ``loop`` writes the
    NETSCAPE2.0 infinite-loop block (only for >1 frame; IG/XHS show only
    frame 1 per render.PLATFORM_SIZES['ig'/'xhs']['anim'] — M3 picks per
    platform).  Deterministic: no timestamps, dict-order dependence, or
    randomness.
    """
    if not frames:
        raise ValueError("need at least one frame")
    h, w = len(frames[0]), len(frames[0][0])
    if h == 0 or w == 0:
        raise ValueError("frame has zero area")
    for f in frames:
        if len(f) != h or any(len(row) != w for row in f):
            raise ValueError("all frames must share one size")
        for row in f:
            for idx in row:
                if not 0 <= idx < 256:
                    raise ValueError("index out of range")
    pal = _pad_palette(list(palette))
    bpp = _bits(len(pal))
    if delays is None:
        delays = (33,) * len(frames)
    if len(delays) != len(frames):
        raise ValueError("delays length must match frames")

    out = bytearray()
    out += b"GIF89a"
    out += bytes([w & 255, w >> 8, h & 255, h >> 8])
    out.append(0x80 | ((bpp - 1) << 4) | (bpp - 1))  # GCT flag + size
    out.append(0)   # background index 0
    out.append(0)   # 0 = square pixels
    out += b"".join(bytes(c) for c in pal)
    if loop and len(frames) > 1:
        out += b"\x21\xff\x0b" + b"NETSCAPE2.0"
        out += b"\x03\x01" + bytes([0x00, 0x00])  # sub-id 1, loop 0 = forever
        out.append(0x00)
    for i, frame in enumerate(frames):
        delay = max(4, int(delays[i]))
        out += b"\x21\xf9\x04"
        out.append(0x04)  # disposal method 1, no user input, no transparency
        out += bytes([delay & 255, delay >> 8])
        out.append(0x00)  # transparent index
        out.append(0x00)  # GCE block terminator
        out += b"\x2c" + bytes([0, 0, 0, 0])
        out += bytes([w & 255, w >> 8, h & 255, h >> 8])
        out.append(bpp - 1)  # image packed: no local table, no interlace
        out.append(bpp)      # LZW minimum code size
        flat = [idx for row in frame for idx in row]
        out += _sub_blocks(_pack_bytes(_lzw_stream(flat, bpp)))
    out.append(0x3B)  # GIF trailer
    return bytes(out)
