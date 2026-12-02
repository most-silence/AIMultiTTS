"""各类品牌物料的构图函数。

每个函数返回 (elements, view_box)，元素为 :mod:`brandkit.svg` 的场景元素。
同一套构图同时用于「转曲版」与「可编辑版」，保证两者版式一致。

版式口径见 ``assets/brand/experience-spec.md``（体验侧定案）。
"""

from __future__ import annotations

from . import fonts, params
from .svg import Defs, Polyline, Raw, Rect, Text

# ---------------------------------------------------------------------------
# 主题
# ---------------------------------------------------------------------------

#: README 横幅主题：最外层与 GitHub 画布一致，品牌暖调只下沉到图形区区块面
BANNER_THEMES = {
    "light": {
        "name": "light",
        "bg": params.GITHUB_CANVAS["light"],       # #FFFFFF
        "block": params.LIGHT["paper-0"],          # #FBF8F3 内部区块面
        "line": params.LIGHT["ink-3"],             # 分隔线（≥3:1）
        # chip 描边：与区块面 #FBF8F3 实测 3.27:1、对画布 #FFFFFF 3.47:1
        # —— 旧的 paper-3 #D3C7B6 只有 1.57:1，浅色版 chip 几乎不可见，
        #    会导致深浅两版横幅视觉不一致。
        "chip_stroke": params.LIGHT["chip-stroke"],
        "brand": params.LIGHT["brand-ink"],
        "cinnabar": params.LIGHT["brand-cinnabar"],
        "ink1": params.LIGHT["ink-1"],
        "ink2": params.LIGHT["ink-2"],
        "ink3": params.LIGHT["ink-3"],
        "ink4": params.LIGHT["ink-4"],
    },
    "dark": {
        "name": "dark",
        "bg": params.GITHUB_CANVAS["dark"],        # #0D1117
        "block": params.DARK["paper-0"],           # #131110 内部区块面
        "line": params.DARK["ink-3"],
        # chip 描边：与区块面 #131110 实测 3.18:1、对画布 #0D1117 3.20:1
        "chip_stroke": params.DARK["chip-stroke"],
        "brand": params.DARK["brand-ink-text"],    # #5FB3A6
        "cinnabar": params.DARK["brand-cinnabar-text"],  # #F0826E
        "ink1": params.DARK["ink-1"],
        "ink2": params.DARK["ink-2"],
        "ink3": params.DARK["ink-3"],
        "ink4": params.DARK["ink-4"],
    },
}

#: 海报 / OG 主题：独立物料，可直接用宣纸底
POSTER_THEME = {
    "name": "light",
    "bg": params.LIGHT["paper-0"],
    "block": params.LIGHT["paper-1"],
    "line": params.LIGHT["ink-3"],
    "brand": params.LIGHT["brand-ink"],
    "cinnabar": params.LIGHT["brand-cinnabar"],
    "ink1": params.LIGHT["ink-1"],
    "ink2": params.LIGHT["ink-2"],
    "ink3": params.LIGHT["ink-3"],
    "ink4": params.LIGHT["ink-4"],
    "chip_stroke": params.LIGHT["chip-stroke"],
}

#: 品牌资产（favicon / lockup / 图形标）主题
BRAND_THEME = POSTER_THEME


# ---------------------------------------------------------------------------
# 图形标
# ---------------------------------------------------------------------------


def mark_elements(x: float, y: float, size: float, theme: dict,
                  simple: bool = False, inset_frame: bool = False,
                  with_dot: bool = True) -> list:
    """在 (x, y, size, size) 的方框内绘制主标（印面 + 声线 + 朱砂点）。

    ``inset_frame=True`` 时把描边内收半个线宽，使印面**外沿**正好等于
    size 的 62.5%（安卓自适应图标安全圆用）。
    ``with_dot=False`` 时省略朱砂印点（安卓前景层：单色反白剪影）。
    """
    s = size / params.MASTER
    seal = params.SEAL_RECT
    out: list = []

    if inset_frame:
        half = params.SEAL_STROKE / 2.0
        rect = {
            "x": seal["x"] + half,
            "y": seal["y"] + half,
            "w": seal["w"] - params.SEAL_STROKE,
            "h": seal["h"] - params.SEAL_STROKE,
            "rx": max(seal["rx"] - half, 0),
        }
    else:
        rect = seal

    out.append(Rect(
        x + rect["x"] * s, y + rect["y"] * s,
        rect["w"] * s, rect["h"] * s, rx=rect["rx"] * s,
        fill=None, stroke=theme["brand"], stroke_width=params.SEAL_STROKE * s,
    ))

    points = params.WAVE_POINTS_SIMPLE if simple else params.WAVE_POINTS
    out.append(Polyline(
        [(x + px * s, y + py * s) for px, py in points],
        fill="none", stroke=theme["brand"], stroke_width=params.SEAL_STROKE * s,
    ))

    if with_dot:
        dot = params.SEAL_DOT
        out.append(Rect(
            x + dot["x"] * s, y + dot["y"] * s,
            dot["size"] * s, dot["size"] * s, rx=dot["rx"] * s,
            fill=theme["cinnabar"],
        ))
    return out


