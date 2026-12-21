"""The ONLY data-access layer. Every function touching tenant data takes tenant_id.
Exceptions: find_tenant_id_for_key (it looks a tenant UP from an API key) and cleanup_expired (system-wide retention).

Split by area into submodules; everything is re-exported here, so callers use `from server import repo`."""
from server.repo.decisions import (FEEDBACK_KINDS, get_decision, list_decisions, record_decision, set_feedback,
                                   stats)
from server.repo.keys import create_api_key, find_tenant_id_for_key, list_api_keys, revoke_api_key
from server.repo.playground import (add_email, get_email, get_or_create_playground_session, list_emails, mark_read,
                                    record_action, reset_playground)
from server.repo.retention import cleanup_expired
from server.repo.tenants import (SETTINGS_FIELDS, get_demo_tenant, get_or_create_tenant_for_org, get_settings,
                                 update_settings)
from server.repo.usage import get_usage, increment_usage

__all__ = [
    "FEEDBACK_KINDS", "SETTINGS_FIELDS",
    "get_demo_tenant", "get_or_create_tenant_for_org", "get_settings", "update_settings",
    "record_decision", "list_decisions", "get_decision", "set_feedback", "stats",
    "get_usage", "increment_usage",
    "create_api_key", "list_api_keys", "revoke_api_key", "find_tenant_id_for_key",
    "get_or_create_playground_session", "list_emails", "get_email", "add_email", "mark_read",
    "record_action", "reset_playground",
    "cleanup_expired",
]
