import psycopg2
import pytest

from tests.core.test_issue23_pgsql_sslmode import _plugin_dsn


class TestIssue38TestDbSslDefault:
    def test_issue38_claim1_no_test_db_ssl_connects_without_tls(self, pokie_di):
        # a config not built on PokieConfig: connection settings only, no test_db_ssl key
        try:
            dsn = _plugin_dsn(pokie_di, {})
        except psycopg2.OperationalError as e:
            pytest.fail("connection without test_db_ssl failed: {}".format(e))
        assert dsn["sslmode"] == "disable"

    def test_issue38_guard_explicit_test_db_ssl_still_requires_tls(self, pokie_di):
        try:
            dsn = _plugin_dsn(pokie_di, {"test_db_ssl": "1"})
        except psycopg2.OperationalError as e:
            # the server does not speak TLS, and the connection insisted on it
            assert "SSL" in str(e)
            return
        assert dsn["sslmode"] == "require"
