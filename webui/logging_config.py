"""结构化日志：只记录元数据，绝不记录音频、转写正文或用户路径。"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler

try:
    from .config import LoggingSettings
except ImportError:
    from config import LoggingSettings

_LOGGER = logging.getLogger("mlxasr")
_CONFIGURED = False
_ALLOWED_FIELDS = {
    "event", "request_id", "model", "duration_ms", "bytes",
    "status", "error_code", "port",
}


def setup_logging(cfg: LoggingSettings) -> logging.Logger:
    global _CONFIGURED
    if _CONFIGURED:
        return _LOGGER

    cfg.dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    handler = RotatingFileHandler(
        cfg.dir / "server.log",
        maxBytes=cfg.max_bytes,
        backupCount=cfg.backup_count,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    _LOGGER.setLevel(getattr(logging, cfg.level.upper(), logging.INFO))
    _LOGGER.addHandler(handler)
    _LOGGER.propagate = False
    _CONFIGURED = True
    return _LOGGER


def log_event(event: str, **fields: object) -> None:
    payload: dict[str, object] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
    }
    for key, value in fields.items():
        if key in _ALLOWED_FIELDS:
            payload[key] = value
    _LOGGER.info(json.dumps(payload, ensure_ascii=False))
