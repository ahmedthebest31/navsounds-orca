#!/usr/bin/env bash
# أصوات التنقل لأوركا: برنامج التثبيت
#
#   bash install.sh              تثبيت
#   bash install.sh remove       إزالة (إعداداتك وحزمك المستوردة بتفضل)
#   bash install.sh status       بيقول إيه اللي متثبت
#   bash install.sh doctor       فحص كامل
#   bash install.sh debug        آخر الأصوات اللي اشتغلت فعلاً (سجل المؤشر)
#   bash install.sh restart      إعادة تشغيل أوركا وتأكيد إن الإضافة اتحمّلت
#   bash install.sh settings     فتح نافذة الإعدادات
#   bash install.sh samples      يسمّعك أصوات العناصر واحد ورا التاني بالأسماء
#   bash install.sh arrow X      يخلّي صوت الأسهم في مدير الملفات هو الملف X
#   bash install.sh arrow folder يخلّي صوت التنقل كله هو نفسه صوت ملفات المجلدات
#   bash install.sh quiet        يقفل الكتابة الكثيفة في السجل (الافتراضي)
#   bash install.sh loud         يفتح الكتابة الكثيفة للتشخيص
#
#   bash install.sh install --install-deps
#                                يثبّت الحزم الناقصة بالأمر اللي بيطلبه
#   bash install.sh install --version 1.0.0
#                                يثبّت إصدار محدد من صفحة الإصدارات
#
# التثبيت من غير ملفات جانب السكربت (سطر واحد من GitHub) بينزّل أرشيف
# الإصدار ويتحقق من البصمة قبل أي تثبيت. مفيش حاجة محتاجة root.
#
# التثبيت مابيمسحش أي ملف من مجلد المصدر ولا من مجلد المستخدم. الملف الوحيد
# اللي بيتغيّر بره مجلد الإضافة هو سطر الإضافة في ملف تخصيص أوركا، وبيتعمل
# منه نسخة احتياطية قبل أي تغيير.

set -u

HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
ORCADIR="$DATA/orca"
TARGET="$ORCADIR/navsounds-orca"
CUST="$ORCADIR/orca-customizations.py"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/navsounds-orca"
DESKTOP_FILE="$DATA/applications/navsounds-orca-settings.desktop"
BEGIN="# >>> navsounds-orca >>>"
END="# <<< navsounds-orca <<<"
FILES="navsounds_compat.py navsounds_core.py navsounds_orca.py navsounds_settings.py navsounds_explorer.py navsounds_doctor.py navsounds_samples.py navsounds_strings.py wav_meta.py make_packs.py packs_check.py"
REPO_SLUG="ahmedthebest31/navsounds-orca"
# مكان الإصدارات. المتغيّر ده للتجربة والمرايا، ومش محتاج يتغيّر للمستخدم.
RELEASE_BASE="${NAVSOUNDS_RELEASE_BASE:-https://github.com/$REPO_SLUG/releases}"
ASSET_NAME="navsounds-orca"

ACTION="install"
WANT_VERSION=""
INSTALL_DEPS=0

# المدى المدعوم. نفس الأرقام اللي في navsounds_compat.py.
ORCA_MIN=46
ORCA_MAX=51

say() { printf '%s\n' "$1"; }

parse_args() {
    ACTION="install"
    WANT_VERSION=""
    INSTALL_DEPS=0
    local action_set=0
    while [ $# -gt 0 ]; do
        case "$1" in
            --version)
                WANT_VERSION="${2:-}"
                shift 2 2>/dev/null || shift
                ;;
            --version=*)
                WANT_VERSION="${1#--version=}"
                shift
                ;;
            --install-deps)
                INSTALL_DEPS=1
                shift
                ;;
            -*)
                say "خيار مش معروف: $1"
                usage
                exit 1
                ;;
            *)
                if [ "$action_set" -eq 0 ]; then
                    ACTION="$1"
                    action_set=1
                fi
                shift
                ;;
        esac
    done
}

usage() {
    say "الاستخدام: bash install.sh [install|remove|status|doctor|settings|samples|debug|quiet|loud|arrow]"
    say "تثبيت الحزم الناقصة كمان: bash install.sh install --install-deps"
    say "تثبيت إصدار محدد: bash install.sh install --version 1.0.0"
    say "صوت التنقل الواحد زي صوت المجلدات: bash install.sh arrow folder"
    say "ترجيع السلوك القديم: bash install.sh arrow auto"
}

