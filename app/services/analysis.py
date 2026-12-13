from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Callable

from PIL import Image

from ..utils.formatting import (
    blockquote,
    bullet,
    esc,
    section,
    strip_html,
    titled_report,
)
from ..utils.images import (
    resize_for_output,
    side_by_side,
    to_jpeg_bytes,
)
from ..vision.annotate import draw_detections, draw_text_regions
from ..vision.charts import format_hints, hints as chart_hints
from ..vision.compare import compare_local, diff_regions
from ..vision.detector import Detection
from ..vision.inspect import metrics as inspect_metrics, verdict_emoji
from ..texts import result_title, t
from .vision_ai import VisionError, VisionService, VisionUnavailableError
from ..utils.logger import get_logger

log = get_logger("analysis")

OBJECT_EMOJI = {
    "person": "👤", "bicycle": "🚲", "car": "🚗", "motorcycle": "🏍",
    "bus": "🚌", "truck": "🚚", "cat": "🐱", "dog": "🐶", "bird": "🐦",
    "chair": "🪑", "couch": "🛋", "bed": "🛏", "dining table": "🍽",
    "laptop": "💻", "cell phone": "📱", "phone": "📱", "mobile phone": "📱",
    "keyboard": "⌨️", "mouse": "🖱", "tv": "📺", "monitor": "🖥",
    "clock": "⌚", "watch": "⌚", "book": "📕", "notebook": "📓",
    "cup": "☕", "bottle": "🧴", "wine glass": "🍷", "glass": "🥛",
    "pen": "🖊", "pencil": "✏️", "scissors": "✂️", "umbrella": "☂️",
    "backpack": "🎒", "handbag": "👜", "suitcase": "🧳",
    "apple": "🍎", "banana": "🍌", "pizza": "🍕", "cake": "🎂",
    "flower": "🌸", "plant": "🪴", "bowl": "🥣", "banana.": "🍌",
}

ANALYSIS_TIMEOUT = 120


@dataclass
class AnalysisResult:
    text: str
    photo: bytes | None = None
    plain_text: str = ""


