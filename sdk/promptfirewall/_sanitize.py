"""SDK-local helpers. A deliberate copy of the server's sanitize_strings: the SDK must not depend on the server."""
from typing import Any, Callable

UNAVAILABLE_NOTICE = "[firewall unavailable: tool output withheld for safety]"


def sanitize_strings(obj: Any, fn: Callable[[str], str], min_len: int = 20) -> Any:
    if isinstance(obj, str):
        return fn(obj) if len(obj) >= min_len else obj
    if isinstance(obj, dict):
        return {k: sanitize_strings(v, fn, min_len) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_strings(v, fn, min_len) for v in obj]
    return obj
