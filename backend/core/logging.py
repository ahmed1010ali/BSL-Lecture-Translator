"""Allowlisted JSON logs: no request bodies, query strings, secrets or raw exceptions."""

import json
import logging
from datetime import UTC, datetime

FIELDS = (
    "request_id",
    "method",
    "route",
    "status_code",
    "duration_ms",
    "service",
    "error_type",
    "task_id",
)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            # Only application events use static, developer-controlled event names.
            "event": str(record.msg) if record.name.startswith("core.") else "framework_event",
        }
        for field in FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info and record.exc_info[0]:
            payload["error_type"] = record.exc_info[0].__name__
        return json.dumps(payload, default=str)
