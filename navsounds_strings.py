# -*- coding: utf-8 -*-
# Navigation Sound Effects for Orca
# Copyright (C) 2026 Ahmed Samy
# Copyright (C) 2026 Khaled El-Sharkawy
#
# This program is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation; version 2 of the License.
#
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
# FOR A PARTICULAR PURPOSE. See the GNU General Public License for more
# details.
#
# You should have received a copy of the GNU General Public License along with
# this program; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

"""Every user-facing string in one place, in English and in Arabic.

The English names are the ones NVDA uses, so someone coming from the Windows
add-on hears the same words: "check box", "edit", "tree view item", not this
port's own vocabulary. The Arabic ones follow NVDA's Arabic translation of the
same roles and states wherever it has one, and Modern Standard Arabic
everywhere else.

Nothing outside this file should hold a user-facing literal. The code asks for
a key, and the language is chosen once, from the settings file or from the
desktop's own language, so a call site never has to know which language is
active.
"""

import os

# The language in use. It is set from the settings file when the add-on loads
# and whenever the settings are saved, never written to directly.
LANGUAGE = "en"

# What the settings file may hold: "auto" follows the desktop.
CHOICES = ("auto", "en", "ar")
DEFAULT_CHOICE = "auto"

ROLES = {
	"push_button": "button",
	"toggle_button": "toggle button",
	"button": "button",
	"check_box": "check box",
	"radio_button": "radio button",
	"combo_box": "combo box",
	"link": "link",
	"visited": "visited link",
	"heading": "heading",
	"list_item": "list item",
	"tree_item": "tree view item",
	"menu_item": "menu item",
	"check_menu_item": "check menu item",
	"radio_menu_item": "radio menu item",
	"page_tab": "page tab",
	"table": "table",
	"table_cell": "table cell",
	"slider": "slider",
	"spin_button": "spin button",
	"entry": "edit",
	"password_text": "password edit",
	"terminal": "terminal",
	"text": "text",
	"static": "text",
	"paragraph": "paragraph",
	"icon": "icon",
	"dialog": "dialog",
	"alert": "alert",
	"status_bar": "status bar",
	"progress_bar": "progress bar",
	"tool_tip": "tool tip",
	"editbar": "edit bar",
	"tree": "tree view",
	"column_header": "column header",
	"table_row": "table row",
	"row_header": "row header",
	"push_button_menu": "button menu",
	"tearoff_menu_item": "tear off menu item",
	"tree_table": "tree table",
	"document_frame": "document",
	"document_web": "document",
	"document_text": "document",
	"document_email": "document",
	"document_presentation": "document",
	"document_spreadsheet": "document",
}

STATES = {
	"checked": "checked",
	"not_checked": "not checked",
	"pressed": "pressed",
	"not_pressed": "not pressed",
	"half_pressed": "half pressed",
	"expanded": "expanded",
	"collapsed": "collapsed",
	"selected": "selected",
	"not_selected": "not selected",
	"focused": "focused",
	"focusable": "focusable",
	"editable": "editable",
	"read_only": "read only",
	"required": "required",
	"invalid_entry": "invalid entry",
	"unavailable": "unavailable",
	"visited": "visited",
	"has_popup": "has popup",
}

