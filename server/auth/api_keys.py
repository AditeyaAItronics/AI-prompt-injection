from __future__ import annotations

import hashlib
import hmac
import secrets

PREFIX = "pf_live_"


def generate_key() -> str:
    body = secrets.token_urlsafe(24)  # 24 bytes -> 32 URL-safe chars
    return PREFIX + body


def key_prefix(key: str) -> str:
    return key[len(PREFIX):len(PREFIX) + 8]


def hash_key(key: str, secret: str) -> str:
    return hmac.new(secret.encode(), key.encode(), hashlib.sha256).hexdigest()


def matches(key: str, stored_hash: str, secret: str) -> bool:
    return hmac.compare_digest(hash_key(key, secret), stored_hash)
