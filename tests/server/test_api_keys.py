import re

from server import repo
from server.auth.api_keys import generate_key, hash_key, key_prefix

S = "test-secret"


def test_key_format_prefix_and_hash():
    k = generate_key()
    assert re.fullmatch(r"pf_live_[A-Za-z0-9_-]{32}", k)
    assert key_prefix(k) == k[8:16]
    assert hash_key(k, S) == hash_key(k, S) and hash_key(k, S) != hash_key(k, "other")
    assert generate_key() != k


def test_create_find_revoke(db):
    t = repo.get_or_create_tenant_for_org(db, "org_A")
    row, plain = repo.create_api_key(db, t.id, "ci", "user_1", S)
    assert plain.startswith("pf_live_") and row.key_hash != plain
    assert repo.find_tenant_id_for_key(db, plain, S) == t.id
    tampered = plain[:-1] + ("x" if plain[-1] != "x" else "y")
    assert repo.find_tenant_id_for_key(db, tampered, S) is None
    assert repo.find_tenant_id_for_key(db, "garbage", S) is None
    assert repo.revoke_api_key(db, t.id, row.id) is True
    assert repo.find_tenant_id_for_key(db, plain, S) is None


def test_keys_are_tenant_scoped(db):
    a = repo.get_or_create_tenant_for_org(db, "org_A")
    b = repo.get_or_create_tenant_for_org(db, "org_B")
    row, _ = repo.create_api_key(db, a.id, "k", "u", S)
    assert repo.list_api_keys(db, b.id) == []
    assert repo.revoke_api_key(db, b.id, row.id) is False
    assert [k.id for k in repo.list_api_keys(db, a.id)] == [row.id]
