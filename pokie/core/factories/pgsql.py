from rick.base import Di
from rick_db.backend.pg import PgConnectionPool

from pokie.config import PokieConfig
from pokie.constants import (
    CFG_DB_NAME,
    CFG_DB_HOST,
    CFG_DB_PORT,
    CFG_DB_USER,
    CFG_DB_PASSWORD,
    CFG_DB_SSL,
    CFG_DB_SSLMODE,
    CFG_DB_SSLROOTCERT,
    DI_DB,
    DI_CONFIG,
    CFG_DB_MINPROCS,
    CFG_DB_MAXPROCS,
)
from pokie.util.flags import parse_flag

PG_SSLMODES = ("disable", "allow", "prefer", "require", "verify-ca", "verify-full")


def pg_ssl_options(
    ssl, sslmode: str = None, sslrootcert: str = None, ssl_name: str = "DB_SSL"
) -> dict:
    """
    Build libpq TLS connection options
    :param ssl: boolean-like flag (see parse_flag), mapped to sslmode require/disable when sslmode is empty
    :param sslmode: optional libpq sslmode
    :param sslrootcert: optional path to the root CA certificate
    :param ssl_name: setting name of the flag, used in the error message
    :return: dict
    """
    # validated even when sslmode overrides it, so a misspelled flag is never silently ignored
    ssl = parse_flag(ssl, ssl_name)
    if sslmode:
        if sslmode not in PG_SSLMODES:
            raise ValueError(
                "invalid sslmode '{}'; valid values: {}".format(sslmode, ", ".join(PG_SSLMODES))
            )
    else:
        sslmode = "require" if ssl else "disable"
    result = {"sslmode": sslmode}
    # sslmode is always explicit (it overrides PGSSLMODE); sslrootcert is only passed when configured,
    # so libpq's root certificate defaults (PGSSLROOTCERT, ~/.postgresql/root.crt) still apply
    if sslrootcert:
        result["sslrootcert"] = sslrootcert
    return result


def PgSqlFactory(_di: Di):
    """
    PostgreSQL connection factory
    Note: The connection is only created when the resource is accessed on Di
    """

    @_di.register(DI_DB)
    def _factory(_di: Di):
        cfg = _di.get(DI_CONFIG)
        db_cfg = {
            "dbname": cfg.get(CFG_DB_NAME, "postgres"),
            "host": cfg.get(CFG_DB_HOST, "localhost"),
            "port": int(cfg.get(CFG_DB_PORT, 5432)),
            "user": cfg.get(CFG_DB_USER, "postgres"),
            "password": cfg.get(CFG_DB_PASSWORD, ""),
            "minconn": cfg.get(CFG_DB_MINPROCS, PokieConfig.DB_MINPROCS),
            "maxconn": cfg.get(CFG_DB_MAXPROCS, PokieConfig.DB_MAXPROCS),
            **pg_ssl_options(
                cfg.get(CFG_DB_SSL, "1"),
                cfg.get(CFG_DB_SSLMODE, ""),
                cfg.get(CFG_DB_SSLROOTCERT, ""),
            ),
        }
        return PgConnectionPool(**db_cfg)
