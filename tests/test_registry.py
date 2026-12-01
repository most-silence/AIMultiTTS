import pytest

from aimultitts.services.registry import CharacterRegistry


def test_alias_merge_and_lock(session_factory) -> None:
    with session_factory() as session:
        registry = CharacterRegistry(session)
        character = registry.upsert_character(
            "project-1",
            "林黛玉",
            profile={"gender": "female"},
            alias="黛玉",
            evidence=3,
        )
        assert character.evidence_count == 3
        assert character.confidence == pytest.approx(0.3)

        same = registry.upsert_character("project-1", "黛玉", evidence=1)
        assert same.id == character.id
        assert same.evidence_count == 4

        registry.auto_assign(character.id, "fake:A")
        assert character.voice_id == "fake:A"
        assert character.locked is False

        registry.confirm(character.id, "fake:A")
        with pytest.raises(ValueError, match="已锁定"):
            registry.auto_assign(character.id, "fake:B")

        registry.confirm(character.id, "fake:A")
        assert character.locked is True
        assert registry.resolve_voice(character.id) == "fake:A"

        registry.revoice(character.id, "fake:B", reason="user request")
        assert character.voice_id == "fake:B"
        assert character.version == 2
        assert character.locked is True
