# -*- coding: utf-8 -*-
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


def _toggle_command(event=None):
    eng = engine()
    clicks = 1
    try:
        clicks = int(event.getClickCount()) or 1
    except Exception:
        clicks = 1
    # لو الاختصار اتسجل في أوركا واتنادى كمان من نفس الضغطة، بننفّذ مرة
    # واحدة. المقارنة بنفس الحدث، فضغطتين ورا بعض عاديين بيشتغلوا عادي.
    global _toggle_last
    now = time.monotonic()
    if event is not None and event is _toggle_last[0] and now - _toggle_last[1] < 1.0:
        return True
    _toggle_last = (event, now)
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
    eng.config["enabled"] = not eng.config.get("enabled", True)
    eng.save()
    if eng.config["enabled"]:
        eng.play_name("on")
        speak("أصوات التنقل اشتغلت")
    else:
        eng.play_name("off")
        speak("أصوات التنقل اتقفلت")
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
# تركيب الالتصاقات
# ---------------------------------------------------------------------------


def install():
    """بتتندّه من orca-customizations.py وقت بداية أوركا."""
    # السطر ده بيتكتب قبل أي حاجة، عشان لو أوركا حمّل نسخة قديمة من مكان
    # تاني نعرفها من السجل: الإصدار ومن أنهي ملف بالظبط.
    here = os.path.abspath(__file__)
    log("تحميل: الإصدار %s من %s" % (core.VERSION, here))
    # ونفس السطر في الترمنال كمان، عشان خالد يقدر يبعته من غير ما يفتح سجل.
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


def _patch():
    try:
        from orca import focus_manager, input_event, keybindings, script
        from orca.scripts import default as default_script
    except Exception:
        return False

    if getattr(script.Script, "_navsounds_orca", False):
        return False

    engine()

    problems = []

    def step(name, function):
        try:
            function()
        except Exception as error:
            problems.append("%s: %r" % (name, error))

    step("focus", lambda: _wrap_focus(focus_manager))
    step("present", lambda: _wrap_present(default_script))
    step("keys", lambda: _wrap_keys(input_event, keybindings))
    step("bindings", lambda: _wrap_bindings(script, default_script,
                                           input_event, keybindings))
    step("events", lambda: _wrap_script_events(default_script))
    step("speech", _wrap_speech)
    step("watch", _start_watch)

    try:
        from orca import settings as orca_settings

        log("تحميل: الإصدار %s، مفاتيح أوركا = %s" % (
            core.VERSION, ", ".join(orca_settings.orcaModifierKeys) or "مفيش"))
        log("تحميل: اختصار التشغيل = %s" % core.SHORTCUTS.get(
            engine().config.get("toggle_shortcut", core.DEFAULT_SHORTCUT),
            {}).get("text", "مفيش"))
        log("تحميل: اختصار الإعدادات = %s" % core.SHORTCUTS.get(
            core.SETTINGS_SHORTCUT, {}).get("text", "مفيش"))
        try:
            status = core.arrow_status(engine().config)
            if status["path"]:
                log("تحميل: صوت الأسهم = %s (%s)" % (
                    os.path.basename(status["path"]), status["path"]))
            else:
                log("تحميل: صوت الأسهم = auto، كل دور بياخد صوته")
        except Exception as error:
            log("تحميل: مش قادر أقرا صوت الأسهم: %s" % error)
        old_settings = core.read_raw_config().get("settings_shortcut")
        if old_settings:
            log("تحميل: اختصار إعدادات قديم (%s) اتشال، والجديد = %s" % (
                old_settings,
                core.SHORTCUTS.get(core.SETTINGS_SHORTCUT, {}).get("text", "مفيش")))
        log("تحميل: الماسكات: ORCA=%s SHIFT=%s CTRL=%s ALT=%s ORCA_SHIFT=%s" % (
            getattr(keybindings, "ORCA_MODIFIER_MASK", "مش موجود"),
            getattr(keybindings, "SHIFT_MODIFIER_MASK", "مش موجود"),
            getattr(keybindings, "CTRL_MODIFIER_MASK", "مش موجود"),
            getattr(keybindings, "ALT_MODIFIER_MASK", "مش موجود"),
            getattr(keybindings, "ORCA_SHIFT_MODIFIER_MASK", "مش موجود")))
    except Exception as error:
        log("تحميل: مش قادر أقرا مفاتيح أوركا: %s" % error)

    _announce("hooks installed: focus=%s keys=%s bindings=%s events=%s problems=%s" % (
        bool(getattr(focus_manager.FocusManager, "_navsounds_focus", False)),
        bool(getattr(input_event.KeyboardEvent, "_navsounds_keys", False)),
        bool(getattr(script.Script, "_navsounds_bindings", False)),
        bool(getattr(default_script.DefaultScript, "_navsounds_events", False)),
        " | ".join(problems) if problems else "مفيش"))

    script.Script._navsounds_orca = True
    return False


