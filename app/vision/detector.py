from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass

from PIL import Image

from ..models.manager import ModelManager
from ..utils.logger import get_logger

log = get_logger("detector")


@dataclass
class Detection:
    name: str
    confidence: float
    box: tuple[int, int, int, int]


class YOLODetector:

    def __init__(self, model_path: str, confidence: float) -> None:
        self._model_path = model_path
        self._conf = confidence
        self._manager = ModelManager()

    @property
    def engine(self) -> str:
        return "yolo"

    async def detect(self, pil: Image.Image) -> list[Detection]:
        model = await self._manager.get_yolo(self._model_path)
        return await asyncio.to_thread(self._run, model, pil)

    def _run(self, model, pil: Image.Image) -> list[Detection]:
        result = model.predict(pil, conf=self._conf, verbose=False)[0]
        detections: list[Detection] = []
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return detections
        names = getattr(model, "names", {})
        for box in boxes:
            cls_id = int(box.cls[0].item())
            name = str(names.get(cls_id, cls_id))
            conf = float(box.conf[0].item())
            x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
            detections.append(Detection(name=name, confidence=conf, box=(x1, y1, x2, y2)))
        return detections


class VLMDetector:

    def __init__(self, vision_service) -> None:  # noqa: ANN001
        self._vision = vision_service

    @property
    def engine(self) -> str:
        return "vlm"

    async def detect(self, pil: Image.Image) -> list[Detection]:
        prompt = (
            "Detect every distinct object visible in this image. "
            "Respond with ONLY a JSON array, no explanations, no markdown fences. "
            'Each element: {"name": "<object name in lowercase English>", '
            '"count": <integer instances visible>, "confidence": <0.0-1.0 estimate>}. '
            "Include concrete visible objects; exclude abstract concepts."
        )
        raw = await self._vision.ask_raw(prompt, images=[pil])
        return self.parse(raw)

    @staticmethod
    def parse(raw: str) -> list[Detection]:
        match = re.search(r"\[.*\]", raw, re.S)
        if not match:
            return []
        try:
            items = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
        detections: list[Detection] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            count = item.get("count", 1)
            conf = item.get("confidence", 0.75)
            try:
                count = max(1, int(count))
                conf = min(1.0, max(0.05, float(conf)))
            except (TypeError, ValueError):
                count, conf = 1, 0.75
            for _ in range(count):
                detections.append(Detection(name=name, confidence=conf, box=(0, 0, 0, 0)))
        return detections


class DetectorService:

    def __init__(self, vision_service, model_path: str, confidence: float) -> None:
        self._vision = vision_service
        self._model_path = model_path
        self._conf = confidence

    @property
    def engine(self) -> str | None:
        try:
            import ultralytics  # noqa: F401
        except ImportError:
            pass
        else:
            return "yolo"
        if self._vision is not None and self._vision.available:
            return "vlm"
        return None

    async def detect(self, pil: Image.Image) -> tuple[list[Detection], str] | None:
        engine = self.engine
        # yolo first, vlm only if it blows up or is not installed
        if engine == "yolo":
            detector = YOLODetector(self._model_path, self._conf)
            try:
                return await detector.detect(pil), "yolo"
            except Exception as exc:
                log.error("YOLO failed, falling back to VLM: %s", exc)
        if self._vision is not None and self._vision.available:
            detector = VLMDetector(self._vision)
            return await detector.detect(pil), "vlm"
        return None
