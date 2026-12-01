from __future__ import annotations

from sqlalchemy.orm import Session

from ..backends.base import TTSBackend
from ..core.models import Voice


class VoiceBank:
    """把 backend 的可用音色同步到数据库，并维护默认旁白音色。"""

    def __init__(
        self,
        narrator_voice_id: str = "narrator_default",
        narrator_backend_voice: str = "Eleanor",
    ):
        self.narrator_voice_id = narrator_voice_id
        self.narrator_backend_voice = narrator_backend_voice

    def sync_backend(
        self,
        session: Session,
        backend: TTSBackend,
        license_name: str = "Apache-2.0",
    ) -> int:
        count = 0
        for info in backend.voices():
            voice_id = f"{backend.backend_id}:{info.name}"
            row = session.get(Voice, voice_id)
            if row is None:
                session.add(
                    Voice(
                        id=voice_id,
                        display_name=info.name,
                        backend=backend.backend_id,
                        backend_voice_id=info.name,
                        language=info.language,
                        gender=None,
                        age_band=None,
                        tags_json={},
                        ref_audio_path=None,
                        ref_text=None,
                        license=license_name,
                        enabled=True,
                    )
                )
            else:
                row.display_name = info.name
                row.backend = backend.backend_id
                row.backend_voice_id = info.name
                row.language = info.language
                row.enabled = True
            count += 1

        narrator = session.get(Voice, self.narrator_voice_id)
        if narrator is None:
            session.add(
                Voice(
                    id=self.narrator_voice_id,
                    display_name="Default narrator",
                    backend=backend.backend_id,
                    backend_voice_id=self.narrator_backend_voice,
                    language="en",
                    tags_json={"role": "narrator"},
                    license=license_name,
                    enabled=True,
                )
            )
            count += 1

        session.commit()
        return count

    def ensure_narrator(
        self,
        session: Session,
        backend_id: str = "kitten-mini",
        license_name: str = "Apache-2.0",
    ) -> Voice:
        narrator = session.get(Voice, self.narrator_voice_id)
        if narrator is None:
            narrator = Voice(
                id=self.narrator_voice_id,
                display_name="Default narrator",
                backend=backend_id,
                backend_voice_id=self.narrator_backend_voice,
                language="en",
                tags_json={"role": "narrator"},
                license=license_name,
                enabled=True,
            )
            session.add(narrator)
            session.commit()
        return narrator

    @staticmethod
    def list_db_voices(session: Session) -> list[Voice]:
        return session.query(Voice).order_by(Voice.id).all()
