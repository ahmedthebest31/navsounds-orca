#!/usr/bin/env bash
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

# Runs the installer end to end without touching the real system: a throwaway
# HOME, a fake `orca` on PATH and a fake orca_platform for the version. It
# proves what an installer can be proved to do on a machine with no Orca:
# that it copies the right files, that it edits orca-customizations.py and can
# undo that edit, that it never changes the folder it was run from, that it
# refuses without Orca, and that the one-line install downloads, verifies and
# installs from a release, and refuses a tampered archive or a missing
# checksum.
#
# What it cannot prove is how the add-on behaves inside a real Orca. Nothing
# here replaces a desktop.
#
#   bash scripts/smoke_install.sh              build the assets from this tree
#   bash scripts/smoke_install.sh --assets DIR use three prebuilt assets

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ASSETS_DIR=""
while [ $# -gt 0 ]; do
    case "$1" in
        --assets)
            [ $# -ge 2 ] || { echo "--assets needs a folder" >&2; exit 2; }
            ASSETS_DIR="$2"
            shift 2
            ;;
        *)
            echo "unknown option: $1" >&2
            exit 2
            ;;
    esac
done

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

step() { printf '\n== %s\n' "$*"; }
fail() { printf '\nFAIL: %s\n' "$*" >&2; exit 1; }

VERSION="$(python3 - "$ROOT" <<'PY'
import ast
import sys

tree = ast.parse(open(sys.argv[1] + "/navsounds_core.py", encoding="utf-8").read())
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "VERSION":
        print(ast.literal_eval(node.value))
PY
)"
[ -n "$VERSION" ] || fail "could not read the version from navsounds_core.py"

FILES="$(sed -n 's/^FILES="\(.*\)"$/\1/p' "$ROOT/install.sh")"
[ -n "$FILES" ] || fail "could not read FILES from install.sh"

# --------------------------------------------------------------------------
# A throwaway machine: its own HOME, a fake orca, a fake orca_platform.
# --------------------------------------------------------------------------
new_home() {
    local home="$1"
    mkdir -p "$home/bin" "$home/pylib/orca" "$home/.local/share" "$home/.config" "$home/.cache"
    printf '#!/bin/sh\nexit 0\n' >"$home/bin/orca"
    chmod +x "$home/bin/orca"
    printf 'version = "47.0"\nrevision = ""\n' >"$home/pylib/orca/orca_platform.py"
    : >"$home/pylib/orca/__init__.py"
}

as_home() {
    # as_home HOME [PATH...] -- command...
    local home="$1"
    shift
    HOME="$home" \
        PATH="$home/bin:/usr/bin:/bin" \
        PYTHONPATH="$home/pylib" \
        XDG_DATA_HOME="$home/.local/share" \
        XDG_CONFIG_HOME="$home/.config" \
        XDG_CACHE_HOME="$home/.cache" \
        "$@"
}

