from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AIMTTS_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    server_host: str = "127.0.0.1"
    server_port: int = 8787

    db_url: str = "sqlite:///data/aimultitts.db"

    cache_dir: str = "data/cache"
    cache_max_size_mb: int = 2048

    narrator_voice_id: str = "narrator_default"
    narrator_backend_voice: str = "Eleanor"

    prefetch_chunk_chars: int = 160
    prefetch_ahead_count: int = 3

    kitten_enabled: bool = True
    kitten_model_path: str = "./kitten-tts-2-mini"
    kitten_weights: str = "int8"

    cloud_allow_cloud: bool = False
    cloud_backend: str = "zonos3"


@lru_cache
def get_settings() -> Settings:
    return Settings()
