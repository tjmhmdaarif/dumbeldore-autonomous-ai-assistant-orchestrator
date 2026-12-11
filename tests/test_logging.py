import io
import json
import logging

import pytest

from services.core.logging import JsonFormatter, setup_logging


@pytest.fixture
def isolated_root_logging():
    root = logging.getLogger()
    old_level = root.level
    old_handlers = root.handlers[:]
    yield root
    root.handlers = old_handlers
    root.setLevel(old_level)


def test_json_formatter_includes_expected_fields():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("dumbeldore.core.test")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    try:
        logger.info("hello %s", "world")
    finally:
        logger.handlers.clear()

    payload = json.loads(stream.getvalue().strip())
    assert payload["message"] == "hello world"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "dumbeldore.core.test"
    assert "ts" in payload


def test_setup_logging_sets_levels_without_duplicate_handlers(isolated_root_logging):
    root = isolated_root_logging
    logger = setup_logging("DEBUG")

    assert root.level == logging.DEBUG
    assert logger.level == logging.DEBUG

    setup_logging("WARNING")
    assert root.level == logging.WARNING

    core_handlers = [
        handler
        for handler in root.handlers
        if getattr(handler, "_dumbeldore_core_handler", False)
    ]
    assert len(core_handlers) == 1