def _wrap_focus(focus_manager):
    cls = focus_manager.FocusManager
    if getattr(cls, "_navsounds_focus", False):
        return
    original = cls.set_locus_of_focus

    def set_locus_of_focus(self, event, obj, notify_script=True, force=False):
        try:
            old = self.get_locus_of_focus()
        except Exception:
            old = None
        result = original(self, event, obj, notify_script, force)
        try:
            if obj is not None and not _same_object(obj, old):
                _on_focus(obj)
        except Exception:
            pass
        return result

    cls.set_locus_of_focus = set_locus_of_focus
    cls._navsounds_focus = True


def _wrap_present(default_script):
    cls = default_script.DefaultScript
    if getattr(cls, "_navsounds_present", False):
        return
    original = cls.presentObject

    def presentObject(self, obj, **args):
        try:
            if obj is not None:
                _on_caret(obj)
        except Exception:
            pass
        return original(self, obj, **args)

    cls.presentObject = presentObject
    cls._navsounds_present = True


def _wrap_script_events(default_script):
    """يسمع أحداث حركة المؤشر والاختيار من غير ما يغيّر كلام أوركا."""
    cls = default_script.DefaultScript
    if getattr(cls, "_navsounds_events", False):
        return

    def make_caret(original):
        def on_caret_moved(self, event):
            try:
                _on_caret_event(getattr(event, "source", None))
            except Exception:
                pass
            return original(self, event)

        return on_caret_moved

    def make_selection(original):
        def on_selection_changed(self, event):
            try:
                _on_selection(getattr(event, "source", None))
            except Exception:
                pass
            return original(self, event)

        return on_selection_changed

    for name, factory in (("onCaretMoved", make_caret),
                          ("onSelectionChanged", make_selection)):
        original = getattr(cls, name, None)
        if original is None:
            continue
        try:
            setattr(cls, name, factory(original))
        except Exception:
            pass
    cls._navsounds_events = True


# زي NVDA: صوت الكتابة بيطلع للحرف اللي بيتكتب فعلًا. الديليت
# والمسح مابيولّدوش حرف، فمالهمش صوت كتابة عند NVDA.
TYPING_KEYS = ("space", "Return", "KP_Enter")


# ---------------------------------------------------------------------------
# الاختصار من غير تسجيل في أوركا
# ---------------------------------------------------------------------------

# أوركا بتنادي shouldConsume على كل ضغطة، حتى اللي معاها مفتاح أوركا.
# عشان كده بنقرا الاختصار من الضغطة نفسها، ومش محتاجين إن أوركا تقبل
# تسجيل الـ KeyBinding. لو التسجيل شغال كمان، في حماية من التكرار في
# _toggle_command وفي _run_shortcut.