def solid_mark_elements(color: str, mask_id: str = "solid") -> list:
    """实心剪影版：圆角方 + 真实透明的胶囊槽（mask 挖孔，非浅色覆盖）。"""
    m = params.MASTER
    slot = params.SOLID_SLOT
    seal = params.SEAL_RECT
    defs = Defs([Raw(
        f'<mask id="{mask_id}" maskUnits="userSpaceOnUse" x="0" y="0" '
        f'width="{m}" height="{m}">'
        f'<rect width="{m}" height="{m}" fill="#ffffff"/>'
        f'<rect x="{slot["x"]}" y="{slot["y"]}" width="{slot["w"]}" '
        f'height="{slot["h"]}" rx="{slot["rx"]}" fill="#000000"/>'
        f'</mask>'
    )])
    body = Raw(f'<rect x="{seal["x"]}" y="{seal["y"]}" '
               f'width="{seal["w"]}" height="{seal["h"]}" '
               f'rx="{seal["rx"]}" fill="{color}" mask="url(#{mask_id})"/>')
    return [defs, body]


def favicon_elements(size: float, ink: str, paper: str | None = None) -> list:
    """16px 专用形态。

    ``paper=None`` → 槽为**真实透明孔**（favicon：基础设施资产必须单色）。
    ``paper=色值``  → 槽为宣纸色（symbol-16：品牌形态）。
    """
    slot = params.S16_SLOT
    if paper is not None:
        return [
            Rect(0, 0, size, size, fill=ink),
            Rect(slot["x"], slot["y"], slot["w"], slot["h"], rx=slot["rx"],
                 fill=paper),
        ]
    mask_id = "slot"
    return [
        Defs([Raw(
            f'<mask id="{mask_id}" maskUnits="userSpaceOnUse" x="0" y="0" '
            f'width="{size}" height="{size}">'
            f'<rect width="{size}" height="{size}" fill="#ffffff"/>'
            f'<rect x="{slot["x"]}" y="{slot["y"]}" width="{slot["w"]}" '
            f'height="{slot["h"]}" rx="{slot["rx"]}" fill="#000000"/>'
            f'</mask>'
        )]),
        Raw(f'<rect width="{size}" height="{size}" fill="{ink}" '
            f'mask="url(#{mask_id})"/>'),
    ]


# ---------------------------------------------------------------------------
# 文字工具
# ---------------------------------------------------------------------------


def T(x, y, content, size, color, font="sans", weight=400, tracking=0.0,
      anchor="start", opacity=None, mixed=False) -> Text:
    return Text(x=x, y=y, text=content, size=size, font=font, weight=weight,
                fill=color, anchor=anchor, tracking=tracking, opacity=opacity,
                mixed=mixed)


def _ink_metrics(text, font, size, weight=400, tracking=0.0, mixed=False):
    """返回 (ink_y0, ink_y1)：基线以上 / 以下的墨迹距离。"""
    if mixed:
        run = fonts.text_to_path_mixed(text, font, size, 0, 0, weight=weight,
                                       tracking=tracking)
    else:
        run = fonts.text_to_path(text, font, size, 0, 0, weight=weight,
                                  tracking=tracking)
    return run.ink_y0, run.ink_y1


def _measure(text, font, size, weight=400, mixed=False, tracking=0.0) -> float:
    if mixed:
        return fonts.text_to_path_mixed(text, font, size, 0, 0, weight=weight,
                                        tracking=tracking).advance
    return fonts.text_to_path(text, font, size, 0, 0, weight=weight,
                              tracking=tracking).advance


def text_block(lines, font, size, band_top, band_bottom, line_h, color, x,
               weight=400, tracking=0.0, mixed=False, anchor="start") -> list:
    """把多行文本排进一个纵向带（band），返回场景元素。

    - 文本块在带内垂直居中（按墨迹高度，不是按字框）
    - 多行之间走**严格基线网格**（行距 = line_h），不随行长漂移
    """
    if not lines:
        return []
    top_ink, bottom_ink = _ink_metrics(lines[0], font, size, weight, tracking, mixed)
    block_h = (top_ink - bottom_ink) + line_h * (len(lines) - 1)
    block_top = band_top + (band_bottom - band_top - block_h) / 2.0
    base = block_top + top_ink
    out: list = []
    for index, line in enumerate(lines):
        if index:
            base += line_h
        out.append(T(x, base, line, size, color, font=font, weight=weight,
                     tracking=tracking, anchor=anchor, mixed=mixed))
    return out


def block_baseline(lines, font, size, band_top, band_bottom, line_h,
                   weight=400, tracking=0.0, mixed=False) -> float:
    """返回文本块第一行的基线 y（用于左对齐 + 手工跟排的场景）。"""
    if not lines:
        return band_top
    top_ink, bottom_ink = _ink_metrics(lines[0], font, size, weight, tracking, mixed)
    block_h = (top_ink - bottom_ink) + line_h * (len(lines) - 1)
    block_top = band_top + (band_bottom - band_top - block_h) / 2.0
    return block_top + top_ink


def block_height(lines, font, size, line_h, weight=400, tracking=0.0,
                 mixed=False) -> float:
    """文本块的实际墨迹高度（与 text_block 的排版口径一致）。"""
    if not lines:
        return 0.0
    top_ink, bottom_ink = _ink_metrics(lines[0], font, size, weight, tracking, mixed)
    return (top_ink - bottom_ink) + line_h * (len(lines) - 1)


def pick_font(text: str) -> str:
    """纯 ASCII 用拉丁字体（IBM Plex Sans），含中文用黑体。"""
    return "latin" if all(ord(ch) < 0x2E80 for ch in text) else "sans"


