from __future__ import annotations

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..core.models import Character, Voice
from ..core.schemas import (
    CharacterCreate,
    SegmentRequest,
    SpeechRequest,
    VoiceAssignRequest,
)
from ..services.registry import CharacterRegistry
from ..services.segmenter import chunk, segment

router = APIRouter()


def get_session(request: Request):
    with request.app.state.session_factory() as session:
        yield session


def _voice_dict(voice: Voice) -> dict:
    return {
        "id": voice.id,
        "display_name": voice.display_name,
        "backend": voice.backend,
        "backend_voice_id": voice.backend_voice_id,
        "language": voice.language,
        "license": voice.license,
        "enabled": voice.enabled,
        "tags": voice.tags_json or {},
    }


def _character_dict(character: Character) -> dict:
    return {
        "id": character.id,
        "project_id": character.project_id,
        "canonical_name": character.canonical_name,
        "profile": character.profile_json or {},
        "confidence": round(character.confidence, 3),
        "evidence_count": character.evidence_count,
        "voice_id": character.voice_id,
        "locked": character.locked,
        "version": character.version,
        "locked_at": character.locked_at.isoformat() if character.locked_at else None,
    }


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
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return Response(content=audio, media_type="audio/wav")


@router.post("/v1/audio/speech")
def openai_speech(request: Request, req: SpeechRequest) -> Response:
    """OpenAI 兼容接口。支持 voice='character:<id>' 使用已锁定音色。"""
    service = request.app.state.service
    try:
        audio = service.synthesize(
            req.input,
            voice_id=req.voice,
            speed=req.speed,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    media_type = "audio/pcm" if req.response_format == "pcm" else "audio/wav"
    return Response(content=audio, media_type=media_type)


@router.get("/v1/voices")
def list_backend_voices(request: Request) -> dict:
    voices = request.app.state.service.list_voices()
    return {"object": "list", "data": [voice.model_dump() for voice in voices]}


@router.get("/api/voices")
def list_voices(session: Session = Depends(get_session)) -> dict:
    return {"items": [_voice_dict(v) for v in session.query(Voice).order_by(Voice.id).all()]}


@router.post("/api/voices/sync")
def sync_voices(request: Request, session: Session = Depends(get_session)) -> dict:
    voicebank = request.app.state.voicebank
    counts = {}
    for backend_id, backend in request.app.state.backends.items():
        counts[backend_id] = voicebank.sync_backend(session, backend)
    return {"synced": counts}


@router.get("/api/characters")
def list_characters(
    project_id: str | None = None,
    session: Session = Depends(get_session),
) -> dict:
    registry = CharacterRegistry(session)
    return {"items": [_character_dict(c) for c in registry.list(project_id)]}


@router.post("/api/characters")
def create_character(
    req: CharacterCreate,
    session: Session = Depends(get_session),
) -> dict:
    registry = CharacterRegistry(session)
    character = registry.upsert_character(
        req.project_id,
        req.canonical_name,
        profile=req.profile,
        alias=req.alias,
        evidence=req.evidence,
    )
    return _character_dict(character)


@router.post("/api/characters/{character_id}/confirm")
def confirm_character(
    character_id: str,
    req: VoiceAssignRequest,
    session: Session = Depends(get_session),
) -> dict:
    try:
        character = CharacterRegistry(session).confirm(character_id, req.voice_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _character_dict(character)


@router.post("/api/characters/{character_id}/revoice")
def revoice_character(
    character_id: str,
    req: VoiceAssignRequest,
    session: Session = Depends(get_session),
) -> dict:
    try:
        character = CharacterRegistry(session).revoice(
            character_id, req.voice_id, req.reason or "manual"
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _character_dict(character)


@router.post("/api/segment")
def segment_text(req: SegmentRequest) -> dict:
    drafts = segment(req.text)
    merged = chunk(drafts, req.max_chars)
    return {
        "items": [
            {"text": d.text, "kind": d.kind, "speaker_hint": d.speaker_hint}
            for d in merged
        ]
    }


@router.get("/api/cache/stats")
def cache_stats(request: Request) -> dict:
    return request.app.state.cache.stats()
