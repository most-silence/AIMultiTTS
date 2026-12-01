from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from ..core.schemas import VoiceInfo


class TTSBackend(ABC):
    """所有 TTS 后端的统一接口。"""

    backend_id: str = "base"

    @abstractmethod
    def voices(self) -> list[VoiceInfo]:
        """列出该后端可用的音色。"""

    @abstractmethod
    def synthesize(
        self,
        text: str,
        voice_id: str,
        language: str | None = None,
        speed: float = 1.0,
        seed: int | None = None,
        **kwargs,
    ) -> tuple[np.ndarray, int]:
        """合成音频，返回 (waveform, sample_rate)。"""
