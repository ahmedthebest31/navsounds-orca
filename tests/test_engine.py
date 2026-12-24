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
        # The spawn path is what these tests are about; the streaming player
        # has its own tests below.
        self.engine.stream = None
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
        self.assertFalse(config["typing_sounds"])
        self.assertFalse(config["mouse_sounds"])
        self.assertEqual(config["volume"], 100)

    def test_the_language_defaults_to_the_desktop(self):
        self.assertEqual(self.core.load_config()["language"], "auto")

    def test_a_saved_language_survives_and_a_bad_one_is_dropped(self):
        for wanted, expected in (("ar", "ar"), ("en", "en"),
                                 ("auto", "auto"), ("klingon", "auto")):
            config = self.core.normalize({"language": wanted})
            self.assertEqual(config["language"], expected, wanted)

    def test_the_engine_applies_the_saved_language(self):
        import navsounds_strings as strings

        self.core.save_config({"language": "ar"})
        self.core.SoundEngine()
        self.assertEqual(strings.language(), "ar")
        self.core.save_config({"language": "en"})
        strings.set_language("en")

    def test_old_suppress_setting_is_migrated(self):
        path = pathlib.Path(self.core.config_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"suppress_role_speech": True, "volume": 30}, handle)
        config = self.core.load_config()
        self.assertFalse(config["say_roles"])
        self.assertTrue(config["say_states"])
        self.assertEqual(config["volume"], 30)


class StreamPlayerTests(unittest.TestCase):
    """The player that stays open instead of a process per sound."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="navsounds-stream-")
        self._env = {key: os.environ.get(key) for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_CONFIG_HOME"] = self.tmp
        os.environ["XDG_CACHE_HOME"] = os.path.join(self.tmp, "cache")
        for name in ("navsounds_core",):
            sys.modules.pop(name, None)
        import navsounds_core

        self.core = navsounds_core
        self.spawned = []
        self.written = []

        class FakeStdin(object):
            def __init__(self, sink):
                self.sink = sink
                self.closed = False

            def write(self, data):
                if self.closed:
                    raise ValueError("closed")
                self.sink.append(data)

            def flush(self):
                pass

            def close(self):
                self.closed = True

        test = self

        class StreamChild(object):
            def __init__(self, command):
                self.command = command
                self.returncode = None
                self.terminated = False
                self.stdin = FakeStdin(test.written)

            def poll(self):
                return self.returncode

            def terminate(self):
                self.terminated = True
                self.returncode = -15

        def fake_popen(command, **_kwargs):
            child = StreamChild(command)
            test.spawned.append(child)
            return child

        self.core.subprocess.Popen = fake_popen
        self.player = self.core.StreamPlayer("paplay")
        self.sound = self.write_wav("tone.wav", 440, 0.05, 22050)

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
        return self.core.canonical_wav(path, 100)

    def test_the_stream_command_reads_raw_samples(self):
        command = self.player.command
        self.assertIn("--raw", command)
        self.assertIn("--format=s16le", command)
        self.assertIn("--rate=48000", command)

    def test_one_process_plays_many_sounds(self):
        for _ in range(5):
            self.assertTrue(self.player.play(self.sound, replace=False))
        self.assertEqual(len(self.spawned), 1, "a process was spawned per sound")

    def test_the_samples_carry_no_wav_header(self):
        self.assertTrue(self.player.play(self.sound))
        data = self.written[0]
        self.assertNotEqual(data[:4], b"RIFF")
        self.assertEqual(len(data) % 4, 0)

    def test_a_new_sound_restarts_the_stream_when_one_is_playing(self):
        self.assertTrue(self.player.play(self.sound))
        self.assertTrue(self.player.play(self.sound))
        self.assertEqual(len(self.spawned), 2)
        self.assertTrue(self.spawned[0].terminated)

    def test_typing_queues_instead_of_restarting(self):
        self.assertTrue(self.player.play(self.sound, replace=False))
        self.assertTrue(self.player.play(self.sound, replace=False))
        self.assertEqual(len(self.spawned), 1)

    def test_a_broken_stream_reports_failure_and_stops(self):
        self.player.play(self.sound, replace=False)
        self.spawned[0].stdin.close()
        self.assertFalse(self.player.play(self.sound, replace=False))
        self.assertTrue(self.player.broken)
        self.assertFalse(self.player.supported())

    def test_a_player_without_raw_support_is_not_used(self):
        self.assertFalse(self.core.StreamPlayer("ffplay").supported())
        self.assertIsNone(self.core.make_stream_player("ffplay", {"streaming_player": True}))

    def test_the_engine_falls_back_when_the_stream_refuses(self):
        engine = self.core.SoundEngine()
        engine.player = "paplay"
        engine.stream = self.player
        self.player.broken = True
        self.assertTrue(engine.play_file(self.sound))
        self.assertEqual(len(self.spawned), 1, "the fallback player did not run")
        self.assertEqual(self.spawned[0].command[0], "paplay")


if __name__ == "__main__":
    unittest.main()
