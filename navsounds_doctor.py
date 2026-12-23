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

"""فحص إضافة أصوات التنقل. بيقول إيه اللي ناقص بالعربي."""

import json
import os
import shutil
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
        self.lines.append("تمام: " + text)

    def bad(self, text):
        self.lines.append("مشكلة: " + text)
        self.problems.append(text)

    def note(self, text):
        self.lines.append("ملاحظة: " + text)


def check_python(report):
    if sys.version_info >= (3, 8):
        report.ok("بايثون %d.%d" % sys.version_info[:2])
    else:
        report.bad("بايثون قديم (%d.%d). أوركا 46 محتاج بايثون 3.8 أو أحدث."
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
        report.bad("مش قادر أقرا نسخة أوركا. أوركا متثبت؟")
        return
    if compat is None:
        report.ok("أوركا %s" % version)
        return
    if compat.is_supported(version):
        report.ok("أوركا %s (المدعوم: %s)" % (version, compat.supported_version_text()))
    else:
        report.bad("أوركا %s خارج المدى المدعوم (%s). الإضافة هتشتغل باللي متاح."
                   % (version, compat.supported_version_text()))


def check_gtk(report):
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk  # noqa: F401

        report.ok("مكتبة GTK 3 موجودة (نافذة الإعدادات بتشتغل)")
    except Exception:
        report.bad("مكتبة GTK 3 مش موجودة. ثبّتها: sudo apt install -y python3-gi gir1.2-gtk-3.0")
    try:
        import gi

        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi  # noqa: F401

        report.ok("مكتبة Atspi موجودة")
    except Exception:
        report.bad("مكتبة Atspi مش موجودة. ثبّتها: sudo apt install -y python3-pyatspi "
                   "gir1.2-atspi-2.0 (أوركا نفسه محتاجها).")


def check_player(report):
    player = core.find_player()
    if player:
        report.ok("برنامج تشغيل الصوت: %s" % player)
    else:
        report.bad("مفيش برنامج لتشغيل الصوت. ثبّت واحد: "
                   "sudo apt install -y pulseaudio-utils (paplay) "
                   "أو alsa-utils (aplay) أو ffmpeg (ffplay).")


def check_packs(report):
    for kind, label in (("nav", "أصوات العناصر"), ("typing", "أصوات الكتابة")):
        packs = core.list_packs(kind)
        if not packs:
            report.bad("مفيش حزم %s. أعد تثبيت الإضافة." % label)
            continue
        for pack in packs:
            sounds = core.sound_files(pack["path"])
            if not sounds:
                report.bad("حزمة %s (%s) مافيهاش أصوات." % (pack["name"], label))
        report.ok("%s: %d حزمة" % (label, len(packs)))
    sounds = core.sound_files(core.resolve_pack_dir("nav", core.default_pack("nav")))
    for needed in ("button", "link", "heading", "editabletext"):
        if needed not in sounds:
            report.bad("صوت %s ناقص من الحزمة الأساسية." % needed)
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
        report.bad("فيه %d ملف صوت مش في القايمة الرسمية (ملفات قديمة):" % len(extra))
        for rel in extra[:10]:
            report.note("   %s" % rel)
        if len(extra) > 10:
            report.note("   وفيه %d كمان" % (len(extra) - 10))
        report.note("   الحل: أعد التثبيت: bash install.sh install (بيستبدل مجلد الإضافة،"
                    " ومابيمسحش أي ملف من عندك).")
    if missing:
        report.bad("فيه %d ملف صوت رسمي ناقص." % len(missing))
        for rel in missing[:10]:
            report.note("   %s" % rel)
    if wrong:
        report.bad("فيه %d ملف بصمتهم مختلفة عن الأصل." % len(wrong))
        for rel in wrong[:10]:
            report.note("   %s" % rel)
    try:
        tagged = packs_check.tagged(root)
    except Exception:
        tagged = []
    if tagged:
        report.bad("فيه %d ملف صوت فيه ميتاداتا." % len(tagged))
        for rel, names in tagged[:10]:
            report.note("   %s (%s)" % (rel, ", ".join(names)))
    if not (extra or missing or wrong or tagged):
        report.ok("ملفات الأصوات مطابقة للقايمة الرسمية (%d ملف)، ومن غير ميتاداتا."
                  % len(packs_check.read_manifest(root)))


def check_config(report):
    path = core.config_path()
    if not os.path.exists(path):
        report.note("ملف الإعدادات لسه مافيش. هيتعمل أول ما تحفظ من النافذة.")
        return
    try:
        with open(path, "r", encoding="utf-8") as handle:
            json.load(handle)
        report.ok("ملف الإعدادات سليم: %s" % path)
    except Exception as error:
        report.bad("ملف الإعدادات فيه مشكلة (%s). امسحه وافتح الإعدادات من جديد: %s"
                   % (error, path))


def check_orca_hook(report):
    path = customizations_path()
    if not os.path.exists(path):
        report.bad("ملف تخصيص أوركا مش موجود: %s. شغّل: bash install.sh" % path)
        return
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except Exception as error:
        report.bad("مش قادر أقرا ملف تخصيص أوركا: %s" % error)
        return
    if BEGIN in text and END in text:
        report.ok("الإضافة مربوطة بأوركا في %s" % path)
    else:
        report.bad("الإضافة مش مربوطة بأوركا. شغّل: bash install.sh")
    result = subprocess.run([sys.executable, "-m", "py_compile", path],
                            capture_output=True)
    if result.returncode == 0:
        report.ok("ملف تخصيص أوركا بيتصرّف من غير أخطاء")
    else:
        report.bad("ملف تخصيص أوركا فيه خطأ في الصياغة. جرّب: bash install.sh")


def check_orca_running(report):
    try:
        result = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "orca"],
                                capture_output=True)
        running = result.returncode == 0
    except Exception:
        running = False
    if running:
        report.ok("أوركا شغال دلوقتي")
    else:
        report.note("أوركا مش شغال دلوقتي. شغّله وبعدين: orca --replace")


def check_session(report):
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if session == "wayland":
        report.note("الجلسة Wayland. أصوات العناصر والكتابة بتشتغل، لكن صوت مرور "
                    "الماوس محتاج جلسة X11.")
    elif session:
        report.ok("نوع الجلسة: %s" % session)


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
        report.bad("مش قادر أجهّز أمر تشغيل الصوت.")
        return
    report.ok("أمر التشغيل جاهز: %s" % " ".join(command))
    if play:
        try:
            subprocess.Popen(command, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            report.note("شغّلت صوت تجربة. لو ماسمعتوش، المشكلة في مخرج الصوت.")
        except Exception as error:
            report.bad("تشغيل صوت التجربة فشل: %s" % error)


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

    print("فحص إضافة Navigation Sound Effects لأوركا، الإصدار %s" % core.VERSION)
    print("=" * 40)
    for line in report.lines:
        print(line)
    print("=" * 40)
    if report.problems:
        print("فيه %d مشكلة محتاجة حل." % len(report.problems))
        return 1
    print("مفيش مشاكل.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