class AnalysisOrchestrator:
    def __init__(
        self,
        settings,                 # noqa: ANN001
        vision: VisionService,
        detector,                 # noqa: ANN001
        ocr,                      # noqa: ANN001
    ) -> None:
        self._settings = settings
        self._vision = vision
        self._detector = detector
        self._ocr = ocr
        self.MODE_HANDLERS: dict[str, Callable] = {
            "detect": self.run_detect,
            "ocr": self.run_ocr,
            "describe": self.run_describe,
            "screenshot": self.run_screenshot,
            "chart": self.run_chart,
            "inspect": self.run_inspect,
        }

    async def run(self, mode: str, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        handler = self.MODE_HANDLERS.get(mode)
        if handler is None:
            raise ValueError(f"unknown analysis mode: {mode}")
        try:
            return await asyncio.wait_for(
                handler(pil, lang, detail), timeout=ANALYSIS_TIMEOUT
            )
        except asyncio.TimeoutError:
            raise TimeoutError("analysis timed out") from None

    async def _ask(self, task: str, pil: Image.Image, lang: str, detail: str,
                   extras: str = "", question: str | None = None,
                   history: list[dict] | None = None) -> str | None:
        if self._vision is None or not self._vision.available:
            return None
        return await self._vision.ask(
            task, [pil], lang=lang, detail=detail, extras=extras,
            history=history, question=question,
        )

    @staticmethod
    def _group_detections(detections: list[Detection]) -> list[dict]:
        grouped: dict[str, list[float]] = {}
        for det in detections:
            grouped.setdefault(det.name, []).append(det.confidence)
        return [
            {
                "name": name,
                "count": len(confs),
                "avg_conf": sum(confs) / len(confs),
            }
            for name, confs in sorted(grouped.items(), key=lambda kv: -len(kv[1]))
        ]

    def _ai_unavailable_block(self, lang: str) -> str:
        return esc(t(lang, "ai_unavailable_note"))

    async def run_detect(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        backend = self._detector.engine
        if backend is None:
            raise VisionUnavailableError("no detection backend available")
        vision_ok = self._vision is not None and self._vision.available
        source = resize_for_output(pil, 1600) if vision_ok else pil

        result = await self._detector.detect(pil)
        if result is None:
            raise VisionUnavailableError("no detection backend available")
        detections, engine = result

        if not detections:
            body = section("🎯", "Detected Objects", esc(t(lang, "detect_none")))
            return AnalysisResult(
                text=titled_report(result_title(lang, "detect"), body),
                plain_text=strip_html(body),
            )

        grouped = self._group_detections(detections)
        lines = []
        for g in grouped:
            emoji = OBJECT_EMOJI.get(g["name"].lower(), "🔹")
            conf = f" <i>(avg {g['avg_conf'] * 100:.0f}%)</i>" if engine == "yolo" else ""
            lines.append(bullet(f"{emoji} <b>{esc(g['name'].title())}</b> × {g['count']}{conf}"))
        summary = esc(t(lang, "detect_summary",
                        total=sum(g["count"] for g in grouped),
                        classes=len(grouped)))
        body = (
            section("🎯", "Detected Objects", "\n".join(lines))
            + "\n\n"
            + section("📊", "Summary", summary)
            + "\n\n"
            + section("💡", "Tip", esc(t(lang, "after_hint")))
        )

        photo = None
        if engine == "yolo":
            annotated = draw_detections(source, detections)
            photo = to_jpeg_bytes(annotated, max_dim=1600, quality=90)

        if vision_ok and detail == "detailed":
            try:
                insight = await self._ask("describe", pil, lang, "concise")
                if insight:
                    body += "\n\n" + section("🧠", "AI Overview", insight)
            except VisionError:
                pass

        return AnalysisResult(
            text=titled_report(result_title(lang, "detect"), body),
            photo=photo,
            plain_text=strip_html(body),
        )

    async def run_ocr(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        text: str | None = None
        engine_name = ""
        confidence: float | None = None
        boxes: list[tuple[int, int, int, int]] = []

        result = await self._ocr.recognize(pil)
        if result is not None and result.text.strip():
            text, engine_name, confidence, boxes = (
                result.text, result.engine, result.confidence, result.boxes
            )
        elif self._vision is not None and self._vision.available:
            raw = await self._vision.ask_raw(
                "Extract ALL text visible in this image verbatim. Preserve line breaks. "
                "Do not translate or comment — output only the extracted text. "
                "If there is no text at all, output exactly: NO_TEXT",
                images=[pil], lang=lang,
            )
            raw = raw.strip()
            if raw and raw != "NO_TEXT":
                text, engine_name = raw, "vision-model"

        if text is None:
            return AnalysisResult(
                text=titled_report(result_title(lang, "ocr"), esc(t(lang, "ocr_empty"))),
                plain_text=strip_html(t(lang, "ocr_empty")),
            )

        meta = esc(t(lang, "ocr_meta", engine=engine_name,
                     words=len(text.split()), chars=len(text)))
        if confidence is not None:
            meta += f" · {confidence * 100:.0f}%"
        body_parts = [
            section("📝", "Extracted Text", meta),
            blockquote(esc(text), expandable=len(text) > 180),
            esc(t(lang, "ocr_copy_hint")),
        ]

        photo = None
        if boxes:
            try:
                annotated = draw_text_regions(pil, boxes)
                photo = to_jpeg_bytes(annotated, max_dim=1600, quality=90)
            except Exception as exc:
                log.warning("ocr annotation failed: %s", exc)

        return AnalysisResult(
            text=titled_report(result_title(lang, "ocr"), "\n\n".join(body_parts)),
            photo=photo,
            plain_text=text,
        )

    async def run_describe(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        answer = await self._ask("describe", pil, lang, detail)
        if answer is None:
            raise VisionUnavailableError("vision model is not configured")
        return AnalysisResult(
            text=titled_report(result_title(lang, "describe"), answer),
            plain_text=strip_html(answer),
        )

    async def run_screenshot(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        answer = await self._ask("screenshot", pil, lang, detail)
        if answer is None:
            raise VisionUnavailableError("vision model is not configured")
        return AnalysisResult(
            text=titled_report(result_title(lang, "screenshot"), answer),
            plain_text=strip_html(answer),
        )

    async def run_chart(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        hints_text = format_hints(chart_hints(pil))
        extras = f"Exact local pre-analysis hints (computed from pixels, trustworthy): {hints_text}"
        answer = await self._ask("chart", pil, lang, detail, extras=extras)
        if answer is None:
            raise VisionUnavailableError("vision model is not configured")
        return AnalysisResult(
            text=titled_report(result_title(lang, "chart"), answer),
            plain_text=strip_html(answer),
        )

    async def run_inspect(self, pil: Image.Image, lang: str, detail: str) -> AnalysisResult:
        m = inspect_metrics(pil)
        v = m["verdicts"]
        local_lines = [
            bullet(f"{verdict_emoji(v['sharpness'])} Sharpness — {esc('likely blurry' if v['sharpness']=='likely_blurry' else 'possibly soft' if v['sharpness']=='possibly_soft' else 'acceptable')} (blur score {m['blur_var']})"),
            bullet(f"{verdict_emoji(v['exposure'])} Brightness — {m['brightness']}/255 ({esc('dark' if v['exposure']=='too_dark' else 'bright' if v['exposure']=='too_bright' else 'balanced')})"),
            bullet(f"{verdict_emoji(v['contrast'])} Contrast — {m['contrast']} ({esc('low' if v['contrast']=='low' else 'ok')})"),
            bullet(f"{verdict_emoji(v['noise'])} Noise level — {m['noise']}"),
            bullet(f"{verdict_emoji(v['clipping'])} Clipping — shadows {m['clipped_shadows_pct']}%, highlights {m['clipped_highlights_pct']}%"),
            bullet(f"🖼 Resolution — {m['width']}×{m['height']} ({m['megapixels']} MP)"),
        ]
        body = section("📐", "Local Measurements", "\n".join(local_lines))

        answer = await self._ask("inspect", pil, lang, detail, extras=(
            "Exact local measurements computed on-device (trust these numbers): "
            f"resolution {m['width']}x{m['height']}, blur score {m['blur_var']} "
            f"({'low' if v['sharpness'] != 'ok' else 'acceptable'}), brightness {m['brightness']}/255, "
            f"contrast {m['contrast']}, noise {m['noise']}. "
            "Reference the measurements where relevant, and focus on visual anomalies."
        ))
        if answer is not None:
            body += "\n\n" + section("🧠", "AI Anomaly Analysis", answer)
        else:
            body += "\n\n" + self._ai_unavailable_block(lang)

        return AnalysisResult(
            text=titled_report(result_title(lang, "inspect"), body),
            plain_text=strip_html(body),
        )

    async def answer_question(
        self,
        question: str,
        pil: Image.Image,
        lang: str,
        detail: str,
        history: list[dict] | None = None,
    ) -> str:
        answer = await self._ask(
            "question", pil, lang, detail, question=question, history=history
        )
        if answer is None:
            raise VisionUnavailableError("vision model is not configured")
        return titled_report(result_title(lang, "question"), answer)

    async def run_compare(
        self, pil1: Image.Image, pil2: Image.Image, lang: str, detail: str
    ) -> AnalysisResult:
        local = compare_local(pil1, pil2)
        regions = diff_regions(pil1, pil2)

        local_lines = [
            bullet(f"🧮 Visual similarity — <b>{local['similarity_pct']}%</b> (approximate)"),
            bullet(f"🎨 Color histogram correlation — {local['hist_corr']}"),
            bullet(f"⚡ Strongly changed pixels — {local['changed_pct']}%"),
            bullet(f"🧬 Edge-structure change — {local['edge_change_pct']}%"),
        ]
        if regions:
            local_lines.append(bullet(f"📍 Change regions detected — {len(regions)} (highlighted in the preview)"))
        body = section("📐", "Local Measurements", "\n".join(local_lines))

        vision_ok = self._vision is not None and self._vision.available
        if vision_ok:
            extras = (
                "Exact local measurements (trust these): similarity ≈ "
                f"{local['similarity_pct']}%, changed pixels {local['changed_pct']}%, "
                f"histogram correlation {local['hist_corr']}, {len(regions)} concentrated change regions."
            )
            answer = await self._ask("compare", pil1, lang, detail, extras=extras)
            if answer is not None:
                body += "\n\n" + section("🧠", "AI Comparison", answer)
        else:
            body += "\n\n" + self._ai_unavailable_block(lang)

        photo = None
        try:
            preview = side_by_side(pil1, pil2, regions)
            photo = to_jpeg_bytes(preview, max_dim=1600, quality=90)
        except Exception as exc:
            log.warning("comparison preview failed: %s", exc)

        return AnalysisResult(
            text=titled_report(result_title(lang, "compare"), body),
            photo=photo,
            plain_text=strip_html(body),
        )