MESSAGES = {
	"settings.title": "Navigation Sound Effects for Orca, version {version}. Every change is saved to the settings file.",
	"settings.config_path": "Settings file: {path}",
	"settings.language": "Language:",
	"settings.language_auto": "Automatic (system language)",
	"settings.language_en": "English",
	"settings.language_ar": "Arabic",
	"settings.import": "Import a pack from a zip file",
	"settings.cancel": "Cancel",
	"settings.save": "Save",
	"settings.open": "Open",
	"settings.zip_files": "zip files",
	"settings.chooser_title": "Choose a sound pack zip file",
	"settings.section.elements": "Element sounds",
	"settings.master": "Sounds are on (master switch)",
	"settings.pack": "Sound pack:",
	"settings.preview": "Preview",
	"settings.element_sounds": "Play element sounds",
	"settings.arrow_sounds": "Arrow navigation sounds inside content",
	"settings.say_roles": "Say the role name with the sound",
	"settings.say_states": "Say the element state with the sound",
	"settings.store": "Open the sound store",
	"settings.themes_folder": "Open the imported packs folder",
	"settings.bundled_folder": "Open the bundled sounds folder",
	"settings.explorer": "Sound explorer: hear every role",
	"settings.volume": "Volume:",
	"settings.mouse": "Mouse hover sounds",
	"settings.mouse_delay": "Mouse sound delay (milliseconds):",
	"settings.section.typing": "Typing sounds",
	"settings.typing_sounds": "Play typing sounds",
	"settings.typing_pack": "Typing pack:",
	"settings.typing_text_only": "Typing sounds in text fields only",
	"settings.section.shortcut": "Shortcut",
	"settings.shortcut": "On and off shortcut:",
	"settings.double": "Pressing twice does:",
	"settings.double.typing": "Toggle the typing sounds (as NVDA does)",
	"settings.double.role": "Say the role of the current element",
	"settings.shortcut_note": "If you change the shortcut, close Orca and open it again (orca --replace) so it takes effect. Opening these settings from inside Orca: {settings}. Sound explorer from inside Orca: {explorer}.",
	"settings.imported_pack": "{title} (imported)",
	"settings.import_done": "Pack {name} was added with {count} sounds, for {kind}.",
	"settings.import_cleaned": " Metadata was removed from {count} files.",
	"settings.import_press_save": " Press Save.",
	"settings.kind.elements": "element sounds",
	"settings.kind.typing": "typing sounds",
	"settings.empty_pack": "This pack has no sounds.",
	"settings.empty_typing": "This typing pack has no sounds.",
	"settings.store_opened": "The sound store opened in the browser.",
	"settings.store_failed": "Cannot open the store. Address: {url}",
	"settings.themes_opened": "The imported packs folder opened.",
	"settings.bundled_opened": "The bundled sounds folder opened.",
	"settings.folder_failed": "Cannot open the folder: {error}",
	"settings.explorer_failed": "Cannot open the sound explorer: {error}",
	"settings.import_failed": "The import failed: {error}",
	"settings.ask_kind": "Does this pack hold element sounds or typing sounds?",
	"settings.ask_elements": "Element sounds",
	"settings.ask_typing": "Typing sounds",
	"settings.saved_status": "The settings were saved.",
	"settings.saved": "The settings were saved.\nElement sounds: {nav}\nTyping sounds: {typing}",
	"settings.save_failed_status": "Cannot write the settings file: {path}",
	"settings.save_failed": "Cannot write the settings file at:\n{path}\n\nThe file or the folder is probably not yours. Try this command in a terminal:\n{sudo}",
	"explorer.title": "Sound explorer - Navigation Sound Effects",
	"explorer.hint": "Move through the list with the up and down arrows. You hear the role name, then the sound the pack plays for it. Enter plays it again.",
	"explorer.pack": "Pack:",
	"explorer.column": "Role",
	"explorer.replay": "Play again",
	"explorer.close": "Close",
	"explorer.playing": "{name}: plays sound {sound}",
	"explorer.no_sound": "{name}: no sound in this pack",
	"explorer.state_playing": "State {name}: plays sound {sound}",
	"explorer.state_no_sound": "State {name}: no sound in this pack",
	"explorer.summary": "Pack {pack}: {total} roles and states, {with_sound} with a sound and {silent} silent.",
	"speak.elements_on": "Element sounds on",
	"speak.elements_off": "Element sounds off",
	"speak.typing_on": "Typing sounds on",
	"speak.typing_off": "Typing sounds off",
	"speak.no_element": "Cannot tell the current element",
	"speak.settings_missing": "The settings file is missing",
	"speak.explorer_missing": "The sound explorer file is missing",
	"speak.explorer_opened": "Sound explorer opened",
}

# The Arabic tables use the same keys as the English ones, so a key added in
# one language and forgotten in the other is caught by the tests.
ROLES_AR = {
	"push_button": "زر",
	"toggle_button": "زر تبديل",
	"button": "زر",
	"check_box": "مربع تحديد",
	"radio_button": "زر اختيار",
	"combo_box": "صندوق خيارات",
	"link": "رابط",
	"visited": "رابط تمت زيارته",
	"heading": "رأس موضوع",
	"list_item": "عنصر قائمة",
	"tree_item": "عنصر عرض شجري",
	"menu_item": "عنصر قائمة",
	"check_menu_item": "تحديد عنصر قائمة",
	"radio_menu_item": "زر اختيار عنصر قائمة",
	"page_tab": "علامة تبويب",
	"table": "جدول",
	"table_cell": "خلية جدول",
	"slider": "شريط سحب",
	"spin_button": "زر سردي",
	"entry": "تحرير",
	"password_text": "مربع تحرير كلمة المرور",
	"terminal": "طرفية",
	"text": "نص",
	"static": "نص",
	"paragraph": "فقرة",
	"icon": "أيقونة",
	"dialog": "محاورة",
	"alert": "تنبيه",
	"status_bar": "شريط الحالة",
	"progress_bar": "شريط التقدم",
	"tool_tip": "رسالة إرشادية",
	"editbar": "شريط التحرير",
	"tree": "عرض شجري",
	"column_header": "رأس العمود",
	"table_row": "صف جدول",
	"row_header": "رأس الصف",
	"push_button_menu": "زر قائمة",
	"tearoff_menu_item": "عنصر قائمة مختصرة",
	"tree_table": "جدول شجري",
	"document_frame": "مستند",
	"document_web": "مستند",
	"document_text": "مستند",
	"document_email": "مستند",
	"document_presentation": "مستند",
	"document_spreadsheet": "مستند",
}

