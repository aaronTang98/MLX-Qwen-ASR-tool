"""配置层：默认值 < config.json < 环境变量，启动时校验。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


@dataclass
class EngineSettings:
    module: str = "mlx_qwen3_asr"
    default_model: str = "Qwen/Qwen3-ASR-0.6B"
    allowed_models: list[str] = field(
        default_factory=lambda: ["Qwen/Qwen3-ASR-0.6B", "Qwen/Qwen3-ASR-1.7B"]
    )
    timeout_seconds: int = 1800


@dataclass
class UploadSettings:
    max_bytes: int = 524288000
    allowed_extensions: list[str] = field(
        default_factory=lambda: [
            ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma",
            ".mp4", ".mov", ".avi", ".mkv", ".webm",
        ]
    )


@dataclass
class LoggingSettings:
    level: str = "INFO"
    dir: Path = field(default_factory=lambda: Path.home() / "mlx-qwen3-asr" / "logs")
    max_bytes: int = 10485760
    backup_count: int = 5


@dataclass
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    home_dir: Path = field(default_factory=lambda: Path.home() / "mlx-qwen3-asr")
    engine: EngineSettings = field(default_factory=EngineSettings)
    upload: UploadSettings = field(default_factory=UploadSettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    hf_endpoint: str = "https://hf-mirror.com"

    @classmethod
    def load(cls, config_path: Path | None = None) -> "Settings":
        raw: dict[str, Any] = {}
        path = config_path or PROJECT_ROOT / "config.json"
        if path.exists():
            with path.open(encoding="utf-8") as handle:
                raw = json.load(handle)

        def nested(name: str, target: type) -> Any:
            values = raw.get(name, {})
            names = {item.name for item in fields(target)}
            return target(**{k: v for k, v in values.items() if k in names})

        defaults = cls()
        settings = cls(
            host=raw.get("host", defaults.host),
            port=int(raw.get("port", defaults.port)),
            home_dir=Path(raw.get("home_dir", str(defaults.home_dir))).expanduser(),
            engine=nested("engine", EngineSettings),
            upload=nested("upload", UploadSettings),
            logging=nested("logging", LoggingSettings),
            hf_endpoint=raw.get("hf_endpoint", defaults.hf_endpoint),
        )
        settings.logging.dir = Path(settings.logging.dir).expanduser()

        overrides = {
            "host": ("MLXASR_HOST", str),
            "port": ("MLXASR_PORT", int),
            "hf_endpoint": ("MLXASR_HF_ENDPOINT", str),
        }
        for attr, (env_name, cast) in overrides.items():
            if env_name in os.environ:
                setattr(settings, attr, cast(os.environ[env_name]))
        if "MLXASR_HOME" in os.environ:
            settings.home_dir = Path(os.environ["MLXASR_HOME"]).expanduser()
        if "MLXASR_LOG_DIR" in os.environ:
            settings.logging.dir = Path(os.environ["MLXASR_LOG_DIR"]).expanduser()
        if "MLXASR_LOG_LEVEL" in os.environ:
            settings.logging.level = os.environ["MLXASR_LOG_LEVEL"]
        if "MLXASR_MAX_UPLOAD_BYTES" in os.environ:
            settings.upload.max_bytes = int(os.environ["MLXASR_MAX_UPLOAD_BYTES"])
        if "MLXASR_TIMEOUT" in os.environ:
            settings.engine.timeout_seconds = int(os.environ["MLXASR_TIMEOUT"])

        settings.validate()
        return settings

    def validate(self) -> None:
        if self.host not in ALLOWED_HOSTS:
            raise ValueError("服务只能绑定本地回环地址，禁止局域网或公网访问")
        if not 1 <= self.port <= 65535:
            raise ValueError("端口必须在 1-65535 范围内")
        if self.upload.max_bytes <= 0:
            raise ValueError("上传大小限制必须为正数")
        if not self.upload.allowed_extensions:
            raise ValueError("必须配置允许的文件扩展名")
        if self.engine.timeout_seconds <= 0:
            raise ValueError("识别超时时间必须为正数")
        if not self.engine.allowed_models:
            raise ValueError("必须配置允许的模型白名单")
        if self.engine.default_model not in self.engine.allowed_models:
            raise ValueError("默认模型必须位于模型白名单中")
