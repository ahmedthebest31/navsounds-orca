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

"""أصوات التنقل لأوركا: الجزء الأساسي.

هذا الملف مستقل عن أوركا: فيه الإعدادات، وحزم الأصوات، وخريطة الأدوار
والحالات، وتشغيل الصوت. ملف navsounds_orca.py هو اللي بيربطه بأوركا.
"""

import json
import os
import random
import shutil
import subprocess
import tempfile
import time
import wave
import zipfile

import navsounds_strings as strings
import wav_meta

# Based on Navigation Sound Effects 2.3.0 for NVDA.
VERSION = "1.0.0"
APP_NAME = "navsounds-orca"
HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED_PACKS = os.path.join(HERE, "packs")

# ---------------------------------------------------------------------------
# المجلدات
# ---------------------------------------------------------------------------


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME)


def config_path():
    return os.path.join(config_dir(), "config.json")


def custom_arrow_path():
    """نسخة صوت الأسهم المختار، محفوظة في مجلد الإعدادات."""
    return os.path.join(config_dir(), "arrow.wav")


# اسم داخلي لصوت الأسهم المخصص في مسار التركيز، مش اسم ملف في أي حزمة.
CUSTOM_ARROW_NAME = "arrow-custom"


def user_packs_root():
    """حزم المستخدم المستوردة. مكانها في مجلد الإعدادات عشان تفضل بعد التحديث."""
    return os.path.join(config_dir(), "themes")


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, APP_NAME)


# ---------------------------------------------------------------------------
# الإعدادات
# ---------------------------------------------------------------------------

DEFAULTS = {
    "enabled": True,               # مفتاح التشغيل الكلي: بيقفل كل الأصوات
    "element_sounds": True,        # أصوات العناصر
    "arrow_nav_sounds": True,      # أصوات التنقل بالسهم
    "mouse_sounds": False,         # أصوات مرور الماوس
    "mouse_delay_ms": 50,          # تأخير صوت الماوس زي NVDA
    "typing_sounds": False,        # أصوات الكتابة: مقفولة افتراضيًا زي أصوات الماوس
    "typing_pack": "1blueSwitch",  # حزمة أصوات الكتابة
    "typing_only_in_text": False,  # الكتابة في حقول الكتابة فقط
    "nav_pack": "default",         # حزمة أصوات العناصر
    # صوت واحد لكل عناصر مدير الملفات، بدل ما كل دور ياخد صوت مختلف.
    # "auto" معناها السلوك القديم: الدور اللي له ملف بياخد ملفه.
    "arrow_sound": "auto",
    "volume": 100,                 # 100 زي NVDA: الصوت الكامل هو الافتراضي
    "double_press": "typing",      # الضغط مرتين: "typing" أو "role"
    # زي NVDA بالظبط: اسم الدور مابيتقالش لما يبقى للعنصر صوت، والحالات
    # بتتقال زي ما هي. الاتنين قابلين للتغيير من الإعدادات.
    "say_roles": False,
    "say_states": True,
    "toggle_shortcut": "insert_shift_m",
    "sound_player": "",            # فاضي يعني اختيار تلقائي
    # لاعب واحد بيفضل مفتوح بدل عملية جديدة لكل صوت.
    "streaming_player": True,
    # لغة الواجهة والكلام: "auto" معناها لغة سطح المكتب.
    "language": strings.DEFAULT_CHOICE,
    # الكتابة الكثيفة في السجل: مفتوحة وقت التشخيص بس.
    # مقفولة افتراضيًا عشان الإضافة ماتكتبش على القرص مع كل ضغطة.
    "verbose_log": False,
}

# الاختصارات المسموحة. كلها على نفس زرار N، وبنثبّت رقم الزرار نفسه
# عشان تشتغل زي ما هي على الكيبورد العربي.
SHORTCUTS = {
    # اختصار خالد: Insert+Shift+M. من غير رقم زرار مثبّت، عشان أوركا
    # تجيبه من الحرف نفسه زي ما بتعمل مع اختصاراتها.
    "insert_shift_m": {
        "mask": "orca_shift",
        "text": "Insert+Shift+M",
    },
    # اختصار نافذة الإعدادات اللي خالد طلبه: Insert+Shift+S.
    "insert_shift_s": {
        "mask": "orca_shift",
        "text": "Insert+Shift+S",
    },
    "insert_alt_s": {
        "mask": "orca_alt",
        "keycode": 39,
        "text": "Insert+Alt+S",
    },
    "insert_alt_shift_s": {
        "mask": "orca_alt_shift",
        "keycode": 39,
        "text": "Insert+Alt+Shift+S",
    },
    "insert_ctrl_alt_s": {
        "mask": "orca_ctrl_alt",
        "keycode": 39,
        "text": "Insert+Ctrl+Alt+S",
    },
    "insert_alt_shift_n": {
        "mask": "orca_alt_shift",
        "keycode": 57,
        "text": "Insert+Alt+Shift+N",
    },
    # اختصار استكشاف الأصوات
    "insert_alt_l": {
        "mask": "orca_alt",
        "keycode": 46,
        "text": "Insert+Alt+L",
    },
}

DEFAULT_SHORTCUT = "insert_shift_m"
SETTINGS_SHORTCUT = "insert_shift_s"
EXPLORER_SHORTCUT = "insert_alt_l"