download() {
    url="$1"
    target="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url" -o "$target"
        return $?
    fi
    if command -v wget >/dev/null 2>&1; then
        wget -q "$url" -O "$target"
        return $?
    fi
    say "محتاج curl أو wget عشان أنزّل الإصدار."
    return 1
}

# بيتشغّل بس لما السكربت يبقى لوحده (سطر واحد من GitHub) أو لما يتطلب إصدار
# محدد. بينزّل الأرشيف وبصمته، يتحقق، يفك، وبعدين يسلّم لبرنامج التثبيت
# الحقيقي اللي جوه الأرشيف.
bootstrap() {
    if [ -n "$WANT_VERSION" ] && [ "$ACTION" != "install" ]; then
        say "--version بيتستخدم مع install بس."
        exit 1
    fi
    if [ -n "${NAVSOUNDS_BOOTSTRAPPED:-}" ]; then
        say "ملفات الإضافة مش موجودة جانب السكربت، والأرشيف اتحمّل قبل كده."
        exit 1
    fi
    if [ -n "$WANT_VERSION" ]; then
        base="$RELEASE_BASE/download/v$WANT_VERSION"
        label="الإصدار $WANT_VERSION"
    else
        base="$RELEASE_BASE/latest/download"
        label="آخر إصدار"
    fi
    say "بجيب $label من $base"
    if ! command -v tar >/dev/null 2>&1; then
        say "محتاج tar لفك الأرشيف."
        exit 1
    fi
    tmp="$(mktemp -d)" || { say "مش قادر أعمل مجلد مؤقت."; exit 1; }
    trap 'rm -rf "$tmp"' EXIT
    if ! download "$base/$ASSET_NAME.tar.gz" "$tmp/$ASSET_NAME.tar.gz"; then
        say "فشل تنزيل $base/$ASSET_NAME.tar.gz"
        say "لو الإصدارات لسه مش منشورة، نزّل ملف zip واستخدم: bash install.sh"
        exit 1
    fi
    if download "$base/$ASSET_NAME.tar.gz.sha256" "$tmp/$ASSET_NAME.tar.gz.sha256"; then
        if ! (cd "$tmp" && sha256sum -c "$ASSET_NAME.tar.gz.sha256"); then
            say "البصمة مش مطابقة. مش هثبّت حاجة من غير تحقق."
            exit 1
        fi
    else
        say "مفيش ملف بصمة جانب الإصدار. مش هثبّت من غير تحقق."
        exit 1
    fi
    if ! tar -xzf "$tmp/$ASSET_NAME.tar.gz" -C "$tmp"; then
        say "الأرشيف مش سليم."
        exit 1
    fi
    if [ ! -f "$tmp/$ASSET_NAME/install.sh" ]; then
        say "الأرشيف مفيهوش مجلد $ASSET_NAME."
        exit 1
    fi
    say "البصمة تمام. بثبّت من $tmp/$ASSET_NAME"
    if [ "$INSTALL_DEPS" -eq 1 ]; then
        NAVSOUNDS_BOOTSTRAPPED=1 bash "$tmp/$ASSET_NAME/install.sh" "$ACTION" --install-deps
    else
        NAVSOUNDS_BOOTSTRAPPED=1 bash "$tmp/$ASSET_NAME/install.sh" "$ACTION"
    fi
    status=$?
    exit $status
}

orca_binary() {
    command -v orca >/dev/null 2>&1 && return 0
    [ -x /usr/bin/orca ] && return 0
    return 1
}

orca_version() {
    python3 - <<'PYEOF' 2>/dev/null
try:
    from orca import orca_platform

    print(getattr(orca_platform, "version", "") or "")
except Exception:
    print("")
PYEOF
}

version_supported() {
    python3 - "$1" "$ORCA_MIN" "$ORCA_MAX" <<'PYEOF'
import re
import sys

text, low, high = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
match = re.match(r"\s*(\d+)", text or "")
if not match:
    raise SystemExit(1)
raise SystemExit(0 if low <= int(match.group(1)) <= high else 1)
PYEOF
}

addon_version() {
    python3 - "$1" <<'PYEOF' 2>/dev/null
import sys

sys.path.insert(0, sys.argv[1])
try:
    import navsounds_core

    print(navsounds_core.VERSION)
except Exception:
    print("")
PYEOF
}

