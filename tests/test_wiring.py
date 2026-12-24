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

"""Wiring tests: the add-on installed against a fake Orca release.

These run navsounds_orca._patch() against stand-in Orca modules and check that
the hooks reach the sound engine, so the rewiring is exercised end to end
without Orca, a display or an audio device.

Run with: python3 -m unittest discover -s tests
"""

import importlib
import os
import shutil
import sys
import tempfile
import types
import unittest

sys.path.insert(0, __file__.rsplit("/", 2)[0])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_compat  # noqa: E402


def make_object(role_name, state_names=(), name="thing", path=(0, 1)):
    """An object shaped the way navsounds_orca reads one."""
    role = types.SimpleNamespace(value_nick=role_name)
    states = [types.SimpleNamespace(value_nick=state) for state in state_names]
    state_set = types.SimpleNamespace(get_states=lambda: states)
    return types.SimpleNamespace(role=role, state_set=state_set, name=name, path=path,
                                 pid=4242, parent=None)


class WiringTests(unittest.TestCase):
    generation = "51.2"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="navsounds-test-")
        self._env = {key: os.environ.get(key) for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_CONFIG_HOME"] = self.tmp
        os.environ["XDG_CACHE_HOME"] = os.path.join(self.tmp, "cache")
        self.orca = test_compat.build_orca(self.generation)
        for name in ("navsounds_orca", "navsounds_core", "navsounds_compat"):
            sys.modules.pop(name, None)
        self.module = importlib.import_module("navsounds_orca")
        self.played = []

        def record(engine, path, replace=True):
            self.played.append(path)
            engine.last_source = path
            return True

        self.module.core.SoundEngine.play_file = record
        self.module._patch()

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmp, ignore_errors=True)
        for name in ("navsounds_orca", "navsounds_core", "navsounds_compat"):
            sys.modules.pop(name, None)

    def test_focus_plays_the_role_sound(self):
        manager = self.orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, make_object("push button"))
        self.assertTrue(self.played, "no sound was requested for a focus change")
        self.assertTrue(self.played[-1].endswith("button.wav"), self.played[-1])

    def test_state_wins_over_role(self):
        manager = self.orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, make_object("check box", ("checked",)))
        self.assertTrue(self.played[-1].endswith("checked.wav"), self.played[-1])

    def test_typing_plays_a_keyboard_sound(self):
        # Typing sounds start off, like the mouse ones, so they are turned on
        # here the way a user would turn them on.
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.save()
        event = self.orca.input_event.KeyboardEvent("a")
        event.process()
        self.assertTrue(self.played, "no sound was requested for a key press")
        self.assertIn(os.sep + "typing" + os.sep, self.played[-1])

    def test_modifier_keys_stay_silent(self):
        event = self.orca.input_event.KeyboardEvent("a", modifiers=4)
        event.process()
        self.assertEqual(self.played, [])

    def test_shortcut_is_registered_and_toggles(self):
        commands = {command["name"]: command for command in self.orca.command_manager._manager.commands}
        self.assertIn("navsounds-toggle", commands)
        self.assertIn("navsounds-toggle-double", commands)
        self.assertIn("navsounds-settings", commands)
        self.assertIn("navsounds-explorer", commands)
        engine = self.module.engine()
        before = engine.config.get("element_sounds", True)
        self.assertTrue(commands["navsounds-toggle"]["function"](None, None))
        self.assertEqual(self.module.engine().config["element_sounds"], not before)

    def test_single_press_leaves_typing_alone(self):
        commands = {command["name"]: command for command in self.orca.command_manager._manager.commands}
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.config["element_sounds"] = True
        engine.save()
        commands["navsounds-toggle"]["function"](None, None)
        engine = self.module.engine()
        self.assertFalse(engine.config["element_sounds"])
        self.assertTrue(engine.config["typing_sounds"])
        # typing still sounds after the object sounds were switched off
        self.played.clear()
        self.orca.input_event.KeyboardEvent("a").process()
        self.assertTrue(self.played, "typing went silent with the object sounds")

    def test_double_press_toggles_typing(self):
        commands = {command["name"]: command for command in self.orca.command_manager._manager.commands}
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.save()
        commands["navsounds-toggle-double"]["function"](None, None)
        self.assertFalse(self.module.engine().config["typing_sounds"])

    def test_the_spoken_confirmation_follows_the_language(self):
        engine = self.module.engine()
        engine.config["language"] = "ar"
        engine.save()
        engine.reload()
        spoken = []

        def record_speech(text, interrupt=True):
            spoken.append(text)
            return True

        self.module.speak = record_speech
        self.module._run_shortcut("navsounds-toggle")
        self.assertEqual(spoken[-1], "أصوات العناصر متوقفة")
        self.module._run_shortcut("navsounds-toggle")
        self.assertEqual(spoken[-1], "أصوات العناصر مفعّلة")

    def test_a_load_that_worked_prints_nothing(self):
        # Orca reads the terminal aloud, so a load with every hook in place
        # has to stay quiet; the log holds the detail.
        import contextlib
        import io

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.module.install()
        self.assertEqual(buffer.getvalue(), "")

    def test_role_speech_is_dropped_when_a_sound_plays(self):
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generate_accessible_role(make_object("push button")), [])
        self.assertEqual(generator._generate_accessible_role(make_object("paragraph")), ["role"])

    def test_states_are_spoken_by_default(self):
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generate_state_checked(make_object("check box", ("checked",))),
                         ["checked"])

    def test_states_can_be_silenced(self):
        engine = self.module.engine()
        engine.config["say_states"] = False
        engine.save()
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generate_state_checked(make_object("check box", ("checked",))), [])

    def test_uninstall_leaves_orca_alone(self):
        bridge = self.module._bridge
        bridge.uninstall()
        manager = self.orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, make_object("push button"))
        self.assertEqual(self.played, [])


