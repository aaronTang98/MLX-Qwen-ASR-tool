"""MLX-Qwen3-ASR 本地 WebUI 后端：单机、离线、默认不留存用户数据。"""

from __future__ import annotations

import asyncio
import tempfile
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

try:
    from . import __version__
    from .config import Settings
    from .engine import Engine, model_available
    from .errors import AppError
    from .logging_config import log_event, setup_logging
except ImportError:  # 允许在项目根目录之外以脚本方式启动
    from config import Settings
    from engine import Engine, model_available
    from errors import AppError
    from logging_config import log_event, setup_logging

    __version__ = "0.4.0"

settings = Settings.load()
setup_logging(settings.logging)
engine = Engine(settings.engine)

app = FastAPI(title="MLX-Qwen3-ASR WebUI", description="本地语音识别 Web 界面")


class TranscribeResponse(BaseModel):
    success: bool
    text: str | None = None
    error: str | None = None
    error_code: str | None = None
    time_used: float = 0.0


def _error_response(error: AppError, time_used: float = 0.0) -> JSONResponse:
    return JSONResponse(
        status_code=error.status,
        content={
            "success": False,
            "error": error.message,
            "error_code": error.code,
            "time_used": time_used,
        },
    )


class LocalOriginMiddleware(BaseHTTPMiddleware):
    """防止外部网页借浏览器调用本机服务（DNS rebinding / CSRF）。"""

    def __init__(self, app: object, config: Settings) -> None:
        super().__init__(app)
        self.config = config

    async def dispatch(self, request, call_next):
        host = request.headers.get("host", "").split(":")[0].strip("[]").lower()
        origin = request.headers.get("origin")
        loopback = {"127.0.0.1", "localhost", "::1"}
        expected_origins = {
            f"http://127.0.0.1:{self.config.port}",
            f"http://localhost:{self.config.port}",
        }
        if host not in loopback or (origin and origin not in expected_origins):
            return _error_response(
                AppError("FORBIDDEN_ORIGIN", "本地服务拒绝跨站访问", 403)
            )
        return await call_next(request)


app.add_middleware(LocalOriginMiddleware, config=settings)


@app.get("/api/status")
async def get_status() -> dict:
    return {
        "success": True,
        "version": __version__,
        "models": {model: model_available(model) for model in settings.engine.allowed_models},
    }


@app.post("/api/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    model: str = Form("Qwen/Qwen3-ASR-0.6B"),
    with_timestamps: bool = Form(False),
):
    start = time.perf_counter()
    request_id = uuid.uuid4().hex[:12]

    def elapsed_ms() -> int:
        return int((time.perf_counter() - start) * 1000)

    try:
        if model not in settings.engine.allowed_models:
            raise AppError("INVALID_MODEL", "不支持的模型", 400)

        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in settings.upload.allowed_extensions:
            raise AppError("INVALID_FILE", "不支持的文件格式", 400)

        # 临时目录权限 0700；引擎也在此目录运行，任何意外输出都会随目录一并销毁。
        with tempfile.TemporaryDirectory(prefix="mlxasr-") as tmp:
            workdir = Path(tmp)
            audio_path = workdir / f"input{suffix}"
            total = 0
            with audio_path.open("wb") as out:
                while True:
                    chunk = await file.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > settings.upload.max_bytes:
                        raise AppError("FILE_TOO_LARGE", "文件超过大小限制", 413)
                    out.write(chunk)

            text = await asyncio.to_thread(
                engine.transcribe, audio_path, model, with_timestamps, workdir
            )

        duration = elapsed_ms()
        log_event(
            "transcribe_success",
            request_id=request_id,
            model=model,
            duration_ms=duration,
            bytes=total,
            status=200,
        )
        return TranscribeResponse(
            success=True,
            text=text,
            time_used=duration / 1000,
        )

    except AppError as error:
        duration = elapsed_ms()
        log_event(
            "transcribe_failed",
            request_id=request_id,
            model=model,
            duration_ms=duration,
            status=error.status,
            error_code=error.code,
        )
        return _error_response(error, duration / 1000)
    except Exception:
        duration = elapsed_ms()
        log_event(
            "transcribe_failed",
            request_id=request_id,
            model=model,
            duration_ms=duration,
            status=500,
            error_code="INTERNAL",
        )
        return _error_response(
            AppError("INTERNAL", "服务内部错误，请查看本地日志", 500),
            duration / 1000,
        )


static_dir = Path(__file__).resolve().parent / "static"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
