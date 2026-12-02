#!/usr/bin/env python3
"""把 ``assets/brand/*.svg`` 导出成 PNG / ICO。

渲染管线（**本机实测可用**）：

1. 把 SVG 内联进一个最小 HTML（``svg { width:100%; height:100% }``）
2. 用本机 Chrome 的 headless 模式截图：
   ``chrome --headless=new --screenshot=out.png --window-size=W,H file://...``
3. 用 Pillow 后处理：去 ICC 元数据、压到 sRGB、压缩到 <100KB

依赖：``google-chrome`` / ``chrome`` / ``msedge``（任一即可）+ Pillow。
若本机没有可用浏览器，脚本会打印明确的依赖说明并以非零码退出，**不会生成占位文件**。

用法：

    python scripts/brand-export.py                # 导出全部
    python scripts/brand-export.py --only banners # 只导横幅
    python scripts/brand-export.py --list         # 列出导出目标
"""

from __future__ import annotations

import argparse
import html
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND = ROOT / "assets" / "brand"
PNG = BRAND / "png"

MAX_BYTES = 100 * 1024

#: 浏览器候选（按优先级）
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def find_browser() -> str | None:
    for path in BROWSERS:
        if os.path.exists(path):
            return path
    for name in ("chrome", "chromium", "chromium-browser", "google-chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


HTML_TEMPLATE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:transparent;}}
#stage{{width:{w}px;height:{h}px;overflow:hidden;}}
#stage svg{{display:block;width:{w}px;height:{h}px;}}
</style></head>
<body><div id="stage">{svg}</div></body></html>
"""


def render_svg(svg_path: pathlib.Path, out_png: pathlib.Path, width: int, height: int,
               browser: str, scale: int = 1) -> None:
    """用 headless 浏览器把 SVG 渲染成指定像素尺寸的 PNG。"""
    svg_text = svg_path.read_text(encoding="utf-8")
    # 去掉 <?xml ...?> 之类的声明（内联进 HTML 时无害，但保持干净）
    svg_text = svg_text.replace("<?xml version=\"1.0\" encoding=\"UTF-8\"?>", "")
    doc = HTML_TEMPLATE.format(w=width, h=height, svg=svg_text)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="brand-export-") as tmp:
        tmp_dir = pathlib.Path(tmp)
        page = tmp_dir / "page.html"
        page.write_text(doc, encoding="utf-8")
        shot = tmp_dir / "shot.png"
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            "--force-device-scale-factor=%d" % scale,
            "--window-size=%d,%d" % (width, height),
            "--screenshot=%s" % shot,
            page.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not shot.exists():
            raise RuntimeError(
                f"浏览器截图失败：{svg_path.name}\n"
                f"stdout: {result.stdout[-800:]}\nstderr: {result.stderr[-800:]}")
        shutil.copyfile(shot, out_png)


def postprocess(path: pathlib.Path) -> tuple[int, int, str]:
    """去元数据、压到 sRGB、压缩；返回 (宽, 高, 处理说明)。"""
    image = Image.open(path)
    has_alpha = image.mode in ("RGBA", "LA") or "transparency" in image.info
    image = image.convert("RGBA" if has_alpha else "RGB")
    notes: list[str] = []

    alpha = image.getchannel("A") if has_alpha else None
    if alpha is not None and alpha.getextrema() == (255, 255):
        image = image.convert("RGB")
        has_alpha = False
        notes.append("不透明")

    save_kwargs = {"optimize": True, "compress_level": 9}

    def save(img) -> int:
        buffer = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        buffer.close()
        img.save(buffer.name, format="PNG", **save_kwargs)
        clean = Image.open(buffer.name)
        clean.info.pop("icc_profile", None)      # 明确不带 ICC
        clean.save(path, format="PNG", **save_kwargs)
        os.unlink(buffer.name)
        return path.stat().st_size

    size = save(image)
    if size > MAX_BYTES:
        # 扁平色块多，8bit 调色板即可显著减小体积
        if has_alpha:
            image = image.quantize(colors=256, method=Image.FASTOCTREE)
        else:
            image = image.quantize(colors=256, method=Image.MEDIANCUT, dither=0)
        size = save(image)
        notes.append("已量化")
    return image.width, image.height, ("，".join(notes) if notes else "标准")


# ---------------------------------------------------------------------------
# 导出目标
# ---------------------------------------------------------------------------


def build_targets() -> dict[str, list[tuple[str, str, int, int, int]]]:
    """返回 {分组: [(输出文件名, 源 SVG, 宽, 高, 缩放倍数)]}。"""
    return {
        "banners": [
            ("banner-wide-light.png", "banner-wide-light.svg", 1200, 400, 1),
            ("banner-wide-dark.png", "banner-wide-dark.svg", 1200, 400, 1),
            ("banner-narrow-light.png", "banner-narrow-light.svg", 640, 480, 1),
            ("banner-narrow-dark.png", "banner-narrow-dark.svg", 640, 480, 1),
        ],
        "og": [
            ("og-image.png", "og-image.svg", 1200, 630, 1),
        ],
        "posters": [
            ("poster-landscape.png", "poster-landscape.svg", 1600, 900, 1),
            ("poster-portrait.png", "poster-portrait.svg", 1080, 1350, 1),
            ("poster-square.png", "poster-square.svg", 1200, 1200, 1),
        ],
        "symbol": [
            ("symbol-24.png", "symbol-simple.svg", 24, 24, 1),
            ("symbol-32.png", "symbol-simple.svg", 32, 32, 1),
            ("symbol-48.png", "symbol.svg", 48, 48, 1),
            ("symbol-64.png", "symbol.svg", 64, 64, 1),
            ("symbol-128.png", "symbol.svg", 128, 128, 1),
            ("symbol-256.png", "symbol.svg", 256, 256, 1),
            ("symbol-512.png", "symbol.svg", 512, 512, 1),
            ("symbol-simple-128.png", "symbol-simple.svg", 128, 128, 1),
            ("symbol-solid-512.png", "symbol-solid.svg", 512, 512, 1),
            ("symbol-mono-512.png", "symbol-mono.svg", 512, 512, 1),
        ],
        "favicon": [
            ("favicon-16.png", "favicon.svg", 16, 16, 1),
            ("favicon-32.png", "favicon.svg", 32, 32, 1),
            ("favicon-48.png", "favicon.svg", 48, 48, 1),
            ("apple-touch-icon.png", "favicon.svg", 180, 180, 1),
        ],
        "wordmark": [
            ("wordmark-latin.png", "wordmark-latin.svg", 420, 96, 1),
            ("wordmark-latin@2x.png", "wordmark-latin.svg", 420, 96, 2),
            ("wordmark-cn.png", "wordmark-cn.svg", 300, 96, 1),
            ("wordmark-cn@2x.png", "wordmark-cn.svg", 300, 96, 2),
        ],
        "lockup": [
            ("lockup-horizontal.png", "lockup-horizontal.svg", 620, 260, 1),
            ("lockup-horizontal@2x.png", "lockup-horizontal.svg", 620, 260, 2),
            ("lockup-vertical.png", "lockup-vertical.svg", 300, 460, 1),
            ("lockup-vertical@2x.png", "lockup-vertical.svg", 300, 460, 2),
        ],
        "android": [
            ("android-fg.png", "android/fg.svg", 432, 432, 1),
            ("android-bg.png", "android/bg.svg", 432, 432, 1),
            ("android-mono.png", "android/mono.svg", 432, 432, 1),
        ],
    }


def export_ico(browser: str) -> str:
    """生成 favicon.ico（16/32/48 三档）。"""
    icons = []
    for size in (16, 32, 48):
        tmp = PNG / f"_ico-{size}.png"
        render_svg(BRAND / "favicon.svg", tmp, size, size, browser)
        icons.append(Image.open(tmp).convert("RGBA"))
    ico = PNG / "favicon.ico"
    icons[0].save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    for size in (16, 32, 48):
        (PNG / f"_ico-{size}.png").unlink(missing_ok=True)
    return f"favicon.ico ({ico.stat().st_size} B)"


def main() -> int:
    parser = argparse.ArgumentParser(description="导出品牌 PNG 资产")
    parser.add_argument("--only", action="append", help="只导出指定分组")
    parser.add_argument("--list", action="store_true", help="列出导出目标")
    args = parser.parse_args()

    targets = build_targets()
    if args.list:
        for group, items in targets.items():
            print(f"[{group}]")
            for name, src, w, h, scale in items:
                print(f"  {name:<32} {src:<26} {w}x{h} @{scale}x")
        return 0

    browser = find_browser()
    if not browser:
        print("ERROR: 未找到可用的无头浏览器。\n"
              "  需要 Google Chrome / Chromium / Microsoft Edge 之一。\n"
              "  请安装后重试；本脚本不会生成占位文件。", file=sys.stderr)
        return 2
    print(f"渲染器: {browser}")

    groups = args.only or list(targets)
    PNG.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, str, str]] = []
    failures: list[str] = []

    for group in groups:
        for name, src, width, height, scale in targets[group]:
            source = BRAND / src
            if not source.exists():
                failures.append(f"{name}: 源文件缺失 {src}")
                continue
            out = PNG / name
            try:
                render_svg(source, out, width, height, browser, scale)
                w, h, note = postprocess(out)
                size = out.stat().st_size
                flag = "OK " if size <= MAX_BYTES else "OVER"
                results.append((name, f"{w}x{h}", f"{size} B ({note}) {flag}"))
                if size > MAX_BYTES:
                    failures.append(f"{name}: {size} B 超过 100KB 上限")
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{name}: {exc}")
                out.unlink(missing_ok=True)

    if "favicon" in groups:
        try:
            results.append(("favicon.ico", "16/32/48", export_ico(browser)))
        except Exception as exc:  # noqa: BLE001
            failures.append(f"favicon.ico: {exc}")

    print(f"\n{'文件':<32}{'尺寸':<12}{'体积':<28}")
    print("-" * 72)
    for name, size, note in results:
        print(f"{name:<32}{size:<12}{note:<28}")
    if failures:
        print("\n失败 / 超限：")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"\n全部成功：{len(results)} 个文件 → {PNG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
