from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def metrics(pil: Image.Image) -> dict:
    arr = np.array(pil.convert("L"))
    arr_f = arr.astype(np.float32)

    blur_var = float(cv2.Laplacian(arr, cv2.CV_64F).var())
    brightness = float(arr_f.mean())
    contrast = float(arr_f.std())

    smoothed = cv2.GaussianBlur(arr_f, (5, 5), 0)
    noise = float((arr_f - smoothed).std())

    clipped_shadows = float((arr < 5).mean() * 100)
    clipped_highlights = float((arr > 250).mean() * 100)

    width, height = pil.size
    verdicts = {
        "sharpness": (
            "likely_blurry" if blur_var < 40
            else "possibly_soft" if blur_var < 100
            else "ok"
        ),
        "exposure": (
            "too_dark" if brightness < 50
            else "too_bright" if brightness > 205
            else "ok"
        ),
        "contrast": "low" if contrast < 25 else "ok",
        "resolution": "low" if min(width, height) < 480 else "ok",
        "noise": "high" if noise > 22 else "ok",
        "clipping": (
            "warning" if (clipped_shadows > 12 or clipped_highlights > 12) else "ok"
        ),
    }

    return {
        "width": width,
        "height": height,
        "megapixels": round(width * height / 1_000_000, 2),
        "blur_var": round(blur_var, 1),
        "brightness": round(brightness, 1),
        "contrast": round(contrast, 1),
        "noise": round(noise, 1),
        "clipped_shadows_pct": round(clipped_shadows, 1),
        "clipped_highlights_pct": round(clipped_highlights, 1),
        "verdicts": verdicts,
    }


def verdict_emoji(value: str) -> str:
    return {
        "ok": "✅",
        "low": "🟡",
        "high": "⚠️",
        "warning": "⚠️",
        "possibly_soft": "🟡",
        "likely_blurry": "❌",
        "too_dark": "⚠️",
        "too_bright": "⚠️",
    }.get(value, "•")
