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

"""Tests for the wav metadata stripper.

The point of the stripper is that it removes provenance without touching the
audio, so most of these tests compare the decoded frames before and after.
"""

import io
import os
import struct
import sys
import tempfile
import unittest
import wave
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import navsounds_core  # noqa: E402
import packs_check  # noqa: E402
import wav_meta  # noqa: E402


def make_wav(metadata=True, frames=800, rate=22050):
    """A mono 16 bit wav, optionally with the metadata a real file carried."""
    samples = b"".join(struct.pack("<h", (i * 37) % 3000 - 1500) for i in range(frames))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(samples)
    data = buffer.getvalue()
    if not metadata:
        return data
    info = b"INFO"
    for key, value in ((b"IART", b"AudioLab"), (b"INAM", b"a track"), (b"ISFT", b"Lavf")):
        payload = value + b"\x00"
        info += key + struct.pack("<I", len(payload)) + payload
        if len(payload) & 1:
            info += b"\x00"
    list_chunk = b"LIST" + struct.pack("<I", len(info)) + info
    if len(info) & 1:
        list_chunk += b"\x00"
    id3_payload = b"TIT2\x00\x00\x00\x03abc"
    id3_chunk = b"id3 " + struct.pack("<I", len(id3_payload)) + id3_payload
    if len(id3_payload) & 1:
        id3_chunk += b"\x00"
    # keep the header, insert the metadata chunks before the audio
    header = data[:12]
    body = data[12:]
    new_body = list_chunk + id3_chunk + body
    return header[:4] + struct.pack("<I", 4 + len(new_body)) + header[8:] + new_body


def decoded(data):
    with wave.open(io.BytesIO(data), "rb") as handle:
        return (
            handle.getnchannels(),
            handle.getsampwidth(),
            handle.getframerate(),
            handle.getnframes(),
            handle.readframes(handle.getnframes()),
        )


class StripTest(unittest.TestCase):
    def test_metadata_is_removed_and_audio_is_untouched(self):
        original = make_wav()
        self.assertEqual(sorted(wav_meta.metadata_in(original)), ["LIST", "id3"])

        stripped, removed = wav_meta.strip_bytes(original)

        self.assertEqual(sorted(removed), ["LIST", "id3"])
        self.assertEqual(wav_meta.metadata_in(stripped), [])
        self.assertEqual(decoded(stripped), decoded(original))
        self.assertEqual(len(stripped), len(make_wav(metadata=False)))

    def test_the_riff_size_field_still_adds_up(self):
        stripped, _removed = wav_meta.strip_bytes(make_wav())
        declared = struct.unpack("<I", stripped[4:8])[0]
        self.assertEqual(declared, len(stripped) - 8)
        self.assertEqual(stripped[0:4], b"RIFF")
        self.assertEqual(stripped[8:12], b"WAVE")

    def test_stripping_twice_changes_nothing(self):
        once, _removed = wav_meta.strip_bytes(make_wav())
        twice, removed_again = wav_meta.strip_bytes(once)
        self.assertEqual(removed_again, [])
        self.assertEqual(twice, once)

    def test_a_file_without_metadata_is_returned_unchanged(self):
        plain = make_wav(metadata=False)
        stripped, removed = wav_meta.strip_bytes(plain)
        self.assertEqual(removed, [])
        self.assertEqual(stripped, plain)

    def test_something_that_is_not_a_wav_is_left_alone(self):
        junk = b"not a wav at all, just bytes"
        stripped, removed = wav_meta.strip_bytes(junk)
        self.assertEqual(removed, [])
        self.assertEqual(stripped, junk)

    def test_a_truncated_chunk_chain_is_left_alone(self):
        broken = make_wav()[:-20]
        stripped, removed = wav_meta.strip_bytes(broken)
        self.assertEqual(removed, [])
        self.assertEqual(stripped, broken)


class CommandLineTest(unittest.TestCase):
    def test_check_and_strip_work_on_a_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "pack")
            os.makedirs(folder)
            with open(os.path.join(folder, "button.wav"), "wb") as handle:
                handle.write(make_wav())
            with open(os.path.join(folder, "link.wav"), "wb") as handle:
                handle.write(make_wav(metadata=False))

            self.assertEqual(wav_meta.check(folder), 1)
            changed, names = wav_meta.strip_tree(folder)
            self.assertEqual(changed, 1)
            self.assertEqual(sorted(names), ["LIST", "id3"])
            self.assertEqual(wav_meta.check(folder), 0)


class PipelineTest(unittest.TestCase):
    def test_the_bundled_packs_carry_no_metadata(self):
        self.assertEqual(packs_check.tagged(ROOT), [])

    def test_copying_a_pack_strips_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "source")
            target = os.path.join(tmp, "target")
            os.makedirs(os.path.join(source, "packs", "nav", "demo"))
            tagged = make_wav()
            with open(os.path.join(source, "packs", "nav", "demo", "button.wav"), "wb") as handle:
                handle.write(tagged)
            clean, _removed = wav_meta.strip_bytes(tagged)
            manifest = "%s  packs/nav/demo/button.wav\n" % __import__("hashlib").sha256(clean).hexdigest()
            with open(os.path.join(source, "packs.manifest"), "w", encoding="utf-8") as handle:
                handle.write(manifest)

            copied, missing, wrong = packs_check.copy(source, target)

            self.assertEqual((copied, missing, wrong), (1, [], []))
            with open(os.path.join(target, "packs", "nav", "demo", "button.wav"), "rb") as handle:
                shipped = handle.read()
            self.assertEqual(wav_meta.metadata_in(shipped), [])
            self.assertEqual(decoded(shipped), decoded(tagged))

    def test_an_imported_pack_is_stripped(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = os.path.join(tmp, "demo.zip")
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("demo/button.wav", make_wav())
                archive.writestr("demo/link.wav", make_wav())
            root = os.path.join(tmp, "themes")

            name, written, kind, cleaned = navsounds_core.import_pack(archive_path, root=root)

            self.assertEqual(written, 2)
            self.assertEqual(cleaned, 2)
            folder = os.path.join(root, kind, name)
            for entry in sorted(os.listdir(folder)):
                if not entry.endswith(".wav"):
                    continue
                with open(os.path.join(folder, entry), "rb") as handle:
                    self.assertEqual(wav_meta.metadata_in(handle.read()), [], entry)


if __name__ == "__main__":
    unittest.main()
