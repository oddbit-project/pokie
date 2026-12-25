import pytest

from pokie.core.factories.pgsql import pg_ssl_options


class TestIssue23PgSslOptions:
    @pytest.mark.parametrize("mode", ["verify-ca", "verify-full"])
    def test_issue23_verify_modes_accepted(self, mode):
        try:
            options = pg_ssl_options("0", mode, "/etc/ssl/pg-ca.crt")
        except ValueError as e:
            pytest.fail("{} rejected: {}".format(mode, e))
        assert options == {
            "sslmode": mode,
            "sslrootcert": "/etc/ssl/pg-ca.crt",
        }

    def test_issue23_sslmode_overrides_ssl_enabled(self):
        assert pg_ssl_options("1", "allow")["sslmode"] == "allow"

    def test_issue23_sslrootcert_without_sslmode_keeps_require(self):
        assert pg_ssl_options("1", "", "/etc/ssl/pg-ca.crt") == {
            "sslmode": "require",
            "sslrootcert": "/etc/ssl/pg-ca.crt",
        }
