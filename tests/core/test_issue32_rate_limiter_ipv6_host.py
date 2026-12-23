import pytest
from flask import Flask
from rick.base import Di, Container

from pokie.constants import DI_CONFIG, DI_FLASK, DI_RATE_LIMITER
from pokie.core.factories.rate_limiter import RateLimiterFactory


def _pool_kwargs(host, password=""):
    cfg = {
        "rate_limit_default": "10/minute",
        "rate_limit_storage": "redis",
        "redis_host": host,
        "redis_port": 6390,
        "redis_password": password,
        "redis_ssl": "0",
    }
    di = Di()
    di.add(DI_CONFIG, Container(cfg))
    di.add(DI_FLASK, Flask(__name__))
    try:
        RateLimiterFactory(di)
    except ValueError as e:
        pytest.fail("limiter rejected host {!r}: {}".format(host, e))
    return di.get(DI_RATE_LIMITER)._storage.storage.connection_pool.connection_kwargs


class TestIssue32RateLimiterIpv6Host:
    def test_issue32_ipv6_host_without_password(self):
        kw = _pool_kwargs("::1")
        assert (kw["host"], kw["port"]) == ("::1", 6390)

    def test_issue32_ipv6_host_with_password(self):
        kw = _pool_kwargs("fd00::10", password="p@ss")
        assert (kw["host"], kw["port"], kw["password"]) == ("fd00::10", 6390, "p@ss")

    @pytest.mark.parametrize("host", ["fe80::1%eth0", "fe80::1%10"])
    def test_issue32_ipv6_zone_id(self, host):
        kw = _pool_kwargs(host)
        assert (kw["host"], kw["port"]) == (host, 6390)

    def test_issue32_reserved_characters_not_misrouted(self):
        kw = _pool_kwargs("a@b", password="x")
        assert (kw["host"], kw["port"], kw["password"]) == ("a@b", 6390, "x")

    def test_issue32_hostname_and_ipv4_unchanged(self):
        assert _pool_kwargs("redis.invalid")["host"] == "redis.invalid"
        assert _pool_kwargs("10.0.0.5", password="x")["host"] == "10.0.0.5"

    def test_issue32_bracketed_ipv6_not_double_bracketed(self):
        kw = _pool_kwargs("[::1]")
        assert (kw["host"], kw["port"]) == ("::1", 6390)
