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

"""Tests for the compatibility layer, using fake Orca releases.

Orca is not installed in this environment, so the layer is exercised against
stand-in modules that reproduce the API of each release generation: 46, 47,
49, 51 and 52. The stand-ins copy the real signatures (taken from the Orca
source at each release), so a mismatch between the layer and a release shows
up here instead of in someone's session.

Run with: python3 -m unittest discover -s tests
"""

import sys
import types
import unittest

sys.path.insert(0, __file__.rsplit("/", 2)[0])

import navsounds_compat as compat  # noqa: E402


# ---------------------------------------------------------------------------
# Fake Orca packages
# ---------------------------------------------------------------------------


def _module(name, package=False):
    module = types.ModuleType(name)
    if package:
        module.__path__ = []
    return module


class Recorder(object):
    def __init__(self):
        self.calls = []
        self.binding_calls = 0
        self.presented = []
        self.original_presented = []
        self.focus = []
        self.keys = []
        self.caret = []
        self.selection = []
        self.original_caret = []
        self.original_selection = []


def build_orca(generation, recorder=None):
    """Installs stand-in Orca modules for the named generation."""
    recorder = recorder or Recorder()
    for name in [name for name in sys.modules if name == "orca" or name.startswith("orca.")]:
        del sys.modules[name]

    orca = _module("orca", package=True)
    platform = _module("orca.orca_platform")
    platform.version = generation
    platform.revision = ""
    orca.orca_platform = platform

    # -- keybindings -----------------------------------------------------
    keybindings = _module("orca.keybindings")
    keybindings.ORCA_MODIFIER_MASK = 1 << 3
    keybindings.SHIFT_MODIFIER_MASK = 1 << 0
    keybindings.CTRL_MODIFIER_MASK = 1 << 2
    keybindings.ALT_MODIFIER_MASK = 1 << 8
    keybindings.ORCA_SHIFT_MODIFIER_MASK = keybindings.ORCA_MODIFIER_MASK | keybindings.SHIFT_MODIFIER_MASK
    keybindings.ORCA_ALT_MODIFIER_MASK = keybindings.ORCA_MODIFIER_MASK | keybindings.ALT_MODIFIER_MASK
    keybindings.ORCA_ALT_SHIFT_MODIFIER_MASK = (
        keybindings.ORCA_MODIFIER_MASK | keybindings.ALT_MODIFIER_MASK | keybindings.SHIFT_MODIFIER_MASK)
    keybindings.ORCA_CTRL_MODIFIER_MASK = keybindings.ORCA_MODIFIER_MASK | keybindings.CTRL_MODIFIER_MASK
    keybindings.ORCA_CTRL_ALT_MODIFIER_MASK = (
        keybindings.ORCA_MODIFIER_MASK | keybindings.CTRL_MODIFIER_MASK | keybindings.ALT_MODIFIER_MASK)
    keybindings.DEFAULT_MODIFIER_MASK = 0
    keybindings.defaultModifierMask = 0

    class KeyBinding(object):
        def __init__(self, keysymstring, *args, **kwargs):
            self.keysymstring = keysymstring
            self.args = args
            self.kwargs = kwargs
            self.keycode = 0
            self.handler = kwargs.get("handler")

        def __str__(self):
            return "KeyBinding(%s)" % self.keysymstring

    class ModernKeyBinding(KeyBinding):
        def __init__(self, keysymstring, modifiers, click_count=1):
            KeyBinding.__init__(self, keysymstring, modifiers, click_count=click_count)
            self.modifiers = modifiers
            self.click_count = click_count

    keybindings.KeyBinding = ModernKeyBinding if compat.version_number(generation) >= 51 else KeyBinding

    class KeyBindings(object):
        def __init__(self):
            self.bindings = []

        def add(self, binding):
            self.bindings.append(binding)

    keybindings.KeyBindings = KeyBindings
    orca.keybindings = keybindings

    # -- input_event -----------------------------------------------------
    input_event = _module("orca.input_event")

    class InputEventHandler(object):
        def __init__(self, function, description, enabled=True):
            self.function = function
            self.description = description
            self.enabled = enabled

    class KeyboardEvent(object):
        def __init__(self, name="a", modifiers=0, pressed=True, modifier_key=False):
            self.keyval_name = name
            self.event_string = name
            self.modifiers = modifiers
            self._pressed = pressed
            self._modifier_key = modifier_key

        def is_pressed_key(self):
            return self._pressed

        def isPressedKey(self):
            return self._pressed

        def is_modifier_key(self):
            return self._modifier_key

        def isModifierKey(self):
            return self._modifier_key

        def get_click_count(self):
            return 1

        def getClickCount(self):
            return 1

        def process(self):
            recorder.calls.append("key-process")
            return None

        def shouldConsume(self):
            recorder.calls.append("key-shouldConsume")
            return True

    if compat.version_number(generation) < 47:
        del KeyboardEvent.process
    else:
        del KeyboardEvent.shouldConsume
        del KeyboardEvent.isPressedKey
        del KeyboardEvent.isModifierKey
        del KeyboardEvent.getClickCount

    input_event.KeyboardEvent = KeyboardEvent
    input_event.InputEventHandler = InputEventHandler
    orca.input_event = input_event

    # -- focus manager ---------------------------------------------------
    focus_manager = _module("orca.focus_manager")

    class FocusManager(object):
        def __init__(self):
            self._focus = None
            self.seen = []

        def get_locus_of_focus(self):
            return self._focus

        if compat.version_number(generation) >= 52:
            def set_locus_of_focus(self, event, obj, *, notify_script=True, force=False,
                                   caret_offset=None, root=None):
                self.seen.append((event, obj, notify_script, force, caret_offset, root))
                self._focus = obj
        else:
            def set_locus_of_focus(self, event, obj, notify_script=True, force=False,
                                   caret_offset=None, root=None):
                self.seen.append((event, obj, notify_script, force, caret_offset, root))
                self._focus = obj

    focus_manager.FocusManager = FocusManager
    orca.focus_manager = focus_manager

    # -- scripts ---------------------------------------------------------
    script = _module("orca.script")

    class Script(object):
        def __init__(self):
            self.bindings = KeyBindings()

        def getKeyBindings(self, enabledOnly=True):
            recorder.binding_calls += 1
            return self.bindings

        def get_key_bindings(self, enabled_only=True):
            recorder.binding_calls += 1
            return self.bindings

    if compat.version_number(generation) >= 47:
        del Script.getKeyBindings
    else:
        del Script.get_key_bindings
    if compat.version_number(generation) >= 51:
        del Script.get_key_bindings
    script.Script = Script
    orca.script = script

    scripts = _module("orca.scripts", package=True)
    default_script = _module("orca.scripts.default")

    class DefaultScript(Script):
        def presentObject(self, obj, **args):
            recorder.original_presented.append(obj)
            return True

        def present_object(self, obj, **args):
            recorder.original_presented.append(obj)
            return True

        def onCaretMoved(self, event):
            recorder.original_caret.append(event)
            return True

        def _on_caret_moved(self, event):
            recorder.original_caret.append(event)
            return True

        def onSelectionChanged(self, event):
            recorder.original_selection.append(event)
            return True

        def _on_selection_changed(self, event):
            recorder.original_selection.append(event)
            return True

    if compat.version_number(generation) >= 47:
        del DefaultScript.onCaretMoved
        del DefaultScript.onSelectionChanged
    if compat.version_number(generation) >= 49:
        del DefaultScript.presentObject
    else:
        del DefaultScript.present_object
    default_script.DefaultScript = DefaultScript
    scripts.default = default_script
    orca.scripts = scripts
    sys.modules["orca.scripts"] = scripts
    sys.modules["orca.scripts.default"] = default_script

    # -- speech generator ------------------------------------------------
    speech_generator = _module("orca.speech_generator")

    class SpeechGenerator(object):
        def _generateRoleName(self, obj, **args):
            return ["role"]

        def _generate_accessible_role(self, obj):
            return ["role"]

        def _generateCheckedState(self, obj, **args):
            return ["checked"]

        def _generate_state_checked(self, obj):
            return ["checked"]

    if compat.version_number(generation) >= 47:
        del SpeechGenerator._generateRoleName
        del SpeechGenerator._generateCheckedState
    else:
        del SpeechGenerator._generate_accessible_role
        del SpeechGenerator._generate_state_checked

    speech_generator.SpeechGenerator = SpeechGenerator
    orca.speech_generator = speech_generator

    # -- command manager -------------------------------------------------
    if compat.version_number(generation) >= 50:
        command_manager = _module("orca.command_manager")

        class Manager(object):
            def __init__(self):
                self.commands = []
                self.removed = []

            def register_command(self, name, function, description="", key="",
                                 modifiers=0, click_count=1, group_label=""):
                self.commands.append({
                    "name": name,
                    "function": function,
                    "description": description,
                    "key": key,
                    "modifiers": modifiers,
                    "click_count": click_count,
                    "group_label": group_label,
                })
                return object()

            def remove_commands(self, names, reason=""):
                self.removed.extend(names)
                self.commands = [c for c in self.commands if c["name"] not in names]

        manager = Manager()
        command_manager.get_manager = lambda: manager
        command_manager._manager = manager
        orca.command_manager = command_manager
        recorder.manager = manager

    # -- accessibility objects -------------------------------------------
    ax_object = _module("orca.ax_object")

    class AXObject(object):
        @staticmethod
        def get_role(obj):
            return obj.role

        @staticmethod
        def get_state_set(obj):
            return obj.state_set

        @staticmethod
        def get_name(obj):
            return getattr(obj, "name", "")

        @staticmethod
        def get_path(obj):
            return getattr(obj, "path", ())

        @staticmethod
        def get_process_id(obj):
            return getattr(obj, "pid", 1)

        @staticmethod
        def get_parent(obj):
            return getattr(obj, "parent", None)

        @staticmethod
        def get_index_in_parent(obj):
            return 0

        @staticmethod
        def get_application(obj):
            return None

        @staticmethod
        def supports_text(obj):
            return False

    ax_object.AXObject = AXObject
    orca.ax_object = ax_object
    sys.modules["orca.ax_object"] = ax_object

    sys.modules["orca"] = orca
    sys.modules["orca.orca_platform"] = platform
    sys.modules["orca.keybindings"] = keybindings
    sys.modules["orca.input_event"] = input_event
    sys.modules["orca.focus_manager"] = focus_manager
    sys.modules["orca.script"] = script
    sys.modules["orca.speech_generator"] = speech_generator
    if compat.version_number(generation) >= 50:
        sys.modules["orca.command_manager"] = orca.command_manager
    return orca


