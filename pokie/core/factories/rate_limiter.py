import logging
from urllib.parse import quote

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from rick.base import Di

from pokie.util.flags import parse_flag

from pokie.constants import (
    DI_CONFIG,
    DI_FLASK,
    DI_RATE_LIMITER,
    CFG_RATE_LIMIT_DEFAULT,
    CFG_RATE_LIMIT_STORAGE,
    CFG_REDIS_HOST,
    CFG_REDIS_PORT,
    CFG_REDIS_PASSWORD,
    CFG_REDIS_DB,
    CFG_REDIS_SSL,
    CFG_REDIS_SSL_CA_CERTS,
)

logger = logging.getLogger(__name__)


def RateLimiterFactory(_di: Di):
    """
    Flask-Limiter initialization factory
    Initializes rate limiting on the Flask application

    If RATE_LIMIT_DEFAULT is empty, the factory is a no-op.
    """
    cfg = _di.get(DI_CONFIG)
    app = _di.get(DI_FLASK)

    default_limit = cfg.get(CFG_RATE_LIMIT_DEFAULT, "")
    if not default_limit:
        return

    storage_cfg = cfg.get(CFG_RATE_LIMIT_STORAGE, "memory")
    storage_backend = str(storage_cfg or "").strip().lower() or "memory"
    if storage_backend not in ("memory", "redis"):
        # the value is not echoed: a mistyped storage URI may carry the Redis password
        raise ValueError(
            "invalid RATE_LIMIT_STORAGE; valid values: memory, redis "
            "(configure the Redis connection with the REDIS_* settings)"
        )

    storage_options = {}
    if storage_backend == "redis":
        host = cfg.get(CFG_REDIS_HOST, "localhost")
        port = int(cfg.get(CFG_REDIS_PORT, 6379))
        password = cfg.get(CFG_REDIS_PASSWORD, "")
        db = int(cfg.get(CFG_REDIS_DB, 0))
        ssl = parse_flag(cfg.get(CFG_REDIS_SSL, "1"), "REDIS_SSL")
        scheme = "rediss" if ssl else "redis"
        # RedisFactory takes the bare address; in a URI, reserved characters (an IPv6 zone id's
        # "%" included) must be quoted and an IPv6 literal bracketed
        host = quote(host, safe=":[]")
        if ":" in host and not host.startswith("["):
            host = "[{}]".format(host)
        if password:
            storage_uri = "{}://:{}@{}:{}/{}".format(
                scheme, quote(password, safe=""), host, port, db
            )
        else:
            storage_uri = "{}://{}:{}/{}".format(scheme, host, port, db)
        ca_certs = cfg.get(CFG_REDIS_SSL_CA_CERTS, "")
        if ca_certs and ssl:
            # passed to redis.from_url() as a keyword: no URI encoding involved
            storage_options["ssl_ca_certs"] = ca_certs
    else:
        storage_uri = "memory://"

    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=[default_limit],
        storage_uri=storage_uri,
        storage_options=storage_options,
    )

    _di.add(DI_RATE_LIMITER, limiter)
