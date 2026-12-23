#!/usr/bin/env bash
# شخّص-الأصوات.sh
# بيقرا إعداد صوت الأسهم ويقول بالظبط إيه اللي بيشتغل دلوقتي.
# مابيغيّرش أي حاجة، ومابيلمسش أي ملف.
#
# الاستخدام:
#   bash شخّص-الأصوات.sh
#   bash شخّص-الأصوات.sh > تقرير-الأصوات.txt 2>&1
#
# لو السجل فاضي، شغّل الأول: bash install.sh loud، وبعدين دوس أسهم جوه مجلد
# وعلى سطح المكتب، وبعدين شغّل السكربت ده تاني، وبعدين: bash install.sh quiet

set -u

TARGET="${XDG_DATA_HOME:-$HOME/.local/share}/orca/navsounds-orca"
HERE="$(cd "$(dirname "$0")" && pwd)"
LOG="${XDG_CACHE_HOME:-$HOME/.cache}/navsounds-orca/addon.log"

SRC=""
for candidate in "$TARGET" "$HERE" "$HERE/navsounds-orca" \
    "$HOME/Downloads/navsounds-orca" "$HOME/Downloads" "$HOME/تنزيلات/navsounds-orca"; do
    if [ -f "$candidate/navsounds_core.py" ]; then
        SRC="$candidate"
        break
    fi
done

if [ -z "$SRC" ]; then
    printf '%s\n' "مش لاقي ملفات الإضافة."
    printf '%s\n' "حط السكربت ده جوه مجلد navsounds-orca اللي فيه navsounds_core.py وشغّله تاني."
    printf '%s\n' "أو ثبّت الإضافة الأول: bash install.sh"
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' "بايثون مش موجود. ثبّته: sudo apt install -y python3"
    exit 1
fi

python3 - "$SRC" "$LOG" <<'PYEOF'
import hashlib
import json
import os
import re
import sys
import wave

src, log_path = sys.argv[1], sys.argv[2]
sys.path.insert(0, src)
try:
    import navsounds_core as core
except Exception as error:
    print("مش قادر أحمّل ملفات الإضافة من %s: %s" % (src, error))
    raise SystemExit(1)

print("١) النسخة")
print("   الإصدار: %s" % core.VERSION)
print("   الملفات من: %s" % src)

raw = core.read_raw_config()
config = core.load_config()

print("")
print("٢) الإعدادات")
print("   الملف: %s" % core.config_path())
if not raw:
    print("   مفيش ملف إعدادات، يعني كله على الافتراضي و arrow_sound = auto")
else:
    print("   arrow_sound زي ما هو مكتوب: %s" % json.dumps(
        raw.get("arrow_sound", "<مش موجود>"), ensure_ascii=False))
print("   arrow_sound بعد التنضيف: %s" % json.dumps(
    config.get("arrow_sound"), ensure_ascii=False))
print("   حزمة العناصر: %s" % config.get("nav_pack"))
print("   حزمة الكتابة: %s" % config.get("typing_pack"))
print("   المفتاح الكلي: %s" % config.get("enabled"))
print("   أصوات العناصر: %s" % config.get("element_sounds"))
print("   أصوات التنقل بالسهم: %s" % config.get("arrow_nav_sounds"))
print("   السجل الكثيف: %s" % config.get("verbose_log"))

arrow_path = core.custom_arrow_path()
print("")
print("٣) ملف arrow.wav")
print("   المسار: %s" % arrow_path)
if os.path.isfile(arrow_path):
    size = os.path.getsize(arrow_path)
    line = "   موجود، الحجم %d بايت" % size
    try:
        with wave.open(arrow_path, "rb") as handle:
            rate = handle.getframerate()
            frames = handle.getnframes()
            seconds = (frames / float(rate)) if rate else 0.0
            line += "، المدة %.2f ثانية، القنوات %d، التردد %d" % (
                seconds, handle.getnchannels(), rate)
    except Exception as error:
        line += "، بس مش مقروء كملف wav: %s" % error
    print(line)
    try:
        with open(arrow_path, "rb") as handle:
            print("   البصمة: %s" % hashlib.sha256(handle.read()).hexdigest())
    except Exception as error:
        print("   مش قادر أقرا الملف: %s" % error)
else:
    print("   مش موجود")

engine = core.SoundEngine(config)
folder_name = core.sound_for("table_cell", {"expandable"}, engine.nav_names,
                             ignore_containers=False)
folder_file = engine._nav_sounds.get(folder_name or "", "")

print("")
print("٤) صوت المجلدات المرجعي (اللي كان بيشتغل في 1.27)")
print("   جوه المجلدات كل ملف بيطلع دوره table_cell ومعاه حالة expandable،")
print("   والقاعدة بتحوّله لصوت عنصر القايمة.")
if folder_name:
    print("   اسم الصوت: %s" % folder_name)
    print("   الملف: %s" % (folder_file or "مش موجود في الحزمة"))
    print("   الأمر اللي بيخلّي كل مكان يشغّل نفس الملف ده:")
    print("   bash install.sh arrow folder")
