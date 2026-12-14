"""引擎适配层：隔离上游 CLI 契约，不使用 shell，不写默认输出目录。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

try:
    from .config import EngineSettings
    from .errors import AppError
except ImportError:
    from config import EngineSettings
    from errors import AppError


def model_available(model: str) -> bool:
    """检查模型缓存的 snapshot 目录，不暴露具体路径。"""
    slug = "models--" + model.replace("/", "--")
    snapshots = Path.home() / ".cache" / "huggingface" / "hub" / slug / "snapshots"
    return snapshots.is_dir() and any(snapshots.iterdir())


class Engine:
    def __init__(self, settings: EngineSettings) -> None:
        self.settings = settings

    def build_command(
        self, audio_path: Path, model: str, with_timestamps: bool
    ) -> list[str]:
        if model not in self.settings.allowed_models:
            raise AppError("INVALID_MODEL", "不支持的模型", 400)
        cmd = [
            sys.executable, "-m", self.settings.module,
            "--model", model, "--stdout-only",
        ]
        if with_timestamps:
            cmd.append("--timestamps")
        cmd.append(str(audio_path))
        return cmd

    def transcribe(
        self,
        audio_path: Path,
        model: str,
        with_timestamps: bool,
        workdir: Path,
    ) -> str:
        cmd = self.build_command(audio_path, model, with_timestamps)
        try:
            result = subprocess.run(
                cmd,
                cwd=str(workdir),
                capture_output=True,
                text=True,
                timeout=self.settings.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise AppError("ENGINE_TIMEOUT", "识别超时，请重试", 504)
        except OSError:
            raise AppError("ENGINE_UNAVAILABLE", "识别引擎不可用", 500)

        if result.returncode != 0:
            raise AppError("ENGINE_FAILED", "识别失败，请检查模型与音频文件", 500)

        text = result.stdout.strip()
        if not text:
            raise AppError("EMPTY_RESULT", "未获得识别结果", 500)
        return text
