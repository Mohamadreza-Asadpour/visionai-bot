from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"

BG_PRIMARY = (11, 16, 32)
BG_SECONDARY = (18, 26, 43)
BG_CARD = (24, 35, 56)
ACCENT = (79, 140, 255)
CYAN = (54, 214, 232)
PURPLE = (152, 117, 255)
TEXT_MAIN = (245, 247, 255)
TEXT_SECONDARY = (155, 168, 189)
SUCCESS = (54, 211, 153)
WARNING = (245, 185, 66)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except OSError:
        return ImageFont.load_default()


def v_gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        grad.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return grad.resize((w, h))


def dotted_grid(draw: ImageDraw.ImageDraw, size: tuple[int, int], step: int = 36, alpha: int = 16) -> None:
    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for x in range(step, size[0], step):
        for y in range(step, size[1], step):
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=TEXT_MAIN + (alpha,))
    return overlay


def draw_eye(image: Image.Image, cx: float, cy: float, radius: float) -> None:
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(
        (cx - radius * 1.15, cy - radius * 1.15, cx + radius * 1.15, cy + radius * 1.15),
        fill=ACCENT + (70,),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.35))
    image.alpha_composite(glow)

    d = ImageDraw.Draw(image)

    ring_r = radius * 1.06
    width = max(3, int(radius * 0.09))
    steps = 90
    for i in range(steps):
        t = i / (steps - 1)
        color = tuple(int(ACCENT[k] + (CYAN[k] - ACCENT[k]) * t) for k in range(3))
        start = -90 + t * 300
        d.arc(
            (cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r),
            start=start, end=start + 3.6, fill=color, width=width,
        )
    d.arc((cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r),
          start=215, end=268, fill=PURPLE + (255,), width=width)

    eye_w, eye_h = radius * 0.86, radius * 0.5
    upper, lower = [], []
    for i in range(61):
        t = i / 60
        x = cx - eye_w + 2 * eye_w * t
        bend = math.sin(t * math.pi)
        upper.append((x, cy - eye_h * bend))
        lower.append((x, cy + eye_h * bend))
    d.polygon(upper + lower[::-1], fill=BG_PRIMARY + (255,))
    for pt_set in (upper, lower):
        d.line(pt_set, fill=TEXT_MAIN + (235,), width=max(3, int(radius * 0.05)))

    iris_r = radius * 0.42
    for i in range(26, 0, -1):
        t = i / 26
        color = tuple(int(CYAN[k] + (ACCENT[k] - CYAN[k]) * t) for k in range(3))
        r = iris_r * t
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    pupil_r = iris_r * 0.38
    d.ellipse((cx - pupil_r, cy - pupil_r, cx + pupil_r, cy + pupil_r), fill=BG_PRIMARY)
    hl_r = iris_r * 0.16
    d.ellipse((cx - iris_r * 0.35, cy - iris_r * 0.45,
               cx - iris_r * 0.35 + 2 * hl_r, cy - iris_r * 0.45 + 2 * hl_r), fill=TEXT_MAIN)

    bracket = radius * 0.55
    off = radius * 1.45
    lw = max(3, int(radius * 0.06))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x0 = cx + sx * off
        y0 = cy + sy * off
        d.line((x0, y0, x0 - sx * bracket, y0), fill=CYAN + (230,), width=lw)
        d.line((x0, y0, x0, y0 - sy * bracket), fill=CYAN + (230,), width=lw)


def spaced_text(draw: ImageDraw.ImageDraw, pos: tuple[int, int], text: str,
                font_: ImageFont.FreeTypeFont, fill, spacing: float = 0.18) -> None:
    x, y = pos
    space = int(font_.size * spacing)
    for ch in text:
        draw.text((x, y), ch, font=font_, fill=fill)
        bbox = draw.textbbox((0, 0), ch, font=font_)
        x += (bbox[2] - bbox[0]) + space


def make_logo() -> None:
    size = 512
    base = v_gradient((size, size), BG_SECONDARY, BG_PRIMARY).convert("RGBA")
    overlay = dotted_grid(base, (size, size), step=32, alpha=14)
    base.alpha_composite(overlay)

    card = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((6, 6, size - 6, size - 6), 96, fill=BG_PRIMARY + (255,))
    base.alpha_composite(card)

    draw_eye(base, size / 2, size / 2, radius=118)
    base.convert("RGB").save(ASSETS / "logo.png", "PNG")


