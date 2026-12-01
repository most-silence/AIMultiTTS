from __future__ import annotations

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import Response

from ..core.schemas import SpeechRequest

router = APIRouter()


@router.get("/api/health")
def health(request: Request) -> dict:
    return {
        "status": "ok",
        "version": "0.1.0",
        "backends": list(request.app.state.backends.keys()),
        "cache": request.app.state.cache.stats(),
    }


@router.post("/api/tts")
def legado_tts(request: Request, text: str = Form(...), speed: float = Form(1.0)) -> Response:
    """Legado / 阅读 App 的 HTTP TTS 规则入口。"""
    service = request.app.state.service
    try:
        audio = service.synthesize(text, speed=speed)
    except Exception as exc:  # noqa: BLE001 - 网关层统一转 503
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return Response(content=audio, media_type="audio/wav")


@router.post("/v1/audio/speech")
def openai_speech(request: Request, req: SpeechRequest) -> Response:
    """OpenAI 兼容接口。"""
    service = request.app.state.service
    try:
        audio = service.synthesize(
            req.input,
            voice_id=req.voice,
            speed=req.speed,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    media_type = "audio/pcm" if req.response_format == "pcm" else "audio/wav"
    return Response(content=audio, media_type=media_type)


@router.get("/v1/voices")
def list_voices(request: Request) -> dict:
    voices = request.app.state.service.list_voices()
    return {"object": "list", "data": [voice.model_dump() for voice in voices]}


@router.get("/api/cache/stats")
def cache_stats(request: Request) -> dict:
    return request.app.state.cache.stats()


@router.get("/api/characters")
def list_characters(request: Request) -> dict:
    """Phase 1 实现：当前返回空列表，后续接入 CharacterRegistry。"""
    return {"items": []}
