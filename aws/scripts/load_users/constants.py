from typing import Final

MAX_USERS: Final = 10000
DEFAULT_USERS: Final = 1000

GATEWAY_SERVICE: Final = "llm-gateway-service"
COMMAND_TIMEOUT_SECONDS: Final = 600
WAIT_SECONDS: Final = COMMAND_TIMEOUT_SECONDS + 120
POLL_SECONDS: Final = 2.0

SUCCESS: Final = "Success"
RUNNING_STATUSES: Final = frozenset(
    {"Pending", "InProgress", "Delayed", "Cancelling"}
)
