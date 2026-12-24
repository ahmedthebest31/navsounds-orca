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

"""فحص وتنضيف ملفات الأصوات مقابل المانيفست الرسمي.

المانيفست packs.manifest فيه بصمة كل ملف صوت رسمي في الزيب. أي ملف
wav في packs مش موجود فيه بيبقى ملف قديم من نسخة سابقة، وبيتشال،
لأنه كان بيخلي أصوات غلط تشتغل عند المستخدم.

الاستخدام:
    python3 packs_check.py verify <root>   فحص من غير حذف (للـ doctor)
    python3 packs_check.py copy   <root> <dest>  ينسخ ملفات المانيفست بس
    python3 packs_check.py make   <root>   يعيد بناء المانيفست
    python3 packs_check.py strip  <root>   بيشيل ميتاداتا الـRIFF من كل ملفات packs

كل ملف صوت لازم يبقى من غير ميتاداتا: مفيش IART ولا INAM ولا اسم برنامج
ولا تاريخ. النسخ بيشيلها وهو بينسخ، والاستيراد بيشيلها وهو بيستورد،
والفحص بيفشل لو لقى ملف فيه ميتاداتا.

مفيش أمر بيحذف أي ملف. التثبيت بيمسح مجلد الإضافة المثبت ويعيد بناءه،
ومابيلمسش لا مجلد المصدر ولا ملفات المستخدم.
"""

import hashlib
import os
import sys

import wav_meta

MANIFEST_NAME = "packs.manifest"


def project_root(path):
    return os.path.abspath(path)


def manifest_path(root):
    return os.path.join(project_root(root), MANIFEST_NAME)


def read_manifest(root):
    """يرجّع dict: مسار نسبي ← بصمة."""
    entries = {}
    path = manifest_path(root)
    if not os.path.isfile(path):
        return entries
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            entries[parts[1].strip()] = parts[0].strip().lower()
    return entries


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def all_pack_files(root):
    """كل ملفات wav في packs، مسارات نسبية."""
    found = []
    base = os.path.join(project_root(root), "packs")
    for folder, _dirs, files in os.walk(base):
        for name in files:
            if not name.lower().endswith(".wav"):
                continue
            full = os.path.join(folder, name)
            found.append(os.path.relpath(full, project_root(root)))
    return sorted(found)


def tagged(root):
    """يرجّع [(مسار نسبي، أسماء الأجزاء)] لكل ملف فيه ميتاداتا."""
    found = []
    for rel in all_pack_files(root):
        full = os.path.join(project_root(root), rel)
        try:
            with open(full, "rb") as handle:
                names = wav_meta.metadata_in(handle.read())
        except OSError:
            continue
        if names:
            found.append((rel, names))
    return found


def strip_all(root):
    """بيشيل الميتاداتا من كل ملفات packs في المكان. يرجّع (الملفات، الأجزاء)."""
    files = 0
    names = []
    for rel in all_pack_files(root):
        full = os.path.join(project_root(root), rel)
        removed = wav_meta.strip_file(full)
        if removed:
            files += 1
            names.extend(removed)
    return files, names


def verify(root):
    """فحص بس. يرجّع (الزيادة، الناقص، البصمات الغلط)."""
    entries = read_manifest(root)
    if not entries:
        return [], [], []
    extra = [rel for rel in all_pack_files(root) if rel not in entries]
    missing = []
    wrong = []
    for rel, want in sorted(entries.items()):
        full = os.path.join(project_root(root), rel)
        if not os.path.isfile(full):
            missing.append(rel)
            continue
        if sha256_of(full) != want:
            wrong.append(rel)
    return extra, missing, wrong


def make(root):
    """يعيد بناء المانيفست من الملفات الموجودة."""
    lines = [
        "# بصمات ملفات الأصوات الرسمية. أي ملف مش هنا بيتشال عند التثبيت.",
    ]
    for rel in all_pack_files(root):
        full = os.path.join(project_root(root), rel)
        lines.append("%s  %s" % (sha256_of(full), rel))
    with open(manifest_path(root), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return len(lines) - 1


def copy(src_root, dst_root):
    """ينسخ ملفات المانيفست بس من المصدر للهدف، ويتأكد من البصمة."""
    entries = read_manifest(src_root)
    if not entries:
        return [], [], []
    copied = 0
    missing = []
    wrong = []
    for rel, want in sorted(entries.items()):
        src = os.path.join(project_root(src_root), rel)
        dst = os.path.join(project_root(dst_root), rel)
        if not os.path.isfile(src):
            missing.append(rel)
            continue
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(src, "rb") as reader:
                data, _removed = wav_meta.strip_bytes(reader.read())
            with open(dst, "wb") as writer:
                writer.write(data)
        except OSError:
            missing.append(rel)
            continue
        if sha256_of(dst) != want:
            wrong.append(rel)
        copied += 1
    return copied, missing, wrong


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip())
        return 2
    action, root = argv[1], argv[2]
    if action == "verify":
        extra, missing, wrong = verify(root)
        for rel in extra:
            print("problem: a file that is not in the manifest: %s" % rel)
        for rel in missing:
            print("problem: a manifest file is missing: %s" % rel)
        for rel in wrong:
            print("problem: a different checksum: %s" % rel)
        tagged_files = tagged(root)
        for rel, names in tagged_files:
            print("problem: metadata in a sound file: %s (%s)" % (rel, ", ".join(names)))
        total = len(read_manifest(root))
        print("manifest files: %d, extra: %d, missing: %d, wrong checksum: %d,"
              " with metadata: %d"
              % (total, len(extra), len(missing), len(wrong), len(tagged_files)))
        return 0 if not (extra or missing or wrong or tagged_files) else 1
    if action == "copy":
        if len(argv) < 4:
            print(__doc__.strip())
            return 2
        dst = argv[3]
        copied, missing, wrong = copy(root, dst)
        for rel in missing:
            print("a manifest file is missing from the source: %s" % rel)
        for rel in wrong:
            print("a different checksum after copying: %s" % rel)
        print("manifest files: %d, copied: %d, missing: %d, wrong checksum: %d"
              % (len(read_manifest(root)), copied, len(missing), len(wrong)))
        return 0 if not (missing or wrong) else 1
    if action == "strip":
        files, names = strip_all(root)
        print("metadata removed from %d file(s) (%d chunk(s))" % (files, len(names)))
        return 0

    if action == "make":
        print("manifest written with %d file(s)" % make(root))
        return 0
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
