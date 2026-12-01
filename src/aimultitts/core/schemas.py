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


class CharacterCreate(BaseModel):
    project_id: str
    canonical_name: str
    profile: dict = Field(default_factory=dict)
    alias: str | None = None
    evidence: int = Field(default=1, ge=1)


class VoiceAssignRequest(BaseModel):
    voice_id: str = Field(min_length=1)
    reason: str | None = None


class SegmentRequest(BaseModel):
    text: str = Field(min_length=1)
    max_chars: int = Field(default=160, ge=40)