tree_hash() {
    (cd "$1" && find . -type f \
        ! -path './.git/*' \
        ! -path '*/__pycache__/*' \
        ! -path './dist/*' \
        -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
}

# --------------------------------------------------------------------------
# The three release assets, either built here or taken from --assets.
# --------------------------------------------------------------------------
build_assets() {
    local out="$1"
    mkdir -p "$out"
    if [ -n "$ASSETS_DIR" ]; then
        cp "$ASSETS_DIR/navsounds-orca-install.sh" "$out/"
        cp "$ASSETS_DIR/navsounds-orca.tar.gz" "$out/"
        cp "$ASSETS_DIR/navsounds-orca.tar.gz.sha256" "$out/"
        return 0
    fi
    cp "$ROOT/install.sh" "$out/navsounds-orca-install.sh"
    rm -rf "$WORK/build"
    mkdir -p "$WORK/build/navsounds-orca"
    (cd "$ROOT" && tar cf - --exclude=.git --exclude=__pycache__ --exclude=dist .) \
        | (cd "$WORK/build/navsounds-orca" && tar xf -)
    tar czf "$out/navsounds-orca.tar.gz" -C "$WORK/build" navsounds-orca
    (cd "$out" && sha256sum navsounds-orca.tar.gz >navsounds-orca.tar.gz.sha256)
}

step "building the release assets (version $VERSION)"
build_assets "$WORK/assets"
for asset in navsounds-orca-install.sh navsounds-orca.tar.gz navsounds-orca.tar.gz.sha256; do
    [ -s "$WORK/assets/$asset" ] || fail "asset $asset was not built"
done
(cd "$WORK/assets" && sha256sum -c --quiet navsounds-orca.tar.gz.sha256) \
    || fail "the built checksum does not match the built tarball"

mirror="$WORK/mirror"
mkdir -p "$mirror/download/v$VERSION" "$mirror/latest/download"
cp "$WORK/assets/"navsounds-orca-install.sh "$mirror/download/v$VERSION/"
cp "$WORK/assets/"navsounds-orca.tar.gz "$mirror/download/v$VERSION/"
cp "$WORK/assets/"navsounds-orca.tar.gz.sha256 "$mirror/download/v$VERSION/"
cp -a "$mirror/download/v$VERSION/." "$mirror/latest/download/"

source_before="$(tree_hash "$ROOT")"

# --------------------------------------------------------------------------
# 1. Install from the folder.
# --------------------------------------------------------------------------
step "install from the source folder"
home="$WORK/home-install"
new_home "$home"
as_home "$home" bash "$ROOT/install.sh" >"$WORK/install.log" 2>&1 \
    || { cat "$WORK/install.log"; fail "install.sh failed"; }
grep -q "Installing Navigation Sound Effects for Orca $VERSION" "$WORK/install.log" \
    || { cat "$WORK/install.log"; fail "the installer did not report version $VERSION"; }
grep -q "Orca 47.0 (supported: 46 to 51)" "$WORK/install.log" \
    || { cat "$WORK/install.log"; fail "the installer did not read the Orca version"; }
grep -q "(supported: 46 to 51)" "$WORK/install.log" \
    || fail "the installer did not print the supported range"

target="$home/.local/share/orca/navsounds-orca"
for name in $FILES; do
    [ -f "$target/$name" ] || fail "the installed add-on is missing $name"
done
[ -d "$target/packs/nav" ] || fail "the installed add-on has no navigation sounds"
[ -d "$target/packs/typing" ] || fail "the installed add-on has no typing sounds"
[ -x "$home/.local/bin/navsounds-settings" ] || fail "navsounds-settings was not created"
[ -x "$home/.local/bin/navsounds-explorer" ] || fail "navsounds-explorer was not created"
customizations="$home/.local/share/orca/orca-customizations.py"
[ -f "$customizations" ] || fail "orca-customizations.py was not written"
grep -q '>>> navsounds-orca >>>' "$customizations" || fail "the hook block is missing"

# A line of the user's own, to prove the installer keeps it.
printf '# my own line\n' >>"$customizations"
mkdir -p "$home/.config/navsounds-orca"
echo keep >"$home/.config/navsounds-orca/settings.json"

# --------------------------------------------------------------------------
# 2. Install again over the same version: one line, and nothing touched.
# --------------------------------------------------------------------------
step "install again without --force"
before="$(find "$target" -type f -printf '%p %T@\n' | sort | md5sum)"
as_home "$home" bash "$ROOT/install.sh" >"$WORK/install-quiet.log" 2>&1 \
    || { cat "$WORK/install-quiet.log"; fail "the second install failed"; }
grep -qx "already on $VERSION, nothing to do" "$WORK/install-quiet.log" \
    || { cat "$WORK/install-quiet.log"; fail "the second install did not say there was nothing to do"; }
lines="$(wc -l <"$WORK/install-quiet.log")"
[ "$lines" = "1" ] \
    || { cat "$WORK/install-quiet.log"; fail "the second install printed $lines lines, not one"; }
after="$(find "$target" -type f -printf '%p %T@\n' | sort | md5sum)"
[ "$before" = "$after" ] || fail "the second install touched the installed files"

# --------------------------------------------------------------------------
# 3. Reinstall with --force: one block, the user's line kept.
# --------------------------------------------------------------------------
step "install again with --force"
as_home "$home" bash "$ROOT/install.sh" install --force >"$WORK/install2.log" 2>&1 \
    || { cat "$WORK/install2.log"; fail "the forced second install failed"; }
blocks="$(grep -c '>>> navsounds-orca >>>' "$customizations" || true)"
[ "$blocks" = "1" ] || fail "expected one hook block after a reinstall, found $blocks"
grep -q '# my own line' "$customizations" || fail "the reinstall dropped the user's own line"

# --------------------------------------------------------------------------
# 3. Status.
# --------------------------------------------------------------------------
step "status"
as_home "$home" bash "$ROOT/install.sh" status >"$WORK/status.log" 2>&1 \
    || { cat "$WORK/status.log"; fail "status failed"; }
grep -q "Add-on: $VERSION" "$WORK/status.log" \
    || { cat "$WORK/status.log"; fail "status did not report the installed version"; }
if grep -q "missing:" "$WORK/status.log"; then
    cat "$WORK/status.log"
    fail "status reports a missing file"
fi

# --------------------------------------------------------------------------
# 4. Remove: the hook and the files go, the settings stay.
# --------------------------------------------------------------------------
step "remove"
as_home "$home" bash "$ROOT/install.sh" remove >"$WORK/remove.log" 2>&1 \
    || { cat "$WORK/remove.log"; fail "remove failed"; }
[ -d "$target" ] && fail "the add-on folder is still there after remove"
if [ -f "$customizations" ] && grep -q 'navsounds-orca' "$customizations"; then
    fail "the hook block is still in orca-customizations.py"
fi
[ -f "$home/.config/navsounds-orca/settings.json" ] || fail "remove deleted the user's settings"

# --------------------------------------------------------------------------
# 5. Refuses when Orca is not installed.
# --------------------------------------------------------------------------
step "refuses without Orca"
if command -v orca >/dev/null 2>&1; then
    echo "   skipped: this machine has a real orca on PATH"
else
    home="$WORK/home-noorca"
    new_home "$home"
    if HOME="$home" PATH="/usr/bin:/bin" PYTHONPATH="$home/pylib" \
        XDG_DATA_HOME="$home/.local/share" XDG_CONFIG_HOME="$home/.config" \
        XDG_CACHE_HOME="$home/.cache" \
        bash "$ROOT/install.sh" >"$WORK/noorca.log" 2>&1; then
        cat "$WORK/noorca.log"
        fail "the installer installed without Orca"
    fi
    grep -q "Orca is not installed" "$WORK/noorca.log" \
        || { cat "$WORK/noorca.log"; fail "the refusal did not say Orca is missing"; }
fi

# --------------------------------------------------------------------------
# 6. The one-line install: latest, pinned, tampered, missing checksum.
# --------------------------------------------------------------------------
step "one-line install, latest release"
home="$WORK/home-latest"
new_home "$home"
mkdir -p "$WORK/only-script"
cp "$mirror/latest/download/navsounds-orca-install.sh" "$WORK/only-script/"
as_home "$home" env NAVSOUNDS_RELEASE_BASE="file://$mirror" \
    bash "$WORK/only-script/navsounds-orca-install.sh" >"$WORK/latest.log" 2>&1 \
    || { cat "$WORK/latest.log"; fail "the one-line install failed"; }
[ -f "$home/.local/share/orca/navsounds-orca/navsounds_orca.py" ] \
    || fail "the one-line install did not install the add-on"
grep -q "Installing Navigation Sound Effects for Orca $VERSION" "$WORK/latest.log" \
    || { cat "$WORK/latest.log"; fail "the one-line install did not install version $VERSION"; }

step "one-line install, pinned version"
home="$WORK/home-pinned"
new_home "$home"
as_home "$home" env NAVSOUNDS_RELEASE_BASE="file://$mirror" \
    bash "$WORK/only-script/navsounds-orca-install.sh" install --version "$VERSION" \
    >"$WORK/pinned.log" 2>&1 \
    || { cat "$WORK/pinned.log"; fail "the pinned install failed"; }
grep -q "Downloading the release $VERSION" "$WORK/pinned.log" \
    || { cat "$WORK/pinned.log"; fail "the pinned install did not ask for version $VERSION"; }

step "one-line install, --install-deps is passed through"
home="$WORK/home-deps"
new_home "$home"
as_home "$home" env NAVSOUNDS_RELEASE_BASE="file://$mirror" \
    bash "$WORK/only-script/navsounds-orca-install.sh" install --install-deps \
    >"$WORK/deps.log" 2>&1 \
    || { cat "$WORK/deps.log"; fail "the install with --install-deps failed"; }
[ -f "$home/.local/share/orca/navsounds-orca/navsounds_orca.py" ] \
    || fail "the install with --install-deps did not install the add-on"

step "one-line install, tampered archive"
cp -a "$mirror" "$WORK/mirror-bad"
# both paths, so the tampering is seen whichever release the script asks for
printf 'x' >>"$WORK/mirror-bad/download/v$VERSION/navsounds-orca.tar.gz"
printf 'x' >>"$WORK/mirror-bad/latest/download/navsounds-orca.tar.gz"
home="$WORK/home-tampered"
new_home "$home"
if as_home "$home" env NAVSOUNDS_RELEASE_BASE="file://$WORK/mirror-bad" \
    bash "$WORK/only-script/navsounds-orca-install.sh" >"$WORK/tampered.log" 2>&1; then
    cat "$WORK/tampered.log"
    fail "the installer accepted an archive whose checksum does not match"
fi
grep -q "The checksum does not match" "$WORK/tampered.log" \
    || { cat "$WORK/tampered.log"; fail "the tampered archive was not refused with the checksum message"; }
[ -d "$home/.local/share/orca/navsounds-orca" ] \
    && fail "the tampered archive was installed anyway"

step "one-line install, no checksum published"
cp -a "$mirror" "$WORK/mirror-nosum"
rm -f "$WORK/mirror-nosum/download/v$VERSION/navsounds-orca.tar.gz.sha256"
rm -f "$WORK/mirror-nosum/latest/download/navsounds-orca.tar.gz.sha256"
home="$WORK/home-nosum"
new_home "$home"
if as_home "$home" env NAVSOUNDS_RELEASE_BASE="file://$WORK/mirror-nosum" \
    bash "$WORK/only-script/navsounds-orca-install.sh" >"$WORK/nosum.log" 2>&1; then
    cat "$WORK/nosum.log"
    fail "the installer installed without a published checksum"
fi
grep -q "The release has no checksum file" "$WORK/nosum.log" \
    || { cat "$WORK/nosum.log"; fail "the missing checksum was not named as the reason"; }

# --------------------------------------------------------------------------
# 7. None of that changed the folder it ran from.
# --------------------------------------------------------------------------
step "the source folder is unchanged"
source_after="$(tree_hash "$ROOT")"
[ "$source_before" = "$source_after" ] \
    || fail "running the installer changed the source folder"

printf '\nsmoke: every installer check passed\n'