def _shortcut_flags(keybindings):
    return {
        "orca": getattr(keybindings, "ORCA_MODIFIER_MASK", 0),
        "ctrl": getattr(keybindings, "CTRL_MODIFIER_MASK", 0),
        "alt": getattr(keybindings, "ALT_MODIFIER_MASK", 0),
        "shift": getattr(keybindings, "SHIFT_MODIFIER_MASK", 0),
    }


def _log_orca_key(event, keybindings):
    """كل ضغطة معاها مفتاح أوركا بتتكتب، عشان نشوف الحقيقة بدل التخمين."""
    try:
        orca_mask = getattr(keybindings, "ORCA_MODIFIER_MASK", 0)
        state = int(getattr(event, "modifiers", 0) or 0)
        if not orca_mask or not state & orca_mask:
            return
        keyval = getattr(event, "keyval_name", None)
        if keyval in (None, ""):
            keyval = getattr(event, "keyval", None)
        if keyval in (None, ""):
            keyval = getattr(event, "event_string", "")
        expected = core.SHORTCUTS.get(
            engine().config.get("toggle_shortcut", core.DEFAULT_SHORTCUT), {})
        log("أوركا+مفتاح: keyval=%s state=%s hex=%s، المتوقع=%s" % (
            keyval, state, hex(state), expected.get("text", "مفيش")))
    except Exception as error:
        log("أوركا+مفتاح: مش قادر أقرا الضغطة: %s" % error)


def _shortcut_for_event(event, keybindings):
    """اسم الاختصار لو الضغطة دي هي واحد من اختصاراتنا، وإلا None."""
    try:
        if not event.isPressedKey():
            return None
        letter = (event.event_string or "").lower()
        mods = event.modifiers
    except Exception:
        return None
    if len(letter) != 1 or not letter.isalpha():
        return None
    flags = _shortcut_flags(keybindings)
    if not flags["orca"] or not mods & flags["orca"]:
        return None
    wanted = [engine().config.get("toggle_shortcut", core.DEFAULT_SHORTCUT),
              core.SETTINGS_SHORTCUT, core.EXPLORER_SHORTCUT]
    for name in wanted:
        info = core.SHORTCUTS.get(name)
        if not info:
            continue
        if info["text"].rsplit("+", 1)[-1].strip().lower() != letter:
            continue
        mask_name = info["mask"]
        # بنشترط وجود بتات الاختصار بس، ومش بنشترط غياب أي بت تاني،
        # لأن أوركا ساعات بتضيف بتات مش متوقعة.
        needed = []
        if "ctrl" in mask_name:
            needed.append(flags["ctrl"])
        if "alt" in mask_name:
            needed.append(flags["alt"])
        if "shift" in mask_name:
            needed.append(flags["shift"])
        if any(not mods & bit for bit in needed):
            continue
        return name
    return None


_shortcut_times = {}
_toggle_last = (None, 0.0)


def _run_shortcut(name, event):
    """ينفّذ الاختصار من الضغطة نفسها."""
    if name in (core.SETTINGS_SHORTCUT, core.EXPLORER_SHORTCUT):
        now = time.monotonic()
        if now - _shortcut_times.get(name, 0.0) < 1.0:
            return False
        _shortcut_times[name] = now
    log("اختصار: %s اشتغل من الضغطة مباشرة" % name)
    if name == core.SETTINGS_SHORTCUT:
        _settings_command(event)
        return True
    if name == core.EXPLORER_SHORTCUT:
        _explorer_command(event)
        return True
    _toggle_command(event)
    return True


def _announce(text):
    """سطر واحد في الترمنال وفي السجل، عشان نعرف الكود اتنفّذ فعلًا."""
    line = "navsounds-orca: %s (version %s)" % (text, core.VERSION)
    try:
        print(line, flush=True)
    except Exception:
        pass
    log("تحميل: " + line)