STATES_AR = {
	"checked": "محدد",
	"not_checked": "غير محدد",
	"pressed": "مضغوط",
	"not_pressed": "غير مضغوط",
	"half_pressed": "مضغوط جزئيًا",
	"expanded": "موسّع",
	"collapsed": "مطوي",
	"selected": "مُحدَّد",
	"not_selected": "غير محدد",
	"focused": "نشط",
	"focusable": "قابل للتركيز",
	"editable": "يمكن تحريره",
	"read_only": "للقراءة فقط",
	"required": "مطلوب",
	"invalid_entry": "إدخال خاطئ",
	"unavailable": "غير متاح",
	"visited": "تمت زيارته",
	"has_popup": "له قائمة منبثقة",
}

MESSAGES_AR = {
	"settings.title": "أصوات التنقل لأوركا، الإصدار {version}. كل تغيير يُحفظ في ملف الإعدادات.",
	"settings.config_path": "ملف الإعدادات: {path}",
	"settings.language": "اللغة:",
	"settings.language_auto": "تلقائي (لغة النظام)",
	"settings.language_en": "الإنجليزية",
	"settings.language_ar": "العربية",
	"settings.import": "استيراد حزمة من ملف zip",
	"settings.cancel": "إلغاء",
	"settings.save": "حفظ",
	"settings.open": "فتح",
	"settings.zip_files": "ملفات zip",
	"settings.chooser_title": "اختر ملف حزمة أصوات بصيغة zip",
	"settings.section.elements": "أصوات العناصر",
	"settings.master": "الأصوات مفعّلة (المفتاح الرئيسي)",
	"settings.pack": "حزمة الأصوات:",
	"settings.preview": "معاينة",
	"settings.element_sounds": "تشغيل أصوات العناصر",
	"settings.arrow_sounds": "أصوات التنقل بالأسهم داخل المحتوى",
	"settings.say_roles": "نطق اسم الدور مع الصوت",
	"settings.say_states": "نطق حالة العنصر مع الصوت",
	"settings.store": "فتح متجر الأصوات",
	"settings.themes_folder": "فتح مجلد الحزم المستوردة",
	"settings.bundled_folder": "فتح مجلد الأصوات المرفقة",
	"settings.explorer": "مستكشف الأصوات: اسمع كل دور",
	"settings.volume": "مستوى الصوت:",
	"settings.mouse": "أصوات مرور مؤشر الفأرة",
	"settings.mouse_delay": "تأخير صوت الفأرة (بالمللي ثانية):",
	"settings.section.typing": "أصوات الكتابة",
	"settings.typing_sounds": "تشغيل أصوات الكتابة",
	"settings.typing_pack": "حزمة الكتابة:",
	"settings.typing_text_only": "أصوات الكتابة في حقول النص فقط",
	"settings.section.shortcut": "الاختصار",
	"settings.shortcut": "اختصار التشغيل والإيقاف:",
	"settings.double": "الضغط مرتين يقوم بـ:",
	"settings.double.typing": "تبديل أصوات الكتابة (كما في NVDA)",
	"settings.double.role": "نطق دور العنصر الحالي",
	"settings.shortcut_note": "إذا غيّرت الاختصار، فأغلق أوركا وافتحه من جديد (orca --replace) حتى يسري. فتح هذه الإعدادات من داخل أوركا: {settings}. مستكشف الأصوات من داخل أوركا: {explorer}.",
	"settings.imported_pack": "{title} (مستوردة)",
	"settings.import_done": "أُضيفت الحزمة {name} وفيها {count} صوتًا لأصوات {kind}.",
	"settings.import_cleaned": " أُزيلت البيانات الوصفية من {count} ملفًا.",
	"settings.import_press_save": " اضغط حفظ.",
	"settings.kind.elements": "العناصر",
	"settings.kind.typing": "الكتابة",
	"settings.empty_pack": "لا توجد أصوات في هذه الحزمة.",
	"settings.empty_typing": "لا توجد أصوات في حزمة الكتابة هذه.",
	"settings.store_opened": "فُتح متجر الأصوات في المتصفح.",
	"settings.store_failed": "تعذّر فتح المتجر. العنوان: {url}",
	"settings.themes_opened": "فُتح مجلد الحزم المستوردة.",
	"settings.bundled_opened": "فُتح مجلد الأصوات المرفقة.",
	"settings.folder_failed": "تعذّر فتح المجلد: {error}",
	"settings.explorer_failed": "تعذّر فتح مستكشف الأصوات: {error}",
	"settings.import_failed": "فشل الاستيراد: {error}",
	"settings.ask_kind": "هل تحتوي هذه الحزمة على أصوات عناصر أم أصوات كتابة؟",
	"settings.ask_elements": "أصوات العناصر",
	"settings.ask_typing": "أصوات الكتابة",
	"settings.saved_status": "حُفظت الإعدادات.",
	"settings.saved": "حُفظت الإعدادات.\nأصوات العناصر: {nav}\nأصوات الكتابة: {typing}",
	"settings.save_failed_status": "تعذّرت كتابة ملف الإعدادات: {path}",
	"settings.save_failed": "تعذّرت كتابة ملف الإعدادات في:\n{path}\n\nغالبًا الملف أو المجلد ليس ملكك. جرّب هذا الأمر في الطرفية:\n{sudo}",
	"explorer.title": "مستكشف الأصوات - أصوات التنقل",
	"explorer.hint": "تنقّل في القائمة بالسهمين أعلى وأسفل. تسمع اسم الدور، ثم الصوت الذي تشغّله الحزمة له. اضغط Enter لإعادة تشغيله.",
	"explorer.pack": "الحزمة:",
	"explorer.column": "الدور",
	"explorer.replay": "إعادة التشغيل",
	"explorer.close": "إغلاق",
	"explorer.playing": "{name}: يشغّل الصوت {sound}",
	"explorer.no_sound": "{name}: لا يوجد صوت في هذه الحزمة",
	"explorer.state_playing": "الحالة {name}: تشغّل الصوت {sound}",
	"explorer.state_no_sound": "الحالة {name}: لا يوجد صوت في هذه الحزمة",
	"explorer.summary": "الحزمة {pack}: {total} دورًا وحالة، منها {with_sound} لها صوت و{silent} صامتة.",
	"speak.elements_on": "أصوات العناصر مفعّلة",
	"speak.elements_off": "أصوات العناصر متوقفة",
	"speak.typing_on": "أصوات الكتابة مفعّلة",
	"speak.typing_off": "أصوات الكتابة متوقفة",
	"speak.no_element": "لا يمكن تحديد العنصر الحالي",
	"speak.settings_missing": "ملف الإعدادات غير موجود",
	"speak.explorer_missing": "ملف مستكشف الأصوات غير موجود",
	"speak.explorer_opened": "فُتح مستكشف الأصوات",
}

