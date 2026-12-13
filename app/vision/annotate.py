from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from ..utils.formatting import PALETTE_RGB

_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(_FONT_BOLD if bold else _FONT_REG, size)
    except OSError:  # pragma: no cover
        return ImageFont.load_default()


def _scale_for_output(image: Image.Image, max_dim: int = 1600) -> tuple[Image.Image, float]:
    if max(image.size) <= max_dim:
        return image.copy(), 1.0
    factor = max_dim / max(image.size)
    return image.resize((int(image.width * factor), int(image.height * factor)), Image.LANCZOS), factor


def _corner_accents(draw: ImageDraw.ImageDraw, x1: int, y1: int, x2: int, y2: int, color, length: int) -> None:
    length = max(6, min(length, (x2 - x1) // 3, (y2 - y1) // 3))
    lw = 3
    draw.line((x1, y1, x1 + length, y1), fill=color, width=lw)
    draw.line((x1, y1, x1, y1 + length), fill=color, width=lw)
    draw.line((x2 - length, y1, x2, y1), fill=color, width=lw)
    draw.line((x2, y1, x2, y1 + length), fill=color, width=lw)
    draw.line((x1, y2, x1 + length, y2), fill=color, width=lw)
    draw.line((x1, y2 - length, x1, y2), fill=color, width=lw)
    draw.line((x2 - length, y2, x2, y2), fill=color, width=lw)
    draw.line((x2, y2 - length, x2, y2), fill=color, width=lw)


def _label_chip(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    color,
    min_height: int = 0,
) -> int:
    font = _font(15)
    pad_x, pad_y = 8, 5
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    chip_h = max(min_height, text_h + 2 * pad_y)
    chip_w = text_w + 2 * pad_x
    draw.rectangle((x, y, x + chip_w, y + chip_h), fill=color)
    draw.text((x + pad_x, y + pad_y - 1), text, fill=(255, 255, 255), font=font)
    return chip_h


def draw_detections(image: Image.Image, detections, title: str = "VisionAI · Object Detection") -> Image.Image:
    work, _ = _scale_for_output(image)
    draw = ImageDraw.Draw(work)
    lw = max(2, work.width // 500)

    for i, det in enumerate(detections):
        x1, y1, x2, y2 = det.box
        color = PALETTE_RGB[i % len(PALETTE_RGB)]
        draw.rectangle((x1, y1, x2, y2), outline=color, width=lw)
        _corner_accents(draw, x1, y1, x2, y2, color, length=18)
        label = f"{det.name} {det.confidence * 100:.0f}%"
        chip_y = y1 - 24 if y1 - 24 > 0 else y2
        _label_chip(draw, x1, chip_y, label, color)

    _footer(work, title)
    return work


def draw_text_regions(image: Image.Image, boxes: list[tuple[int, int, int, int]]) -> Image.Image:
    work, _ = _scale_for_output(image)
    draw = ImageDraw.Draw(work)
    color = PALETTE_RGB[2]
    for (x1, y1, x2, y2) in boxes:
        draw.rectangle((x1, y1, x2, y2), outline=color, width=2)
        _corner_accents(draw, x1, y1, x2, y2, color, length=10)
    _footer(work, "VisionAI · Text Regions")
    return work


def _footer(image: Image.Image, title: str) -> None:
    draw = ImageDraw.Draw(image)
    strip_h = 34
    x0, y0 = 0, image.height - strip_h
    draw.rectangle((x0, y0, image.width, image.height), fill=(11, 16, 32))
    draw.rectangle((x0, y0 - 2, image.width, y0), fill=PALETTE_RGB[0])
    eye = "👁"
    draw.text((10, y0 + 8), eye, fill=(79, 140, 255), font=_font(16))
    draw.text((34, y0 + 8), title, fill=(155, 168, 189), font=_font(15, bold=True))
