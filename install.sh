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
FORCE=0

# المدى المدعوم. نفس الأرقام اللي في navsounds_compat.py.
ORCA_MIN=46
ORCA_MAX=51

say() { printf '%s\n' "$1"; }

parse_args() {
    ACTION="install"
    WANT_VERSION=""
    INSTALL_DEPS=0
    FORCE=0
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
            --force)
                FORCE=1
                shift
                ;;
            -*)
                say "Unknown option: $1"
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
    say "Usage: bash install.sh [install|remove|status|doctor|settings|samples|debug|quiet|loud|arrow]"
    say "With the missing packages: bash install.sh install --install-deps"
    say "A named release: bash install.sh install --version 1.0.0"
    say "Install again over the same version: bash install.sh install --force"
    say "One sound for every file-manager item: bash install.sh arrow folder"
    say "Back to the old behaviour: bash install.sh arrow auto"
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
    say "curl or wget is needed to download the release."
    return 1
}

# The version the "latest" release points at, read from the address the release
# page redirects to, so an install that is already up to date downloads nothing.
latest_version() {
    local page="$RELEASE_BASE/latest" seen=""
    case "$page" in
        http://*|https://*) ;;
        *) return 0 ;;
    esac
    if command -v curl >/dev/null 2>&1; then
        seen="$(curl -fsSL -o /dev/null -w '%{url_effective}' "$page" 2>/dev/null)" || return 0
    elif command -v wget >/dev/null 2>&1; then
        seen="$(wget -q --spider -S "$page" 2>&1 \
            | sed -n 's/^[[:space:]]*[Ll]ocation: //p' | tail -1 | tr -d '\r')" || return 0
    else
        return 0
    fi
    case "$seen" in
        */tag/v*) printf '%s' "${seen##*/tag/v}" ;;
        *) return 0 ;;
    esac
}

