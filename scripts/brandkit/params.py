"""AIMultiTTS 品牌参数 —— 唯一事实来源。

改这个文件 → 重跑 ``python scripts/brand-build.py`` → 全部 SVG 资产同步重建。

数值口径：

- 几何母版 1024×1024，8×8 网格，单元 128
- 描边宽度 64 = 画布 6.25%（缩到 48px 时正好 3.0px，缩到 24px 时正好 1.5px）
- 画布坐标一律「左上为原点、Y 轴向下」（SVG 坐标系）

文案与版式口径来自 ``assets/brand/experience-spec.md``（体验侧定案）。
"""

from __future__ import annotations

import pathlib

#: 仓库根目录（scripts/brandkit/params.py → 上溯两级）
ROOT = pathlib.Path(__file__).resolve().parents[2]
#: 仓库内置品牌字体目录（OFL 1.1，可随仓库分发）
FONT_DIR = ROOT / "assets" / "brand" / "fonts"

# --------------------------------------------------------------------------
# 色彩系统
# --------------------------------------------------------------------------

#: 浅色版色板
LIGHT: dict[str, str] = {
    "brand-ink": "#0E5C55",       # 松绿·主色
    "brand-stone": "#3C6E91",     # 石青·辅色
    "brand-cinnabar": "#C2412A",  # 朱砂·强调（仅用于「已锁定音色」语义）
    "paper-0": "#FBF8F3",
    "paper-1": "#F4EFE6",
    "paper-2": "#E7DFD2",
    "paper-3": "#D3C7B6",
    "ink-1": "#241F1B",
    "ink-2": "#4A423A",
    "ink-3": "#7A6F64",
    "ink-4": "#A79A8C",
    # chip 描边色：对区块面 #FBF8F3 = 3.27:1、对画布 #FFFFFF = 3.47:1
    "chip-stroke": "#948879",
}

#: 深色版色板（独立选值，非浅色反色）
DARK: dict[str, str] = {
    "paper-0": "#131110",
    "paper-1": "#1B1917",
    "paper-2": "#242120",
    "paper-3": "#39332E",
    "ink-1": "#F3EEE6",
    "ink-2": "#C0B7AA",
    "ink-3": "#8E8578",
    "ink-4": "#6B6357",
    "brand-ink": "#17796E",
    "brand-ink-text": "#5FB3A6",
    "brand-cinnabar": "#B0391F",
    "brand-cinnabar-text": "#F0826E",
    "brand-stone": "#6E9FC2",
    "warn-text": "#D9A441",
    "error-text": "#E07A93",
    # chip 描边色：对区块面 #131110 = 3.18:1、对画布 #0D1117 = 3.20:1
    "chip-stroke": "#6B6357",
}

#: GitHub README 画布色（横幅最外层必须与之一致，否则窄屏上读作「两块白」）
GITHUB_CANVAS = {"light": "#FFFFFF", "dark": "#0D1117"}

