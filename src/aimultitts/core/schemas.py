from __future__ import annotations

from pydantic import BaseModel, Field


class VoiceInfo(BaseModel):
    id: str
    name: str
    language: str = "en"
    backend: str
    description: str | None = None


class SpeechRequest(BaseModel):
    model: str = "kitten-mini"
    voice: str | None = None
    input: str = Field(min_length=1)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    response_format: str = "wav"


class CharacterInfo(BaseModel):
    id: str
    canonical_name: str
    confidence: float
    evidence_count: int
    voice_id: str | None
    locked: bool
    version: int
