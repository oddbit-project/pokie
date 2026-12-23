import pytest
from flask import Flask
from rick.base import Di, Container

from pokie.constants import DI_CONFIG, DI_FLASK, DI_RATE_LIMITER
from pokie.core.factories.rate_limiter import RateLimiterFactory


def _build(storage, default_limit="10/minute"):
    cfg = {
        "rate_limit_default": default_limit,
        "redis_host": "redis.invalid",
        "redis_ssl": "0",
    }
    if storage is not None:
        cfg["rate_limit_storage"] = storage
    di = Di()
    di.add(DI_CONFIG, Container(cfg))
    di.add(DI_FLASK, Flask(__name__))
    RateLimiterFactory(di)
    return di


def _build_ok(storage, default_limit="10/minute"):
    try:
        return _build(storage, default_limit)
    except ValueError as e:
        pytest.fail("storage {!r} rejected: {}".format(storage, e))


def _storage(storage):
    return type(_build_ok(storage).get(DI_RATE_LIMITER)._storage).__name__


def _rejection_message(storage):
    with pytest.raises(Exception) as exc:
        _build(storage)
    assert exc.type is ValueError, exc.value
    return str(exc.value)


class TestIssue33RateLimitStorage:
    def test_issue33_storage_name_is_case_insensitive(self):
        assert _storage("Redis") == "RedisStorage"

    def test_issue33_storage_name_ignores_whitespace(self):
        assert _storage(" redis ") == "RedisStorage"

    def test_issue33_unknown_storage_rejected(self):
        assert "valid values: memory, redis" in _rejection_message("rediss")

    def test_issue33_unknown_storage_other_name_rejected(self):
        assert "valid values: memory, redis" in _rejection_message("memcached")

    def test_issue33_rejection_does_not_echo_value(self):
        assert "s3cret" not in _rejection_message("redis://:s3cret@redis.invalid:6379/0")

    def test_issue33_known_storages_unchanged(self):
        assert _storage("memory") == "MemoryStorage"
        assert _storage("redis") == "RedisStorage"

    def test_issue33_unset_storage_defaults_to_memory(self):
        assert _storage(None) == "MemoryStorage"

    def test_issue33_blank_storage_defaults_to_memory(self):
        assert _storage("  ") == "MemoryStorage"

    def test_issue33_disabled_limiter_ignores_storage(self):
        di = _build_ok("rediss", default_limit="")
        assert not di.has(DI_RATE_LIMITER)
