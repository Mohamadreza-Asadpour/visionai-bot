from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def hints(pil: Image.Image) -> dict:
    small = np.array(pil.convert("RGB").resize((200, 200), Image.LANCZOS))
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    saturation_mean = float(hsv[:, :, 1].mean())

    pixels = small.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _compact, _labels, centers = cv2.kmeans(
        pixels, 6, None, criteria, 1, cv2.KMEANS_PP_CENTERS
    )
    labels = _labels.flatten()
    distinct = 0
    for i in range(6):
        share = float((labels == i).mean())
        if share > 0.04:
            distinct += 1

    aspect = pil.width / max(1, pil.height)

    guesses: list[str] = []
    if distinct >= 5 and saturation_mean > 40:
        guesses.append("many distinct saturated colors — possibly a pie/donut chart or a colored categorical plot")
    if aspect > 3.2:
        guesses.append("very wide aspect — possibly a time-series line chart or a strip of small charts")
    if aspect < 0.4:
        guesses.append("very tall aspect — possibly a rotated capture or a long vertical plot")
    if not guesses:
        guesses.append("no strong colour signature — could be any chart type")

    return {
        "aspect": round(aspect, 2),
        "distinct_colors": distinct,
        "saturation_mean": round(saturation_mean, 1),
        "guess": "; ".join(guesses),
    }


def format_hints(h: dict) -> str:
    return (
        f"Local pre-analysis (exact): aspect ratio {h['aspect']}, "
        f"{h['distinct_colors']} dominant color clusters, "
        f"mean saturation {h['saturation_mean']}. "
        f"Hint: {h['guess']}."
    )
