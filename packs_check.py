# -*- coding: utf-8 -*-
"""فحص وتنضيف ملفات الأصوات مقابل المانيفست الرسمي.

المانيفست packs.manifest فيه بصمة كل ملف صوت رسمي في الزيب. أي ملف
wav في packs مش موجود فيه بيبقى ملف قديم من نسخة سابقة، وبيتشال،
لأنه كان بيخلي أصوات غلط تشتغل عند المستخدم.

الاستخدام:
    python3 packs_check.py clean  <root>   يشيل الزيادة ويطبع اسمها
    python3 packs_check.py verify <root>   فحص من غير حذف (للـ doctor)
    python3 packs_check.py make   <root>   يعيد بناء المانيفست
"""

import hashlib
import os
import sys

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


def clean(root):
    """يشيل كل wav مش في المانيفست. يرجّع (المتشال، الناقص)."""
    entries = read_manifest(root)
    if not entries:
        return [], []
    removed = []
    for rel in all_pack_files(root):
        if rel not in entries:
            try:
                os.remove(os.path.join(project_root(root), rel))
                removed.append(rel)
            except OSError:
                pass
    missing = [rel for rel in entries
               if not os.path.isfile(os.path.join(project_root(root), rel))]
    return removed, missing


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
            with open(src, "rb") as reader, open(dst, "wb") as writer:
                writer.write(reader.read())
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
    if action == "clean":
        removed, missing = clean(root)
        for rel in removed:
            print("اتشال ملف قديم مش في القايمة الرسمية: %s" % rel)
        for rel in missing:
            print("ملف رسمي ناقص: %s" % rel)
        print("عدد الملفات اللي اتشالت: %d" % len(removed))
        return 0 if not missing else 1
    if action == "verify":
        extra, missing, wrong = verify(root)
        for rel in extra:
            print("مشكلة: ملف مش في القايمة الرسمية: %s" % rel)
        for rel in missing:
            print("مشكلة: ملف رسمي ناقص: %s" % rel)
        for rel in wrong:
            print("مشكلة: بصمة مختلفة: %s" % rel)
        total = len(read_manifest(root))
        print("الملفات الرسمية: %d، الزيادة: %d، الناقص: %d، البصمات الغلط: %d"
              % (total, len(extra), len(missing), len(wrong)))
        return 0 if not (extra or missing or wrong) else 1
    if action == "copy":
        if len(argv) < 4:
            print(__doc__.strip())
            return 2
        dst = argv[3]
        copied, missing, wrong = copy(root, dst)
        for rel in missing:
            print("ملف رسمي ناقص في المصدر: %s" % rel)
        for rel in wrong:
            print("بصمة مختلفة بعد النسخ: %s" % rel)
        print("الملفات الرسمية: %d، اتنسخوا: %d، الناقص: %d، البصمات الغلط: %d"
              % (len(read_manifest(root)), copied, len(missing), len(wrong)))
        return 0 if not (missing or wrong) else 1
    if action == "make":
        print("اتكتب المانيفست بعدد %d ملف" % make(root))
        return 0
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
