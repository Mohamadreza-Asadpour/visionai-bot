from __future__ import annotations

from .utils.formatting import DIVIDER

SUPPORTED_LANGUAGES = ("en", "fa")
LANGUAGE_NAMES = {"en": "English", "fa": "فارسی"}

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "welcome": (
            "👁️ <b>VISIONAI</b>\n"
            "<i>See Beyond the Image.</i>\n\n"
            "Your intelligent computer-vision assistant.\n"
            "━━━━━━━━━━━━━━━━\n"
            "🔍 Analyze images\n"
            "🎯 Detect objects\n"
            "📝 Extract text\n"
            "🧠 Understand visual content\n"
            "━━━━━━━━━━━━━━━━\n\n"
            "Send me an image, or select a tool below 👇"
        ),
        "help": (
            f"ℹ️ <b>VISIONAI — Help</b>\n{DIVIDER}\n\n"
            "<b>How it works</b>\n"
            "1. Send any photo or image file.\n"
            "2. Choose what VisionAI should do — or pick a tool first, then send the image.\n"
            "3. Ask follow-up questions about the image by simply typing.\n\n"
            "<b>Tools</b>\n"
            "🎯 <b>Object Detection</b> — find, label and count objects.\n"
            "📝 <b>Text Recognition</b> — extract text (English & Persian).\n"
            "🧠 <b>AI Image Analysis</b> — describe and interpret images.\n"
            "🖥 <b>Screenshot Analysis</b> — errors, UI and interfaces explained.\n"
            "📊 <b>Chart Analysis</b> — read charts, trends and numbers.\n"
            "🆚 <b>Compare Images</b> — similarities, differences and changes.\n"
            "🛠 <b>Visual Inspection</b> — quality, lighting and anomalies.\n\n"
            f"<b>Commands</b>\n{DIVIDER}\n"
            "/start — main menu\n"
            "/analyze — general image analysis\n"
            "/detect — object detection\n"
            "/ocr — text extraction\n"
            "/compare — image comparison\n"
            "/settings — language, detail & quality\n"
            "/cancel — cancel the current process\n"
            "/about — about VisionAI\n\n"
            "💡 Tip: after any analysis you can keep asking questions about the "
            "same image without uploading it again."
        ),
        "about": (
            f"👁 <b>VISIONAI</b> <i>v{ '{version}' }</i>\n"
            "<i>See Beyond the Image.</i>\n"
            f"{DIVIDER}\n\n"
            "An intelligent computer-vision assistant combining deep-learning "
            "object detection, OCR and a vision-language model.\n\n"
            "<b>Engine status</b>\n"
            "{vision_status}\n"
            "{yolo_status}\n"
            "{ocr_status}\n\n"
            "<b>Privacy</b>\n"
            "Images are analysed in temporary storage and automatically deleted "
            "when the session ends. No images are kept permanently.\n"
            f"\n<b>Users:</b> { '{users}' }"
        ),
        "image_received": (
            "📸 <b>Image Received</b>\n\n"
            "Your image is ready for analysis ({size}).\n"
            "What would you like VisionAI to do?"
        ),
        "screenshot_note": "\n\n🖥 <i>This looks like a screenshot — Screenshot Analysis is available too.</i>",
        "pending_detect": "📷 <b>Object Detection</b>\n\nSend me an image and I'll find and count every object in it.",
        "pending_ocr": "📝 <b>Text Recognition</b>\n\nSend me an image containing text (photo, scan or screenshot).",
        "pending_describe": "🧠 <b>AI Image Analysis</b>\n\nSend me an image — I'll describe and interpret it. You can also just ask questions about it.",
        "pending_chart": "📊 <b>Chart Analysis</b>\n\nSend me a chart or graph (bar, line, pie, scatter, financial…).",
        "pending_inspect": "🛠 <b>Visual Inspection</b>\n\nSend me an image — I'll check quality, lighting and possible anomalies.",
        "pending_screenshot": "🖥 <b>Screenshot Analysis</b>\n\nSend me a screenshot — errors, interfaces and problems explained.",
        "compare_first": "🆚 <b>Image Comparison</b>\n\nSend me the <b>first</b> image.",
        "compare_second": "✅ <b>First image saved.</b>\n\nNow send the <b>second</b> image to compare.",
        "compare_received_first": "📸 First image received ({size}).",
        "processing": "🔄 <b>Processing</b>\n\nVisionAI is examining your image…\n<i>{note}</i>",
        "note_detect": "🎯 Detecting objects.",
        "note_ocr": "📝 Extracting text.",
        "note_describe": "🧠 Analyzing visual information.",
        "note_chart": "📊 Reading the chart.",
        "note_inspect": "🛠 Measuring image quality.",
        "note_screenshot": "🖥 Interpreting the interface.",
        "note_compare": "🆚 Comparing your images.",
        "note_question": "🧠 Thinking about your question.",
        "title_detect": "OBJECT DETECTION",
        "title_ocr": "TEXT RECOGNITION",
        "title_describe": "IMAGE ANALYSIS",
        "title_chart": "CHART ANALYSIS",
        "title_inspect": "VISUAL INSPECTION",
        "title_screenshot": "SCREENSHOT ANALYSIS",
        "title_compare": "IMAGE COMPARISON",
        "title_question": "ANSWER",
        "mode_detect": "Object Detection",
        "mode_ocr": "Text Recognition",
        "mode_describe": "AI Image Analysis",
        "mode_chart": "Chart Analysis",
        "mode_inspect": "Visual Inspection",
        "mode_screenshot": "Screenshot Analysis",
        "mode_compare": "Image Comparison",
        "mode_question": "Question & Answer",
        "detect_none": "No objects were detected above the confidence threshold. Try a clearer or closer shot.",
        "detect_summary": "Total objects: <b>{total}</b> · {classes} classes",
        "ocr_empty": "I couldn't find readable text in this image. Try a sharper photo, better lighting, or a closer crop.",
        "ocr_meta": "Engine: <b>{engine}</b> · {words} words · {chars} chars",
        "ocr_copy_hint": "💡 Select the text above to copy it.",
        "after_hint": "You can keep asking questions about this image — just type.",
        "ask_hint": "💬 <b>Ask about this image</b>\n\nType your question — for example:\n<i>What is happening in this scene?</i>",
        "qa_no_image": "🤔 First send me an image, then ask your question about it.",
        "cancel_done": "✅ <b>Cancelled.</b> Temporary data cleared.\n\nSend a new image whenever you're ready.",
        "cancel_nothing": "There is no running process to cancel.",
        "settings_title": f"⚙️ <b>VisionAI Settings</b>\n{DIVIDER}",
        "settings_hint": "\n\nTap an option to change it.",
        "set_language": "🌐 Response Language",
        "set_detail": "📝 Response Detail",
        "set_quality": "🖼 Image Quality",
        "set_updates": "🔔 Processing Updates",
        "set_clear": "🗑 Clear Image Context",
        "cleared_context": "🗑 Image context and temporary files cleared.",
        "saved": "✅ Saved",
        "val_en": "English",
        "val_fa": "فارسی",
        "val_concise": "Concise",
        "val_detailed": "Detailed",
        "val_high": "High",
        "val_standard": "Standard",
        "val_on": "On",
        "val_off": "Off",
        "btn_detect": "🔍 Detect Objects",
        "btn_ocr": "📝 Extract Text",
        "btn_describe": "🧠 Describe Image",
        "btn_chart": "📊 Analyze Chart",
        "btn_inspect": "🛠 Inspect Image",
        "btn_screenshot": "🖥 Analyze Screenshot",
        "btn_question": "❓ Ask a Question",
        "btn_cancel": "❌ Cancel",
        "btn_again": "🔄 Analyze Again",
        "btn_ask": "❓ Ask About This Image",
        "btn_report": "📥 Download Report",
        "btn_home": "🏠 Main Menu",
        "btn_about": "ℹ️ About",
        "btn_settings": "⚙️ Settings",
        "btn_compare_again": "🔄 Compare Again",
        "btn_image_analysis": "🔍 Image Analysis",
        "btn_object_detection": "🎯 Object Detection",
        "btn_text_recognition": "📝 Text Recognition",
        "btn_chart_analysis": "📊 Chart Analysis",
        "btn_compare": "🆚 Compare Images",
        "btn_inspection": "🛠 Visual Inspection",
        "err_invalid_image": "⚠️ That file doesn't look like a valid image.\nSend a photo, or a document in JPEG / PNG / WebP / BMP / TIFF format.",
        "err_too_large": "⚠️ This image exceeds the size limit of {max} MB.\nPlease send a smaller version.",
        "err_download": "⚠️ I couldn't download the image from Telegram. Please try again.",
        "err_generic": "😕 Something went wrong while processing your request.\nThe error has been logged — please try again.",
        "err_timeout": "⏱ The analysis took too long and was stopped. Please try again.",
        "err_rate_limit": "⏳ You're sending requests too quickly. Please wait a moment and try again.",
        "err_daily_limit": "📅 You've reached today's usage limit ({max} requests). Please try again tomorrow.",
        "err_vlm_missing": "🧠 <b>AI analysis is not configured.</b>\n\nThis feature needs a vision-language model. The administrator has to set <code>VISION_API_URL</code>, <code>VISION_API_KEY</code> and <code>VISION_MODEL</code> in the bot configuration.",
        "err_album": "📚 Albums aren't supported yet — please send images one at a time.",
        "err_unsupported": "🤷 I can only analyse images for now. Send a photo or image file, or use /help.",
        "report_caption": "📄 VisionAI analysis report — {ts}",
        "report_file": "visionai_report_{ts}.txt",
        "local_note": "📐 <b>Local measurements</b> (computed exactly on-device):",
        "ai_section": "🧠 <b>AI analysis</b>",
        "ai_unavailable_note": "🧠 AI interpretation is unavailable — the vision-language model is not configured. Local measurements above are still valid.",
        "admin_denied": "⛔ This command is for administrators only.",
        "admin_title": f"🛠 <b>VISIONAI ADMIN</b>\n{DIVIDER}",
        "adm_dash": "📊 Dashboard",
        "adm_users": "👥 Users",
        "adm_stats": "📈 Usage Statistics",
        "adm_ai": "🧠 AI Service Status",
        "adm_cfg": "⚙️ Bot Configuration",
        "adm_logs": "📋 Activity Logs",
        "adm_test": "🧪 Test AI Connection",
        "adm_back": "⬅️ Back",
        "admin_empty": "No data yet.",
        "admin_page": "Page {page}/{pages}",
        "test_ok": "✅ <b>AI connection OK</b>\nModel: <b>{model}</b>\nLatency: {ms} ms\nModel replied: <code>{answer}</code>",
        "test_fail": "❌ <b>AI connection failed</b>\n<code>{error}</code>",
        "status_configured": "🟢 Vision model: <b>{model}</b> via {provider}",
        "status_missing": "🔴 Vision model: not configured (set VISION_* in .env)",
        "status_yolo": "🟢 Object detection: YOLO <code>{model}</code>",
        "status_yolo_missing": "🟡 Object detection: YOLO not installed — using the vision model instead",
        "status_ocr": "🟢 OCR: <b>{engine}</b>",
    },

    "fa": {
        "welcome": (
            "👁️ <b>VISIONAI</b>\n"
            "<i>فراتر از تصویر ببینید.</i>\n\n"
            "دستیار هوشمند بینایی کامپیوتر شما.\n"
            "━━━━━━━━━━━━━━━━\n"
            "🔍 تحلیل تصویر\n"
            "🎯 تشخیص اشیاء\n"
            "📝 استخراج متن\n"
            "🧠 درک محتوای بصری\n"
            "━━━━━━━━━━━━━━━━\n\n"
            "یک تصویر بفرستید یا یکی از ابزارهای زیر را انتخاب کنید 👇"
        ),
        "help": (
            f"ℹ️ <b>VISIONAI — راهنما</b>\n{DIVIDER}\n\n"
            "<b>روش استفاده</b>\n"
            "۱. هر عکس یا فایل تصویری بفرستید.\n"
            "۲. انتخاب کنید VisionAI چه کاری انجام دهد — یا ابتدا ابزار را انتخاب کنید و سپس تصویر را بفرستید.\n"
            "۳. برای پرسش‌های بعدی درباره تصویر، کافی است تایپ کنید.\n\n"
            "<b>ابزارها</b>\n"
            "🎯 <b>تشخیص اشیاء</b> — یافتن، برچسب‌گذاری و شمارش اشیاء.\n"
            "📝 <b>تشخیص متن</b> — استخراج متن (انگلیسی و فارسی).\n"
            "🧠 <b>تحلیل هوشمند تصویر</b> — توصیف و تفسیر تصاویر.\n"
            "🖥 <b>تحلیل اسکرین‌شات</b> — توضیح خطاها، رابط کاربری و مشکلات.\n"
            "📊 <b>تحلیل نمودار</b> — خواندن نمودارها، روندها و اعداد.\n"
            "🆚 <b>مقایسه تصاویر</b> — شباهت‌ها، تفاوت‌ها و تغییرات.\n"
            "🛠 <b>بازرسی تصویر</b> — کیفیت، نورپردازی و ناهنجاری‌ها.\n\n"
            f"<b>دستورات</b>\n{DIVIDER}\n"
            "/start — منوی اصلی\n"
            "/analyze — تحلیل عمومی تصویر\n"
            "/detect — تشخیص اشیاء\n"
            "/ocr — استخراج متن\n"
            "/compare — مقایسه تصاویر\n"
            "/settings — زبان، میزان جزئیات و کیفیت\n"
            "/cancel — لغو فرایند جاری\n"
            "/about — درباره VisionAI\n\n"
            "💡 نکته: پس از هر تحلیل می‌توانید درباره همان تصویر سؤال بپرسید، بدون اینکه دوباره آپلود کنید."
        ),
        "about": (
            f"👁 <b>VISIONAI</b> <i>v{ '{version}' }</i>\n"
            "<i>فراتر از تصویر ببینید.</i>\n"
            f"{DIVIDER}\n\n"
            "دستیار هوشمند بینایی کامپیوتر با ترکیب تشخیص اشیاء یادگیری عمیق، "
            "OCR و مدل زبانی-بینایی.\n\n"
            "<b>وضعیت موتورها</b>\n"
            "{vision_status}\n"
            "{yolo_status}\n"
            "{ocr_status}\n\n"
            "<b>حریم خصوصی</b>\n"
            "تصاویر در فضای موقت تحلیل شده و پس از پایان نشست به‌طور خودکار حذف می‌شوند. "
            "هیچ تصویری به‌صورت دائمی نگه‌داری نمی‌شود.\n"
            f"\n<b>کاربران:</b> { '{users}' }"
        ),
        "image_received": (
            "📸 <b>تصویر دریافت شد</b>\n\n"
            "تصویر شما آماده تحلیل است ({size}).\n"
            "چه کاری برایتان انجام دهم؟"
        ),
        "screenshot_note": "\n\n🖥 <i>به نظر می‌رسد اسکرین‌شات است — گزینه تحلیل اسکرین‌شات هم فعال است.</i>",
        "pending_detect": "📷 <b>تشخیص اشیاء</b>\n\nیک تصویر بفرستید تا اشیاء داخل آن را پیدا و شمارش کنم.",
        "pending_ocr": "📝 <b>تشخیص متن</b>\n\nتصویری حاوی متن بفرستید (عکس، اسکن یا اسکرین‌شات).",
        "pending_describe": "🧠 <b>تحلیل هوشمند تصویر</b>\n\nیک تصویر بفرستید تا آن را توصیف و تفسیر کنم. همچنین می‌توانید مستقیماً درباره آن سؤال بپرسید.",
        "pending_chart": "📊 <b>تحلیل نمودار</b>\n\nنمودار یا گراف بفرستید (میله‌ای، خطی، دایره‌ای، پراکندگی، مالی…).",
        "pending_inspect": "🛠 <b>بازرسی تصویر</b>\n\nیک تصویر بفرستید تا کیفیت، نورپردازی و ناهنجاری‌های احتمالی را بررسی کنم.",
        "pending_screenshot": "🖥 <b>تحلیل اسکرین‌شات</b>\n\nاسکرین‌شات بفرستید — خطاها، رابط کاربری و مشکلات را توضیح می‌دهم.",
        "compare_first": "🆚 <b>مقایسه تصاویر</b>\n\n<b>تصویر اول</b> را بفرستید.",
        "compare_second": "✅ <b>تصویر اول ذخیره شد.</b>\n\nاکنون <b>تصویر دوم</b> را بفرستید تا مقایسه کنم.",
        "compare_received_first": "📸 تصویر اول دریافت شد ({size}).",
        "processing": "🔄 <b>در حال پردازش</b>\n\nVisionAI در حال بررسی تصویر شماست…\n<i>{note}</i>",
        "note_detect": "🎯 در حال تشخیص اشیاء.",
        "note_ocr": "📝 در حال استخراج متن.",
        "note_describe": "🧠 در حال تحلیل اطلاعات بصری.",
        "note_chart": "📊 در حال خواندن نمودار.",
        "note_inspect": "🛠 در حال اندازه‌گیری کیفیت تصویر.",
        "note_screenshot": "🖥 در حال تفسیر رابط کاربری.",
        "note_compare": "🆚 در حال مقایسه تصاویر.",
        "note_question": "🧠 در حال فکر کردن به سؤال شما.",
        "title_detect": "تشخیص اشیاء",
        "title_ocr": "تشخیص متن",
        "title_describe": "تحلیل تصویر",
        "title_chart": "تحلیل نمودار",
        "title_inspect": "بازرسی بصری",
        "title_screenshot": "تحلیل اسکرین‌شات",
        "title_compare": "مقایسه تصاویر",
        "title_question": "پاسخ",
        "mode_detect": "تشخیص اشیاء",
        "mode_ocr": "تشخیص متن",
        "mode_describe": "تحلیل هوشمند تصویر",
        "mode_chart": "تحلیل نمودار",
        "mode_inspect": "بازرسی تصویر",
        "mode_screenshot": "تحلیل اسکرین‌شات",
        "mode_compare": "مقایسه تصاویر",
        "mode_question": "پرسش و پاسخ",
        "detect_none": "هیچ شیءای با سطح اطمینان کافی پیدا نشد. عکس واضح‌تر یا نزدیک‌تر امتحان کنید.",
        "detect_summary": "مجموع اشیاء: <b>{total}</b> · {classes} نوع",
        "ocr_empty": "متنی قابل خواندن در این تصویر پیدا نکردم. عکس واضح‌تر، نور بهتر یا برش نزدیک‌تر امتحان کنید.",
        "ocr_meta": "موتور: <b>{engine}</b> · {words} واژه · {chars} نویسه",
        "ocr_copy_hint": "💡 برای کپی کردن، متن بالا را انتخاب کنید.",
        "after_hint": "می‌توانید درباره همین تصویر سؤال بپرسید — کافی است تایپ کنید.",
        "ask_hint": "💬 <b>پرسش درباره این تصویر</b>\n\nسؤال خود را تایپ کنید — مثلاً:\n<i>در این صحنه چه اتفاقی افتاده؟</i>",
        "qa_no_image": "🤔 ابتدا یک تصویر بفرستید، سپس درباره‌اش سؤال بپرسید.",
        "cancel_done": "✅ <b>لغو شد.</b> داده‌های موقت پاک شدند.\n\nهر وقت خواستید تصویر جدیدی بفرستید.",
        "cancel_nothing": "فرایند فعالی برای لغو وجود ندارد.",
        "settings_title": f"⚙️ <b>تنظیمات VisionAI</b>\n{DIVIDER}",
        "settings_hint": "\n\nبرای تغییر، روی هر گزینه بزنید.",
        "set_language": "🌐 زبان پاسخ",
        "set_detail": "📝 میزان جزئیات پاسخ",
        "set_quality": "🖼 کیفیت تصویر",
        "set_updates": "🔔 به‌روزرسانی‌های پردازش",
        "set_clear": "🗑 پاک کردن زمینه تصویر",
        "cleared_context": "🗑 زمینه تصویر و فایل‌های موقت پاک شدند.",
        "saved": "✅ ذخیره شد",
        "val_en": "English",
        "val_fa": "فارسی",
        "val_concise": "مختصر",
        "val_detailed": "مفصل",
        "val_high": "بالا",
        "val_standard": "استاندارد",
        "val_on": "روشن",
        "val_off": "خاموش",
        "btn_detect": "🔍 تشخیص اشیاء",
        "btn_ocr": "📝 استخراج متن",
        "btn_describe": "🧠 توصیف تصویر",
        "btn_chart": "📊 تحلیل نمودار",
        "btn_inspect": "🛠 بازرسی تصویر",
        "btn_screenshot": "🖥 تحلیل اسکرین‌شات",
        "btn_question": "❓ پرسش از تصویر",
        "btn_cancel": "❌ لغو",
        "btn_again": "🔄 تحلیل دوباره",
        "btn_ask": "❓ پرسش درباره این تصویر",
        "btn_report": "📥 دریافت گزارش",
        "btn_home": "🏠 منوی اصلی",
        "btn_about": "ℹ️ درباره",
        "btn_settings": "⚙️ تنظیمات",
        "btn_compare_again": "🔄 مقایسه دوباره",
        "btn_image_analysis": "🔍 تحلیل تصویر",
        "btn_object_detection": "🎯 تشخیص اشیاء",
        "btn_text_recognition": "📝 تشخیص متن",
        "btn_chart_analysis": "📊 تحلیل نمودار",
        "btn_compare": "🆚 مقایسه تصاویر",
        "btn_inspection": "🛠 بازرسی بصری",
        "err_invalid_image": "⚠️ این فایل یک تصویر معتبر به نظر نمی‌رسد.\nعکس بفرستید یا فایلی با قالب JPEG / PNG / WebP / BMP / TIFF ارسال کنید.",
        "err_too_large": "⚠️ حجم این تصویر بیشتر از حد مجاز ({max} مگابایت) است.\nلطفاً نسخه کوچک‌تری بفرستید.",
        "err_download": "⚠️ دریافت تصویر از تلگرام ممکن نشد. لطفاً دوباره تلاش کنید.",
        "err_generic": "😕 هنگام پردازش درخواست شما خطایی رخ داد.\nخطا ثبت شد — لطفاً دوباره تلاش کنید.",
        "err_timeout": "⏱ تحلیل بیش از حد طول کشید و متوقف شد. لطفاً دوباره تلاش کنید.",
        "err_rate_limit": "⏳ درخواست‌ها را خیلی سریع می‌فرستید. لطفاً کمی صبر کنید و دوباره تلاش کنید.",
        "err_daily_limit": "📅 به سقف مصرف امروز ({max} درخواست) رسیده‌اید. لطفاً فردا دوباره تلاش کنید.",
        "err_vlm_missing": "🧠 <b>تحلیل هوشمند پیکربندی نشده است.</b>\n\nاین قابلیت به مدل زبانی-بینایی نیاز دارد. مدیر باید <code>VISION_API_URL</code>، <code>VISION_API_KEY</code> و <code>VISION_MODEL</code> را در تنظیمات ربات مقداردهی کند.",
        "err_album": "📚 آلبوم‌ها هنوز پشتیبانی نمی‌شوند — لطفاً تصاویر را یکی‌یکی بفرستید.",
        "err_unsupported": "🤷 فعلاً فقط تصاویر را تحلیل می‌کنم. عکس یا فایل تصویری بفرستید، یا /help را ببینید.",
        "report_caption": "📄 گزارش تحلیل VisionAI — {ts}",
        "report_file": "visionai_report_{ts}.txt",
        "local_note": "📐 <b>اندازه‌گیری‌های محلی</b> (محاسبه دقیق روی دستگاه):",
        "ai_section": "🧠 <b>تحلیل هوشمند</b>",
        "ai_unavailable_note": "🧠 تفسیر هوشمند در دسترس نیست — مدل زبانی-بینایی پیکربندی نشده است. اندازه‌گیری‌های محلی بالا همچنان معتبرند.",
        "admin_denied": "⛔ این دستور فقط برای مدیران است.",
        "admin_title": f"🛠 <b>پنل مدیریت VISIONAI</b>\n{DIVIDER}",
        "adm_dash": "📊 داشبورد",
        "adm_users": "👥 کاربران",
        "adm_stats": "📈 آمار استفاده",
        "adm_ai": "🧠 وضعیت سرویس هوش مصنوعی",
        "adm_cfg": "⚙️ پیکربندی ربات",
        "adm_logs": "📋 گزارش فعالیت",
        "adm_test": "🧪 آزمایش اتصال هوش مصنوعی",
        "adm_back": "⬅️ بازگشت",
        "admin_empty": "هنوز داده‌ای وجود ندارد.",
        "admin_page": "صفحه {page}/{pages}",
        "test_ok": "✅ <b>اتصال هوش مصنوعی سالم است</b>\nمدل: <b>{model}</b>\nتأخیر: {ms} میلی‌ثانیه\nپاسخ مدل: <code>{answer}</code>",
        "test_fail": "❌ <b>اتصال هوش مصنوعی ناموفق بود</b>\n<code>{error}</code>",
        "status_configured": "🟢 مدل بینایی: <b>{model}</b> از طریق {provider}",
        "status_missing": "🔴 مدل بینایی: پیکربندی نشده (VISION_* را در .env تنظیم کنید)",
        "status_yolo": "🟢 تشخیص اشیاء: YOLO <code>{model}</code>",
        "status_yolo_missing": "🟡 تشخیص اشیاء: YOLO نصب نیست — از مدل بینایی استفاده می‌شود",
        "status_ocr": "🟢 OCR: <b>{engine}</b>",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    lang = lang if lang in SUPPORTED_LANGUAGES else "en"
    template = TEXTS[lang].get(key) or TEXTS["en"].get(key) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, IndexError):
            return template
    return template


def mode_title(lang: str, mode: str) -> str:
    return t(lang, f"mode_{mode}")


def result_title(lang: str, mode: str) -> str:
    return t(lang, f"title_{mode}")
