// ROI — Return on Intelligence · native page (T03 + T04b-wire + design pass v3).
//
// Self-contained ESM: no JSX, no build step. Imports only `react` and
// `@hermes/plugin-sdk`, both provided by the Hermes Desktop runtime
// (verified against the installed hermes-activity bundle's import
// specifiers and the desktop-plugin-sdk docs: the only importable
// specifiers are `@hermes/plugin-sdk`, `react`, `react/jsx-runtime`).
// The shipped artifact IS this file.
//
// Product rules baked in (owner decisions, 2026-11-02):
//  1. ROI is machine-GLOBAL: scope=all by default. The page never follows
//     the active profile tab — switching tabs must not change the numbers.
//  2. "Local" is user-declared: a tick-list of model names (current and
//     historical) is passed as local_models=; the loopback URL check stays
//     only a candidate hint. Models deployed over a LAN IP / proxy / docker
//     are local if the user ticks them, even when Hermes sees a remote URL.
//
// Backend: dashboard/plugin_api.py, mounted at /api/plugins/hermes-roi/.
// The plugin id MUST equal dashboard/manifest.json's "name" — that is what
// scopes ctx.rest() to this backend (verified against the installed
// home-dashboard pair: id "home-dashboard" == manifest name).
//
// Layout v3 (2026-11-05, owner: "iterate on our original design mockup"):
//  - Verdict banner: tier icon + "[ LV4 · PAYBACK IS A DISTANT DREAM ]"
//    English-first (catalog rule, maintainer review 2026-11-22); Chinese copy
//    stays as a secondary subtitle. Roast + countdown below.
//  - Two panels: HARDWARE RECOVERY (3dp) | PROJECTED BREAK-EVEN + live countdown.
//  - Stat strip: Hardware Cost / Cloud-Equivalent / Pace (30d) / Net ROI.
//  - Row: CUMULATIVE SAVINGS SVG chart (solid actuals + dashed projection +
//    dashed cost line) | SETTINGS list (label → control rows).
//  - Tier ladder LV1–LV4 (zh + en), active highlighted.
//  - Machine-wide usage (T03) below the fold, de-emphasized.
// All money is an explicit cloud-equivalent ESTIMATE against the user's
// own hardware cost — hypothetical, never money earned (D-018~D-022).

import { createElement as h, useState, useEffect } from "react";
import {
  useQuery,
  ROUTES_AREA,
  SIDEBAR_NAV_AREA,
  Skeleton,
} from "@hermes/plugin-sdk";

// Theme: the app's real --ui-* tokens (names verified against the desktop
// build's stylesheet), with graceful fallbacks if a token is unavailable.
const TEXT = "var(--ui-text-primary, inherit)";
const SOFT = "var(--ui-text-secondary, inherit)";
const MUTED = "var(--ui-text-tertiary, inherit)";
const ACCENT = "var(--ui-accent, inherit)";
const BORDER = "var(--ui-stroke-secondary, inherit)";
const HAIRLINE = "var(--ui-stroke-tertiary, inherit)";
const PANEL = "var(--ui-bg-chrome, transparent)";
const CARD_BG = "var(--ui-widget-surface-background, transparent)";
const GREEN = "var(--ui-green, #4ade80)";
const CYAN = "var(--ui-cyan, #22d3ee)";
const YELLOW = "var(--ui-yellow, #facc15)";
const PURPLE = "var(--ui-purple, #a78bfa)";
const RED = "var(--ui-red, #f87171)";
// Tier theme colours (owner 2026-11-05 "propose a theme colour per level"):
// a warm→cool emotional sweep — you won (gold) → near (green) → grinding
// (amber fire) → it's a dream (purple). LV1/LV3 have no native --ui token,
// so they pin a hex.
const GOLD = "#fcd34d";  // LV1 — paid off, absolute legend (gold trophy)
const AMBER = "#fb923c"; // LV3 — still a long way, keep grinding (the grind's fire)
const MONO = "ui-monospace, SFMono-Regular, Menlo, monospace";

const TIER_COLOR = { LV1: GOLD, LV2: GREEN, LV3: AMBER, LV4: PURPLE, unknown: MUTED };
// RGB components per tier, for the bold gradient wash + glow (daring colour,
// owner 2026-11-05). Match the TIER_COLOR hexes above.
const TIER_RGB = { LV1: "252,211,77", LV2: "74,222,128", LV3: "251,146,60", LV4: "167,139,250", unknown: "148,163,184" };
const tierRGB = (t) => TIER_RGB[t] || TIER_RGB.unknown;

