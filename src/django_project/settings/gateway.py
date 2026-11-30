from django_project.settings import env

# Upstream of real users
OPENROUTER_BASE_URL = env(
    "OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1"
)

# Upstream of load test users; empty: they get an error, never OpenRouter
MOCK_OPEN_ROUTER_BASE_URL = env("MOCK_OPEN_ROUTER_BASE_URL", default="")

# Our real OpenRouter key: the gateway swaps the client key for it
OPENROUTER_API_KEY = env("OPENROUTER_API_KEY", default="")

# One shared HTTP client per worker, long reads for slow models
UPSTREAM_CONNECT_TIMEOUT = env.float("UPSTREAM_CONNECT_TIMEOUT", default=10)
UPSTREAM_READ_TIMEOUT = env.float("UPSTREAM_READ_TIMEOUT", default=300)
UPSTREAM_MAX_CONNECTIONS = env.int("UPSTREAM_MAX_CONNECTIONS", default=1000)

# Long chats and base64 images go well past Django's 2.5 MB default
DATA_UPLOAD_MAX_MEMORY_SIZE = env.int(
    "DATA_UPLOAD_MAX_MEMORY_SIZE", default=50 * 1024 * 1024
)
