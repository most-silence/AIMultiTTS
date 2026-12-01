from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from .api.routes import router
from .backends.base import TTSBackend
from .backends.kitten_mini import KittenMiniBackend
from .core.config import get_settings
from .core.db import make_engine
from .core.models import Base
from .services.cache import AudioCache
from .services.gateway import GatewayService
from .services.voicebank import VoiceBank


def build_backends(settings) -> dict[str, TTSBackend]:
    backends: dict[str, TTSBackend] = {}
    if settings.kitten_enabled:
        backends["kitten-mini"] = KittenMiniBackend(
            settings.kitten_model_path, settings.kitten_weights
        )
    return backends


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    engine = make_engine(settings)
    Base.metadata.create_all(engine)

    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    voicebank = VoiceBank(
        settings.narrator_voice_id,
        settings.narrator_backend_voice,
    )
    with session_factory() as session:
        voicebank.ensure_narrator(session)

    app.state.settings = settings
    app.state.session_factory = session_factory
    app.state.backends = build_backends(settings)
    app.state.cache = AudioCache(settings.cache_dir, settings.cache_max_size_mb)
    app.state.voicebank = voicebank
    app.state.service = GatewayService(
        settings, app.state.backends, app.state.cache, session_factory
    )
    yield


app = FastAPI(title="AIMultiTTS", version="0.1.0", lifespan=lifespan)
app.include_router(router)
