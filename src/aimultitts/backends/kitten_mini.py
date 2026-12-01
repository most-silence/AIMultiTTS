from __future__ import annotations

import numpy as np

from ..core.schemas import VoiceInfo
from .base import TTSBackend


class KittenMiniBackend(TTSBackend):
    """KittenTTS 2 Mini：ONNX CPU 后端，118 固定音色，无中文、无克隆。"""

    backend_id = "kitten-mini"

    def __init__(self, model_path: str, weights: str = "int8"):
        self.model_path = model_path
        self.weights = weights
        self._model = None

    def _load(self):
        if self._model is None:
            from kittenml import KittenTTS

            kwargs = {} if self.weights == "int8" else {"weights": self.weights}
            self._model = KittenTTS(self.model_path, **kwargs)
        return self._model

    def voices(self) -> list[VoiceInfo]:
        model = self._load()
        result: list[VoiceInfo] = []
        for language, names in model.available_voices.items():
            for name in names:
                result.append(
                    VoiceInfo(
                        id=f"{self.backend_id}:{name}",
                        name=name,
                        language=language,
                        backend=self.backend_id,
                    )
                )
        return result

    def synthesize(
        self,
        text: str,
        voice_id: str,
        language: str | None = None,
        speed: float = 1.0,
        seed: int | None = None,
        **kwargs,
    ) -> tuple[np.ndarray, int]:
        model = self._load()
        name = voice_id.split(":", 1)[-1] if ":" in voice_id else voice_id
        options = {"voice": name, "speed": speed}
        if language:
            options["language"] = language
        audio = model.generate(text, **options)
        return np.asarray(audio, dtype=np.float32), 24000
