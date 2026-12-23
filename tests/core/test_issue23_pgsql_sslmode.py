import pytest
from rick.base import Di, Container

from pokie.constants import DI_CONFIG, DI_DB
from pokie.core.factories.pgsql import PgSqlFactory
from pokie.test.plugin import _db_connection

ROOTCERT = "/nonexistent/iss23-root.crt"


def _test_db(pokie_di):
    cfg = pokie_di.get(DI_CONFIG)
    return {
        "host": cfg.get("test_db_host"),
        "port": cfg.get("test_db_port"),
        "user": cfg.get("test_db_user"),
        "password": cfg.get("test_db_password"),
        "name": cfg.get("test_db_name"),
    }


def _factory_dsn(pokie_di, extra):
    db = _test_db(pokie_di)
    values = {
        "db_host": db["host"],
        "db_port": db["port"],
        "db_user": db["user"],
        "db_password": db["password"],
        "db_name": db["name"],
        "db_minprocs": 1,
        "db_maxprocs": 1,
    }
    values.update(extra)
    di = Di()
    di.add(DI_CONFIG, Container(values))
    PgSqlFactory(di)
    pool = di.get(DI_DB)
    try:
        with pool.connection() as conn:
            return conn.db.get_dsn_parameters()
    finally:
        pool.close()


class _App:
    def __init__(self, values):
        self.di = Di()
        self.di.add(DI_CONFIG, Container(values))


def _plugin_dsn(pokie_di, extra):
    db = _test_db(pokie_di)
    values = {
        "test_db_host": db["host"],
        "test_db_port": db["port"],
        "test_db_user": db["user"],
        "test_db_password": db["password"],
    }
    values.update(extra)
    conn = _db_connection(_App(values))
    try:
        return conn.db.get_dsn_parameters()
    finally:
        conn.close()


class TestIssue23PgSqlSslMode:
    def test_issue23_factory_uses_db_sslmode(self, pokie_di):
        dsn = _factory_dsn(pokie_di, {"db_ssl": "0", "db_sslmode": "allow"})
        assert dsn["sslmode"] == "allow"

    def test_issue23_factory_uses_db_sslrootcert(self, pokie_di):
        dsn = _factory_dsn(
            pokie_di, {"db_ssl": "0", "db_sslmode": "allow", "db_sslrootcert": ROOTCERT}
        )
        assert dsn.get("sslrootcert") == ROOTCERT

    def test_issue23_factory_rejects_invalid_sslmode(self, pokie_di):
        with pytest.raises(Exception) as exc:
            _factory_dsn(pokie_di, {"db_ssl": "0", "db_sslmode": "verify_full"})
        assert exc.type is ValueError

    def test_issue23_plugin_uses_test_db_sslmode(self, pokie_di):
        dsn = _plugin_dsn(
            pokie_di,
            {
                "test_db_ssl": "0",
                "test_db_sslmode": "allow",
                "test_db_sslrootcert": ROOTCERT,
            },
        )
        assert dsn["sslmode"] == "allow"
        assert dsn.get("sslrootcert") == ROOTCERT

    def test_issue23_plugin_rejects_invalid_test_db_sslmode(self, pokie_di):
        with pytest.raises(Exception) as exc:
            _plugin_dsn(pokie_di, {"test_db_ssl": "0", "test_db_sslmode": "verify_full"})
        assert exc.type is ValueError

    def test_issue23_factory_without_sslmode_keeps_db_ssl_mapping(self, pokie_di):
        dsn = _factory_dsn(pokie_di, {"db_ssl": "0", "db_sslmode": ""})
        assert dsn["sslmode"] == "disable"

    def test_issue23_plugin_without_sslmode_keeps_test_db_ssl_mapping(self, pokie_di):
        dsn = _plugin_dsn(pokie_di, {"test_db_ssl": "0"})
        assert dsn["sslmode"] == "disable"
