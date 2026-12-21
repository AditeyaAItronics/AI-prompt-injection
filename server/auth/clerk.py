"""Verify Clerk session tokens (RS256 JWTs) against Clerk's JWKS."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional

import jwt


class AuthError(Exception):
    pass


@dataclass(frozen=True)
class Principal:
    user_id: str
    org_id: Optional[str]
    role: Optional[str]  # "admin" | "member" | None


def _normalize_role(role: Optional[str]) -> Optional[str]:
    if not role:
        return None
    return role.split(":", 1)[1] if role.startswith("org:") else role


class ClerkVerifier:
    def __init__(self, jwks_url: Optional[str] = None, authorized_parties: Iterable[str] = (),
                 key_resolver: Optional[Callable[[str], object]] = None):
        self.authorized_parties = list(authorized_parties)
        if key_resolver is None:
            if not jwks_url:
                raise ValueError("jwks_url or key_resolver is required")
            client = jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)
            key_resolver = lambda token: client.get_signing_key_from_jwt(token).key  # noqa: E731
        self._resolve = key_resolver

    def verify(self, token: str) -> Principal:
        try:
            key = self._resolve(token)
            claims = jwt.decode(token, key, algorithms=["RS256"], leeway=5,
                                options={"require": ["exp", "sub"], "verify_aud": False})
        except Exception as e:  # bad signature, expired, JWKS unreachable with no cache, malformed
            raise AuthError(f"invalid session token: {type(e).__name__}") from e
        azp = claims.get("azp")
        if self.authorized_parties and azp and azp not in self.authorized_parties:
            raise AuthError("token issued for another origin")
        org = claims.get("o") or {}
        org_id = org.get("id") or claims.get("org_id")
        role = _normalize_role(org.get("rol") or claims.get("org_role"))
        return Principal(user_id=claims["sub"], org_id=org_id, role=role if org_id else None)
