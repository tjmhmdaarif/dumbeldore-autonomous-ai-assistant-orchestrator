import pytest
from pydantic import ValidationError

from services.core.config import Settings


def test_defaults_ignore_env_file():
    settings = Settings(_env_file=None)
    assert settings.app_name == "dumbeldore-core"
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.version == "0.3.0"
    assert settings.docs_enabled is True


def test_port_must_be_in_range(monkeypatch):
    monkeypatch.setenv("CORE_PORT", "0")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_environment_literal(monkeypatch):
    monkeypatch.setenv("CORE_ENVIRONMENT", "production")
    assert Settings(_env_file=None).environment == "production"

    monkeypatch.setenv("CORE_ENVIRONMENT", "nope")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_log_level_literal(monkeypatch):
    monkeypatch.setenv("CORE_LOG_LEVEL", "DEBUG")
    assert Settings(_env_file=None).log_level == "DEBUG"

    monkeypatch.setenv("CORE_LOG_LEVEL", "VERBOSE")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
