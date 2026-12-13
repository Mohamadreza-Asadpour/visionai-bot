from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

_COMPARE_SIZE = 256


def _prepare(image: Image.Image) -> np.ndarray:
    gray = np.array(image.convert("L").resize((_COMPARE_SIZE, _COMPARE_SIZE), Image.LANCZOS))
    return gray.astype(np.uint8)


def compare_local(img1: Image.Image, img2: Image.Image) -> dict:
    a, b = _prepare(img1), _prepare(img2)

    diff = cv2.absdiff(a, b)
    changed = float((diff > 30).mean())
    mad = float(diff.mean()) / 255.0

    hist1 = cv2.calcHist([a], [0], None, [64], [0, 256])
    hist2 = cv2.calcHist([b], [0], None, [64], [0, 256])
    cv2.normalize(hist1, hist1)
    cv2.normalize(hist2, hist2)
    hist_corr = float(cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL))

    edges1 = cv2.Canny(a, 60, 160)
    edges2 = cv2.Canny(b, 60, 160)
    union = float(np.count_nonzero(cv2.bitwise_or(edges1, edges2)))
    changed_edges = cv2.bitwise_xor(edges1, edges2)
    if union > 0:
        edge_term = 1.0 - float(np.count_nonzero(changed_edges)) / union
    else:
        edge_term = 1.0 - mad

    similarity = 100 * (0.5 * (1.0 - mad) + 0.3 * max(hist_corr, 0.0) + 0.2 * edge_term)
    return {
        "similarity_pct": round(similarity, 1),
        "changed_pct": round(changed * 100, 1),
        "hist_corr": round(hist_corr, 3),
        "edge_change_pct": round(max(0.0, 1.0 - edge_term) * 100, 1),
    }


def diff_regions(img1: Image.Image, img2: Image.Image, max_regions: int = 6) -> list[tuple[int, int, int, int]]:
    scale = 512 / max(img1.size)
    size = (max(1, int(img1.width * scale)), max(1, int(img1.height * scale)))
    a = np.array(img1.convert("L").resize(size, Image.LANCZOS)).astype(np.uint8)
    b = np.array(img2.convert("L").resize(size, Image.LANCZOS)).astype(np.uint8)

    diff = cv2.absdiff(a, b)
    diff = cv2.GaussianBlur(diff, (5, 5), 0)
    _, thresh = cv2.threshold(diff, 32, 255, cv2.THRESH_BINARY)
    kernel = np.ones((9, 9), np.uint8)
    thresh = cv2.dilate(thresh, kernel, iterations=2)

    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []

    min_area = 0.004 * size[0] * size[1]
    boxes: list[tuple[int, int, int, int]] = []
    for contour in contours:
        if cv2.contourArea(contour) < min_area:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        boxes.append((x, y, x + w, y + h))
    boxes.sort(key=lambda bx: (bx[2] - bx[0]) * (bx[3] - bx[1]), reverse=True)

    inverse = img2.width / size[0]
    mapped = [
        (int(x * inverse), int(y * inverse), int(x2 * inverse), int(y2 * inverse))
        for (x, y, x2, y2) in boxes[:max_regions]
    ]
    return mapped
