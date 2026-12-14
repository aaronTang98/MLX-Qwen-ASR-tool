import json

import pytest

from webui.config import Settings


def test_defaults_are_loopback():
    settings = Settings()
    assert settings.host in {"127.0.0.1", "localhost", "::1"}
    assert settings.port == 8000


def test_non_loopback_host_is_rejected(monkeypatch):
    monkeypatch.setenv("MLXASR_HOST", "0.0.0.0")
    with pytest.raises(ValueError):
        Settings.load()


def test_env_overrides_config_file(monkeypatch, tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"host": "127.0.0.1", "port": 9000}))
    monkeypatch.setenv("MLXASR_PORT", "8123")
    monkeypatch.delenv("MLXASR_HOST", raising=False)

    settings = Settings.load(config_path)
    assert settings.port == 8123


def test_unknown_config_keys_are_ignored(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps({"engine": {"timeout_seconds": 60, "unknown_key": 1}})
    )
    settings = Settings.load(config_path)
    assert settings.engine.timeout_seconds == 60