def label_row(labels, size, x, baseline_y, zone_w, theme, weight=500,
              gap_ratio=0.9, color=None) -> list:
    """一排「特性标签 chip」。

    每个 chip 画成圆角矩形描边标签（本地矢量绘制，不用 shields.io 远程徽章）：
    描边 2px、圆角 ≥8px、左右内边距 ≥20px、上下内边距 ≥8px，chip 之间水平间距 ≥16px。
    文字在标签内水平居中。

    **必须整体落在 ``zone_w`` 内**（窄版即左 62% 文字区）：依次让出
    「间距 → 内边距 → 字号」，任何情况下都不允许越界到右侧图形区。
    """
    color = color or theme["ink2"]
    stroke = theme.get("chip_stroke") or theme.get("line") or theme["ink3"]
    pad_y = max(8.0, size * 0.22)

    text_size = size
    inner = max(20.0, size * 0.55)
    gap = size * gap_ratio
    widths: list[float] = []
    box_widths: list[float] = []
    fitted = False
    for text_size in (size, size - 2, size - 4, size - 6, size - 8, size - 10):
        if text_size < 14:
            break
        widths = [_measure(label, "sans", text_size, weight) for label in labels]
        for inner in (max(20.0, size * 0.55), max(14.0, size * 0.55 - 3),
                      max(11.0, size * 0.55 - 6)):
            box_widths = [w + 2 * inner for w in widths]
            span = sum(box_widths)
            gap = max((zone_w - span) / max(len(labels) - 1, 1), 0.0)
            if span + gap * max(len(labels) - 1, 0) <= zone_w:
                fitted = True
                break
        if fitted:
            break
    if not fitted:
        # 极端兜底：缩到最小字号并按可用宽均分
        text_size = max(14.0, size - 12)
        inner = 11.0
        widths = [_measure(label, "sans", text_size, weight) for label in labels]
        box_widths = [w + 2 * inner for w in widths]
        gap = max((zone_w - sum(box_widths)) / max(len(labels) - 1, 1), 0.0)

    box_h = text_size + 2 * pad_y
    box_top = baseline_y - text_size - pad_y
    out: list = []
    cursor = x
    for label, box_w in zip(labels, box_widths):
        out.append(Rect(x=cursor, y=box_top, w=box_w, h=box_h,
                        rx=max(8.0, text_size * 0.28), fill="none",
                        stroke=stroke, stroke_width=2))
        out.append(T(cursor + inner, baseline_y, label, text_size, color, font="sans",
                     weight=weight, tracking=params.TRACKING["han"]))
        cursor += box_w + gap
    return out


def label_column(labels, size, x, top_y, theme, weight=500,
                color=None, row_gap_ratio=0.55, pad_x=None, pad_y=None) -> list:
    """竖排一列「特性标签 chip」，每个 chip 为圆角矩形描边标签。

    描边 2px、圆角 ≥8px、左右内边距 ≥20px、上下内边距 ≥8px、行间距 ≥16px。
    """
    color = color or theme["ink2"]
    # chip 描边：优先用主题显式指定的 chip_stroke（对底色 ≥3:1）；
    # 兜底才用 paper-3 / 分隔线色。
    if theme.get("chip_stroke"):
        stroke = theme["chip_stroke"]
    elif theme.get("name") == "light":
        stroke = params.LIGHT["chip-stroke"]
    else:
        stroke = theme.get("line") or theme["ink3"]
    pad_x = max(20.0, size * 0.55) if pad_x is None else pad_x
    pad_y = max(8.0, size * 0.22) if pad_y is None else pad_y
    box_h = size + 2 * pad_y
    row_gap = max(16.0, size * row_gap_ratio)
    out: list = []
    cursor_y = top_y
    for label in labels:
        width = _measure(label, "sans", size, weight)
        box_w = width + 2 * pad_x
        out.append(Rect(x=x, y=cursor_y, w=box_w, h=box_h,
                        rx=max(8.0, size * 0.28), fill="none",
                        stroke=stroke, stroke_width=2))
        out.append(T(x + pad_x, cursor_y + pad_y + size, label, size,
                     color, font="sans", weight=weight,
                     tracking=params.TRACKING["han"]))
        cursor_y += box_h + row_gap
    return out


def brand_row(x, y, size, theme, word_size, cn=False, color=None) -> list:
    """品牌行：小图形标 + 品牌名。"""
    out = mark_elements(x, y, size, theme)
    text_x = x + size + size * 0.28
    if cn:
        base = fonts.visual_center_baseline(params.COPY_CN_BRAND, "serif", word_size,
                                            y + size / 2, 600)
        out.append(T(text_x, base, params.COPY_CN_BRAND, word_size,
                     color or theme["ink1"], font="serif", weight=600,
                     tracking=params.TRACKING["han"]))
    else:
        base = fonts.visual_center_baseline(params.COPY_LATIN_BRAND, "latin", word_size,
                                            y + size / 2, 600)
        out.append(T(text_x, base, params.COPY_LATIN_BRAND, word_size,
                     color or theme["ink2"], font="latin", weight=600,
                     tracking=params.TRACKING["latin"]))
    return out


def background(w, h, theme) -> list:
    """满幅不透明、直角、无羽化、无圆角、无阴影。"""
    return [Rect(0, 0, w, h, fill=theme["bg"])]


def _latinish(char: str) -> bool:
    return ("A" <= char <= "Z" or "a" <= char <= "z"
            or char.isdigit() or char in "./+-")