#: 对比度验收对（WCAG 2.1 相对亮度）
#: kind: text=正文 4.5 / large=大字号与图形 3.0 / decorative=纯装饰，不承载信息
#: bg 用 "@canvas" 指代 GitHub 画布色。
CONTRAST_PAIRS = (
    {"plate": "light", "fg": "ink-1", "bg": "paper-0", "kind": "text",
     "use": "正文 / 标题"},
    {"plate": "light", "fg": "ink-2", "bg": "paper-0", "kind": "text",
     "use": "次级正文 / 副标题"},
    {"plate": "light", "fg": "ink-3", "bg": "paper-0", "kind": "text",
     "use": "辅助文字 / 页脚"},
    {"plate": "light", "fg": "ink-4", "bg": "paper-0", "kind": "decorative",
     "use": "禁用态 / 分隔装饰（禁承载文字信息）"},
    {"plate": "light", "fg": "brand-ink", "bg": "paper-0", "kind": "text",
     "use": "品牌主色文字与图形"},
    {"plate": "light", "fg": "brand-cinnabar", "bg": "paper-0", "kind": "text",
     "use": "朱砂强调（仅「已锁定音色」语义）"},
    {"plate": "light", "fg": "brand-stone", "bg": "paper-0", "kind": "text",
     "use": "石青辅色"},
    {"plate": "light", "fg": "brand-ink", "bg": "paper-1", "kind": "text",
     "use": "品牌主色 on 区块面"},
    {"plate": "light", "fg": "ink-2", "bg": "@canvas", "kind": "text",
     "use": "次级正文 on 浅色画布"},
    {"plate": "light", "fg": "brand-ink", "bg": "@canvas", "kind": "text",
     "use": "品牌主色 on 浅色画布"},
    {"plate": "light", "fg": "brand-cinnabar", "bg": "@canvas", "kind": "text",
     "use": "朱砂 on 浅色画布"},
    {"plate": "light", "fg": "ink-3", "bg": "@canvas", "kind": "text",
     "use": "辅助文字 on 浅色画布"},
    {"plate": "dark", "fg": "ink-1", "bg": "paper-0", "kind": "text",
     "use": "正文 / 标题"},
    {"plate": "dark", "fg": "ink-2", "bg": "paper-0", "kind": "text",
     "use": "次级正文 / 副标题"},
    {"plate": "dark", "fg": "ink-3", "bg": "paper-0", "kind": "text",
     "use": "辅助文字 / 页脚"},
    {"plate": "dark", "fg": "ink-4", "bg": "paper-0", "kind": "decorative",
     "use": "禁用态 / 分隔装饰（禁承载文字信息）"},
    {"plate": "dark", "fg": "brand-ink-text", "bg": "paper-0", "kind": "text",
     "use": "品牌主色文字（深色板专用文字色）"},
    {"plate": "dark", "fg": "brand-ink", "bg": "paper-0", "kind": "large",
     "use": "品牌主色图形填充（禁用于文字）"},
    {"plate": "dark", "fg": "brand-cinnabar-text", "bg": "paper-0", "kind": "text",
     "use": "朱砂文字（深色板专用）"},
    {"plate": "dark", "fg": "brand-cinnabar", "bg": "paper-0", "kind": "large",
     "use": "朱砂图形填充（禁用于文字）"},
    {"plate": "dark", "fg": "brand-stone", "bg": "paper-0", "kind": "text",
     "use": "石青辅色"},
    {"plate": "dark", "fg": "ink-2", "bg": "@canvas", "kind": "text",
     "use": "次级正文 on 深色画布"},
    {"plate": "dark", "fg": "brand-ink-text", "bg": "@canvas", "kind": "text",
     "use": "品牌主色文字 on 深色画布"},
    {"plate": "dark", "fg": "brand-cinnabar-text", "bg": "@canvas", "kind": "text",
     "use": "朱砂文字 on 深色画布"},
    {"plate": "dark", "fg": "ink-3", "bg": "@canvas", "kind": "text",
     "use": "辅助文字 on 深色画布"},
)

#: 对比度门槛
CONTRAST_MIN = {"text": 4.5, "large": 3.0}

#: 安卓 A 案配对表：fg 底色必须与 bg 底色成对使用
ANDROID_PAIRINGS = (
    {"name": "A（默认）", "bg": "brand-ink", "fg": "paper-0", "allowed": True},
    {"name": "B", "bg": "paper-0", "fg": "brand-ink", "allowed": True},
    {"name": "C", "bg": "brand-ink", "fg": "brand-ink", "allowed": False},
    {"name": "D", "bg": "brand-ink", "fg": "brand-cinnabar", "allowed": False},
)

#: 允许出现朱砂（品牌强调色）的资产。基础设施资产必须单色。
CINNABAR_ALLOWED = (
    "symbol.svg",
    "lockup-",
    "banner-",
    "poster-",
    "og-image",
)

#: 必须严格单色的资产（基础设施层）
MONOCHROME_ONLY = (
    "favicon",
    "symbol-mono.svg",
    "symbol-solid.svg",
    "symbol-16.svg",
    "android/bg",
    "android/mono",
)

