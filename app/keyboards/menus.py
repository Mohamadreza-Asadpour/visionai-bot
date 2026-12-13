from __future__ import annotations

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton as IKB
from aiogram.types import InlineKeyboardMarkup as IKM

from ..texts import t

MODES = {"detect", "ocr", "describe", "chart", "inspect", "screenshot"}


class MenuCB(CallbackData, prefix="menu"):

    action: str


class ToolCB(CallbackData, prefix="tool"):

    mode: str


class ActCB(CallbackData, prefix="act"):

    action: str


class SetCB(CallbackData, prefix="set"):

    key: str
    value: str = ""


class AdmCB(CallbackData, prefix="adm"):

    section: str
    page: int = 0


def _kb(rows: list[list[IKB]]) -> IKM:
    return IKM(inline_keyboard=rows)


def main_menu(lang: str) -> IKM:
    rows = [
        [IKB(text=t(lang, "btn_image_analysis"), callback_data=ToolCB(mode="describe").pack()),
         IKB(text=t(lang, "btn_object_detection"), callback_data=ToolCB(mode="detect").pack())],
        [IKB(text=t(lang, "btn_text_recognition"), callback_data=ToolCB(mode="ocr").pack()),
         IKB(text=t(lang, "btn_chart_analysis"), callback_data=ToolCB(mode="chart").pack())],
        [IKB(text=t(lang, "btn_compare"), callback_data=ToolCB(mode="compare").pack()),
         IKB(text=t(lang, "btn_inspection"), callback_data=ToolCB(mode="inspect").pack())],
        [IKB(text=t(lang, "btn_settings"), callback_data=MenuCB(action="settings").pack()),
         IKB(text=t(lang, "btn_about"), callback_data=MenuCB(action="about").pack())],
    ]
    return _kb(rows)


def image_menu(lang: str, screenshot: bool = False) -> IKM:
    rows: list[list[IKB]] = [
        [IKB(text=t(lang, "btn_detect"), callback_data=ToolCB(mode="detect").pack()),
         IKB(text=t(lang, "btn_ocr"), callback_data=ToolCB(mode="ocr").pack())],
        [IKB(text=t(lang, "btn_describe"), callback_data=ToolCB(mode="describe").pack()),
         IKB(text=t(lang, "btn_chart"), callback_data=ToolCB(mode="chart").pack())],
        [IKB(text=t(lang, "btn_inspect"), callback_data=ToolCB(mode="inspect").pack()),
         IKB(text=t(lang, "btn_screenshot"), callback_data=ToolCB(mode="screenshot").pack())],
    ]
    if screenshot:
        pass
    rows.append([IKB(text=t(lang, "btn_question"), callback_data=ToolCB(mode="question").pack())])
    rows.append([IKB(text=t(lang, "btn_cancel"), callback_data=ActCB(action="cancel").pack())])
    return _kb(rows)


def after_analysis(lang: str, mode: str) -> IKM:
    rows: list[list[IKB]] = [[
        IKB(text=t(lang, "btn_again"), callback_data=ActCB(action="again").pack()),
        IKB(text=t(lang, "btn_ask"), callback_data=ActCB(action="ask").pack()),
    ]]
    rows.append([IKB(text=t(lang, "btn_report"), callback_data=ActCB(action="report").pack())])
    rows.append([IKB(text=t(lang, "btn_home"), callback_data=MenuCB(action="home").pack())])
    return _kb(rows)


def after_compare(lang: str) -> IKM:
    rows = [
        [IKB(text=t(lang, "btn_compare_again"), callback_data=ActCB(action="compare_again").pack())],
        [IKB(text=t(lang, "btn_home"), callback_data=MenuCB(action="home").pack())],
    ]
    return _kb(rows)


def compare_waiting(lang: str) -> IKM:
    return _kb([[IKB(text=t(lang, "btn_cancel"), callback_data=ActCB(action="cancel").pack())]])


def qa_only(lang: str) -> IKM:
    return _kb([
        [IKB(text=t(lang, "btn_home"), callback_data=MenuCB(action="home").pack())],
    ])


def settings_menu(lang: str, *, language: str, detail: str, quality: str, updates: bool) -> IKM:

    def cycle(current: str, values: list[str]) -> str:
        return values[(values.index(current) + 1) % len(values)] if current in values else values[0]

    lang_value = t(language, f"val_{language}")
    next_lang = "fa" if language == "en" else "en"
    detail_value = t(language, f"val_{detail}")
    quality_value = t(language, f"val_{quality}")
    next_quality = cycle(quality, ["standard", "high"])
    updates_value = t(language, "val_on" if updates else "val_off")

    rows = [
        [IKB(text=f"{t(language, 'set_language')}: {lang_value} ▸",
             callback_data=SetCB(key="language", value=next_lang).pack())],
        [IKB(text=f"{t(language, 'set_detail')}: {detail_value} ▸",
             callback_data=SetCB(key="detail", value=cycle(detail, ["concise", "detailed"])).pack())],
        [IKB(text=f"{t(language, 'set_quality')}: {quality_value} ▸",
             callback_data=SetCB(key="quality", value=next_quality).pack())],
        [IKB(text=f"{t(language, 'set_updates')}: {updates_value} ▸",
             callback_data=SetCB(key="updates", value="off" if updates else "on").pack())],
        [IKB(text=t(language, "set_clear"), callback_data=SetCB(key="clear", value="").pack())],
        [IKB(text=t(language, "btn_home"), callback_data=MenuCB(action="home").pack())],
    ]
    return _kb(rows)


def settings_text(lang: str) -> str:
    return t(lang, "settings_title") + t(lang, "settings_hint")


def admin_main(lang: str) -> IKM:
    rows = [
        [IKB(text=t(lang, "adm_dash"), callback_data=AdmCB(section="dash", page=0).pack()),
         IKB(text=t(lang, "adm_stats"), callback_data=AdmCB(section="stats", page=0).pack())],
        [IKB(text=t(lang, "adm_users"), callback_data=AdmCB(section="users", page=0).pack()),
         IKB(text=t(lang, "adm_logs"), callback_data=AdmCB(section="logs", page=0).pack())],
        [IKB(text=t(lang, "adm_ai"), callback_data=AdmCB(section="ai", page=0).pack()),
         IKB(text=t(lang, "adm_cfg"), callback_data=AdmCB(section="cfg", page=0).pack())],
        [IKB(text=t(lang, "adm_test"), callback_data=AdmCB(section="test", page=0).pack())],
        [IKB(text=t(lang, "btn_home"), callback_data=MenuCB(action="home").pack())],
    ]
    return _kb(rows)


def admin_back(lang: str) -> IKM:
    return _kb([
        [IKB(text=t(lang, "adm_back"), callback_data=AdmCB(section="root", page=0).pack())],
    ])


def admin_pages(lang: str, section: str, page: int, pages: int) -> IKM:
    rows: list[list[IKB]] = []
    pager: list[IKB] = []
    if page > 0:
        pager.append(IKB(text="◀️", callback_data=AdmCB(section=section, page=page - 1).pack()))
    pager.append(IKB(text=t("en", "admin_page", page=page + 1, pages=max(pages, 1)),
                     callback_data=AdmCB(section=section, page=page).pack()))
    if page < pages - 1:
        pager.append(IKB(text="▶️", callback_data=AdmCB(section=section, page=page + 1).pack()))
    rows.append(pager)
    rows.append([IKB(text=t(lang, "adm_back"), callback_data=AdmCB(section="root", page=0).pack())])
    return _kb(rows)
