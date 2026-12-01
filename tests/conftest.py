from __future__ import annotations

import os
import tempfile

_ROOT = tempfile.mkdtemp(prefix="aimtts-test-")
os.environ.setdefault("AIMTTS_DB_URL", f"sqlite:///{_ROOT}/test.db")
os.environ.setdefault("AIMTTS_CACHE_DIR", f"{_ROOT}/cache")

import numpy as np
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from aimultitts.backends.base import TTSBackend
from aimultitts.core.models import Base
from aimultitts.core.schemas import VoiceInfo


class FakeBackend(TTSBackend):
    backend_id = "fake"

    def voices(self) -> list[VoiceInfo]:
        return [VoiceInfo(id="fake:A", name="A", language="en", backend="fake")]

    def synthesize(
        self,
        text: str,
        voice_id: str,
        language: str | None = None,
        speed: float = 1.0,
        seed: int | None = None,
        **kwargs,
    ) -> tuple[np.ndarray, int]:
        sample_rate = 16000
        return np.ones(sample_rate // 10, dtype=np.float32), sample_rate


@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()