/*SHARE-CORE-START*/
// ── M13 share core ── JS port of share/render.py (meme card) + captions ──
// Byte-sync rule: the marked block mirrors share/render.py exactly (same
// geometry, same tables). tests/test_share_plugin_sync.py runs it in node and
// asserts byte-equality with render.render_card / watermark_text / copy on a
// case matrix. The glyph + platform tables are GENERATED from share/render.py
// by scripts/gen_share_core.py; captions mirror share/copy.py. Regenerate,
// never hand-edit.
const SHARE_VERSION = "0.4";
const SHARE_PLATFORMS = {"x": {"width": 1200, "height": 675, "ratio": "16:9", "safe_x": 48, "safe_y": 48, "anim": true, "file": "twitter.png", "wide": true, "hero_cap": 11, "num_cap": 11, "roast_cap": 4, "icon_px": 84, "ladder_w": 440, "ladder_node": 32, "marker_scale": 3, "ladder_label_cap": 3, "num_label_scale": 4, "ladder_gap": 64, "stat_scale": 3}, "ig": {"width": 1080, "height": 1350, "ratio": "4:5", "safe_x": 54, "safe_y": 68, "anim": false, "file": "ig.png", "hero_cap": 14, "num_cap": 24, "roast_cap": 7, "icon_px": 216, "ladder_w": 940, "ladder_node": 52, "marker_scale": 5, "ladder_label_cap": 5, "num_label_scale": 6, "ladder_gap": 56, "stat_scale": 6, "hero_cap_cjk": 9}, "xhs": {"width": 1080, "height": 1440, "ratio": "3:4", "safe_x": 54, "safe_y": 144, "anim": false, "file": "xhs.png", "hero_cap": 14, "num_cap": 24, "roast_cap": 7, "icon_px": 216, "ladder_w": 940, "ladder_node": 52, "marker_scale": 5, "ladder_label_cap": 5, "num_label_scale": 6, "ladder_gap": 56, "stat_scale": 6, "hero_cap_cjk": 9}};
const SHARE_GLYPHS = {
" ": [
".....",
".....",
".....",
".....",
"....."
],
"A": [
".###.",
"#...#",
"#####",
"#...#",
"#...#"
],
"B": [
"####.",
"#...#",
"####.",
"#...#",
"####."
],
"C": [
".###.",
"#...#",
"#....",
"#...#",
".###."
],
"D": [
"####.",
"#...#",
"#...#",
"#...#",
"####."
],
"E": [
"#####",
"#....",
"#####",
"#....",
"#####"
],
"F": [
"#####",
"#....",
"#####",
"#....",
"#...."
],
"G": [
".####",
"#....",
"#.###",
"#...#",
".###."
],
"H": [
"#...#",
"#...#",
"#####",
"#...#",
"#...#"
],
"I": [
"#####",
"..#..",
"..#..",
"..#..",
"#####"
],
"J": [
"#####",
"..#..",
"..#..",
"#..#.",
".##.."
],
"K": [
"#...#",
"#..#.",
"#.#..",
"#..#.",
"#...#"
],
"L": [
"#....",
"#....",
"#....",
"#....",
"#####"
],
"M": [
"##.##",
"#.#.#",
"#.#.#",
"#...#",
"#...#"
],
"N": [
"#...#",
"##..#",
"#.#.#",
"#..##",
"#...#"
],
"O": [
".###.",
"#...#",
"#...#",
"#...#",
".###."
],
"P": [
"#####",
"#...#",
"#####",
"#....",
"#...."
],
"Q": [
".###.",
"#...#",
"#...#",
"#..#.",
"..##."
],
"R": [
"#####",
"#...#",
"#####",
"#..#.",
"#...#"
],
"S": [
"#####",
"#....",
".###.",
"....#",
".####"
],
"T": [
"#####",
"..#..",
"..#..",
"..#..",
"..#.."
],
"U": [
"#...#",
"#...#",
"#...#",
"#...#",
".###."
],
"V": [
"#...#",
"#...#",
"#...#",
".#.#.",
"..#.."
],
"W": [
"#...#",
"#...#",
"#.#.#",
"#.#.#",
".#.#."
],
"X": [
"#...#",
".#.#.",
"..#..",
".#.#.",
"#...#"
],
"Y": [
"#...#",
"#...#",
".#.#.",
"..#..",
"..#.."
],
"Z": [
"#####",
"...#.",
"..#..",
".#...",
"#####"
],
"0": [
".###.",
"#..##",
"#.#.#",
"##..#",
".###."
],
"1": [
"..#..",
"###..",
"..#..",
"..#..",
"#####"
],
"2": [
"####.",
"....#",
"..###.",
".#...",
"#####"
],
"3": [
"####.",
"....#",
".###.",
"....#",
"####."
],
"4": [
"#..#.",
"#...#",
"#####",
"...#.",
"...#."
],
"5": [
"#####",
"#....",
"####.",
"....#",
"####."
],
"6": [
".###.",
"#....",
"####.",
"#...#",
".###."
],
"7": [
"#####",
"....#",
"...#.",
"..#..",
"..#.."
],
"8": [
".###.",
"#...#",
".###.",
"#...#",
".###."
],
"9": [
".###.",
"#...#",
".####",
"....#",
".###."
],
".": [
".....",
".....",
".....",
".....",
"..#.."
],
",": [
".....",
".....",
".....",
".....",
".#..."
],
":": [
".....",
"..##.",
".....",
"..##.",
"....."
],
";": [
".....",
"..##.",
".....",
"..##.",
"..#.."
],
"!": [
"..#..",
"..#..",
"..#..",
".....",
"..#.."
],
"?": [
".###.",
"...#.",
"..##.",
".....",
"..#.."
],
"'": [
"..#..",
"..#..",
".....",
".....",
"....."
],
"\"": [
"..#..",
"#.#..",
".....",
".....",
"....."
],
"(": [
"..##.",
".#...",
".#...",
".#...",
"..##."
],
")": [
".##..",
"...#.",
"...#.",
"...#.",
".##.."
],
"-": [
".....",
".....",
"#####",
".....",
"....."
],
"_": [
".....",
".....",
".....",
".....",
"#####"
],
"+": [
".....",
"..#..",
".###.",
"..#..",
"....."
],
"=": [
".....",
".###.",
".....",
".###.",
"....."
],
"@": [
".###.",
"#...#",
"#.###",
"#...#",
".###."
],
"#": [
".#.#.",
"#####",
".#.#.",
"#####",
".#.#."
],
"%": [
"#...#",
"...#.",
"..#..",
".#...",
"#...#"
],
"$": [
"#####",
"#..#.",
".###.",
"..#.#",
".####"
],
"&": [
".##..",
"#..#.",
"#.#..",
"#..#.",
".##.#"
],
"*": [
".....",
"#.#.#",
".###.",
"#.#.#",
"....."
],
"/": [
"....#",
"...#.",
"..#..",
".#...",
"#...."
],
"·": [
".....",
".....",
"..#..",
"..#..",
"....."
]
};
const SHARE_FALLBACK = ["#####", "#...#", "#.#.#", "#...#", "#####"];
const SHARE_CJK_GLYPHS = {"回": ["###########", "#.........#", "#.........#", "#..#####..#", "#..#...#..#", "#..#...#..#", "#..#...#..#", "#..#####..#", "#.........#", "#.........#", "###########"], "本": [".....#.....", ".....#.....", "###########", "...#.#.#...", "...#.#.#...", "...#.#.#...", "..#..#..#..", "..#..#..#..", ".#.#####.#.", "#....#....#", ".....#....."], "了": [".#########.", ".........#.", "........#..", ".......#...", "......#....", "......#....", "......#....", "......#....", "......#....", "......#....", "....###...."], "太": [".....#.....", ".....#.....", ".....#.....", "###########", ".....#.....", "....#.#....", "....#.#....", "...#...#...", "...#...#...", "..#.#...#..", "##...#...##"], "强": ["###..#####.", "..#..#...#.", "..#..#####.", "###....#...", "#...#######", "#...#..#..#", "###.#..#..#", "..#.#######", "..#....#...", "..#....#.#.", "##..#####.#"], "马": [".########..", "........#..", "..#.....#..", "..#.....#..", "..#.....#..", "..#########", "..........#", "..........#", "########..#", "..........#", ".......###."], "上": [".....#.....", ".....#.....", ".....#.....", ".....#.....", ".....#####.", ".....#.....", ".....#.....", ".....#.....", ".....#.....", ".....#.....", "###########"], "还": ["#..########", ".#.....#...", "......#....", "......#....", "##...##.#..", ".#..#.#..#.", ".#.#..#...#", ".#....#....", ".#....#....", "#.#........", "#..########"], "差": ["...#...#...", "###########", ".....#.....", ".#########.", "....#......", "###########", "...#.......", "..########.", ".#....#....", "#.....#....", "..#########"], "得": ["..#.######.", ".#..#....#.", "#...######.", "..#.#....#.", ".#..######.", "##.........", ".#.########", ".#......#..", ".#.########", ".#..#...#..", ".#...#.##.."], "远": ["#...######.", ".#.........", "...........", "...########", "##...#..#..", ".#...#..#..", ".#..#...#..", ".#..#...#.#", ".#.#....###", "#.#........", "#..########"], "再": ["###########", ".....#.....", ".#########.", ".#...#...#.", ".#########.", ".#...#...#.", ".#...#...#.", "###########", ".#.......#.", ".#.......#.", ".#.....###."], "接": [".#.....#...", ".#..#######", "###..#...#.", ".#....#.#..", ".#..#######", ".##....#...", "##..#######", ".#....#..#.", ".#...#..#..", ".#....###..", "##..##...##"], "厉": [".##########", ".#.........", ".##########", ".#..#......", ".#..#......", ".#..######.", ".#..#....#.", ".#..#....#.", ".#.#.....#.", ".#.#.....#.", "#.#....##.."], "遥": ["#..########", ".#..#.#...#", ".....#.#.#.", "##..#######", ".#.#...#...", ".#.########", ".#.....#...", ".#.#...#..#", ".#.########", "#.#........", "#..########"], "无": [".#########.", ".....#.....", ".....#.....", ".....#.....", "###########", "....#.#....", "....#.#....", "...#..#....", "...#..#...#", "..#...#...#", "##....#####"], "期": [".#..#..####", "######.#..#", ".#..#..#..#", ".####..####", ".#..#..#..#", ".####..#..#", ".#..#..####", "######.#..#", ".......#..#", ".#..#.#...#", "#....#...##"], "数": ["#..#.#.#...", ".#.##..#...", "######.####", "..##..#..#.", ".#.##..#.#.", "#..#.#.#.#.", "..#....#.#.", "######.#.#.", "..#..#..#..", "..###..#.#.", "##...##...#"], "据": [".#..#######", ".#..#.....#", "###.#.....#", ".#..#######", ".#..#...#..", ".##.#######", "##..#...#..", ".#..#.#####", ".#..#.#...#", ".#..#.#...#", "##.#..#####"], "不": ["###########", "......#....", ".....#.....", "....##.....", "...#.#.#...", "..#..#..#..", "##...#...#.", ".....#....#", ".....#.....", ".....#.....", ".....#....."], "足": [".#########.", ".#.......#.", ".#.......#.", ".#.......#.", ".#########.", ".....#.....", "..#..#.....", "..#..#####.", "..#..#.....", ".#.###.....", "#.....#####"], "暂": ["..#......##", "#####.###..", ".#....#....", "#.#...#####", "#####.#..#.", "..#..#...#.", ".#########.", ".#.......#.", ".#########.", ".#.......#.", ".#########."], "评": ["#...#######", ".#.....#...", "....#..#..#", ".....#.#.#.", "##.....#...", ".#..#######", ".#.....#...", ".#.....#...", ".#.#...#...", ".##....#...", ".#.....#..."], "价": ["..#....#...", "..#...#.#..", ".#...#...#.", ".#.##.....#", "##...#...#.", ".#...#...#.", ".#...#...#.", ".#...#...#.", ".#...#...#.", ".#...#...#.", ".#..#....#."], "你": ["..#.#......", "..#.#######", ".#..#.....#", ".#.#...#..#", "##.....#...", ".#...#.#.#.", ".#...#.#.#.", ".#..#..#..#", ".#.#...#..#", ".#.....#...", ".#....##..."], "率": [".....#.....", "###########", ".#...#...#.", "..#.#.#.#..", ".....#.....", ".#..#.#..#.", "#..#####..#", ".....#.....", "###########", ".....#.....", ".....#....."]};
const SHARE_CJK_NORM = {"！": "!"};
const SHARE_ICONS = {"bolt": ["....##.", "...##..", "..##...", ".#####.", "...##..", "..##...", ".##...."], "coin": ["...#...", ".#####.", "##.#...", ".#####.", "...#.##", ".#####.", "...#..."], "sprout": [".#...#.", "###.###", ".##.##.", "..#.#..", "...#...", "...#...", "#######"], "flame": [".#####.", "#######", "#..#..#", "#..#..#", "#..#..#", "#######", ".#####."], "snow": ["#..#..#", ".#...#.", "..#.#..", "#######", "..#.#..", ".#...#.", "#..#..#"], "heart": [".#...#.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."], "hourglass": ["#######", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#######"], "tent": ["...#...", "..###..", ".#####.", "#######", "...#...", "..#.#..", "#######"], "trophy": ["#######", "#.###.#", ".#####.", "..###..", "...#...", "..###..", ".#####."], "snail": [".###...", "##.##..", "#.#.#.#", "##..#.#", ".####.#", "#######", "......."], "skull": ["..###..", ".#####.", "#######", "##.#.##", "#######", "#.#.#.#", ".#####."], "tomb": ["...#...", "..###..", ".#####.", ".#####.", ".#####.", ".#####.", "#######"]};
const SHARE_HERO_ICONS = {"bolt": ["......#####.", ".....#####..", "....#####...", "...#####....", "..#########.", ".#########..", ".....####...", "....####....", "...####.....", "..###.......", ".##.........", "#..........."], "hourglass": ["############", ".#........#.", "..#......#..", "...######...", "....####....", ".....##.....", ".....##.....", "....####....", "...#.##.#...", "..########..", ".##########.", "############"], "coin": [".....##.....", "...######...", "..########..", ".###.##.##..", ".###.##.....", "..#######...", "...#######..", ".....##.###.", "..##.##.###.", "..########..", "...######...", ".....##....."], "skull": ["...######...", ".##########.", "############", "##...##...##", "##...##...##", "##...##...##", "#####..#####", ".####..####.", "..########..", "..#.#..#.#..", "..########..", "............"], "sprout": [".......###..", "......#####.", ".##...######", "####..#####.", "#####.##....", ".####.##....", "...####.....", ".....##.....", "############", ".##########.", "..########..", "..########.."], "trophy": ["############", "#.########.#", "#.########.#", ".#.######.#.", "..########..", "...######...", "....####....", ".....##.....", ".....##.....", "....####....", "..########..", "..########.."], "snail": ["............", "...#####....", "..#######...", ".###...###..", ".##.###.##.#", ".##.#.#.##.#", ".##.#...##.#", ".###...###.#", "..#######.##", "############", "############", "...#.......#"]};
const SHARE_TIER_HEX = {"LV1": "#fcd34d", "LV2": "#4ade80", "LV3": "#fb923c", "LV4": "#a78bfa", "unknown": "#94a3b8"};
const SHARE_TIER_ICON = {"LV1": "trophy", "LV2": "hourglass", "LV3": "snail", "LV4": "skull", "unknown": "sprout"};
const SHARE_TIER_TAG = {"unknown": "ROI"};
const SHARE_LADDER_ORDER = ["LV1", "LV2", "LV3", "LV4"];
const SHARE_LADDER_MARKER = {"default": "YOU", "xhs": "你"};
const SHARE_LADDER_LABELS = {"default": ["PAID", "SOON", "FAR", "NEVER"], "xhs": ["回本了", "马上", "还远", "无期"]};
const SHARE_NUM_LABEL = {"default": "RECOVERY", "xhs": "回本率"};
const SHARE_ROAST_ZH = {"LV1": "// 照这速度，它已经在给下一台机器攒钱了。", "LV2": "// 照这速度，保修卡还没捂热就回本了。", "LV3": "// 照这速度，唯一在升值的只有你的耐心。", "LV4": "// 照这速度，下一块显卡都会比它先退休。", "unknown": "// 还没有速度可言，先让它多跑几天。"};
const SHARE_HOURGLASS_POSES = {"top": ["############", ".##########.", "..########..", "...######...", "....####....", ".....##.....", ".....##.....", "....#..#....", "...#....#...", "..#......#..", ".#........#.", "############"], "mid": ["############", ".#........#.", "..#......#..", "...######...", "....####....", ".....##.....", ".....##.....", "....####....", "...#.##.#...", "..########..", ".##########.", "############"]};
const SHARE_ANIM_DELAY_CS = 12;
const SHARE_ANIM_HOLD = 16;
const SHARE_ANIM_POSES = 8;
// Packed 11x11 GB2312 + kana glyphs (share/cjk_bulk.py, Fusion Pixel,
// SIL OFL-1.1): user text such as Chinese usernames (M16).
const SHARE_CJK_BULK_CHARS = "¤§¨°±×÷―‖‘’“”…‰′″※℃№←↑→↓⌒■□▲△◆◇○◎●★☆♀♂　、。〃々〈〉《》「」『』【】〓〔〕〖〗ぁあぃいぅうぇえぉおかがきぎくぐけげこごさざしじすずせぜそぞただちぢっつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもゃやゅゆょよらりるれろゎわゐゑをんァアィイゥウェエォオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂッツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモャヤュユョヨラリルレロヮワヰヱヲンヴヵヶ・一丁七万丈三上下丌不与丐丑专且丕世丘丙业丛东丝丞丢两严丧丨个丫丬中丰串临丶丸丹为主丽举丿乃久乇么义之乌乍乎乏乐乒乓乔乖乘乙乜九乞也习乡书乩买乱乳乾了予争事二亍于亏云互亓五井亘亚些亟亠亡亢交亥亦产亨亩享京亭亮亲亳亵人亻亿什仁仂仃仄仅仆仇仉今介仍从仑仓仔仕他仗付仙仝仞仟仡代令以仨仪仫们仰仲仳仵件价任份仿企伉伊伍伎伏伐休众优伙会伛伞伟传伢伤伥伦伧伪伫伯估伲伴伶伸伺似伽佃但位低住佐佑体何佗佘余佚佛作佝佞佟你佣佤佥佧佩佬佯佰佳佴佶佻佼佾使侃侄侈侉例侍侏侑侔侗供依侠侣侥侦侧侨侩侪侬侮侯侵便促俄俅俊俎俏俐俑俗俘俚俜保俞俟信俣俦俨俩俪俭修俯俱俳俸俺俾倌倍倏倒倔倘候倚倜借倡倥倦倨倩倪倬倭倮债值倾偃假偈偌偎偏偕做停健偬偶偷偻偾偿傀傅傈傍傣傥傧储傩催傲傺傻像僖僚僦僧僬僭僮僳僵僻儆儇儋儒儡儿兀允元兄充兆先光克免兑兔兕兖党兜兢入全八公六兮兰共关兴兵其具典兹养兼兽冀冁冂内冈冉册再冒冕冖冗写军农冠冢冤冥冫冬冯冰冱冲决况冶冷冻冼冽净凄准凇凉凋凌减凑凛凝几凡凤凫凭凯凰凳凵凶凸凹出击凼函凿刀刁刂刃分切刈刊刍刎刑划刖列刘则刚创初删判刨利别刭刮到刳制刷券刹刺刻刽刿剀剁剂剃削剌前剐剑剔剖剜剞剡剥剧剩剪副割剽剿劁劂劈劐劓力劝办功加务劢劣动助努劫劬劭励劲劳劾势勃勇勉勋勐勒勖勘募勤勰勹勺勾勿匀包匆匈匍匏匐匕化北匙匚匝匠匡匣匦匪匮匹区医匾匿十千卅升午卉半华协卑卒卓单卖南博卜卞卟占卡卢卣卤卦卧卩卫卮卯印危即却卵卷卸卺卿厂厄厅历厉压厌厍厕厘厚厝原厢厣厥厦厨厩厮厶去县叁参又叉及友双反发叔取受变叙叛叟叠口古句另叨叩只叫召叭叮可台叱史右叵叶号司叹叻叼叽吁吃各吆合吉吊同名后吏吐向吒吓吕吖吗君吝吞吟吠吡吣否吧吨吩含听吭吮启吱吲吴吵吸吹吻吼吾呀呃呆呈告呋呐呒呓呔呕呖呗员呙呛呜呢呤呦周呱呲味呵呶呷呸呻呼命咀咂咄咆咋和咎咏咐咒咔咕咖咙咚咛咝咣咤咦咧咨咩咪咫咬咭咯咱咳咴咸咻咽咿哀品哂哄哆哇哈哉哌响哎哏哐哑哒哓哔哕哗哙哚哜哝哞哟哥哦哧哨哩哪哭哮哲哳哺哼哽哿唁唆唇唉唏唐唑唔唛唠唢唣唤唧唪唬售唯唰唱唳唷唼唾唿啁啃啄商啉啊啐啕啖啜啡啤啥啦啧啪啬啭啮啵啶啷啸啻啼啾喀喁喂喃善喇喈喉喊喋喏喑喔喘喙喜喝喟喧喱喳喵喷喹喻喽喾嗄嗅嗉嗌嗍嗑嗒嗓嗔嗖嗜嗝嗟嗡嗣嗤嗥嗦嗨嗪嗫嗬嗯嗲嗳嗵嗷嗽嗾嘀嘁嘈嘉嘌嘎嘏嘘嘛嘞嘟嘣嘤嘧嘬嘭嘱嘲嘴嘶嘹嘻嘿噌噍噎噔噗噘噙噜噢噤器噩噪噫噬噱噶噻噼嚅嚆嚎嚏嚓嚣嚯嚷嚼囊囔囗囚四囝回囟因囡团囤囫园困囱围囵囹固国图囿圃圄圆圈圉圊圜土圣在圩圪圬圭圮圯地圳圹场圻圾址坂均坊坌坍坎坏坐坑块坚坛坜坝坞坟坠坡坤坦坨坩坪坫坭坯坳坶坷坻坼垂垃垄垅垆型垌垒垓垛垠垡垢垣垤垦垧垩垫垭垮垲垴垸埂埃埋城埏埒埔埕埘埙埚埝域埠埤埭埯埴埸培基埽堀堂堆堇堋堍堑堕堙堞堠堡堤堪堰堵塄塌塍塑塔塘塞塥填塬塾墀墁境墅墉墒墓墙增墟墨墩壁壅壑壕壤士壬壮声壳壶壹夂处备复夏夔夕外夙多夜够夤夥大天太夫夭央夯失头夷夸夹夺夼奁奂奄奇奈奉奋奎奏契奔奕奖套奘奚奠奢奥女奴奶奸她好妁如妃妄妆妇妈妊妍妒妓妖妗妙妞妣妤妥妨妩妪妫妮妯妲妹妻妾姆姊始姐姑姒姓委姗姘姚姜姝姣姥姨姬姹姻姿威娃娄娅娆娇娈娉娌娑娓娘娜娟娠娣娥娩娱娲娴娶娼婀婆婉婊婕婚婢婧婪婴婵婶婷婺婿媒媚媛媪媲媳媸媾嫁嫂嫉嫌嫒嫔嫖嫘嫜嫡嫣嫦嫩嫫嫱嬉嬖嬗嬲嬴嬷孀子孑孓孔孕字存孙孚孛孜孝孟孢季孤孥学孩孪孬孰孱孳孵孺孽宀宁它宄宅宇守安宋完宏宓宕宗官宙定宛宜宝实宠审客宣室宥宦宪宫宰害宴宵家宸容宽宾宿寂寄寅密寇富寐寒寓寝寞察寡寤寥寨寮寰寸对寺寻导寿封射将尉尊小少尔尕尖尘尚尜尝尢尤尥尧尬就尴尸尹尺尻尼尽尾尿局屁层居屈屉届屋屎屏屐屑展屙属屠屡屣履屦屮屯山屹屺屿岁岂岈岌岍岐岑岔岖岗岘岙岚岛岜岢岣岩岫岬岭岱岳岵岷岸岽岿峁峄峋峒峙峡峤峥峦峨峪峭峰峻崂崃崆崇崎崔崖崛崞崤崦崧崩崭崮崴崽崾嵇嵊嵋嵌嵘嵛嵝嵩嵫嵬嵯嵴嶂嶙嶝嶷巅巍巛川州巡巢工左巧巨巩巫差巯己已巳巴巷巽巾币市布帅帆师希帏帐帑帔帕帖帘帙帚帛帜帝带帧席帮帱帷常帻帼帽幂幄幅幌幔幕幛幞幡幢干平年并幸幺幻幼幽广庀庄庆庇床庋序庐庑库应底庖店庙庚府庞废庠庥度座庭庳庵庶康庸庹庾廉廊廑廒廓廖廛廨廪廴延廷建廾廿开弁异弃弄弈弊弋式弑弓引弗弘弛弟张弥弦弧弩弪弭弯弱弹强弼彀彐归当录彖彗彝彡形彤彦彩彪彬彭彰影彳彷役彻彼往征徂径待徇很徉徊律後徐徒徕得徘徙徜御徨循徭微徵德徼徽心忄必忆忉忌忍忏忐忑忒忖志忘忙忝忠忡忤忧忪快忭忮忱念忸忻忽忾忿怀态怂怃怄怅怆怊怍怎怏怒怔怕怖怙怛怜思怠怡急怦性怨怩怪怫怯怵总怼怿恁恂恃恋恍恐恒恕恙恚恝恢恣恤恧恨恩恪恫恬恭息恰恳恶恸恹恺恻恼恽恿悃悄悉悌悍悒悔悖悚悛悝悟悠患悦您悬悭悯悱悲悴悸悻悼情惆惊惋惑惕惘惚惜惝惟惠惦惧惨惩惫惬惭惮惯惰想惴惶惹惺愀愁愆愈愉愍愎意愕愚感愠愣愤愦愧愫愿慈慊慌慎慑慕慝慢慧慨慰慵慷憋憎憔憝憧憨憩憬憷憾懂懈懊懋懑懒懔懦懵懿戆戈戊戋戌戍戎戏成我戒戕或戗战戚戛戟戡戢戤戥截戬戮戳戴户戽戾房所扁扃扇扈扉手扌才扎扑扒打扔托扛扣扦执扩扪扫扬扭扮扯扰扳扶批扼找承技抄抉把抑抒抓投抖抗折抚抛抟抠抡抢护报抨披抬抱抵抹抻押抽抿拂拄担拆拇拈拉拊拌拍拎拐拒拓拔拖拗拘拙拚招拜拟拢拣拥拦拧拨择括拭拮拯拱拳拴拶拷拼拽拾拿持挂指挈按挎挑挖挚挛挝挞挟挠挡挢挣挤挥挨挪挫振挲挹挺挽捂捃捅捆捉捋捌捍捎捏捐捕捞损捡换捣捧捩捭据捱捶捷捺捻掀掂掇授掉掊掌掎掏掐排掖掘掠探掣接控推掩措掬掭掮掰掳掴掷掸掺掼掾揄揆揉揍揎描提插揖揞揠握揣揩揪揭揲援揶揸揽揿搀搁搂搅搋搌搏搐搓搔搛搜搞搠搡搦搪搬搭搴携搽搿摁摄摅摆摇摈摊摒摔摘摞摧摩摭摸摹摺撂撄撅撇撑撒撕撖撙撞撤撩撬播撮撰撵撷撸撺撼擀擂擅操擎擐擒擗擘擞擢擤擦攀攉攒攘攥攫攮支攴攵收攸改攻放政故效敉敌敏救敕敖教敛敝敞敢散敦敫敬数敲整敷文斋斌斐斑斓斗料斛斜斟斡斤斥斧斩斫断斯新方於施旁旃旄旅旆旋旌旎族旒旖旗无既日旦旧旨早旬旭旮旯旰旱时旷旺昀昂昃昆昊昌明昏易昔昕昙昝星映春昧昨昭是昱昴昵昶昼显晁晃晋晌晏晒晓晔晕晖晗晚晟晡晤晦晨普景晰晴晶晷智晾暂暄暇暌暑暖暗暝暧暨暮暴暹暾曙曛曜曝曦曩曰曲曳更曷曹曼曾替最月有朊朋服朐朔朕朗望朝期朦木未末本札术朱朴朵机朽杀杂权杆杈杉杌李杏材村杓杖杜杞束杠条来杨杩杪杭杯杰杲杳杵杷杼松板极构枇枉枋析枕林枘枚果枝枞枢枣枥枧枨枪枫枭枯枰枳枵架枷枸柁柃柄柏某柑柒染柔柘柙柚柜柝柞柠柢查柩柬柯柰柱柳柴柽柿栀栅标栈栉栊栋栌栎栏树栓栖栗栝校栩株栲栳样核根格栽栾桀桁桂桃桄桅框案桉桌桎桐桑桓桔桕桠桡桢档桤桥桦桧桨桩桫桴桶桷梁梃梅梆梏梓梗梢梦梧梨梭梯械梳梵检棂棉棋棍棒棕棘棚棠棣森棰棱棵棹棺椁椅椋植椎椐椒椟椠椤椭椰椴椹椽椿楂楔楗楚楝楞楠楣楦楫楮楱楷楸楹楼榀概榄榆榇榈榉榍榔榕榘榛榜榧榨榫榭榱榴榷榻槁槊槌槎槐槔槛槟槠槭槲槽槿樊樗樘樟模樨横樯樱樵樽樾橄橇橐橘橙橛橡橥橱橹檀檄檎檐檑檗檠檩檫檬欠次欢欣欤欧欲欷欹欺款歃歆歇歉歌歙止正此步武歧歪歹死歼殁殂殃殄殆殇殉殊残殍殒殓殖殚殛殡殪殳殴段殷殿毁毂毅毋母每毒毓比毕毖毗毙毛毡毪毫毯毳毵毹毽氅氆氇氍氏氐民氓气氕氖氘氙氚氛氟氡氢氤氦氧氨氩氪氮氯氰氲水氵永氽汀汁求汆汇汉汊汐汔汕汗汛汜汝汞江池污汤汨汩汪汰汲汴汶汹汽汾沁沂沃沅沆沈沉沌沏沐沓沔沙沛沟没沣沤沥沦沧沩沪沫沭沮沱沲河沸油治沼沽沾沿泄泅泉泊泌泐泓泔法泖泗泛泞泠泡波泣泥注泪泫泮泯泰泱泳泵泶泷泸泺泻泼泽泾洁洄洇洋洌洎洒洗洙洚洛洞津洧洪洫洮洱洲洳洵洹活洼洽派流浃浅浆浇浈浊测浍济浏浑浒浓浔浙浚浜浞浠浣浦浩浪浮浯浴海浸浼涂涅消涉涌涎涑涓涔涕涛涝涞涟涠涡涣涤润涧涨涩涪涫涮涯液涵涸涿淀淄淅淆淇淋淌淑淖淘淙淝淞淠淡淤淦淫淬淮深淳混淹添淼清渊渌渍渎渐渑渔渖渗渚渝渠渡渣渤渥温渫渭港渲渴游渺湃湄湍湎湓湔湖湘湛湟湫湮湾湿溃溅溆溉溏源溘溜溟溢溥溧溪溯溱溲溴溶溷溺溻溽滁滂滇滋滏滑滓滔滕滗滚滞滟滠满滢滤滥滦滨滩滴滹漂漆漉漏漓演漕漠漤漩漪漫漭漯漱漳漶漾潆潇潋潍潘潜潞潢潦潭潮潲潴潸潺潼澄澈澉澌澍澎澜澡澧澳澶澹激濂濉濑濒濞濠濡濮濯瀑瀚瀛瀣瀵瀹灌灏灞火灬灭灯灰灵灶灸灼灾灿炀炅炉炊炎炒炔炕炖炙炜炝炫炬炭炮炯炳炷炸点炻炼炽烀烁烂烃烈烊烘烙烛烟烤烦烧烨烩烫烬热烯烷烹烽焉焊焐焓焕焖焘焙焚焦焯焰焱然煅煊煌煎煜煞煤煦照煨煮煲煳煸煺煽熄熊熏熔熘熙熟熠熨熬熳熵熹燃燎燔燕燠燥燧燮燹爆爝爨爪爬爰爱爵父爷爸爹爻爽爿片版牌牍牒牖牙牛牝牟牡牢牦牧物牮牯牲牵特牺牾牿犀犁犄犊犋犍犏犒犟犬犭犯犰犴状犷犸犹狁狂狃狄狈狍狎狐狒狗狙狞狠狡狨狩独狭狮狯狰狱狲狳狴狷狸狺狻狼猁猃猊猎猓猕猖猗猛猜猝猞猡猢猥猩猪猫猬献猱猴猷猸猹猾猿獍獐獒獗獠獬獭獯獾玄率玉王玎玑玖玛玟玢玩玫玮环现玲玳玷玺玻珀珂珈珉珊珍珏珐珑珙珞珠珥珧珩班珲球琅理琉琊琏琐琚琛琢琥琦琨琪琬琮琰琳琴琵琶琼瑁瑕瑗瑙瑚瑛瑜瑞瑟瑭瑰瑶瑷瑾璀璁璃璇璋璎璐璜璞璧璨璩璺瓒瓜瓞瓠瓢瓣瓤瓦瓮瓯瓴瓶瓷瓿甄甍甏甑甓甘甙甚甜生甥用甩甫甬甭甯田由甲申电男甸町画甾畀畅畈畋界畎畏畔留畚畛畜略畦番畲畴畸畹畿疃疆疋疏疑疒疔疖疗疙疚疝疟疠疡疣疤疥疫疬疮疯疰疱疲疳疴疵疸疹疼疽疾痂痃痄病症痈痉痊痍痒痔痕痖痘痛痞痢痣痤痦痧痨痪痫痰痱痴痹痼痿瘀瘁瘃瘅瘊瘌瘐瘕瘗瘘瘙瘟瘠瘢瘤瘥瘦瘩瘪瘫瘭瘰瘳瘴瘵瘸瘼瘾瘿癀癃癌癍癔癖癜癞癣癫癯癸登白百皂的皆皇皈皋皎皑皓皖皙皤皮皱皲皴皿盂盅盆盈益盍盎盏盐监盒盔盖盗盘盛盟盥目盯盱盲直相盹盼盾省眄眇眈眉看眍眙眚真眠眢眦眨眩眭眯眵眶眷眸眺眼着睁睃睇睐睑睚睛睡睢督睥睦睨睫睬睹睽睾睿瞀瞄瞅瞌瞍瞎瞑瞒瞟瞠瞢瞥瞧瞩瞪瞬瞰瞳瞵瞻瞽瞿矍矗矛矜矢矣知矧矩矫矬短矮石矶矸矽矾矿砀码砂砉砌砍砑砒研砖砗砘砚砜砝砟砣砥砦砧砩砬砭砰破砷砸砹砺砻砼砾础硅硇硌硎硐硒硕硖硗硝硪硫硬硭确硷硼碇碉碌碍碎碑碓碗碘碚碛碜碟碡碣碥碧碰碱碲碳碴碹碾磁磅磉磊磋磐磔磕磨磬磲磴磷磺礁礅礓礞礤礴示礻礼社祀祁祆祈祉祓祖祗祚祛祜祝神祟祠祢祥祧票祭祯祷祸祺禀禁禄禅禊福禚禧禳禹禺离禽禾秀私秃秆秉秋种科秒秕秘租秣秤秦秧秩秫积称秸移秽稀稂稃稆程稍税稔稗稚稞稠稣稳稷稹稻稼稽稿穆穑穗穰穴究穷穸穹空穿窀突窃窄窆窈窍窑窒窕窖窗窘窜窝窟窠窥窦窨窬窭窳窿立竖站竞竟章竣童竦竭端竹竺竽竿笃笄笆笈笊笋笏笑笔笕笙笛笞笠笤笥符笨笪笫第笮笱笳笸笺笼笾筅筇等筋筌筏筐筑筒答策筘筚筛筝筠筢筮筱筲筵筷筹筻签简箅箍箐箔箕算箜箝管箢箦箧箨箩箪箫箬箭箱箴箸篁篆篇篌篑篓篙篚篝篡篥篦篪篮篱篷篼篾簇簋簌簏簖簟簦簧簪簸簿籀籁籍米籴类籼籽粉粑粒粕粗粘粜粝粞粟粢粤粥粪粮粱粲粳粹粼粽精糁糅糇糈糊糌糍糕糖糗糙糜糟糠糨糯糸系紊素索紧紫累絮綦綮縻繁纂纛纟纠纡红纣纤纥约级纨纩纪纫纬纭纯纰纱纲纳纵纶纷纸纹纺纽纾线绀绁绂练组绅细织终绉绊绋绌绍绎经绐绑绒结绔绕绗绘给绚绛络绝绞统绠绡绢绣绥绦继绨绩绪绫续绮绯绰绱绲绳维绵绶绷绸绺绻综绽绾绿缀缁缂缃缄缅缆缇缈缉缋缌缍缎缏缑缒缓缔缕编缗缘缙缚缛缜缝缟缠缡缢缣缤缥缦缧缨缩缪缫缬缭缮缯缰缱缲缳缴缵缶缸缺罂罄罅罐网罔罕罗罘罚罟罡罢罨罩罪置罱署罴罹罾羁羊羌美羔羚羝羞羟羡群羧羯羰羲羸羹羼羽羿翁翅翊翌翎翔翕翘翟翠翡翥翦翩翮翰翱翳翻翼耀老考耄者耆耋而耍耐耒耔耕耖耗耘耙耜耠耢耥耦耧耨耩耪耱耳耵耶耷耸耻耽耿聂聃聆聊聋职聍聒联聘聚聩聪聱聿肀肃肄肆肇肉肋肌肓肖肘肚肛肜肝肟肠股肢肤肥肩肪肫肭肮肯肱育肴肷肺肼肽肾肿胀胁胂胃胄胆背胍胎胖胗胙胚胛胜胝胞胡胤胥胧胨胩胪胫胬胭胯胰胱胲胳胴胶胸胺胼能脂脆脉脊脍脎脏脐脑脒脓脔脖脘脚脞脬脯脱脲脶脸脾腆腈腊腋腌腐腑腓腔腕腙腚腠腥腧腩腭腮腰腱腴腹腺腻腼腽腾腿膀膂膈膊膏膑膘膛膜膝膣膦膨膪膳膺膻臀臁臂臃臆臊臌臣臧自臬臭至致臻臼臾舀舁舂舄舅舆舌舍舐舒舔舛舜舞舟舡舢舣舨航舫般舭舯舰舱舳舴舵舶舷舸船舻舾艄艇艉艋艏艘艚艟艨艮良艰色艳艴艹艺艽艾艿节芄芈芊芋芍芎芏芑芒芗芘芙芜芝芟芡芤芥芦芨芩芫芬芭芮芯芰花芳芴芷芸芹芽芾苁苄苇苈苊苋苌苍苎苏苑苒苓苔苕苗苘苛苜苞苟苠苡苣苤若苦苫苯英苴苷苹苻茁茂范茄茅茆茇茈茉茌茎茏茑茔茕茗茛茜茧茨茫茬茭茯茱茳茴茵茶茸茹茺茼荀荃荆荇草荏荐荑荒荔荚荛荜荞荟荠荡荣荤荥荦荧荨荩荪荫荬荭荮药荷荸荻荼荽莅莆莉莎莒莓莘莛莞莠莨莩莪莫莰莱莲莳莴莶获莹莺莼莽菀菁菅菇菊菌菏菔菖菘菜菝菟菠菡菥菩菪菰菱菲菸菹菽萁萃萄萆萋萌萍萎萏萑萘萜萝萤营萦萧萨萱萸萼落葆葑著葙葚葛葜葡董葩葫葬葭葱葳葵葶葸葺蒂蒇蒈蒉蒋蒌蒎蒗蒙蒜蒡蒯蒲蒴蒸蒹蒺蒽蒿蓁蓄蓉蓊蓍蓐蓑蓓蓖蓝蓟蓠蓣蓦蓬蓰蓼蓿蔌蔑蔓蔗蔚蔟蔡蔫蔬蔷蔸蔹蔺蔻蔼蔽蕃蕈蕉蕊蕖蕙蕞蕤蕨蕲蕴蕺蕻蕾薄薅薇薏薛薜薤薨薪薮薯薰薷薹藁藉藏藐藓藕藜藤藩藻藿蘅蘑蘖蘩蘸蘼虍虎虏虐虑虔虚虞虢虫虬虮虱虹虺虻虼虽虾虿蚀蚁蚂蚊蚋蚌蚍蚓蚕蚜蚝蚣蚤蚧蚨蚩蚪蚬蚯蚰蚱蚴蚵蚶蚺蛀蛄蛆蛇蛉蛊蛋蛎蛏蛐蛑蛔蛘蛙蛛蛞蛟蛤蛩蛭蛮蛰蛱蛲蛳蛴蛸蛹蛾蜀蜂蜃蜇蜈蜉蜊蜍蜒蜓蜕蜗蜘蜚蜜蜞蜡蜢蜣蜥蜩蜮蜱蜴蜷蜻蜾蜿蝇蝈蝉蝌蝎蝓蝗蝙蝠蝣蝤蝥蝮蝰蝴蝶蝻蝼蝽蝾螂螃螅螈螋融螓螗螟螨螫螬螭螯螳螵螺螽蟀蟆蟊蟋蟑蟒蟓蟛蟠蟥蟪蟮蟹蟾蠃蠊蠓蠕蠖蠛蠡蠢蠲蠹蠼血衄衅行衍衔街衙衡衢衣衤补表衩衫衬衰衲衷衽衾衿袁袂袄袅袈袋袍袒袖袜袢袤被袭袱袷袼裁裂装裆裉裎裒裔裕裘裙裟裢裣裤裥裨裰裱裳裴裸裹裼裾褂褊褐褒褓褙褚褛褡褥褪褫褴褶襁襄襞襟襦西要覃覆见观规觅视觇览觉觊觋觌觎觏觐觑角觖觚觜觞解觥触觫觯言訇訾詈詹誉誊誓謇謦警譬讠计订讣认讥讦讧讨让讪讫训议讯记讲讳讴讵讶讷许讹论讼讽设访诀证诂诃评诅识诈诉诊诋诌词诎诏译诒诓诔试诖诗诘诙诚诛诜话诞诟诠诡询诣诤该详诧诨诩诫诬语诮误诰诱诲诳说诵诶请诸诹诺读诼诽课诿谀谁谂调谄谅谆谇谈谊谋谌谍谎谏谐谑谒谓谔谕谖谗谘谙谚谛谜谝谟谠谡谢谣谤谥谦谧谨谩谪谫谬谭谮谯谰谱谲谳谴谵谶谷豁豆豇豉豌豕豚象豢豪豫豳豸豹豺貂貅貉貊貌貔貘贝贞负贡财责贤败账货质贩贪贫贬购贮贯贰贱贲贳贴贵贶贷贸费贺贻贼贽贾贿赀赁赂赃资赅赆赇赈赉赊赋赌赍赎赏赐赓赔赕赖赘赙赚赛赜赝赞赠赡赢赣赤赦赧赫赭走赳赴赵赶起趁趄超越趋趑趔趟趣趱足趴趵趸趺趼趾趿跃跄跆跋跌跎跏跑跖跗跚跛距跞跟跣跤跨跪跫跬路跳践跷跸跹跺跻跽踅踉踊踌踏踔踝踞踟踢踣踩踪踬踮踯踱踵踹踺踽蹀蹁蹂蹄蹇蹈蹉蹊蹋蹑蹒蹙蹦蹩蹬蹭蹯蹰蹲蹴蹶蹼蹿躁躅躇躏躐躔躜身躬躯躲躺軎车轧轨轩轫转轭轮软轰轱轲轳轴轵轶轷轸轹轺轻轼载轾轿辁辂较辄辅辆辇辈辉辊辋辍辎辏辐辑输辔辕辖辗辘辙辚辛辜辞辟辣辨辩辫辰辱辶边辽达迁迂迄迅过迈迎运近迓返迕还这进远违连迟迢迤迥迦迨迩迪迫迭迮述迳迷迸迹追退送适逃逄逅逆选逊逋逍透逐逑递途逖逗通逛逝逞速造逡逢逦逭逮逯逵逶逸逻逼逾遁遂遄遇遍遏遐遑遒道遗遘遛遢遣遥遨遭遮遴遵遽避邀邂邃邈邋邑邓邕邗邙邛邝邡邢那邦邪邬邮邯邰邱邳邴邵邶邸邹邺邻邾郁郅郇郊郎郏郐郑郓郗郛郜郝郡郢郦郧部郫郭郯郴郸都郾鄂鄄鄙鄞鄢鄣鄯鄱鄹酃酆酉酊酋酌配酎酏酐酒酗酚酝酞酡酢酣酤酥酩酪酬酮酯酰酱酲酴酵酶酷酸酹酽酾酿醅醇醉醋醌醍醐醑醒醚醛醢醣醪醭醮醯醴醵醺采釉释里重野量金釜鉴銮鋈錾鍪鎏鏊鏖鐾鑫钅钆钇针钉钊钋钌钍钎钏钐钒钓钔钕钗钙钚钛钜钝钞钟钠钡钢钣钤钥钦钧钨钩钪钫钬钭钮钯钰钱钲钳钴钵钶钷钸钹钺钻钼钽钾钿铀铁铂铃铄铅铆铈铉铊铋铌铍铎铐铑铒铕铖铗铘铙铛铜铝铞铟铠铡铢铣铤铥铧铨铩铪铫铬铭铮铯铰铱铲铳铴铵银铷铸铹铺铼铽链铿销锁锂锃锄锅锆锇锈锉锊锋锌锍锎锏锐锑锒锓锔锕锖锗锘错锚锛锝锞锟锡锢锣锤锥锦锨锩锪锫锬锭键锯锰锱锲锴锵锶锷锸锹锺锻锼锾锿镀镁镂镄镅镆镇镉镊镌镍镎镏镐镑镒镓镔镖镗镘镙镛镜镝镞镟镡镢镣镤镥镦镧镨镩镪镫镬镭镯镰镱镲镳镶长门闩闪闫闭问闯闰闱闲闳间闵闶闷闸闹闺闻闼闽闾阀阁阂阃阄阅阆阈阉阊阋阌阍阎阏阐阑阒阔阕阖阗阙阚阜阝队阡阢阪阮阱防阳阴阵阶阻阼阽阿陀陂附际陆陇陈陉陋陌降限陔陕陛陟陡院除陧陨险陪陬陲陴陵陶陷隅隆隈隋隍随隐隔隗隘隙障隧隰隳隶隹隼隽难雀雁雄雅集雇雉雌雍雎雏雒雕雠雨雩雪雯雳零雷雹雾需霁霄霆震霈霉霍霎霏霓霖霜霞霪霭霰露霸霹霾青靓靖静靛非靠靡面靥革靳靴靶靼鞅鞋鞍鞑鞒鞔鞘鞠鞣鞫鞭鞯鞲鞴韦韧韩韪韫韬韭音韵韶页顶顷顸项顺须顼顽顾顿颀颁颂颃预颅领颇颈颉颊颌颍颏颐频颓颔颖颗题颚颛颜额颞颟颠颡颢颤颥颦颧风飑飒飓飕飘飙飚飞食飧飨餍餐餮饕饣饥饧饨饩饪饫饬饭饮饯饰饱饲饴饵饶饷饺饼饽饿馀馁馄馅馆馇馈馊馋馍馏馐馑馒馓馔馕首馗馘香馥馨马驭驮驯驰驱驳驴驵驶驷驸驹驺驻驼驽驾驿骀骁骂骄骅骆骇骈骊骋验骏骐骑骒骓骖骗骘骚骛骜骝骞骟骠骡骢骣骤骥骧骨骰骱骶骷骸骺骼髀髁髂髅髋髌髑髓高髟髡髦髫髭髯髻鬃鬈鬏鬓鬟鬣鬯鬲鬻鬼魁魂魃魄魅魇魈魉魍魏魑魔鱼鱿鲁鲂鲅鲆鲇鲈鲋鲍鲎鲐鲑鲒鲔鲕鲚鲛鲜鲞鲟鲠鲡鲢鲣鲤鲥鲦鲧鲨鲩鲫鲭鲮鲰鲱鲲鲳鲴鲵鲶鲷鲸鲺鲻鲼鲽鳃鳄鳅鳆鳇鳊鳋鳌鳍鳎鳏鳐鳓鳔鳕鳖鳗鳘鳙鳜鳝鳞鳟鳢鸟鸠鸡鸢鸣鸥鸦鸨鸩鸪鸫鸬鸭鸯鸱鸲鸳鸵鸶鸷鸸鸹鸺鸽鸾鸿鹁鹂鹃鹄鹅鹆鹇鹈鹉鹊鹋鹌鹎鹏鹑鹕鹗鹘鹚鹛鹜鹞鹣鹤鹦鹧鹨鹩鹪鹫鹬鹭鹰鹱鹳鹾鹿麂麈麋麒麓麝麟麦麴麸麻麽麾黄黉黍黎黏黑黔默黛黜黝黟黠黢黥黩黪黯黹黻黼黾鼋鼍鼎鼐鼓鼙鼠鼬鼯鼹鼻鼽鼾齄齐齑齿龀龃龄龅龆龇龈龉龊龋龌龙龚龛龟龠！＂＃＄％＆＇（）＊＋，－．／０１２３４５６７８９：；＜＝＞？＠ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ［＼］＾＿｀ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ｛｜｝～￠￡￣￥";
const SHARE_CJK_BULK_BITS = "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";
const SHARE_HERO_MIN_SCALE = 8;
const SHARE_LADDER_TRACK = "#3f4552";
const SHARE_LADDER_DIM = "#5a6170";
const SHARE_OVERLINE = "HERMES ROI · RETURN ON INTELLIGENCE";
const SHARE_WHITE = "#f5f7fa";
const SHARE_MUTED = "#9aa3b2";
const SHARE_WM_COLOR = "#b8bfc9";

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
function shareRstrip(s) { return s.replace(/\s+$/, ""); }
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
    const r = String(opts.netRoi || "").replace(/^\++/, "");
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
const SHARE_COPY = {"LV1": {"emoji": "🏆", "en": "My local AI rig has paid for itself: it has earned back {rec} of what the hardware cost.", "zh_title": "本地 AI 回本了", "zh": "我的本地 AI 机器已经回本了，回本率 {rec}。"}, "LV2": {"emoji": "⏳", "en": "My local AI rig is {rec} paid off. About {days} {dayword} to go.", "zh_title": "本地 AI 快回本了", "zh": "回本率 {rec}，照现在的速度，大约还要 {days} 天。"}, "LV3": {"emoji": "🐌", "en": "My local AI rig is {rec} paid off. Still a long way to go.", "zh_title": "本地 AI 回本还早", "zh": "回本率 {rec}，离回本还有一段路，慢慢来。"}, "LV4": {"emoji": "💀", "en": "My local AI rig is {rec} paid off. At this rate it won't pay for itself any time soon.", "zh_title": "本地 AI 回本遥遥无期", "zh": "回本率 {rec}，照现在的用法，短期内回不了本。"}};
const SHARE_COPY_REPO = "github.com/JZarkcn/hermes-roi";
const SHARE_COPY_REPO_WORDS = "JZarkcn/hermes-roi";
const SHARE_X_TAIL = "Tracked with Hermes ROI, a free plugin. Get it from the official Hermes plugins or on GitHub: {repo} #LocalAI";
const SHARE_IG_TAIL = "Tracked with Hermes ROI, a free plugin. Get it from the official Hermes plugins or on GitHub: {repo_words}";
const SHARE_XHS_TAIL = "用 Hermes ROI 插件算的，开源免费。在 Hermes 官方插件里就能装，或者去 GitHub：{repo}";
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
    x: `${en} ${e}

` + SHARE_X_TAIL.split("{repo}").join(SHARE_COPY_REPO),
    ig: `${en} ${e}

` + SHARE_IG_TAIL.split("{repo_words}").join(SHARE_COPY_REPO_WORDS),
    xhs: `${c.zh_title} ${e}

${zh}

` + SHARE_XHS_TAIL.split("{repo}").join(SHARE_COPY_REPO),
  };
}
/*SHARE-CORE-END*/