# بيشيل بلوك الإضافة من ملف تخصيص أوركا، وبس. أي سطر تاني بيفضل زي ما هو،
# وأي سطر بيربط نسخة قديمة من الإضافة بيتشال عشان مايشتغلش مرتين.
strip_block() {
    [ -f "$CUST" ] || return 0
    python3 - "$CUST" <<'PYEOF'
import sys

path = sys.argv[1]
with open(path, encoding="utf-8", errors="replace") as handle:
    lines = handle.read().splitlines()

kept = []
skip = False
for line in lines:
    low = line.strip().lower()
    if not skip and low.startswith("#") and ">>>" in line and "navsounds" in low:
        skip = True
        continue
    if skip:
        if low.startswith("#") and "<<<" in line and "navsounds" in low:
            skip = False
        continue
    # سطر ربط قديم من نسخة سابقة، بأي شكل.
    if low.startswith("import navsounds_orca") or low.startswith("from navsounds_orca"):
        continue
    kept.append(line)

text = "\n".join(kept).rstrip("\n")
with open(path, "w", encoding="utf-8") as handle:
    handle.write(text + "\n" if text else "")
PYEOF
}

install_block() {
    for f in $FILES; do
        if [ ! -f "$HERE/$f" ]; then
            say "فيه ملف ناقص جانب برنامج التثبيت: $f"
            return 1
        fi
    done
    if [ ! -d "$HERE/packs" ]; then
        say "مجلد الأصوات packs ناقص. فك الضغط من جديد وخلّي المجلد كامل."
        return 1
    fi
    if ! command -v python3 >/dev/null 2>&1; then
        say "بايثون مش متثبت. ثبّته الأول: sudo apt install -y python3"
        return 1
    fi

    say "خطوة 1 من 7: فحص أوركا..."
    if ! orca_binary; then
        say "أوركا مش متثبت على الجهاز. الإضافة دي بتشتغل جوه أوركا."
        say "ثبّته الأول: sudo apt install -y orca"
        return 1
    fi
    ORCA_VERSION="$(orca_version)"
    if [ -n "$ORCA_VERSION" ]; then
        say "أوركا الموجود: $ORCA_VERSION"
    else
        say "أوركا موجود، بس رقم النسخة مش مقروء."
    fi
    say "المدى المدعوم: أوركا $ORCA_MIN إلى $ORCA_MAX"
    if [ -n "$ORCA_VERSION" ] && ! version_supported "$ORCA_VERSION"; then
        say "تنبيه: النسخة دي خارج المدى المدعوم."
        say "الإضافة هتشتغل باللي متاح، والسجل هيقول إيه اللي اتسجّل وإيه اللي لأ."
    fi

    say "خطوة 2 من 7: فحص أدوات مساعدة..."
    MISSING=""
    command -v paplay >/dev/null 2>&1 || command -v pw-play >/dev/null 2>&1 \
        || command -v aplay >/dev/null 2>&1 || command -v play >/dev/null 2>&1 \
        || command -v ffplay >/dev/null 2>&1 || MISSING="$MISSING pulseaudio-utils"
    python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" \
        >/dev/null 2>&1 || MISSING="$MISSING python3-gi gir1.2-gtk-3.0"
    python3 -c "import gi; gi.require_version('Atspi','2.0'); from gi.repository import Atspi" \
        >/dev/null 2>&1 || MISSING="$MISSING python3-pyatspi gir1.2-atspi-2.0"
    if [ -n "$MISSING" ]; then
        say "حزم ناقصة:$MISSING"
        if [ "$INSTALL_DEPS" -eq 1 ] && [ -t 0 ] && command -v sudo >/dev/null 2>&1; then
            say "هحاول أثبّتها. ممكن يطلب كلمة السر."
            sudo apt-get install -y $MISSING || say "التثبيت فشل. جرّب بنفسك: sudo apt install -y$MISSING"
        else
            say "ثبّتها بنفسك: sudo apt install -y$MISSING"
            say "أو شغّل: bash install.sh install --install-deps"
        fi
    else
        say "كل الأدوات المساعدة موجودة."
    fi

    say "خطوة 3 من 7: نسخ الملفات..."
    # بنمسح النسخة المثبتة كلها الأول. النسخ فوق القديمة بيسيب ملفات قديمة
    # و__pycache__ قديم شغال.
    rm -rf "$TARGET"
    mkdir -p "$TARGET"
    for f in $FILES; do
        cp "$HERE/$f" "$TARGET/$f" || { say "مش قادر أنسخ $f"; return 1; }
    done
    # فحص المانيفست من غير أي حذف، وبعدين نسخ ملفات الأصوات الرسمية بس.
    python3 "$HERE/packs_check.py" verify "$HERE" 2>&1 | sed 's/^/  /'
    mkdir -p "$TARGET/packs"
    python3 "$HERE/packs_check.py" copy "$HERE" "$TARGET" 2>&1 | sed 's/^/  /'
    if [ "${PIPESTATUS[0]}" -ne 0 ]; then
        say "فيه مشكلة في ملفات الأصوات، شوف الرسائل فوق."
        return 1
    fi
    for extra in Navigation-Sound-Effects-ar.txt LICENSE-navsounds-GPLv2.txt packs.manifest README.md CHANGELOG.md; do
        [ -f "$HERE/$extra" ] && cp "$HERE/$extra" "$TARGET/$extra"
    done
    chmod +x "$TARGET/navsounds_settings.py" "$TARGET/navsounds_explorer.py" "$TARGET/navsounds_doctor.py" 2>/dev/null

    say "خطوة 4 من 7: الربط بأوركا..."
    if [ -f "$CUST" ]; then
        BACKUP="$CUST.bak.$(date +%Y%m%d-%H%M%S)"
        cp "$CUST" "$BACKUP" && say "عملت نسخة احتياطية من ملف تخصيص أوركا: $BACKUP"
    fi
    strip_block
    {
        printf '%s\n' "$BEGIN"
        printf '%s\n' 'import os, sys'
        printf '%s\n' '_ns_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "navsounds-orca")'
        printf '%s\n' 'if _ns_dir not in sys.path:'
        printf '%s\n' '    sys.path.insert(0, _ns_dir)'
        printf '%s\n' 'try:'
        printf '%s\n' '    import navsounds_orca'
        printf '%s\n' '    navsounds_orca.install()'
        printf '%s\n' 'except Exception as _ns_err:'
        printf '%s\n' '    print("navsounds-orca failed to load:", _ns_err)'
        printf '%s\n' "$END"
    } >> "$CUST"
    if python3 -m py_compile "$CUST" 2>/dev/null; then
        say "ملف تخصيص أوركا سليم."
    else
        if [ -n "${BACKUP:-}" ] && [ -f "${BACKUP:-}" ]; then
            cp "$BACKUP" "$CUST"
            say "تحذير: ملف تخصيص أوركا اتكسر بعد التنضيف، فرجّعته زي ما كان من $BACKUP"
            say "يعني الإضافة مش هتشتغل. ابعتلي الملف ده وشوف: bash install.sh doctor"
        else
            say "تحذير: ملف تخصيص أوركا فيه خطأ. شغّل: bash install.sh doctor"
        fi
    fi

    say "خطوة 5 من 7: أوامر الإعدادات والاستكشاف..."
    mkdir -p "$BIN" "$(dirname "$DESKTOP_FILE")"
    {
        printf '%s\n' '#!/usr/bin/env bash'
        printf '%s\n' "exec python3 \"$TARGET/navsounds_settings.py\" \"\$@\""
    } > "$BIN/navsounds-settings"
    chmod +x "$BIN/navsounds-settings"
    {
        printf '%s\n' '#!/usr/bin/env bash'
        printf '%s\n' "exec python3 \"$TARGET/navsounds_explorer.py\" \"\$@\""
    } > "$BIN/navsounds-explorer"
    chmod +x "$BIN/navsounds-explorer"
    {
        printf '%s\n' '[Desktop Entry]'
        printf '%s\n' 'Type=Application'
        printf '%s\n' 'Name=Navigation Sound Effects'
        printf '%s\n' 'Comment=إعدادات أصوات التنقل لأوركا (Navigation Sound Effects)'
        printf '%s\n' "Exec=$BIN/navsounds-settings"
        printf '%s\n' 'Terminal=false'
        printf '%s\n' 'Categories=Settings;Accessibility;'
    } > "$DESKTOP_FILE"

    say "خطوة 6 من 7: فحص الملفات المثبتة..."
    if python3 "$TARGET/navsounds_doctor.py" >/tmp/navsounds-doctor.out 2>&1; then
        say "الفحص مالقاش مشاكل."
    else
        say "الفحص لقى حاجة. شوف: bash install.sh doctor"
    fi
    rm -f /tmp/navsounds-doctor.out

    say "خطوة 7 من 7: خلصنا."
    INSTALLED="$(addon_version "$TARGET")"
    if [ -n "$INSTALLED" ]; then
        say "الإصدار المثبت: $INSTALLED في $TARGET"
    else
        say "تنبيه: مش قادر أقرا الإصدار المثبت. شوف: bash install.sh doctor"
    fi
    say "أوركا: ${ORCA_VERSION:-غير معروف} (المدعوم: $ORCA_MIN إلى $ORCA_MAX)"
    python3 - "$TARGET" <<'PYEOF'
import os
import sys

target = sys.argv[1]
sys.path.insert(0, target)
try:
    import navsounds_core as core

    status = core.arrow_status(core.load_config())
    if status["path"]:
        print("صوت الأسهم الحالي: %s" % os.path.basename(status["path"]))
    else:
        print("صوت الأسهم الحالي: auto، كل دور بياخد صوته")
except Exception as error:
    print("مش قادر أقرا صوت الأسهم: %s" % error)
PYEOF
    say "اقفل أوركا وافتحه من جديد عشان يحمّل الإضافة: orca --replace"
    say "بعد كده Insert+Shift+M بيقفل أصوات العناصر ويفتحها، ولو ضغطته مرتين بيقفل أصوات الكتابة."
    say "إعدادات: Insert+Shift+S، أو الأمر: navsounds-settings"
    say "استكشاف الأصوات: Insert+Alt+L، أو الأمر: navsounds-explorer"
    say ""
    say "سجل الإضافة بيقول النسخة اللي اتقرت وإيه اللي اتسجّل:"
    say "  ${XDG_CACHE_HOME:-\$HOME/.cache}/navsounds-orca/addon.log"
    return 0
}

