from __future__ import annotations

import io
from pathlib import Path

import diskcache
import numpy as np
import soundfile as sf


class AudioCache:
    """基于 diskcache 的 LRU 音频缓存，直接存 WAV 字节。"""

    def __init__(self, directory: str, max_size_mb: int):
        Path(directory).mkdir(parents=True, exist_ok=True)
        self._cache = diskcache.Cache(directory, size_limit=max_size_mb * 1024 * 1024)

    def get(self, key: str) -> bytes | None:
        return self._cache.get(key)

    def put(self, key: str, audio: np.ndarray, sample_rate: int) -> bytes:
        buffer = io.BytesIO()
        sf.write(buffer, audio, sample_rate, format="WAV", subtype="PCM_16")
        data = buffer.getvalue()
        self._cache.set(key, data)
        return data

    def stats(self) -> dict:
        stats = self._cache.stats()
        return {
            "count": len(self._cache),
            "hits": stats.hits,
            "misses": stats.misses,
            "size_limit_bytes": self._cache.size_limit,
        }