def make_banner() -> None:
    w, h = 1500, 500
    base = v_gradient((w, h), BG_SECONDARY, BG_PRIMARY).convert("RGBA")
    base.alpha_composite(dotted_grid(base, (w, h), step=40, alpha=13))
    d = ImageDraw.Draw(base)

    nodes = [(1230, 110), (1420, 210), (1300, 330), (1140, 260), (1400, 420)]
    for i, (x, y) in enumerate(nodes):
        for (x2, y2) in nodes[i + 1:]:
            d.line((x, y, x2, y2), fill=ACCENT + (38,), width=2)
    for i, (x, y) in enumerate(nodes):
        color = (ACCENT, CYAN, PURPLE, SUCCESS, CYAN)[i % 5]
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=color)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), outline=color + (90,), width=2)

    draw_eye(base, 230, 250, radius=95)

    d = ImageDraw.Draw(base)
    spaced_text(d, (440, 170), "VISIONAI", font(96), TEXT_MAIN, spacing=0.10)
    d.text((448, 300), "See Beyond the Image.", font=font(40, bold=False), fill=TEXT_SECONDARY)

    for i in range(320):
        t = i / 320
        color = tuple(int(ACCENT[k] + (CYAN[k] - ACCENT[k]) * t) for k in range(3))
        d.line((448 + i, 385, 448 + i, 391), fill=color)

    d.text((448, 415), "Intelligent Computer Vision  ·  OCR  ·  Detection  ·  Insight",
           font=font(26, bold=False), fill=TEXT_SECONDARY)

    base.convert("RGB").save(ASSETS / "banner.png", "PNG")


def make_report_template() -> None:
    w, h = 1200, 1500
    base = v_gradient((w, h), BG_SECONDARY, BG_PRIMARY).convert("RGBA")
    d = ImageDraw.Draw(base)

    d.rounded_rectangle((70, 90, w - 70, h - 90), 44, fill=BG_CARD + (255,))
    d.rounded_rectangle((70, 90, w - 70, h - 90), 44, outline=ACCENT + (120,), width=2)

    draw_eye(base, 175, 205, radius=44)
    d = ImageDraw.Draw(base)
    spaced_text(d, (260, 160), "VISIONAI", font(52), TEXT_MAIN, spacing=0.12)
    d.text((262, 232), "COMPUTER VISION REPORT", font=font(24), fill=TEXT_SECONDARY)

    for i in range(w - 220):
        t = i / (w - 220)
        color = tuple(int(ACCENT[k] + (CYAN[k] - ACCENT[k]) * t) for k in range(3))
        d.line((110 + i, 320, 110 + i, 324), fill=color)

    def section_title(y: int, icon: str, title: str) -> None:
        d.ellipse((130, y, 178, y + 48), fill=BG_SECONDARY)
        d.text((141, y + 8), icon, font=font(24), fill=CYAN)
        d.text((204, y + 6), title, font=font(30), fill=TEXT_MAIN)

    section_title(380, "📸", "Image Overview")
    d.text((204, 446), "A modern workspace containing electronic devices and stationery.",
           font=font(26, bold=False), fill=TEXT_SECONDARY)

    section_title(540, "🎯", "Detected Objects")
    objects = [("Laptop", "× 1", "87%"), ("Mobile Phone", "× 1", "93%"),
               ("Coffee Cup", "× 2", "78%"), ("Notebook", "× 1", "84%")]
    y = 610
    for name, count, conf in objects:
        color = (ACCENT, CYAN, PURPLE, SUCCESS)[objects.index((name, count, conf)) % 4]
        d.rounded_rectangle((204, y, 208, y + 34), 2, fill=color)
        d.text((228, y + 2), name, font=font(28), fill=TEXT_MAIN)
        d.text((560, y + 2), count, font=font(28), fill=TEXT_MAIN)
        d.text((700, y + 6), conf, font=font(24, bold=False), fill=TEXT_SECONDARY)
        y += 58

    chips = [("Total objects", "5"), ("Classes", "4"), ("Confidence", "86%")]
    x = 204
    for label, value in chips:
        cw = 260
        d.rounded_rectangle((x, 900, x + cw, 990), 18, fill=BG_SECONDARY)
        d.text((x + 24, 914), label, font=font(22, bold=False), fill=TEXT_SECONDARY)
        d.text((x + 24, 944), value, font=font(34), fill=CYAN)
        x += cw + 28

    section_title(1060, "🧠", "AI Insight")
    d.text((204, 1128),
           "The image appears to represent a workspace designed for studying",
           font=font(26, bold=False), fill=TEXT_SECONDARY)
    d.text((204, 1166),
           "or professional work — dual monitors and a notebook suggest an",
           font=font(26, bold=False), fill=TEXT_SECONDARY)
    d.text((204, 1204), "organized, productivity-focused environment.",
           font=font(26, bold=False), fill=TEXT_SECONDARY)

    d.rectangle((110, h - 220, w - 110, h - 218), fill=BG_SECONDARY)
    d.text((110, h - 196), "⚡ Powered by VisionAI", font=font(28), fill=ACCENT)
    d.text((w - 350, h - 192), "visionai · v1.0", font=font(24, bold=False), fill=TEXT_SECONDARY)

    base.convert("RGB").save(ASSETS / "report_template.png", "PNG")