remove_block() {
    strip_block
    rm -rf "$TARGET"
    rm -f "$BIN/navsounds-settings" "$BIN/navsounds-explorer" "$DESKTOP_FILE"
    say "الإضافة اتشالت من أوركا."
    say "إعداداتك وحزمك المستوردة زي ما هي في $CONFIG_DIR"
    say "امسح المجلد ده بنفسك لو عايز تمسحهم كمان."
    say "اعمل: orca --replace"
}

parse_args "$@"

if [ -n "$WANT_VERSION" ] && [ "$ACTION" != "install" ]; then
    say "--version بيتستخدم مع install بس."
    exit 1
fi

if [ ! -f "$HERE/navsounds_core.py" ] || { [ -n "$WANT_VERSION" ] && [ "$ACTION" = "install" ]; }; then
    if [ "$ACTION" = "install" ]; then
        bootstrap
    fi
fi

case "$ACTION" in
    install)
        install_block
        ;;

    remove)
        remove_block
        ;;

    settings)
        if [ -f "$TARGET/navsounds_settings.py" ]; then
            exec python3 "$TARGET/navsounds_settings.py" "${2:-}"
        else
            exec python3 "$HERE/navsounds_settings.py" "${2:-}"
        fi
        ;;

    samples)
        SCRIPT="$HERE/navsounds_samples.py"
        if [ ! -f "$SCRIPT" ]; then
            SCRIPT="$TARGET/navsounds_samples.py"
        fi
        if [ ! -f "$SCRIPT" ]; then
            say "ملف الأصوات التجريبية مش موجود. فك الزيب من جديد."
            exit 1
        fi
        shift || true
        exec python3 "$SCRIPT" "$@"
        ;;

    arrow)
        python3 - "$HERE" "${2:-}" <<'PYEOF'
