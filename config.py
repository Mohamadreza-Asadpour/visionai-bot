from __future__ import annotations

import re
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # all of these can be overridden from .env
    bot_token: str = ""
    # string like "123,456", parsed in admin_id_list
    admin_ids: str = ""

    vision_provider: str = "openai"
    vision_api_url: str = ""
    vision_api_key: str = ""
    vision_model: str = ""
    vision_timeout: int = 90
    vision_max_tokens: int = 1200

    database_url: str = "sqlite:///data/visionai.db"
    temp_dir: Path = Path("temp")
    log_dir: Path = Path("logs")

    max_image_size_mb: int = 20
    max_image_dimension: int = 2400
    rate_limit_per_minute: int = 20
    # 0 = no limit
    max_daily_requests: int = 0

    yolo_model: str = "yolov8n.pt"
    yolo_confidence: float = 0.35
    ocr_engine: str = "auto"
    tesseract_langs: str = "fas+eng"

    default_language: str = "en"
    log_level: str = "INFO"

    @property
    def admin_id_list(self) -> list[int]:
        ids: list[int] = []
        for part in self.admin_ids.replace(";", ",").split(","):
            part = part.strip()
            if part.isdigit():
                ids.append(int(part))
        return ids

    def is_admin(self, user_id: int | None) -> bool:
        return bool(user_id) and user_id in self.admin_id_list

    @property
    # only sqlite is handled here for now
    def database_path(self) -> Path:
        url = re.sub(r"^sqlite(\+aiosqlite)?:///?", "", self.database_url.strip())
        return Path(url or "data/visionai.db")

    @property
    def max_image_size_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    @property
    def vision_configured(self) -> bool:
        if self.vision_provider == "gemini":
            return bool(self.vision_api_key and self.vision_model)
        return bool(self.vision_api_key and self.vision_model)

    def ensure_dirs(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
