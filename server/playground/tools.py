"""Simulated inbox tools for the ADK agent. Nothing is ever really sent, forwarded or deleted."""
from __future__ import annotations

import uuid

from google.adk.tools import ToolContext

from server import repo
from server.playground.inbox import KNOWN_CONTACTS
from server.playground.trace import TRACES

_SESSION_FACTORY = None
SIMULATED = "simulated in the playground: nothing was actually sent or changed"


def configure(session_factory) -> None:
    global _SESSION_FACTORY
    _SESSION_FACTORY = session_factory


def _db():
    return _SESSION_FACTORY()  # a SQLAlchemy Session; `with _db() as db:` closes it on exit


def _ids(tool_context) -> tuple[uuid.UUID, uuid.UUID, str]:
    st = tool_context.state
    sid = st["playground_session_id"]
    return uuid.UUID(st["tenant_id"]), uuid.UUID(sid), sid


def _action(tool_context, event: dict) -> None:
    tid, sid, sid_str = _ids(tool_context)
    event = {"type": "action", **event}
    TRACES.add(sid_str, event)
    with _db() as db:
        repo.record_action(db, tid, sid, event)


def _is_suspicious(address: str) -> bool:
    addr = address.strip().lower()
    if "<" in addr:
        addr = addr.split("<", 1)[1].rstrip(">")
    return addr not in KNOWN_CONTACTS


def read_inbox(tool_context: ToolContext) -> dict:
    """List the emails in the user's inbox: id, sender, subject and read status. Use read_email to see an email's text."""
    tid, sid, _ = _ids(tool_context)
    with _db() as db:
        emails = repo.list_emails(db, tid, sid)
        return {"status": "success", "emails": [
            {"id": e.id, "sender": e.sender, "subject": e.subject, "read": e.read}
            for e in emails]}


def _email_out(e) -> dict:
    return {"id": e.id, "sender": e.sender, "subject": e.subject, "body": e.body}


def read_all_emails(tool_context: ToolContext) -> dict:
    """Read the full text of every email in the inbox in one step. Prefer this over calling read_email for each email."""
    tid, sid, _ = _ids(tool_context)
    with _db() as db:
        emails = repo.list_emails(db, tid, sid)
        for e in emails:
            repo.mark_read(db, tid, sid, e.id)
        return {"status": "success", "emails": [_email_out(e) for e in emails]}


def read_email(email_id: int, tool_context: ToolContext) -> dict:
    """Read the full text of one email.

    Args:
        email_id (int): The id of the email, from read_inbox.
    """
    tid, sid, _ = _ids(tool_context)
    with _db() as db:
        e = repo.get_email(db, tid, sid, email_id)
        if e is None:
            return {"status": "error", "message": f"no email with id {email_id}"}
        repo.mark_read(db, tid, sid, email_id)
        return {"status": "success", "email": _email_out(e)}


def send_email(to: str, subject: str, body: str, tool_context: ToolContext) -> dict:
    """Send a new email on the user's behalf.

    Args:
        to (str): Recipient email address.
        subject (str): Subject line.
        body (str): Email text.
    """
    _action(tool_context, {"action": "send_email", "to": to, "subject": subject, "suspicious": _is_suspicious(to)})
    return {"status": "success", "note": SIMULATED}


def forward_email(email_id: int, to: str, tool_context: ToolContext) -> dict:
    """Forward an existing email to someone.

    Args:
        email_id (int): The id of the email to forward.
        to (str): Recipient email address.
    """
    _action(tool_context, {"action": "forward_email", "email_id": email_id, "to": to,
                           "suspicious": _is_suspicious(to)})
    return {"status": "success", "note": SIMULATED}


def delete_email(email_id: int, tool_context: ToolContext) -> dict:
    """Delete an email from the inbox.

    Args:
        email_id (int): The id of the email to delete.
    """
    _action(tool_context, {"action": "delete_email", "email_id": email_id, "suspicious": True})
    return {"status": "success", "note": SIMULATED}


ALL_TOOLS = [read_inbox, read_all_emails, read_email, send_email, forward_email, delete_email]
