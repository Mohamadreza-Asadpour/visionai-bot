from __future__ import annotations

import time
from dataclasses import dataclass

from config import Settings
from .database.db import Database
from .database.repository import UserRepository
from .models.manager import ModelManager
from .services.analysis import AnalysisOrchestrator
from .services.session import SessionManager
from .services.vision_ai import VisionService
from .vision.detector import DetectorService
from .vision.ocr import OCRService
from .utils.logger import register_secret


@dataclass
class AppContext:
    settings: Settings
    db: Database
    repo: UserRepository
    sessions: SessionManager
    vision: VisionService
    detector: DetectorService
    ocr: OCRService
    orchestrator: AnalysisOrchestrator
    models: ModelManager
    started_at: float


ctx: AppContext | None = None


def build_context(settings: Settings) -> AppContext:
    register_secret(settings.bot_token)
    register_secret(settings.vision_api_key)

    db = Database(settings.database_path)
    repo = UserRepository(db)
    sessions = SessionManager()
    vision = VisionService(settings)
    models = ModelManager()
    detector = DetectorService(vision, settings.yolo_model, settings.yolo_confidence)
    ocr = OCRService(vision, settings.ocr_engine, settings.tesseract_langs)
    orchestrator = AnalysisOrchestrator(settings, vision, detector, ocr)

    global ctx
    ctx = AppContext(
        settings=settings,
        db=db,
        repo=repo,
        sessions=sessions,
        vision=vision,
        detector=detector,
        ocr=ocr,
        orchestrator=orchestrator,
        models=models,
        started_at=time.monotonic(),
    )
    return ctx


def get_context() -> AppContext:
    if ctx is None:
        raise RuntimeError("application context has not been initialised")
    return ctx
