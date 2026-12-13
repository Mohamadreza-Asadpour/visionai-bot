from __future__ import annotations

import html
import re

DIVIDER = "━━━━━━━━━━━━━━━━"
BRAND = "👁 <b>VISIONAI</b>"
FOOTER = f"\n{DIVIDER}\n⚡ <i>Powered by VisionAI</i>"

PALETTE: dict[str, str] = {
    "bg_primary": "#0B1020",
    "bg_secondary": "#121A2B",
    "bg_card": "#182338",
    "accent": "#4F8CFF",
    "accent_cyan": "#36D6E8",
    "accent_purple": "#9875FF",
    "text_main": "#F5F7FF",
    "text_secondary": "#9BA8BD",
    "success": "#36D399",
    "warning": "#F5B942",
    "error": "#FF647C",
}

PALETTE_RGB: list[tuple[int, int, int]] = [
    (79, 140, 255),
    (54, 214, 232),
    (152, 117, 255),
    (54, 211, 153),
    (245, 185, 66),
    (255, 100, 124),
    (126, 178, 255),
    (94, 234, 212),
]


def esc(text: object) -> str:
    return html.escape(str(text), quote=False)


def bold(text: object) -> str:
    return f"<b>{esc(text)}</b>"


def italic(text: object) -> str:
    return f"<i>{esc(text)}</i>"


def code(text: object) -> str:
    return f"<code>{esc(text)}</code>"


def bullet(text: object) -> str:
    return f"• {text}"


def kv(label: object, value: object) -> str:
    return f"{esc(label)}: <b>{value}</b>"


def section(icon: str, title: str, body: str = "") -> str:
    head = f"{icon} <b>{esc(title)}</b>"
    return f"{head}\n{body}" if body else head


def titled_report(mode_title: str, body: str) -> str:
    return f"{BRAND} · <b>{esc(mode_title)}</b>\n{DIVIDER}\n\n{body.strip()}\n\n{DIVIDER}{FOOTER}"


def progress_message(note: str) -> str:
    return (
        "🔄 <b>Processing</b>\n\n"
        "VisionAI is examining your image…\n"
        f"{italic(note)}"
    )


_MD_BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
_MD_CODE = re.compile(r"`([^`]+)`")
_MD_HEADING = re.compile(r"^#{1,6}\s*(.+?)$", re.M)
_MD_BULLET = re.compile(r"^\s*[-*]\s+", re.M)
_MD_ITALIC = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
_MULTI_BLANK = re.compile(r"\n{3,}")


def sanitize_model_output(raw: str) -> str:
    text = html.escape(raw.strip(), quote=False)
    text = _MD_HEADING.sub(r"<b>\1</b>", text)
    text = _MD_BOLD.sub(r"<b>\1</b>", text)
    text = _MD_CODE.sub(r"<code>\1</code>", text)
    text = _MD_BULLET.sub("• ", text)
    text = _MD_ITALIC.sub(r"<i>\1</i>", text)
    text = _MULTI_BLANK.sub("\n\n", text)
    return text.strip()


_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    text = text.replace("<br>", "\n").replace("</blockquote>", "\n")
    text = _TAG_RE.sub("", text)
    text = html.unescape(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def blockquote(text: str, expandable: bool = False) -> str:
    attr = " expandable" if expandable else ""
    return f"<blockquote{attr}>{text}</blockquote>"


def truncate(text: str, limit: int = 400) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if "\n" in cut:
        cut = cut.rsplit("\n", 1)[0]
    return cut.rstrip(" ,;:") + " …"


def chunk_message(text: str, limit: int = 3900) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    current = ""
    for line in text.split("\n"):
        while len(line) > limit:
            parts.append(line[:limit])
            line = line[limit:]
        if len(current) + len(line) + 1 > limit:
            parts.append(current.rstrip("\n"))
            current = line
        else:
            current += ("\n" if current else "") + line
    if current.strip():
        parts.append(current)
    return parts or [text[:limit]]
