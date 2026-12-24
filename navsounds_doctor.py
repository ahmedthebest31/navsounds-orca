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

"""The add-on's own check. It says, in English, what is missing."""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import navsounds_core as core  # noqa: E402

BEGIN = "# >>> navsounds-orca >>>"
END = "# <<< navsounds-orca <<<"


def data_orca_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "orca")


def customizations_path():
    return os.path.join(data_orca_dir(), "orca-customizations.py")


class Report(object):
    def __init__(self):
        self.problems = []
        self.lines = []

    def ok(self, text):
        self.lines.append("ok: " + text)

    def bad(self, text):
        self.lines.append("problem: " + text)
        self.problems.append(text)

    def note(self, text):
        self.lines.append("note: " + text)


def check_python(report):
    if sys.version_info >= (3, 8):
        report.ok("Python %d.%d" % sys.version_info[:2])
    else:
        report.bad("Python %d.%d is too old. Orca 46 needs Python 3.8 or newer."
                   % sys.version_info[:2])


def check_orca(report):
    """Reports which Orca is running here and whether it is supported."""
    try:
        import navsounds_compat as compat
    except Exception:
        compat = None
    version = ""
    try:
        from orca import orca_platform

        version = str(getattr(orca_platform, "version", "") or "")
    except Exception:
        version = ""
    if not version:
        report.bad("Cannot read Orca's version. Is Orca installed?")
        return
    if compat is None:
        report.ok("Orca %s" % version)
        return
    if compat.is_supported(version):
        report.ok("Orca %s (supported: %s)" % (version, compat.supported_version_text()))
    else:
        report.bad("Orca %s is outside the supported range (%s). The add-on runs with what it has."
                   % (version, compat.supported_version_text()))


def check_gtk(report):
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk  # noqa: F401

        report.ok("GTK 3 is present, so the settings window can open")
    except Exception:
        report.bad("GTK 3 is missing. Install it: sudo apt install -y python3-gi gir1.2-gtk-3.0")
    try:
        import gi

        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi  # noqa: F401

        report.ok("Atspi is present")
    except Exception:
        report.bad("Atspi is missing. Install it: sudo apt install -y python3-pyatspi "
                   "gir1.2-atspi-2.0 (Orca itself needs it).")


def check_player(report):
    player = core.find_player()
    if player:
        report.ok("Audio player: %s" % player)
    else:
        report.bad("No audio player. Install one: "
                   "sudo apt install -y pulseaudio-utils (paplay), "
                   "alsa-utils (aplay) or ffmpeg (ffplay).")


def check_packs(report):
    for kind, label in (("nav", "element sounds"), ("typing", "typing sounds")):
        packs = core.list_packs(kind)
        if not packs:
            report.bad("No %s packs. Install the add-on again." % label)
            continue
        for pack in packs:
            sounds = core.sound_files(pack["path"])
            if not sounds:
                report.bad("Pack %s (%s) has no sounds." % (pack["name"], label))
        report.ok("%s: %d packs" % (label, len(packs)))
    sounds = core.sound_files(core.resolve_pack_dir("nav", core.default_pack("nav")))
    for needed in ("button", "link", "heading", "editabletext"):
        if needed not in sounds:
            report.bad("The sound %s is missing from the default pack." % needed)
    check_manifest(report)


def check_manifest(report):
    """أي ملف صوت مش في القايمة الرسمية معناه ملف قديم من نسخة سابقة."""
    try:
        import packs_check
    except Exception:
        return
    root = os.path.dirname(os.path.abspath(__file__))
    extra, missing, wrong = packs_check.verify(root)
    if extra:
        report.bad("%d sound files are not in the manifest (left over from an older install):" % len(extra))
        for rel in extra[:10]:
            report.note("   %s" % rel)
        if len(extra) > 10:
            report.note("   and %d more" % (len(extra) - 10))
        report.note("   Fix: install again: bash install.sh install (it replaces the add-on"
                    " folder and never deletes a file of yours).")
    if missing:
        report.bad("%d sound files from the manifest are missing." % len(missing))
        for rel in missing[:10]:
            report.note("   %s" % rel)
    if wrong:
        report.bad("%d sound files do not match their checksum." % len(wrong))
        for rel in wrong[:10]:
            report.note("   %s" % rel)
    try:
        tagged = packs_check.tagged(root)
    except Exception:
        tagged = []
    if tagged:
        report.bad("%d sound files still carry metadata." % len(tagged))
        for rel, names in tagged[:10]:
            report.note("   %s (%s)" % (rel, ", ".join(names)))
    if not (extra or missing or wrong or tagged):
        report.ok("The sounds match the manifest (%d files) and carry no metadata."
                  % len(packs_check.read_manifest(root)))


def check_config(report):
    path = core.config_path()
    if not os.path.exists(path):
        report.note("No settings file yet. One is written the first time you save from the window.")
        return
    try:
        with open(path, "r", encoding="utf-8") as handle:
            json.load(handle)
        report.ok("The settings file is readable: %s" % path)
    except Exception as error:
        report.bad("The settings file has a problem (%s). Delete it and open the settings again: %s"
                   % (error, path))


def check_orca_hook(report):
    path = customizations_path()
    if not os.path.exists(path):
        report.bad("orca-customizations.py is missing: %s. Run: bash install.sh" % path)
        return
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except Exception as error:
        report.bad("Cannot read orca-customizations.py: %s" % error)
        return
    if BEGIN in text and END in text:
        report.ok("The add-on is hooked into Orca in %s" % path)
    else:
        report.bad("The add-on is not hooked into Orca. Run: bash install.sh")
    result = subprocess.run([sys.executable, "-m", "py_compile", path],
                            capture_output=True)
    if result.returncode == 0:
        report.ok("orca-customizations.py compiles without errors")
    else:
        report.bad("orca-customizations.py has a syntax error. Try: bash install.sh")


def check_orca_running(report):
    try:
        result = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "orca"],
                                capture_output=True)
        running = result.returncode == 0
    except Exception:
        running = False
    if running:
        report.ok("Orca is running now")
    else:
        report.note("Orca is not running now. Start it, then: orca --replace")


def check_session(report):
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if session == "wayland":
        report.note("The session is Wayland. Element and typing sounds work; mouse "
                    "hover sounds need an X11 session.")
    elif session:
        report.ok("Session type: %s" % session)


def check_sound(report, play=False):
    pack = core.resolve_pack_dir("nav", core.default_pack("nav"))
    sounds = core.sound_files(pack)
    path = sounds.get("button") or (sorted(sounds.values())[0] if sounds else "")
    if not path:
        return
    player = core.find_player()
    if not player:
        return
    command = core.build_command(player, core.canonical_wav(path, 50))
    if not command:
        report.bad("Cannot build the audio player command.")
        return
    report.ok("Player command: %s" % " ".join(command))
    if play:
        try:
            subprocess.Popen(command, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            report.note("Played a test sound. If you did not hear it, the problem is the audio output.")
        except Exception as error:
            report.bad("The test sound failed: %s" % error)


def main(argv):
    report = Report()
    check_python(report)
    check_orca(report)
    check_gtk(report)
    check_player(report)
    check_packs(report)
    check_config(report)
    check_orca_hook(report)
    check_orca_running(report)
    check_session(report)
    check_sound(report, play="--sound" in argv)

    print("Navigation Sound Effects for Orca, version %s" % core.VERSION)
    print("=" * 40)
    for line in report.lines:
        print(line)
    print("=" * 40)
    if report.problems:
        print("%d problem(s) to fix." % len(report.problems))
        return 1
    print("No problems.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
