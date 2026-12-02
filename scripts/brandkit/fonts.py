"""字体加载与「文字转曲」。

用 fontTools 把文本渲染成 SVG path（``d``），从而满足「SVG 内不出现 <text>、
不引用外部字体」的要求。

要点：

- 可变字体按 wght 实例化（Noto Sans/Serif SC VF 的默认 wght=100，必须显式指定）
- 字距（tracking）以 em 为单位，逐字形累加
- 中西混排：标题层拉丁字号 = 中文字号 × 1.05（中西配平口径），基线严格对齐
- 垂直定位用**实测墨迹包围盒**（BoundsPen），而非字体表格里的名义 ascent/descent，
  保证「视觉居中」而不是「基线居中」
"""

from __future__ import annotations

import functools
from dataclasses import dataclass

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from . import params


def fmt_num(value: float) -> str:
    """确定性数字格式化：最多 2 位小数，去掉多余的 0。"""
    value = round(value + 0.0, 2)
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


_ANCHOR_FACTOR = {"start": 0.0, "middle": -0.5, "end": -1.0}


@dataclass
class TextRun:
    """一次排版的结果。"""

    d: str                  # 转曲后的 path 数据
    advance: float          # 前进宽度（含字距）
    ink_x0: float           # 墨迹包围盒左沿（相对基线原点，已含对齐偏移）
    ink_y0: float           # 墨迹上沿（基线以上为正）
    ink_x1: float           # 墨迹右沿
    ink_y1: float           # 墨迹下沿（基线以下为负）
    text: str
    size: float
    font: str
    weight: int
    tracking: float
    origin_x: float         # 排版原点 x（对齐后）
    baseline_y: float       # 基线 y


@functools.lru_cache(maxsize=32)
def _load(font_key: str, weight: int) -> TTFont:
    spec = params.FONTS[font_key]
    if spec.get("variable"):
        # 注意：必须非 lazy 加载，可变字体实例化内部会 deepcopy 字体对象
        font = TTFont(spec["path"], lazy=False)
        font = instancer.instantiateVariableFont(
            font, {"wght": weight}, inplace=False, updateFontNames=False
        )
    else:
        # 静态字体：按字重取仓库内置文件，缺字重直接报错（不静默回退）
        paths = spec.get("paths") or {}
        path = paths.get(weight)
        if path is None:
            raise KeyError(f"{font_key} 缺少字重 {weight} 的字体文件")
        font = TTFont(path, lazy=False)
    return font


def _glyphs(font_key: str, weight: int):
    font = _load(font_key, weight)
    return font.getGlyphSet(), font.getBestCmap(), font["hmtx"]


def _upem(font_key: str, weight: int) -> float:
    return _load(font_key, weight)["head"].unitsPerEm


def _segment_kind(char: str) -> str:
    """CJK 与全角标点算 'cjk'，其余算 'latin'。"""
    code = ord(char)
    if (0x2E80 <= code <= 0x9FFF) or (0xF900 <= code <= 0xFAFF) \
            or (0xFF00 <= code <= 0xFF60) or (0x3000 <= code <= 0x303F):
        return "cjk"
    return "latin"


def segments(text: str) -> list[tuple[str, str]]:
    """把文本切成 (类型, 片段) 序列；空格跟随前一段，避免重复切分。"""
    out: list[tuple[str, str]] = []
    kind = ""
    buffer = ""
    for char in text:
        if char == " ":
            buffer += char
            continue
        current = _segment_kind(char)
        if current != kind and buffer.strip():
            out.append((kind, buffer))
            buffer = ""
        kind = current
        buffer += char
    if buffer:
        out.append((kind or "latin", buffer))
    return out


def _layout(text: str, font_key: str, size: float, weight: int, tracking: float,
            x: float, y: float) -> tuple[str, float, tuple[float, float, float, float]]:
    """排版一段同字号文本，返回 (path, advance, ink_bbox)。"""
    glyph_set, cmap, hmtx = _glyphs(font_key, weight)
    scale = size / _upem(font_key, weight)
    pen_x = 0.0
    parts: list[str] = []
    x0 = y0 = x1 = y1 = None
    for index, char in enumerate(text):
        name = cmap.get(ord(char))
        if name is None:
            pen_x += size * 0.5
            continue
        if name != ".notdef":
            path_pen = SVGPathPen(glyph_set, ntos=fmt_num)
            glyph_set[name].draw(
                TransformPen(path_pen, (scale, 0, 0, -scale, x + pen_x, y))
            )
            commands = path_pen.getCommands()
            if commands:
                parts.append(commands)
            bounds_pen = BoundsPen(glyph_set)
            glyph_set[name].draw(
                TransformPen(bounds_pen, (scale, 0, 0, -scale, x + pen_x, y))
            )
            if bounds_pen.bounds:
                bx0, by0, bx1, by1 = bounds_pen.bounds
                x0 = bx0 if x0 is None else min(x0, bx0)
                # 变换后 y 轴翻转：SVG 空间 yMin = 字体空间 yMax（字面顶端）
                # iy0 = 基线以上距离（正），iy1 = 基线以下距离（负）
                y0 = -by0 if y0 is None else max(y0, -by0)
                y1 = -by1 if y1 is None else min(y1, -by1)
                x1 = bx1 if x1 is None else max(x1, bx1)
        pen_x += hmtx[name][0] * scale
        if index != len(text) - 1:
            pen_x += tracking * size
    if x0 is None:
        x0 = y0 = x1 = y1 = 0.0
    return " ".join(parts), pen_x, (x0, y0, x1, y1)


