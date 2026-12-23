from flask import Flask
from rick.base import Di, Container

from pokie.constants import DI_CONFIG, DI_FLASK, DI_RATE_LIMITER
from pokie.core.factories.rate_limiter import RateLimiterFactory


def _pool(extra):
    cfg = {
        "rate_limit_default": "10/minute",
        "rate_limit_storage": "redis",
        "redis_host": "redis.invalid",
        "redis_port": 6390,
        "redis_db": 3,
    }
    cfg.update(extra)
    di = Di()
    di.add(DI_CONFIG, Container(cfg))
    di.add(DI_FLASK, Flask(__name__))
    RateLimiterFactory(di)
    return di.get(DI_RATE_LIMITER)._storage.storage.connection_pool


class TestIssue22RateLimiterRedisSsl:
    def test_issue22_ssl_enabled_with_password_uses_tls(self):
        pool = _pool({"redis_ssl": "1", "redis_password": "p@ss/word"})
        assert pool.connection_class.__name__ == "SSLConnection"

    def test_issue22_ssl_enabled_without_password_uses_tls(self):
        pool = _pool({"redis_ssl": True, "redis_password": ""})
        assert pool.connection_class.__name__ == "SSLConnection"

    def test_issue22_ssl_unset_defaults_to_tls(self):
        pool = _pool({"redis_password": "secret"})
        assert pool.connection_class.__name__ == "SSLConnection"

    def test_issue22_ssl_disabled_with_password_uses_plain(self):
        pool = _pool({"redis_ssl": "0", "redis_password": "p@ss/word"})
        assert pool.connection_class.__name__ == "Connection"

    def test_issue22_ssl_disabled_without_password_uses_plain(self):
        pool = _pool({"redis_ssl": False})
        assert pool.connection_class.__name__ == "Connection"

    def test_issue22_connection_parameters_preserved(self):
        pool = _pool({"redis_ssl": "yes", "redis_password": "p@ss/word"})
        kw = pool.connection_kwargs
        assert kw["host"] == "redis.invalid"
        assert kw["port"] == 6390
        assert kw["db"] == 3
        assert kw["password"] == "p@ss/word"
