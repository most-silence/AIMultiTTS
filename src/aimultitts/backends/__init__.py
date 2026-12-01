"""TTS 模型适配器。"""

from .base import TTSBackend
from .kitten_mini import KittenMiniBackend

__all__ = ["KittenMiniBackend", "TTSBackend"]