def _wrap_keys(input_event, keybindings):
    cls = input_event.KeyboardEvent
    if getattr(cls, "_navsounds_keys", False):
        return
    original = cls.shouldConsume

    def should_consume(self):
        result = original(self)
        try:
            _note_key(self)
        except Exception:
            pass
        try:
            _log_orca_key(self, keybindings)
        except Exception:
            pass
        try:
            name = _shortcut_for_event(self, keybindings)
            if name is not None:
                _run_shortcut(name, self)
                # بنستهلك الضغطة عشان الحرف ما يتكتبش في البرنامج اللي قدامه
                return (True, "navsounds shortcut")
        except Exception:
            pass
        try:
            _on_key(self, keybindings)
        except Exception:
            pass
        return result

    cls.shouldConsume = should_consume
    cls._navsounds_keys = True
    _announce("keyboard hook installed: shouldConsume wrapped")


def _on_key(event, keybindings):
    eng = engine()
    try:
        raw = event.event_string or ""
    except Exception:
        raw = ""

    # مفاتيح بنسجّل عنها حتى لو اتسابت، عشان نعرف هي وصلت مسار الكتابة ولا لأ.
    # المسح والديليت بيوصلوا كحروف تحكم، فبنكتبهم بصيغة مقروءة.
    notable = raw in ("Delete", "BackSpace", "Return", "KP_Enter", "space",
                      "\x7f", "\x08")
    try:
        pressed = event.isPressedKey()
    except Exception:
        pressed = False

    def skip(reason):
        # بنسجّل على الضغطة بس. الإفلات كان بيطلّع سطر تاني لكل مفتاح
        # وكان بيوهم إن المفتاح اتساب وهو أصلًا إفلات.
        if notable and pressed:
            log("كتابة: المفتاح %r، اتساب: %s" % (raw, reason))
        return False

    if not pressed:
        return skip("إفلات")
    if not eng.config.get("typing_sounds", True):
        return skip("أصوات الكتابة مقفولة")
    try:
        if event.isModifierKey():
            return skip("مفتاح تعديل")
        modifiers = event.modifiers
        if modifiers & (keybindings.CTRL_MODIFIER_MASK |
                        keybindings.ALT_MODIFIER_MASK |
                        keybindings.ORCA_MODIFIER_MASK):
            return skip("معاه Ctrl أو Alt أو مفتاح أوركا")
        text = event.event_string
    except Exception:
        return skip("خطأ في قراءة الحدث")
    if not text:
        return skip("مفيش اسم مفتاح")
    if text not in TYPING_KEYS:
        if len(text) != 1 or text.isspace():
            return skip("مش مفتاح كتابة عند NVDA")
        # حروف التحكم زي المسح (0x7f) والرجوع (0x08) مش حروف كتابة عند
        # NVDA، فمالهاش صوت كتابة. كانت بتاخد صوت حرف.
        if ord(text) < 0x20 or ord(text) == 0x7f:
            return skip("حرف تحكم، زي المسح")
    if eng.config.get("typing_only_in_text", False) and not _focus_editable():
        return skip("مش جوه حقل كتابة")
    if not eng.typing_allowed():
        return skip("أصوات الكتابة متوقفة")
    played = eng.play_typing()
    log("كتابة: المفتاح %r، الملف %s، اشتغل %s" % (
        text, os.path.basename(eng.last_source) if played else "مفيش",
        "نعم" if played else "لأ"))
    return played


MASK_NAMES = {
    "orca_shift": "ORCA_SHIFT_MODIFIER_MASK",
    "orca_alt": "ORCA_ALT_MODIFIER_MASK",
    "orca_alt_shift": "ORCA_ALT_SHIFT_MODIFIER_MASK",
    "orca_ctrl": "ORCA_CTRL_MODIFIER_MASK",
    "orca_ctrl_alt": "ORCA_CTRL_ALT_MODIFIER_MASK",
}


_bindings_logged = [False]