/*SHARE-GIF-START*/
// ── M3 share GIF block ── JS port of share/gif.py (M2) ────────────────
// Byte-sync rule: the marked block mirrors share/gif.py exactly (same
// dictionary order, same GIFLIB width schedule). tests/test_share_gif_js.py
// runs it in node and asserts byte-equality with encode_gif on a frame
// matrix. ICONS and DEFAULT_PALETTE are GENERATED from share/gif.py by
// scripts/gen_share_gif.py; algorithmic functions are hand-written JS ports.
// Regenerate, never hand-edit.
const SHARE_GIF_ICONS = {"bolt": ["....##.", "...##..", "..##...", ".#####.", "...##..", "..##...", ".##...."], "coin": ["...#...", ".#####.", "##.#...", ".#####.", "...#.##", ".#####.", "...#..."], "sprout": [".#...#.", "###.###", ".##.##.", "..#.#..", "...#...", "...#...", "#######"], "flame": [".#####.", "#######", "#..#..#", "#..#..#", "#..#..#", "#######", ".#####."], "snow": ["#..#..#", ".#...#.", "..#.#..", "#######", "..#.#..", ".#...#.", "#..#..#"], "heart": [".#...#.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."], "hourglass": ["#######", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#######"], "tent": ["...#...", "..###..", ".#####.", "#######", "...#...", "..#.#..", "#######"], "trophy": ["#######", "#.###.#", ".#####.", "..###..", "...#...", "..###..", ".#####."], "snail": [".###...", "##.##..", "#.#.#.#", "##..#.#", ".####.#", "#######", "......."], "skull": ["..###..", ".#####.", "#######", "##.#.##", "#######", "#.#.#.#", ".#####."], "tomb": ["...#...", "..###..", ".#####.", ".#####.", ".#####.", ".#####.", "#######"]};
const SHARE_GIF_PALETTE = [[16, 18, 22], [89, 95, 107], [232, 232, 232]];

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
/*SHARE-GIF-END*/
// ── M3 share panel UI ────────────────────────────────────────────────────
// Lives OUTSIDE the SHARE-CORE block: the marked core stays byte-synced
// with share/render.py via scripts/gen_share_core.py — never add UI there.
// North star (§4c): 2 clicks from the dashboard to "image+caption in hand":
// click 1 opens the panel, click 2 takes the generated image+caption.
// M16 (owner 2026-12-06): the panel is English end to end; the two action
// buttons (copy caption / take image + caption) sit at the TOP, right
// under the platform chips, where they are seen first; the animated mode
// is the real card with parts moving (pictogram pose, rotating numbers,
// blinking ladder node), encoded locally to GIF. Platform names are text
// only, no brand graphics (版权承诺 §5.2).
const SHARE_USER_KEY = "roi_share_user";
const SHARE_PLATFORM_LABEL = { x: "X", ig: "Instagram", xhs: "Xiaohongshu" };
const SHARE_PLAT_ORDER = ["x", "ig", "xhs"];
// Export status line: says which exit actually worked (三级降级).
const EXP_LABEL = {
  busy: "Preparing image…",
  "ok-share": "Sent to the system share sheet ✓",
  "ok-clip": "Image + caption copied — paste them into a new post ✓",
  "ok-dl": "Image downloaded — copy the caption from the box below ✓",
  cancel: "Share sheet closed — try again, or copy the caption by hand",
  fail: "The browser blocked every exit — see the note below",
};

// SVG → PNG blob, 1:1 at platform pixels (OctoCanvas-style client rasterize,
// proposal §1: no backend, no deps). Safe in every browser: the core SVG is
// pure <path>/<rect> with no external fonts/images, so the canvas is never
// tainted and toBlob('image/png') can't throw SecurityError.
function svgToCanvas(svgText, width, height) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(new Blob([svgText], { type: "image/svg+xml;charset=utf-8" }));
    const img = new Image();
    img.onload = () => {
      const cv = document.createElement("canvas");
      cv.width = width;
      cv.height = height;
      cv.getContext("2d").drawImage(img, 0, 0, width, height);
      URL.revokeObjectURL(url);
      resolve(cv);
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("SVG load failed")); };
    img.src = url;
  });
}
async function rasterizeSvg(svgText, width, height) {
  const cv = await svgToCanvas(svgText, width, height);
  return new Promise((resolve, reject) =>
    cv.toBlob((b) => (b ? resolve(b) : reject(new Error("toBlob returned null"))), "image/png"));
}