# اختصار الإعدادات بقى Insert+Shift+S، ومش بيتحفظ في الإعدادات أصلًا.
# أي مفتاح settings_shortcut قديم متحفظ في الملف بيتشال عند التحميل،
# وده اللي بيتحوّل ليه لو احتاجنا نعرض الاسم القديم.
LEGACY_SETTINGS_SHORTCUTS = {
    "insert_alt_shift_n": "insert_shift_s",
    "insert_alt_s": "insert_shift_s",
    "insert_ctrl_s": "insert_shift_s",
}

# أسماء اختصارات قديمة اتغيّرت، بننقلها للاسم الجديد. أسماء الاختصارات
# الحالية مالهاش أي تحويل هنا، وإلا كانت هتترجع لغيرها.
LEGACY_SHORTCUTS = {
    "insert_alt_shift_n_old": "insert_alt_shift_s",
    # أي إعدادات محفوظة على اختصار قديم افتراضي بتتحول لاختيار خالد الجديد،
    # وإلا الإضافة تفضل مستنية الاختصار القديم ومش بتسمع الجديد خالص.
    "insert_ctrl_n": "insert_shift_m",
    "insert_alt_n": "insert_shift_m",
}

PACK_KINDS = ("nav", "typing")


def _as_bool(value, default):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("1", "true", "yes", "on"):
            return True
        if low in ("0", "false", "no", "off"):
            return False
    return default


def _as_int(value, default, low, high):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


def normalize(config):
    """يرجّع إعدادات سليمة: كل مفتاح موجود ونوعه صح والقيمة في حدودها."""
    result = dict(DEFAULTS)
    if not isinstance(config, dict):
        return result
    legacy = config.get("toggle_shortcut")
    if legacy in LEGACY_SHORTCUTS:
        config = dict(config)
        config["toggle_shortcut"] = LEGACY_SHORTCUTS[legacy]
    # الإصدارات الأولى كان فيها خيار واحد لإخفاء الدور. بنحوّله للخيارين
    # الجديدين بدل ما القيمة القديمة تتشال في صمت.
    if "suppress_role_speech" in config:
        config = dict(config)
        old = _as_bool(config.pop("suppress_role_speech"), False)
        config.setdefault("say_roles", not old)
    for key, default in DEFAULTS.items():
        if key not in config:
            continue
        value = config[key]
        if isinstance(default, bool):
            result[key] = _as_bool(value, default)
        elif isinstance(default, int):
            result[key] = value
        else:
            result[key] = value if isinstance(value, str) else default

    result["volume"] = _as_int(result["volume"], DEFAULTS["volume"], 0, 100)
    result["mouse_delay_ms"] = _as_int(
        result["mouse_delay_ms"], DEFAULTS["mouse_delay_ms"], 50, 3000)

    if result["language"] not in strings.CHOICES:
        result["language"] = strings.DEFAULT_CHOICE
    if result["double_press"] not in ("typing", "role"):
        result["double_press"] = DEFAULTS["double_press"]
    if result["toggle_shortcut"] not in SHORTCUTS:
        result["toggle_shortcut"] = DEFAULT_SHORTCUT
    if result["sound_player"] not in ("", "paplay", "pw-play", "aplay", "play", "ffplay"):
        result["sound_player"] = ""
    if result["nav_pack"] not in [p["name"] for p in list_packs("nav")]:
        result["nav_pack"] = default_pack("nav")
    arrow = result["arrow_sound"]
    if not isinstance(arrow, str) or not arrow.strip():
        result["arrow_sound"] = "auto"
    else:
        result["arrow_sound"] = arrow.strip().lower()
    if result["typing_pack"] not in [p["name"] for p in list_packs("typing")]:
        result["typing_pack"] = default_pack("typing")
    return result


def read_raw_config(path=None):
    """الإعدادات زي ما هي في الملف، من غير أي تنضيف."""
    path = path or config_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except Exception:
        return {}
    return raw if isinstance(raw, dict) else {}


def arrow_status(config=None):
    """وصف مقروء لصوت الأسهم الحالي، بنفس المكان اللي الإضافة بتقرأ منه."""
    config = config or load_config()
    value = config.get("arrow_sound", "auto")
    path = None
    if isinstance(value, str) and value == "custom":
        candidate = custom_arrow_path()
        path = candidate if os.path.isfile(candidate) else None
    elif isinstance(value, str) and value not in ("", "auto"):
        candidate = os.path.join(resolve_pack_dir("nav", config.get("nav_pack")), value + ".wav")
        path = candidate if os.path.isfile(candidate) else None
    return {
        "value": value,
        "path": path,
        "config": config_path(),
        "custom": custom_arrow_path(),
    }


def load_config(path=None):
    raw = read_raw_config(path)
    if "settings_shortcut" in raw:
        raw = dict(raw)
        raw.pop("settings_shortcut", None)
    return normalize(raw)