import os
import shutil
import sys

root = sys.argv[1]
name = (sys.argv[2] if len(sys.argv) > 2 else "").strip()
low = name.lower()
if low.endswith(".wav"):
    low = low[:-4]
sys.path.insert(0, root)
try:
    import navsounds_core as core
except Exception as error:
    print("مش قادر أحمّل ملفات الإضافة: %s" % error)
    print("شغّل الأمر من جوه مجلد navsounds-orca: cd ~/Downloads/navsounds-orca")
    sys.exit(1)

config = core.load_config()
nav_pack = config.get("nav_pack") or "default"
packs = os.path.join(root, "packs")


def nav_files(pack):
    folder = os.path.join(packs, "nav", pack)
    try:
        return sorted(f[:-4] for f in os.listdir(folder) if f.endswith(".wav"))
    except Exception:
        return []


def resolve(value):
    if "/" in value:
        pack, stem = value.split("/", 1)
        stem = stem[:-4] if stem.endswith(".wav") else stem
        for kind in ("nav", "typing"):
            path = os.path.join(packs, kind, pack, stem + ".wav")
            if os.path.isfile(path):
                return path
        return None
    path = os.path.join(packs, "nav", nav_pack, value + ".wav")
    return path if os.path.isfile(path) else None


def show_status():
    status = core.arrow_status(core.load_config())
    if status["path"]:
        print("صوت الأسهم الحالي: %s" % os.path.basename(status["path"]))
        print("  الملف: %s" % status["path"])
    else:
        print("صوت الأسهم الحالي: auto، كل دور بياخد صوته")
    print("  الإعدادات: %s" % status["config"])


