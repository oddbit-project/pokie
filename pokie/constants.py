# Version
POKIE_VERSION = ["1", "3", "0"]


def get_version():
    return ".".join(POKIE_VERSION)


# Http Codes
HTTP_OK = 200
HTTP_BADREQ = 400
HTTP_NOAUTH = 401
HTTP_FORBIDDEN = 403
HTTP_NOT_FOUND = 404
HTTP_NOT_ALLOWED = 405
HTTP_INTERNAL_ERROR = 500

# DI Keys
DI_CONFIG = "config"  # config object
DI_FLASK = "app"  # flask application
DI_APP = "main"  # pokie application
DI_MODULES = "modules"  # module list
DI_SERVICES = "svc_manager"  # service manager
DI_DB = "db"  # database client
DI_REDIS = "redis"  # redis client
DI_CACHE = "cache"  # generic cache client
DI_EVENTS = "event_manager"  # event manager
DI_TTY = "tty"  # console writer
DI_SIGNAL = "signal"  # signal manager
DI_HTTP_ERROR_HANDLER = "http_error_handler"  # http exception manager

# Flask error Handler configuration
CFG_HTTP_ERROR_HANDLER = "http_error_handler"

# DB Configuration
CFG_DB_NAME = "db_name"
CFG_DB_HOST = "db_host"
CFG_DB_PORT = "db_port"
CFG_DB_USER = "db_user"
CFG_DB_PASSWORD = "db_password"
CFG_DB_SSL = "db_ssl"
CFG_DB_SSLMODE = "db_sslmode"
CFG_DB_SSLROOTCERT = "db_sslrootcert"
CFG_DB_MINPROCS = "db_minprocs"
CFG_DB_MAXPROCS = "db_maxprocs"

# Redis Configuration
CFG_REDIS_HOST = "redis_host"
CFG_REDIS_PORT = "redis_port"
CFG_REDIS_PASSWORD = "redis_password"
CFG_REDIS_DB = "redis_db"
CFG_REDIS_SSL = "redis_ssl"
CFG_REDIS_SSL_CA_CERTS = "redis_ssl_ca_certs"

# Auth Configuration
CFG_AUTH_SECRET = "auth_secret"


# default list size for DBGrid Operations
DEFAULT_LIST_SIZE = 100

# maximum list size for DBGrid Operations (upper bound for client-supplied limit)
MAX_LIST_SIZE = 1000
MAX_LIST_OFFSET = 2**63 - 1  # largest offset PostgreSQL accepts (bigint)


# unit testing constants
POKIE_NAMESPACE = "POKIE_NAMESPACE"
POKIE_APP = "POKIE_APP"
POKIE_FACTORY = "POKIE_FACTORY"

# Testing configuration
CFG_TEST_DB_NAME = "test_db_name"
CFG_TEST_DB_HOST = "test_db_host"
CFG_TEST_DB_PORT = "test_db_port"
CFG_TEST_DB_USER = "test_db_user"
CFG_TEST_DB_PASSWORD = "test_db_password"
CFG_TEST_DB_SSL = "test_db_ssl"
CFG_TEST_DB_SSLMODE = "test_db_sslmode"
CFG_TEST_DB_SSLROOTCERT = "test_db_sslrootcert"

CFG_TEST_MANAGE_DB = "test_manage_db"
CFG_TEST_SHARE_CTX = "test_share_ctx"
CFG_TEST_DB_REUSE = "test_db_reuse"
CFG_TEST_SKIP_MIGRATIONS = "test_skip_migrations"
CFG_TEST_SKIP_FIXTURES = "test_skip_fixtures"

# CORS Configuration
CFG_CORS_ORIGINS = "cors_origins"
CFG_CORS_METHODS = "cors_methods"
CFG_CORS_ALLOW_HEADERS = "cors_allow_headers"
CFG_CORS_EXPOSE_HEADERS = "cors_expose_headers"
CFG_CORS_MAX_AGE = "cors_max_age"

# Rate Limiting Configuration
CFG_RATE_LIMIT_DEFAULT = "rate_limit_default"
CFG_RATE_LIMIT_STORAGE = "rate_limit_storage"
DI_RATE_LIMITER = "rate_limiter"

# Default TTLs
TTL_1H = 3600
TTL_1D = 86400
