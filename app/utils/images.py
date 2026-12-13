from __future__ import annotations

import io
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

from ..utils.formatting import PALETTE_RGB
from ..utils.logger import get_logger

log = get_logger("images")

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "BMP", "TIFF", "GIF"}
ALLOWED_MIME = {
    "image/jpeg", "image/jpg", "image/png", "image/webp",
    "image/bmp", "image/tiff", "image/gif",
}

_COMMON_SCREEN_ASPECTS = [
    (0.42, 0.58),
    (1.78, 2.40),
    (1.55, 1.75),
    (1.28, 1.38),
]


class ImageValidationError(Exception):
    pass


@dataclass
class PreparedImage:

    image: Image.Image
    width: int
    height: int
    filename: str
    is_screenshot: bool
    warnings: list[str]


def validate_and_prepare(
    data: bytes,
    filename: str = "",
    *,
    max_bytes: int,
    max_dimension: int,
) -> PreparedImage:
    if not data:
        raise ImageValidationError("empty")
    if len(data) > max_bytes:
        raise ImageValidationError("too_large")

    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception:
        raise ImageValidationError("invalid") from None

    fmt = (image.format or "").upper()
    if fmt not in ALLOWED_FORMATS:
        raise ImageValidationError("format")

    # fix phone photos that come rotated
    image = ImageOps.exif_transpose(image).convert("RGB")
    width, height = image.size
    # too small to be useful
    if width < 24 or height < 24:
        raise ImageValidationError("tiny")

    warnings: list[str] = []
    if max(width, height) > max_dimension:
        image.thumbnail((max_dimension, max_dimension), Image.LANCZOS)
        warnings.append("resized")

    return PreparedImage(
        image=image,
        width=image.size[0],
        height=image.size[1],
        filename=filename,
        is_screenshot=is_probable_screenshot(filename, width, height, fmt),
        warnings=warnings,
    )


def is_probable_screenshot(filename: str, width: int, height: int, fmt: str) -> bool:
    name = (filename or "").lower()
    if "screenshot" in name or "screencapture" in name:
        return True
    ratio = width / height
    aspect_hit = any(lo <= ratio <= hi for lo, hi in _COMMON_SCREEN_ASPECTS)
    # rough guess, png + screen ratio + big enough
    return fmt == "PNG" and aspect_hit and min(width, height) >= 640


def save_temp(image: Image.Image, temp_dir: Path, fmt: str = "JPEG") -> Path:
    temp_dir.mkdir(parents=True, exist_ok=True)
    ext = ".jpg" if fmt.upper() in {"JPEG", "JPG"} else f".{fmt.lower()}"
    path = temp_dir / f"img_{uuid.uuid4().hex}{ext}"
    if fmt.upper() == "JPEG":
        image.save(path, "JPEG", quality=92)
    else:
        image.save(path, fmt.upper())
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def safe_delete(path: Path | str | None) -> None:
    if not path:
        return
    try:
        p = Path(path)
        if "temp" in p.parts or p.parent.name == "temp":
            p.unlink(missing_ok=True)
    except OSError as exc:  # pragma: no cover
        log.warning("temp cleanup failed for %s: %s", path, exc)


def to_jpeg_bytes(image: Image.Image, *, max_dim: int, quality: int = 88) -> bytes:
    work = image
    if max(work.size) > max_dim:
        work = image.copy()
        work.thumbnail((max_dim, max_dim), Image.LANCZOS)
    buffer = io.BytesIO()
    work.save(buffer, "JPEG", quality=quality, optimize=True)
    return buffer.getvalue()


def to_png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return buffer.getvalue()


def resize_for_output(image: Image.Image, max_dim: int = 1600) -> Image.Image:
    work = image.copy()
    work.thumbnail((max_dim, max_dim), Image.LANCZOS)
    return work


def quality_limits(preference: str) -> tuple[int, int]:
    return (2048, 90) if preference == "high" else (1280, 85)


def side_by_side(
    img1: Image.Image,
    img2: Image.Image,
    boxes_on_second: list[tuple[int, int, int, int]] | None = None,
) -> Image.Image:
    target_h = 640
    panels = []
    for img in (img1, img2):
        scale = target_h / img.height
        panels.append(img.resize((max(1, int(img.width * scale)), target_h), Image.LANCZOS))

    gap = 14
    total_w = panels[0].width + panels[1].width + gap
    canvas = Image.new("RGB", (total_w, target_h + 56), _hex_to_rgb("#0B1020"))
    canvas.paste(panels[0], (0, 0))
    canvas.paste(panels[1], (panels[0].width + gap, 0))

    draw = ImageDraw(canvas)
    draw.label_chip(8, 8, "IMAGE 1")
    draw.label_chip(panels[0].width + gap + 8, 8, "IMAGE 2")
    if boxes_on_second:
        ox = panels[0].width + gap
        sy = panels[1].width / max(1, img2.width)
        for (x1, y1, x2, y2) in boxes_on_second:
            draw.box(
                ox + x1 * sy, y1 * (target_h / img2.height),
                ox + x2 * sy, y2 * (target_h / img2.height),
            )
    draw.footer()
    return canvas


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


class ImageDraw:

    def __init__(self, image: Image.Image) -> None:
        from PIL import ImageDraw as _ID

        self._img = image
        self._draw = _ID.Draw(image)

    def label_chip(self, x: int, y: int, text: str) -> None:
        from PIL import ImageFont

        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20
        )
        box = self._draw.textbbox((0, 0), text, font=font)
        w, h = box[2] - box[0] + 16, box[3] - box[1] + 12
        self._draw.rounded_rectangle((x, y, x + w, y + h), 6, fill=_hex_to_rgb("#182338"))
        self._draw.text((x + 8, y + 5), text, fill=_hex_to_rgb("#F5F7FF"), font=font)

    def box(self, x1: float, y1: float, x2: float, y2: float) -> None:
        color = PALETTE_RGB[0]
        for i in range(3):
            self._draw.rectangle(
                (x1 - i, y1 - i, x2 + i, y2 + i), outline=color, width=1
            )

    def footer(self) -> None:
        w = self._img.width
        self._draw.rectangle((0, self._img.height - 28, w, self._img.height),
                             fill=_hex_to_rgb("#121A2B"))
        self._draw.rectangle((0, self._img.height - 31, w, self._img.height - 29),
                             fill=PALETTE_RGB[0])
        from PIL import ImageFont

        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16
        )
        self._draw.text((10, self._img.height - 25), "VisionAI · Comparison",
                        fill=_hex_to_rgb("#9BA8BD"), font=font)
