import io
import os
from pathlib import Path

from fastapi.testclient import TestClient

from webui import server

client = TestClient(server.app, base_url="http://127.0.0.1:8000")
MODEL = "Qwen/Qwen3-ASR-0.6B"


def _post_audio(filename="录音.wav", content=b"RIFFfake", model=MODEL, headers=None):
    return client.post(
        "/api/transcribe",
        data={"model": model, "with_timestamps": "false"},
        files={"file": (filename, io.BytesIO(content), "application/octet-stream")},
        headers=headers,
    )


def test_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_transcribe_leaves_no_files(monkeypatch):
    seen = {}

    def fake_transcribe(audio_path, model, with_timestamps, workdir):
        seen["workdir"] = workdir
        assert Path(workdir).exists()
        return "隐私回归测试文本"

    monkeypatch.setattr(server.engine, "transcribe", fake_transcribe)
    response = _post_audio()

    assert response.status_code == 200, response.text
    assert response.json()["text"] == "隐私回归测试文本"
    assert not seen["workdir"].exists()
    project_root = Path(__file__).resolve().parents[1]
    assert not str(seen["workdir"]).startswith(str(project_root))


def test_cross_origin_request_rejected():
    response = _post_audio(headers={"Origin": "http://evil.example"})
    assert response.status_code == 403
    assert response.json()["error_code"] == "FORBIDDEN_ORIGIN"


def test_non_local_host_rejected():
    response = client.get("/api/status", headers={"Host": "evil.example"})
    assert response.status_code == 403


def test_invalid_model_rejected():
    response = _post_audio(model="$(id)")
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_MODEL"


def test_invalid_extension_rejected():
    response = _post_audio(filename="payload.exe")
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_FILE"


def test_file_too_large_rejected(monkeypatch):
    monkeypatch.setattr(server.settings.upload, "max_bytes", 4)
    response = _post_audio(content=b"x" * 100)
    assert response.status_code == 413
    assert response.json()["error_code"] == "FILE_TOO_LARGE"


def test_logs_do_not_contain_transcript(monkeypatch):
    secret = "绝密转写内容XYZ"
    monkeypatch.setattr(server.engine, "transcribe", lambda *args, **kwargs: secret)

    response = _post_audio()
    assert response.status_code == 200

    log_file = Path(os.environ["MLXASR_LOG_DIR"]) / "server.log"
    content = log_file.read_text(encoding="utf-8")
    assert secret not in content
    assert '"event": "transcribe_success"' in content