// Fast GIF89a encoder for the animated share card (M16). Frames are full
// RGBA buffers (from canvas getImageData) of one size; the encoder builds
// one global palette (exact when <=256 colours, else channel bits are
// dropped until it fits), writes frame 1 whole and every later frame as
// the bounding box of pixels that changed (disposal 1 = keep), so a
// 1200x675 card with a small moving area stays small and fast.
function shareCardGifEncode(rgbaFrames, W, H, delayCs) {
  const n = W * H;
  // 1) palette: count distinct colours, drop bits until <=256
  let shift = 0, keys;
  const keyOf = (r, g, b, s) => (((r >> s) << 16) | ((g >> s) << 8) | (b >> s));
  for (;;) {
    keys = new Map();
    let over = false;
    for (const px of rgbaFrames) {
      for (let i = 0; i < n * 4; i += 4) {
        const k = keyOf(px[i], px[i + 1], px[i + 2], shift);
        if (!keys.has(k)) {
          keys.set(k, keys.size);
          if (keys.size > 256) { over = true; break; }
        }
      }
      if (over) break;
    }
    if (!over) break;
    shift += 1;
  }
  const half = shift ? (1 << (shift - 1)) : 0;
  const palette = [];
  for (const k of keys.keys()) {
    palette.push([(((k >> 16) & 255) << shift) | half, (((k >> 8) & 255) << shift) | half, ((k & 255) << shift) | half]);
  }
  let bpp = 2;
  while ((1 << bpp) < palette.length) bpp += 1;
  while (palette.length < (1 << bpp)) palette.push([0, 0, 0]);
  // 2) index every frame
  const idxFrames = rgbaFrames.map((px) => {
    const out = new Uint8Array(n);
    for (let p = 0, i = 0; p < n; p++, i += 4) out[p] = keys.get(keyOf(px[i], px[i + 1], px[i + 2], shift));
    return out;
  });
  // 3) byte writer
  let buf = new Uint8Array(1 << 20), len = 0;
  const put = (b) => {
    if (len >= buf.length) { const nb = new Uint8Array(buf.length * 2); nb.set(buf); buf = nb; }
    buf[len++] = b;
  };
  const putStr = (s) => { for (let i = 0; i < s.length; i++) put(s.charCodeAt(i)); };
  const put16 = (v) => { put(v & 255); put((v >> 8) & 255); };
  putStr("GIF89a"); put16(W); put16(H);
  put(0x80 | ((bpp - 1) << 4) | (bpp - 1)); put(0); put(0);
  for (const [r, g, b] of palette) { put(r); put(g); put(b); }
  if (idxFrames.length > 1) {
    put(0x21); put(0xff); put(0x0b); putStr("NETSCAPE2.0"); put(3); put(1); put16(0); put(0);
  }
  // 4) LZW (code-table layout as omggif; GIF readers' schedule)
  const lzw = (data, minCode) => {
    const clear = 1 << minCode, eoi = clear + 1;
    let codeSize = minCode + 1, next = eoi + 1;
    let table = new Map();
    const bytes = [];
    let acc = 0, nbits = 0;
    const emit = (code) => {
      acc |= code << nbits; nbits += codeSize;
      while (nbits >= 8) { bytes.push(acc & 255); acc >>>= 8; nbits -= 8; }
    };
    emit(clear);
    let cur = data[0];
    for (let i = 1; i < data.length; i++) {
      const k = data[i];
      const key = (cur << 8) | k;
      const hit = table.get(key);
      if (hit !== undefined) { cur = hit; continue; }
      emit(cur);
      if (next === 4096) {
        emit(clear);
        next = eoi + 1; codeSize = minCode + 1; table = new Map();
      } else {
        if (next >= (1 << codeSize)) codeSize += 1;
        table.set(key, next++);
      }
      cur = k;
    }
    emit(cur);
    emit(eoi);
    if (nbits > 0) bytes.push(acc & 255);
    return bytes;
  };
  let prev = null;
  for (let f = 0; f < idxFrames.length; f++) {
    const cur = idxFrames[f];
    let x0 = 0, y0 = 0, x1 = W - 1, y1 = H - 1;
    if (prev) {
      x0 = W; y0 = H; x1 = -1; y1 = -1;
      for (let y = 0; y < H; y++) {
        const row = y * W;
        for (let x = 0; x < W; x++) {
          if (cur[row + x] !== prev[row + x]) {
            if (x < x0) x0 = x; if (x > x1) x1 = x;
            if (y < y0) y0 = y; if (y > y1) y1 = y;
          }
        }
      }
      if (x1 < 0) { x0 = 0; y0 = 0; x1 = 0; y1 = 0; } // identical frame: 1px no-op
    }
    const w = x1 - x0 + 1, h = y1 - y0 + 1;
    const sub = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) sub.set(cur.subarray((y0 + y) * W + x0, (y0 + y) * W + x0 + w), y * w);
    put(0x21); put(0xf9); put(4); put(0x04); put16(delayCs); put(0); put(0);
    put(0x2c); put16(x0); put16(y0); put16(w); put16(h); put(0);
    put(bpp);
    const data = lzw(sub, bpp);
    for (let i = 0; i < data.length; i += 255) {
      const m = Math.min(255, data.length - i);
      put(m);
      for (let j = 0; j < m; j++) put(data[i + j]);
    }
    put(0);
    prev = cur;
  }
  put(0x3b);
  return buf.slice(0, len);
}

