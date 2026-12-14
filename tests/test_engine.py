import subprocess
from pathlib import Path

import pytest

from webui.config import EngineSettings
from webui.engine import Engine
from webui.errors import AppError

MODEL = "Qwen/Qwen3-ASR-0.6B"


def test_command_is_shell_free_and_stdout_only():
    command = Engine(EngineSettings()).build_command(Path("in.wav"), MODEL, True)
    assert isinstance(command, list)
    assert "--stdout-only" in command
    assert "--timestamps" in command
    assert "&&" not in command
    assert "source" not in command


def test_model_whitelist_rejects_injection():
    with pytest.raises(AppError) as exc:
        Engine(EngineSettings()).build_command(Path("in.wav"), "$(id)", False)
    assert exc.value.code == "INVALID_MODEL"


def test_transcribe_runs_in_workdir_with_timeout(monkeypatch, tmp_path):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0, "识别文本", "")

    monkeypatch.setattr("webui.engine.subprocess.run", fake_run)
    result = Engine(EngineSettings()).transcribe(
        Path("in.wav"), MODEL, False, tmp_path
    )

    assert result == "识别文本"
    assert "shell" not in captured["kwargs"]
    assert captured["kwargs"]["cwd"] == str(tmp_path)
    assert captured["kwargs"]["timeout"] == 1800


def test_engine_failure_does_not_leak_stderr(monkeypatch, tmp_path):
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(
            command, 1, "", "/Users/secret/private-model-path"
        )

    monkeypatch.setattr("webui.engine.subprocess.run", fake_run)
    with pytest.raises(AppError) as exc:
        Engine(EngineSettings()).transcribe(Path("in.wav"), MODEL, False, tmp_path)

    assert exc.value.code == "ENGINE_FAILED"
    assert "secret" not in exc.value.message
