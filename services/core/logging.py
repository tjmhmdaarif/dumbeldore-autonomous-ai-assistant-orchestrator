"""Logging for the Dumbeldore core service (Day 3).

Emits compact JSON lines to stdout. The service has no secret fields yet; callers
should not put secrets into log messages.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Format records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure the root logger once and return the core logger."""
    root = logging.getLogger()
    core_logger = logging.getLogger("dumbeldore.core")

    if not any(
        getattr(handler, "_dumbeldore_core_handler", False)
        for handler in root.handlers
    ):
        handler = logging.StreamHandler(sys.stdout)
        handler._dumbeldore_core_handler = True  # type: ignore[attr-defined]
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)

    root.setLevel(level.upper())
    core_logger.setLevel(level.upper())
    core_logger.propagate = True
    return core_logger