def save_config(config, path=None):
    path = path or config_path()
    clean = normalize(config)
    folder = os.path.dirname(path)
    try:
        os.makedirs(folder, exist_ok=True)
        handle, temp = tempfile.mkstemp(dir=folder, prefix=".config-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(clean, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temp, path)
    except Exception:
        try:
            os.unlink(temp)
        except Exception:
            pass
        return False
    return True


# ---------------------------------------------------------------------------
# حزم الأصوات
# ---------------------------------------------------------------------------

# أسماء الحزم زي ما هي في إضافة NVDA، من غير أي تغيير
PACK_INFO = {}


def pack_title(kind, name):
    info = PACK_INFO.get((kind, name))
    if info:
        return info[0]
    meta = os.path.join(_user_pack_dir(kind, name), "pack.json")
    try:
        with open(meta, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        title = data.get("title") or data.get("name")
        if title:
            return str(title)
    except Exception:
        pass
    return name


def _user_pack_dir(kind, name):
    return os.path.join(user_packs_root(), kind, name)


def _builtin_pack_dir(kind, name):
    return os.path.join(BUNDLED_PACKS, kind, name)


def resolve_pack_dir(kind, name):
    """الحزمة المدمجة بتفضل على المستوردة لو الاسمين اتطابقوا."""
    if not name:
        return None
    builtin = _builtin_pack_dir(kind, name)
    if os.path.isdir(builtin):
        return builtin
    user = _user_pack_dir(kind, name)
    if os.path.isdir(user):
        return user
    return None


def list_packs(kind):
    """كل الحزم المتاحة للنوع ده، المدمجة الأول وبعدين المستوردة."""
    found = {}
    for base, builtin in ((BUNDLED_PACKS, True), (user_packs_root(), False)):
        folder = os.path.join(base, kind)
        try:
            names = sorted(os.listdir(folder))
        except Exception:
            continue
        for name in names:
            path = os.path.join(folder, name)
            if not os.path.isdir(path) or name.startswith("."):
                continue
            if name in found:
                continue
            found[name] = {
                "name": name,
                "title": pack_title(kind, name),
                "path": path,
                "builtin": builtin,
            }
    return [found[name] for name in sorted(found)]


def default_pack(kind):
    packs = list_packs(kind)
    if not packs:
        return ""
    preferred = {"nav": ("default",), "typing": ("1blueSwitch",)}
    for name in preferred.get(kind, ()):
        for pack in packs:
            if pack["name"] == name:
                return name
    return packs[0]["name"]


AUDIO_EXTENSIONS = (".wav", ".ogg")


def sound_files(pack_dir):
    """ملفات الأصوات في الحزمة: الاسم بحروف صغيرة من غير الامتداد."""
    sounds = {}
    if not pack_dir or not os.path.isdir(pack_dir):
        return sounds
    try:
        names = sorted(os.listdir(pack_dir))
    except Exception:
        return sounds
    for name in names:
        stem, ext = os.path.splitext(name)
        if ext.lower() not in AUDIO_EXTENSIONS:
            continue
        key = stem.strip().lower()
        if not key:
            continue
        path = os.path.join(pack_dir, name)
        if not os.path.isfile(path):
            continue
        if key in sounds and sounds[key].lower().endswith(".wav"):
            continue
        sounds[key] = path
    return sounds


# ---------------------------------------------------------------------------
# الأدوار والحالات
# ---------------------------------------------------------------------------

# ترتيب الحالات زي ما هو في إضافة NVDA بالظبط: الحالة أهم من الدور.
# ترتيب الحالات وأسماؤها زي إضافة NVDA بالظبط (من نفس المصدر).
# الاسم هو نفسه اسم ملف الصوت في الحزمة.
STATE_PRIORITY = (
    "checked",
    "pressed",
    "selected",
    "focused",
    "halfchecked",
    "expanded",
    "collapsed",
    "haspopup",
    "readonly",
    "required",
    "protected",
    # مش في قايمة NVDA، فبتيجي بعدهم، وبس لو الحزمة فيها الصوت ده
    "unavailable",
    "invalidentry",
    "halfpressed",
)

# حالات عند NVDA بره قايمة الأولوية دي، وليها أصوات في الحزم.
# visited حالة حقيقية عند أتسبي وعند NVDA مع بعض. offscreen وinvisible
# موجودين عند NVDA بس، وأتسبي مابيرجّعهمش أبداً، فاتشالوا.
KNOWN_EXTRA_STATES = ("visited",)

# اسم الحالة في Atspi ← الاسم اللي NVDA بتستخدمه (ونفسه اسم الملف).
STATE_ALIASES = {
    "indeterminate": "halfchecked",
    "has_popup": "haspopup",
    "read_only": "readonly",
    "disabled": "unavailable",
    "invalid_entry": "invalidentry",
    "half_pressed": "halfpressed",
}

# أدوار عناصر مدير الملفات. لو arrow_sound متحدد، الأدوار دي كلها
# بتاخد نفس الملف، عشان السهم يبقى له صوت واحد في كل مكان في كاجا.
ITEM_ROLES = frozenset((
    "table_cell", "tablecell", "icon", "list_item", "listitem",
    "tree_item", "treeviewitem", "list", "tree", "dataitem", "item",
    "clickable",
))

# أدوار تنقل تانية بتاخد نفس الصوت الواحد كمان: عناصر القوايم والتابات.
# خالد طلب الصوت الواحد في كل مواضع التنقل، مش في عناصر مدير الملفات بس.
EXTRA_ARROW_ROLES = frozenset((
    "menu_item", "menuitem", "check_menu_item", "checkmenuitem",
    "radio_menu_item", "radiomenuitem", "tearoff_menu_item", "tearoffmenu",
    "page_tab", "pagetab",
))

ARROW_ROLES = ITEM_ROLES | EXTRA_ARROW_ROLES

# أسماء أدوار Atspi زي ما بترجع من أوركا، مربوطة بأسماء ملفات الأصوات.
# الأسماء من غير شرطة سفلية عشان تتطابق مع حزم NVDA المستوردة.
ROLE_SOUNDS = {
    "push_button": "button",
    "toggle_button": "togglebutton",
    "button": "button",
    "check_box": "checkbox",
    "radio_button": "radiobutton",
    "combo_box": "combobox",
    "link": "link",
    "heading": "heading",
    "list_item": "listitem",
    "tree_item": "treeviewitem",
    "menu_item": "menuitem",
    "check_menu_item": "checkmenuitem",
    "radio_menu_item": "radiomenuitem",
    "page_tab": "tab",
    "table": "table",
    "table_cell": "tablecell",
    "slider": "slider",
    "spin_button": "spinbutton",
    "entry": "editabletext",
    "password_text": "passwordedit",
    "terminal": "terminal",
    "editbar": "editbar",
    "tree": "treeview",
    # أسماء NVDA الحقيقية. الملفات اللي في الحزمة بالاسمين الغلط
    # (tablecoulmnheader وtableraw) NVDA مابيشغّلهاش، فإحنا كمان بنسكت.
    "column_header": "tablecolumnheader",
    "table_row": "tablerow",
    "row_header": "tablerowheader",
    "tearoff_menu_item": "tearoffmenu",
    "tree_table": "treeview",
    "document_frame": "document",
    "document_web": "document",
    "document_text": "document",
    "document_email": "document",
    "document_presentation": "document",
    "document_spreadsheet": "document",
    "push_button_menu": "menubutton",
    "text": "statictext",
    "static": "statictext",
    "icon": "icon",
    # الصور عند NVDA دورها GRAPHIC ومالهاش ملف في الحزمة، فبتسكت زيها.
    "dialog": "dialog",
    "alert": "alert",
    "status_bar": "statusbar",
    "progress_bar": "progressbar",
    "tool_tip": "tooltip",
}

# نفس خريطة إضافة NVDA بالظبط: مفيش غير دي. أي fallback زيادة معناه
# إننا بنشغّل صوت مش صوت العنصر الحقيقي.
ROLE_FALLBACKS = {
    "togglebutton": "button",
}

# أدوار مابنعملهاش صوت: هيكل الصفحة والنوافذ، بتبقى مزعجة.
# أدوار بتتجاهلها في مسار التركيز: هيكل Atspi ماله مقابل عند NVDA،
# أو أدوار بتتكرر مع صوت النافذة فتطلع صوتين ورا بعض.
IGNORED_ROLES = frozenset((
    # أدوار Atspi دي أوعية تنظيمية مابتدخلش مسار التركيز عند NVDA أصلاً،
    # فمفيش لها مقابل في قواعد الإضافة الأصلية.
    "desktop_frame",
    "filler",
    "glass_pane",
    "invalid",
    "landmark",
    "layer",
    "panel",
    "redundant_object",
    "root_pane",
    "scroll_pane",
    "split_pane",
    "unknown",
    "viewport",
))

# نفس قايمة NVDA لحركة الأسهم: دي الحاويات اللي بتسكت وقت التنقل.
# NVDA بتستخدم DOCUMENT, WINDOW, PANE, APPLICATION, UNKNOWN.
CARET_IGNORED_ROLES = frozenset((
    "",
    "unknown",
    "document",
    "document_email",
    "document_frame",
    "document_presentation",
    "document_spreadsheet",
    "document_text",
    "document_web",
    "window",
    "frame",
    "application",
    "pane",
    "panel",
    "filler",
))

# أدوار مرور الماوس اللي بتتجاهل زي NVDA
MOUSE_IGNORED_ROLES = frozenset((
    "application", "document_frame", "document_web", "document_text",
    "frame", "pane", "panel", "unknown", "window",
))

# زي NVDA: EDITABLETEXT و DOCUMENT و TERMINAL، أو حالة editable، وبس لو
# مش read-only. مفيش "text" هنا، لأن النص الثابت عند NVDA مش قابل للكتابة.
EDITABLE_ROLES = frozenset((
    "entry", "password_text", "terminal", "editbar",
    "document", "document_web", "document_text", "document_frame",
    "document_email", "document_presentation", "document_spreadsheet",
))


def ordered_states(states):
    """أسماء الحالات بأسماء NVDA، ومرتبة بترتيب NVDA."""
    present = set()
    for state in states or ():
        name = (state or "").strip().lower()
        present.add(STATE_ALIASES.get(name, name))
    ordered = [name for name in STATE_PRIORITY if name in present]
    ordered += [name for name in KNOWN_EXTRA_STATES if name in present]
    return ordered


def sound_for(role, states, available=None, ignore_containers=True):
    """اسم الصوت المناسب لدور العنصر وحالاته، زي NVDA.

    القاعدة عند NVDA: اسم ملف الصوت = اسم الدور أو الحالة نفسها.
    الحالة بتغلب الدور، والترتيب هو ترتيب NVDA.
    """
    states = set(states or ())
    role = (role or "").strip().lower()
    for name in ordered_states(states):
        if name and (available is None or name in available):
            return name
    if ignore_containers and role in IGNORED_ROLES:
        return None
    # خلية جدول بشجرة: مدير الملفات في لينكس بيطلّع كل ملف table_cell ومعه
    # حالة expandable. من غير القاعدة دي الملفات بتسكت خالص.
    # الصوت الصح هو listitem.wav: ده اللي بيسمعه خالد في NVDA، واتأكد من
    # تسجيله (/downloads/test111-b747c127.MP3) بتطابق طيفي 0.98 مع الملف،
    # بينما treeviewitem.wav وقف عند 0.68. treeviewitem بيفضل بديل لو
    # الحزمة مفيهاش listitem.
    if role == "table_cell" and "expandable" in states:
        for candidate in ("listitem", "treeviewitem"):
            if available is None or candidate in available:
                return candidate
    name = ROLE_SOUNDS.get(role) or role.replace("_", "")
    if not name:
        return None
    if available is None or name in available:
        return name
    fallback = ROLE_FALLBACKS.get(name)
    if fallback and (available is None or fallback in available):
        return fallback
    return None


def folder_item_sound(available=None):
    """اسم صوت ملفات المجلدات في الحزمة الحالية.

    جوه المجلدات كل ملف بيطلع دوره table_cell ومعاه حالة expandable،
    والقاعدة في sound_for بتحوّله لصوت عنصر القايمة. الدالة دي بتستخدم
    نفس القاعدة عشان نعرف الملف من غير تخمين.
    """
    return sound_for("table_cell", {"expandable"}, available,
                     ignore_containers=False)


def is_editable(role, states):
    states = set(states or ())
    role = (role or "").strip().lower()
    if "read_only" in states:
        return False
    return role in EDITABLE_ROLES or "editable" in states


# ---------------------------------------------------------------------------
# تشغيل الصوت
# ---------------------------------------------------------------------------

PLAYER_ORDER = ("paplay", "pw-play", "aplay", "play", "ffplay")


def find_player(preferred=""):
    if preferred and shutil.which(preferred):
        return preferred
    for name in PLAYER_ORDER:
        if shutil.which(name):
            return name
    return ""


# نفس الشكل اللي NVDA بتحوّل ليه كل ملف قبل التشغيل
# (audio.py: CANONICAL_FORMAT = (2, 2, 48000)).
CANONICAL_FORMAT = (2, 2, 48000)


def _decode_pcm(raw, channels, sampwidth):
    """تحويل البايتات لعينات 16-بت، زي _decode_pcm عند NVDA."""
    import array

    frames = len(raw) // (channels * sampwidth)
    raw = raw[: frames * channels * sampwidth]
    if sampwidth == 1:
        src = array.array("B", raw)
        out = array.array("h", bytes(2 * len(src)))
        for index, value in enumerate(src):
            out[index] = (value - 128) << 8
        return out
    return array.array("h", raw)


def _to_stereo(samples, channels):
    """نفس _to_stereo عند NVDA: ستيريو زي ما هو، أحادي بيتكرر،
    وأكتر من قناتين بيتجمع لمتوسط وبعدين بيتكرر."""
    import array

    if channels == CANONICAL_FORMAT[0]:
        return samples
    if channels == 1:
        out = array.array("h", bytes(4 * len(samples)))
        out[0::2] = samples
        out[1::2] = samples
        return out
    frames = len(samples) // channels
    folded = array.array("h", bytes(2 * frames))
    for index in range(frames):
        total = 0
        base = index * channels
        for channel in range(channels):
            total += samples[base + channel]
        folded[index] = total // channels
    return _to_stereo(folded, 1)


def _apply_volume(samples, volume):
    """نفس _apply_volume عند NVDA: كل عيّنة × volume/100."""
    factor = max(0, min(100, int(volume))) / 100.0
    if factor >= 0.999:
        return samples
    for index in range(len(samples)):
        samples[index] = int(samples[index] * factor)
    return samples


def _resample(samples, channels, src_rate, dst_rate):
    """نفس _resample عند NVDA: استيفاء خطي بالإطار."""
    import array

    if src_rate == dst_rate or not samples:
        return samples
    frames = len(samples) // channels
    out_frames = max(1, round(frames * dst_rate / src_rate))
    out = array.array("h", bytes(2 * out_frames * channels))
    last = frames - 1
    step = src_rate / dst_rate
    for index in range(out_frames):
        position = min(index * step, last)
        i0 = int(position)
        frac = position - i0
        src_base = i0 * channels
        dst_base = index * channels
        if frac == 0.0 or i0 >= last:
            for channel in range(channels):
                out[dst_base + channel] = samples[src_base + channel]
            continue
        next_base = src_base + channels
        for channel in range(channels):
            first = samples[src_base + channel]
            second = samples[next_base + channel]
            out[dst_base + channel] = int(first + (second - first) * frac)
    return out


_canonical_cache = {}
_canonical_folders = set()


def canonical_wav(path, volume=None):
    """نسخة من الملف بنفس مسار NVDA بالحرف.

    فك الترميز، بعدين ستيريو، بعدين الشدة، بعدين resample لـ 48000،
    وبعدين يتكتب ستيريو 16-بت 48000. الناتج بيتخزن في الكاش.
    """
    if not path or not path.lower().endswith(".wav"):
        return path
    if volume is None:
        volume = DEFAULTS["volume"]
    volume = max(0, min(100, int(volume)))
    folder = os.path.join(cache_dir(), "canonical-%d" % volume)
    try:
        pack = os.path.basename(os.path.dirname(path))
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            stamp = int(os.path.getmtime(path))
        except Exception:
            stamp = 0
        target = os.path.join(folder, "%s__%s__%d.wav" % (pack, stem, stamp))
        # كاش في الذاكرة: كل ضغطة كانت بتسأل القرص عن المجلد والملف.
        cached = _canonical_cache.get(target)
        if cached is not None:
            return cached
        if folder not in _canonical_folders:
            os.makedirs(folder, exist_ok=True)
            _canonical_folders.add(folder)
        if os.path.exists(target):
            _canonical_cache[target] = target
            return target
        with wave.open(path, "rb") as source:
            channels = max(1, source.getnchannels())
            sampwidth = source.getsampwidth()
            rate = source.getframerate()
            raw = source.readframes(source.getnframes())
        if sampwidth not in (1, 2):
            return path
        samples = _decode_pcm(raw, channels, sampwidth)
        samples = _to_stereo(samples, channels)
        samples = _apply_volume(samples, volume)
        samples = _resample(samples, CANONICAL_FORMAT[0], rate, CANONICAL_FORMAT[2])
        temporary = target + ".part"
        with wave.open(temporary, "wb") as target_file:
            target_file.setnchannels(CANONICAL_FORMAT[0])
            target_file.setsampwidth(CANONICAL_FORMAT[1])
            target_file.setframerate(CANONICAL_FORMAT[2])
            target_file.writeframes(samples.tobytes())
        os.replace(temporary, target)
        _canonical_cache[target] = target
        return target
    except Exception:
        return path


def build_command(player, path, volume=None):
    """أمر التشغيل. الشدة بقت في الملف نفسه، فاللاعب على 100%."""
    if player == "paplay":
        return ["paplay", path]
    if player == "pw-play":
        return ["pw-play", path]
    if player == "aplay":
        return ["aplay", "-q", path]
    if player == "play":
        return ["play", "-q", path]
    if player == "ffplay":
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]
    return None


# ---------------------------------------------------------------------------
# لاعب واحد بيفضل مفتوح
# ---------------------------------------------------------------------------
#
# A player process per sound costs a fork, an exec and a device open every
# time, and on a slow machine that is the difference between the sound arriving
# with the movement and arriving after it. paplay reads raw samples from a
# pipe, so one process stays open and every sound is a write to it.

STREAM_COMMANDS = {
    "paplay": [
        "paplay",
        "--raw",
        "--format=s16le",
        "--rate=48000",
        "--channels=2",
        "--latency-msec=30",
    ],
}

_PCM_CACHE = {}


def pcm_bytes(path):
    """Return (samples, seconds) for a canonical wav, or None if unusable."""
    cached = _PCM_CACHE.get(path)
    if cached is not None:
        return cached
    try:
        with wave.open(path, "rb") as handle:
            if handle.getnchannels() != 2 or handle.getsampwidth() != 2:
                return None
            if handle.getframerate() != CANONICAL_FORMAT[2]:
                return None
            frames = handle.readframes(handle.getnframes())
    except Exception:
        return None
    item = (frames, len(frames) / float(4 * CANONICAL_FORMAT[2]))
    if len(_PCM_CACHE) > 512:
        _PCM_CACHE.clear()
    _PCM_CACHE[path] = item
    return item


class StreamPlayer(object):
    """One player process kept open; every sound is written to it as samples."""

    def __init__(self, player):
        self.player = player
        self.command = STREAM_COMMANDS.get(player)
        self.process = None
        self.busy_until = 0.0
        self.broken = False

    def supported(self):
        return bool(self.command) and not self.broken

    def _start(self):
        self.process = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    def alive(self):
        return self.process is not None and self.process.poll() is None

    def stop(self):
        child, self.process = self.process, None
        self.busy_until = 0.0
        if child is None:
            return
        try:
            if child.stdin is not None:
                child.stdin.close()
        except Exception:
            pass
        try:
            if child.poll() is None:
                child.terminate()
        except Exception:
            pass

    def play(self, path, replace=True):
        """Play a canonical wav. False means the fast path could not do it."""
        item = pcm_bytes(path)
        if item is None:
            return False
        frames, seconds = item
        now = time.monotonic()
        if replace and now < self.busy_until:
            # A new sound replaces the one still playing, as the NVDA add-on
            # does, so the stream restarts instead of queueing behind it.
            self.stop()
        if not self.alive():
            try:
                self._start()
            except Exception:
                self.broken = True
                return False
        try:
            self.process.stdin.write(frames)
            self.process.stdin.flush()
        except Exception:
            self.stop()
            self.broken = True
            return False
        self.busy_until = now + seconds
        return True


def make_stream_player(player, config):
    """The streaming player this configuration wants, or None."""
    if not config.get("streaming_player", DEFAULTS["streaming_player"]):
        return None
    stream = StreamPlayer(player)
    return stream if stream.supported() else None


class SoundEngine(object):
    """بيحوّل الطلبات لأصوات ويشغّلها من غير ما يوقف أوركا."""

    DUPLICATE_WINDOW = 0.25
    INTER_OBJECT_GAP = 0.05
    NO_OBJECT_GAP = 0.06
    TYPING_GAP = 0.07

    def __init__(self, config=None, path=None):
        self.config_path = path or config_path()
        self.config = config or load_config(self.config_path)
        self._config_stamp = self._stamp()
        self._current = None
        self._last_nav_time = 0.0
        self._last_nav_key = None
        self.last_source = ""
        self.last_block = ""
        self._last_type_time = 0.0
        self.player = find_player(self.config.get("sound_player", ""))
        self.stream = make_stream_player(self.player, self.config)
        self._nav_sounds = {}
        self._typing_sounds = []
        self.reload()

    # -- إعدادات ----------------------------------------------------------
    def _stamp(self):
        try:
            return os.path.getmtime(self.config_path)
        except Exception:
            return 0.0

    def check_reload(self):
        """لو ملف الإعدادات اتغيّر (من نافذة الإعدادات) بيحمّل من جديد."""
        stamp = self._stamp()
        if stamp and stamp != self._config_stamp:
            self._config_stamp = stamp
            self.config = load_config(self.config_path)
            self.stop()
            self.player = find_player(self.config.get("sound_player", ""))
            self.stream = make_stream_player(self.player, self.config)
            self.reload()
            return True
        return False

    def save(self):
        ok = save_config(self.config, self.config_path)
        self._config_stamp = self._stamp()
        return ok

    def reload(self):
        strings.set_language(self.config.get("language", strings.DEFAULT_CHOICE))
        nav_dir = resolve_pack_dir("nav", self.config.get("nav_pack"))
        typing_dir = resolve_pack_dir("typing", self.config.get("typing_pack"))
        self._nav_sounds = sound_files(nav_dir)
        typing = sound_files(typing_dir)
        self._typing_sounds = [typing[name] for name in sorted(typing)]

    @property
    def nav_names(self):
        return set(self._nav_sounds)

    def has_state_sound(self, state_name):
        """True when the current pack has a sound for the named state."""
        name = (state_name or "").strip().lower()
        name = STATE_ALIASES.get(name, name)
        return bool(name) and name in self._nav_sounds

    # -- تشغيل ------------------------------------------------------------
    def stop(self):
        """Stops the sound that is playing, if any."""
        if self.stream is not None:
            self.stream.stop()
        child = self._current
        self._current = None
        if child is None:
            return
        try:
            if child.poll() is None:
                child.terminate()
        except Exception:
            pass

    def play_file(self, path, replace=True):
        """Plays a sound file. Returns True when it started, never raises.

        One sound at a time, like the NVDA add-on's single player: the new
        sound replaces the one that is still playing instead of stacking on
        top of it.
        """
        if not path or not self.player:
            return False
        target = canonical_wav(path, self.config.get("volume", DEFAULTS["volume"]))
        self.last_source = path
        if self.stream is not None and self.stream.play(target, replace=replace):
            return True
        command = build_command(self.player, target)
        if not command:
            return False
        self.stop()
        try:
            self._current = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True
        except Exception:
            self._current = None
            return False

    def terminate(self):
        """Stops playback. The engine stays usable; this only silences it."""
        self.stop()

    def play_name(self, name):
        key = (name or "").lower()
        if key == CUSTOM_ARROW_NAME:
            return self.play_file(custom_arrow_path())
        path = self._nav_sounds.get(key)
        if not path:
            return False
        return self.play_file(path)

    def play_typing(self):
        if not self.config.get("enabled", True):
            return False
        if not self._typing_sounds:
            return False
        chosen = random.choice(self._typing_sounds)
        self.last_source = chosen
        # Typing queues instead of cutting the previous click: at speed the
        # restart would cost a process per key, which is what this avoids.
        return self.play_file(chosen, replace=False)

    # -- قرار الصوت -------------------------------------------------------
    def arrow_file(self):
        """ملف صوت الأسهم اللي خالد اختاره، أو None لو لسه auto."""
        value = self.config.get("arrow_sound", "auto")
        if isinstance(value, str):
            value = value.strip().lower()
        if value == "custom":
            path = custom_arrow_path()
            return path if os.path.isfile(path) else None
        if value and value != "auto" and value in self._nav_sounds:
            return self._nav_sounds[value]
        return None

    def play_arrow(self, role, states, key=None, arrow_movement=False):
        """وضع مدير الملفات: نفس صوت الأسهم لكل عنصر، بأي دور."""
        self.check_reload()
        if not self.config.get("enabled", True):
            self.last_block = "المفتاح الكلي مقفول"
            return False
        if not self.config.get("element_sounds", True):
            self.last_block = "أصوات العناصر مقفولة"
            return False
        if arrow_movement and not self.config.get("arrow_nav_sounds", True):
            self.last_block = "أصوات التنقل بالسهم مقفولة"
            return False
        path = self.arrow_file()
        if not path:
            self.last_block = "صوت الأسهم لسه auto"
            return False
        now = time.monotonic()
        elapsed = now - self._last_nav_time
        if key is not None:
            if elapsed < self.DUPLICATE_WINDOW and key == self._last_nav_key:
                self.last_block = "منع تكرار: نفس العنصر"
                return False
            if elapsed < self.INTER_OBJECT_GAP:
                self.last_block = "قريب أوي من اللي قبله"
                return False
        else:
            if elapsed < self.NO_OBJECT_GAP:
                self.last_block = "قريب أوي من اللي قبله"
                return False
        self.last_block = ""
        self._last_nav_time = now
        self._last_nav_key = key
        return self.play_file(path)

    def nav_sound_for(self, role, states, ignore_containers=True):
        if not self.config.get("enabled", True):
            return None
        if not self.config.get("element_sounds", True):
            return None
        override = self.config.get("arrow_sound", "auto")
        if isinstance(override, str):
            override = override.strip().lower()
        if override and override != "auto" and (role or "").strip().lower() in ARROW_ROLES:
            if override == "custom":
                # الصوت المخصص (arrow.wav) بيشتغل في كل مكان على أدوار التنقل،
                # بسهم أو بتاب، ومنه سطح المكتب والقوايم والتابات.
                if os.path.isfile(custom_arrow_path()):
                    return CUSTOM_ARROW_NAME
            elif override in self._nav_sounds:
                return override
        return sound_for(role, states, self.nav_names, ignore_containers)

    def on_object(self, role, states, key=None, arrow_movement=False,
                  ignore_containers=True):
        """يقرر لو الصوت يتشغّل دلوقتي وبيشغّله.

        arrow_movement=True معناها إن النداء جاي من حركة بالسهم أو من
        تحريك المؤشر جوه المحتوى، ودي اللي إعداد أصوات التنقل بيتحكم فيها.
        """
        self.check_reload()
        if arrow_movement and not self.config.get("arrow_nav_sounds", True):
            self.last_block = "أصوات التنقل بالسهم مقفولة"
            return False
        name = self.nav_sound_for(role, states, ignore_containers)
        if not name:
            self.last_block = "مفيش صوت للدور ده في الحزمة"
            return False
        now = time.monotonic()
        elapsed = now - self._last_nav_time
        if key is not None:
            if elapsed < self.DUPLICATE_WINDOW and key == self._last_nav_key:
                self.last_block = "منع تكرار: نفس العنصر"
                return False
            if elapsed < self.INTER_OBJECT_GAP:
                self.last_block = "قريب أوي من اللي قبله"
                return False
        else:
            if elapsed < self.NO_OBJECT_GAP:
                self.last_block = "قريب أوي من اللي قبله"
                return False
        self.last_block = ""
        self._last_nav_time = now
        self._last_nav_key = key
        return self.play_name(name)

    def typing_allowed(self):
        if not self.config.get("enabled", True):
            return False
        now = time.monotonic()
        if now - self._last_type_time < self.TYPING_GAP:
            return False
        if not self.config.get("typing_sounds", DEFAULTS["typing_sounds"]):
            return False
        self._last_type_time = now
        return True


# ---------------------------------------------------------------------------
# استيراد حزمة من ملف zip
# ---------------------------------------------------------------------------

MAX_IMPORT_FILES = 400
MAX_IMPORT_FILE_SIZE = 2 * 1024 * 1024
MAX_IMPORT_TOTAL = 20 * 1024 * 1024


def _safe_name(name):
    name = os.path.basename(name.strip())
    cleaned = "".join(ch for ch in name if ch.isalnum() or ch in "-_. ").strip(" .")
    return cleaned or "pack"


def unique_pack_name(kind, wanted):
    base = _safe_name(wanted)
    root = user_packs_root()
    candidate = base
    counter = 2
    while os.path.exists(os.path.join(root, kind, candidate)) or \
            os.path.isdir(_builtin_pack_dir(kind, candidate)):
        candidate = "%s-%d" % (base, counter)
        counter += 1
        if counter > 200:
            raise ValueError("too many copies")
    return candidate


def guess_kind(names):
    """يخمّن نوع الحزمة من أسماء الملفات: أدوار العناصر ولا أزرار كيبورد."""
    role_names = set(ROLE_SOUNDS.values()) | set(STATE_PRIORITY)
    known = sum(1 for n in names if n in role_names)
    return "nav" if known >= 2 else "typing"


def import_pack(zip_path, kind=None, root=None):
    """بيستورد حزمة أصوات من zip.

    بيرجع (الاسم الجديد، عدد الملفات، النوع، عدد الملفات اللي اتشالت منها
    ميتاداتا). بيرمي ValueError لو الملف مش صالح.
    """
    root = root or user_packs_root()
    if not zipfile.is_zipfile(zip_path):
        raise ValueError("not a zip file")
    entries = []
    total = 0
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            name = info.filename.replace("\\", "/")
            parts = [p for p in name.split("/") if p not in ("", ".")]
            if not parts or any(p == ".." for p in parts) or name.startswith("/"):
                continue
            if os.path.splitext(parts[-1])[1].lower() not in AUDIO_EXTENSIONS:
                continue
            if info.file_size > MAX_IMPORT_FILE_SIZE:
                raise ValueError("a sound file is too big")
            total += info.file_size
            if total > MAX_IMPORT_TOTAL:
                raise ValueError("the pack is too big")
            entries.append((info, parts))
        if not entries:
            raise ValueError("no wav or ogg files inside")
        if len(entries) > MAX_IMPORT_FILES:
            raise ValueError("too many files")

        # لو كل الملفات جوه فولدر واحد، بنشيل اسم الفولدر
        first_parts = {parts[0] for _, parts in entries if len(parts) > 1}
        strip_top = len(first_parts) == 1 and all(len(parts) > 1 for _, parts in entries)

        flat = {}
        for info, parts in entries:
            stem = os.path.splitext(parts[-1])[0].strip().lower()
            if not stem or stem in flat:
                continue
            flat[stem] = info

        if kind not in PACK_KINDS:
            kind = guess_kind(flat)

        wanted = os.path.splitext(os.path.basename(zip_path))[0]
        if strip_top:
            folder = list(first_parts)[0]
            if folder and folder.lower() not in ("navsounds", "sounds", "effects"):
                wanted = folder
        name = unique_pack_name(kind, wanted)

        target = os.path.join(root, kind, name)
        os.makedirs(target, exist_ok=True)
        written = 0
        cleaned = 0
        for stem, info in sorted(flat.items()):
            extension = os.path.splitext(info.filename)[1].lower()
            destination = os.path.join(target, _safe_name(stem) + extension)
            try:
                with archive.open(info) as source:
                    data = source.read()
                # الأصوات بتتخزن من غير ميتاداتا، زي الحزم المدمجة بالظبط.
                if extension == ".wav":
                    data, removed = wav_meta.strip_bytes(data)
                    if removed:
                        cleaned += 1
                with open(destination, "wb") as sink:
                    sink.write(data)
                written += 1
            except Exception:
                continue
        if not written:
            raise ValueError("nothing could be written")
        try:
            with open(os.path.join(target, "pack.json"), "w", encoding="utf-8") as handle:
                json.dump({"title": name, "kind": kind, "imported": True},
                          handle, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return name, written, kind, cleaned
