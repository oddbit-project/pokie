import pytest
from flask import Flask
from rick.base import Di, Container
from rick.resource.config import EnvironmentConfig

from pokie.config import PokieConfig
from pokie.constants import DI_CONFIG, DI_FLASK, DI_RATE_LIMITER, DI_REDIS
from pokie.core.factories.pgsql import pg_ssl_options
from pokie.core.factories.rate_limiter import RateLimiterFactory
from pokie.core.factories.redis import RedisFactory


def _di(extra):
    cfg = {"redis_host": "redis.invalid", "redis_port": 6390}
    cfg.update(extra)
    di = Di()
    di.add(DI_CONFIG, Container(cfg))
    return di


def _redis_tls(flag):
    di = _di({"redis_ssl": flag})
    RedisFactory(di)
    return di.get(DI_REDIS).connection_pool.connection_class.__name__ == "SSLConnection"


def _limiter_tls(flag):
    di = _di(
        {
            "redis_ssl": flag,
            "rate_limit_default": "10/minute",
            "rate_limit_storage": "redis",
        }
    )
    di.add(DI_FLASK, Flask(__name__))
    RateLimiterFactory(di)
    pool = di.get(DI_RATE_LIMITER)._storage.storage.connection_pool
    return pool.connection_class.__name__ == "SSLConnection"


def _pg_mode(flag):
    return pg_ssl_options(flag)["sslmode"]


def _ok(fn):
    def wrapped(flag):
        try:
            return fn(flag)
        except ValueError as e:
            pytest.fail("flag {!r} rejected: {}".format(flag, e))

    return wrapped


def _rejected(fn, flag):
    with pytest.raises(Exception) as exc:
        fn(flag)
    return exc.type is ValueError


def _env_cfg(monkeypatch, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)

    class Cfg(EnvironmentConfig, PokieConfig):
        pass

    return Cfg().build()


class TestIssue30StrictSslFlags:
    @pytest.mark.parametrize("flag", ["on", "On ", "YES"])
    def test_issue30_redis_accepts_on_yes(self, flag):
        assert _ok(_redis_tls)(flag) is True

    def test_issue30_redis_unknown_value_rejected(self):
        assert _rejected(_redis_tls, "enabled")

    @pytest.mark.parametrize("flag", ["on", " TRUE "])
    def test_issue30_limiter_accepts_on_true(self, flag):
        assert _ok(_limiter_tls)(flag) is True

    def test_issue30_limiter_unknown_value_rejected(self):
        assert _rejected(_limiter_tls, "enabled")

    @pytest.mark.parametrize("flag", ["on", "Yes"])
    def test_issue30_db_accepts_on_yes(self, flag):
        assert _ok(_pg_mode)(flag) == "require"

    def test_issue30_db_unknown_value_rejected(self):
        assert _rejected(_pg_mode, "enabled")

    def test_issue30_error_names_setting_and_valid_values(self):
        msgs = []
        for fn, flag in ((_redis_tls, "enabled"), (_pg_mode, "enabled")):
            with pytest.raises(Exception) as exc:
                fn(flag)
            msgs.append(str(exc.value))
        assert "REDIS_SSL" in msgs[0] and "DB_SSL" in msgs[1]
        assert all("1, true, yes, on, 0, false, no, off" in m for m in msgs)

    def test_issue30_db_unknown_value_rejected_with_sslmode(self):
        assert _rejected(lambda flag: pg_ssl_options(flag, "verify-full"), "enabled")

    def test_issue30_env_db_ssl_yes_enables_tls(self, monkeypatch):
        cfg = _env_cfg(monkeypatch, DB_SSL="yes")
        assert _ok(_pg_mode)(cfg.get("db_ssl")) == "require"

    def test_issue30_env_test_db_ssl_on_enables_tls(self, monkeypatch):
        cfg = _env_cfg(monkeypatch, TEST_DB_SSL="on")
        assert _ok(_pg_mode)(cfg.get("test_db_ssl")) == "require"

    def test_issue30_env_redis_ssl_on_enables_tls(self, monkeypatch):
        cfg = _env_cfg(monkeypatch, REDIS_SSL="on")
        assert _ok(_redis_tls)(cfg.get("redis_ssl")) is True

    def test_issue30_env_unknown_db_ssl_rejected(self, monkeypatch):
        cfg = _env_cfg(monkeypatch, DB_SSL="enabled")
        assert _rejected(_pg_mode, cfg.get("db_ssl"))

    # guards: values that already worked keep working
    @pytest.mark.parametrize("flag", ["0", "false", "No", "OFF", False, 0])
    def test_issue30_false_values_disable_tls(self, flag):
        assert _ok(_redis_tls)(flag) is False
        assert _ok(_limiter_tls)(flag) is False
        assert _ok(_pg_mode)(flag) == "disable"

    @pytest.mark.parametrize("flag", ["1", "true", "True", True, 1])
    def test_issue30_true_values_enable_tls(self, flag):
        assert _ok(_redis_tls)(flag) is True
        assert _ok(_limiter_tls)(flag) is True
        assert _ok(_pg_mode)(flag) == "require"

    def test_issue30_defaults(self, monkeypatch):
        for k in ("DB_SSL", "REDIS_SSL", "TEST_DB_SSL"):
            monkeypatch.delenv(k, raising=False)
        cfg = _env_cfg(monkeypatch)
        assert _ok(_pg_mode)(cfg.get("db_ssl")) == "require"
        assert _ok(_redis_tls)(cfg.get("redis_ssl")) is True
        assert _ok(_pg_mode)(cfg.get("test_db_ssl")) == "disable"

    def test_issue30_sslmode_still_overrides_flag(self):
        assert pg_ssl_options("0", "verify-full")["sslmode"] == "verify-full"
