from __future__ import annotations

import asyncio
from typing import Any

from ..utils.logger import get_logger

log = get_logger("models")


class ModelManager:

    def __init__(self) -> None:
        self._yolo: Any | None = None
        self._yolo_key: str | None = None
        self._easyocr: Any | None = None
        self._easyocr_key: str | None = None
        self._lock = asyncio.Lock()

    async def get_yolo(self, model_path: str) -> Any:
        async with self._lock:
            if self._yolo is not None and self._yolo_key == model_path:
                return self._yolo
            if self._yolo is not None and self._yolo_key != model_path:
                self._yolo = None
            return await asyncio.to_thread(self._load_yolo, model_path)

    def _load_yolo(self, model_path: str) -> Any:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("ultralytics is not installed") from exc
        log.info("loading YOLO model %s …", model_path)
        model = YOLO(model_path)
        self._yolo = model
        self._yolo_key = model_path
        log.info("YOLO model ready")
        return model

    async def get_easyocr(self, languages: list[str]) -> Any:
        async with self._lock:
            key = ",".join(languages)
            if self._easyocr is not None and self._easyocr_key == key:
                return self._easyocr
            return await asyncio.to_thread(self._load_easyocr, languages, key)

    def _load_easyocr(self, languages: list[str], key: str) -> Any:
        try:
            import easyocr
        except ImportError as exc:
            raise RuntimeError("easyocr is not installed") from exc
        log.info("loading EasyOCR reader (%s) …", key)
        reader = easyocr.Reader(languages, gpu=False, verbose=False)
        self._easyocr = reader
        self._easyocr_key = key
        log.info("EasyOCR ready")
        return reader

    def cached_yolo(self) -> Any | None:
        return self._yolo

    def cached_easyocr(self) -> Any | None:
        return self._easyocr

    def unload_all(self) -> None:
        self._yolo = None
        self._yolo_key = None
        self._easyocr = None
        self._easyocr_key = None