else:
    print("   مفيش ملف مطابق في حزمة %s" % config.get("nav_pack"))

print("")
print("٥) اللي هيشتغل دلوقتي في النسخة المثبتة لكل دور")
rows = [
    ("ملفات المجلدات (table_cell + expandable)", "table_cell", ("expandable",)),
    ("أيقونات سطح المكتب (icon)", "icon", ()),
    ("عنصر قايمة (list_item)", "list_item", ()),
    ("عنصر شجرة (tree_item)", "tree_item", ()),
    ("خلية جدول لوحدها (table_cell)", "table_cell", ()),
    ("عنصر قابل للضغط (clickable)", "clickable", ()),
    ("عنصر بيانات (dataitem)", "dataitem", ()),
    ("نص ثابت (statictext)", "statictext", ()),
    ("عنصر قائمة (menu_item)", "menu_item", ()),
    ("زرار (push_button)", "push_button", ()),
    ("تاب (page_tab)", "page_tab", ()),
    ("خانة كتابة (entry)", "entry", ()),
]
for label, role, states in rows:
    name = engine.nav_sound_for(role, set(states))
    if not name:
        print("   %s: مفيش صوت" % label)
    elif name == core.CUSTOM_ARROW_NAME:
        print("   %s: arrow.wav" % label)
    else:
        print("   %s: %s" % (label, os.path.basename(
            engine._nav_sounds.get(name, name))))

print("")
print("٦) الخلاصة")
value = config.get("arrow_sound")
if value == "custom" and os.path.isfile(arrow_path):
    print("   arrow_sound = custom و arrow.wav موجود.")
    print("   يعني كل أدوار التنقل بتشغّل arrow.wav، وهو ملف محفوظ من اختيار قديم،")
    print("   ومش بالضرورة هو نفس ملف المجلدات.")
    if folder_name:
        print("   لو عايز كل مكان يبقى صوت المجلدات:")
        print("   bash install.sh arrow folder")
elif value == "custom":
    print("   arrow_sound = custom بس arrow.wav مش موجود، فالإضافة بترجع لصوت كل دور.")
    print("   يعني السلوك زي auto دلوقتي.")
elif value in (None, "", "auto"):
    print("   arrow_sound = auto، يعني كل دور بياخد صوته، والسلوك زي 1.27 بالظبط.")
    if folder_name:
        print("   لو عايز صوت واحد في كل مكان يبقى صوت المجلدات:")
        print("   bash install.sh arrow folder")
else:
    print("   arrow_sound = %s" % json.dumps(value, ensure_ascii=False))
    if value in engine._nav_sounds:
        print("   ده اسم ملف موجود في الحزمة: %s" % engine._nav_sounds[value])
        print("   يعني كل أدوار التنقل بتشغّل الملف ده.")
    else:
        print("   الاسم ده مش موجود في الحزمة، فالإضافة بترجع لصوت كل دور.")

print("")
print("٧) السجل")
print("   الملف: %s" % log_path)
if not os.path.isfile(log_path):
    print("   مفيش سجل. يعني الإضافة ماشتغلتش جوه أوركا، أو الوضع الهادي شغال")
    print("   ومفيش أخطاء. للتشخيص: bash install.sh loud ثم حرّك الأسهم ثم أعد السكربت.")
else:
    try:
        with open(log_path, encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
    except Exception as error:
        lines = []
        print("   مش قادر أقرا السجل: %s" % error)
    print("   عدد السطور: %d" % len(lines))
    recent = lines[-5000:]
    manager = [line for line in recent if "مدير ملفات" in line]
    focus = [line for line in recent if "تركيز:" in line]
    print("   سطور حركة الأسهم جوه مدير الملفات: %d" % len(manager))
    print("   سطور التركيز: %d" % len(focus))
    if manager:
        print("   آخر ٦ حركات أسهم جوه المجلدات (بالتاريخ والملف اللي اشتغل):")
        for line in manager[-6:]:
            print("     " + line)
    else:
        print("   مفيش سطور لحركة الأسهم جوه المجلدات.")
    if focus:
        print("   آخر ٦ سطور تركيز:")
        for line in focus[-6:]:
            print("     " + line)
    counts = {}
    for line in recent:
        found = re.search(r"الملف ([^\s،]+)", line)
        if found:
            name = found.group(1)
            counts[name] = counts.get(name, 0) + 1
    if counts:
        print("   أكثر الملفات اللي اتشغلت في آخر السجل:")
        for name, number in sorted(counts.items(), key=lambda item: -item[1])[:8]:
            print("     %s: %d مرة" % (name, number))

print("")
print("خلصنا. السكربت ده ماغيّرش أي حاجة.")
PYEOF

exit 0
