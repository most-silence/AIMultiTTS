#!/usr/bin/env python3
"""品牌资产交付前自动验收（确定性断言，零目视）。

把 Phase 2 的 8 条硬约束、UX 侧的 5 项验收清单、team-lead 的安卓定案，
全部写成可执行的断言 —— 任何一条不满足即以非零码退出。

用法:
    python scripts/brand-check.py          # 全量验收
    python scripts/brand-check.py -v       # 附带逐项明细

覆盖:
    1. 资产清单：文件名 / 画布尺寸 / width+height+viewBox
    2. 版式：主副标题落在左 62% 区内、窄版无页脚、行距下限
    3. 安卓：A 案配对、432 画布、180 外沿、双口径半径、mono 纯 alpha、fg≡mono 几何
    4. 16px 门槛：笔画 ≥1.5px、间隙 ≥2px、细节 ≤1、禁描边渐变、favicon 自带不透明底
    5. 色彩：逐色对比度实测值
    6. 技术：无外链资源、交付版已转曲
    7. 字体：拉丁字标确为 IBM Plex Sans（仓库内置）
    8. 禁区：朱砂不得进入基础设施资产
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from brandkit import assets, fonts, params  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
BRAND = ROOT / "assets" / "brand"

VERBOSE = False
FAILURES: list[str] = []
PASSES: list[str] = []


# ---------------------------------------------------------------------------
# 断言工具
# ---------------------------------------------------------------------------


def ok(message: str) -> None:
    PASSES.append(message)
    if VERBOSE:
        print(f"  ✓ {message}")


def bad(message: str) -> None:
    FAILURES.append(message)
    print(f"  ✗ {message}")


def expect(condition: bool, message: str) -> bool:
    if condition:
        ok(message)
    else:
        bad(message)
    return condition


def section(title: str) -> None:
    print(f"\n{title}")


# ---------------------------------------------------------------------------
# 色彩工具（WCAG 2.1 相对亮度）
# ---------------------------------------------------------------------------


def luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
              for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def resolve(token: str, plate: str) -> str:
    if token == "@canvas":
        return params.GITHUB_CANVAS[plate]
    palette = params.LIGHT if plate == "light" else params.DARK
    return palette[token]


# ---------------------------------------------------------------------------
# 1. 资产清单
# ---------------------------------------------------------------------------

BANNERS = (
    ("banner-wide-light.svg", 1200, 400),
    ("banner-wide-dark.svg", 1200, 400),
    ("banner-narrow-light.svg", 640, 480),
    ("banner-narrow-dark.svg", 640, 480),
)


def root_attrs(path: pathlib.Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    head = re.search(r"<svg\b([^>]*)>", text)
    if not head:
        return {}
    return dict(re.findall(r'([\w:-]+)="([^"]*)"', head.group(1)))


def check_asset_list() -> None:
    section("1. 资产清单与画布")
    for name, width, height in BANNERS:
        path = BRAND / name
        if not expect(path.exists(), f"{name} 存在"):
            continue
        attrs = root_attrs(path)
        expect(attrs.get("viewBox") == f"0 0 {width} {height}",
               f"{name} viewBox = 0 0 {width} {height}")
        expect(attrs.get("width") == str(width) and attrs.get("height") == str(height),
               f"{name} 带内在尺寸 width={width} height={height}")

    for name in ("symbol.svg", "symbol-simple.svg", "symbol-solid.svg",
                 "symbol-mono.svg", "symbol-16.svg", "favicon.svg",
                 "favicon-16.svg", "favicon-32.svg", "favicon-48.svg",
                 "wordmark-cn.svg", "wordmark-latin.svg",
                 "lockup-horizontal.svg", "lockup-vertical.svg",
                 "og-image.svg", "poster-landscape.svg", "poster-portrait.svg",
                 "poster-square.svg", "android/fg.svg", "android/bg.svg",
                 "android/mono.svg"):
        expect((BRAND / name).exists(), f"{name} 存在")

    for name, width, height in BANNERS:
        path = BRAND / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        canvas = "#FFFFFF" if "light" in name else "#0D1117"
        expect(f'fill="{canvas}"' in text,
               f"{name} 最外层画布底色 = {canvas}")


# ---------------------------------------------------------------------------
# 2. 版式
# ---------------------------------------------------------------------------


def text_runs(scene) -> list:
    return [e for e in scene if hasattr(e, "text")]


def run_ink(run) -> tuple[float, float]:
    """返回该文本 run 的**绝对**墨迹左右沿（SVG 坐标系）。"""
    if run.mixed:
        measured = fonts.text_to_path_mixed(run.text, run.font, run.size, run.x,
                                            run.y, weight=run.weight,
                                            tracking=run.tracking)
    else:
        measured = fonts.text_to_path(run.text, run.font, run.size, run.x, run.y,
                                       weight=run.weight, tracking=run.tracking)
    return measured.ink_x0 + run.x, measured.ink_x1 + run.x


def check_banner_layout() -> None:
    section("2. 版式与 62% 文字区")

    for name, _w, _h in BANNERS:
        theme_name = "light" if "light" in name else "dark"
        theme = assets.BANNER_THEMES[theme_name]
        is_wide = "wide" in name
        scene, _ = (assets.banner_wide(theme) if is_wide
                    else assets.banner_narrow(theme))
        runs = text_runs(scene)

        cfg = params.BANNER_WIDE if is_wide else params.BANNER_NARROW
        mx = cfg["margin_x"]
        content_w = (1200 if is_wide else 640) - 2 * mx
        text_w = content_w * cfg["split"][0]
        limit = mx + text_w

        main_runs = [r for r in runs if r.text in params.COPY_MAIN]
        sub_runs = [r for r in runs if r.text in params.COPY_SUB]
        expect(len(main_runs) >= 1, f"{name} 含主标题")
        expect(len(sub_runs) >= 1, f"{name} 含副标题")

        for run in main_runs + sub_runs:
            x0, x1 = run_ink(run)
            expect(x0 >= mx - 0.5 and x1 <= limit + 0.5,
                   f"{name}「{run.text}」墨迹 {x0:.1f}–{x1:.1f} 落在左 62% 区 "
                   f"[{mx}, {limit:.1f}]")

        foot = [r for r in runs if r.text == params.COPY_FOOTER]
        if is_wide:
            expect(len(foot) == 1, f"{name} 含页脚技术栈一行")
        else:
            expect(len(foot) == 0, f"{name} 无页脚技术栈行")

        # 副标题行距 ≥1.5（正文硬性下限）
        if len(sub_runs) >= 2:
            baselines = sorted(r.y for r in sub_runs)
            gaps = [b - a for a, b in zip(baselines, baselines[1:])]
            for gap in gaps:
                expect(gap >= sub_runs[0].size * 1.5 - 0.5,
                       f"{name} 副标题行距 {gap:.1f}px ≥ 1.5×{sub_runs[0].size}px")

        # 主标题行距 1.15–1.30（标题档）
        if len(main_runs) >= 2:
            baselines = sorted(r.y for r in main_runs)
            gaps = [b - a for a, b in zip(baselines, baselines[1:])]
            for gap in gaps:
                ratio = gap / main_runs[0].size
                expect(1.15 - 0.01 <= ratio <= 1.30 + 0.01,
                       f"{name} 主标题行距 {ratio:.3f} ∈ [1.15, 1.30]")

        # 全部文字落在画布内
        for run in runs:
            x0, x1 = run_ink(run)
            expect(x0 >= -0.5 and x1 <= (1200 if is_wide else 640) + 0.5,
                   f"{name}「{run.text}」横向不越出画布")

        # **列边界**：除满幅底色外，任何元素都不得跨越 62% / 38% 分界线
        graphic_x = mx + text_w
        graphic_right = mx + content_w
        for element in scene:
            span = _element_span(element)
            if span is None:
                continue
            x0, x1 = span
            if x0 <= 0.5 and x1 >= (1200 if is_wide else 640) - 0.5:
                continue  # 满幅底色
            in_left = x0 >= mx - 0.5 and x1 <= graphic_x + 0.5
            in_right = x0 >= graphic_x - 0.5 and x1 <= graphic_right + 0.5
            expect(in_left or in_right,
                   f"{name} 元素 x[{x0:.1f},{x1:.1f}] 未跨越列边界 "
                   f"[{mx},{graphic_x:.1f}] / [{graphic_x:.1f},{graphic_right:.1f}]")


def _element_span(element) -> tuple[float, float] | None:
    """返回元素在 x 方向的墨迹区间。"""
    if hasattr(element, "text"):
        return run_ink(element)
    if hasattr(element, "x") and hasattr(element, "w"):
        return element.x, element.x + element.w
    if hasattr(element, "points"):
        xs = [p[0] for p in element.points]
        return min(xs), max(xs)
    return None


# ---------------------------------------------------------------------------
# 3. 安卓自适应图标
# ---------------------------------------------------------------------------


def strip_colors(svg: str) -> str:
    return re.sub(r'(fill|stroke)="#[0-9A-Fa-f]{6}"', r'\1="#X"', svg)


def check_android() -> None:
    section("3. 安卓自适应图标（A 案）")
    canvas = params.ANDROID["canvas"]
    fg_path = BRAND / "android/fg.svg"
    bg_path = BRAND / "android/bg.svg"
    mono_path = BRAND / "android/mono.svg"
    if not (fg_path.exists() and bg_path.exists() and mono_path.exists()):
        bad("安卓三层文件缺失")
        return

    fg = fg_path.read_text(encoding="utf-8")
    bg = bg_path.read_text(encoding="utf-8")
    mono = mono_path.read_text(encoding="utf-8")

    for name, text in (("fg", fg), ("bg", bg), ("mono", mono)):
        expect(f'viewBox="0 0 {canvas} {canvas}"' in text,
               f"android/{name}.svg 画布 {canvas}×{canvas}")

    # A 案：墨绿底 + 宣纸前景，不含朱砂
    expect(f'fill="{params.LIGHT["brand-ink"]}"' in bg,
           f"android/bg.svg = 墨绿 {params.LIGHT['brand-ink']} 满幅纯色")
    expect(f'width="{canvas}" height="{canvas}"' in bg.replace('x="0" y="0" ', ""),
           "android/bg.svg 满幅覆盖画布")
    expect(params.LIGHT["brand-cinnabar"] not in fg,
           "android/fg.svg 不含朱砂印点")
    expect(params.LIGHT["paper-0"] in fg,
           f"android/fg.svg = 宣纸 {params.LIGHT['paper-0']} 纯单色反白剪影")

    # mono 纯 alpha：所有非透明像素 RGB 恒为 0
    strokes = re.findall(r'stroke="(#[0-9A-Fa-f]{3,8})"', mono)
    expect(bool(strokes) and all(s.lower() == "#000000" for s in strokes),
           "android/mono.svg 所有描边 RGB 恒为 0（纯 alpha）")

    # fg 与 mono 几何完全一致（仅填充不同）
    expect(strip_colors(fg) == strip_colors(mono),
           "android/fg.svg 与 android/mono.svg 几何完全一致（仅填充色不同）")

    # 印面外沿 180×180、圆角 36px
    rects = re.findall(r'<rect[^>]*\sx="([\d.]+)"[^>]*\sy="([\d.]+)"[^>]*'
                       r'\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"[^>]*'
                       r'\srx="([\d.]+)"', fg)
    expect(bool(rects), "android/fg.svg 含印面圆角矩形")
    if rects:
        x, y, w, h, rx = (float(v) for v in rects[0])
        stroke = float(re.search(r'stroke-width="([\d.]+)"', fg).group(1))
        outer = w + stroke
        expect(abs(outer - params.ANDROID["seal_outer"]) < 0.01,
               f"印面外沿 {outer:.2f}px = {params.ANDROID['seal_outer']}px")
        expect(abs((rx + stroke / 2) - params.ANDROID["seal_radius"]) < 0.01,
               f"印面圆角 {rx + stroke / 2:.2f}px = {params.ANDROID['seal_radius']}px")

        # 双口径最远视觉半径
        side = outer
        radius = rx + stroke / 2
        real = (2 ** 0.5) * (side / 2 - radius) + radius
        bbox = side / (2 ** 0.5)
        limit_px = params.ANDROID["safe_radius_dp"] * 4  # 432 画布 = 108dp
        expect(real <= limit_px, f"真实几何半径 {real:.2f}px ≤ "
                                  f"{params.ANDROID['safe_radius_dp']}dp 安全圆")
        expect(bbox <= limit_px, f"bbox 保守半径 {bbox:.2f}px ≤ "
                                 f"{params.ANDROID['safe_radius_dp']}dp 安全圆")

    # 配对表：允许组合达标，禁止组合被列明
    for pairing in params.ANDROID_PAIRINGS:
        ratio = contrast(params.LIGHT[pairing["fg"]], params.LIGHT[pairing["bg"]])
        if pairing["allowed"]:
            expect(ratio >= 3.0,
                   f"安卓配对 {pairing['name']}：{pairing['fg']} on {pairing['bg']} "
                   f"= {ratio:.2f}:1 ≥ 3:1")
        else:
            expect(ratio < 3.0,
                   f"安卓禁配 {pairing['name']}：{pairing['fg']} on {pairing['bg']} "
                   f"= {ratio:.2f}:1 < 3:1（已列入封闭配对表）")


# ---------------------------------------------------------------------------
# 4. 16px / favicon 门槛
# ---------------------------------------------------------------------------


def check_icons_16() -> None:
    section("4. 16px 与 favicon 门槛")
    slot = params.S16_SLOT
    expect(slot["h"] >= 1.5, f"16px 槽高 {slot['h']}px ≥ 1.5px")
    expect(slot["x"] >= 2.0, f"16px 槽左净距 {slot['x']}px ≥ 2px")
    expect(16 - (slot["x"] + slot["w"]) >= 2.0,
           f"16px 槽右净距 {16 - (slot['x'] + slot['w']):.2f}px ≥ 2px")
    expect(slot["y"] >= 2.0, f"16px 槽上净距 {slot['y']}px ≥ 2px")
    expect(16 - (slot["y"] + slot["h"]) >= 2.0,
           f"16px 槽下净距 {16 - (slot['y'] + slot['h']):.2f}px ≥ 2px")

    for name in ("symbol-16.svg", "favicon.svg", "favicon-16.svg",
                 "favicon-32.svg", "favicon-48.svg"):
        path = BRAND / name
        if not path.exists():
            bad(f"{name} 缺失")
            continue
        text = path.read_text(encoding="utf-8")
        expect("stroke=" not in text, f"{name} 无描边")
        expect("Gradient" not in text, f"{name} 无渐变")
        expect(text.count("<rect") <= 3, f"{name} 元素数 ≤ 3（核心符号 1 + 细节 1）")

    favicon = (BRAND / "favicon.svg").read_text(encoding="utf-8")
    expect("<mask" in favicon, "favicon.svg 槽为真实透明孔（mask 挖孔）")
    expect('fill="#' + params.LIGHT["brand-ink"][1:] + '"' in favicon,
           "favicon.svg 自带不透明底（墨绿满幅）")


# ---------------------------------------------------------------------------
# 5. 色彩对比度
# ---------------------------------------------------------------------------


def check_contrast() -> None:
    section("5. 逐色对比度实测（WCAG 2.1）")
    print(f"  {'用途':<34}{'前景':<10}{'背景':<10}{'实测':>7}  门槛")
    for pair in params.CONTRAST_PAIRS:
        fg = resolve(pair["fg"], pair["plate"])
        bg = resolve(pair["bg"], pair["plate"])
        ratio = contrast(fg, bg)
        threshold = params.CONTRAST_MIN.get(pair["kind"])
        label = f"[{pair['plate']}] {pair['use']}"
        if threshold is None:
            print(f"  {label:<34}{fg:<10}{bg:<10}{ratio:>7.2f}  装饰（豁免）")
            continue
        print(f"  {label:<34}{fg:<10}{bg:<10}{ratio:>7.2f}  ≥ {threshold}")
        expect(ratio >= threshold,
               f"{label}：{fg} on {bg} = {ratio:.2f}:1 ≥ {threshold}:1")


# ---------------------------------------------------------------------------
# 6. 技术约束
# ---------------------------------------------------------------------------


def check_tech() -> None:
    section("6. 技术约束")
    files = sorted(p for p in BRAND.rglob("*.svg"))
    for path in files:
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(BRAND).as_posix()
        if name.endswith(".text.svg"):
            continue
        expect("<text" not in text, f"{name} 交付版文字已转曲")
    for path in files:
        if not path.name.endswith(".text.svg"):
            continue
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(BRAND).as_posix()
        expect("<text" in text, f"{name} 可编辑源保留 <text>")

    banned = ("<image", "<foreignObject", "@font-face", "linearGradient",
              "radialGradient", "<filter", "xlink:href")
    for path in files:
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(BRAND).as_posix()
        for token in banned:
            expect(token not in text, f"{name} 无 {token}")
        urls = [u for u in re.findall(r'https?://[^"\')\s]+', text)
                if not u.startswith("http://www.w3.org/2000/svg")]
        expect(not urls, f"{name} 无外部资源引用")


# ---------------------------------------------------------------------------
# 7. 字体
# ---------------------------------------------------------------------------


def check_fonts() -> None:
    section("7. 字体与授权")
    for weight in (400, 500, 600):
        path = params.FONT_DIR / f"IBMPlexSans-{weight}.ttf"
        expect(path.exists(), f"仓库内置 IBMPlexSans-{weight}.ttf 存在")
    expect((params.FONT_DIR / "IBMPlexSans-OFL.txt").exists(),
           "IBM Plex Sans OFL 1.1 授权文本随仓库分发")

    latin = (BRAND / "wordmark-latin.text.svg").read_text(encoding="utf-8")
    expect("IBM Plex Sans" in latin, "拉丁字标字体族 = IBM Plex Sans")

    from fontTools.ttLib import TTFont
    font = TTFont(params.FONT_DIR / "IBMPlexSans-400.ttf", lazy=True)
    name = font["name"]
    family = str(name.getDebugName(1))
    upem = font["head"].unitsPerEm
    os2 = font["OS/2"]
    cap = os2.sCapHeight / upem if os2.sCapHeight else 0.0
    xh = os2.sxHeight / upem if os2.sxHeight else 0.0
    expect(family == "IBM Plex Sans", f"字体内建名 = {family}（而非回退字体）")
    expect(upem == 1000, f"upem = {upem}")
    expect(abs(cap - 0.698) < 0.01, f"cap-height = {cap:.3f}em（设计口径 0.698em）")
    expect(abs(xh - 0.516) < 0.01, f"x-height = {xh:.3f}em（设计口径 0.516em）")
    print(f"    （字体名 {family} / upem {upem} / cap-height {cap:.3f}em / x-height {xh:.3f}em）")
    font.close()

    serif = params.FONTS["serif"]["stack"]
    sans = params.FONTS["sans"]["stack"]
    expect("Songti SC" in serif and "SimSun" in serif, "衬线回退栈含宋体")
    expect("PingFang SC" in sans and "Microsoft YaHei" in sans, "黑体回退栈含苹方 / 雅黑")


# ---------------------------------------------------------------------------
# 8. 禁区
# ---------------------------------------------------------------------------


def check_forbidden() -> None:
    section("8. 视觉禁区")
    cinnabar = params.LIGHT["brand-cinnabar"]
    mono_only = params.MONOCHROME_ONLY
    for pattern in mono_only:
        for path in sorted(BRAND.rglob(f"*{pattern}*")):
            if path.suffix != ".svg":
                continue
            text = path.read_text(encoding="utf-8")
            name = path.relative_to(BRAND).as_posix()
            expect(cinnabar not in text, f"{name} 不含朱砂（基础设施资产必须单色）")
    for path in sorted(BRAND.rglob("*.svg")):
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(BRAND).as_posix()
        expect("Gradient" not in text and "<filter" not in text,
               f"{name} 无渐变 / 滤镜")


# ---------------------------------------------------------------------------


def main() -> int:
    global VERBOSE
    parser = argparse.ArgumentParser(description="AIMultiTTS 品牌资产验收")
    parser.add_argument("-v", "--verbose", action="store_true", help="逐项明细")
    VERBOSE = parser.parse_args().verbose

    check_asset_list()
    check_banner_layout()
    check_android()
    check_icons_16()
    check_contrast()
    check_tech()
    check_fonts()
    check_forbidden()

    print("\n" + "=" * 68)
    if FAILURES:
        print(f"验收未通过：{len(PASSES)} 项通过，{len(FAILURES)} 项失败")
        for item in FAILURES:
            print(f"  ✗ {item}")
        return 1
    print(f"验收通过：{len(PASSES)} 项断言全部满足")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
