from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path

_registered_secrets: list[str] = []


def register_secret(value: str | None) -> None:
    if value and len(value) >= 8 and value not in _registered_secrets:
        _registered_secrets.append(value)


class SecretMaskFilter(logging.Filter):

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for secret in _registered_secrets:
            if secret in message:
                message = message.replace(secret, "***MASKED***")
        record.msg = message
        record.args = None
        return True


def setup_logging(level: str = "INFO", log_dir: Path | None = None) -> logging.Logger:
    log_dir = log_dir or Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger("visionai")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / "bot.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(SecretMaskFilter())
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    stream_handler.addFilter(SecretMaskFilter())
    root.addHandler(stream_handler)

    for noisy in ("aiogram.event", "aiogram.client.session", "asyncio", "aiosqlite"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    return root


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"visionai.{name}")
