from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from ..core.models import Alias, Character, Project, VoiceAssignment


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class CharacterRegistry:
    """角色档案、别名、音色绑定与锁定状态机。"""

    def __init__(self, session: Session):
        self.session = session

    def ensure_project(self, project_id: str, title: str | None = None) -> Project:
        project = self.session.get(Project, project_id)
        if project is None:
            project = Project(id=project_id, title=title or project_id)
            self.session.add(project)
            self.session.commit()
        return project

    def _find_by_alias(self, alias: str) -> Character | None:
        row = self.session.query(Alias).filter(Alias.alias == alias).first()
        return self.session.get(Character, row.character_id) if row else None

    def upsert_character(
        self,
        project_id: str,
        canonical_name: str,
        profile: dict | None = None,
        alias: str | None = None,
        evidence: int = 1,
    ) -> Character:
        self.ensure_project(project_id)
        character = (
            self.session.query(Character)
            .filter(
                Character.project_id == project_id,
                Character.canonical_name == canonical_name,
            )
            .first()
        )
        if character is None:
            character = self._find_by_alias(alias or canonical_name)

        if character is None:
            character = Character(
                id=uuid4().hex[:16],
                project_id=project_id,
                canonical_name=canonical_name,
                profile_json=dict(profile or {}),
                confidence=0.0,
                evidence_count=0,
                voice_id=None,
                locked=False,
                version=1,
            )
            self.session.add(character)
        else:
            merged = dict(character.profile_json or {})
            merged.update(profile or {})
            character.profile_json = merged

        if alias and not self.session.query(Alias).filter(
            Alias.character_id == character.id, Alias.alias == alias
        ).first():
            self.session.add(
                Alias(character_id=character.id, alias=alias, confidence=0.5)
            )

        character.confidence = min(1.0, character.confidence + 0.1 * evidence)
        character.evidence_count += evidence
        character.updated_at = _now()
        self.session.commit()
        return character

    def auto_assign(self, character_id: str, voice_id: str) -> Character:
        character = self._require(character_id)
        if character.locked:
            raise ValueError("角色音色已锁定，自动流程不可修改")
        character.voice_id = voice_id
        self.session.add(
            VoiceAssignment(
                character_id=character.id,
                voice_id=voice_id,
                version=character.version,
                reason="auto",
            )
        )
        self.session.commit()
        return character

    def confirm(self, character_id: str, voice_id: str) -> Character:
        character = self._require(character_id)
        character.voice_id = voice_id
        character.locked = True
        character.locked_at = _now()
        character.updated_at = _now()
        self.session.add(
            VoiceAssignment(
                character_id=character.id,
                voice_id=voice_id,
                version=character.version,
                reason="confirm",
            )
        )
        self.session.commit()
        return character

    def revoice(self, character_id: str, voice_id: str, reason: str = "manual") -> Character:
        character = self._require(character_id)
        character.voice_id = voice_id
        character.version += 1
        character.locked = True
        character.locked_at = _now()
        character.updated_at = _now()
        self.session.add(
            VoiceAssignment(
                character_id=character.id,
                voice_id=voice_id,
                version=character.version,
                reason=reason,
            )
        )
        self.session.commit()
        return character

    def resolve_voice(self, character_id: str) -> str:
        character = self._require(character_id)
        if not character.locked or not character.voice_id:
            raise ValueError("角色音色未确认，请显式 confirm")
        return character.voice_id

    def list(self, project_id: str | None = None) -> list[Character]:
        query = self.session.query(Character)
        if project_id:
            query = query.filter(Character.project_id == project_id)
        return query.order_by(Character.canonical_name).all()

    def get(self, character_id: str) -> Character | None:
        return self.session.get(Character, character_id)

    def _require(self, character_id: str) -> Character:
        character = self.session.get(Character, character_id)
        if character is None:
            raise LookupError(f"角色不存在: {character_id}")
        return character