if not low:
    show_status()
    print("أصوات العناصر في حزمة %s: %s" % (nav_pack, ", ".join(nav_files(nav_pack))))
    print("ولو عايز صوت من حزمة تانية اكتب: حزمة/اسم، زي key1/type3")
    sys.exit(0)

if low == "auto":
    config["arrow_sound"] = "auto"
    try:
        os.remove(core.custom_arrow_path())
    except Exception:
        pass
    ok = core.save_config(config)
    print("اتطبق: auto، رجع كل دور بياخد صوته" if ok else "فشل الحفظ")
    show_status()
    print("الإضافة بتقرا الإعداد الجديد على طول. لو الصوت ما اتغيّرش: orca --replace")
    sys.exit(0 if ok else 1)

if low in ("folder", "folders"):
    folder = os.path.join(packs, "nav", nav_pack)
    try:
        names = set(f[:-4] for f in os.listdir(folder) if f.endswith(".wav"))
    except Exception:
        names = set()
    name = core.folder_item_sound(names)
    if not name:
        print("مفيش صوت مطابق لملفات المجلدات في حزمة %s" % nav_pack)
        print("أصوات العناصر في الحزمة: %s" % ", ".join(sorted(names)))
        sys.exit(1)
    config["arrow_sound"] = name
    ok = core.save_config(config)
    if not ok:
        print("فشل حفظ الإعدادات في %s" % core.config_path())
        sys.exit(1)
    check = core.arrow_status(core.load_config())
    if check.get("value") != name:
        print("اتحفظ بس القيمة اللي اتقرت مختلفة: %s" % check.get("value"))
        sys.exit(1)
    print("اتطبق: صوت ملفات المجلدات هو %s" % name)
    print("  الملف اللي هيشتغل: %s" % (check.get("path") or "مش موجود"))
    print("  وده اللي بيشتغل في سطح المكتب والمجلدات والقوايم والشجر والتابات،")
    print("  بسهم أو بتاب، على كل أدوار التنقل.")
    print("  الإعدادات: %s" % check.get("config"))
    print("ملف arrow.wav القديم لو موجود سايبه زي ما هو، ومش بيتقرا طول ما الإعداد اسم ملف.")
    print("الإضافة بتقرا الإعداد الجديد على طول، مش محتاج تعيد التشغيل.")
    sys.exit(0)

source = resolve(low)
if not source:
    print("مفيش ملف بالاسم ده: %s" % name)
    print("أصوات العناصر في حزمة %s: %s" % (nav_pack, ", ".join(nav_files(nav_pack))))
    sys.exit(1)

target = core.custom_arrow_path()
try:
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(source, target)
except Exception as error:
    print("فشل نسخ الملف: %s" % error)
    sys.exit(1)

config["arrow_sound"] = "custom"
ok = core.save_config(config)
if not ok:
    print("فشل حفظ الإعدادات في %s" % core.config_path())
    print("شوف: bash install.sh doctor")
    sys.exit(1)

# تأكيد بالقراءة من الملف نفسه، مش من الذاكرة
check = core.arrow_status(core.load_config())
if not check["path"] or not os.path.isfile(check["path"]):
    print("اتحفظ بس الملف مش موجود في مكان القراءة: %s" % check["path"])
    sys.exit(1)

