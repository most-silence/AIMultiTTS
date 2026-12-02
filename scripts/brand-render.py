"""把 assets/brand 下的 SVG 渲染为 PNG（Playwright 精确栅格化）。

用法:
    python scripts/brand-render.py                # 渲染全部登记项
    python scripts/brand-render.py --only banner-wide-light

依赖: playwright + chromium (python -m playwright install chromium)
输出: assets/brand/png/<name>.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "assets" / "brand"
OUT = BRAND / "png"

# name -> (svg 文件名, 输出像素宽, 输出像素高)
TARGETS: dict[str, tuple[str, int, int]] = {
    "banner-wide-light": ("banner-wide-light.svg", 1200, 400),
    "banner-wide-dark": ("banner-wide-dark.svg", 1200, 400),
    "banner-narrow-light": ("banner-narrow-light.svg", 640, 480),
    "banner-narrow-dark": ("banner-narrow-dark.svg", 640, 480),
    "og-image": ("og-image.svg", 1200, 630),
    "poster-landscape": ("poster-landscape.svg", 1600, 900),
    "poster-portrait": ("poster-portrait.svg", 1080, 1350),
    "poster-square": ("poster-square.svg", 1200, 1200),
    "icon-24": ("symbol.svg", 24, 24),
    "icon-48": ("symbol.svg", 48, 48),
    "icon-128": ("symbol.svg", 128, 128),
    "icon-256": ("symbol.svg", 256, 256),
    "icon-512": ("symbol.svg", 512, 512),
    "icon-1024": ("symbol.svg", 1024, 1024),
    "favicon-16": ("favicon.svg", 16, 16),
    "favicon-32": ("favicon.svg", 32, 32),
    "favicon-48": ("favicon.svg", 48, 48),
    "apple-touch-180": ("symbol.svg", 180, 180),
    "android-foreground-432": ("android/fg.svg", 432, 432),
    "android-background-432": ("android/bg.svg", 432, 432),
    "android-monochrome-432": ("android/mono.svg", 432, 432),
    "play-store-512": ("symbol.svg", 512, 512),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只渲染指定名称")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("缺少 playwright：pip install playwright && python -m playwright install chromium")
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    targets = TARGETS.items()
    if args.only:
        if args.only not in TARGETS:
            print(f"未知目标: {args.only}")
            return 2
        targets = [(args.only, TARGETS[args.only])]

    results: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, (svg_name, w, h) in targets:
            svg_path = BRAND / svg_name
            if not svg_path.exists():
                results.append({"name": name, "status": "missing-svg", "path": str(svg_path)})
                continue
            svg_text = svg_path.read_text(encoding="utf-8")
            html = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'>"
                "<style>html,body{margin:0;padding:0;background:transparent}"
                f"img{{display:block;width:{w}px;height:{h}px}}</style></head>"
                f"<body><img src='data:image/svg+xml;base64,"
                f"{__import__('base64').b64encode(svg_text.encode('utf-8')).decode()}'></body></html>"
            )
            page = browser.new_page(viewport={"width": w, "height": h},
                                    device_scale_factor=1)
            page.set_content(html, wait_until="load")
            out_path = OUT / f"{name}.png"
            page.screenshot(path=str(out_path), omit_background=True)
            page.close()
            size = out_path.stat().st_size
            results.append({"name": name, "status": "ok", "path": str(out_path),
                            "size": w, "height": h, "bytes": size})
        browser.close()

    print(json.dumps(results, ensure_ascii=False, indent=2))
    ok = sum(1 for r in results if r["status"] == "ok")
    print(f"\n渲染完成: {ok}/{len(results)}", file=sys.stderr)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
