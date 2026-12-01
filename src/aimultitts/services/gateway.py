from __future__ import annotations

import hashlib

from ..backends.base import TTSBackend
from ..core.config import Settings
from ..core.schemas import VoiceInfo
from .cache import AudioCache


class GatewayService:
    """统一合成入口：解析 voice_id、查缓存、调用 backend。"""

    def __init__(
        self,
        settings: Settings,
        backends: dict[str, TTSBackend],
        cache: AudioCache,
    ):
        self.settings = settings
        self.backends = backends
        self.cache = cache

    def list_voices(self) -> list[VoiceInfo]:
        voices: list[VoiceInfo] = []
        for backend in self.backends.values():
            voices.extend(backend.voices())
        return voices

    def _resolve(self, voice_id: str | None) -> tuple[TTSBackend, str, str]:
        resolved = voice_id or self.settings.narrator_voice_id
        if resolved == self.settings.narrator_voice_id:
            backend = self.backends.get("kitten-mini")
            if backend is None:
                raise RuntimeError("旁白 backend 未启用")
            return backend, self.settings.narrator_backend_voice, resolved

        if ":" in resolved:
            backend_id, backend_voice = resolved.split(":", 1)
        else:
            backend_id, backend_voice = "kitten-mini", resolved
        backend = self.backends.get(backend_id)
        if backend is None:
            raise RuntimeError(f"未知 backend: {backend_id}")
        return backend, backend_voice, resolved

    def synthesize(
        self,
        text: str,
        voice_id: str | None = None,
        language: str | None = None,
        speed: float = 1.0,
        seed: int | None = None,
        version: int = 1,
    ) -> bytes:
        backend, backend_voice, resolved_id = self._resolve(voice_id)
        key = self.cache_key(text, resolved_id, speed, seed, backend.backend_id, version)

        cached = self.cache.get(key)
        if cached is not None:
            return cached

        audio, sample_rate = backend.synthesize(
            text,
            backend_voice,
            language=language,
            speed=speed,
            seed=seed,
        )
        return self.cache.put(key, audio, sample_rate)

    @staticmethod
    def cache_key(
        text: str,
        voice_id: str,
        speed: float,
        seed: int | None,
        backend_id: str,
        version: int,
    ) -> str:
        raw = f"{text}|{voice_id}|{speed:.3f}|{seed}|{backend_id}|v{version}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
