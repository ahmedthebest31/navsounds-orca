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

"""Removes provenance metadata from wav files without touching the audio.

A wav file is a RIFF container: a header, then a chain of chunks. Two of them
carry the audio (`fmt ` describes it and `data` holds it), and any number of
others carry whatever the tool that wrote the file wanted to record: an author,
a title, the application that encoded it, a date, a stock library's name.

This module drops those chunks and keeps everything else byte for byte, then
rewrites the RIFF size field. The audio frames are copied exactly as they were,
which is why stripping twice changes nothing and why a player cannot tell the
difference. A file that is not a RIFF/WAVE file, or one whose chunk chain does
not add up, is left exactly as it is rather than risked.

The bundled packs are stripped in the repository, `packs_check.py copy` strips
again while installing, and `navsounds_core.import_pack` strips an imported
pack, so a file cannot arrive with metadata and a repository copy cannot drift
from a shipped one.
"""

import os
import struct
import sys

RIFF = b"RIFF"
WAVE = b"WAVE"

#: Chunks that only carry information about where a file came from.
METADATA_CHUNKS = frozenset(
    (
        b"LIST",   # INFO lists: IART, INAM, IPRD, IGNR, ITCH, ICRD, ISFT, ...
        b"id3 ",
        b"ID3 ",
        b"bext",   # broadcast wave description, names the recorder
        b"iXML",
        b"XMP ",
    )
)

#: LIST chunks with this type are the metadata ones; other LIST types
#: (labels, cues) belong to the audio and are kept.
INFO = b"INFO"


def is_riff_wave(data):
    return len(data) >= 12 and data[0:4] == RIFF and data[8:12] == WAVE


def chunks(data):
    """Returns [(chunk_id, payload, whole_chunk_bytes)] or None if malformed."""
    if not is_riff_wave(data):
        return None
    found = []
    offset = 12
    total = len(data)
    while offset + 8 <= total:
        chunk_id = data[offset:offset + 4]
        size = struct.unpack("<I", data[offset + 4:offset + 8])[0]
        start = offset + 8
        end = start + size
        if end > total:
            return None
        padded_end = end + (size & 1)
        if padded_end > total:
            padded_end = end
        found.append((chunk_id, data[start:end], data[offset:padded_end]))
        offset = padded_end
    return found


def metadata_in(data):
    """Names of the metadata chunks a file carries, as text."""
    parsed = chunks(data)
    if parsed is None:
        return []
    found = []
    for chunk_id, payload, _whole in parsed:
        if chunk_id not in METADATA_CHUNKS:
            continue
        if chunk_id == b"LIST" and payload[0:4] != INFO:
            continue
        found.append(chunk_id.decode("latin1").strip())
    return found


def strip_bytes(data):
    """Returns (new_bytes, removed_chunk_names). Audio bytes are preserved."""
    parsed = chunks(data)
    if parsed is None:
        return data, []
    kept = []
    removed = []
    for chunk_id, payload, whole in parsed:
        if chunk_id in METADATA_CHUNKS:
            if chunk_id == b"LIST" and payload[0:4] != INFO:
                kept.append(whole)
                continue
            removed.append(chunk_id.decode("latin1").strip())
            continue
        kept.append(whole)
    if not removed:
        return data, []
    body = b"".join(kept)
    header = RIFF + struct.pack("<I", 4 + len(body)) + WAVE
    return header + body, removed


def wav_files(root):
    """Every wav file under a folder, sorted."""
    found = []
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
        for name in sorted(names):
            if name.lower().endswith(".wav"):
                found.append(os.path.join(base, name))
    return found


def check(root):
    """Prints the files that carry metadata. Returns how many there were."""
    tagged = 0
    for path in wav_files(root):
        try:
            with open(path, "rb") as handle:
                names = metadata_in(handle.read())
        except OSError:
            continue
        if names:
            tagged += 1
            print("%s: %s" % (path, ", ".join(names)))
    return tagged


def strip_tree(root):
    """Strips every wav under a folder. Returns (files changed, chunk names)."""
    changed = 0
    names = []
    for path in wav_files(root):
        removed = strip_file(path)
        if removed:
            changed += 1
            names.extend(removed)
    return changed, names


def main(argv):
    """python3 wav_meta.py check|strip <folder>"""
    if len(argv) != 3 or argv[1] not in ("check", "strip"):
        print("usage: python3 wav_meta.py check|strip <folder>")
        return 2
    root = argv[2]
    if not os.path.isdir(root):
        print("%s is not a folder" % root)
        return 2
    if argv[1] == "check":
        tagged = check(root)
        if tagged:
            print("%d file(s) carry metadata" % tagged)
            return 1
        print("no wav file carries metadata")
        return 0
    changed, names = strip_tree(root)
    print("%d file(s) changed, %d chunk(s) removed" % (changed, len(names)))
    return 0


def strip_file(path):
    """Strips one file in place. Returns the removed chunk names."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return []
    stripped, removed = strip_bytes(data)
    if not removed:
        return []
    try:
        with open(path, "wb") as handle:
            handle.write(stripped)
    except OSError:
        return []
    return removed


if __name__ == "__main__":
    sys.exit(main(sys.argv))