print("اتطبق: %s" % os.path.basename(check["path"]))
print("  الملف اللي هيشتغل: %s" % check["path"])
print("  الإعدادات: %s" % check["config"])
print("الإضافة بتقرا الإعداد الجديد على طول، مش محتاج تعيد التشغيل.")
sys.exit(0)
PYEOF
        ;;

    quiet|loud)
        if [ -f "$TARGET/navsounds_core.py" ]; then
            SOURCE="$TARGET"
        else
            SOURCE="$HERE"
        fi
        LOG="${XDG_CACHE_HOME:-$HOME/.cache}/navsounds-orca/addon.log"
        mkdir -p "$(dirname "$LOG")" 2>/dev/null
        : > "$LOG" 2>/dev/null
        chmod 644 "$LOG" 2>/dev/null
        python3 - "$SOURCE" "$ACTION" <<'PYEOF'
import sys
sys.path.insert(0, sys.argv[1])
import navsounds_core as core
wanted = sys.argv[2] == "loud"
config = core.load_config()
config["verbose_log"] = wanted
ok = core.save_config(config)
if not ok:
    print("فشل: مش قادر أكتب الإعدادات")
    raise SystemExit(1)
print("السجل الكثيف: " + ("مفتوح" if wanted else "مقفول"))
print("الملف: " + core.config_path())
if wanted:
    print("بعد التشخيص رجّعه مقفول: bash install.sh quiet")
else:
    print("الأخطاء بس هي اللي بتتكتب. لو احتجت تشخيص: bash install.sh loud")
print("مش محتاج تعيد تشغيل أوركا.")
PYEOF
        ;;

    doctor)
        if [ -f "$TARGET/navsounds_doctor.py" ]; then
            python3 "$TARGET/navsounds_doctor.py" "${2:-}"
        else
            python3 "$HERE/navsounds_doctor.py" "${2:-}"
        fi
        ;;

    debug)
        LOG="${XDG_CACHE_HOME:-$HOME/.cache}/navsounds-orca/addon.log"
        CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/navsounds-orca/config.json"
        say "١) حالة الإعدادات"
        if [ -f "$CONFIG" ]; then
            python3 - "$CONFIG" <<'PYEOF'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as error:
    print("   مش قادر أقرا الإعدادات: %s" % error)
    raise SystemExit
keys = [("enabled", "المفتاح الكلي"), ("element_sounds", "أصوات العناصر"),
        ("arrow_nav_sounds", "أصوات الأسهم"), ("typing_sounds", "أصوات الكتابة"),
        ("nav_pack", "حزمة العناصر"), ("typing_pack", "حزمة الكتابة"),
        ("volume", "الصوت")]
for key, label in keys:
    print("   %s: %s" % (label, data.get(key, "مش محدد")))
