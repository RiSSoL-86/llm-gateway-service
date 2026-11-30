from pathlib import Path

import environ
from split_settings.tools import include as settings_include
from split_settings.tools import optional

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
ENV_FILE = BASE_DIR / ".env"
if not ENV_FILE.exists():
    ENV_FILE = BASE_DIR / ".env.example"
environ.Env.read_env(ENV_FILE)

ENVIRONMENT = env("ENVIRONMENT")

ENVIRONMENT_LOCAL = "local"
ENVIRONMENT_DEV = "dev"
ENVIRONMENT_STAGE = "stage"
ENVIRONMENT_PROD = "production"
SUPPORTED_ENVIRONMENTS = {
    ENVIRONMENT_LOCAL,
    ENVIRONMENT_DEV,
    ENVIRONMENT_STAGE,
    ENVIRONMENT_PROD,
}

if ENVIRONMENT not in SUPPORTED_ENVIRONMENTS:
    raise ValueError(f"Unsupported environment: ENVIRONMENT={ENVIRONMENT}")

# Values exported by split settings modules and imported by later fragments.
AWS_REGION: str
DEBUG: bool
MIDDLEWARE: list[str]
MOCK_OPEN_ROUTER_BASE_URL: str
PROJECT_NAME: str

settings_include(
    "common.py",
    "installed_apps.py",
    "auth.py",
    "database.py",
    "redis.py",
    "email.py",
    "storage.py",
    "gateway.py",
    "logging.py",
    "tests.py",
    optional("local_settings.py"),
)
