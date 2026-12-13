from __future__ import annotations

import asyncio
import shutil
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageOps

from ..models.manager import ModelManager
from ..utils.logger import get_logger

log = get_logger("ocr")


@dataclass
class OCRResult:
    text: str
    engine: str
    langs: str = ""
    confidence: float | None = None
    boxes: list[tuple[int, int, int, int]] = field(default_factory=list)


def _preprocess(pil: Image.Image) -> tuple[Image.Image, float]:
    gray = pil.convert("L")
    scale = 1.0
    w, h = gray.size
    if max(w, h) < 1000 and max(w, h) > 0:
        scale = min(2.5, 1400 / max(w, h))
        gray = gray.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    gray = ImageOps.autocontrast(gray)
    return gray, scale


def _scale_boxes(
    boxes: list[tuple[int, int, int, int]], factor: float
) -> list[tuple[int, int, int, int]]:
    if abs(factor - 1.0) < 1e-6:
        return boxes
    return [
        (max(0, int(x1 / factor)), max(0, int(y1 / factor)),
         max(0, int(x2 / factor)), max(0, int(y2 / factor)))
        for (x1, y1, x2, y2) in boxes
    ]


class TesseractEngine:
    engine = "tesseract"

    def __init__(self, langs: str) -> None:
        self._langs = langs

    @staticmethod
    def available() -> bool:
        return shutil.which("tesseract") is not None

    async def recognize(self, pil: Image.Image) -> OCRResult | None:
        prepared, scale = await asyncio.to_thread(_preprocess, pil)
        return await asyncio.to_thread(self._run, prepared, scale)

    def _run(self, prepared: Image.Image, scale: float) -> OCRResult | None:
        import pytesseract

        langs = self._langs
        try:
            data = pytesseract.image_to_data(
                prepared, lang=langs, output_type=pytesseract.Output.DICT
            )
        except pytesseract.TesseractError:
            langs = "eng"
            data = pytesseract.image_to_data(
                prepared, lang=langs, output_type=pytesseract.Output.DICT
            )

        lines: dict[tuple[int, int, int], dict] = {}
        confs: list[float] = []
        n = len(data.get("text", []))
        for i in range(n):
            word = (data["text"][i] or "").strip()
            try:
                conf = float(data["conf"][i])
            except (ValueError, TypeError):
                conf = -1.0
            if not word or conf < 0:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            entry = lines.setdefault(key, {"words": [], "x1": None, "y1": None, "x2": None, "y2": None})
            entry["words"].append(word)
            left, top, width, height = (
                data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            )
            entry["x1"] = left if entry["x1"] is None else min(entry["x1"], left)
            entry["y1"] = top if entry["y1"] is None else min(entry["y1"], top)
            entry["x2"] = left + width if entry["x2"] is None else max(entry["x2"], left + width)
            entry["y2"] = top + height if entry["y2"] is None else max(entry["y2"], top + height)
            confs.append(conf)

        if not lines:
            return None

        ordered = sorted(lines.items())
        text = "\n".join(" ".join(v["words"]) for _, v in ordered)
        boxes = [
            (int(v["x1"]), int(v["y1"]), int(v["x2"]), int(v["y2"]))
            for _, v in ordered
        ]
        confidence = sum(confs) / len(confs) / 100.0 if confs else None
        return OCRResult(
            text=text,
            engine=self.engine,
            langs=langs,
            confidence=confidence,
            boxes=_scale_boxes(boxes, scale),
        )


class EasyOCREngine:
    engine = "easyocr"

    def __init__(self, langs: str) -> None:
        self._languages = ["fa", "en"] if "fa" in langs or "fas" in langs else ["en"]
        self._manager = ModelManager()

    async def recognize(self, pil: Image.Image) -> OCRResult | None:
        prepared, scale = await asyncio.to_thread(_preprocess, pil)
        reader = await self._manager.get_easyocr(self._languages)
        rgb = prepared.convert("RGB")
        lines = await asyncio.to_thread(reader.readtext, np.array(rgb))
        if not lines:
            return None
        text = "\n".join(str(item[1]) for item in lines)
        boxes: list[tuple[int, int, int, int]] = []
        confs: list[float] = []
        for bbox, _text, conf in lines:
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            boxes.append((int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))))
            confs.append(float(conf))
        confidence = sum(confs) / len(confs) if confs else None
        return OCRResult(
            text=text,
            engine=self.engine,
            langs="+".join(self._languages),
            confidence=confidence,
            boxes=_scale_boxes(boxes, scale),
        )


class VLMEngine:
    engine = "vision-model"

    def __init__(self, vision_service) -> None:  # noqa: ANN001
        self._vision = vision_service

    async def recognize(self, pil: Image.Image) -> OCRResult | None:
        raw = await self._vision.ask_raw(
            "Extract ALL text visible in this image verbatim. Preserve line breaks "
            "and reading order exactly as shown. Do not translate, summarise, "
            "comment or add anything — output only the extracted text. If there "
            "is no text at all, output exactly: NO_TEXT",
            images=[pil],
        )
        raw = raw.strip()
        if not raw or raw == "NO_TEXT":
            return None
        return OCRResult(text=raw, engine=self.engine)


class OCRService:

    def __init__(self, vision_service, engine_choice: str, tesseract_langs: str) -> None:
        self._vision = vision_service
        self._choice = (engine_choice or "auto").lower()
        self._tesseract_langs = tesseract_langs

    @property
    def engine_name(self) -> str:
        name = self._pick()
        return name or "none"

    # order = tesseract, easyocr, then the vision model as last resort
    def _chain(self) -> list:
        engines: list = []
        want = self._choice
        tesseract = TesseractEngine(self._tesseract_langs)
        easyocr = EasyOCREngine(self._tesseract_langs)
        vlm = VLMEngine(self._vision) if self._vision is not None and self._vision.available else None

        if want == "tesseract":
            engines = [tesseract]
        elif want == "easyocr":
            engines = [easyocr]
        elif want == "vlm":
            engines = [vlm] if vlm else []
        else:
            engines = [tesseract, easyocr] + ([vlm] if vlm else [])
        return [e for e in engines if e is not None]

    def _pick(self) -> str | None:
        for engine in self._chain():
            if isinstance(engine, TesseractEngine) and not engine.available():
                continue
            if isinstance(engine, EasyOCREngine):
                try:
                    import easyocr  # noqa: F401
                except ImportError:
                    continue
            return engine.engine
        return None

    async def recognize(self, pil: Image.Image) -> OCRResult | None:
        for engine in self._chain():
            if isinstance(engine, TesseractEngine) and not engine.available():
                continue
            try:
                result = await engine.recognize(pil)
            except Exception as exc:
                log.warning("OCR engine %s failed: %s", engine.engine, exc)
                continue
            if result is not None and result.text.strip():
                return result
            # vlm gave an empty answer, no point trying more
            if result is not None and engine.engine == "vision-model":
                return None
        return None
