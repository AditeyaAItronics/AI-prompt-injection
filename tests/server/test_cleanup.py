from datetime import timedelta

from firewall.types import InspectRequest, InspectResponse, Verdict
from server import repo
from server.cleanup import run_once
from server.db.models import Decision, PlaygroundEmail, PlaygroundSession, utcnow


def test_cleanup_removes_expired_sessions_and_old_decisions(session_factory):
    with session_factory() as db:
        t = repo.get_demo_tenant(db)
        s = repo.get_or_create_playground_session(db, t.id, "anon", "old", 24)
        s.expires_at = utcnow() - timedelta(hours=1)
        keep = repo.get_or_create_playground_session(db, t.id, "anon", "new", 24)
        old = repo.record_decision(db, t.id, "api", InspectRequest(content="x"),
                                   InspectResponse(verdict=Verdict.PASS, sanitized_content="x", latency_ms=1), False)
        old.created_at = utcnow() - timedelta(days=31)
        db.commit()
    counts = run_once(session_factory)
    assert counts == {"sessions": 1, "decisions": 1}
    with session_factory() as db:
        assert db.query(PlaygroundSession).count() == 1
        assert db.query(PlaygroundEmail).filter_by(session_id=keep.id).count() == 5
        assert db.query(Decision).count() == 0


def test_app_startup_runs_cleanup_when_enabled(settings, session_factory, fake_firewall, monkeypatch):
    import threading

    from fastapi.testclient import TestClient

    from server import cleanup
    from server.main import create_app
    with session_factory() as db:
        t = repo.get_demo_tenant(db)
        s = repo.get_or_create_playground_session(db, t.id, "anon", "stale", 24)
        s.expires_at = utcnow() - timedelta(hours=1)
        db.commit()
    done, real = threading.Event(), cleanup.run_once

    def run_once(factory):
        try:
            return real(factory)
        finally:
            done.set()

    # wait on a signal, not by polling the DB: the test database is one shared in-memory SQLite
    # connection, and querying it while the worker thread deletes rows makes the test flaky
    monkeypatch.setattr(cleanup, "run_once", run_once)
    app = create_app(settings.model_copy(update={"cleanup_interval_s": 3600}), firewall=fake_firewall,
                     session_factory=session_factory)
    with TestClient(app):
        assert done.wait(5), "the cleanup loop did not run at startup"
    with session_factory() as db:
        assert db.query(PlaygroundSession).count() == 0
