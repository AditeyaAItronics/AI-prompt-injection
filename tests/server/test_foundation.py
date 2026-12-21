from server.db.models import Tenant
from server.db.session import normalize_url
from server.settings import ServerSettings


def test_normalize_url_for_railway_and_local():
    assert normalize_url("postgres://u:p@h:5432/d") == "postgresql+psycopg://u:p@h:5432/d"
    assert normalize_url("postgresql://u:p@h/d") == "postgresql+psycopg://u:p@h/d"
    assert normalize_url("postgresql+psycopg://x") == "postgresql+psycopg://x"
    assert normalize_url("sqlite://") == "sqlite://"


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://a:b@c/d")
    monkeypatch.setenv("CLERK_AUTHORIZED_PARTIES", "https://a.app, https://b.app")
    monkeypatch.setenv("TENANT_RPM", "5")
    s = ServerSettings.from_env()
    assert s.database_url == "postgres://a:b@c/d"
    assert s.clerk_authorized_parties == ["https://a.app", "https://b.app"]
    assert s.tenant_rpm == 5


def test_models_roundtrip(db):
    db.add(Tenant(clerk_org_id="org_X", name="X"))
    db.commit()
    assert db.query(Tenant).filter_by(clerk_org_id="org_X").one().plan == "free"


def test_health_and_demo_tenant_bootstrap(client, session_factory):
    assert client.get("/health").json()["status"] in ("ok", "degraded")
    with session_factory() as s:
        assert s.query(Tenant).filter_by(is_demo=True).count() == 1