class WiringTestsOrca46(WiringTests):
    generation = "46.2"

    def test_typing_plays_a_keyboard_sound(self):
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.save()
        event = self.orca.input_event.KeyboardEvent("a")
        event.shouldConsume()
        self.assertTrue(self.played, "no sound was requested for a key press")
        self.assertIn(os.sep + "typing" + os.sep, self.played[-1])

    def test_modifier_keys_stay_silent(self):
        event = self.orca.input_event.KeyboardEvent("a", modifiers=4)
        event.shouldConsume()
        self.assertEqual(self.played, [])

    def test_single_press_leaves_typing_alone(self):
        commands = {command["name"]: command for command in self.orca.command_manager._manager.commands}
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.config["element_sounds"] = True
        engine.save()
        commands["navsounds-toggle"]["function"](None, None)
        engine = self.module.engine()
        self.assertFalse(engine.config["element_sounds"])
        self.assertTrue(engine.config["typing_sounds"])
        # typing still sounds after the object sounds were switched off
        self.played.clear()
        self.orca.input_event.KeyboardEvent("a").process()
        self.assertTrue(self.played, "typing went silent with the object sounds")

    def test_double_press_toggles_typing(self):
        commands = {command["name"]: command for command in self.orca.command_manager._manager.commands}
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.save()
        commands["navsounds-toggle-double"]["function"](None, None)
        self.assertFalse(self.module.engine().config["typing_sounds"])

    def test_states_are_spoken_by_default(self):
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generateCheckedState(make_object("check box", ("checked",))),
                         ["checked"])

    def test_states_can_be_silenced(self):
        engine = self.module.engine()
        engine.config["say_states"] = False
        engine.save()
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generateCheckedState(make_object("check box", ("checked",))), [])

    def test_role_speech_is_dropped_when_a_sound_plays(self):
        generator = self.orca.speech_generator.SpeechGenerator()
        self.assertEqual(generator._generateRoleName(make_object("push button")), [])
        self.assertEqual(generator._generateRoleName(make_object("paragraph")), ["role"])

    def test_single_press_leaves_typing_alone(self):
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.config["element_sounds"] = True
        engine.save()
        self.assertTrue(self.module._run_shortcut("navsounds-toggle"))
        engine = self.module.engine()
        self.assertFalse(engine.config["element_sounds"])
        self.assertTrue(engine.config["typing_sounds"])
        self.played.clear()
        self.orca.input_event.KeyboardEvent("a").shouldConsume()
        self.assertTrue(self.played, "typing went silent with the object sounds")

    def test_double_press_toggles_typing(self):
        engine = self.module.engine()
        engine.config["typing_sounds"] = True
        engine.save()
        self.assertTrue(self.module._run_shortcut("navsounds-toggle-double"))
        self.assertFalse(self.module.engine().config["typing_sounds"])

    def test_shortcut_is_registered_and_toggles(self):
        # 46 has no command manager: the bindings are added to the script's list.
        script = self.orca.script.Script()
        bindings = script.getKeyBindings()
        self.assertEqual(len(bindings.bindings), 4)
        handler = bindings.bindings[0].handler
        self.assertTrue(handler.function(None, None))
        self.assertFalse(self.module.engine().config["element_sounds"])


if __name__ == "__main__":
    unittest.main()
