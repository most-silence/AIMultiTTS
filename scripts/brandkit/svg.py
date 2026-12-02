"""极简 SVG 场景图与序列化。

约束（硬性）：

- 根元素**必须**带 ``viewBox``；尺寸类资产（横幅 / 海报 / OG）**同时**带
  ``width`` + ``height`` 内在尺寸，图标 / 符号类只写 ``viewBox``（响应式必需）
- 禁止 ``<image>`` / ``<foreignObject>`` / 外部 CSS / ``@font-face`` / 外部 URL
- 禁止任何渐变
- 交付版（``*.svg``）文字全部转曲为 ``<path>``；可编辑源（``*.text.svg``）保留 ``<text>``
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

from . import fonts, params

Point = tuple[float, float]


def _attrs(pairs: Iterable[tuple[str, object]]) -> str:
    out = []
    for key, value in pairs:
        if value is None or value == "":
            continue
        out.append(f'{key}="{value}"')
    return (" " + " ".join(out)) if out else ""


def _paint(fill: str | None, stroke: str | None, stroke_width: float) -> str:
    return _attrs([
        ("fill", fill if fill is not None else "none"),
        ("stroke", stroke if stroke is not None else None),
        ("stroke-width", fonts.fmt_num(stroke_width) if stroke else None),
    ])


# ---------------------------------------------------------------------------
# 元素
# ---------------------------------------------------------------------------


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
    rx: float = 0
    fill: str | None = None
    stroke: str | None = None
    stroke_width: float = 0
    opacity: float | None = None

    def outline(self) -> str:
        rx = f' rx="{fonts.fmt_num(self.rx)}"' if self.rx else ""
        return (f"<rect x=\"{fonts.fmt_num(self.x)}\" y=\"{fonts.fmt_num(self.y)}\""
                f" width=\"{fonts.fmt_num(self.w)}\" height=\"{fonts.fmt_num(self.h)}\""
                f"{rx}{_paint(self.fill, self.stroke, self.stroke_width)}"
                f"{_attrs([('opacity', self.opacity)]) if self.opacity else ''}/>")

    def editable(self) -> str:
        return self.outline()


@dataclass
class Circle:
    cx: float
    cy: float
    r: float
    fill: str | None = None
    stroke: str | None = None
    stroke_width: float = 0
    opacity: float | None = None

    def outline(self) -> str:
        return (f"<circle cx=\"{fonts.fmt_num(self.cx)}\" cy=\"{fonts.fmt_num(self.cy)}\""
                f" r=\"{fonts.fmt_num(self.r)}\"{_paint(self.fill, self.stroke, self.stroke_width)}"
                f"{_attrs([('opacity', self.opacity)]) if self.opacity else ''}/>")

    def editable(self) -> str:
        return self.outline()


@dataclass
class Polyline:
    points: Sequence[Point]
    fill: str | None = "none"
    stroke: str | None = None
    stroke_width: float = 0
    cap: str = "round"
    join: str = "round"
    opacity: float | None = None

    def outline(self) -> str:
        pts = " ".join(f"{fonts.fmt_num(x)},{fonts.fmt_num(y)}" for x, y in self.points)
        return (f"<polyline points=\"{pts}\""
                f"{_paint(self.fill, self.stroke, self.stroke_width)}"
                f"{_attrs([('stroke-linecap', self.cap), ('stroke-linejoin', self.join)])}"
                f"{_attrs([('opacity', self.opacity)]) if self.opacity else ''}/>")

    def editable(self) -> str:
        return self.outline()


@dataclass
class Path:
    d: str
    fill: str | None = "none"
    stroke: str | None = None
    stroke_width: float = 0
    cap: str = "round"
    join: str = "round"
    opacity: float | None = None

    def outline(self) -> str:
        return (f"<path d=\"{self.d}\"{_paint(self.fill, self.stroke, self.stroke_width)}"
                f"{_attrs([('stroke-linecap', self.cap), ('stroke-linejoin', self.join)])}"
                f"{_attrs([('opacity', self.opacity)]) if self.opacity else ''}/>")

    def editable(self) -> str:
        return self.outline()


@dataclass
class Text:
    """文本元素。交付版转曲为 path；可编辑版保留 ``<text>``。

    ``mixed=True`` 时按「中西配平」口径处理：拉丁片段字号 = 中文字号 × 1.05，
    与中文基线严格对齐。
    """

    x: float
    y: float
    text: str
    size: float
    font: str = "sans"
    weight: int = 400
    fill: str = "#000000"
    anchor: str = "start"
    tracking: float = 0.0
    opacity: float | None = None
    mixed: bool = False

    def outline(self) -> str:
        if self.mixed:
            run = fonts.text_to_path_mixed(
                self.text, self.font, self.size, self.x, self.y,
                anchor=self.anchor, weight=self.weight, tracking=self.tracking,
            )
        else:
            run = fonts.text_to_path(
                self.text, self.font, self.size, self.x, self.y,
                anchor=self.anchor, weight=self.weight, tracking=self.tracking,
            )
        if not run.d:
            return ""
        return Path(d=run.d, fill=self.fill, opacity=self.opacity).outline()

    def editable(self) -> str:
        spec = params.FONTS[self.font]
        # 浏览器把 letter-spacing 也算进 advance 末尾，转曲版不计，
        # 这里做一次反向补偿，保证两版视觉位置一致。
        spacing = self.tracking * self.size
        correction = 0.0 if self.anchor == "start" else spacing
        return (f"<text x=\"{fonts.fmt_num(self.x + correction)}\""
                f" y=\"{fonts.fmt_num(self.y)}\""
                f" font-family=\"{spec['stack']}\""
                f" font-size=\"{fonts.fmt_num(self.size)}\""
                f" font-weight=\"{self.weight}\""
                f"{_attrs([('letter-spacing', fonts.fmt_num(self.tracking * self.size) if self.tracking else None)])}"
                f" text-anchor=\"{self.anchor}\""
                f" fill=\"{self.fill}\""
                f"{_attrs([('opacity', self.opacity)]) if self.opacity else ''}"
                f">{_escape(self.text)}</text>")


@dataclass
class Raw:
    """原样输出的 XML 片段（如 <defs>、<mask>）。"""

    xml: str

    def outline(self) -> str:
        return self.xml

    def editable(self) -> str:
        return self.xml


@dataclass
class Defs:
    children: list = field(default_factory=list)

    def outline(self) -> str:
        body = "\n".join(c.outline() for c in self.children)
        return f"<defs>\n{body}\n</defs>" if body else ""

    def editable(self) -> str:
        return self.outline()


@dataclass
class Group:
    children: list = field(default_factory=list)

    def outline(self) -> str:
        body = "\n".join(c.outline() for c in self.children)
        return f"<g>\n{body}\n</g>" if body else ""

    def editable(self) -> str:
        body = "\n".join(c.editable() for c in self.children)
        return f"<g>\n{body}\n</g>" if body else ""


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ---------------------------------------------------------------------------
# 文档
# ---------------------------------------------------------------------------


def render(scene: Sequence, view_box: tuple[float, float, float, float],
           outlined: bool = True, title: str | None = None,
           intrinsic: bool = False) -> str:
    """把场景序列渲染成完整 SVG 文档字符串。

    ``intrinsic=True`` 时额外写出 ``width`` / ``height`` 内在尺寸
    （固定尺寸物料：横幅 / 海报 / OG 图；图标与符号类保持只有 viewBox）。
    """
    body = "\n".join((c.outline() if outlined else c.editable()) for c in scene)
    w = fonts.fmt_num(view_box[2])
    h = fonts.fmt_num(view_box[3])
    dims = f' width="{w}" height="{h}"' if intrinsic else ""
    head = (f'<svg xmlns="http://www.w3.org/2000/svg"{dims} viewBox="0 0 {w} {h}"')
    if title:
        head += ' role="img"'
        head += f"><title>{_escape(title)}</title>"
    else:
        head += ">"
    return f"{head}\n{body}\n</svg>\n"


def write_svg(path, scene, view_box, outlined=True, title=None,
              intrinsic: bool = False) -> None:
    text = render(scene, view_box, outlined=outlined, title=title,
                  intrinsic=intrinsic)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
