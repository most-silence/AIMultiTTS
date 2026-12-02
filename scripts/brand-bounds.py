"""品牌 SVG 几何越界检查：解析每个 path/polyline/rect 的包围盒，断言不越出 viewBox。

独立于品牌生成脚本，用于交付前兜底校验。
用法: python scripts/brand-bounds.py [目录]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "assets" / "brand"
TOL = 0.5

NUM = r"-?\d+\.?\d*"
CMD = re.compile(rf"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")
NUM_RE = re.compile(NUM)


def _tokens(d: str) -> list[tuple[str, list[float]]]:
    out = []
    for m in CMD.finditer(d):
        cmd = m.group(1)
        nums = [float(x) for x in NUM_RE.findall(m.group(2))]
        out.append((cmd, nums))
    return out


def path_bbox(d: str) -> tuple[float, float, float, float] | None:
    """按简单实现计算 path 包围盒：支持 M/L/H/V/C/Q/Z（相对指令按当前点累加）。"""
    xs: list[float] = []
    ys: list[float] = []
    cx = cy = 0.0
    sx = sy = 0.0
    for cmd, nums in _tokens(d):
        c = cmd
        rel = c.islower()
        c = c.upper()
        i = 0
        if c == "M":
            while i + 1 < len(nums):
                x, y = nums[i], nums[i + 1]
                if rel:
                    x, y = cx + x, cy + y
                cx, cy = x, y
                if not xs:
                    sx, sy = x, y
                xs.append(x)
                ys.append(y)
                i += 2
                if i == 2:
                    c = "L"
        elif c in ("L", "T"):
            while i + 1 < len(nums):
                x, y = nums[i], nums[i + 1]
                if rel:
                    x, y = cx + x, cy + y
                cx, cy = x, y
                xs.append(x)
                ys.append(y)
                i += 2
        elif c == "H":
            while i < len(nums):
                x = nums[i] + cx if rel else nums[i]
                cx = x
                xs.append(x)
                ys.append(cy)
                i += 1
        elif c == "V":
            while i < len(nums):
                y = nums[i] + cy if rel else nums[i]
                cy = y
                xs.append(cx)
                ys.append(y)
                i += 1
        elif c in ("C", "S", "Q"):
            step = 6 if c == "C" else 4
            while i + step - 1 < len(nums):
                chunk = nums[i : i + step]
                if rel:
                    chunk = [chunk[0] + cx, chunk[1] + cy] + [
                        chunk[j] + cx if j % 2 == 0 else chunk[j] + cy for j in range(2, step)
                    ]
                xs.extend(chunk[0::2])
                ys.extend(chunk[1::2])
                cx, cy = chunk[-2], chunk[-1]
                i += step
        elif c == "A":
            while i + 6 < len(nums):
                x, y = nums[i + 5], nums[i + 6]
                if rel:
                    x, y = cx + x, cy + y
                cx, cy = x, y
                xs.append(x)
                ys.append(y)
                i += 7
        elif c == "Z":
            cx, cy = sx, sy
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def svg_bounds(svg: str) -> list[tuple[str, float, float, float, float]]:
    """返回 (来源, min_x, min_y, max_x, max_y) 列表。"""
    res: list[tuple[str, float, float, float, float]] = []
    for m in re.finditer(r'<path[^>]*\sd="([^"]+)"', svg):
        bb = path_bbox(m.group(1))
        if bb:
            res.append(("path", *bb))
    for m in re.finditer(r'<rect[^>]*\sx="([\d.-]+)"[^>]*\sy="([\d.-]+)"[^>]*\swidth="([\d.-]+)"[^>]*\sheight="([\d.-]+)"', svg):
        x, y, w, h = (float(m.group(i)) for i in range(1, 5))
        res.append(("rect", x, y, x + w, y + h))
    for m in re.finditer(r'<polyline[^>]*\spoints="([^"]+)"', svg):
        pts = [float(v) for v in NUM_RE.findall(m.group(1))]
        xs = pts[0::2]
        ys = pts[1::2]
        if xs:
            res.append(("polyline", min(xs), min(ys), max(xs), max(ys)))
    for m in re.finditer(r'<circle[^>]*\scx="([\d.-]+)"[^>]*\scy="([\d.-]+)"[^>]*\sr="([\d.-]+)"', svg):
        cx, cy, r = (float(m.group(i)) for i in range(1, 4))
        res.append(("circle", cx - r, cy - r, cx + r, cy + r))
    return res


def check(path: Path) -> list[str]:
    svg = path.read_text(encoding="utf-8")
    vm = re.search(r'viewBox="([\d.\- ]+)"', svg)
    if not vm:
        return [f"{path.name}: 缺少 viewBox"]
    parts = [float(x) for x in vm.group(1).split()]
    vx, vy, vw, vh = parts
    problems: list[str] = []
    for kind, x0, y0, x1, y1 in svg_bounds(svg):
        if x0 < vx - TOL or y0 < vy - TOL or x1 > vx + vw + TOL or y1 > vy + vh + TOL:
            problems.append(
                f"{path.name}: {kind} 越界 x[{x0:.2f},{x1:.2f}] y[{y0:.2f},{y1:.2f}] "
                f"超出 viewBox {vw:.0f}x{vh:.0f}"
            )
    return problems


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else BRAND
    files = sorted(p for p in target.rglob("*.svg") if not p.name.endswith(".text.svg"))
    problems: list[str] = []
    for f in files:
        problems.extend(check(f))
    print(f"检查 {len(files)} 个 SVG（跳过 *.text.svg 可编辑源）")
    if problems:
        print(f"\n发现 {len(problems)} 处越界：")
        for p in problems:
            print(f"  ✗ {p}")
        return 1
    print("\n✓ 全部 SVG 几何均在 viewBox 内")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