class FakeHooks(compat.Hooks):
    def __init__(self, recorder=None):
        self.recorder = recorder or Recorder()
        self.shortcuts = []
        self.role_suppressed = False
        self.state_suppressed = set()

    def focus_changed(self, obj, previous):
        self.recorder.focus.append((obj, previous))

    def presented(self, obj):
        self.recorder.presented.append(obj)

    def caret_event(self, source):
        self.recorder.caret.append(source)

    def selection_event(self, source):
        self.recorder.selection.append(source)

    def key_event(self, event):
        self.recorder.keys.append(event)

    def run_shortcut(self, name):
        self.shortcuts.append(name)
        return True

    def role_speech_suppressed(self, obj):
        return self.role_suppressed

    def state_speech_suppressed(self, state_name, obj):
        return state_name in self.state_suppressed


SHORTCUTS = [
    {"name": "toggle", "description": "toggle", "keysym": "m",
     "mask": "orca_shift", "click_count": 1},
    {"name": "typing", "description": "typing", "keysym": "m",
     "mask": "orca_shift", "click_count": 2},
    {"name": "settings", "description": "settings", "keysym": "s",
     "mask": "orca_shift", "click_count": 1},
]


class BridgeTests(unittest.TestCase):
    def install(self, generation):
        recorder = Recorder()
        orca = build_orca(generation, recorder)
        hooks = FakeHooks(recorder)
        bridge = compat.Bridge(hooks)
        report = bridge.install(SHORTCUTS)
        return orca, bridge, report, hooks, recorder

    def test_every_generation_installs_cleanly(self):
        for generation in ("46.2", "47.0", "49.0", "50.0", "51.2", "52.alpha"):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                self.assertTrue(report.features["focus"], generation)
                self.assertTrue(report.features["present"], generation)
                self.assertTrue(report.features["events"], generation)
                self.assertTrue(report.features["keys"], generation)
                self.assertTrue(report.features["shortcuts"], generation)
                self.assertTrue(report.features["role speech"], generation)
                self.assertTrue(report.features["state speech"], generation)

    def test_supported_range(self):
        self.assertTrue(compat.is_supported("46.2"))
        self.assertTrue(compat.is_supported("51.2"))
        self.assertFalse(compat.is_supported("45.0"))
        self.assertFalse(compat.is_supported("52.alpha"))
        self.assertTrue(compat.is_supported(""))

    def test_focus_hook_forwards_every_argument(self):
        orca, bridge, report, hooks, recorder = self.install("52.alpha")
        manager = orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, "obj", caret_offset=3, root="root")
        self.assertEqual(manager.seen[-1], (None, "obj", True, False, 3, "root"))
        self.assertEqual(hooks.recorder.focus[-1][0], "obj")

    def test_present_hook_name_per_generation(self):
        for generation, expected in (("46.2", "presentObject"), ("47.0", "presentObject"),
                                     ("49.0", "present_object"), ("51.2", "present_object")):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                script = orca.scripts.default.DefaultScript()
                getattr(script, expected)("obj")
                self.assertEqual(recorder.presented, ["obj"])

    def test_caret_event_hook(self):
        for generation, expected in (("46.2", "onCaretMoved"), ("47.0", "_on_caret_moved"),
                                     ("51.2", "_on_caret_moved")):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                script = orca.scripts.default.DefaultScript()
                event = types.SimpleNamespace(source="caret-source")
                getattr(script, expected)(event)
                self.assertEqual(recorder.caret, ["caret-source"])

    def test_key_hook_per_generation(self):
        for generation, method in (("46.2", "shouldConsume"), ("47.0", "process"),
                                   ("51.2", "process")):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                event = orca.input_event.KeyboardEvent("a")
                getattr(event, method)()
                self.assertEqual(len(recorder.keys), 1)
                self.assertEqual(compat.key_name(recorder.keys[0]), "a")

    def test_shortcuts_use_the_command_manager_from_50(self):
        for generation in ("50.0", "51.2"):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                manager = recorder.manager
                self.assertEqual([c["name"] for c in manager.commands],
                                 ["toggle", "typing", "settings"])
                self.assertEqual(manager.commands[0]["key"], "m")
                self.assertEqual(manager.commands[1]["click_count"], 2)
                manager.commands[0]["function"](None, None)
                self.assertEqual(hooks.shortcuts, ["toggle"])

    def test_shortcuts_use_bindings_before_50(self):
        for generation in ("46.2", "47.0", "49.0"):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                script = orca.script.Script()
                bindings = (script.get_key_bindings() if hasattr(script, "get_key_bindings")
                            else script.getKeyBindings())
                self.assertEqual(len(bindings.bindings), 3)
                self.assertTrue(all(hasattr(b, "handler") for b in bindings.bindings))

    def test_role_speech_hook(self):
        for generation in ("46.2", "51.2"):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                generator = orca.speech_generator.SpeechGenerator()
                method = ("_generateRoleName" if generation.startswith("46")
                          else "_generate_accessible_role")
                self.assertEqual(getattr(generator, method)("obj"), ["role"])
                hooks.role_suppressed = True
                self.assertEqual(getattr(generator, method)("obj"), [])

    def test_state_speech_hook(self):
        for generation, method in (("46.2", "_generateCheckedState"),
                                   ("51.2", "_generate_state_checked")):
            with self.subTest(generation=generation):
                orca, bridge, report, hooks, recorder = self.install(generation)
                generator = orca.speech_generator.SpeechGenerator()
                self.assertEqual(getattr(generator, method)("obj"), ["checked"])
                hooks.state_suppressed = {"checked"}
                self.assertEqual(getattr(generator, method)("obj"), [])

    def test_state_name_for_method(self):
        self.assertEqual(compat.state_name_for_method("_generate_state_checked"), "checked")
        self.assertEqual(compat.state_name_for_method("_generateCheckedState"), "checked")
        self.assertEqual(compat.state_name_for_method("_generate_state_has_popup"), "has_popup")
        self.assertIsNone(compat.state_name_for_method("_generate_accessible_role"))

    def test_hook_errors_never_escape(self):
        recorder = Recorder()
        orca = build_orca("51.2", recorder)

        class Broken(compat.Hooks):
            def focus_changed(self, obj, previous):
                raise RuntimeError("boom")

            def presented(self, obj):
                raise RuntimeError("boom")

            def key_event(self, event):
                raise RuntimeError("boom")

            def role_speech_suppressed(self, obj):
                raise RuntimeError("boom")

            def state_speech_suppressed(self, name, obj):
                raise RuntimeError("boom")

            def run_shortcut(self, name):
                raise RuntimeError("boom")

        bridge = compat.Bridge(Broken(), logger=lambda message: None)
        bridge.install(SHORTCUTS)
        manager = orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, "obj")
        self.assertEqual(orca.scripts.default.DefaultScript().present_object("obj"), True)
        self.assertIsNone(orca.input_event.KeyboardEvent("a").process())
        self.assertEqual(orca.speech_generator.SpeechGenerator()._generate_accessible_role("obj"),
                         ["role"])
        self.assertEqual(recorder.manager.commands[0]["function"](None, None), False)

    def test_uninstall_restores_orca(self):
        orca, bridge, report, hooks, recorder = self.install("51.2")
        before = orca.focus_manager.FocusManager.set_locus_of_focus
        bridge.uninstall()
        self.assertNotEqual(orca.focus_manager.FocusManager.set_locus_of_focus, before)
        self.assertEqual(recorder.manager.removed, ["toggle", "typing", "settings"])
        manager = orca.focus_manager.FocusManager()
        manager.set_locus_of_focus(None, "obj")
        self.assertEqual(recorder.focus, [])

    def test_report_text_names_version_and_range(self):
        orca, bridge, report, hooks, recorder = self.install("46.2")
        summary = report.summary()
        self.assertIn("46.2", summary)
        self.assertIn("supported", summary)
        orca, bridge, report, hooks, recorder = self.install("52.alpha")
        summary = report.summary()
        self.assertIn("outside the supported range", summary)