def make_detection_style() -> None:
    w, h = 1280, 800
    base = v_gradient((w, h), BG_SECONDARY, BG_PRIMARY).convert("RGBA")
    base.alpha_composite(dotted_grid(base, (w, h), step=44, alpha=12))
    d = ImageDraw.Draw(base)

    d.rounded_rectangle((120, 560, 560, 640), 14, fill=BG_CARD)
    d.rounded_rectangle((150, 380, 400, 560), 10, fill=(36, 52, 82))
    d.rounded_rectangle((168, 398, 382, 520), 8, fill=(52, 92, 160))
    d.rounded_rectangle((470, 480, 560, 560), 12, fill=(60, 48, 100))
    d.ellipse((660, 470, 780, 590), fill=(40, 90, 110))
    d.ellipse((672, 458, 768, 490), fill=(90, 200, 220))
    d.rectangle((840, 430, 1010, 560), fill=(120, 84, 40))
    d.rectangle((855, 410, 1000, 435), fill=(160, 110, 52))
    d.ellipse((1060, 470, 1180, 590), outline=(180, 190, 210), width=10)
    d.ellipse((1095, 505, 1145, 555), fill=CYAN)
    d.line((320, 660, 500, 700), fill=TEXT_MAIN, width=8)

    def det_box(x1, y1, x2, y2, color, label):
        d.rectangle((x1, y1, x2, y2), outline=color, width=3)
        length = 22
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            cx = x1 if sx < 0 else x2
            cy = y1 if sy < 0 else y2
            d.line((cx, cy, cx - sx * length, cy), fill=color, width=6)
            d.line((cx, cy, cx, cy - sy * length), fill=color, width=6)
        bbox = d.textbbox((0, 0), label, font=font(22))
        cw = bbox[2] - bbox[0] + 20
        d.rectangle((x1, y1 - 36, x1 + cw, y1 - 4), fill=color)
        d.text((x1 + 10, y1 - 33), label, font=font(22), fill=TEXT_MAIN)

    det_box(140, 370, 410, 570, ACCENT, "laptop  96%")
    det_box(458, 470, 570, 570, CYAN, "cell phone  91%")
    det_box(645, 450, 795, 605, PURPLE, "cup  88%")
    det_box(830, 400, 1020, 570, SUCCESS, "book  84%")
    det_box(1050, 460, 1190, 600, WARNING, "clock  79%")

    d.rectangle((0, h - 52, w, h), fill=BG_PRIMARY)
    d.rectangle((0, h - 55, w, h - 52), fill=ACCENT)
    d.text((16, h - 44), "👁 VisionAI · Object Detection Output Style",
           font=font(26), fill=TEXT_SECONDARY)

    base.convert("RGB").save(ASSETS / "detection_style.png", "PNG")


def make_error_illustration() -> None:
    w, h = 900, 650
    base = v_gradient((w, h), BG_SECONDARY, BG_PRIMARY).convert("RGBA")
    base.alpha_composite(dotted_grid(base, (w, h), step=40, alpha=12))
    d = ImageDraw.Draw(base)

    cx, cy = w / 2, 250
    for r, a in ((190, 26), (150, 40), (110, 55)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ACCENT + (a,), width=3)

    tri = [(cx, cy - 105), (cx - 120, cy + 90), (cx + 120, cy + 90)]
    inner = [(cx, cy - 72), (cx - 88, cy + 66), (cx + 88, cy + 66)]
    d.polygon(tri, fill=(38, 30, 20))
    for i in range(14):
        t = i / 14
        color = tuple(int(WARNING[k] + (WARNING[k] * 0.35) * t) for k in range(3))
        d.line([tri[i % 3], tri[(i + 1) % 3]], fill=color, width=12 - i // 3)
    d.polygon(inner, fill=BG_PRIMARY)
    d.text((cx - 18, cy - 60), "!", font=font(110), fill=WARNING)

    d.text((cx - 250, 470), "Analysis temporarily unavailable",
           font=font(34), fill=TEXT_MAIN)
    d.text((cx - 233, 522), "The AI service could not be reached. Please try again.",
           font=font(24, bold=False), fill=TEXT_SECONDARY)
    d.text((cx - 108, 590), "⚡ VisionAI", font=font(24), fill=ACCENT)

    base.convert("RGB").save(ASSETS / "error_illustration.png", "PNG")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    make_logo()
    make_banner()
    make_report_template()
    make_detection_style()
    make_error_illustration()
    for name in ("logo.png", "banner.png", "report_template.png",
                 "detection_style.png", "error_illustration.png"):
        path = ASSETS / name
        print(f"generated {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
