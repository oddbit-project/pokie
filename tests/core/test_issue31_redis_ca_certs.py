from pathlib import Path

from flask import Flask
from rick.base import Di, Container

from pokie.constants import DI_CONFIG, DI_FLASK, DI_RATE_LIMITER, DI_REDIS
from pokie.core.factories.rate_limiter import RateLimiterFactory
from pokie.core.factories.redis import RedisFactory

CA = "/etc/ssl/redis ca/ca#1&2.pem"


def _cfg(extra):
    cfg = {"redis_host": "redis.invalid", "redis_port": 6390}
    cfg.update(extra)
    di = Di()
    di.add(DI_CONFIG, Container(cfg))
    return di


def _redis_pool(extra):
    di = _cfg(extra)
    RedisFactory(di)
    return di.get(DI_REDIS).connection_pool


def _limiter_pool(extra):
    di = _cfg(
        {"rate_limit_default": "10/minute", "rate_limit_storage": "redis", **extra}
    )
    di.add(DI_FLASK, Flask(__name__))
    RateLimiterFactory(di)
    return di.get(DI_RATE_LIMITER)._storage.storage.connection_pool


class TestIssue31RedisCaCerts:
    def test_issue31_redis_factory_uses_ca_certs(self):
        pool = _redis_pool({"redis_ssl": "1", "redis_ssl_ca_certs": CA})
        assert pool.connection_kwargs.get("ssl_ca_certs") == CA

    def test_issue31_rate_limiter_uses_ca_certs(self):
        pool = _limiter_pool({"redis_ssl": "1", "redis_ssl_ca_certs": CA})
        assert pool.connection_kwargs.get("ssl_ca_certs") == CA

    def test_issue31_rate_limiter_uses_ca_certs_with_password(self):
        pool = _limiter_pool(
            {"redis_ssl": "1", "redis_ssl_ca_certs": CA, "redis_password": "p@ss"}
        )
        assert pool.connection_kwargs.get("ssl_ca_certs") == CA
        assert pool.connection_kwargs.get("password") == "p@ss"

    def test_issue31_rate_limiter_keeps_percent_in_ca_path(self):
        ca = "/etc/ssl/ca%41.pem"
        pool = _limiter_pool({"redis_ssl": "1", "redis_ssl_ca_certs": ca})
        assert pool.connection_kwargs.get("ssl_ca_certs") == ca

    def test_issue31_rate_limiter_accepts_path_object(self):
        pool = _limiter_pool({"redis_ssl": "1", "redis_ssl_ca_certs": Path(CA)})
        assert str(pool.connection_kwargs.get("ssl_ca_certs")) == CA

    def test_issue31_unset_ca_certs_keeps_defaults(self):
        assert (
            _redis_pool({"redis_ssl": "1"}).connection_kwargs.get("ssl_ca_certs")
            is None
        )
        assert (
            _limiter_pool({"redis_ssl": "1"}).connection_kwargs.get("ssl_ca_certs")
            is None
        )

    def test_issue31_ca_certs_ignored_without_tls(self):
        redis_pool = _redis_pool({"redis_ssl": "0", "redis_ssl_ca_certs": CA})
        limiter_pool = _limiter_pool({"redis_ssl": "0", "redis_ssl_ca_certs": CA})
        assert redis_pool.connection_class.__name__ == "Connection"
        assert redis_pool.connection_kwargs.get("ssl_ca_certs") is None
        assert limiter_pool.connection_class.__name__ == "Connection"
        assert limiter_pool.connection_kwargs.get("ssl_ca_certs") is None
