"""Tenant API keys (only HMAC hashes are stored)."""
from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.auth.api_keys import PREFIX, generate_key, hash_key, key_prefix, matches
from server.db.models import ApiKey, utcnow


def create_api_key(db: Session, tenant_id: uuid.UUID, name: str, created_by: str, secret: str) -> tuple[ApiKey, str]:
    plain = generate_key()
    row = ApiKey(tenant_id=tenant_id, name=name[:100] or "key", prefix=key_prefix(plain),
                 key_hash=hash_key(plain, secret), created_by=created_by)
    db.add(row)
    db.commit()
    return row, plain


def list_api_keys(db: Session, tenant_id: uuid.UUID) -> list[ApiKey]:
    return list(db.scalars(select(ApiKey).where(ApiKey.tenant_id == tenant_id).order_by(ApiKey.created_at.desc())))


def revoke_api_key(db: Session, tenant_id: uuid.UUID, key_id: uuid.UUID) -> bool:
    row = db.scalar(select(ApiKey).where(ApiKey.id == key_id, ApiKey.tenant_id == tenant_id))
    if row is None:
        return False
    row.revoked_at = row.revoked_at or utcnow()
    db.commit()
    return True


def find_tenant_id_for_key(db: Session, plaintext: str, secret: str) -> Optional[uuid.UUID]:
    if not plaintext.startswith(PREFIX):
        return None
    row = db.scalar(select(ApiKey).where(ApiKey.prefix == key_prefix(plaintext)))
    if row is None or row.revoked_at is not None or not matches(plaintext, row.key_hash, secret):
        return None
    row.last_used_at = utcnow()
    db.commit()
    return row.tenant_id