// Animated card → GIF bytes. Every frame is the share core's own SVG for
// that frame (byte-synced with share/render.py), rasterized 1:1 and fed to
// shareCardGifEncode. onProgress(done, total) drives the panel's status.
async function shareAnimatedCardGif(platform, cardOpts, onProgress) {
  const spec = SHARE_PLATFORMS[platform];
  const total = shareAnimFrameCount((cardOpts.stats || []).length + 1);
  const frames = [];
  for (let f = 0; f < total; f++) {
    const cv = await svgToCanvas(shareRenderCard(platform, { ...cardOpts, frame: f }), spec.width, spec.height);
    frames.push(cv.getContext("2d").getImageData(0, 0, spec.width, spec.height).data);
    if (onProgress) onProgress(f + 1, total);
  }
  return shareCardGifEncode(frames, spec.width, spec.height, SHARE_ANIM_DELAY_CS);
}

const SH = {
  overlay: { position: "fixed", inset: 0, zIndex: 1000, background: "rgba(4,6,10,0.78)", display: "flex", alignItems: "center", justifyContent: "center", padding: 20 },
  dialog: { width: "min(880px, 94vw)", maxHeight: "88vh", overflow: "auto", boxSizing: "border-box", border: `1px solid ${BORDER}`, borderRadius: 12, background: "#14161b", color: TEXT, padding: 18, display: "flex", flexDirection: "column", gap: 14 },
  head: { display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 10, flexWrap: "wrap" },
  title: { fontFamily: MONO, fontSize: 13, letterSpacing: "0.08em", color: TEXT },
  chips: { display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" },
  chip: (active, dim) => ({ fontFamily: MONO, fontSize: 11, letterSpacing: "0.06em", padding: "5px 12px", borderRadius: 999, cursor: "pointer", border: `1px solid ${active ? ACCENT : BORDER}`, color: active ? ACCENT : SOFT, background: "transparent", opacity: dim ? 0.45 : 1 }),
  close: { fontFamily: MONO, fontSize: 11, color: SOFT, background: "transparent", border: `1px solid ${BORDER}`, borderRadius: 6, padding: "4px 10px", cursor: "pointer" },
  // Size the preview image before layout so the dialog can scroll without clipping it.
  preview: { background: "#101216", borderRadius: 8, overflow: "hidden", flexShrink: 0 },
  caption: { fontFamily: MONO, fontSize: 11, lineHeight: 1.5, padding: 8, background: "transparent", color: TEXT, border: `1px solid ${BORDER}`, borderRadius: 6, width: "100%", boxSizing: "border-box", resize: "vertical", flexShrink: 0 },
  // Primary action: filled accent; secondary: outline.
  primary: (busy) => ({ fontFamily: MONO, fontSize: 12, letterSpacing: "0.04em", padding: "8px 16px", borderRadius: 6, cursor: busy ? "progress" : "pointer", border: `1px solid ${ACCENT}`, background: ACCENT, color: "#0d0f13", fontWeight: 600, flexShrink: 0, opacity: busy ? 0.7 : 1 }),
  copy: (ok) => ({ fontFamily: MONO, fontSize: 12, letterSpacing: "0.04em", padding: "8px 16px", borderRadius: 6, cursor: "pointer", border: `1px solid ${ok ? GREEN : ACCENT}`, background: "transparent", color: ok ? GREEN : ACCENT, flexShrink: 0 }),
  hint: { fontFamily: MONO, fontSize: 10, color: MUTED, lineHeight: 1.45 },
  status: { fontFamily: MONO, fontSize: 11, color: SOFT, lineHeight: 1.45 },
  row: { display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" },
  label: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.08em", color: MUTED },
};

// What goes on the card: the tier verdict as the punchline (EN label; the
// XHS card swaps in the ZH label and the ZH roast — M16, the XHS card is
// Chinese end to end), ONE big number (recovery %, 3 decimals) and the
// user's own extra numbers (card_stats: profit, days left, payback year).
function shareCardSpec(d) {
  const v = d.verdict;
  const b = d.break_even;
  const ok = b && b.state === "ok";
  const year = ok && b.date ? parseInt(String(b.date).slice(0, 4), 10) : null;
  return {
    headline: v.label || "",
    headlineZh: v.label_zh || v.label || "",
    tier: v.tier,
    roast: v.roast || "",
    roastZh: SHARE_ROAST_ZH[v.tier] || v.roast || "",
    recovery: `${v.recovery_pct}%`,
    netRoi: v.net_roi_pct || "",
    // LV2 caption + the card's countdown need a deterministic day count;
    // never ship the literal 'N' (shareCopy / shareCardStats refuse).
    daysLeft: ok && Number.isInteger(b.days_remaining) ? b.days_remaining : null,
    paybackYear: Number.isInteger(year) ? year : null,
  };
}
function shareCardOpts(data, plat, user) {
  const zh = plat === "xhs";
  return {
    username: user,
    headline: zh ? data.headlineZh : data.headline,
    roast: zh ? data.roastZh : data.roast,
    recovery: data.recovery,
    tier: data.tier,
    stats: shareCardStats(data.tier, { zh, netRoi: data.netRoi, daysLeft: data.daysLeft, paybackYear: data.paybackYear }),
  };
}
// Characters the pixel font cannot draw (they would show as boxes).
function shareMissingGlyphs(text) {
  const out = [];
  for (const ch of text) if (ch.trim() && shareCell(ch) === SHARE_FALLBACK && !out.includes(ch)) out.push(ch);
  return out;
}

function ShareDialog({ d, onClose }) {
  const [plat, setPlat] = useState("x");
  const [mode, setMode] = useState("static");
  const [user, setUser] = useState(() => st(SHARE_USER_KEY, ""));
  const [copied, setCopied] = useState(null);
  const [expState, setExpState] = useState("idle");
  const spec = SHARE_PLATFORMS[plat];
  // Reserve room for the six-row caption and controls under portrait previews.
  const previewMaxHeight = spec.height > spec.width ? "clamp(120px, calc(88vh - 340px), 44vh)" : "62vh";
  const animOn = mode === "anim" && spec.anim === true;
  const data = d ? shareCardSpec(d) : null;
  const cardOpts = data ? shareCardOpts(data, plat, user) : null;
  const caption = data ? shareCopy({ tier: data.tier, daysLeft: data.daysLeft, recovery: data.recovery }) : null;
  const svg = cardOpts ? shareRenderCard(plat, cardOpts) : null;
  const optsKey = cardOpts ? JSON.stringify([plat, cardOpts]) : "";
  // Animated preview and export share ONE byte builder (honest preview:
  // what you see is the file you take). Built once per card change.
  const [anim, setAnim] = useState({ key: "", bytes: null, url: null, done: 0, total: 0, err: false });
  useEffect(() => {
    if (!animOn || !cardOpts) {
      setAnim({ key: "", bytes: null, url: null, done: 0, total: 0, err: false });
      return undefined;
    }
    let cancelled = false;
    let url = null;
    setAnim({ key: optsKey, bytes: null, url: null, done: 0, total: 0, err: false });
    shareAnimatedCardGif(plat, cardOpts, (done, total) => {
      if (!cancelled) setAnim((a) => ({ ...a, done, total }));
    }).then((bytes) => {
      if (cancelled) return;
      url = URL.createObjectURL(new Blob([bytes], { type: "image/gif" }));
      setAnim({ key: optsKey, bytes, url, done: 1, total: 1, err: false });
    }).catch(() => { if (!cancelled) setAnim((a) => ({ ...a, err: true })); });
    return () => { cancelled = true; if (url) URL.revokeObjectURL(url); };
  }, [animOn, optsKey]);
  const animReady = animOn && anim.key === optsKey && anim.bytes;
  const missing = shareMissingGlyphs(user);
  const saveUser = (e) => { const v = e.target.value; setUser(v); setSt(SHARE_USER_KEY, v); };
  const copyText = async () => {
    if (!caption) return;
    try { await navigator.clipboard.writeText(caption[plat]); setCopied("ok"); }
    catch { setCopied("fail"); } // the caption box stays selectable: manual copy still works
  };
  // Exit chain (proposal 方案C §52): Web Share → clipboard → download. Each
  // tier falls through only on failure; the status line reports the one
  // that worked. Never silent.
  const takeImage = async () => {
    if (!svg || (animOn && !animReady)) return;
    setExpState("busy");
    try {
      const text = caption ? caption[plat] : "";
      let blob, fileName, mime;
      if (animOn) {
        blob = new Blob([anim.bytes], { type: "image/gif" });
        fileName = "hermes-roi-x.gif";
        mime = "image/gif";
      } else {
        blob = await rasterizeSvg(svg, spec.width, spec.height);
        fileName = spec.file;
        mime = "image/png";
      }
      const file = new File([blob], fileName, { type: mime });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        try {
          await navigator.share({ files: [file], title: "Hermes ROI", text: text || undefined });
          setExpState("ok-share");
          return;
        } catch (e) {
          // The user closed the sheet: report it, don't silently fall through.
          if (e && e.name === "AbortError") { setExpState("cancel"); return; }
        }
      }
      if (navigator.clipboard && window.ClipboardItem) {
        try {
          const items = {};
          items[mime] = blob;
          if (text) items["text/plain"] = new Blob([text], { type: "text/plain" });
          await navigator.clipboard.write([new ClipboardItem(items)]);
          setExpState("ok-clip");
          return;
        } catch { /* not allowed / unsupported → download */ }
      }
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fileName;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
      setExpState("ok-dl");
    } catch { setExpState("fail"); }
  };
  const animStatus = animOn && !animReady
    ? (anim.err ? "Couldn't build the animation in this browser — switch to Still to take a PNG."
      : `Building animation… ${anim.total ? Math.round((100 * anim.done) / anim.total) : 0}%`)
    : "";
  const status = animStatus || EXP_LABEL[expState] || "";
  return h("div", { style: SH.overlay, onClick: (e) => { if (e.target === e.currentTarget) onClose(); }, "data-roi-share": "overlay" },
    h("div", { style: SH.dialog, onClick: (e) => e.stopPropagation(), "data-roi-share": "dialog" },
      h("style", { dangerouslySetInnerHTML: { __html: `#roi-share-preview svg,#roi-share-preview img{display:block;margin:0 auto;width:auto;height:auto;max-width:100%;max-height:${previewMaxHeight}}` } }),
      h("div", { style: SH.head },
        h("div", { style: SH.title }, "SHARE · CARD + CAPTION IN 2 CLICKS"),
        h("button", { style: SH.close, onClick: onClose }, "✕ Close")),
      // Platform + Still/Animated chips. Animated is the X card only: X
      // plays GIFs; Instagram and Xiaohongshu posts show the first frame.
      h("div", { style: SH.chips, "data-roi-share": "platforms" },
        SHARE_PLAT_ORDER.map((p) => h("button", {
          key: p, style: SH.chip(plat === p, false),
          onClick: () => { setPlat(p); setCopied(null); setExpState("idle"); if (!SHARE_PLATFORMS[p].anim) setMode("static"); },
        }, SHARE_PLATFORM_LABEL[p])),
        h("span", { style: { width: 14 } }),
        h("button", { key: "static", style: SH.chip(mode === "static", false), onClick: () => { setMode("static"); setExpState("idle"); } }, "Still"),
        h("button", {
          key: "anim",
          style: SH.chip(mode === "anim", !spec.anim),
          disabled: !spec.anim,
          title: spec.anim ? "The card with moving parts, as a looping GIF" : "Instagram and Xiaohongshu posts only show a GIF's first frame",
          onClick: () => { if (spec.anim) { setMode("anim"); setExpState("idle"); } },
        }, "Animated")),
      // Actions first (owner: 「挪到页面上部。下面太不显眼了」).
      h("div", { style: SH.row, "data-roi-share": "actions" },
        h("button", {
          style: SH.primary(expState === "busy" || (animOn && !animReady)),
          onClick: takeImage,
          disabled: !svg || expState === "busy" || (animOn && !animReady),
          title: animOn ? "Share sheet → clipboard → download the GIF" : "Share sheet → clipboard → download the PNG",
          "data-roi-share": "export-btn",
        }, animOn ? "⇪ Take GIF + caption" : "⇪ Take image + caption"),
        caption && h("button", { style: SH.copy(copied === "ok"), onClick: copyText, "data-roi-share": "copy-btn" },
          copied === "ok" ? "Caption copied ✓" : copied === "fail" ? "Blocked — select the text below" : "Copy caption"),
        h("span", { style: SH.status, "data-roi-share": "status" }, status)),
      expState === "fail" && h("div", { style: SH.hint }, "The browser refused the share sheet, clipboard and download. Copy the caption by hand; right-click the preview to save the image."),
      // Preview: Still = the core's own SVG (same bytes the PNG export
      // rasterizes); Animated = the very GIF bytes the export takes.
      !svg
        ? h("div", { style: { ...S.card, ...SH.hint } }, "No hardware data yet — set the hardware cost and start date first.")
        : animOn
          ? animReady
            ? h("div", { id: "roi-share-preview", style: SH.preview, "data-roi-share": "preview" },
                h("img", { src: anim.url, alt: "Animated share card", "data-roi-share": "anim-preview" }))
            : h("div", { id: "roi-share-preview", style: { ...SH.preview, opacity: 0.5 }, dangerouslySetInnerHTML: { __html: svg }, "data-roi-share": "preview" })
          : h("div", { id: "roi-share-preview", style: SH.preview, dangerouslySetInnerHTML: { __html: svg }, "data-roi-share": "preview" }),
      // Caption (§4b) ships WITH the image; refusal paths never leak a half caption.
      caption
        ? h("textarea", { style: SH.caption, readOnly: true, rows: 6, value: caption[plat], "data-roi-share": "caption" })
        : h("div", { style: SH.hint }, "No caption for this state yet (we never post a guess) — the card can still be shared."),
      // Watermark name (proposal §4: the user's own chosen handle, persisted).
      h("div", { style: SH.row },
        h("div", { style: SH.label }, "NAME ON THE CARD"),
        h("input", { style: { ...S.input, maxWidth: 220 }, value: user, onChange: saveUser, placeholder: "user", "data-roi-share": "user-input" }),
        h("span", { style: SH.hint }, missing.length
          ? `Can't draw ${missing.join(" ")} in the pixel font — those show as boxes.`
          : "Shown as @name · Hermes ROI v0.4 · by @Jzarkcn. Empty = user.")),
    ));
}

// M4 (proposal §6): 每张 econ 卡片的直达分享按钮 — the 2-click north-star
// (§4c) click 1 lives where the data story is (verdict banner / recovery +
// break-even panels / chart card), not only in the header. Same dialog, same
// fetched payload: no second data path, nothing extra fetched, still local.
function ShareChip({ onShare }) {
  return h("button", {
    style: {
      fontFamily: MONO, fontSize: 10, letterSpacing: "0.06em", padding: "3px 10px",
      borderRadius: 999, cursor: "pointer", border: `1px solid ${BORDER}`,
      color: ACCENT, background: "transparent", flexShrink: 0,
    },
    title: "Share this as a card + caption (made on this computer, never posted for you)",
    "data-roi-share": "card-btn",
    onClick: onShare,
  }, "⇪ SHARE");
}

// Captured at register time; used by the page's data queries.
let rest = null;
let storage = null;

const S = {
  root: { display: "flex", flexDirection: "column", gap: 12, padding: 16 },
  header: { display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12, flexWrap: "wrap" },
  title: { fontFamily: MONO, fontSize: 14, letterSpacing: "0.06em", color: TEXT },
  titleMark: { fontFamily: MONO, fontSize: 14, color: MUTED, marginRight: 6 },
  tagline: { fontFamily: MONO, fontSize: 11, color: SOFT },
  scope: { fontFamily: MONO, fontSize: 10, color: MUTED, letterSpacing: "0.08em", display: "flex", alignItems: "baseline", gap: 12, justifyContent: "space-between", flexWrap: "wrap" },
  refreshBtn: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.08em", color: SOFT, background: "transparent", border: `1px solid ${BORDER}`, borderRadius: 6, padding: "4px 10px", cursor: "pointer" },
  // M4: card header row — overline on the left, direct-share chip on the right.
  panelHead: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 },
  overline: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase", color: MUTED },

  // ── verdict hero (big, bold, daring colour — owner 2026-11-05) ─────────
  banner: { display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap", border: `1px solid ${BORDER}`, borderRadius: 10, background: PANEL, padding: "20px 24px" },
  bannerIcon: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 },
  zz: { fontFamily: MONO, fontSize: 11, color: MUTED, letterSpacing: "0.1em" },
  bannerChip: { alignSelf: "flex-start", fontFamily: MONO, fontSize: 13, letterSpacing: "0.06em", padding: "3px 12px", border: "1px solid currentColor", borderRadius: 999, whiteSpace: "nowrap" },
  bannerEn: { fontSize: 30, fontWeight: 800, lineHeight: 1.12, letterSpacing: "0.005em", color: TEXT },
  bannerZh: { fontSize: 14, fontWeight: 600, color: MUTED }, // Chinese subtitle under the EN headline
  bannerRoast: { fontFamily: MONO, fontSize: 16, fontWeight: 700, fontStyle: "italic", lineHeight: 1.35 },
  bannerClock: { fontFamily: MONO, fontSize: 22, fontWeight: 700, letterSpacing: "0.02em", lineHeight: 1.2 },
  bannerMain: { flex: "1 1 320px", minWidth: 240, display: "flex", flexDirection: "column", gap: 7 },

  // ── two panels + stat strip ─────────────────────────────────────────
  panels: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 },
  panel: { border: `1px solid ${BORDER}`, borderRadius: 8, background: CARD_BG, padding: "12px 16px", display: "flex", flexDirection: "column", gap: 6 },
  bigNum: { fontFamily: MONO, fontSize: 42, lineHeight: 1.05, letterSpacing: "-0.02em" },
  panelSub: { fontFamily: MONO, fontSize: 12, color: SOFT },
  beDate: { fontFamily: MONO, fontSize: 22, fontWeight: 600 },
  countdown: { fontFamily: MONO, fontSize: 12, color: SOFT, letterSpacing: "0.04em" },
  statStrip: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 10 },
  stat: { border: `1px solid ${BORDER}`, borderRadius: 6, background: CARD_BG, padding: "10px 12px" },
  statLabel: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.12em", textTransform: "uppercase", color: MUTED, marginBottom: 4 },
  statValue: { fontFamily: MONO, fontSize: 16 },

  // ── chart + settings row (shrunk — subordinate to the hero) ──────────
  chartSettings: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: 10, alignItems: "stretch" },
  card: { border: `1px solid ${BORDER}`, borderRadius: 6, background: CARD_BG, padding: 10, display: "flex", flexDirection: "column", gap: 8 },
  setRow: { display: "grid", gridTemplateColumns: "120px 1fr", gap: 10, alignItems: "center", padding: "4px 0", borderBottom: `1px solid ${HAIRLINE}` },
  setLabel: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.1em", textTransform: "uppercase", color: MUTED },
  input: { fontFamily: MONO, fontSize: 11, padding: "4px 7px", border: `1px solid ${BORDER}`, borderRadius: 4, background: "transparent", color: TEXT, width: "100%", boxSizing: "border-box" },
  // value + unit as one compact box (electricity row: $ rate and kWh/mo)
  affix: { display: "flex", alignItems: "center", border: `1px solid ${BORDER}`, borderRadius: 4, background: "transparent", overflow: "hidden" },
  affixInput: { fontFamily: MONO, fontSize: 11, padding: "4px 4px 4px 7px", border: "none", background: "transparent", color: TEXT, width: 62, textAlign: "right" },
  affixUnit: { fontFamily: MONO, fontSize: 9, color: MUTED, letterSpacing: "0.05em", whiteSpace: "nowrap", paddingRight: 6 },
  hint: { fontFamily: MONO, fontSize: 10, color: MUTED, lineHeight: 1.4 },
  warn: { fontFamily: MONO, fontSize: 10, color: YELLOW, lineHeight: 1.4 },

  // ── tier ladder ─────────────────────────────────────────────────────
  ladder: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 8 },
  tier: { display: "flex", gap: 8, alignItems: "center", border: `1px solid ${HAIRLINE}`, borderRadius: 6, padding: "8px 10px", background: CARD_BG },
  // English-first ladder rows (maintainer review 2026-11-22): tierZh = headline
  // slot (now carrying the EN line), tierSub = secondary Chinese subtitle.
  tierZh: { fontSize: 12, fontWeight: 600, lineHeight: 1.3 },
  tierSub: { fontSize: 9, color: MUTED, lineHeight: 1.4 },

  // ── T03 usage section (unchanged contract) ─────────────────────────
  label: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.12em", textTransform: "uppercase", color: MUTED, marginBottom: 4 },
  value: { fontFamily: MONO, fontSize: 15 },
  grid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 10 },
  dayRow: { display: "grid", gridTemplateColumns: "84px 60px 1fr", gap: 8, fontFamily: MONO, fontSize: 12, padding: "2px 0" },
  note: { fontFamily: MONO, fontSize: 11, color: MUTED },
  footer: { fontFamily: MONO, fontSize: 10, letterSpacing: "0.08em", color: MUTED, lineHeight: 1.6 },
};