# بيتشغّل بس لما السكربت يبقى لوحده (سطر واحد من GitHub) أو لما يتطلب إصدار
# محدد. بينزّل الأرشيف وبصمته، يتحقق، يفك، وبعدين يسلّم لبرنامج التثبيت
# الحقيقي اللي جوه الأرشيف.
bootstrap() {
    if [ -n "$WANT_VERSION" ] && [ "$ACTION" != "install" ]; then
        say "--version is only accepted with install."
        exit 1
    fi
    if [ -n "${NAVSOUNDS_BOOTSTRAPPED:-}" ]; then
        say "The add-on files are not beside the script, and the archive was already downloaded."
        exit 1
    fi
    # Nothing is downloaded when the installed version is already the one this
    # script would install. --force says to go ahead anyway.
    if [ "$FORCE" -eq 0 ]; then
        installed="$(addon_version "$TARGET")"
        if [ -n "$installed" ]; then
            if [ -n "$WANT_VERSION" ]; then
                wanted="$WANT_VERSION"
            else
                wanted="$(latest_version)"
            fi
            if [ -n "$wanted" ] && [ "$installed" = "$wanted" ]; then
                say "already on $installed, nothing to do"
                exit 0
            fi
        fi
    fi
    if [ -n "$WANT_VERSION" ]; then
        base="$RELEASE_BASE/download/v$WANT_VERSION"
        label="release $WANT_VERSION"
    else
        base="$RELEASE_BASE/latest/download"
        label="latest release"
    fi
    say "Downloading the $label"
    if ! command -v tar >/dev/null 2>&1; then
        say "tar is needed to unpack the archive."
        exit 1
    fi
    tmp="$(mktemp -d)" || { say "Cannot make a temporary folder."; exit 1; }
    trap 'rm -rf "$tmp"' EXIT
    if ! download "$base/$ASSET_NAME.tar.gz" "$tmp/$ASSET_NAME.tar.gz"; then
        say "Could not download $base/$ASSET_NAME.tar.gz"
        say "If nothing is published yet, unpack a zip and run: bash install.sh"
        exit 1
    fi
    if download "$base/$ASSET_NAME.tar.gz.sha256" "$tmp/$ASSET_NAME.tar.gz.sha256"; then
        if ! (cd "$tmp" && sha256sum -c "$ASSET_NAME.tar.gz.sha256"); then
            say "The checksum does not match. Nothing is installed without it."
            exit 1
        fi
    else
        say "The release has no checksum file. Nothing is installed without it."
        exit 1
    fi
    if ! tar -xzf "$tmp/$ASSET_NAME.tar.gz" -C "$tmp"; then
        say "The archive is not readable."
        exit 1
    fi
    if [ ! -f "$tmp/$ASSET_NAME/install.sh" ]; then
        say "The archive has no $ASSET_NAME folder in it."
        exit 1
    fi
    say "Checksum verified."
    extra=""
    [ "$INSTALL_DEPS" -eq 1 ] && extra="--install-deps"
    [ "$FORCE" -eq 1 ] && extra="$extra --force"
    # shellcheck disable=SC2086
    NAVSOUNDS_BOOTSTRAPPED=1 bash "$tmp/$ASSET_NAME/install.sh" "$ACTION" $extra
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
import os
import sys

folder = sys.argv[1]
# Without this, a folder that holds no add-on still imports navsounds_core
# from the working directory and reports the version of whatever is there.
if not os.path.isfile(os.path.join(folder, "navsounds_core.py")):
    print("")
    raise SystemExit(0)
sys.path.insert(0, folder)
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

# A path with $HOME shortened to ~, for the one line each step prints.
short_path() {
    case "$1" in
        "$HOME"/*) printf '~%s' "${1#"$HOME"}" ;;
        *) printf '%s' "$1" ;;
    esac
}

install_block() {
    for f in $FILES; do
        if [ ! -f "$HERE/$f" ]; then
            say "A file the installer needs is missing: $f"
            return 1
        fi
    done
    if [ ! -d "$HERE/packs" ]; then
        say "The packs folder is missing. Unpack the archive again."
        return 1
    fi
    if ! command -v python3 >/dev/null 2>&1; then
        say "Python 3 is not installed: sudo apt install -y python3"
        return 1
    fi

    # The first line names the version being installed, so a script can read it.
    INSTALLING="$(addon_version "$HERE")"
    # An install from a folder or an unpacked archive has already done the work
    # by the time it gets here, so the same rule applies: same version, stop.
    if [ "$FORCE" -eq 0 ] && [ -n "$INSTALLING" ]; then
        INSTALLED_NOW="$(addon_version "$TARGET")"
        if [ -n "$INSTALLED_NOW" ] && [ "$INSTALLED_NOW" = "$INSTALLING" ]; then
            say "already on $INSTALLED_NOW, nothing to do"
            return 0
        fi
    fi
    say "Installing Navigation Sound Effects for Orca${INSTALLING:+ $INSTALLING}"
    if ! orca_binary; then
        say "Orca is not installed, and this add-on runs inside it: sudo apt install -y orca"
        return 1
    fi
    ORCA_VERSION="$(orca_version)"
    if [ -z "$ORCA_VERSION" ]; then
        say "Orca is installed, but its version could not be read"
    elif version_supported "$ORCA_VERSION"; then
        say "Orca $ORCA_VERSION (supported: $ORCA_MIN to $ORCA_MAX)"
    else
        say "Orca $ORCA_VERSION is outside the supported range ($ORCA_MIN to $ORCA_MAX); it runs with what it has"
    fi

    # The helper tools are checked silently: only a missing one is worth a line.
    MISSING=""
    command -v paplay >/dev/null 2>&1 || command -v pw-play >/dev/null 2>&1 \
        || command -v aplay >/dev/null 2>&1 || command -v play >/dev/null 2>&1 \
        || command -v ffplay >/dev/null 2>&1 || MISSING="$MISSING pulseaudio-utils"
    python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" \
        >/dev/null 2>&1 || MISSING="$MISSING python3-gi gir1.2-gtk-3.0"
    python3 -c "import gi; gi.require_version('Atspi','2.0'); from gi.repository import Atspi" \
        >/dev/null 2>&1 || MISSING="$MISSING python3-pyatspi gir1.2-atspi-2.0"
    if [ -n "$MISSING" ]; then
        if [ "$INSTALL_DEPS" -eq 1 ] && [ -t 0 ] && command -v sudo >/dev/null 2>&1; then
            say "Installing the missing packages:$MISSING"
            sudo apt-get install -y $MISSING \
                || say "That failed. Run it yourself: sudo apt install -y$MISSING"
        else
            say "Missing packages:$MISSING"
            say "Install them with: sudo apt install -y$MISSING"
        fi
    fi

    # The installed copy is replaced whole: copying over the old one leaves old
    # modules and a stale __pycache__ behind.
    rm -rf "$TARGET"
    mkdir -p "$TARGET"
    for f in $FILES; do
        cp "$HERE/$f" "$TARGET/$f" || { say "Cannot copy $f"; return 1; }
    done
    # The manifest is verified without deleting anything, then only the sounds
    # it lists are copied. Both stay quiet unless one of them fails.
    if ! python3 "$HERE/packs_check.py" verify "$HERE" >/dev/null 2>&1; then
        python3 "$HERE/packs_check.py" verify "$HERE" || true
        say "The sound files do not match packs.manifest."
        return 1
    fi
    mkdir -p "$TARGET/packs"
    if ! python3 "$HERE/packs_check.py" copy "$HERE" "$TARGET" >/dev/null 2>&1; then
        python3 "$HERE/packs_check.py" copy "$HERE" "$TARGET" || true
        say "The sound files could not be copied."
        return 1
    fi
    for extra in Navigation-Sound-Effects-ar.txt LICENSE-navsounds-GPLv2.txt packs.manifest README.md CHANGELOG.md; do
        [ -f "$HERE/$extra" ] && cp "$HERE/$extra" "$TARGET/$extra"
    done
    chmod +x "$TARGET/navsounds_settings.py" "$TARGET/navsounds_explorer.py" "$TARGET/navsounds_doctor.py" 2>/dev/null
    say "Files installed in $(short_path "$TARGET")"

    if [ -f "$CUST" ]; then
        BACKUP="$CUST.bak.$(date +%Y%m%d-%H%M%S)"
        cp "$CUST" "$BACKUP"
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
        say "Hooked into $(short_path "$CUST")"
    else
        if [ -n "${BACKUP:-}" ] && [ -f "${BACKUP:-}" ]; then
            cp "$BACKUP" "$CUST"
            say "orca-customizations.py would not compile, so it was put back as it was; the add-on will not load until that is fixed"
        else
            say "orca-customizations.py has an error. Run: bash install.sh doctor"
        fi
    fi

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
        printf '%s\n' 'Comment=Settings for Navigation Sound Effects for Orca'
        printf '%s\n' "Exec=$BIN/navsounds-settings"
        printf '%s\n' 'Terminal=false'
        printf '%s\n' 'Categories=Settings;Accessibility;'
    } > "$DESKTOP_FILE"

    # The full check runs here, but it only speaks up when it found something.
    if ! python3 "$TARGET/navsounds_doctor.py" >/dev/null 2>&1; then
        say "The check found a problem: bash install.sh doctor"
    fi

    say "Restart Orca to load it: orca --replace"
    say "Insert+Shift+M toggles the element sounds, Insert+Shift+S opens the settings."
    return 0
}

remove_block() {
    strip_block
    rm -rf "$TARGET"
    rm -f "$BIN/navsounds-settings" "$BIN/navsounds-explorer" "$DESKTOP_FILE"
    say "The add-on was removed from Orca."
    say "Your settings and imported packs are still in $(short_path "$CONFIG_DIR"); delete that folder to remove them too."
    say "Restart Orca: orca --replace"
}

parse_args "$@"

if [ -n "$WANT_VERSION" ] && [ "$ACTION" != "install" ]; then
    say "--version is only accepted with install."
    exit 1
fi

if [ "$FORCE" -eq 1 ] && [ "$ACTION" != "install" ]; then
    say "--force is only accepted with install."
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
            say "The sample player is missing. Unpack the archive again."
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
    print("Cannot load the add-on's files: %s" % error)
    print("Run this from inside the navsounds-orca folder: cd ~/Downloads/navsounds-orca")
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
        print("Arrow sound: %s" % os.path.basename(status["path"]))
        print("  File: %s" % status["path"])
    else:
        print("Arrow sound: auto, every role uses its own")
    print("  Settings: %s" % status["config"])


if not low:
    show_status()
    print("Element sounds in pack %s: %s" % (nav_pack, ", ".join(nav_files(nav_pack))))
    print("A sound from another pack is written pack/name, as in key1/type3")
    sys.exit(0)

if low == "auto":
    config["arrow_sound"] = "auto"
    try:
        os.remove(core.custom_arrow_path())
    except Exception:
        pass
    ok = core.save_config(config)
    print("Done: auto, every role uses its own sound again" if ok else "Could not save the settings")
    show_status()
    print("The add-on picks the new setting up at once. If the sound does not change: orca --replace")
    sys.exit(0 if ok else 1)

if low in ("folder", "folders"):
    folder = os.path.join(packs, "nav", nav_pack)
    try:
        names = set(f[:-4] for f in os.listdir(folder) if f.endswith(".wav"))
    except Exception:
        names = set()
    name = core.folder_item_sound(names)
    if not name:
        print("No sound in pack %s matches folder items" % nav_pack)
        print("Element sounds in the pack: %s" % ", ".join(sorted(names)))
        sys.exit(1)
    config["arrow_sound"] = name
    ok = core.save_config(config)
    if not ok:
        print("Could not save the settings in %s" % core.config_path())
        sys.exit(1)
    check = core.arrow_status(core.load_config())
    if check.get("value") != name:
        print("Saved, but the value read back is different: %s" % check.get("value"))
        sys.exit(1)
    print("Done: folder items now use %s" % name)
    print("  The file that will play: %s" % (check.get("path") or "missing"))
    print("  This covers the desktop, folders, menus, trees and tabs, by arrow or by Tab,")
    print("  on every navigation role.")
    print("  Settings: %s" % check.get("config"))
    print("An old arrow.wav is left where it is and is not read while a file name is set.")
    print("The add-on picks the new setting up at once; no restart needed.")
    sys.exit(0)

source = resolve(low)
if not source:
    print("No file by that name: %s" % name)
    print("Element sounds in pack %s: %s" % (nav_pack, ", ".join(nav_files(nav_pack))))
    sys.exit(1)

target = core.custom_arrow_path()
try:
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(source, target)
except Exception as error:
    print("Could not copy the file: %s" % error)
    sys.exit(1)

config["arrow_sound"] = "custom"
ok = core.save_config(config)
if not ok:
    print("Could not save the settings in %s" % core.config_path())
    print("See: bash install.sh doctor")
    sys.exit(1)

# تأكيد بالقراءة من الملف نفسه، مش من الذاكرة
check = core.arrow_status(core.load_config())
if not check["path"] or not os.path.isfile(check["path"]):
    print("Saved, but the file is not where the add-on reads it: %s" % check["path"])
    sys.exit(1)

print("Done: %s" % os.path.basename(check["path"]))
print("  The file that will play: %s" % check["path"])
print("  Settings: %s" % check["config"])
print("The add-on picks the new setting up at once; no restart needed.")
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
    print("Failed: cannot write the settings")
    raise SystemExit(1)
print("Verbose log: " + ("on" if wanted else "off"))
print("File: " + core.config_path())
if wanted:
    print("When you are done: bash install.sh quiet")
else:
    print("Only errors are written now. For a diagnosis: bash install.sh loud")
print("No restart needed.")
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
        say "1) Settings"
        if [ -f "$CONFIG" ]; then
            python3 - "$CONFIG" <<'PYEOF'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as error:
    print("   Cannot read the settings: %s" % error)
    raise SystemExit
keys = [("enabled", "Master switch"), ("element_sounds", "Element sounds"),
        ("arrow_nav_sounds", "Arrow sounds"), ("typing_sounds", "Typing sounds"),
        ("nav_pack", "Element pack"), ("typing_pack", "Typing pack"),
        ("volume", "Volume"), ("language", "Language")]
for key, label in keys:
    print("   %s: %s" % (label, data.get(key, "not set")))
PYEOF
        else
            say "   No settings file, so the defaults are in use."
        fi

        say ""
        say "2) Log"
        if [ -f "$LOG" ]; then
            say "   File: $LOG"
            say "   Focus lines: $(grep -c 'تركيز:' "$LOG" 2>/dev/null | head -1)"
            say "   Arrow lines: $(grep -c 'مؤشر:' "$LOG" 2>/dev/null | head -1)"
            say "   Typing lines: $(grep -c 'كتابة:' "$LOG" 2>/dev/null | head -1)"
            say "   Selection lines: $(grep -c 'اختيار:' "$LOG" 2>/dev/null | head -1)"
            say ""
            say "   Load and shortcut lines (from the first start):"
            say "   They show Orca's real modifier and whether the shortcut went in."
            grep -E 'تحميل:|اختصار:' "$LOG" | tail -20 | sed 's/^/     /' || say "     none"
            say ""
            say "   Last 10 focus events (Tab and the decision):"
            say "   Each line: the role, the raw states Atspi gave, the sound, the file, the reason."
            grep 'تركيز:' "$LOG" | tail -10 | sed 's/^/     /' || say "     none"
            say ""
            say "   Last 10 arrow-sound lines (file-manager mode):"
            say "   Each line: the role, the sound that played, and the reason when it was skipped."
            grep 'مدير ملفات:' "$LOG" | tail -10 | sed 's/^/     /' || say "     none"
            say ""
            say "   The arrow-sound line written at load:"
            grep 'صوت الأسهم =' "$LOG" | tail -3 | sed 's/^/     /' || say "     none"
            say ""
            say "   Last 10 typing presses (Delete and Space):"
            grep 'كتابة:' "$LOG" | tail -10 | sed 's/^/     /' || say "     none"
            say ""
            say "   Last 10 arrow movements:"
            grep 'مؤشر:' "$LOG" | tail -10 | sed 's/^/     /' || say "     none"
            say ""
            say "   Last 10 selection events (file manager and menus):"
            grep 'اختيار:' "$LOG" | tail -10 | sed 's/^/     /' || say "     none"
            say ""
            say "   The last 20 log lines as they are:"
            tail -20 "$LOG" | sed 's/^/     /'
        else
            say "   No log yet in $LOG"
            say "   That means the add-on has not run inside Orca since the last start."
            say "   Run: orca --replace, then press Tab and Delete and look again."
        fi
        ;;

    restart)
        LOG="${XDG_CACHE_HOME:-$HOME/.cache}/navsounds-orca/addon.log"
        say "Restarting Orca so it loads the add-on from the start..."
        if pgrep -x orca >/dev/null 2>&1; then
            pkill -x orca 2>/dev/null
            sleep 3
        fi
        setsid nohup orca --replace </dev/null >/dev/null 2>&1 &
        sleep 8
        if ! pgrep -x orca >/dev/null 2>&1; then
            say "Orca did not come back, trying once more..."
            setsid nohup orca </dev/null >/dev/null 2>&1 &
            sleep 6
        fi
        if pgrep -x orca >/dev/null 2>&1; then
            say "Orca is running."
        else
            say "Orca is not running. Start it yourself: orca --replace"
        fi
        if [ -f "$LOG" ]; then
            say ""
            say "First 3 log lines:"
            head -3 "$LOG" | sed 's/^/  /'
            say ""
            say "Last 3 log lines:"
            tail -3 "$LOG" | sed 's/^/  /'
        else
            say "No log yet, so the add-on is not loading. See: bash install.sh doctor"
        fi
        ;;

    status)
        INSTALLED="$(addon_version "$TARGET")"
        say "Add-on: ${INSTALLED:-not installed}"
        ORCA_VERSION="$(orca_version)"
        say "Orca: ${ORCA_VERSION:-unknown} (supported: $ORCA_MIN to $ORCA_MAX)"
        for f in $FILES; do
            [ -f "$TARGET/$f" ] && say "  ok: $f" || say "  missing: $f"
        done
        [ -d "$TARGET/packs" ] && say "Sounds: present" || say "Sounds: missing"
        if [ -f "$CUST" ] && grep -qF "$BEGIN" "$CUST"; then
            say "Hook in orca-customizations.py: in place"
        else
            say "Hook in orca-customizations.py: missing"
        fi
        [ -f "$BIN/navsounds-settings" ] && say "Settings command: present" || say "Settings command: missing"
        [ -f "$BIN/navsounds-explorer" ] && say "Explorer command: present" || say "Explorer command: missing"
        if [ -f "$CONFIG_DIR/config.json" ]; then
            say "Settings file: $CONFIG_DIR/config.json"
        else
            say "Settings file: none yet"
        fi
        if [ -f "$CONFIG_DIR/config.json" ]; then
            python3 - "$CONFIG_DIR/config.json" <<'PYEOF'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    raise SystemExit
verbose = data.get("verbose_log", False)
print("Verbose log: " + ("on" if verbose else "off (the default)"))
PYEOF
        else
            say "Verbose log: off (the default)"
        fi
        say "For the full check: bash install.sh doctor"
        ;;

    *)
        usage
        exit 1
        ;;
esac

# بنخرج بحالة العملية نفسها: تثبيت اترفض لازم يبان فاشل للسكربت اللي شغّله.
exit $?
