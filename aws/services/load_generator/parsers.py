import json

from constants import STREAM_DATA


def has_token(line: str) -> bool:
    """Tell if a stream line carries generated text, not only the role."""
    if not line.startswith(STREAM_DATA):
        return False
    try:
        delta = json.loads(line.removeprefix(STREAM_DATA))["choices"][0][
            "delta"
        ]
        return bool(delta.get("content") or delta.get("reasoning"))
    except ValueError, LookupError, TypeError, AttributeError:
        return False