# --------------------------------------------------------------------------
# 几何
# --------------------------------------------------------------------------

#: 主标母版画布
MASTER = 1024
#: 母版网格单元
GRID = 128

#: 印面外框（描边版：stroke 居中于该矩形）
SEAL_RECT = {"x": 192, "y": 192, "w": 640, "h": 640, "rx": 128}
#: 印面描边宽度（画布 6.25%）
SEAL_STROKE = 64

#: 5 点声线折线（≥48px 形态）
#: 4 段（2 峰 1 谷），水平步距 88、振幅 ±100。
#: 段长 √(88²+100²) ≈ 133 ≥ 2× 描边 64 —— 相邻段不粘连，小尺寸仍读得出「波」。
WAVE_POINTS = [
    (296, 512),
    (384, 412),
    (472, 612),
    (560, 412),
    (648, 512),
]

#: 24–47px 形态：4 点声线（1 峰 1 谷），步距 112、振幅 ±108
#: 段长 √(112²+108²) ≈ 155，描边/段长比更低，小尺寸更干净。
WAVE_POINTS_SIMPLE = [
    (296, 512),
    (408, 404),
    (520, 620),
    (632, 512),
]

#: 朱砂印点（全标唯一彩色元素）
#: 置于声线右端之外，与声线保持 24 单位净距（不粘连），读作「声线落到印章上」。
SEAL_DOT = {"x": 704, "y": 480, "size": 64, "rx": 12}

#: 实心剪影版负形胶囊槽
SOLID_SLOT = {"x": 320, "y": 480, "w": 384, "h": 64, "rx": 32}

#: 16px 专用形态：宣纸横槽 (4, 7.25) → (12, 8.75)，两端圆角 0.75
S16_SLOT = {"x": 4.0, "y": 7.25, "w": 8.0, "h": 1.5, "rx": 0.75}

#: 安卓自适应图标（A 案：墨绿底 + 宣纸反白剪影）
ANDROID = {
    "canvas": 432,
    "mark_canvas": 288,        # 主标画布（居中，四周各 72px 透明）
    "seal_outer": 180,         # 印面外沿尺寸
    "seal_radius": 36,          # 印面圆角（= 9dp）
    "safe_radius_dp": 33.0,    # 安全圆半径
    "corner_radius_dp": 32.5,  # 最远角点半径上限
    # 实心剪影的负形胶囊槽（母版坐标；按 mark_canvas/MASTER 缩放）
    "slot": {"x": 320, "y": 480, "w": 384, "h": 64, "rx": 32},
}

# --------------------------------------------------------------------------
# 字体
# --------------------------------------------------------------------------

#: 字体登记：family 为规范首选，path 为本机可用的具体字体文件。
#: 若本机缺少首选字体，则退到规范里列出的回退链（本项目取 Segoe UI）。
FONTS: dict[str, dict] = {
    "serif": {
        "family": "Source Han Serif SC",
        "stack": "Source Han Serif SC, Noto Serif CJK SC, Songti SC, SimSun, serif",
        "path": "C:/Windows/Fonts/NotoSerifSC-VF.ttf",
        "variable": True,
        "note": "中文标题 / 品牌中文；仅用于 ≥32px",
    },
    "sans": {
        "family": "Source Han Sans SC",
        "stack": "Source Han Sans SC, Noto Sans CJK SC, PingFang SC, Microsoft YaHei, sans-serif",
        "path": "C:/Windows/Fonts/NotoSansSC-VF.ttf",
        "variable": True,
        "note": "界面中文；<32px 一律用此字体",
    },
    "latin": {
        "family": "IBM Plex Sans",
        "stack": "IBM Plex Sans, Inter, Segoe UI, Roboto, system-ui, sans-serif",
        # 仓库内置静态字重（OFL 1.1），保证构建可复现、不依赖本机安装
        "paths": {
            400: str(FONT_DIR / "IBMPlexSans-400.ttf"),
            500: str(FONT_DIR / "IBMPlexSans-500.ttf"),
            600: str(FONT_DIR / "IBMPlexSans-600.ttf"),
        },
        "variable": False,
        "note": "纯拉丁文本；仓库内置 IBM Plex Sans（cap-height 698 / x-height 516 / upem 1000）",
    },
}

