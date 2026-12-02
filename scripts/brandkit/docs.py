"""生成 brand-tokens.css / brand-spec.md / 文字清单。

这三份文件与 SVG 资产一起产出，保证「改参数 → 重跑脚本 → 全部同步」。
"""

from __future__ import annotations

import json

from . import params
from .svg import Text


def tokens_css() -> str:
    light = "\n".join(f"  --{k}: {v};" for k, v in params.LIGHT.items())
    dark = "\n".join(f"    --{k}: {v};" for k, v in params.DARK.items())
    return f"""/* AIMultiTTS 设计令牌
 *
 * 由 scripts/brand-build.py 自动生成，请勿手改。
 * 修改 scripts/brandkit/params.py 后重新生成。
 *
 * 用法：<link rel="stylesheet" href="assets/brand/brand-tokens.css">
 * 或作为设计系统源文件导入（Tailwind / CSS 变量主题）。
 */

:root {{
  color-scheme: light dark;

  /* ---- 浅色版色板 ---- */
{light}

  /* ---- GitHub README 画布（横幅最外层必须与之一致）---- */
  --github-canvas-light: {params.GITHUB_CANVAS["light"]};
  --github-canvas-dark: {params.GITHUB_CANVAS["dark"]};

  /* ---- 字体 ---- */
  --font-serif-cjk: "Source Han Serif SC", "Noto Serif CJK SC", "Songti SC", "SimSun", serif;
  --font-sans-cjk: "Source Han Sans SC", "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif;
  --font-latin: "IBM Plex Sans", "Inter", "Segoe UI", Roboto, system-ui, sans-serif;

  /* ---- 字重（仅 400 / 500 / 600）---- */
  --weight-regular: 400;
  --weight-medium: 500;
  --weight-semibold: 600;

  /* ---- 字距（汉字一律 0，禁负字距）---- */
  --tracking-han: 0;
  --tracking-title: 0;
  --tracking-latin: 0.02em;
  --tracking-label: 0.10em;

  /* ---- 几何 ---- */
  --seal-grid: 128px;
  --seal-outer: 640px;
  --seal-stroke: 64px;
  --seal-radius: 128px;
  --mark-safe-area: 192px;
}}

@media (prefers-color-scheme: dark) {{
  :root {{
    /* ---- 深色版色板（独立选值，非反色）---- */
{dark}
  }}
}}
"""


