from __future__ import annotations

import asyncio
import base64
import io
import re
import time
from abc import ABC, abstractmethod

import aiohttp
from PIL import Image

from config import Settings
from ..utils.formatting import sanitize_model_output
from ..utils.images import to_jpeg_bytes
from ..utils.logger import get_logger

log = get_logger("vision")

PERSONA = """You are VisionAI — a professional computer-vision assistant inside a Telegram bot.
Core rules:
- Base every statement strictly on what is actually visible in the image(s).
- If evidence is insufficient, say so plainly. Never invent text, brands, numbers, or identities.
- Never identify or guess the identity of real people from their faces.
- Distinguish clearly between values you read exactly and values you estimate visually.
- Use simple Telegram HTML markup only: <b>, <i>, <code>. No markdown, no headings with '#'.
- Keep responses concise and well structured with short sections and minimal emoji.
{language_line}
{detail_line}"""

LANGUAGE_LINES = {
    "en": "Respond in English.",
    "fa": "Respond in Persian (Farsi). Keep Latin technical terms (like error names) in English.",
}

DETAIL_LINES = {
    "concise": "Be concise: at most ~120 words unless the task truly requires more.",
    "detailed": "Give a thorough but well-organised answer (up to ~350 words) with clear sections.",
}

PROMPTS: dict[str, str] = {
    "describe": (
        "Describe this image for the user.\n"
        "Structure: a one-sentence overview, then 3-6 bullet points with details "
        "(objects, setting, activity, notable text), then one line starting with "
        "'Insight:' interpreting the purpose or context of the scene."
    ),
    "detect": (
        "Detect every distinct object visible in this image. Respond with ONLY a JSON array, "
        "no explanations, no markdown fences. Each element: {\"name\": \"<lowercase english object name>\", "
        "\"count\": <integer instances>, \"confidence\": <0.0-1.0 estimate>}. "
        "Include concrete visible objects; exclude abstract concepts."
    ),
    "screenshot": (
        "This image is a screenshot. Analyse it:\n"
        "1. If it contains an error message: identify the error type/name, explain in plain language "
        "what it means, the most likely cause, and concrete steps to fix it.\n"
        "2. Otherwise: identify the application/interface, describe the visible UI elements and state, "
        "note anything that looks wrong or notable, and suggest next steps.\n"
        "Use short labelled sections. Never reveal API keys, tokens or full URLs containing secrets "
        "visible in the screenshot — refer to them generically."
    ),
    "chart": (
        "This image contains a chart or graph. Analyse it:\n"
        "- Identify the chart type and the title/axis labels if readable.\n"
        "- Read the visible values. Explicitly mark values you read exactly (e.g. 'label reads 42%') "
        "versus values you estimate from the visual representation (e.g. '≈65, estimated').\n"
        "- Describe the trend: increases, decreases, peaks, comparisons between categories.\n"
        "- Finish with 2-3 key insights and note any anomaly or outlier you see."
    ),
    "inspect": (
        "Perform a visual inspection of this image.\n"
        "- Report any visible damage, defects, anomalies, unusual objects or suspicious regions.\n"
        "- Judge composition and framing.\n"
        "- Be honest about uncertainty: use phrases like 'possible', 'may indicate' when the evidence "
        "is weak, and say clearly when the image does not provide enough evidence."
    ),
    "compare": (
        "The user sends two images (first and second). Compare them:\n"
        "- List similarities (environment, composition, shared objects).\n"
        "- List differences (moved/added/removed objects, color and lighting changes, layout changes).\n"
        "- Note the most significant change first."
    ),
    "ocr": (
        "Extract ALL text visible in this image verbatim. Preserve line breaks and reading order. "
        "Do not translate, summarise, comment or add anything — output only the extracted text. "
        "If there is no text at all, output exactly: NO_TEXT"
    ),
    "question": (
        "The user asks a question about the attached image{history}. "
        "Answer based on what is visible. If the question cannot be answered from the image alone, "
        "say what can and cannot be determined."
    ),
}


class VisionError(Exception):
    pass


class VisionUnavailableError(VisionError):
    pass


class BaseVisionProvider(ABC):
    name = "base"

    @abstractmethod
    async def complete(
        self,
        system: str,
        prompt: str,
        images: list[bytes],
        max_tokens: int,
    ) -> str:
        pass


class OpenAIProvider(BaseVisionProvider):

    name = "openai-compatible"

    def __init__(self, api_url: str, api_key: str, model: str, timeout: int) -> None:
        self._url = api_url.rstrip("/")
        if not self._url.endswith("/chat/completions"):
            self._url = f"{self._url}/chat/completions"
        self._key = api_key
        self._model = model
        self._timeout = timeout
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self._timeout)
            )
        return self._session

    @staticmethod
    def _image_part(image_bytes: bytes) -> dict:
        b64 = base64.b64encode(image_bytes).decode()
        return {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}

    async def complete(self, system: str, prompt: str, images: list[bytes], max_tokens: int) -> str:
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        *[self._image_part(img) for img in images],
                    ],
                },
            ],
            "max_tokens": max_tokens,
            "temperature": 0.3,
        }
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}
        return await self._post(payload, headers)

    async def _post(self, payload: dict, headers: dict) -> str:
        session = await self._get_session()
        last_error: str = "unknown error"
        for attempt in range(2):
            try:
                async with session.post(self._url, json=payload, headers=headers) as resp:
                    body = await resp.json(content_type=None)
                    if resp.status == 200:
                        choices = body.get("choices") or []
                        if not choices:
                            raise VisionError("provider returned an empty response")
                        content = choices[0].get("message", {}).get("content", "")
                        if not content:
                            raise VisionError("provider returned an empty response")
                        return content
                    last_error = f"HTTP {resp.status}: {_short(body)}"
                    if resp.status in (429, 500, 502, 503, 504) and attempt == 0:
                        await asyncio.sleep(1.5)
                        continue
                    raise VisionError(_sanitize_error(last_error))
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                last_error = type(exc).__name__
                if attempt == 0:
                    await asyncio.sleep(1.5)
                    continue
                raise VisionError(_sanitize_error(last_error)) from None
        raise VisionError(_sanitize_error(last_error))

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()