def _tokenize(text: str) -> list[str]:
    """切词：拉丁单词整体成词，中文逐字成词，空格独立。"""
    tokens: list[str] = []
    buffer = ""
    for char in text:
        if _latinish(char):
            buffer += char
        elif char == " ":
            if buffer:
                tokens.append(buffer)
                buffer = ""
            tokens.append(" ")
        else:
            if buffer:
                tokens.append(buffer)
                buffer = ""
            tokens.append(char)
    if buffer:
        tokens.append(buffer)
    return tokens


def _split_space_chunks(text: str) -> list[str]:
    """按空格切块，空格跟随前一块（行尾空格在断行时被丢弃）。"""
    chunks: list[str] = []
    buffer = ""
    for char in text:
        buffer += char
        if char == " ":
            chunks.append(buffer)
            buffer = ""
    if buffer:
        chunks.append(buffer)
    return chunks


def _balance_segment(segment: str, font: str, size: float, max_w: float,
                     weight: int, mixed: bool) -> list[str]:
    """段内**平衡断行**：在「每行 ≤ max_w」前提下最小化各行宽度的最大值。

    等价于 CSS ``text-wrap: balance`` —— 贪心断行会把最后一行压成孤行
    （如「TTS」），平衡断行会把宽度摊到各行。
    """
    def measure(value: str) -> float:
        return _measure(value, font, size, weight, mixed)

    chunks = _split_space_chunks(segment)
    expanded: list[str] = []
    for chunk in chunks:
        if measure(chunk) <= max_w or len(chunk) <= 2:
            expanded.append(chunk)
            continue
        # 单块超宽 → 逐字拆开（保留尾部空格）
        tail = ""
        if chunk.endswith(" "):
            tail = " "
            chunk = chunk[:-1]
        buffer = ""
        for char in chunk:
            if buffer and measure(buffer + char) > max_w:
                expanded.append(buffer + tail)
                tail = ""
                buffer = char
            else:
                buffer += char
        if buffer:
            expanded.append(buffer + tail)
    chunks = expanded

    count = len(chunks)
    if count == 0:
        return []
    prefix = [0.0]
    for chunk in chunks:
        prefix.append(prefix[-1] + measure(chunk))

    inf = float("inf")
    dp = [[inf] * (count + 1) for _ in range(count + 1)]
    cut = [[0] * (count + 1) for _ in range(count + 1)]
    dp[count][0] = 0.0
    for lines in range(1, count + 1):
        for start in range(count - 1, -1, -1):
            for end in range(start + 1, count + 1):
                width = prefix[end] - prefix[start]
                if width > max_w + 0.5:
                    break
                rest = dp[end][lines - 1]
                if rest == inf:
                    continue
                candidate = max(width, rest)
                if candidate < dp[start][lines]:
                    dp[start][lines] = candidate
                    cut[start][lines] = end

    line_count = next((n for n in range(1, count + 1) if dp[0][n] < inf), count)
    out: list[str] = []
    index = 0
    remaining = line_count
    while index < count:
        end = cut[index][remaining] or index + 1
        if end <= index:
            end = index + 1
        out.append("".join(chunks[index:end]).strip())
        index = end
        remaining -= 1
    return [line for line in out if line]


def _wrap(text: str, font: str, size: float, max_w: float, weight: int = 400,
          mixed: bool = False, prefer: str = "，") -> list[str]:
    """按可用宽度断行（平衡断行）。

    先按「优先断点」（默认中文逗号）切段，段不可拆 —— 保证
    「让每个角色，只有一个声音」断在逗号后，而不是断在词中间；
    段内再做平衡划分，避免出现孤行。
    """
    if _measure(text, font, size, weight, mixed) <= max_w:
        return [text]

    segments: list[str] = []
    buffer = ""
    for char in text:
        buffer += char
        if char in prefer:
            segments.append(buffer)
            buffer = ""
    if buffer:
        segments.append(buffer)

    lines: list[str] = []
    for segment in segments:
        lines.extend(_balance_segment(segment, font, size, max_w, weight, mixed))
    return _rebalance(_fix_line_starts([line.strip() for line in lines if line.strip()]),
                       font, size, max_w, weight, mixed)


def _rebalance(lines: list[str], font: str, size: float, max_w: float,
               weight: int, mixed: bool) -> list[str]:
    """两行明显不均衡时（例如末行只剩一个短英文词），把上一行末尾的词挪下来。"""
    if len(lines) < 2:
        return lines
    last_w = _measure(lines[-1], font, size, weight, mixed)
    prev_w = _measure(lines[-2], font, size, weight, mixed)
    old_balance = min(prev_w, last_w) / max(prev_w, last_w, 1e-6)
    cut = lines[-2].rfind(" ")
    if cut <= 0:
        return lines
    moved = lines[-2][cut + 1:]
    new_prev = lines[-2][:cut].rstrip()
    new_last = f"{moved} {lines[-1]}"
    if _measure(new_last, font, size, weight, mixed) > max_w:
        return lines
    width1 = _measure(new_prev, font, size, weight, mixed)
    width2 = _measure(new_last, font, size, weight, mixed)
    new_balance = min(width1, width2) / max(width1, width2, 1e-6)
    if new_balance > old_balance + 0.05:
        lines[-2] = new_prev
        lines[-1] = new_last
    return lines


#: 不宜出现在中文行首的字符（简化的避头尾规则：助词类）
NO_LINE_START = "的了着过"

#: 行尾不可与其后内容拆开的标点（这些字符后面可以直接断行）
LINE_END_PUNCT = "，。、；：？！）】》」』"'"'


