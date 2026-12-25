from rick.base import Di
import redis

from pokie.util.flags import parse_flag

from pokie.constants import (
    CFG_REDIS_HOST,
    DI_CONFIG,
    CFG_REDIS_PORT,
    DI_REDIS,
    CFG_REDIS_PASSWORD,
    CFG_REDIS_DB,
    CFG_REDIS_SSL,
    CFG_REDIS_SSL_CA_CERTS,
)


def RedisFactory(_di: Di):
    """
    REDIS factory
    Note: The connection is only created when the resource is accessed on Di
    :param _di:
    :return:
    """

    @_di.register(DI_REDIS)
    def _factory(_di: Di):
        cfg = _di.get(DI_CONFIG)
        redis_cfg = {
            "host": cfg.get(CFG_REDIS_HOST, "localhost"),
            "port": int(cfg.get(CFG_REDIS_PORT, 6379)),
            "password": cfg.get(CFG_REDIS_PASSWORD, None),
            "db": int(cfg.get(CFG_REDIS_DB, 0)),
            "ssl": parse_flag(cfg.get(CFG_REDIS_SSL, "1"), "REDIS_SSL"),
        }
        ca_certs = cfg.get(CFG_REDIS_SSL_CA_CERTS, "")
        if ca_certs:
            # redis-py applies it only to TLS connections
            redis_cfg["ssl_ca_certs"] = ca_certs
        return redis.Redis(**redis_cfg)
