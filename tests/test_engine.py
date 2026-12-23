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

"""Tests for the sound engine: playback, volume and settings defaults."""

import json
import math
import os
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, __file__.rsplit("/", 2)[0])


class FakeChild(object):
    def __init__(self, command):
        self.command = command
        self.terminated = False
        self.returncode = None

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="navsounds-engine-")
        self._env = {key: os.environ.get(key) for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_CONFIG_HOME"] = self.tmp
        os.environ["XDG_CACHE_HOME"] = os.path.join(self.tmp, "cache")
        for name in ("navsounds_core",):
            sys.modules.pop(name, None)
        import navsounds_core

        self.core = navsounds_core
        self.spawned = []

        def fake_popen(command, **_kwargs):
            child = FakeChild(command)
            self.spawned.append(child)
            return child

        self.core.subprocess.Popen = fake_popen
        self.engine = navsounds_core.SoundEngine()
        self.engine.player = "paplay"
        self.sound = self.write_wav("tone.wav", 440, 0.2, 22050)

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_wav(self, name, frequency, seconds, rate, amplitude=20000):
        path = os.path.join(self.tmp, name)
        frames = int(rate * seconds)
        samples = b"".join(
            struct.pack("<h", int(amplitude * math.sin(2 * math.pi * frequency * i / rate)))
            for i in range(frames))
        with wave.open(path, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(rate)
            handle.writeframes(samples)
        return path

    def test_second_sound_replaces_the_first(self):
        self.assertTrue(self.engine.play_file(self.sound))
        self.assertEqual(len(self.spawned), 1)
        first = self.spawned[0]
        self.assertTrue(self.engine.play_file(self.sound))
        self.assertEqual(len(self.spawned), 2)
        self.assertTrue(first.terminated, "the first sound was left playing")
        self.assertFalse(self.spawned[1].terminated)
        self.assertIs(self.engine._current, self.spawned[1])

    def test_only_one_player_is_alive_after_a_burst(self):
        for _ in range(5):
            self.engine.play_file(self.sound)
        self.assertEqual(len(self.spawned), 5)
        self.assertEqual([child.terminated for child in self.spawned],
                         [True, True, True, True, False])

    def test_stop_ends_the_current_sound(self):
        self.engine.play_file(self.sound)
        self.engine.stop()
        self.assertTrue(self.spawned[0].terminated)
        self.assertIsNone(self.engine._current)

    def test_terminate_stops_playback(self):
        self.engine.play_file(self.sound)
        self.engine.terminate()
        self.assertTrue(self.spawned[0].terminated)

    def test_no_player_means_no_spawn(self):
        self.engine.player = ""
        self.assertFalse(self.engine.play_file(self.sound))
        self.assertEqual(self.spawned, [])

    def test_volume_is_baked_into_the_cached_file(self):
        loud = self.core.canonical_wav(self.sound, 100)
        quiet = self.core.canonical_wav(self.sound, 50)
        self.assertNotEqual(loud, quiet)
        self.assertLess(self.peak(quiet), self.peak(loud) * 0.6)
        self.assertEqual(self.core.canonical_wav(self.sound, 50), quiet)

    def peak(self, path):
        with wave.open(path, "rb") as handle:
            raw = handle.readframes(handle.getnframes())
        values = struct.unpack("<%dh" % (len(raw) // 2), raw)
        return max(abs(value) for value in values)

    def test_play_name_uses_the_pack(self):
        self.assertTrue(self.engine.play_name("button"))
        self.assertEqual(len(self.spawned), 1)
        played = self.spawned[0].command[-1]
        self.assertTrue(played.endswith(".wav"), played)
        self.assertIn("button", os.path.basename(played))
        self.assertFalse(self.engine.play_name("no-such-role"))
        self.assertEqual(len(self.spawned), 1)

    def test_config_defaults_match_the_original(self):
        config = self.core.load_config()
        self.assertFalse(config["say_roles"])
        self.assertTrue(config["say_states"])
        self.assertTrue(config["element_sounds"])
        self.assertTrue(config["typing_sounds"])
        self.assertFalse(config["mouse_sounds"])
        self.assertEqual(config["volume"], 50)

    def test_old_suppress_setting_is_migrated(self):
        path = pathlib.Path(self.core.config_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"suppress_role_speech": True, "volume": 30}, handle)
        config = self.core.load_config()
        self.assertFalse(config["say_roles"])
        self.assertTrue(config["say_states"])
        self.assertEqual(config["volume"], 30)


if __name__ == "__main__":
    unittest.main()
