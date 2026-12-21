from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional


class AuthError(Exception):
    pass


@dataclass(frozen=True)
class Principal:
    user_id: str
    org_id: Optional[str]
    role: Optional[str]


class ClerkVerifier:
    def __init__(self, jwks_url: Optional[str] = None, authorized_parties: Iterable[str] = (),
                 key_resolver: Optional[Callable[[str], object]] = None):
        self.authorized_parties = list(authorized_parties)
        self._resolve = key_resolver
