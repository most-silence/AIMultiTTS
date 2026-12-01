import pytest

from aimultitts.core.config import Settings
from aimultitts.services.cache import AudioCache
from aimultitts.services.gateway import GatewayService
from aimultitts.services.registry import CharacterRegistry
from tests.conftest import FakeBackend


def test_cache_key_is_stable() -> None:
    key1 = GatewayService.cache_key("hello", "fake:A", 1.0, None, "fake", 1)
    key2 = GatewayService.cache_key("hello", "fake:A", 1.0, None, "fake", 1)
    key3 = GatewayService.cache_key("hello", "fake:B", 1.0, None, "fake", 1)
    assert key1 == key2
    assert key1 != key3


def test_character_voice_resolution_and_cache(session_factory, tmp_path) -> None:
    settings = Settings(cache_dir=str(tmp_path / "cache"), cache_max_size_mb=16)
    cache = AudioCache(settings.cache_dir, settings.cache_max_size_mb)
    gateway = GatewayService(settings, {"fake": FakeBackend()}, cache, session_factory)

    with session_factory() as session:
        registry = CharacterRegistry(session)
        locked = registry.upsert_character("p1", "锁定角色")
        registry.confirm(locked.id, "fake:A")
        locked_id = locked.id

        pending = registry.upsert_character("p1", "未确认角色")
        pending_id = pending.id

    first = gateway.synthesize("你好", voice_id=f"character:{locked_id}")
    second = gateway.synthesize("你好", voice_id="fake:A")
    assert first == second
    assert cache.stats()["count"] == 1
    key = GatewayService.cache_key("你好", "fake:A", 1.0, None, "fake", 1)
    assert cache.get(key) is not None

    with pytest.raises(ValueError, match="未确认"):
        gateway.synthesize("你好", voice_id=f"character:{pending_id}")
