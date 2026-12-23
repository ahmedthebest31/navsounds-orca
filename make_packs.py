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

"""توليد حزم الأصوات المدمجة.

كل الأصوات هنا متولّدة بالكود (موجات جيبية ونويز متفلتر)، مافيش أي
ملف صوت متحمّل من النت. التشغيل: python3 make_packs.py
"""

import math
import os
import random
import struct
import wave

RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, "packs")

# درجة لكل دور أو حالة (هرتز). الدرجات متباعدة عشان تتفرّق بالودن.
PITCH = {
    "button": 880, "checkbox": 740, "radiobutton": 660, "combobox": 590,
    "link": 988, "heading": 1175, "listitem": 523, "treeviewitem": 494,
    "menuitem": 784, "checkmenuitem": 831, "radiomenuitem": 698, "tab": 1047,
    "table": 440, "tablecell": 466, "slider": 622, "editabletext": 554,
    "statictext": 1046, "icon": 932, "dialog": 392, "alert": 330,
    "statusbar": 349, "progressbar": 415, "tooltip": 1245, "spinbutton": 587,
    "terminal": 523, "passwordedit": 494, "checked": 1319, "pressed": 1175,
    "halfchecked": 1245, "expanded": 1397,
    "collapsed": 1047, "readonly": 622, "required": 831,
    "disabled": 311, "invalidentry": 277,
    # الأدوار والحالات اللي الإضافة بتطلبها ومالهاش درجة هنا لحد دلوقتي.
    # كلها درجات مش مستخدمة فوق، عشان كل صوت يفضل مميّز بالودن.
    "document": 370, "editbar": 1108, "menubutton": 942, "treeview": 510,
    "tablecolumnheader": 505, "tablerow": 480, "tablerowheader": 472,
    "tearoffmenu": 750, "togglebutton": 900,
    "selected": 1350, "focused": 1290, "haspopup": 1260, "protected": 645,
    "unavailable": 300, "halfpressed": 1150, "visited": 980,
}

# مدة كل صوت بالميلي ثانية (الأطول للعناصر المهمة)
LENGTH = {
    "checked": 90, "alert": 120, "dialog": 110, "invalidentry": 130,
    "disabled": 100, "heading": 100, "link": 80,
}
DEFAULT_LENGTH = 65


def envelope(index, count, attack=0.004, decay=6.0):
    attack_samples = max(1, int(attack * RATE))
    if index < attack_samples:
        return index / float(attack_samples)
    progress = (index - attack_samples) / float(max(1, count - attack_samples))
    return math.exp(-decay * progress)


def sine_tones(freq, count, partials=((1.0, 1.0), (2.0, 0.22), (3.0, 0.07))):
    out = []
    for index in range(count):
        value = 0.0
        for ratio, gain in partials:
            value += gain * math.sin(2 * math.pi * freq * ratio * index / RATE)
        out.append(value * envelope(index, count))
    return out


def wood_tone(freq, count, rng):
    """طرقة خشب: نويز قصير متفلتر عند درجة الصوت + نغمة منخفضة."""
    out = []
    low = 0.0
    resonance = 2 * math.sin(math.pi * min(freq, 1200) / RATE)
    for index in range(count):
        noise = rng.uniform(-1, 1)
        low += resonance * noise
        low *= 0.985
        thump = math.sin(2 * math.pi * freq * 0.5 * index / RATE)
        value = 0.75 * low + 0.35 * thump
        out.append(value * envelope(index, count, 0.001, 14.0))
    return out


def bell_tone(freq, count):
    partials = ((1.0, 1.0), (2.01, 0.45), (3.02, 0.2), (4.7, 0.08))
    out = []
    for index in range(count):
        value = 0.0
        for ratio, gain in partials:
            value += gain * math.sin(2 * math.pi * freq * ratio * index / RATE)
        out.append(value * envelope(index, count, 0.002, 4.0))
    return out


def normalize(samples, peak=0.55):
    top = max(1e-9, max(abs(v) for v in samples))
    return [v * peak / top for v in samples]


def write_wav(path, samples):
    frames = bytearray()
    for value in samples:
        clipped = max(-1.0, min(1.0, value))
        frames += struct.pack("<h", int(clipped * 32000))
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(bytes(frames))


def make_nav_pack(name, builder):
    folder = os.path.join(PACKS, "nav", name)
    os.makedirs(folder, exist_ok=True)
    rng = random.Random(1234 + len(name))
    for role, freq in sorted(PITCH.items()):
        ms = LENGTH.get(role, DEFAULT_LENGTH)
        count = int(RATE * ms / 1000.0)
        samples = builder(freq, count, rng)
        write_wav(os.path.join(folder, role + ".wav"), normalize(samples))
    print("nav/%s: %d sounds" % (name, len(PITCH)))


def click(rng, freq=180, length_ms=26, metallic=0.0, ring=0.0):
    count = int(RATE * length_ms / 1000.0)
    out = []
    low = 0.0
    for index in range(count):
        noise = rng.uniform(-1, 1)
        low += 0.35 * (noise - low)
        body = math.sin(2 * math.pi * freq * index / RATE)
        value = 0.8 * low + 0.45 * body
        if metallic:
            value += metallic * math.sin(2 * math.pi * 2600 * index / RATE)
        if ring:
            value += ring * math.sin(2 * math.pi * 1500 * index / RATE)
        out.append(value * envelope(index, count, 0.0008, 16.0))
    return out


def make_typing_pack(name, builder, count_variants=4):
    folder = os.path.join(PACKS, "typing", name)
    os.makedirs(folder, exist_ok=True)
    rng = random.Random(99 + len(name))
    for index in range(1, count_variants + 1):
        write_wav(os.path.join(folder, "key%d.wav" % index),
                  normalize(builder(rng), peak=0.5))
    write_wav(os.path.join(folder, "space.wav"), normalize(builder(rng, deep=True), peak=0.5))
    write_wav(os.path.join(folder, "enter.wav"), normalize(builder(rng, deep=True), peak=0.5))
    print("typing/%s: %d sounds" % (name, count_variants + 2))


def soft_key(rng, deep=False):
    return click(rng, freq=150 if deep else 190, length_ms=30 if deep else 22,
                 metallic=0.0)


def mechanical_key(rng, deep=False):
    return click(rng, freq=120 if deep else 170, length_ms=38 if deep else 28,
                 metallic=0.12)


def typewriter_key(rng, deep=False):
    return click(rng, freq=140 if deep else 200, length_ms=34 if deep else 24,
                 metallic=0.05, ring=0.25 if not deep else 0.12)


def main():
    make_nav_pack("tones", lambda f, c, r: sine_tones(f, c))
    make_nav_pack("wood", wood_tone)
    make_nav_pack("bells", lambda f, c, r: bell_tone(f, c))
    make_typing_pack("soft", soft_key)
    make_typing_pack("mechanical", mechanical_key)
    make_typing_pack("typewriter", typewriter_key)


if __name__ == "__main__":
    main()