#: 字距规则（em）。汉字一律 0（禁负字距）。
TRACKING = {
    "han": 0.0,
    "title": 0.0,
    "latin": 0.02,
    "label": 0.10,
}

#: 标题层拉丁字号 = 中文字号 × 1.05（中西配平口径）
LATIN_TITLE_SCALE = 1.05

#: 允许的字重（禁 300 与 700）
WEIGHTS = (400, 500, 600)

# --------------------------------------------------------------------------
# 文案（体验侧定案 · A 组）
# --------------------------------------------------------------------------

#: 主标题（价值句，10 字）
COPY_MAIN = "让每个角色，只有一个声音"
#: 副标题（场景 / 受众，13 字）
COPY_SUB = "为 Legado / 阅读 3.0 准备的中文小说 TTS"
#: README 首屏导语行（HTML，34 字）
COPY_LEAD_HTML = (
    "<strong>让每个角色，只有一个声音</strong> —— 中文小说 TTS："
    "角色音色一经确认即永久锁定，跨章节不变声。"
)
#: 价值主张（正文一句话）
COPY_VALUE = "普通 TTS 负责念出文字，AIMultiTTS 负责记住谁是谁。"
#: 宽版横幅的特性 chip：纯文字短标签，不承载唯一信息（降级路径规则）
CHIPS_WIDE = ("开源自部署", "离线可用", "端云同构")
#: 窄版横幅 / 海报的特性 chip：完整标签
CHIPS_FULL = ("开源自部署", "离线可用", "端云同构")
#: 页脚技术栈
COPY_FOOTER = "Python · FastAPI · SQLite · Vue 3"
#: 仓库地址（OWNER 待替换，与 README 一致）
COPY_REPO = "github.com/OWNER/AIMultiTTS"
#: 中文品牌名（图形概念「印·声」）
COPY_CN_BRAND = "印·声"
#: 拉丁品牌名
COPY_LATIN_BRAND = "AIMultiTTS"

#: 差异对比带（海报用）
COMPARE = {
    "left_title": "普通 TTS",
    "left": ("一把嗓子念所有人", "音色随章节漂移"),
    "right_title": "AIMultiTTS",
    "right": ("一角色一音色", "确认后永久锁定"),
}

# --------------------------------------------------------------------------
# 排版尺度
# --------------------------------------------------------------------------

#: README 横幅母版字号（体验侧定案）。
BANNER_WIDE = {
    "box": (1200, 400),
    "margin_x": 72,
    "split": (0.62, 0.38),
    "size_main": 72,     # @320px → 19.2px
    "size_sub": 48,      # @320px → 12.8px
    "size_chip": 40,     # @320px → 10.7px（降级路径已接受，见 brand-spec.md）
    "size_brand": 40,
    "size_footer": 28,
}

BANNER_NARROW = {
    "box": (640, 480),
    "margin_x": 40,
    "split": (0.62, 0.38),
    "size_main": 48,     # @320px → 24px
    "size_sub": 28,      # @320px → 14px
    "size_chip": 24,     # @320px → 12px
    "size_brand": 24,
    "size_footer": None,  # 窄版不放页脚行
}

#: 海报母版
POSTER = {
    "landscape": {"box": (1600, 900), "margin_ratio": 0.06},
    "portrait": {"box": (1080, 1350), "margin_ratio": 0.08},
    "square": {"box": (1200, 1200), "margin_ratio": 0.06},
    "fullscreen": {"box": (1080, 1920), "margin_ratio": 0.08},
}
#: 海报纵向信息带权重：标题 45% / 差异带 22% / 特性带 10% / 底条 15% / 留白 8%
POSTER_BANDS = {
    "title": 0.45,
    "compare": 0.22,
    "chips": 0.10,
    "footer": 0.15,
    "space": 0.08,
}

#: OG 图
OG = {"box": (1200, 630)}
