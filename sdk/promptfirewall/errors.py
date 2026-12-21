from typing import Optional


class FirewallError(Exception):
    """Base class for all SDK errors."""


class FirewallUnavailable(FirewallError):
    """Network failure or a 5xx from the firewall API."""


class FirewallAuthError(FirewallError):
    """401/403: missing, invalid or revoked API key."""


class FirewallRateLimited(FirewallError):
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after