LANGUAGES = {
	"en": {"roles": ROLES, "states": STATES, "messages": MESSAGES},
	"ar": {"roles": ROLES_AR, "states": STATES_AR, "messages": MESSAGES_AR},
}


def _code(value):
	"""The language a locale string asks for, as "ar", "en" or ""."""
	text = (value or "").strip().lower()
	if not text or text in ("c", "posix"):
		return ""
	# ar_EG.UTF-8@euro and LANGUAGE=ar:en are both common shapes.
	text = text.split(":")[0].split(".")[0].split("@")[0]
	if not text:
		return ""
	return "ar" if text.startswith("ar") else "en"


def system_language():
	"""The desktop's language, as "ar" or "en". Arabic only when asked for."""
	for name in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
		code = _code(os.environ.get(name))
		if code:
			return code
	try:
		import locale

		code = _code(locale.setlocale(locale.LC_MESSAGES))
	except Exception:
		code = ""
	return code or "en"


def resolve(choice):
	"""The language code a settings value means, "auto" following the desktop."""
	if choice in LANGUAGES:
		return choice
	return system_language()


def set_language(choice):
	"""Chooses the language for everything this file returns."""
	global LANGUAGE
	LANGUAGE = resolve(choice)
	return LANGUAGE


def language():
	"""The language code in use."""
	return LANGUAGE


def is_rtl():
	"""True when the language is written right to left."""
	return LANGUAGE == "ar"


def _table(kind):
	"""The table for the active language, with English filling any gap."""
	base = LANGUAGES["en"][kind]
	chosen = LANGUAGES.get(LANGUAGE, LANGUAGES["en"]).get(kind, base)
	if chosen is base:
		return base
	merged = dict(base)
	merged.update(chosen)
	return merged


def role(key, fallback=None):
	"""The NVDA name of a role, or the key itself when it has none."""
	table = _table("roles")
	if key in table:
		return table[key]
	return fallback if fallback is not None else key


def state(key, fallback=None):
	"""The NVDA name of a state, or the key with its underscores opened."""
	table = _table("states")
	if key in table:
		return table[key]
	if fallback is not None:
		return fallback
	return (key or "").replace("_", " ")


def text(key, **fields):
	"""A message for the active language, with its fields filled in."""
	template = _table("messages").get(key, key)
	if not fields:
		return template
	try:
		return template.format(**fields)
	except (KeyError, IndexError):
		return template