def measure(text: str, font_key: str, size: float, weight: int = 400,
            tracking: float = 0.0) -> tuple[float, float, float, float, float]:
    """测量一段文本，返回 (advance, ink_x0, ink_y0, ink_x1, ink_y1)。"""
    _, advance, (x0, y0, x1, y1) = _layout(text, font_key, size, weight, tracking, 0.0, 0.0)
    return advance, x0, y0, x1, y1


def text_to_path(text: str, font_key: str, size: float, x: float, y: float,
                 anchor: str = "start", weight: int = 400,
                 tracking: float = 0.0) -> TextRun:
    """把一段文本转成 SVG path（单字号）。

    ``x``/``y`` 为排版原点：``y`` 是基线；``x`` 依 ``anchor``
    （``start`` / ``middle`` / ``end``）对齐。
    """
    _, advance, (x0, y0, x1, y1) = _layout(text, font_key, size, weight, tracking, 0.0, 0.0)
    factor = _ANCHOR_FACTOR[anchor]
    origin_x = x + factor * advance
    d, _, _ = _layout(text, font_key, size, weight, tracking, origin_x, y)
    return TextRun(
        d=d, advance=advance,
        ink_x0=x0 + factor * advance, ink_y0=y0,
        ink_x1=x1 + factor * advance, ink_y1=y1,
        text=text, size=size, font=font_key, weight=weight, tracking=tracking,
        origin_x=origin_x, baseline_y=y,
    )


def text_to_path_mixed(text: str, font_key: str, size: float, x: float, y: float,
                       anchor: str = "start", weight: int = 400,
                       tracking: float = 0.0,
                       latin_scale: float = params.LATIN_TITLE_SCALE) -> TextRun:
    """中西混排转曲：拉丁片段按 ``latin_scale`` 放大，基线与中文严格对齐。

    标题层用 1.05（中西配平口径），正文层用 1.00。
    """
    parts = segments(text)
    sizes = [size * (latin_scale if kind == "latin" else 1.0) for kind, _ in parts]
    total = 0.0
    metrics = []
    for (kind, chunk), chunk_size in zip(parts, sizes):
        _, advance, box = _layout(chunk, font_key, chunk_size, weight, tracking, 0.0, 0.0)
        metrics.append((chunk, chunk_size, advance, box))
        total += advance
    factor = _ANCHOR_FACTOR[anchor]
    origin_x = x + factor * total

    cursor = origin_x
    d_parts: list[str] = []
    x0 = y0 = x1 = y1 = None
    for (kind, chunk), chunk_size, advance, box in zip(parts, sizes, [m[2] for m in metrics],
                                                       [m[3] for m in metrics]):
        d, _, b = _layout(chunk, font_key, chunk_size, weight, tracking, cursor, y)
        if d:
            d_parts.append(d)
        bx0, by0, bx1, by1 = b
        if bx1 > bx0 or by1 > by0:
            # _layout 已返回「基线以上为正 / 基线以下为负」的口径
            x0 = bx0 if x0 is None else min(x0, bx0)
            y0 = by0 if y0 is None else max(y0, by0)
            y1 = by1 if y1 is None else min(y1, by1)
            x1 = bx1 if x1 is None else max(x1, bx1)
        cursor += advance
    if x0 is None:
        x0 = y0 = x1 = y1 = 0.0
    return TextRun(
        d=" ".join(d_parts), advance=total,
        ink_x0=x0 + factor * total, ink_y0=y0,
        ink_x1=x1 + factor * total, ink_y1=y1,
        text=text, size=size, font=font_key, weight=weight, tracking=tracking,
        origin_x=origin_x, baseline_y=y,
    )


def visual_center_baseline(text: str, font_key: str, size: float, center_y: float,
                            weight: int = 400, tracking: float = 0.0) -> float:
    """给定墨迹**视觉中心** y，返回应使用的基线 y。

    墨迹上沿 = baseline − iy0（基线以上 iy0），下沿 = baseline − iy1（iy1 为负），
    故视觉中心 = baseline − (iy0 + iy1) / 2，解得 baseline = center_y + (iy0 + iy1) / 2。
    """
    _, _, iy0, _, iy1 = measure(text, font_key, size, weight, tracking)
    if iy0 == 0.0 and iy1 == 0.0:
        return center_y
    return center_y + (iy0 + iy1) / 2.0


def ink_width(text: str, font_key: str, size: float, weight: int = 400,
              tracking: float = 0.0) -> float:
    """墨迹实际宽度（不含左右边距），用于紧凑排版。"""
    _, ix0, _, ix1, _ = measure(text, font_key, size, weight, tracking)
    return ix1 - ix0