def _wrap_bindings(script_module, default_module, input_event, keybindings):
    handlers = {}
    try:
        handlers["toggle"] = input_event.InputEventHandler(
            _toggle_command, "تشغيل أو إيقاف أصوات التنقل (Navigation Sound Effects)")
        handlers["settings"] = input_event.InputEventHandler(
            _settings_command, "فتح إعدادات Navigation Sound Effects")
        handlers["explorer"] = input_event.InputEventHandler(
            _explorer_command, "استكشاف الأصوات: اسمع صوت كل دور")
    except Exception:
        return

    def report(message):
        if not _bindings_logged[0]:
            log("اختصار: " + message)

    def add(bindings, shortcut_key, handler, clicks):
        info = core.SHORTCUTS.get(shortcut_key)
        if not info:
            report("اسم اختصار مش معروف: %s" % shortcut_key)
            return
        if handler is None:
            report("%s: مفيش معالج" % info["text"])
            return
        mask_name = MASK_NAMES.get(info["mask"])
        mask = getattr(keybindings, mask_name, None)
        if mask is None:
            report("%s: الماسك %s مش موجود في أوركا" % (info["text"], mask_name))
            return
        letter = info["text"].rsplit("+", 1)[-1].strip().lower()
        added = 0
        errors = []
        for keysym in (letter, letter.upper()):
            try:
                binding = keybindings.KeyBinding(
                    keysym, keybindings.defaultModifierMask, mask, handler, clicks)
                if info.get("keycode"):
                    binding.keycode = info["keycode"]
                bindings.add(binding)
                added += 1
            except Exception as error:
                errors.append(str(error))
        if added:
            report("اتسجل %s على زرار %s، الماسك %s، ضغطات %d" % (
                info["text"], info.get("keycode") or "الحرف نفسه",
                mask_name, clicks))
        else:
            report("فشل تسجيل %s: %s" % (info["text"], "; ".join(errors) or "سبب غير معروف"))

    def build(get_key_bindings, self, enabled_only):
        result = get_key_bindings(self, enabled_only)
        try:
            shortcut = engine().config.get("toggle_shortcut", core.DEFAULT_SHORTCUT)
            add(result, shortcut, handlers.get("toggle"), 1)
            add(result, shortcut, handlers.get("toggle"), 2)
            add(result, core.SETTINGS_SHORTCUT, handlers.get("settings"), 1)
            add(result, core.EXPLORER_SHORTCUT, handlers.get("explorer"), 1)
        except Exception:
            pass
        return result

    for cls, name, flag in (
        (script_module.Script, "getKeyBindings", "_navsounds_bindings"),
        (default_module.DefaultScript, "getKeyBindings", "_navsounds_default_bindings"),
    ):
        if getattr(cls, flag, False):
            continue
        original = getattr(cls, name, None)
        if original is None:
            continue

        def make(original=original):
            def wrapper(self, enabledOnly=True):
                return build(original, self, enabledOnly)
            return wrapper

        setattr(cls, name, make())
        setattr(cls, flag, True)


def _all_subclasses(cls):
    result = []
    for child in cls.__subclasses__():
        result.append(child)
        result.extend(_all_subclasses(child))
    return result


def _wrap_speech():
    try:
        from orca import speech_generator
    except Exception:
        return
    classes = [speech_generator.SpeechGenerator]
    classes.extend(_all_subclasses(speech_generator.SpeechGenerator))
    for cls in classes:
        if "_navsounds_role" in cls.__dict__:
            continue
        original = getattr(cls, "_generateRoleName", None)
        if original is None:
            continue

        def make(original=original):
            def _generateRoleName(self, obj, **args):
                try:
                    eng = engine()
                    if eng.config.get("suppress_role_speech", False):
                        role, states = role_and_states(obj)
                        if eng.nav_sound_for(role, states):
                            return []
                except Exception:
                    pass
                return original(self, obj, **args)
            return _generateRoleName

        try:
            cls._generateRoleName = make()
            cls._navsounds_role = True
        except Exception:
            continue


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