def brand_spec_md() -> str:
    light_rows = "\n".join(f"| `--{k}` | `{v}` |" for k, v in params.LIGHT.items())
    dark_rows = "\n".join(f"| `--{k}` | `{v}` |" for k, v in params.DARK.items())
    a = params.ANDROID
    return f"""# AIMultiTTS 品牌规范（摘要）

> 本文件由 `scripts/brand-build.py` 自动生成，请勿手改。
> 修改 `scripts/brandkit/params.py` 后重新生成。
> 版式与文案口径见同目录 `experience-spec.md`（体验侧定案）。

## 1. 概念

**印 · 声**。方形印面（闭合＝永久锁定）内一条起伏声线，声线末端落在一枚朱砂方印点上。

- 印面 = 角色的身份被「盖印」确认，闭合即锁定
- 声线 = 朗读的波形
- 朱砂印点 = 唯一的彩色元素，仅用于「已锁定音色」语义

## 2. 主标几何（母版 {params.MASTER}×{params.MASTER}，8×8 网格，单元 {params.GRID}）

| 元素 | 几何 | 说明 |
|---|---|---|
| 印面外框 | `rect(192,192,640,640)` rx `{params.SEAL_RECT['rx']}` | 描边居中于矩形，描边宽 `{params.SEAL_STROKE}`（画布 6.25%） |
| 安全区 | `192` | 外框外沿与画布边距 |
| 内净空 | `512` | 外框内沿之间的净空 |
| 声线 | 5 点折线（4 段 / 2 峰 1 谷） | 步距 88、振幅 ±100、线宽 `{params.SEAL_STROKE}`；段长 ≈133 ≥ 2× 描边，相邻段不粘连 |
| 朱砂印点 | `rect(704,480,64,64)` rx `{params.SEAL_DOT['rx']}` | 全标唯一彩色元素；与声线右端保持 24 单位净距 |

描边 6.25% 的好处：缩到 48px 正好 **3.0px**，缩到 24px 正好 **1.5px**（与体验规范 §4.5 的门槛一致）。

### 实心剪影版

墨绿实心圆角方 `rect(192,192,640,640)` rx `{params.SEAL_RECT['rx']}` ＋ 一条**负形胶囊槽**
（`rect(320,480,384,64)` rx `32`）。负形是**真实透明孔**（用 `mask` 挖孔，不是浅色覆盖）。

### 16px 专用形态

16×16 画布，墨绿满幅方 `(0,0)-(16,16)`；横槽 `(4,7.25)-(12,8.75)`，两端圆角 `0.75`。
槽位水平内边各 2px、垂直各 5.25px（以 12×12 光学体为基准）。

- `symbol-16.svg`：墨绿 ＋ **宣纸**色槽（品牌形态）
- `favicon*.svg`：墨绿 ＋ **真实透明**槽（基础设施资产一律单色，见 §9）

## 3. 降级表

| 尺寸 | 形态 | 构成 |
|---|---|---|
| ≥48px | 主标描边版双色 | 印面线框 ＋ 5 点声线（2 峰 1 谷）＋ 朱砂印点 |
| 24–47px | 主标简化描边版 | 印面线框 ＋ 4 点声线（1 峰 1 谷）＋ 朱砂印点 |
| ≤23px / favicon | 16px 专用形态 | 实心方 ＋ 负形横槽，单色自带不透明底 |
| 主题图标 monochrome | 实心剪影纯 alpha | 实心圆角方 ＋ 透明胶囊槽 |

## 4. 色彩

### 浅色版

| 令牌 | 值 |
|---|---|
{light_rows}

### 深色版（独立选值，非反色）

| 令牌 | 值 |
|---|---|
{dark_rows}

### 横幅画布

| 版本 | 最外层画布色 | 内部区块面 |
|---|---|---|
| 浅色版 | `{params.GITHUB_CANVAS["light"]}`（与 GitHub 画布无缝） | `{params.LIGHT["paper-0"]}` |
| 深色版 | `{params.GITHUB_CANVAS["dark"]}`（对齐 GitHub 深色画布） | `{params.DARK["paper-0"]}` |

> 宣纸品牌暖调只下沉到内部区块面，**不放在画布边缘**（否则窄屏上读作「两块白」）。
> 画布必须满幅不透明、直角、无羽化、无圆角、无阴影。

## 5. 字体

| 用途 | 字体 | 回退 |
|---|---|---|
| 中文标题 / 品牌中文（≥32px） | Source Han Serif SC | `"Noto Serif CJK SC","Songti SC","SimSun",serif` |
| 界面中文 / <32px | Source Han Sans SC | `"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif` |
| 拉丁 / UI | IBM Plex Sans | `"Inter","Segoe UI",Roboto,system-ui,sans-serif` |

- 字重只用 **400 / 500 / 600**，禁 300 与 700
- 汉字字距一律 `0`（**禁负字距**）；拉丁字标「AIMultiTTS」`+0.02em`；全大写小标签 `+0.10em`
- 中西配平：标题层拉丁字号 = 中文字号 × `{params.LATIN_TITLE_SCALE}`，基线严格对齐
- **IBM Plex Sans 已内置于仓库** `assets/brand/fonts/`（OFL 1.1，可随仓库分发），
  构建不依赖本机是否安装；缺字重直接报错，不静默回退
- 中英混排用思源黑体 SC 的西文字形，保证基线配平

## 6. 文案（体验侧定案 · A 组）

| 位置 | 文案 | 约束 |
|---|---|---|
| 主标题 | {params.COPY_MAIN} | 10 字（上限 12） |
| 副标题 | {params.COPY_SUB} | 13 字（上限 24） |
| 宽版特性标签 | {' · '.join(params.CHIPS_WIDE)} | 纯文字短标签，不承载唯一信息 |
| 窄版 / 海报特性标签 | {' · '.join(params.CHIPS_FULL)} | 本地矢量绘制，不用 shields.io 远程徽章 |
| 页脚技术栈 | {params.COPY_FOOTER} | 宽版横幅底部一行；窄版不设页脚行 |
| README 首屏导语 | {params.COPY_LEAD_HTML} | 34 字（上限 40） |
| 中文品牌名 | {params.COPY_CN_BRAND} | 图形概念名，用于中英锁定组合 |
| 拉丁品牌名 | {params.COPY_LATIN_BRAND} | 字距 +0.02em |
| 仓库地址 | {params.COPY_REPO} | `OWNER` 待替换 |

字数计数规则：汉字逐字计 1，拉丁单词与数字串整体计 1，标点与空格不计。

## 7. 横幅版式

| 母版 | 尺寸 | 主 | 副 | chip | 页脚 |
|---|---|---|---|---|---|
| 宽版 | {params.BANNER_WIDE['box'][0]}×{params.BANNER_WIDE['box'][1]} | {params.BANNER_WIDE['size_main']}px | {params.BANNER_WIDE['size_sub']}px | {params.BANNER_WIDE['size_chip']}px | 有 |
| 窄版 | {params.BANNER_NARROW['box'][0]}×{params.BANNER_NARROW['box'][1]} | {params.BANNER_NARROW['size_main']}px | {params.BANNER_NARROW['size_sub']}px | {params.BANNER_NARROW['size_chip']}px | 无 |

- 横向分区：左 62% 文字区 / 右 38% 图形区；左右边距 72px（窄版 40px）
- 信息层级权重：品牌行 15% → **主标题 45%（必须最大）** → 副标题 25% → 特性标签 ≤3 个 10% → 页脚技术栈 5%
- 宽版 @320px 缩放 0.2667：主 19.2px / 副 12.8px / chip 10.7px
- 窄版 @320px 缩放 0.5：主 24px / 副 14px / chip 12px
- 宽版 chip 为纯文字短标签，**不承载任何唯一信息** —— 不支持 `<picture>` 媒体查询时回落宽版，
  特性说明仍由窄版承载，降级路径信息损失为零

## 8. 海报信息架构

- 12 列栅格，边距＝短边 6%（横 / 方）/ 8%（竖）
- 纵向信息带：标题区 45% / 差异对比带 22% / 特性带 10% / 底条 15% / 留白 8%
- 层级：品牌 → 主标题 → 副标题 → 差异对比带 → 特性带 → 底部信息条（技术栈 ＋ 仓库地址）
- 差异对比带两侧用**空心方块 vs 实心方块**区分，状态不只靠颜色区分
- 二维码位已预留（右下拇指区），待仓库地址定稿后再生成，避免编码占位 URL

## 9. 安卓自适应图标（A 案）

| 图层 | 尺寸 | 说明 |
|---|---|---|
| `android/bg.svg` | {a['canvas']}×{a['canvas']} | 墨绿 `{params.LIGHT['brand-ink']}` 纯色平铺 |
| `android/fg.svg` | {a['canvas']}×{a['canvas']} | 透明底，宣纸 `{params.LIGHT['paper-0']}` 纯单色反白剪影（印面 ＋ 声线，**不含朱砂印点**） |
| `android/mono.svg` | {a['canvas']}×{a['canvas']} | 纯 alpha，非透明像素 RGB 恒为 0，与前景层同几何 |

- 主标画布 {a['mark_canvas']}×{a['mark_canvas']} 居中（四周各 72px 透明）
- 印面外沿 {a['seal_outer']}×{a['seal_outer']}，圆角 r = {a['seal_radius']}px（= 9dp）
- 最远视觉半径：真实几何 `√2·({a['seal_outer'] // 2}−{a['seal_radius']})+{a['seal_radius']}` ≈
  {(2 ** 0.5) * (a['seal_outer'] / 2 - a['seal_radius']) + a['seal_radius']:.2f}px（< {a['safe_radius_dp']}dp 安全圆）；
  bbox 保守口径 {a['seal_outer'] / (2 ** 0.5):.2f}px —— 两种口径均达标
- 配对禁令：墨绿底不得配墨绿前景；朱砂印点不得出现在墨绿底上

## 10. 视觉禁区（硬约束）

- 全站 0 渐变、无霓虹发光、无玻璃拟态、无 3D 拟物、无 box-shadow（仅保留焦点环）
- 禁止麦克风图标、波形 banner、圆形声波 logo 作为品牌标
- 禁止祥云 / 烫金边 / 毛笔字 / 大圆章等国潮堆砌
- 禁止机器人脸 / 代码雨 / 赛博网格 / 发光光球 / 无限符号 ∞ / emoji
- 禁止角色头像进入品牌资产层
- 基础设施资产（favicon / 应用商店图标 / 水印）一律单色

## 11. 技术约束

- 所有 SVG 根元素**必须**带 `viewBox`；固定尺寸物料（横幅 / 海报 / OG）同时带 `width` + `height`，
  图标 / 符号类只写 `viewBox`（不写死宽高）
- SVG 内禁止 `<image>`、`<foreignObject>`、外部 CSS、`@font-face` 外链字体、任何外部资源引用
  （GitHub 图片走 CSP `default-src 'none'`）
- 交付版文字全部**转曲为 path**；`*.text.svg` 为保留 `<text>` 的可编辑源
- PNG：sRGB、无 ICC 元数据、单文件 <100KB
- 校验方式：`python scripts/brand-check.py`

## 12. 目录

```
assets/brand/
├── symbol.svg / symbol-simple.svg / symbol-solid.svg / symbol-mono.svg / symbol-16.svg
├── wordmark-latin.svg / wordmark-cn.svg
├── lockup-horizontal.svg / lockup-vertical.svg
├── banner-wide-light.svg / banner-wide-dark.svg
├── banner-narrow-light.svg / banner-narrow-dark.svg
├── poster-landscape.svg / poster-portrait.svg / poster-square.svg
├── og-image.svg
├── favicon.svg / favicon-16.svg / favicon-32.svg / favicon-48.svg
├── android/fg.svg / android/bg.svg / android/mono.svg
├── brand-tokens.css
├── brand-spec.md
├── text-manifest.json
└── png/
```
"""


def text_manifest(entries: dict[str, list]) -> str:
    """记录每个资产里的所有文字（便于回改文案与字号）。"""
    payload = {
        "generator": "scripts/brand-build.py",
        "note": "转曲版 SVG 的文字来源清单；改文案/字号请改 scripts/brandkit/params.py",
        "assets": {},
    }
    for name, elements in entries.items():
        runs = []
        for element in elements:
            if isinstance(element, Text):
                runs.append({
                    "text": element.text,
                    "font": element.font,
                    "weight": element.weight,
                    "size": element.size,
                    "tracking_em": element.tracking,
                    "mixed": element.mixed,
                    "fill": element.fill,
                    "x": round(element.x, 2),
                    "y_baseline": round(element.y, 2),
                    "anchor": element.anchor,
                })
        if runs:
            payload["assets"][name] = runs
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
