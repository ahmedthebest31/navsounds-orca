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

"""يسمّع أصوات الحزمة واحد ورا التاني، ويقول رقم كل صوت قبل ما يشغّله.

من غير أوركا ومن غير أي نافذة:
    bash install.sh samples            أصوات العناصر من كل الحزم
    bash install.sh samples typing     أصوات الكتابة من حزم key1/key2/samsung1/samsung2
    bash install.sh samples typing all أصوات الكتابة من كل الحزم
    bash install.sh samples all        الاتنين

القاعدة: أي ملف مش موجود أو مش بيتشغّل مابياخدش رقم خالص.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

NAV_ROLES = [
    ("عنصر قائمة", "listitem"),
    ("عنصر شجرة", "treeviewitem"),
    ("عنصر قائمة منبثقة", "menuitem"),
    ("عنصر", "item"),
    ("عنصر بيانات", "dataitem"),
    ("أيقونة", "icon"),
    ("زرار", "button"),
    ("نص ثابت", "statictext"),
    ("إطار", "frame"),
    ("مؤشر الكتابة", "caret"),
    ("جدول", "table"),
    ("قابل للنقر", "clickable"),
]

TYPING_PACKS = ("key1", "key2", "samsung1", "samsung2")

NUMBERS = [
    "واحد", "اتنين", "تلاتة", "أربعة", "خمسة", "ستة", "سبعة", "تمانية",
    "تسعة", "عشرة", "حداشر", "اتناشر", "تلتاشر", "أربعتاشر", "خمستاشر",
    "ستاشر", "سبعتاشر", "تمنتاشر", "تسعتاشر", "عشرين",
]


def say(text=""):
    print(text, flush=True)


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "navsounds-orca", "config.json")


def pack_name():
    try:
        with open(config_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        name = data.get("nav_pack")
        if isinstance(name, str) and name:
            return name
    except Exception:
        pass
    return "default"


def packs_root():
    return os.path.join(HERE, "packs")


def nav_packs():
    """حزمة خالد الأول، وبعدها الباقي."""
    root = os.path.join(packs_root(), "nav")
    try:
        names = sorted(n for n in os.listdir(root)
                       if os.path.isdir(os.path.join(root, n)))
    except Exception:
        return []
    current = pack_name()
    ordered = [current] if current in names else []
    for name in names:
        if name not in ordered:
            ordered.append(name)
    return ordered


def typing_packs(everything=False):
    root = os.path.join(packs_root(), "typing")
    try:
        names = sorted(n for n in os.listdir(root)
                       if os.path.isdir(os.path.join(root, n)))
    except Exception:
        return []
    if everything:
        return names
    chosen = [n for n in names if n in TYPING_PACKS]
    return chosen or names


def digest(path):
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except Exception:
        return path


def speech_tool():
    for name in ("spd-say", "espeak-ng", "espeak"):
        path = shutil.which(name)
        if path:
            return name
    return None


def player():
    for name in ("paplay", "aplay"):
        path = shutil.which(name)
        if path:
            return name
    return None


def speak(tool, text):
    if not tool:
        return
    args = [tool, "-w", text] if tool == "spd-say" else [tool, text]
    try:
        subprocess.run(args, check=False, timeout=15,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def play(tool, path):
    if not tool:
        return False
    try:
        result = subprocess.run([tool, path], check=False, timeout=20,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
    except Exception:
        return False
    return result.returncode == 0


def number_word(number):
    if number <= len(NUMBERS):
        return NUMBERS[number - 1]
    return str(number)


def build_items(mode, typing_all):
    """قايمة (الاسم المعروض، المسار، الوصف المسموع). مفيش ملفات ناقصة هنا."""
    items = []
    seen = {}
    if mode in ("nav", "all"):
        root = os.path.join(packs_root(), "nav")
        for label, role in NAV_ROLES:
            for pack in nav_packs():
                path = os.path.join(root, pack, role + ".wav")
                if not os.path.isfile(path):
                    continue
                key = digest(path)
                if key in seen:
                    seen[key]["also"].append("%s/%s" % (pack, role))
                    continue
                entry = {"name": "%s/%s" % (pack, role), "path": path,
                         "spoken": label, "also": []}
                seen[key] = entry
                items.append(entry)
    if mode in ("typing", "all"):
        root = os.path.join(packs_root(), "typing")
        for pack in typing_packs(typing_all):
            folder = os.path.join(root, pack)
            try:
                names = sorted(os.listdir(folder))
            except Exception:
                continue
            for filename in names:
                if not filename.lower().endswith(".wav"):
                    continue
                path = os.path.join(folder, filename)
                stem = filename[:-4]
                key = digest(path)
                if key in seen:
                    seen[key]["also"].append("%s/%s" % (pack, stem))
                    continue
                entry = {"name": "%s/%s" % (pack, stem), "path": path,
                         "spoken": "صوت كتابة، حزمة %s" % pack, "also": []}
                seen[key] = entry
                items.append(entry)
    return items


def main():
    args = [a.strip().lower() for a in sys.argv[1:]]
    mode = "nav"
    typing_all = False
    if args and args[0] == "typing":
        mode = "typing"
        typing_all = "all" in args[1:]
    elif args and args[0] == "all":
        mode = "all"
        typing_all = "all" in args[1:]
    elif args and args[0] == "nav":
        mode = "nav"

    if not os.path.isdir(packs_root()):
        say("مجلد الأصوات مش موجود جانب install.sh. فك الزيب من جديد.")
        return 1

    tool = speech_tool()
    play_tool = player()
    if not play_tool:
        say("مش لاقي مشغل صوت. ثبّت: sudo apt install -y pulseaudio-utils")
        return 1
    if not tool:
        say("مش لاقي أداة كلام. هطبع الأسماء بس، والأرقام هي اللي هتحتاجها.")

    items = build_items(mode, typing_all)
    if not items:
        say("مفيش ملفات صوت في المجلد ده.")
        return 1

    say("هسمّعك %d صوت. كل صوت هقول رقمه ونوعه قبل ما يشغّله." % len(items))
    say("")

    listed = []
    skipped = []
    number = 0
    for entry in items:
        number += 1
        speak(tool, "رقم %s، %s" % (number_word(number), entry["spoken"]))
        if not play(play_tool, entry["path"]):
            # مابنعدّش الملف ده: بيرجع الرقم لللي بعده عشان الأرقام تفضل متسلسلة
            number -= 1
            skipped.append(entry["name"])
            say("   اتخطى (مش بيشتغل): %s" % entry["name"])
            continue
        listed.append((number, entry))
        extra = ""
        if entry["also"]:
            extra = "  (نفس الصوت كمان في: %s)" % "، ".join(entry["also"])
        say("%3d. %s%s" % (number, entry["name"], extra))
        time.sleep(0.3)

    say("")
    say("خلصوا. دي القايمة:")
    for number, entry in listed:
        say("%3d. %s" % (number, entry["name"]))
    if skipped:
        say("")
        say("ملفات اتخطت لأنها مش بتشتغل: " + "، ".join(skipped))
    say("")
    speak(tool, "خلصوا. رد برقم الصوت اللي يعجبك")
    say("رد برقم الصوت اللي يعجبك، وهنقولك السطر اللي تكتبه.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
