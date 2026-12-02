"""AIMultiTTS 品牌资产生成工具包。

模块划分：

- ``params``  唯一事实来源：几何、色值、文案、字号
- ``fonts``   基于 fontTools 的字体实例化与「文字转曲」
- ``svg``     极简场景图与 SVG 序列化（描边版 / 可编辑版）
- ``assets``  各类物料的构图函数
- ``docs``    brand-tokens.css / brand-spec.md / 文字清单生成

所有产物均由 ``scripts/brand-build.py`` 驱动，改参数即可整体重建。
"""

__all__ = ["params", "fonts", "svg", "assets", "docs"]