class GeminiProvider(BaseVisionProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: int) -> None:
        self._key = api_key
        self._model = model
        self._timeout = timeout
        self._url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        )
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self._timeout)
            )
        return self._session

    async def complete(self, system: str, prompt: str, images: list[bytes], max_tokens: int) -> str:
        parts: list[dict] = [{"text": prompt}]
        for image_bytes in images:
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(image_bytes).decode(),
                }
            })
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.3},
        }
        session = await self._get_session()
        try:
            async with session.post(
                self._url,
                json=payload,
                params={"key": self._key},
                headers={"Content-Type": "application/json"},
            ) as resp:
                body = await resp.json(content_type=None)
                if resp.status != 200:
                    raise VisionError(_sanitize_error(f"HTTP {resp.status}: {_short(body)}"))
                candidates = body.get("candidates") or []
                if not candidates:
                    raise VisionError("provider returned an empty response")
                parts_out = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts_out)
                if not text:
                    raise VisionError("provider returned an empty response")
                return text
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise VisionError(_sanitize_error(type(exc).__name__)) from None

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()


def _short(body: object) -> str:
    try:
        message = body.get("error", {}).get("message") if isinstance(body, dict) else None
        return (message or str(body))[:200]
    except Exception:
        return "provider error"


def _sanitize_error(text: str) -> str:
    text = re.sub(r"Bearer\s+\S+", "Bearer ***", text, flags=re.I)
    text = re.sub(r"key=\S+", "key=***", text, flags=re.I)
    return text[:220]


def build_provider(settings: Settings) -> BaseVisionProvider | None:
    if not settings.vision_configured:
        return None
    provider = settings.vision_provider.lower()
    if provider == "gemini":
        return GeminiProvider(settings.vision_api_key, settings.vision_model, settings.vision_timeout)
    return OpenAIProvider(
        settings.vision_api_url or "https://api.openai.com/v1",
        settings.vision_api_key,
        settings.vision_model,
        settings.vision_timeout,
    )


class VisionService:

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._provider = build_provider(settings)

    @property
    def available(self) -> bool:
        return self._provider is not None

    @property
    def provider_name(self) -> str:
        return self._provider.name if self._provider else "not configured"

    @property
    def model_name(self) -> str:
        return self._settings.vision_model or "not configured"

    def _system(self, lang: str, detail: str) -> str:
        return PERSONA.format(
            language_line=LANGUAGE_LINES.get(lang, LANGUAGE_LINES["en"]),
            detail_line=DETAIL_LINES.get(detail, DETAIL_LINES["concise"]),
        )

    async def ask_raw(
        self,
        prompt: str,
        images: list[Image.Image],
        *,
        lang: str = "en",
        detail: str = "concise",
        task: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        if self._provider is None:
            raise VisionUnavailableError("vision model is not configured")
        image_bytes = [to_jpeg_bytes(img, max_dim=1280, quality=85) for img in images]
        if task == "detect":
            system = "You are a precise object-detection API. Output valid JSON only."
            effective_prompt = prompt
        else:
            system = self._system(lang, detail)
            effective_prompt = prompt
        tokens = max_tokens or self._settings.vision_max_tokens

        started = time.monotonic()
        try:
            raw = await self._provider.complete(system, effective_prompt, image_bytes, tokens)
        except VisionUnavailableError:
            raise
        except VisionError as exc:
            log.error("vision call failed: %s", exc)
            raise
        except Exception as exc:
            log.exception("unexpected vision error")
            raise VisionError(type(exc).__name__) from None
        log.debug("vision call ok in %.0f ms (%s chars)", (time.monotonic() - started) * 1000, len(raw))

        if task == "detect":
            return raw
        return sanitize_model_output(raw)

    async def ask(
        self,
        task: str,
        images: list[Image.Image],
        *,
        lang: str = "en",
        detail: str = "concise",
        extras: str = "",
        history: list[dict[str, str]] | None = None,
        question: str | None = None,
    ) -> str:
        prompt = PROMPTS[task]
        if task == "question" and question:
            history_block = ""
            if history:
                turns = "\n".join(f"User: {h['q']}\nYou: {h['a']}" for h in history[-4:])
                history_block = f"\n\nEarlier conversation about this image:\n{turns}"
            prompt = PROMPTS["question"].format(history=history_block) + f"\n\nQuestion: {question}"
        if extras:
            prompt = f"{prompt}\n\n{extras}"
        return await self.ask_raw(prompt, images, lang=lang, detail=detail, task=task if task == "detect" else None)

    async def ping(self) -> tuple[bool, int, str]:
        test = Image.new("RGB", (64, 64), (79, 140, 255))
        try:
            started = time.monotonic()
            raw = await self.ask_raw(
                "Reply with exactly one word: the dominant color of this image.",
                images=[test],
                max_tokens=10,
            )
            latency = int((time.monotonic() - started) * 1000)
            return True, latency, raw.strip()[:40]
        except VisionError as exc:
            return False, 0, str(exc)

    async def close(self) -> None:
        closer = getattr(self._provider, "close", None)
        if closer:
            await closer()
