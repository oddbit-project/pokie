import logging
from urllib.parse import quote

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from rick.base import Di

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

    storage_backend = cfg.get(CFG_RATE_LIMIT_STORAGE, "memory")

    storage_options = {}
    if storage_backend == "redis":
        host = cfg.get(CFG_REDIS_HOST, "localhost")
        port = int(cfg.get(CFG_REDIS_PORT, 6379))
        password = cfg.get(CFG_REDIS_PASSWORD, "")
        db = int(cfg.get(CFG_REDIS_DB, 0))
        ssl = str(cfg.get(CFG_REDIS_SSL, "1")).lower() in ("1", "true", "yes")
        scheme = "rediss" if ssl else "redis"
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