function fmt(n) {
  return (n ?? 0).toLocaleString("en-US");
}

// Money display: the backend carries 6dp strings (precision is the contract);
// the UI shows 2dp like the mockup. Display formatting only — no recompute.
function usd(s) {
  const v = parseFloat(s);
  if (!Number.isFinite(v)) return String(s);
  return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function Field({ label, value }) {
  return h("div", null, h("div", { style: S.label }, label), h("div", { style: S.value }, value));
}

function tickedModels() {
  // P2 writes the tick-list here (settings page); read defensively.
  try {
    const raw = storage ? storage.get("local_models", "[]") : "[]";
    const v = JSON.parse(raw);
    return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}

// --- user hardware settings (persisted, explicit — D-018~D-022) ──────────
const ECON_KEYS = {
  hw: "roi_hw_cost",
  start: "roi_start_at",
  bench: "roi_benchmark",
  ep: "roi_energy_price",
  ek: "roi_energy_kwh",
};

function st(key, dflt) {
  try { return storage ? storage.get(key, dflt) : dflt; } catch { return dflt; }
}

function setSt(key, v) {
  try { if (storage) storage.set(key, v); } catch { /* non-fatal */ }
}

function econQuery(cfg) {
  const hw = (cfg.hw || "").trim();
  const start = (cfg.start || "").trim();
  if (!hw || !start) return null;
  const p = new URLSearchParams({
    scope: "all",
    hardware_cost: hw,
    start_at: start,
    local_models: tickedModels().join(","),
  });
  const bench = (cfg.bench || "").trim();
  if (bench) p.set("benchmark", bench);
  const ep = (cfg.ep || "").trim();
  const ek = (cfg.ek || "").trim();
  if (ep && ek) {
    p.set("energy_price", ep);
    p.set("energy_kwh", ek);
  }
  return p.toString();
}

// Returns `value` after it has been unchanged for `delay` ms. Used so the
// economics query (and its recompute) only fires once the user stops typing,
// not on every keystroke (owner 2026-11-05: "等输完/删完再刷新").
function useDebouncedValue(value, delay) {
  const [d, setD] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setD(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return d;
}

// ── tier icons (inline SVG, stroke = currentColor) ────────────────────────
function Icon({ kind, size = 22, color }) {
  const paths = {
    LV1: "M8 21h8M12 17v4M7 4h10v4a5 5 0 0 1-10 0V4zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4",
    LV2: "M12 2c3 2 4 6 4 9l-4 4-4-4c0-3 1-7 4-9zM12 15v4M8.5 12l-3 3 3 1M15.5 12l3 3-3 1",
    LV3: "M2 10h2v4H2zM20 10h2v4h-2zM6 11h2v2H6zM16 11h2v2h-2zM8 12h8",
    LV4: "M12 3a7 7 0 0 0-7 7c0 3 2 5 4 6v3h6v-3c2-1 4-3 4-6a7 7 0 0 0-7-7zM9 10.5a1.4 1.4 0 1 0 2.8 0 1.4 1.4 0 1 0-2.8 0zM12.2 10.5a1.4 1.4 0 1 0 2.8 0 1.4 1.4 0 1 0-2.8 0zM10.5 19v-1.5M12 19v-1.5M13.5 19v-1.5",
    unknown: "M6 3h12M6 21h12M7 3c0 6 5 6 5 9s-5 3-5 9M17 3c0 6-5 6-5 9s5 3 5 9",
  };
  return h("svg", {
    width: size, height: size, viewBox: "0 0 24 24", fill: "none",
    stroke: color || "currentColor", strokeWidth: 1.5,
    strokeLinecap: "round", strokeLinejoin: "round",
  }, h("path", { d: paths[kind] || paths.unknown }));
}

// ── pixel-art tier flourishes (owner 2026-11-22: "换成像素风的" + "用1") ──
// Painted on a 16×16 grid at module load, rendered as crisp SVG rects —
// no bitmaps, no external assets, same renderer for the big (banner) and
// small (ladder) sizes. Glyphs: LV1 stacked gold ingots, LV2 slightly-open
// chest leaking gold, LV3 donkey at the mill (拉磨的驴), LV4 tombstone.
// 2026-11-22: wheel→donkey and web→tombstone were owner symbol-swaps —
// radial/circular motifs collapse at 16px; solid silhouettes don't.
const FX_PAL = {
  LV1: { 1: "#22190a", 2: "#fcd34d", 3: "#fef08a", 4: "#fffbe6", 5: "#8a5a10" },
  LV2: { 1: "#0d2b16", 2: "#4ade80", 3: "#bef264", 4: "#f2fefe", 5: "#1d6b35" },
  LV3: { 1: "#241304", 2: "#fb923c", 3: "#ffd8a8", 4: "#fff5e8", 5: "#7c3c10" },
  LV4: { 1: "#241340", 2: "#a78bfa", 3: "#d8c7fd", 4: "#f6efff", 5: "#7a5ec7" },
};
// Fixed colours used across tiers: wood / wood-dark / gold / flame.
const FX_FIX = { 6: "#8a5a10", 7: "#4a2a08", 8: "#fcd34d", 9: "#fb923c" };
const FX_GLYPH = { LV1: "bars", LV2: "chest", LV3: "donkey", LV4: "tomb" };
const W16 = 16;
const fxMk = () => new Uint8Array(256);
const fxPx = (g, x, y, v) => { if (x >= 0 && x < W16 && y >= 0 && y < W16) g[y * W16 + x] = v; };
const fxGv = (g, x, y) => (x < 0 || x >= W16 || y < 0 || y >= W16 ? 0 : g[y * W16 + x]);
const fxCirc = (g, cx, cy, r, v) => { for (let y = 0; y < W16; y++) for (let x = 0; x < W16; x++) { const dx = x - cx, dy = y - cy; if (dx * dx + dy * dy <= r * r) fxPx(g, x, y, v); } };
const fxLine = (g, x1, y1, x2, y2, v) => { const n = Math.max(Math.abs(x2 - x1), Math.abs(y2 - y1)) || 1; for (let i = 0; i <= n; i++) fxPx(g, Math.round(x1 + (x2 - x1) * i / n), Math.round(y1 + (y2 - y1) * i / n), v); };
const fxBox = (g, x, y, w, h_, v) => { for (let j = 0; j < h_; j++) for (let i = 0; i < w; i++) fxPx(g, x + i, y + j, v); };
function fxOutline(g, v) { const b = []; for (let y = 0; y < W16; y++) for (let x = 0; x < W16; x++) if (fxGv(g, x, y) === v) { for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const n = fxGv(g, x + dx, y + dy); if (n === 0) { b.push([x, y]); break; } } } b.forEach(([x, y]) => fxPx(g, x, y, 1)); }
function fxHi(g, v) { const a = []; for (let y = 0; y < W16; y++) for (let x = 0; x < W16; x++) if (fxGv(g, x, y) === v) { const t = fxGv(g, x, y - 1), l = fxGv(g, x - 1, y); const tb = t === 0 || t === 1, lb = l === 0 || l === 1; if (tb && lb) a.push([x, y, 4]); else if (tb || lb) a.push([x, y, 3]); } a.forEach(([x, y, c]) => fxPx(g, x, y, c)); }
const FX_PAINTERS = {
  bars() {
    // Owner 2026-11-22: "如果金币不好渲染,可以试试堆叠在一起的金条" + "金条
    // 肯定要用梯形的吧" + "梯形再明显一点,周围光点换成辐射光线" — wider
    // 5×3 ingots (bright 3-wide top face, shoulders stepping out to a 5-wide
    // base = unmistakable trapezoid); the sparkle dots became radiating rays.
    // 2026-11-22 QA round 2: the white centred glints read as wrong grey
    // squares and a flat 1-row top read as a plain rectangle — now each ingot
    // is 5×4 with a TRAPEZOID top face (far edge 1px over a 3px near edge),
    // slanted side bevels and a wide dark base row; rays use bright gold (3).
    const g = fxMk();
    const bar = (x, y) => {                                                                   // 5×4
      fxPx(g, x + 2, y, 4);                                                                   // top face far edge (white glint)
      fxPx(g, x + 1, y + 1, 3); fxPx(g, x + 2, y + 1, 3); fxPx(g, x + 3, y + 1, 3);           // top face near edge
      fxPx(g, x, y + 2, 5); fxPx(g, x + 4, y + 2, 5);                                         // slanted side bevels
      fxPx(g, x + 1, y + 2, 2); fxPx(g, x + 2, y + 2, 2); fxPx(g, x + 3, y + 2, 2);           // gold front
      fxPx(g, x, y + 3, 5); fxPx(g, x + 1, y + 3, 5); fxPx(g, x + 2, y + 3, 5); fxPx(g, x + 3, y + 3, 5); fxPx(g, x + 4, y + 3, 5); // wide dark base
    };
    [[0, 11], [5, 11], [10, 11]].forEach(([x, y]) => bar(x, y));            // bottom row of three
    [[2, 7], [7, 7]].forEach(([x, y]) => bar(x, y));                        // middle row over the seams
    bar(4, 3);                                                               // crown bar
    const rays = [[[2, 2], [0, 0]], [[12, 2], [14, 0]], [[5, 0], [5, 2]], [[10, 0], [10, 2]], [[0, 8], [1, 8]], [[14, 8], [15, 8]]]; // radiating light
    rays.forEach(([a, b]) => fxLine(g, a[0], a[1], b[0], b[1], 4));
    return g;
  },
  chest() {
    const g = fxMk();
    fxBox(g, 3, 1, 10, 3, 6); fxOutline(g, 6);           // lid
    fxBox(g, 2, 4, 12, 1, 8); fxPx(g, 2, 4, 1); fxPx(g, 13, 4, 1); // gold rim at the crack
    fxBox(g, 2, 5, 12, 2, 8);                             // light leaking through the gap
    [[4, 5, 3], [6, 5, 4], [9, 5, 3], [11, 5, 4], [3, 6, 3], [8, 6, 4], [12, 6, 3]].forEach(([x, y, v]) => fxPx(g, x, y, v)); // glow sparkles
    // Owner 2026-11-22: "箱子打开的一条缝两边画辐射光线" — rays bursting out
    // left and right of the crack.
    fxLine(g, 1, 4, 0, 2, 4); fxLine(g, 1, 6, 0, 8, 4);
    fxLine(g, 14, 4, 15, 2, 4); fxLine(g, 14, 6, 15, 8, 4);
    fxLine(g, 0, 5, 0, 6, 4); fxLine(g, 15, 5, 15, 6, 4);
    fxBox(g, 2, 7, 12, 7, 6); fxOutline(g, 6);            // body
    fxBox(g, 7, 7, 2, 7, 2); fxOutline(g, 2);             // tier-colour ribbon
    fxBox(g, 6, 12, 4, 3, 8); fxOutline(g, 8);            // gold lock
    fxPx(g, 8, 13, 7); fxPx(g, 8, 14, 7);                 // keyhole
    return g;
  },
  // Banner donkey-at-the-mill — 2026-11-22 rework #6: owner swapped the
  // hamster wheel for 拉磨的驴 ("这么小的像素也画不出来，有什么其他替代方案"
  // → 拉磨的驴): "keep at it" is literal donkey work. Side view: long-eared
  // donkey with muzzle to the central axle beam, the beam plugged into a
  // flat two-tier millstone, flour spilling off its right edge. No circles
  // anywhere, so nothing collapses into wheel-soup.
  donkey() {
    const g = fxMk();
    fxLine(g, 0, 13, 15, 13, 5);                                   // ground
    fxBox(g, 7, 10, 7, 1, 5); fxBox(g, 8, 11, 5, 1, 7); fxBox(g, 8, 12, 7, 1, 5); // lower stone
    fxBox(g, 7, 7, 5, 3, 2); fxPx(g, 7, 7, 3); fxPx(g, 8, 7, 3); fxPx(g, 9, 7, 3); // upper stone, lit rim
    fxLine(g, 9, 3, 9, 7, 6); fxPx(g, 9, 3, 4);                     // axle beam + cap
    fxBox(g, 6, 4, 3, 2, 2); fxPx(g, 7, 4, 4); fxPx(g, 8, 5, 4);   // head + eye + muzzle at the beam
    fxLine(g, 6, 2, 6, 3, 2); fxLine(g, 7, 2, 7, 3, 2);            // long ears
    fxLine(g, 6, 6, 5, 7, 2); fxPx(g, 5, 6, 2);                    // neck
    fxBox(g, 1, 7, 5, 3, 2);                                        // body
    fxLine(g, 1, 10, 1, 12, 5); fxLine(g, 2, 10, 2, 12, 5);         // hind legs
    fxLine(g, 4, 10, 4, 12, 5); fxLine(g, 5, 10, 5, 12, 5);         // front legs
    fxLine(g, 0, 6, 0, 8, 3);                                       // tail flick
    fxPx(g, 14, 12, 4); fxPx(g, 15, 12, 4); fxPx(g, 15, 11, 4);     // flour spill
    return g;
  },
  // Banner tombstone — 2026-11-22 rework #5: owner dropped the orb web for a
  // new symbol ("蜘蛛网画不好的话，推荐一下其他象征" → chose 墓碑). It IS the
  // LV4 roast gag — "at this rate your next GPU will retire first": dome
  // headstone with a glowing engraved cross, one ground line, nothing else.
  tomb() {
    const g = fxMk();
    const tops = [6, 5, 4, 3, 3, 3, 3, 4, 5, 6];                  // dome silhouette, x = 3..12
    for (let i = 0; i < 10; i++) {
      const x = 3 + i;
      for (let y = tops[i]; y <= 12; y++) fxPx(g, x, y, 2);       // stone body
      fxPx(g, x, tops[i], 3);                                      // dome lip highlight
      if (i === 0) for (let y = 6; y <= 12; y++) fxPx(g, x, y, 3); // left edge lit
      if (i === 9) for (let y = 6; y <= 12; y++) fxPx(g, x, y, 5); // right edge shaded
    }
    fxLine(g, 8, 5, 8, 10, 4); fxLine(g, 5, 7, 10, 7, 4);         // glowing cross
    fxLine(g, 0, 13, 15, 13, 5);                                   // ground line
    return g;
  },
};
const FX_CACHE = {};
function fxGrid(tier, small) {
  const base = FX_GLYPH[tier];
  if (!base) return null;
  // webMini was deleted together with the ladder icons (owner 2026-11-22:
  // at 16px nothing ever read — the orb web even as a "lilac eye").
  const ck = `${tier}:${base}`;
  if (!FX_CACHE[ck]) FX_CACHE[ck] = FX_PAINTERS[base]();
  return FX_CACHE[ck];
}
function PixelFlourish({ tier, size = 16, style }) {
  const g = fxGrid(tier, size < 40);
  if (!g) return null;
  const pal = FX_PAL[tier];
  const rects = [];
  for (let y = 0; y < W16; y++) for (let x = 0; x < W16; x++) {
    const v = g[y * W16 + x];
    if (!v) continue;
    const c = pal[v] || FX_FIX[v];
    if (c) rects.push(h("rect", { key: `${x}-${y}`, x, y, width: 1, height: 1, fill: c }));
  }
  return h("svg", {
    width: size, height: size, viewBox: "0 0 16 16", shapeRendering: "crispEdges",
    style: { display: "block", ...style },
  }, ...rects);
}

// ── verdict hero (icon + [ LVn · zh ] + EN + roast + big countdown) ─────
function VerdictBanner({ d, onShare }) {
  const v = d.verdict;
  const be = d.break_even;
  const color = TIER_COLOR[v.tier] || MUTED;
  const rgb = tierRGB(v.tier);
  let clock = null;
  if (be && be.state === "ok") {
    clock = h(Countdown, { isoDate: be.date, big: true, color });
  } else if (be && be.state === "already_paid_off") {
    clock = h("span", { style: { ...S.bannerClock, color: GREEN } }, "REACHED — 回本了 · the dream came true 🎉");
  }
  return h("div", {
    style: {
      ...S.banner,
      borderLeft: `5px solid ${color}`,
      background: `linear-gradient(120deg, rgba(${rgb},0.22), rgba(${rgb},0.06) 55%, transparent)`,
      boxShadow: `0 0 52px -12px rgba(${rgb},0.6)`,
      position: "relative", overflow: "hidden",
    },
  },
    h("div", { style: { ...S.bannerIcon, color } },
      h(Icon, { kind: v.tier, size: 44 }),
      v.tier === "LV4" && h("span", { style: S.zz }, "z z z")),
    h("div", { style: { ...S.bannerMain, position: "relative", zIndex: 1 } },
      h("div", { style: { display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" } },
        h("span", { style: { ...S.bannerChip, color, fontWeight: 700 } },
          `[ ${v.tier === "unknown" ? "ONBOARDING" : v.tier} · ${v.label || "…"} ]`),
        // Option B (owner 2026-11-06): <30 days of history → provisional pace,
        // flagged in amber so the number isn't mistaken for the standard
        // 30-day basis (it flips to the real window on day 30).
        v.provisional && h("span", {
          style: {
            fontSize: 11, fontWeight: 700, letterSpacing: 0.3, color: AMBER,
            background: `rgba(${TIER_RGB.LV3},0.16)`,
            border: `1px solid rgba(${TIER_RGB.LV3},0.5)`,
            borderRadius: 20, padding: "2px 10px", whiteSpace: "normal",
          },
        }, `Provisional estimate · based on ${be && be.pace_days ? be.pace_days : "—"} days (switches to the 30-day basis on day 30)`)),
      h("div", { style: S.bannerEn }, v.label),
      v.label_zh && h("div", { style: S.bannerZh }, v.label_zh),
      v.roast && h("div", { style: { ...S.bannerRoast, color } }, v.roast),
      clock),
    // M4: direct-share chip top-right of the hero card (click 1 of §4c).
    // zIndex above the flourish layer; the banner is the share surface.
    onShare && h("div", { key: "share", style: { position: "absolute", right: 12, top: 10, zIndex: 2 } },
      h(ShareChip, { onShare })),
    // Pixel flourish (owner 2026-11-22): big bottom-right decoration in the
    // verdict box, under the text layer, clipped by the rounded corners.
    v.tier !== "unknown" && h("div", {
      key: "flourish",
      style: { position: "absolute", right: 14, bottom: -6, zIndex: 0, pointerEvents: "none", opacity: 0.55 },
    }, h(PixelFlourish, { tier: v.tier, size: 104 })),
  );
}

// ── live countdown to the break-even date (mockup: 17 Y 09 M 01 D …) ─────
function Countdown({ isoDate, big, color }) {
  const target = Date.parse(`${isoDate}T00:00:00Z`);
  const [left, setLeft] = useState(() => (Number.isFinite(target) ? target - Date.now() : 0));
  useEffect(() => {
    if (!Number.isFinite(target)) return undefined;
    setLeft(target - Date.now());
    const id = setInterval(() => setLeft(target - Date.now()), 1000);
    return () => clearInterval(id);
  }, [target]);
  const base = big ? S.bannerClock : S.countdown;
  if (!Number.isFinite(target) || left <= 0) {
    return h("span", { style: { ...base, color: GREEN } }, "REACHED — the dream came true");
  }
  const total = Math.floor(left / 1000);
  const ss = total % 60, mm = Math.floor(total / 60) % 60, hh = Math.floor(total / 3600) % 24;
  const days = Math.floor(total / 86400);
  const Y = Math.floor(days / 365), M = Math.floor((days % 365) / 30), D = days % 30;
  const p2 = (x) => String(x).padStart(2, "0");
  return h("span", { style: big ? { ...base, color: color || TEXT } : S.countdown },
    `${p2(Y)} Y ${p2(M)} MO ${p2(D)} D ${p2(hh)} H ${p2(mm)} M ${p2(ss)} S`);
}

// ── two panels: recovery + break-even (mockup) ───────────────────────────
function Panels({ d, onShare }) {
  const v = d.verdict;
  const b = d.break_even;
  const color = TIER_COLOR[v.tier] || MUTED;
  // M4: every panel card gets its own direct-share chip (each card = a
  // share entry point; the dialog + payload are shared, nothing re-fetched).
  const head = (label) => h("div", { style: S.panelHead },
    h("div", { style: S.overline }, label),
    onShare && h(ShareChip, { onShare }));
  let beContent;
  if (b.state === "ok") {
    // The ticking countdown now lives in the verdict hero (big + bold);
    // this panel keeps the static date + distance.
    beContent = h("div", { style: { display: "flex", flexDirection: "column", gap: 4 } },
      h("div", { style: S.beDate }, b.date),
      h("div", { style: S.panelSub }, `${b.days_remaining} days out`));
  } else if (b.state === "already_paid_off") {
    beContent = h("div", { style: { ...S.beDate, color: GREEN } }, "REACHED");
  } else if (b.state === "no_positive_pace") {
    beContent = h("div", { style: S.note }, "no positive pace in the trailing 30 days — the clock is off");
  } else {
    beContent = h("div", { style: S.note }, "no usage recorded yet — feed it tokens, the clock wakes with data");
  }
  return h("div", { style: S.panels },
    h("div", { style: { ...S.panel, borderLeft: `3px solid ${color}` } },
      head("Hardware Recovery"),
      h("div", { style: { ...S.bigNum, color: v.tier === "unknown" ? SOFT : color } }, `${v.recovery_pct}%`),
      h("div", { style: S.panelSub }, `${usd(d.net_usd)} / ${usd(d.hardware_cost_usd)}`)),
    h("div", { style: S.panel },
      head("Projected Break-Even"),
      beContent),
  );
}

// ── stat strip (mockup: cost / cloud-equiv / pace / net ROI) ─────────────
function StatStrip({ d }) {
  const roi = d.verdict.net_roi_pct;
  const roiColor = roi.startsWith("-") ? RED : GREEN;
  const pace = d.break_even.pace_per_day_usd;
  return h("div", { style: S.statStrip },
    h("div", { style: S.stat },
      h("div", { style: S.statLabel }, "Hardware Cost"),
      h("div", { style: S.statValue }, usd(d.hardware_cost_usd))),
    h("div", { style: S.stat },
      h("div", { style: S.statLabel }, "Cloud-Equivalent"),
      h("div", { style: S.statValue }, usd(d.gross_usd))),
    h("div", { style: S.stat },
      h("div", { style: S.statLabel },
        d.verdict.provisional ? `Pace (${d.break_even.pace_days}d · provisional)` : "Pace (30d)"),
      h("div", { style: S.statValue }, pace ? `$${parseFloat(pace).toFixed(3)}/day` : "—")),
    h("div", { style: S.stat },
      h("div", { style: S.statLabel }, "Net ROI"),
      h("div", { style: { ...S.statValue, color: roiColor } }, `${roi}%`)),
  );
}

// ── cumulative savings chart (SVG, no library) ───────────────────────────
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function monthLabel(iso) {
  const d = new Date(`${iso}T00:00:00Z`);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

function Chart({ curve }) {
  const W = 660, H = 150, PL = 60, PR = 16, PT = 14, PB = 26;
  const pts = curve.points || [];
  if (pts.length < 2) {
    return h("div", { style: { ...S.note, padding: "24px 0", textAlign: "center" } },
      "no data since the start date — the chart is waiting for tokens");
  }
  const t0 = Date.parse(`${pts[0].d}T00:00:00Z`);
  const t1 = Date.parse(`${pts[pts.length - 1].d}T00:00:00Z`);
  const cost = parseFloat(curve.cost) || 0;
  let vMax = cost, vMin = 0;
  for (const p of pts) {
    const v = parseFloat(p.v);
    if (v > vMax) vMax = v;
    if (v < vMin) vMin = v;
  }
  vMax = vMax * 1.08 || 1;
  vMin = Math.min(0, vMin * 1.15);
  const X = (t) => PL + (W - PL - PR) * ((t - t0) / (t1 - t0 || 1));
  const Y = (v) => PT + (H - PT - PB) * (1 - (v - vMin) / (vMax - vMin || 1));
  const nAct = curve.projected ? pts.length - 1 : pts.length;
  const act = pts.slice(0, nAct).map((p) => [X(Date.parse(`${p.d}T00:00:00Z`)), Y(parseFloat(p.v))]);
  const line = act.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
  const base = Y(0) > H - PB ? H - PB : Y(0);
  const area = `${line} L${act[act.length - 1][0].toFixed(1)} ${base.toFixed(1)} L${act[0][0].toFixed(1)} ${base.toFixed(1)} Z`;
  const lastAct = act[act.length - 1];
  const projSeg = curve.projected
    ? h("line", { x1: lastAct[0], y1: lastAct[1], x2: X(t1), y2: Y(cost), stroke: ACCENT, strokeWidth: 1.2, strokeDasharray: "3 5", opacity: 0.4 })
    : null;
  const endP = [X(t1), Y(parseFloat(pts[pts.length - 1].v))];
  const yTicks = [0, cost / 2, cost];
  const xTicks = [
    { t: t0, label: monthLabel(pts[0].d), anchor: "start" },
    { t: lastAct[0] > X(t0) + 40 ? lastAct[0] : null, label: "now", anchor: "middle" },
    { t: t1, label: curve.projected ? monthLabel(pts[pts.length - 1].d) : null, anchor: "end" },
  ].filter((x) => x.t !== null);
  return h("svg", { viewBox: `0 0 ${W} ${H}`, style: { width: "100%", height: "auto", display: "block" } },
    yTicks.map((v, i) => h("g", { key: `y${i}` },
      h("line", { x1: PL, x2: W - PR, y1: Y(v), y2: Y(v), stroke: HAIRLINE, strokeWidth: 0.5 }),
      h("text", { x: PL - 6, y: Y(v) + 3, textAnchor: "end", fill: MUTED, fontSize: 9, fontFamily: MONO },
        `$${v >= 1000 ? (v / 1000).toFixed(v % 1000 ? 1 : 0) + "k" : v.toFixed(v < 10 && v > 0 ? 1 : 0)}`))),
    xTicks.map((x, i) => h("text", { key: `x${i}`, x: x.t, y: H - 8, textAnchor: x.anchor, fill: MUTED, fontSize: 10, fontFamily: MONO }, x.label)),
    h("line", { x1: PL, x2: W - PR, y1: Y(0), y2: Y(0), stroke: MUTED, strokeWidth: 0.75 }),
    h("line", { x1: X(t0), x2: X(t0), y1: Y(cost), y2: H - PB, stroke: MUTED, strokeWidth: 0.5, strokeDasharray: "2 3", opacity: 0.6 }),
    // dashed hardware-cost line (mockup: purple dashed)
    h("line", { x1: PL, x2: W - PR, y1: Y(cost), y2: Y(cost), stroke: PURPLE, strokeWidth: 1.8, strokeDasharray: "6 4" }),
    h("text", { x: W - PR, y: Y(cost) - 6, textAnchor: "end", fill: PURPLE, fontSize: 10, fontFamily: MONO }, `cost $${cost.toLocaleString("en-US")}`),
    h("path", { d: area, fill: ACCENT, opacity: 0.14 }),
    h("path", { d: line, fill: "none", stroke: ACCENT, strokeWidth: 2, strokeLinejoin: "round" }),
    projSeg,
    h("circle", { cx: endP[0], cy: endP[1], r: 3.2, fill: ACCENT }),
  );
}

// ── settings list (mockup: label → control rows) ─────────────────────────
function Settings({ cfg, save, models, defaultModel, applied, primary }) {
  const ep = (cfg.ep || "").trim();
  const ek = (cfg.ek || "").trim();
  const energyHalf = (ep && !ek) || (ek && !ep);
  return h("div", { style: S.card },
    h("div", { style: S.overline },
      primary
        ? "Your hardware — set cost + start date to run the math"
        : "Your hardware — inputs (persisted locally)"),
    h("div", null,
      h("div", { style: S.setRow },
        h("div", { style: S.setLabel }, "Hardware cost"),
        h("input", { style: S.input, value: cfg.hw, onChange: save("hw"), inputMode: "decimal", placeholder: "USD, e.g. 3000" })),
      h("div", { style: S.setRow },
        h("div", { style: S.setLabel }, "Start date"),
        h("input", { style: S.input, type: "date", value: cfg.start, onChange: save("start") })),
      h("div", { style: S.setRow },
        h("div", { style: S.setLabel }, "Benchmark model"),
        h("select", { style: S.input, value: cfg.bench, onChange: save("bench") },
          h("option", { value: "" }, `default — ${defaultModel || "deepseek-flash"}`),
          (models || []).map((m) => h("option", { key: m, value: m }, m)))),
      h("div", { style: { ...S.setRow, borderBottom: "none" } },
        h("div", { style: S.setLabel }, "Electricity (opt.)"),
        h("div", { style: { display: "flex", gap: 8 } },
          h("div", { style: S.affix },
            h("input", { style: S.affixInput, value: cfg.ep, onChange: save("ep"), inputMode: "decimal", placeholder: "0.266" }),
            h("span", { style: S.affixUnit }, "$/kWh")),
          h("div", { style: S.affix },
            h("input", { style: S.affixInput, value: cfg.ek, onChange: save("ek"), inputMode: "decimal", placeholder: "10" }),
            h("span", { style: S.affixUnit }, "kWh/mo"))))
    ),
    energyHalf && h("div", { style: S.warn },
      "electricity needs BOTH a $/kWh rate and a monthly kWh estimate — or leave both empty (gross = net)."),
    !energyHalf && applied && h("div", { style: S.hint },
      applied.kwh_per_month != null
        ? `applied electricity: −${usd(applied.total_applied_usd)} so far · ${usd(applied.monthly_usd)}/mo (${applied.price} ${applied.ccy}/kWh × ${applied.kwh_per_month} kWh/mo) · ~$${parseFloat(applied.per_day_usd)}/day ongoing, netted from pace`
        : `applied electricity: −${usd(applied.usd)} (flat offset — restart the gateway to see the monthly breakdown)`),
  );
}

// ── tier ladder (mockup: LV1 green → LV4 purple) ──────────────────────────
const LADDER = [
  ["LV1", "回本了·太强了！", "PAID OFF. ABSOLUTE LEGEND."],
  ["LV2", "马上回本！", "ALMOST THERE."],
  ["LV3", "还差得远·再接再厉！", "STILL A LONG WAY. KEEP GRINDING."],
  ["LV4", "回本遥遥无期！", "PAYBACK IS A DISTANT DREAM."],
];

function TierLadder({ tier }) {
  return h("div", { style: S.ladder },
    LADDER.map(([id, zh, en]) => {
      const active = tier === id;
      const color = TIER_COLOR[id];
      return h("div", {
        key: id,
        style: { ...S.tier, opacity: active ? 1 : 0.4, border: active ? `1px solid ${color}` : S.tier.border, boxShadow: active ? `0 0 22px -10px ${color}` : "none" },
      },
        // Owner 2026-11-22: "下面那一排小图标根本看不清，都删除" — the 16px
        // pixel flourishes were illegible; ladder rows are labels only now.
        // The line-icon robot-head stays for the unknown/onboarding row.
        id === "unknown" ? h("span", { style: { color } }, h(Icon, { kind: id, size: 18 })) : null,
        h("div", { style: { display: "flex", flexDirection: "column", gap: 1, minWidth: 0 } },
          h("div", { style: { ...S.tierZh, color: active ? color : TEXT } }, en),
          h("div", { style: S.tierSub }, zh)));
    }));
}

// ── T03 usage section (rendering preserved) ────────────────────────────────
function UsageSection({ s }) {
  const t = s.totals || {};
  const empty = (t.sessions || 0) === 0;
  return h("div", { style: { display: "flex", flexDirection: "column", gap: 12 } },
    h("div", { style: S.card },
      empty
        ? h("div", { style: S.note }, "No usage in range. The GPU remains a decorative object.")
        : h("div", { style: S.grid },
            h(Field, { label: "Sessions", value: `${fmt(t.sessions)} (+${fmt(t.subagent_sessions)} sub)` }),
            h(Field, { label: "Input", value: fmt(t.input_tokens) }),
            h(Field, { label: "Output", value: fmt(t.output_tokens) }),
            h(Field, { label: "Cache read", value: fmt(t.cache_read_tokens) }),
            h(Field, { label: "Cache write", value: fmt(t.cache_write_tokens) }),
            h(Field, { label: "Reasoning", value: fmt(t.reasoning_tokens) }),
            h(Field, { label: "Local sessions", value: fmt(s.local_candidate_sessions) }),
            h(Field, { label: "Unknown-route sessions", value: fmt(s.unknown_route_sessions) }),
          ),
    ),
    (s.days || []).length > 0 && h("div", { style: S.card },
      h("div", { style: S.label }, "Daily (last 7 shown)"),
      s.days.slice(-7).reverse().map((d) =>
        h("div", { key: d.day, style: S.dayRow },
          h("span", null, d.day),
          h("span", { style: { color: SOFT } }, `${d.sessions}+${d.subagent_sessions}`),
          h("span", { style: { color: MUTED } },
            `${fmt(d.input_tokens + d.output_tokens + d.cache_read_tokens + d.cache_write_tokens + d.reasoning_tokens)} tok · local ${fmt(d.local_tokens)}`),
        )),
    ),
    (s.audit_notes || []).length > 0 && h("div", { style: S.note }, s.audit_notes.map((n, i) => h("div", { key: i }, `· ${n}`))),
  );
}

// ── page ───────────────────────────────────────────────────────────────────
function RoiPage() {
  // Machine-global on purpose: no profile tab, no per-profile re-keying.
  const [cfg, setCfg] = useState({
    hw: st(ECON_KEYS.hw, ""),
    start: st(ECON_KEYS.start, ""),
    bench: st(ECON_KEYS.bench, ""),
    ep: st(ECON_KEYS.ep, ""),
    ek: st(ECON_KEYS.ek, ""),
  });
  const save = (key) => (e) => {
    const v = e.target.value;
    setCfg((c) => ({ ...c, [key]: v }));
    setSt(ECON_KEYS[key], v);
  };
  const q = useQuery({
    queryKey: ["roi", "summary", "all", tickedModels().join("|")],
    queryFn: () =>
      rest(`/summary?scope=all&local_models=${encodeURIComponent(tickedModels().join(","))}`),
    staleTime: 60_000,
    retry: 1,
  });
  const cfgD = useDebouncedValue(cfg, 500); // debounced copy → drives the query
  const ep = econQuery(cfgD); // economics recompute waits out the typing pause
  const qe = useQuery({
    queryKey: ["roi", "economics", ep || "off", tickedModels().join("|")],
    queryFn: () => (ep ? rest(`/economics?${ep}`) : Promise.resolve(null)),
    staleTime: 60_000,
    retry: 1,
  });
  // Card's model list for the benchmark dropdown (never free-typed).
  const qh = useQuery({
    queryKey: ["roi", "health"],
    queryFn: () => rest("/health"),
    staleTime: 10 * 60_000,
    retry: 1,
  });
  const benchModels = qh.data && qh.data.benchmark_models;
  const benchDefault = qh.data && qh.data.benchmark_default;
  // Manual refresh: re-runs both queries against the backend (which recomputes
  // on the spot — no cron, no self-update; rule-3 clean). Same on any machine:
  // ctx.rest() is the public plugin API.
  const roiFetching = q.isFetching || qe.isFetching;
  const roiRefresh = () => {
    q.refetch();
    if (ep) qe.refetch();
  };
  // Share panel state (M3): the dialog reads the economics payload the page
  // already fetched — no extra request, nothing leaves the machine.
  const [shareOpen, setShareOpen] = useState(false);
  // M4: the one setter every 卡片直达 chip shares — header and cards open
  // the exact same dialog over the exact same payload.
  const openShare = () => setShareOpen(true);

  if (!rest) {
    return h("div", { style: { ...S.root, ...S.note } }, "backend not mounted yet (enable the plugin, restart the gateway)");
  }
  if (q.isLoading) {
    return h("div", { style: S.root }, h(Skeleton, { className: "h-24 w-full" }));
  }
  if (q.error) {
    const d = q.error && (q.error.detail || q.error.message) ? q.error.detail || q.error.message : "the store is not answering";
    return h("div", { style: S.root },
      h("div", { style: S.header }, h("div", { style: S.title }, "ROI / Return on Intelligence")),
      h("div", { style: S.card }, h("div", { style: S.note }, `No data: ${String(d)}`)),
    );
  }
  const s = q.data;
  const appliedEnergy = qe.data && qe.data.energy && qe.data.energy.applied ? qe.data.energy : null;

  let econArea = null;
  if (ep) {
    if (qe.isLoading) {
      econArea = h("div", { style: S.card }, h(Skeleton, { className: "h-20 w-full" }));
    } else if (qe.error) {
      econArea = h("div", { style: S.card },
        h("div", { style: S.overline }, "Recovery — could not compute"),
        h("div", { style: S.note }, `economics: ${String((qe.error && (qe.error.detail || qe.error.message)) || "failed")}`),
        h("div", { style: S.hint }, "check the inputs below — half-set energy fields and non-numeric costs are rejected."));
    } else {
      const d = qe.data;
      econArea = h("div", { style: { display: "flex", flexDirection: "column", gap: 12 } },
        h(VerdictBanner, { d, onShare: openShare }),
        // Tier ladder sits right under the verdict punchline so it is in the
        // first screen (no scroll) — the "where I am on the spectrum" answer
        // to the LVx headline. (owner 2026-11-05: "让这一条出现在头一屏")
        h(TierLadder, { tier: d.verdict.tier }),
        h(Panels, { d, onShare: openShare }),
        h(StatStrip, { d }),
        h("div", { style: S.chartSettings },
          h("div", { style: S.card },
            h("div", { style: S.panelHead },
              h("div", { style: S.overline }, "Cumulative Savings — net since start, projected to break-even"),
              h(ShareChip, { onShare: openShare })),
            h(Chart, { curve: d.curve || { points: [] } })),
          h(Settings, { cfg, save, models: benchModels, defaultModel: benchDefault, applied: appliedEnergy, primary: false })));
    }
  }

  return h("div", { style: S.root },
    h("div", { style: S.header },
      h("div", { style: { display: "flex", alignItems: "baseline", gap: 4, minWidth: 0, flexWrap: "wrap" } },
        h("span", { style: S.titleMark }, ">"),
        h("div", { style: S.title }, "ROI / Return on Intelligence"),
        h("div", { style: { ...S.tagline, marginLeft: 10 } }, "A brutally honest ROI for your local AI rig.")),
      h("div", { style: S.scope },
        h("span", null,
          `SCOPE: ALL PROFILES (${(s.profiles || []).length})` +
          (s.profiles && s.profiles.length ? ` — ${s.profiles.join(", ")}` : "")),
        h("button", {
          style: { ...S.refreshBtn, opacity: roiFetching ? 0.55 : 1, cursor: roiFetching ? "default" : "pointer" },
          onClick: roiRefresh,
          disabled: roiFetching,
          title: "Re-read the store and recompute everything (backend runs on the spot)",
        }, roiFetching ? "REFRESHING…" : "⟳ REFRESH"),
      // 一键分享 (M3): only once there is economics data to put on a card —
      // without hw settings the panel would only show an empty shell, so the
      // button stays hidden (the "无 stats" state the M3 acceptance names).
      ep ? h("button", {
        key: "share",
        style: { ...S.refreshBtn, color: ACCENT, borderColor: ACCENT, opacity: 1, cursor: "pointer" },
        onClick: openShare,
        title: "Make a share card + caption in 2 clicks (made on this computer, never posted for you)",
      }, "⇪ SHARE") : null)),
    ep ? econArea : h("div", { style: { display: "flex", flexDirection: "column", gap: 8 } },
      h(Settings, { cfg, save, models: benchModels, defaultModel: benchDefault, applied: appliedEnergy, primary: true }),
      h("div", { style: S.hint }, "set the hardware cost + start date — the recovery math, countdown and chart run on save.")),
    h("div", { style: S.overline }, "Machine-wide usage — all profiles"),
    h(UsageSection, { s }),
    h("div", { style: S.footer },
      h("div", null, "> ROI Plugin for Hermes Desktop"),
      h("div", null, "Track token savings. Roast your purchase. Count down to (maybe) payback."),
      ep
        ? "Cloud-equivalent estimate — hypothetical, never money earned · read-only"
        : "No hardware configured — usage above is not money yet · read-only"),
    // Fixed overlay, mounted at page root so card overflow clipping can't eat it.
    shareOpen && h(ShareDialog, { key: "share-dialog", d: qe.data, onClose: () => setShareOpen(false) }),
  );
}

export default {
  id: "hermes-roi",
  name: "ROI",
  defaultEnabled: true,
  register(ctx) {
    rest = (path) => ctx.rest(path);
    storage = ctx.storage;
    ctx.register({
      id: "roi-page",
      area: ROUTES_AREA,
      title: "ROI",
      data: { path: "/roi" },
      render: () => h(RoiPage, {}),
    });
    ctx.register({
      id: "roi-nav",
      area: SIDEBAR_NAV_AREA,
      data: { path: "/roi", label: "ROI", codicon: "pulse" },
    });
  },
};