PYEOF
        else
            say "   مفيش ملف إعدادات، يعني الافتراضي شغال."
        fi

        say ""
        say "٢) السجل"
        if [ -f "$LOG" ]; then
            say "   الملف: $LOG"
            say "   عدد سطور التركيز: $(grep -c 'تركيز:' "$LOG" 2>/dev/null | head -1)"
            say "   عدد سطور الأسهم: $(grep -c 'مؤشر:' "$LOG" 2>/dev/null | head -1)"
            say "   عدد سطور الكتابة: $(grep -c 'كتابة:' "$LOG" 2>/dev/null | head -1)"
            say "   عدد سطور الاختيار: $(grep -c 'اختيار:' "$LOG" 2>/dev/null | head -1)"
            say ""
            say "   سطور التحميل والاختصارات (من أول تشغيل):"
            say "   منها بنعرف مفتاح أوركا الفعلي وهل الاختصار اتسجل ولا لأ."
            grep -E 'تحميل:|اختصار:' "$LOG" | tail -20 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ١٠ حالات تركيز (التاب والتقييم):"
            say "   كل سطر: الدور، الحالات الخام اللي أتسبي رجّعها، الصوت، الملف، السبب."
            grep 'تركيز:' "$LOG" | tail -10 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ١٠ سطور صوت الأسهم (وضع مدير الملفات):"
            say "   كل سطر: الدور، الصوت اللي اتشغّل، ولو اتشال السبب."
            grep 'مدير ملفات:' "$LOG" | tail -10 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   سطر صوت الأسهم وقت التحميل:"
            grep 'صوت الأسهم =' "$LOG" | tail -3 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ١٠ ضغطات كتابة (الديليت والمسافة):"
            grep 'كتابة:' "$LOG" | tail -10 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ١٠ حركات بالأسهم:"
            grep 'مؤشر:' "$LOG" | tail -10 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ١٠ أحداث اختيار (مدير الملفات والقوايم):"
            grep 'اختيار:' "$LOG" | tail -10 | sed 's/^/     /' || say "     مفيش"
            say ""
            say "   آخر ٢٠ سطر من السجل زي ما هم:"
            tail -20 "$LOG" | sed 's/^/     /'
        else
            say "   مفيش سجل لسه في $LOG"
            say "   ده معناه إن الإضافة ماشتغلتش جوه أوركا من بعد آخر تشغيل."
            say "   شغل: orca --replace وبعدين دوس تاب وديليت وشوف السجل تاني."
        fi
        ;;

    restart)
        LOG="${XDG_CACHE_HOME:-$HOME/.cache}/navsounds-orca/addon.log"
        say "هعيد تشغيل أوركا عشان يحمّل الإضافة من الأول..."
        if pgrep -x orca >/dev/null 2>&1; then
            pkill -x orca 2>/dev/null
            sleep 3
        fi
        setsid nohup orca --replace </dev/null >/dev/null 2>&1 &
        sleep 8
        if ! pgrep -x orca >/dev/null 2>&1; then
            say "أوركا مارجعش، بحاول تاني..."
            setsid nohup orca </dev/null >/dev/null 2>&1 &
            sleep 6
        fi
        if pgrep -x orca >/dev/null 2>&1; then
            say "أوركا شغال."
        else
            say "تحذير: أوركا مش شغال. شغّله بنفسك: orca --replace"
        fi
        if [ -f "$LOG" ]; then
            say ""
            say "أول ٣ سطور في السجل:"
            head -3 "$LOG" | sed 's/^/  /'
            say ""
            say "آخر ٣ سطور في السجل:"
            tail -3 "$LOG" | sed 's/^/  /'
        else
            say "مفيش سجل لسه. الإضافة مش بتحمّل، شوف: bash install.sh doctor"
        fi
        ;;

    status)
        INSTALLED="$(addon_version "$TARGET")"
        say "الإضافة: ${INSTALLED:-مش متثبتة}"
        ORCA_VERSION="$(orca_version)"
        say "أوركا: ${ORCA_VERSION:-غير معروف} (المدعوم: $ORCA_MIN إلى $ORCA_MAX)"
        for f in $FILES; do
            [ -f "$TARGET/$f" ] && say "موجود: $f" || say "ناقص: $f"
        done
        [ -d "$TARGET/packs" ] && say "الأصوات: موجودة" || say "الأصوات: ناقصة"
        if [ -f "$CUST" ] && grep -qF "$BEGIN" "$CUST"; then
            say "الربط بأوركا: تمام"
        else
            say "الربط بأوركا: مش موجود"
        fi
        [ -f "$BIN/navsounds-settings" ] && say "أمر الإعدادات: موجود" || say "أمر الإعدادات: ناقص"
        [ -f "$BIN/navsounds-explorer" ] && say "أمر الاستكشاف: موجود" || say "أمر الاستكشاف: ناقص"
        if [ -f "$CONFIG_DIR/config.json" ]; then
            say "ملف الإعدادات: $CONFIG_DIR/config.json"
        else
            say "ملف الإعدادات: لسه مافيش"
        fi
        if [ -f "$CONFIG_DIR/config.json" ]; then
            python3 - "$CONFIG_DIR/config.json" <<'PYEOF'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    raise SystemExit
verbose = data.get("verbose_log", False)
print("السجل الكثيف: " + ("مفتوح" if verbose else "مقفول (الافتراضي)"))
PYEOF
        else
            say "السجل الكثيف: مقفول (الافتراضي)"
        fi
        say "للفحص الكامل: bash install.sh doctor"
        ;;

    *)
        usage
        exit 1
        ;;
esac

# بنخرج بحالة العملية نفسها: تثبيت اترفض لازم يبان فاشل للسكربت اللي شغّله.
exit $?
