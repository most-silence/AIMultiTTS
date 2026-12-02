#!/usr/bin/env python3
"""生成 AIMultiTTS 全部品牌资产（SVG + 设计令牌 + 规范 + 文字清单）。

用法：

    python scripts/brand-build.py                 # 生成全部
    python scripts/brand-build.py --only banner   # 只重建横幅
    python scripts/brand-build.py --list          # 列出可用的分组

所有几何、色值、文案都在 ``scripts/brandkit/params.py``，改参数重跑即可。
产物幂等：同样的参数一定得到同样的字节。
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from brandkit import assets, docs, params, svg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "brand"


def _emit(name: str, scene, view_box, editable: bool = False, title: str | None = None,
          intrinsic: bool = False):
    """写出一个 SVG（可选同时写出可编辑版 ``*.text.svg``）。

    ``intrinsic=True`` 时根元素带 width/height 内在尺寸（固定尺寸物料）。
    """
    out = OUT / name
    svg.write_svg(out, scene, view_box, outlined=True, title=title,
                  intrinsic=intrinsic)
    if editable:
        svg.write_svg(out.with_name(out.stem + ".text.svg"), scene, view_box,
                      outlined=False, intrinsic=intrinsic)
    return out


def build_symbols() -> dict[str, list]:
    light = assets.BRAND_THEME
    entries: dict[str, list] = {}

    # 主标（描边版双色）—— 与视觉规范锁定的几何逐字一致
    scene = assets.mark_elements(0, 0, params.MASTER, light)
    _emit("symbol.svg", scene, (0, 0, params.MASTER, params.MASTER),
          title="AIMultiTTS 图形标")

    # 24–47px 档：印面线框 + 2 段声线 + 朱砂印点
    scene = assets.mark_elements(0, 0, params.MASTER, light, simple=True)
    _emit("symbol-simple.svg", scene, (0, 0, params.MASTER, params.MASTER),
          title="AIMultiTTS 图形标（24–47px 档）")

    # 实心剪影版（墨绿 + 真实透明胶囊槽）
    _emit("symbol-solid.svg", assets.solid_mark_elements(params.LIGHT["brand-ink"]),
          (0, 0, params.MASTER, params.MASTER), title="AIMultiTTS 图形标（实心版）")

    # 单色剪影（纯 alpha）
    _emit("symbol-mono.svg", assets.solid_mark_elements("#000000"),
          (0, 0, params.MASTER, params.MASTER), title="AIMultiTTS 图形标（单色版）")

    # 16px 专用形态（品牌版：墨绿满幅方 + 宣纸横槽）
    _emit("symbol-16.svg", assets.favicon_elements(16, params.LIGHT["brand-ink"],
          params.LIGHT["paper-0"]), (0, 0, 16, 16), title="AIMultiTTS 图形标")

    # favicon：单色 + 真实透明孔（基础设施资产必须单色）
    for grid, name in ((16, "favicon.svg"), (16, "favicon-16.svg"),
                       (32, "favicon-32.svg"), (48, "favicon-48.svg")):
        scale = grid / 16.0
        slot = params.S16_SLOT
        scene = [
            svg.Defs([svg.Raw(
                f'<mask id="slot" maskUnits="userSpaceOnUse" x="0" y="0" '
                f'width="{grid}" height="{grid}">'
                f'<rect width="{grid}" height="{grid}" fill="#ffffff"/>'
                f'<rect x="{slot["x"] * scale}" y="{slot["y"] * scale}" '
                f'width="{slot["w"] * scale}" height="{slot["h"] * scale}" '
                f'rx="{slot["rx"] * scale}" fill="#000000"/>'
                f'</mask>'
            )]),
            svg.Raw(f'<rect width="{grid}" height="{grid}" '
                    f'fill="{params.LIGHT["brand-ink"]}" mask="url(#slot)"/>'),
        ]
        _emit(name, scene, (0, 0, grid, grid), title="AIMultiTTS")
    return entries


def build_wordmarks(theme: dict) -> dict[str, list]:
    entries: dict[str, list] = {}

    scene, box = assets.wordmark_scene(
        params.COPY_LATIN_BRAND, "latin", 96, 600, params.TRACKING["latin"],
        theme["ink1"], pad=6)
    _emit("wordmark-latin.svg", scene, box, editable=True)
    entries["wordmark-latin.svg"] = scene

    scene, box = assets.wordmark_scene(
        params.COPY_CN_BRAND, "serif", 96, 600, params.TRACKING["han"],
        theme["ink1"], pad=6)
    _emit("wordmark-cn.svg", scene, box, editable=True)
    entries["wordmark-cn.svg"] = scene
    return entries


def build_lockups(theme: dict) -> dict[str, list]:
    entries: dict[str, list] = {}
    for name, builder in (("lockup-horizontal.svg", assets.lockup_horizontal),
                          ("lockup-vertical.svg", assets.lockup_vertical)):
        scene, box = builder(theme)
        _emit(name, scene, box, editable=True)
        entries[name] = scene
    return entries


def build_banners() -> dict[str, list]:
    entries: dict[str, list] = {}
    for theme_name in ("light", "dark"):
        theme = assets.BANNER_THEMES[theme_name]
        scene, box = assets.banner_wide(theme)
        _emit(f"banner-wide-{theme_name}.svg", scene, box, editable=True,
              intrinsic=True)
        entries[f"banner-wide-{theme_name}.svg"] = scene

        scene, box = assets.banner_narrow(theme)
        _emit(f"banner-narrow-{theme_name}.svg", scene, box, editable=True,
              intrinsic=True)
        entries[f"banner-narrow-{theme_name}.svg"] = scene
    return entries


def build_posters(theme: dict) -> dict[str, list]:
    entries: dict[str, list] = {}
    for orientation in ("landscape", "portrait", "square"):
        scene, box = assets.poster(orientation, theme)
        name = f"poster-{orientation}.svg"
        _emit(name, scene, box, editable=True)
        entries[name] = scene
    return entries


def build_og(theme: dict) -> dict[str, list]:
    scene, box = assets.og_image(theme)
    _emit("og-image.svg", scene, box, editable=True)
    return {"og-image.svg": scene}


def build_android() -> dict[str, list]:
    entries: dict[str, list] = {}
    for name, builder in (("android/fg.svg", assets.android_foreground),
                          ("android/bg.svg", assets.android_background),
                          ("android/mono.svg", assets.android_monochrome)):
        scene, box = builder()
        _emit(name, scene, box)
        entries[name] = scene
    return entries


GROUPS = {
    "symbols": build_symbols,
    "wordmarks": lambda: build_wordmarks(assets.BRAND_THEME),
    "lockups": lambda: build_lockups(assets.BRAND_THEME),
    "banners": build_banners,
    "posters": lambda: build_posters(assets.POSTER_THEME),
    "og": lambda: build_og(assets.POSTER_THEME),
    "android": build_android,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 AIMultiTTS 品牌资产")
    parser.add_argument("--only", choices=sorted(GROUPS), action="append",
                        help="只生成指定分组（可重复）")
    parser.add_argument("--list", action="store_true", help="列出分组")
    args = parser.parse_args()

    if args.list:
        for name in sorted(GROUPS):
            print(name)
        return 0

    groups = args.only or sorted(GROUPS)
    entries: dict[str, list] = {}
    for name in groups:
        entries.update(GROUPS[name]())

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "brand-tokens.css").write_text(docs.tokens_css(), encoding="utf-8", newline="\n")
    (OUT / "brand-spec.md").write_text(docs.brand_spec_md(), encoding="utf-8", newline="\n")
    (OUT / "text-manifest.json").write_text(docs.text_manifest(entries), encoding="utf-8", newline="\n")

    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    print(f"生成完成：{len(files)} 个文件 → {OUT}")
    for path in files:
        print(f"  {path.relative_to(ROOT).as_posix():<44} {path.stat().st_size:>8} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