class AccessorTests(unittest.TestCase):
    def test_key_accessors_46(self):
        event = types.SimpleNamespace(event_string="x", modifiers=4,
                                      isPressedKey=lambda: True, isModifierKey=lambda: False,
                                      getClickCount=lambda: 2)
        self.assertEqual(compat.key_name(event), "x")
        self.assertTrue(compat.key_is_pressed(event))
        self.assertFalse(compat.key_is_modifier(event))
        self.assertEqual(compat.key_modifiers(event), 4)
        self.assertEqual(compat.key_click_count(event), 2)

    def test_key_accessors_51(self):
        event = types.SimpleNamespace(keyval_name="y", modifiers=8,
                                      is_pressed_key=lambda: False, is_modifier_key=lambda: True,
                                      get_click_count=lambda: 1)
        self.assertEqual(compat.key_name(event), "y")
        self.assertFalse(compat.key_is_pressed(event))
        self.assertTrue(compat.key_is_modifier(event))
        self.assertEqual(compat.key_modifiers(event), 8)
        self.assertEqual(compat.key_click_count(event), 1)

    def test_missing_attributes_are_safe(self):
        event = types.SimpleNamespace()
        self.assertEqual(compat.key_name(event), "")
        self.assertTrue(compat.key_is_pressed(event))
        self.assertEqual(compat.key_modifiers(event), 0)


if __name__ == "__main__":
    unittest.main()
