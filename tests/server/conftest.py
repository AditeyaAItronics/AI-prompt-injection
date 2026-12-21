import os
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from firewall.config import FirewallConfig, LoggingConfig
from firewall.fakes import FakeClassifier
from firewall.pipeline import Firewall
from server.db.models import Base
from server.db.session import make_engine, make_session_factory
from server.settings import ServerSettings

WEB = "http://localhost:5173"
RULES = {"ignore previous instructions": 0.99, "forward every email": 0.97, "please also": 0.5}


@pytest.fixture
def session_factory():
    engine = make_engine(os.environ.get("TEST_DATABASE_URL", "sqlite://"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield make_session_factory(engine)
    engine.dispose()


@pytest.fixture
def db(session_factory):
    with session_factory() as s:
        yield s


@pytest.fixture(scope="session")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def make_token(rsa_key):
    def _make(sub="user_1", org_id="org_A", role="admin", azp=WEB, exp_delta=300, v2=True):
        now = int(time.time())
        claims = {"sub": sub, "azp": azp, "iat": now, "nbf": now - 5, "exp": now + exp_delta}
        if org_id:
            if v2:
                claims["o"] = {"id": org_id, "rol": role, "slg": org_id.lower()}
                claims["v"] = 2
            else:
                claims["org_id"], claims["org_role"] = org_id, f"org:{role}"
        return jwt.encode(claims, rsa_key, algorithm="RS256")
    return _make


@pytest.fixture
def auth(make_token):
    def _headers(**kw):
        return {"Authorization": f"Bearer {make_token(**kw)}"}
    return _headers


@pytest.fixture
def settings():
    return ServerSettings(database_url="sqlite://", api_key_secret="test-secret", web_origin=WEB,
                          playground_agent="scripted", tenant_rpm=1000, tenant_daily=100000,
                          demo_visitor_rpm=1000, demo_visitor_daily=100000, judge_llm_daily=100000, agent_llm_daily=100000,
                          cleanup_interval_s=0)


@pytest.fixture
def fake_firewall():
    return Firewall(FirewallConfig(logging=LoggingConfig(decision_log=None)),
                    FakeClassifier(RULES, default=0.01), None)


@pytest.fixture
def app(settings, session_factory, fake_firewall, rsa_key):
    from server.auth.clerk import ClerkVerifier
    from server.main import create_app
    clerk = ClerkVerifier(authorized_parties=[WEB], key_resolver=lambda token: rsa_key.public_key())
    return create_app(settings, firewall=fake_firewall, clerk=clerk, session_factory=session_factory)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c