def _fix_line_starts(lines: list[str]) -> list[str]:
    """避头尾：行首不得是「的 / 了 / 着 / 过」这类助词。

    若上一行以标点结尾，则该处断行本就合法，不做调整。
    """
    for index in range(1, len(lines)):
        guard = 0
        while (lines[index] and lines[index][0] in NO_LINE_START
               and len(lines[index - 1]) > 1
               and lines[index - 1][-1] not in LINE_END_PUNCT
               and guard < 4):
            lines[index] = lines[index - 1][-1] + lines[index]
            lines[index - 1] = lines[index - 1][:-1]
            guard += 1
    return [line for line in lines if line.strip()]


# ---------------------------------------------------------------------------
# README 横幅 · 宽版 1200×400
# ---------------------------------------------------------------------------


def banner_wide(theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    cfg = params.BANNER_WIDE
    w, h = cfg["box"]
    mx = cfg["margin_x"]
    content_w = w - 2 * mx
    text_w = content_w * cfg["split"][0]
    graphic_x = mx + text_w
    graphic_w = content_w * cfg["split"][1]

    out = background(w, h, theme)

    # —— 图形区：右侧 38% 整列内部区块面
    # 品牌暖调只下沉到内部区块面，绝不铺到画布边缘（否则窄屏上读作「两块白」）。
    out.append(Rect(graphic_x, 0, graphic_w, h, fill=theme["block"]))

    # —— L1 品牌行（15%）
    brand_size = 46
    out += brand_row(mx, 10, brand_size, theme, cfg["size_brand"])

    # —— L2 主标题（45%，必须最大）：思源宋体 SC（≥32px）
    # 折行宽度 = 左 62% 文字区实测宽度，主标题**不得越出该区**。
    main_size = cfg["size_main"]
    main_lines = _wrap(params.COPY_MAIN, "serif", main_size, text_w, weight=600)
    out += text_block(main_lines, "serif", main_size, 64, 224, main_size * 1.15,
                      theme["ink1"], mx, weight=600, tracking=params.TRACKING["han"])

    # —— L3 副标题（25%）：同样锁在左 62% 区内折行；行距 1.5（正文硬性下限）
    sub_size = cfg["size_sub"]
    sub_lines = _wrap(params.COPY_SUB, "sans", sub_size, text_w, weight=400,
                      mixed=True)
    out += text_block(sub_lines, "sans", sub_size, 236, 362, sub_size * 1.5,
                      theme["ink2"], mx, weight=400,
                      tracking=params.TRACKING["han"], mixed=True)

    # —— L5 页脚技术栈（5%）：左列底部一条，带分隔线（不跨入右侧图形列）
    foot_y = 368
    out.append(Rect(mx, foot_y, text_w, 1, fill=theme["line"]))
    foot_base = block_baseline([params.COPY_FOOTER], "latin", cfg["size_footer"],
                               foot_y, h, cfg["size_footer"], weight=400)
    out.append(T(mx, foot_base, params.COPY_FOOTER, cfg["size_footer"], theme["ink3"],
                 font="latin", weight=400, tracking=params.TRACKING["latin"]))

    # —— 图形区上部：印面 + 声线 + 朱砂印点
    mark_size = 168
    mark_x = graphic_x + (graphic_w - mark_size) / 2
    out += mark_elements(mark_x, 26, mark_size, theme)

    # —— 图形区下部：特性标签竖排 3 行（圆角描边 chip）
    # 竖排在图形列是纵向预算的必然结果：左列的 72/48/40/28 四级字号
    # 在 400px 高的横幅里放不下第五行，横排会溢出左 62% 区。
    chip_size = cfg["size_chip"]
    chip_pad_x = max(20.0, chip_size * 0.55)
    chip_pad_y = max(8.0, chip_size * 0.22)
    # 图形区下部可用高度：自图形标底部到画布底部留 20px 收口。
    mark_bottom = 26 + 168
    area_top = mark_bottom + 18
    area_bottom = h - 20
    # 三个 chip 纵向排布：按可用高度反推字号，使整体恰好落在区域内。
    n = len(params.CHIPS_WIDE)
    for try_size in (chip_size, chip_size - 2, chip_size - 4, chip_size - 6,
                     chip_size - 8, chip_size - 10, chip_size - 12):
        if try_size < 22:
            break
        pad_x = max(16.0, try_size * 0.55)
        pad_y = max(6.0, try_size * 0.22)
        box_h = try_size + 2 * pad_y
        row_gap = max(12.0, try_size * 0.5)
        need = n * box_h + (n - 1) * row_gap
        if need <= area_bottom - area_top:
            chip_size = try_size
            chip_pad_x, chip_pad_y = pad_x, pad_y
            break
    chip_w = max(_measure(label, "sans", chip_size, 500) + 2 * chip_pad_x
                 for label in params.CHIPS_WIDE)
    chip_x = mark_x + (mark_size - chip_w) / 2
    chip_h = chip_size + 2 * chip_pad_y
    chip_row_gap = max(12.0, chip_size * 0.5)
    chip_top = area_top
    out += label_column(list(params.CHIPS_WIDE), chip_size, chip_x, chip_top, theme,
                        row_gap_ratio=0.5, pad_x=chip_pad_x, pad_y=chip_pad_y)

    return out, (0, 0, w, h)


# ---------------------------------------------------------------------------
# README 横幅 · 窄版 640×480
# ---------------------------------------------------------------------------


def banner_narrow(theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    cfg = params.BANNER_NARROW
    w, h = cfg["box"]
    mx = cfg["margin_x"]
    content_w = w - 2 * mx
    text_w = content_w * cfg["split"][0]
    graphic_x = mx + text_w
    graphic_w = content_w * cfg["split"][1]

    out = background(w, h, theme)

    # —— 图形区底块（右侧整列）
    block_top = 40
    block_bottom = h - 40
    out.append(Rect(graphic_x, block_top, graphic_w, block_bottom - block_top,
                    fill=theme["block"]))

    # —— L1 品牌行
    brand_size = 34
    out += brand_row(mx, 88, brand_size, theme, cfg["size_brand"])

    # —— L2 主标题
    main_size = cfg["size_main"]
    main_lines = _wrap(params.COPY_MAIN, "serif", main_size, text_w, weight=600)
    out += text_block(main_lines, "serif", main_size, 132, 252, main_size * 1.15,
                      theme["ink1"], mx, weight=600, tracking=params.TRACKING["han"])

    # —— L3 副标题（行距 1.5 = 正文硬性下限）
    sub_size = cfg["size_sub"]
    sub_lines = _wrap(params.COPY_SUB, "sans", sub_size, text_w, weight=400,
                      mixed=True)
    out += text_block(sub_lines, "sans", sub_size, 250, 330, sub_size * 1.5,
                      theme["ink2"], mx, weight=400,
                      tracking=params.TRACKING["han"], mixed=True)

    # —— L4 特性标签（窄版承载完整特性说明）
    chip_size = cfg["size_chip"]
    chip_base = block_baseline([params.CHIPS_FULL[0]], "sans", chip_size, 336, 384,
                               chip_size, weight=500)
    out += label_row(params.CHIPS_FULL, chip_size, mx, chip_base, text_w,
                     theme, color=theme["ink2"])

    # 窄版不放页脚行

    # —— 图形区
    mark_size = 168
    out += mark_elements(graphic_x + (graphic_w - mark_size) / 2,
                         (block_top + block_bottom - mark_size) / 2, mark_size, theme)

    return out, (0, 0, w, h)


# ---------------------------------------------------------------------------
# OG 图 1200×630
# ---------------------------------------------------------------------------


def og_image(theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    w, h = params.OG["box"]
    mx = 72
    content_w = w - 2 * mx
    text_w = content_w * 0.62
    graphic_x = mx + text_w
    graphic_w = content_w * 0.38

    out = background(w, h, theme)
    out.append(Rect(graphic_x, 0, graphic_w, h, fill=theme["block"]))

    out += brand_row(mx, 48, 52, theme, 34, cn=True)

    main_size = 76
    main_lines = _wrap(params.COPY_MAIN, "serif", main_size, text_w, weight=600)
    out += text_block(main_lines, "serif", main_size, 118, 300, main_size * 1.15,
                      theme["ink1"], mx, weight=600, tracking=params.TRACKING["han"])

    sub_size = 38
    sub_lines = _wrap(params.COPY_SUB, "sans", sub_size, text_w, weight=400,
                      mixed=True)
    out += text_block(sub_lines, "sans", sub_size, 306, 412, sub_size * 1.5,
                      theme["ink2"], mx, weight=400,
                      tracking=params.TRACKING["han"], mixed=True)

    chip_base = block_baseline([params.CHIPS_WIDE[0]], "sans", 28, 424, 474, 28,
                               weight=500)
    out += label_row(params.CHIPS_WIDE, 28, mx, chip_base, text_w, theme,
                     color=theme["ink2"])

    repo_base = block_baseline([params.COPY_REPO], "latin", 24, 520, 574, 24,
                               weight=400)
    out.append(T(mx, repo_base, params.COPY_REPO, 24, theme["ink3"], font="latin",
                 weight=400, tracking=params.TRACKING["latin"]))

    mark_size = 300
    out += mark_elements(graphic_x + (graphic_w - mark_size) / 2,
                         (h - mark_size) / 2, mark_size, theme)

    return out, (0, 0, w, h)


# ---------------------------------------------------------------------------
# 海报
# ---------------------------------------------------------------------------

POSTER_TYPE = {
    "landscape": {"main": 96, "sub": 50, "chip": 38, "brand": 40, "row": 32,
                  "head": 30, "footer": 26, "mark": 76},
    "portrait": {"main": 96, "sub": 42, "chip": 32, "brand": 36, "row": 29,
                 "head": 28, "footer": 24, "mark": 68},
    "square": {"main": 100, "sub": 44, "chip": 34, "brand": 38, "row": 30,
               "head": 29, "footer": 25, "mark": 72},
}


def poster(orientation: str, theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    cfg = params.POSTER[orientation]
    w, h = cfg["box"]
    margin = round(min(w, h) * cfg["margin_ratio"])
    type_ = POSTER_TYPE[orientation]

    content_w = w - 2 * margin
    content_h = h - 2 * margin
    bands = params.POSTER_BANDS
    band_h = {k: content_h * v for k, v in bands.items()}

    out = background(w, h, theme)

    top = margin
    title_h = band_h["title"]
    compare_h = band_h["compare"]
    chips_h = band_h["chips"]
    footer_h = band_h["footer"]

    # —— 标题区（45%）：品牌行 → 主标题 → 副标题
    brand_size = type_["mark"]
    out += brand_row(margin, top, brand_size, theme, type_["brand"], cn=True)

    main_size = type_["main"]
    main_lh = main_size * 1.15
    main_lines = _wrap(params.COPY_MAIN, "serif", main_size, content_w * 0.8,
                       weight=600)
    main_h = block_height(main_lines, "serif", main_size, main_lh, weight=600)

    sub_size = type_["sub"]
    sub_lh = sub_size * 1.5
    sub_lines = _wrap(params.COPY_SUB, "sans", sub_size, content_w * 0.8, weight=400,
                      mixed=True)
    sub_h = block_height(sub_lines, "sans", sub_size, sub_lh, weight=400, mixed=True)

    rest_top = top + brand_size + 28
    rest_bottom = top + title_h
    group_h = main_h + 18 + sub_h
    group_top = rest_top + max((rest_bottom - rest_top - group_h) / 2.0, 0)

    out += text_block(main_lines, "serif", main_size, group_top,
                      group_top + main_h, main_lh, theme["ink1"], margin,
                      weight=600, tracking=params.TRACKING["han"])
    out += text_block(sub_lines, "sans", sub_size, group_top + main_h + 18,
                      group_top + main_h + 18 + sub_h, sub_lh, theme["ink2"],
                      margin, weight=400, tracking=params.TRACKING["han"], mixed=True)

    # —— 差异对比带（22%）：普通 TTS vs 本项目
    compare_top = top + title_h
    panel_gap = 28
    panel_w = (content_w - panel_gap) / 2
    _compare_panel(out, params.COMPARE["left_title"], params.COMPARE["left"],
                   margin, compare_top, panel_w, compare_h, theme, type_, filled=False)
    _compare_panel(out, params.COMPARE["right_title"], params.COMPARE["right"],
                   margin + panel_w + panel_gap, compare_top, panel_w, compare_h,
                   theme, type_, filled=True)

    # —— 特性带（10%）
    chips_top = compare_top + compare_h
    chip_base = block_baseline([params.CHIPS_FULL[0]], "sans", type_["chip"],
                               chips_top, chips_top + chips_h, type_["chip"],
                               weight=500)
    out += label_row(params.CHIPS_FULL, type_["chip"], margin, chip_base, content_w,
                     theme, color=theme["ink2"])

    # —— 底条（15%）：技术栈 + 仓库地址
    footer_top = chips_top + chips_h
    out.append(Rect(margin, footer_top, content_w, 1, fill=theme["line"]))
    stack_base = block_baseline([params.COPY_FOOTER], "latin", type_["footer"],
                                footer_top, footer_top + footer_h, type_["footer"],
                                weight=400)
    out.append(T(margin, stack_base, params.COPY_FOOTER, type_["footer"],
                 theme["ink3"], font="latin", weight=400,
                 tracking=params.TRACKING["latin"]))
    repo_base = block_baseline([params.COPY_REPO], "latin", type_["footer"],
                               footer_top, footer_top + footer_h, type_["footer"],
                               weight=400)
    out.append(T(margin + content_w, repo_base, params.COPY_REPO, type_["footer"],
                 theme["ink3"], font="latin", weight=400,
                 tracking=params.TRACKING["latin"], anchor="end"))

    return out, (0, 0, w, h)


def _compare_panel(out, title, rows, x, y, w, h, theme, type_, filled):
    """差异对比带的一栏。空心方块 vs 实心方块：形状区分，不依赖颜色。"""
    out.append(Rect(x, y, w, h, rx=14, fill=theme["block"]))
    pad = 24
    head_size = type_["head"]
    row_size = type_["row"]
    head_font = pick_font(title)
    head_h = block_height([title], head_font, head_size, head_size, weight=600)
    row_h = block_height(["字"], "sans", row_size, row_size, weight=400)
    row_step = row_size * 1.55
    content_h = head_h + 16 + (len(rows) - 1) * row_step + row_h
    top = y + max(pad, (h - content_h) / 2.0)

    title_base = block_baseline([title], head_font, head_size, top,
                                top + head_h, head_size, weight=600)
    out.append(T(x + pad, title_base, title, head_size,
                 theme["brand"] if filled else theme["ink3"],
                 font=head_font, weight=600, tracking=params.TRACKING["han"]))

    rows_top = top + head_h + 16
    marker = 12
    for index, row in enumerate(rows):
        row_top = rows_top + index * row_step
        base = block_baseline([row], "sans", row_size, row_top,
                              row_top + row_h, row_size, weight=400)
        my = base - row_size * 0.82
        if filled:
            out.append(Rect(x + pad, my + (row_size - marker) / 2, marker,
                            marker, rx=3, fill=theme["brand"]))
        else:
            out.append(Rect(x + pad, my + (row_size - marker) / 2, marker,
                            marker, rx=3, fill=None, stroke=theme["ink3"],
                            stroke_width=2))
        out.append(T(x + pad + marker + 14, base, row, row_size, theme["ink2"],
                     font="sans", weight=400, tracking=params.TRACKING["han"]))


# ---------------------------------------------------------------------------
# 锁定组合 / 字标
# ---------------------------------------------------------------------------


def wordmark_scene(text, font, size, weight, tracking, color, pad=0.0):
    """返回一个单独的字标场景（viewBox 紧贴墨迹）。

    ``Text.y`` 即排版基线。``ink_y0`` 是基线以上（字面顶端）的正距离，
    ``ink_y1`` 是基线以下（字面底端）的负距离，故：
    - 墨迹高度 = ink_y0 - ink_y1
    - 让墨迹顶端落在 y = pad，基线须置于 pad + ink_y0
    """
    run = fonts.text_to_path(text, font, size, 0, 0, weight=weight, tracking=tracking)
    x0, y0, x1, y1 = run.ink_x0, run.ink_y0, run.ink_x1, run.ink_y1
    w = x1 - x0
    h = y0 - y1
    elements = [Text(x=pad - x0, y=pad + y0, text=text, size=size, font=font,
                     weight=weight, fill=color, tracking=tracking)]
    return elements, (0, 0, w + 2 * pad, h + 2 * pad)


def lockup_horizontal(theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    mark_size = 260
    gap = 60
    cn_size = 92
    latin_size = 30

    cn_run = fonts.text_to_path(params.COPY_CN_BRAND, "serif", cn_size, 0, 0,
                                weight=600, tracking=params.TRACKING["han"])
    latin_run = fonts.text_to_path(params.COPY_LATIN_BRAND, "latin", latin_size, 0, 0,
                                   weight=600, tracking=params.TRACKING["latin"])
    text_w = max(cn_run.advance, latin_run.advance)
    total_w = mark_size + gap + text_w

    out: list = []
    out += mark_elements(0, 0, mark_size, theme)

    tx = mark_size + gap
    cn_base = fonts.visual_center_baseline(params.COPY_CN_BRAND, "serif", cn_size,
                                           mark_size / 2 - 20, 600,
                                           params.TRACKING["han"])
    out.append(T(tx, cn_base, params.COPY_CN_BRAND, cn_size, theme["ink1"],
                 font="serif", weight=600, tracking=params.TRACKING["han"]))
    latin_base = fonts.visual_center_baseline(params.COPY_LATIN_BRAND, "latin",
                                               latin_size, mark_size / 2 + 48, 600,
                                               params.TRACKING["latin"])
    out.append(T(tx, latin_base, params.COPY_LATIN_BRAND, latin_size, theme["ink3"],
                 font="latin", weight=600, tracking=params.TRACKING["latin"]))
    return out, (0, 0, total_w, mark_size)


def lockup_vertical(theme: dict) -> tuple[list, tuple[float, float, float, float]]:
    mark_size = 300
    gap = 44
    cn_size = 88
    latin_size = 28
    latin_gap = 20

    cn_run = fonts.text_to_path(params.COPY_CN_BRAND, "serif", cn_size, 0, 0,
                                weight=600, tracking=params.TRACKING["han"])
    latin_run = fonts.text_to_path(params.COPY_LATIN_BRAND, "latin", latin_size, 0, 0,
                                   weight=600, tracking=params.TRACKING["latin"])
    text_w = max(cn_run.advance, latin_run.advance)
    total_w = max(mark_size, text_w)

    cn_base = mark_size + gap + cn_run.ink_y0
    latin_base = cn_base + cn_run.ink_y1 + latin_gap + latin_run.ink_y0
    # 画布高度须覆盖拉丁字标的墨迹底端（基线 + ink_y1），并留 1px 收口容差，
    # 否则字形下缘会溢出 viewBox。
    total_h = latin_base + latin_run.ink_y1 + 1

    out: list = []
    out += mark_elements((total_w - mark_size) / 2, 0, mark_size, theme)
    out.append(Text(x=(total_w - cn_run.advance) / 2, y=cn_base,
                    text=params.COPY_CN_BRAND, size=cn_size, font="serif",
                    weight=600, fill=theme["ink1"],
                    tracking=params.TRACKING["han"]))
    out.append(Text(x=(total_w - latin_run.advance) / 2, y=latin_base,
                    text=params.COPY_LATIN_BRAND, size=latin_size, font="latin",
                    weight=600, fill=theme["ink3"],
                    tracking=params.TRACKING["latin"]))
    return out, (0, 0, total_w, total_h)


# ---------------------------------------------------------------------------
# 安卓自适应图标（A 案：墨绿底 + 宣纸反白剪影）
# ---------------------------------------------------------------------------


def _android_mark(scale: float) -> tuple[float, float, float]:
    """返回 (ox, oy, master_size)：主标画布 288×288 居中于 432×432。"""
    canvas = params.ANDROID["canvas"]
    master_size = params.MASTER * scale
    return (canvas - master_size) / 2, (canvas - master_size) / 2, master_size


def android_foreground() -> tuple[list, tuple[float, float, float, float]]:
    """前景层：432×432 透明底，宣纸纯单色反白剪影（不含朱砂印点）。"""
    canvas = params.ANDROID["canvas"]
    scale = params.ANDROID["seal_outer"] / params.SEAL_RECT["w"]
    ox, oy, master_size = _android_mark(scale)
    theme = {"brand": params.LIGHT["paper-0"], "cinnabar": params.LIGHT["paper-0"]}
    out = mark_elements(ox, oy, master_size, theme, inset_frame=True, with_dot=False)
    return out, (0, 0, canvas, canvas)


def android_background() -> tuple[list, tuple[float, float, float, float]]:
    """背景层：432×432 墨绿纯色平铺。"""
    canvas = params.ANDROID["canvas"]
    out = [Rect(0, 0, canvas, canvas, fill=params.LIGHT["brand-ink"])]
    return out, (0, 0, canvas, canvas)


def android_monochrome() -> tuple[list, tuple[float, float, float, float]]:
    """monochrome 层：432×432 纯 alpha（RGB 恒为 0），与前景层同几何。"""
    canvas = params.ANDROID["canvas"]
    scale = params.ANDROID["seal_outer"] / params.SEAL_RECT["w"]
    ox, oy, master_size = _android_mark(scale)
    theme = {"brand": "#000000", "cinnabar": "#000000"}
    out = mark_elements(ox, oy, master_size, theme, inset_frame=True, with_dot=False)
    return out, (0, 0, canvas, canvas)
