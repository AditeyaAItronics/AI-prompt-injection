import pytest

from server.auth.clerk import AuthError, ClerkVerifier

WEB = "http://localhost:5173"


@pytest.fixture
def verifier(rsa_key):
    return ClerkVerifier(authorized_parties=[WEB], key_resolver=lambda t: rsa_key.public_key())


def test_v2_org_claims(verifier, make_token):
    p = verifier.verify(make_token(sub="user_9", org_id="org_A", role="member"))
    assert (p.user_id, p.org_id, p.role) == ("user_9", "org_A", "member")


def test_v1_org_claims_fallback(verifier, make_token):
    p = verifier.verify(make_token(org_id="org_B", role="admin", v2=False))
    assert (p.org_id, p.role) == ("org_B", "admin")


def test_no_org(verifier, make_token):
    p = verifier.verify(make_token(org_id=None))
    assert p.org_id is None and p.role is None


@pytest.mark.parametrize("kw", [{"exp_delta": -60}, {"azp": "https://evil.example"}])
def test_rejects_expired_and_wrong_party(verifier, make_token, kw):
    with pytest.raises(AuthError):
        verifier.verify(make_token(**kw))


def test_rejects_wrong_signature(make_token):
    from cryptography.hazmat.primitives.asymmetric import rsa
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    v = ClerkVerifier(authorized_parties=[WEB], key_resolver=lambda t: other.public_key())
    with pytest.raises(AuthError):
        v.verify(make_token())


def test_dependencies_via_me_endpoint(client, auth):
    assert client.get("/app/me").status_code == 401
    assert client.get("/app/me", headers={"Authorization": "Bearer junk"}).status_code == 401
    r = client.get("/app/me", headers=auth(org_id=None))
    assert r.status_code == 403 and "organization" in r.json()["detail"]
    me = client.get("/app/me", headers=auth(org_id="org_A", role="member")).json()
    assert me["org_id"] == "org_A" and me["role"] == "member" and me["tenant_id"]
