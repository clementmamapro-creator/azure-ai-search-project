"""
Access audit log.

Every search writes one JSON line: who asked, with which groups, what was
returned. When APPLICATIONINSIGHTS_CONNECTION_STRING is set and the
`azure-monitor-opentelemetry` package is installed, the same lines are sent to
Application Insights, where they can be queried and alerted on.

Journal de surveillance : chaque recherche est tracée (qui, quels groupes,
quels documents renvoyés).
"""
import json
import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger("access_audit")
logger.setLevel(logging.INFO)

if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)

if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor(logger_name="access_audit")
    except ImportError:
        logger.warning("azure-monitor-opentelemetry not installed: audit stays local.")


def audit(event, user, **details):
    """Write one audit line. `event` examples: SEARCH_OK, ACCESS_DENIED, AUTH_FAILED."""
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "event": event,
        "user": user,
        **details,
    }
    level = logging.WARNING if event in ("ACCESS_DENIED", "AUTH_FAILED") else logging.INFO
    logger.log(level, json.dumps(entry, ensure_ascii=False))
    return entry
