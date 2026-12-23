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

"""أصوات التنقل لأوركا: الجزء اللي بيلتحم بأوركا.

بيتندّه من orca-customizations.py وقت تشغيل أوركا عن طريق install().

الاختصارات:
  Insert+Shift+M         مرة: تشغيل أو إيقاف أصوات العناصر
                        مرتين: حسب الإعداد، تبديل أصوات الكتابة أو نطق الدور
  Insert+Shift+S        فتح نافذة الإعدادات
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import navsounds_compat as compat  # noqa: E402
import navsounds_core as core  # noqa: E402

VERSION = core.VERSION

_engine = None
_mouse_timer_on = False
_hover_key = None
_hover_since = 0.0
_hover_played = None
_editable_cache = (0.0, False)


def engine():
    global _engine
    if _engine is None:
        _engine = core.SoundEngine()
    return _engine


# ---------------------------------------------------------------------------
# قراءة الدور والحالات من عنصر أوركا
# ---------------------------------------------------------------------------


# العناصر اللي ليها معنى إنها تبقى مقفولة. النصوص والفقرات لأ.
def _nick(value):
    """اسم الدور أو الحالة بالشكل اللي اسم ملف الصوت بيتكتب بيه.

    أوركا بترجع أسماء زي "push button" و"check menu item" بمسافات،
    والملفات اسمها pushbutton وcheckmenuitem. من غير التطبيع ده كل
    الأدوار اللي اسمها أكتر من كلمة كانت بتسكت، وده اللي كان بيخلي
    التاب مابيطلعش صوت.
    """
    text = ""
    try:
        nick = getattr(value, "value_nick", None)
        if nick:
            text = str(nick).strip().lower()
    except Exception:
        text = ""
    if not text:
        text = str(value)
        if "." in text:
            text = text.rsplit(".", 1)[-1]
        text = text.strip().lower()
    return text.replace(" ", "_").replace("-", "_")


def role_and_states(obj):
    """يرجّع (اسم الدور، مجموعة الحالات) من عنصر Atspi."""
    role = ""
    states = set()
    try:
        from orca.ax_object import AXObject

        role = _nick(AXObject.get_role(obj))
        state_set = AXObject.get_state_set(obj)
        for state in state_set.get_states():
            states.add(_nick(state))
    except Exception:
        try:
            role = _nick(obj.get_role())
        except Exception:
            role = ""
        try:
            state_set = obj.get_state_set()
            for state in state_set.get_states():
                states.add(_nick(state))
        except Exception:
            pass
    # بنرجّع اللي أتسبي قاله بالظبط. مفيش حالة بنستنتجها من عندنا،
    # لأن NVDA مابتضيفش حالات مش موجودة في العنصر نفسه.
    return role, states


def object_key(obj):
    """مفتاح بيفرّق بين العناصر المختلفة.

    زمان كان (البرنامج، الدور، الاسم، الترتيب جوه الأب)، وده كان بيعتبر
    أيقونتين مختلفتين على سطح المكتب نفس العنصر لما يكون ليهم نفس
    الترتيب ونفس الاسم، فالتانية كانت بتتسكت كأنها تكرار. دلوقتي المفتاح
    هو مسار العنصر في شجرة التطبيق (زي AXObject.get_path في أوركا)،
    وده فريد لكل عنصر حقيقي.
    """
    if obj is None:
        return None
    try:
        from orca.ax_object import AXObject
    except Exception:
        AXObject = None
    if AXObject is not None:
        path = ()
        getter = getattr(AXObject, "get_path", None)
        if getter is not None:
            try:
                path = tuple(getter(obj) or ())
            except Exception:
                path = ()
        if path:
            try:
                pid = AXObject.get_process_id(obj)
            except Exception:
                pid = None
            return ("مسار", pid, path)
        # مسار مش متاح: البصمة القديمة، بس مع الأب كمان
        try:
            parent = AXObject.get_parent(obj)
        except Exception:
            parent = None
        parent_bits = ()
        if parent is not None:
            try:
                parent_bits = (
                    _nick(AXObject.get_role(parent)),
                    AXObject.get_index_in_parent(parent),
                    AXObject.get_name(parent) or "",
                )
            except Exception:
                parent_bits = ()
        try:
            return (
                "أب",
                AXObject.get_process_id(obj),
                _nick(AXObject.get_role(obj)),
                AXObject.get_name(obj) or "",
                AXObject.get_index_in_parent(obj),
                parent_bits,
            )
        except Exception:
            pass
    try:
        return ("هوية", id(obj))
    except Exception:
        return None


def _same_object(first, second):
    if first is None or second is None:
        return first is second
    try:
        return bool(first == second)
    except Exception:
        return first is second


# ---------------------------------------------------------------------------
# الصوت
# ---------------------------------------------------------------------------


# برامج إدارة الملفات: في البرامج دي صوت الأسهم واحد لكل عنصر،
# لأن كاجا بتبلّغ أدوار مختلفة في كل مكان (table_cell وicon وtree_item).
FILE_MANAGERS = frozenset((
    "caja", "nautilus", "nemo", "thunar", "pcmanfm", "pcmanfm-qt",
    "dolphin", "spacefm", "krusader", "double commander",
))


def _app_name(obj):
    """اسم البرنامج اللي العنصر جواه، بحروف صغيرة."""
    try:
        from orca.ax_object import AXObject

        app = AXObject.get_application(obj)
        if app is None:
            return ""
        return (AXObject.get_name(app) or "").strip().lower()
    except Exception:
        return ""


ARROW_KEYS = frozenset((
    "Up", "Down", "Left", "Right", "KP_Up", "KP_Down", "KP_Left", "KP_Right",
))

DELETE_KEYS = frozenset(("Delete", "BackSpace", "KP_Delete", "\x7f", "\x08"))

_last_press = [None, 0.0]
_suppress_until = [0.0]


def _note_key(event):
    """يسجل آخر مفتاح اتضغط، ويقفل الصوت شوية بعد الدليت زي NVDA."""
    try:
        if not event.isPressedKey():
            return
        name = getattr(event, "event_string", "") or ""
        if not name:
            return
        _last_press[0] = name
        _last_press[1] = time.monotonic()
        if name in DELETE_KEYS:
            _suppress_until[0] = time.monotonic() + 0.35
    except Exception:
        pass


def _recent_arrow(window=0.6):
    """هل آخر مفتاح اتضغط كان سهم، وقريب كفاية من الحدث ده."""
    name, when = _last_press
    if not name or name not in ARROW_KEYS:
        return False
    return (time.monotonic() - when) <= window


def _suppressed():
    return time.monotonic() < _suppress_until[0]


_FM_CACHE = {}
_FM_TTL = 5.0


def _in_file_manager(obj):
    """هل إحنا جوه مدير ملفات؟ النتيجة متخزنة بالبرنامج عشان مانسألش أوركا كل حدث."""
    pid = None
    try:
        from orca.ax_object import AXObject

        pid = AXObject.get_process_id(obj)
    except Exception:
        pid = None
    now = time.monotonic()
    if pid:
        hit = _FM_CACHE.get(pid)
        if hit and (now - hit[0]) <= _FM_TTL:
            return hit[1]
    name = _app_name(obj)
    result = bool(name) and any(known in name for known in FILE_MANAGERS)
    if pid:
        if len(_FM_CACHE) > 64:
            _FM_CACHE.clear()
        _FM_CACHE[pid] = (now, result)
    return result


def _on_focus(obj):
    if _suppressed():
        log("تركيز: سكتنا، بعد ضغطة دليت")
        return False
    eng = engine()
    role, states = role_and_states(obj)
    if not role:
        log("تركيز: عنصر من غير دور، سكتنا")
        return False
    # مدير الملفات: صوت الأسهم بس لما النقلة تكون من ضغطة سهم.
    # التاب والدليت وأي مفتاح تاني بيرجعوا للصوت العادي بتاع الدور.
    if _recent_arrow() and _in_file_manager(obj):
        played = eng.play_arrow(role, states, key=object_key(obj))
        log("مدير ملفات (سهم %s): الدور %s، الصوت %s، %s" % (
            _last_press[0],
            role,
            os.path.basename(eng.last_source) if played else "مفيش",
            "اشتغل" if played else (getattr(eng, "last_block", "") or "مفيش صوت")))
        if played:
            return True
    # الحاويات زي unknown وviewport وfiller بتعزف في مسار التركيز،
    # زي NVDA بالظبط. السكوت عليها في مسار الأسهم بس.
    name = eng.nav_sound_for(role, states, ignore_containers=False)
    played = eng.on_object(role, states, key=object_key(obj),
                           ignore_containers=False)
    if played:
        reason = "اشتغل"
    elif not eng.config.get("enabled", True):
        reason = "المفتاح الكلي مقفول"
    elif not eng.config.get("element_sounds", True):
        reason = "أصوات العناصر مقفولة"
    elif getattr(eng, "last_block", ""):
        reason = eng.last_block
    elif not name:
        reason = "مفيش صوت للدور ده في الحزمة"
    else:
        reason = "منع تكرار"
    log("تركيز: الدور %s، الحالات %s، الصوت %s، الملف %s، %s" % (
        role, ",".join(sorted(states)) or "مفيش", name or "مفيش",
        os.path.basename(eng.last_source) if played else "مفيش", reason))
    return played


# ---------------------------------------------------------------------------
# أصوات حركة المؤشر (الأسهم) جوه المحتوى
# ---------------------------------------------------------------------------

# أدوار هيكلية مالهاش صوت. لما المؤشر يبقى جوه فقرة أو نص، بنطلع منه لفوق
# لأقرب عنصر حقيقي (لينك، عنوان، عنصر قايمة، خلية جدول...) ونشغّل صوته.
STRUCTURAL_ROLES = frozenset((
    "", "text", "section", "document", "document_frame",
    "document_web", "frame", "filler", "panel", "scroll_pane", "window",
    "application", "redundant_object", "unknown", "page", "viewport",
))

LOG_PATH = os.path.join(
    os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"),
    "navsounds-orca", "addon.log")


_LOG_FOLDER = [False]
_LOG_FIXED = [False]

# في الوضع الهادي بنكتب الأخطاء بس. الكتابة مع كل ضغطة كانت بتخنق الجهاز.
_LOG_ALWAYS = ("خطأ", "فشل", "تحذير", "مشكلة", "استثناء", "مش قادر", "مفيش")


def verbose_logging():
    """هل الكتابة الكثيفة مفتوحة؟ بتتقرا من الإعدادات لايف، من غير restart."""
    try:
        return bool(engine().config.get("verbose_log", False))
    except Exception:
        return False


def log(message):
    """سطر في سجل الإضافة. مابيرفعش خطأ أبداً."""
    try:
        if not verbose_logging() and not any(word in message for word in _LOG_ALWAYS):
            return
        folder = os.path.dirname(LOG_PATH)
        if not _LOG_FOLDER[0]:
            os.makedirs(folder, exist_ok=True)
            _LOG_FOLDER[0] = True
        try:
            if os.path.getsize(LOG_PATH) > 200000:
                with open(LOG_PATH, encoding="utf-8", errors="replace") as handle:
                    lines = handle.readlines()[-400:]
                with open(LOG_PATH, "w", encoding="utf-8") as handle:
                    handle.writelines(lines)
        except Exception:
            pass
        with open(LOG_PATH, "a", encoding="utf-8") as handle:
            handle.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), message))
    except Exception:
        # لو الملف مقفول للكتابة (اتعمل عشان نوقف كتابة نسخة قديمة)،
        # بنفكّه مرة واحدة عشان سطور الأخطاء ترجع تتكتب.
        if not _LOG_FIXED[0]:
            _LOG_FIXED[0] = True
            try:
                os.chmod(LOG_PATH, 0o644)
            except Exception:
                pass

_last_caret_key = None
_last_caret_time = 0.0
_last_presented = (0.0, None)


def _caret_object(obj):
    """العنصر اللي تحت المؤشر نفسه، زي NVDA: من غير طلوع لفوق.

    NVDA بتسكت على الحاويات (مستند، نافذة، لوح، تطبيق، مجهول) وبتشغّل
    صوت الدور للحاجة اللي تحت المؤشر بالظبط. الطلوع لأقرب أب كان بيخلي
    السهم يشغّل صوت لينك أو عنوان بدل صوت النص اللي هو واقف عليه.
    """
    if obj is None:
        return None
    role, _states = role_and_states(obj)
    if not role or role in core.CARET_IGNORED_ROLES:
        return None
    return obj


def _object_at_point(obj, x, y):
    """أعمق عنصر عند نقطة على الشاشة (إحداثيات النافذة)."""
    try:
        from orca.ax_component import AXComponent

        helper = getattr(AXComponent, "_get_descendant_at_point", None)
        if helper is not None:
            found = helper(obj, x, y)
            if found is not None:
                return found
    except Exception:
        pass
    try:
        from gi.repository import Atspi

        return Atspi.Component.get_accessible_at_point(
            obj, x, y, Atspi.CoordType.WINDOW)
    except Exception:
        return None


def object_at_caret(source):
    """العنصر اللي تحت المؤشر جوه نص أو صفحة ويب."""
    if source is None:
        return None
    try:
        from orca.ax_object import AXObject
        from orca.ax_text import AXText
    except Exception:
        return source
    if not AXObject.supports_text(source):
        return source
    rect = None
    try:
        offset = AXText.get_caret_offset(source)
        rect = AXText.get_character_rect(source, offset)
    except Exception:
        rect = None
    width = getattr(rect, "width", 0) or 0
    height = getattr(rect, "height", 0) or 0
    if rect is not None and width > 0 and height > 0:
        x = int(rect.x + width // 2)
        y = int(rect.y + height // 2)
        start = source
        for _ in range(4):
            if start is None:
                break
            found = _object_at_point(start, x, y)
            if found is not None and not _same_object(found, start):
                return found
            try:
                start = AXObject.get_parent(start)
            except Exception:
                break
    # مالقيناش بالنقطة: نستخدم آخر عنصر أوركا نفسها عرضته (لو لسه جديد)
    when, last = _last_presented
    if last is not None and time.monotonic() - when < 0.6:
        return last
    return source


def _play_caret(obj):
    """يشغّل صوت العنصر اللي اتحرك له المؤشر، بمنع التكرار اللي عند NVDA."""
    global _last_caret_key, _last_caret_time
    if obj is None:
        return False
    if _suppressed():
        log("مؤشر: سكتنا، بعد ضغطة دليت")
        return False
    eng = engine()
    if not eng.config.get("enabled", True):
        log("مؤشر: سكتنا، المفتاح الكلي مقفول")
        return False
    if not eng.config.get("arrow_nav_sounds", True):
        log("مؤشر: سكتنا، أصوات التنقل بالسهم مقفولة")
        return False
    role, states = role_and_states(obj)
    if not role:
        log("مؤشر: عنصر من غير دور")
        return False
    key = object_key(obj)
    _last_caret_key = key
    _last_caret_time = time.monotonic()
    if _recent_arrow() and _in_file_manager(obj):
        played = eng.play_arrow(role, states, key=key, arrow_movement=True)
        log("مدير ملفات (سهم): الدور %s، الصوت %s، %s" % (
            role,
            os.path.basename(eng.last_source) if played else "مفيش",
            "اشتغل" if played else (getattr(eng, "last_block", "") or "مفيش صوت")))
        if played:
            return True
    # في مسار الأسهم بنسكت على أدوار NVDA الخمسة (مستند، نافذة، لوح،
    # تطبيق، مجهول) بس. باقي الحاويات بتعزف زي NVDA.
    name = eng.nav_sound_for(role, states, ignore_containers=False)
    played = eng.on_object(role, states, key=key, arrow_movement=True,
                           ignore_containers=False)
    if played:
        reason = "اشتغل"
    elif not name:
        reason = "مفيش صوت للدور ده في الحزمة"
    else:
        reason = getattr(eng, "last_block", "") or "منع تكرار"
    log("مؤشر: الدور %s، الحالات %s، الصوت %s، الملف %s، %s" % (
        role, ",".join(sorted(states)), name or "مفيش",
        os.path.basename(eng.last_source) if played else "مفيش", reason))
    return played


def _on_caret(obj):
    global _last_presented
    _last_presented = (time.monotonic(), obj)
    if not _in_document(obj):
        return False
    return _play_caret(_caret_object(obj))


TEXT_FIELD_ROLES = frozenset((
    "entry",
    "password_text",
    "terminal",
    "editbar",
))

DOCUMENT_ROLES = frozenset((
    "document",
    "document_email",
    "document_frame",
    "document_presentation",
    "document_spreadsheet",
    "document_text",
    "document_web",
))


def _in_document(obj, limit=12):
    """هل العنصر جوه مستند؟ دي مقابل browse mode عند NVDA، وصوت الأسهم
    عند NVDA بيطلع جوه الـ browse mode بس، مش جوه حقول الكتابة العادية."""
    current = obj
    for _ in range(limit):
        if current is None:
            return False
        role, states = role_and_states(current)
        if role in DOCUMENT_ROLES:
            return True
        # حقل كتابة جوه صفحة مش browse mode عند NVDA، فصوت الأسهم
        # والديليت مايطلعش فيه. ده كان بيخلي الديليت يطلع صوتين ورا بعض.
        if role in TEXT_FIELD_ROLES or "editable" in states:
            return False
        try:
            from orca.ax_object import AXObject

            current = AXObject.get_parent(current)
        except Exception:
            return False
    return False


def _selection_extended(obj):
    """زي NVDA: shift مع السهم بيعمل تحديد، وساعتها مابنشغّلش صوت."""
    try:
        from gi.repository import Atspi

        return Atspi.Text.get_n_selections(obj) > 0
    except Exception:
        return False


def _selected_child(source):
    try:
        from orca.ax_selection import AXSelection

        children = AXSelection.get_selected_children(source)
        for child in children or ():
            if child is not None:
                return child
    except Exception:
        pass
    return None


def _child_with_state(source, names):
    """أول ابن عليه واحدة من الحالات دي (selected / focused)."""
    try:
        from orca.ax_object import AXObject

        children = AXObject.iter_children(source)
    except Exception:
        return None
    seen = 0
    for child in children or ():
        seen += 1
        if seen > 60:
            break
        if child is None:
            continue
        try:
            _role, states = role_and_states(child)
        except Exception:
            continue
        if states & names:
            return child
    return None


SELECTION_CONTAINER_ROLES = frozenset((
    "menu", "menu_bar", "popup_menu", "list", "list_box", "tree", "tree_table",
    "table", "combo_box", "page_tab_list", "tool_bar",
))


def _on_selection(source):
    """قوايم وقوايم منسدلة وشجر: العنصر المختار جوه الحاوية.

    بناكل الحدث ده في الحاويات بس. حقول الكتابة بتطلق نفس الحدث عند
    الحذف والتحديد، وكانت بتاخد صوت عنصر مكان صوت الكتابة.

    بنكتب سطر في السجل لكل حدث اختيار، حتى اللي بنسيبه، عشان نعرف من
    سجل خالد هل كاجا بيبعت اختيار ولا لأ وإيه دور الحاوية عنده.
    """
    if source is None:
        log("اختيار: اتساب، الحدث جه من غير عنصر")
        return False
    if _suppressed():
        log("اختيار: سكتنا، بعد ضغطة دليت")
        return False
    role, states = role_and_states(source)
    state_text = ",".join(sorted(states)) or "مفيش"
    if role not in SELECTION_CONTAINER_ROLES:
        log("اختيار: اتساب، الحاوية %s مش من حاويات الاختيار، الحالات %s" % (
            role or "مفيش", state_text))
        return False
    child = _selected_child(source)
    if child is None:
        child = _child_with_state(source, {"selected", "focused"})
    if child is None:
        log("اختيار: الحاوية %s، الحالات %s، مفيش عنصر مختار" % (
            role, state_text))
        return False
    child_role, child_states = role_and_states(child)
    eng = engine()
    played = _play_caret(_caret_object(child))
    log("اختيار: الحاوية %s، العنصر %s، حالات العنصر %s، الملف %s، %s" % (
        role, child_role or "مفيش",
        ",".join(sorted(child_states)) or "مفيش",
        os.path.basename(eng.last_source) if played else "مفيش",
        "اشتغل" if played else "سكت"))
    return played


def _on_caret_event(source):
    """حدث تحريك المؤشر: العنصر اللي تحت المؤشر نفسه."""
    if source is None:
        log("مؤشر: اتساب، الحدث جه من غير عنصر")
        return False
    if not _in_document(source):
        role, states = role_and_states(source)
        log("مؤشر: اتساب، مش جوه مستند. الدور %s، الحالات %s" % (
            role or "مفيش", ",".join(sorted(states)) or "مفيش"))
        return False
    target = object_at_caret(source)
    if _selection_extended(target):
        log("مؤشر: اتساب، فيه تحديد بـ shift")
        return False
    leaf = _caret_object(target)
    if leaf is None:
        role, _states = role_and_states(target)
        log("مؤشر: اتساب، الدور %s من أدوار السكوت" % (role or "مفيش"))
        return False
    return _play_caret(leaf)


def _focus_editable():
    global _editable_cache
    now = time.monotonic()
    if now - _editable_cache[0] < 0.3:
        return _editable_cache[1]
    value = False
    try:
        from orca import focus_manager

        obj = focus_manager.getManager().get_locus_of_focus()
        role, states = role_and_states(obj)
        value = core.is_editable(role, states)
    except Exception:
        value = False
    _editable_cache = (now, value)
    return value


def speak(text, interrupt=True):
    """كلام قصير من الإضافة. مابنستخدمهاش غير في تأكيد الاختصار."""
    try:
        from orca import speech

        speech.speak([text], None, interrupt)
        return True
    except Exception:
        pass
    for tool in ("spd-say", "espeak-ng", "espeak"):
        if not _which(tool):
            continue
        try:
            subprocess.Popen(
                [tool, text],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
            return True
        except Exception:
            continue
    return False


def _which(name):
    for folder in (os.environ.get("PATH") or "").split(os.pathsep):
        candidate = os.path.join(folder, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return ""


# ---------------------------------------------------------------------------
# الاختصارات
# ---------------------------------------------------------------------------


def _toggle_command(event=None, clicks=None):
    eng = engine()
    if clicks is None:
        clicks = compat.key_click_count(event) if event is not None else 1
    log("اختصار: المفتاح الكلي اشتغل")
    if clicks >= 2:
        if eng.config.get("double_press") == "role":
            speak(_describe_focus(), interrupt=True)
            return True
        eng.config["typing_sounds"] = not eng.config.get("typing_sounds", True)
        eng.save()
        if eng.config["typing_sounds"]:
            speak("أصوات الكتابة اتفتحت")
        else:
            speak("أصوات الكتابة اتقفلت")
        return True
    # زي NVDA: ضغطة واحدة بتقفل أصوات العناصر بس. أصوات الكتابة ليها
    # الضغطة المزدوجة، ومابتتأثرش بالضغطة الواحدة.
    eng.config["element_sounds"] = not eng.config.get("element_sounds", True)
    eng.save()
    if eng.config["element_sounds"]:
        eng.play_name("on")
        speak("أصوات العناصر اشتغلت")
    else:
        eng.play_name("off")
        speak("أصوات العناصر اتقفلت")
    return True


def _describe_focus():
    try:
        from orca import focus_manager

        obj = focus_manager.getManager().get_locus_of_focus()
        role, states = role_and_states(obj)
        from orca.ax_object import AXObject

        name = AXObject.get_name(obj) or ""
    except Exception:
        return "مش عارف العنصر الحالي"
    role_name = ROLE_NAMES_AR.get(role, role)
    if name:
        return "%s، %s" % (role_name, name)
    return role_name


ROLE_NAMES_AR = {
    "push_button": "زر",
    "toggle_button": "زر تبديل",
    "check_box": "خانة اختيار",
    "radio_button": "زر اختيار",
    "combo_box": "قائمة منسدلة",
    "link": "رابط",
    "heading": "عنوان",
    "list_item": "عنصر قائمة",
    "tree_item": "عنصر شجرة",
    "menu_item": "عنصر قائمة",
    "page_tab": "تبويب",
    "table": "جدول",
    "table_cell": "خلية جدول",
    "slider": "شريط تمرير",
    "spin_button": "حقل رقمي",
    "entry": "حقل كتابة",
    "password_text": "حقل كلمة سر",
    "terminal": "طرفية",
    "text": "نص",
    "static": "نص",
    "paragraph": "فقرة",
    "icon": "أيقونة",
    "image": "صورة",
    "dialog": "نافذة حوار",
    "alert": "تنبيه",
    "status_bar": "شريط حالة",
    "progress_bar": "شريط تقدم",
    "tool_tip": "تلميح",
}


def _settings_command(event=None):
    launch_settings()
    return True


def _explorer_command(event=None):
    launch_explorer()
    return True


def launch_explorer():
    path = os.path.join(HERE, "navsounds_explorer.py")
    if not os.path.isfile(path):
        speak("ملف استكشاف الأصوات مش موجود")
        return False
    try:
        subprocess.Popen(
            [sys.executable, path],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True)
        speak("استكشاف الأصوات فتح")
        return True
    except Exception:
        return False


def launch_settings():
    path = os.path.join(HERE, "navsounds_settings.py")
    if not os.path.isfile(path):
        speak("ملف الإعدادات مش موجود")
        return False
    try:
        subprocess.Popen(
            [sys.executable, path],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Installing the Orca hooks
# ---------------------------------------------------------------------------

# Every Orca difference lives in navsounds_compat. This file only says what to
# do when Orca reports something.


class _PluginHooks(compat.Hooks):
    """What the compatibility layer calls when Orca does something."""

    def focus_changed(self, obj, previous):
        if obj is not None and not _same_object(obj, previous):
            _on_focus(obj)

    def presented(self, obj):
        if obj is not None:
            _on_caret(obj)

    def caret_event(self, source):
        _on_caret_event(source)

    def selection_event(self, source):
        _on_selection(source)

    def key_event(self, event):
        _on_key(event)

    def run_shortcut(self, name):
        return _run_shortcut(name)

    def role_speech_suppressed(self, obj):
        eng = engine()
        if eng.config.get("say_roles", False):
            return False
        role, states = role_and_states(obj)
        return bool(eng.nav_sound_for(role, states))

    def state_speech_suppressed(self, state_name, obj):
        eng = engine()
        if eng.config.get("say_states", True):
            return False
        return eng.has_state_sound(state_name)


def _shortcut_specs():
    """Returns the commands to register, in the form the layer expects."""
    specs = []
    toggle = engine().config.get("toggle_shortcut", core.DEFAULT_SHORTCUT)
    wanted = (
        (toggle, 1, "navsounds-toggle"),
        (toggle, 2, "navsounds-toggle-double"),
        (core.SETTINGS_SHORTCUT, 1, "navsounds-settings"),
        (core.EXPLORER_SHORTCUT, 1, "navsounds-explorer"),
    )
    for shortcut_name, clicks, command_name in wanted:
        info = core.SHORTCUTS.get(shortcut_name)
        if not info:
            continue
        specs.append({
            "name": command_name,
            "description": info["text"],
            "keysym": info["text"].rsplit("+", 1)[-1].strip().lower(),
            "mask": info["mask"],
            "click_count": clicks,
            "keycode": info.get("keycode"),
        })
    return specs


def _run_shortcut(name):
    """Runs one of our commands; Orca calls this when the shortcut is pressed."""
    if name == "navsounds-settings":
        _settings_command(None)
        return True
    if name == "navsounds-explorer":
        _explorer_command(None)
        return True
    if name == "navsounds-toggle":
        _toggle_command(clicks=1)
        return True
    if name == "navsounds-toggle-double":
        _toggle_command(clicks=2)
        return True
    return False


# زي NVDA: صوت الكتابة بيطلع للحرف اللي بيتكتب فعلًا. الديليت والمسح
# مابيولّدوش حرف، فمالهمش صوت كتابة عند NVDA.
TYPING_KEYS = ("space", "Return", "KP_Enter")


def _modifier_masks():
    """The modifier bits that mean "this is not typing"."""
    try:
        from orca import keybindings
    except Exception:
        return 0
    mask = 0
    for name in ("CTRL_MODIFIER_MASK", "ALT_MODIFIER_MASK", "ORCA_MODIFIER_MASK"):
        mask |= int(getattr(keybindings, name, 0) or 0)
    return mask


def _on_key(event):
    """Plays a typing sound for a key press."""
    eng = engine()
    if not compat.key_is_pressed(event):
        return False
    if not eng.config.get("typing_sounds", True):
        return False
    if compat.key_is_modifier(event):
        return False
    if compat.key_modifiers(event) & _modifier_masks():
        return False
    text = compat.key_name(event)
    if not text:
        return False
    if text not in TYPING_KEYS:
        if len(text) != 1 or text.isspace():
            return False
        # حروف التحكم زي المسح (0x7f) والرجوع (0x08) مش حروف كتابة عند
        # NVDA، فمالهاش صوت كتابة.
        if ord(text) < 0x20 or ord(text) == 0x7f:
            return False
    if eng.config.get("typing_only_in_text", False) and not _focus_editable():
        return False
    if not eng.typing_allowed():
        return False
    played = eng.play_typing()
    log("كتابة: المفتاح %r، الملف %s، اشتغل %s" % (
        text, os.path.basename(eng.last_source) if played else "مفيش",
        "نعم" if played else "لأ"))
    return played


def _announce(text):
    """سطر واحد في الترمنال وفي السجل، عشان نعرف الكود اتنفّذ فعلًا."""
    line = "navsounds-orca: %s (version %s)" % (text, core.VERSION)
    try:
        print(line, flush=True)
    except Exception:
        pass
    log("تحميل: " + line)


def install():
    """بتتندّه من orca-customizations.py وقت بداية أوركا."""
    # السطر ده بيتكتب قبل أي حاجة، عشان لو أوركا حمّل نسخة قديمة من مكان
    # تاني نعرفها من السجل: الإصدار ومن أنهي ملف بالظبط.
    here = os.path.abspath(__file__)
    log("تحميل: الإصدار %s من %s" % (core.VERSION, here))
    # ونفس السطر في الترمنال كمان، عشان يبقى سهل يتنسخ من غير ما نفتح سجل.
    try:
        print("navsounds-orca: loaded version %s from %s" % (core.VERSION, here),
              flush=True)
    except Exception:
        pass
    try:
        from gi.repository import GLib

        GLib.idle_add(_patch)
    except Exception:
        _patch()


_bridge = None


def _patch():
    """Installs every hook through the compatibility layer."""
    global _bridge
    if _bridge is not None:
        return False
    try:
        engine()
    except Exception:
        pass
    bridge = compat.Bridge(_PluginHooks(), logger=log)
    try:
        report = bridge.install(_shortcut_specs())
    except Exception as error:
        log("تحميل: فشل تركيب الالتصاقات: %r" % (error,))
        return False
    _bridge = bridge
    log("تحميل: " + report.summary())
    _announce("hooks: " + report.summary())
    if not report.supported:
        log("تحميل: النسخة %s خارج المدى المدعوم (%s). الإضافة هتشتغل "
            "باللي متاح." % (report.version or "؟", compat.supported_version_text()))
    return False


# ---------------------------------------------------------------------------
# مرور الماوس
# ---------------------------------------------------------------------------


def _start_watch():
    from gi.repository import GLib

    GLib.timeout_add(2000, _watch)
    GLib.timeout_add(120, _mouse_tick)


def _watch():
    try:
        engine().check_reload()
    except Exception:
        pass
    return True


def _pointer_position():
    try:
        from gi.repository import Gdk

        display = Gdk.Display.get_default()
        if display is None:
            return None
        seat = display.get_default_seat()
        pointer = seat.get_pointer()
        position = pointer.get_position()
    except Exception:
        return None
    if not position:
        return None
    values = list(position)
    numbers = [v for v in values if isinstance(v, (int, float))]
    if len(numbers) < 2:
        return None
    return numbers[-2], numbers[-1]


def object_at_point(x, y):
    try:
        from gi.repository import Atspi
    except Exception:
        return None
    try:
        desktop = Atspi.get_desktop(0)
        count = desktop.get_child_count()
    except Exception:
        return None
    for index in range(count):
        try:
            app = desktop.get_child_at_index(index)
        except Exception:
            continue
        if app is None:
            continue
        try:
            windows = app.get_child_count()
        except Exception:
            continue
        for window_index in range(windows):
            try:
                window = app.get_child_at_index(window_index)
            except Exception:
                continue
            found = _descend(window, x, y, 0)
            if found is not None:
                return found
    return None


def _descend(obj, x, y, depth):
    if obj is None or depth > 12:
        return None
    try:
        from gi.repository import Atspi

        child = Atspi.Component.get_accessible_at_point(
            obj, x, y, Atspi.CoordType.SCREEN)
    except Exception:
        return None
    if child is None:
        return None
    if _same_object(child, obj):
        return None
    deeper = _descend(child, x, y, depth + 1)
    return deeper if deeper is not None else child


def _mouse_tick():
    global _hover_key, _hover_since, _hover_played
    eng = engine()
    if not eng.config.get("mouse_sounds", False):
        _hover_key = None
        _hover_played = None
        return True
    position = _pointer_position()
    if position is None:
        return True
    obj = object_at_point(position[0], position[1])
    key = object_key(obj) if obj is not None else None
    now = time.monotonic()
    if key != _hover_key:
        _hover_key = key
        _hover_since = now
        return True
    if key is None or key == _hover_played:
        return True
    delay = eng.config.get("mouse_delay_ms", 250) / 1000.0
    if now - _hover_since < delay:
        return True
    role, states = role_and_states(obj)
    if not role or role in core.MOUSE_IGNORED_ROLES:
        _hover_played = key
        return True
    _hover_played = key
    eng.on_object(role, states, key=key)
    return True
