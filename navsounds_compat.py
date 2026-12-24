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

"""Feature-detected compatibility layer between this add-on and Orca.

Orca's internals changed several times between 46 and 51: the input event API
was renamed, key bindings moved out of the scripts and into the command
manager, the presentation methods became snake_case, and the speech generator
methods were renamed. This module is the only place that knows about those
differences.

Nothing here compares version numbers to decide what to do. Every capability
is detected by looking at the running Orca: if a method exists, it is used; if
it does not, the matching feature is reported as unavailable and the rest of
the add-on keeps working. The version string is read only to report it to the
user.

The rule for every hook: an exception inside this add-on must never reach
Orca. Hooks are wrapped so that a failure is logged and the original Orca
behaviour continues unchanged.
"""

import inspect
import re

# The oldest and newest Orca releases this layer is written and tested against.
SUPPORTED_MIN = 46
SUPPORTED_MAX = 51

# Shortcut modifier names used by the settings file, mapped to the constants
# Orca's keybindings module exports.
MASK_ATTRS = {
    "orca": "ORCA_MODIFIER_MASK",
    "orca_shift": "ORCA_SHIFT_MODIFIER_MASK",
    "orca_alt": "ORCA_ALT_MODIFIER_MASK",
    "orca_alt_shift": "ORCA_ALT_SHIFT_MODIFIER_MASK",
    "orca_ctrl": "ORCA_CTRL_MODIFIER_MASK",
    "orca_ctrl_alt": "ORCA_CTRL_ALT_MODIFIER_MASK",
    "shift": "SHIFT_MODIFIER_MASK",
    "ctrl": "CTRL_MODIFIER_MASK",
    "alt": "ALT_MODIFIER_MASK",
}

# Methods that generate the spoken role, newest name first.
ROLE_METHODS = ("_generate_accessible_role", "_generateRoleName")

def orca_version():
    """Returns Orca's version string, or an empty string if it cannot be read."""
    try:
        from orca import orca_platform

        version = getattr(orca_platform, "version", "")
        if version:
            return str(version)
    except Exception:
        pass
    for module_name in ("orca.version", "orca.__init__"):
        try:
            module = __import__(module_name, fromlist=["VERSION"])
            version = getattr(module, "VERSION", "")
            if version:
                return str(version)
        except Exception:
            continue
    return ""


def version_number(text):
    """Returns the major release number from a version string, or None."""
    match = re.match(r"\s*(\d+)", str(text or ""))
    return int(match.group(1)) if match else None


def supported_version_text():
    """Returns the supported range as a readable string."""
    return "Orca %d to %d" % (SUPPORTED_MIN, SUPPORTED_MAX)


def is_supported(version_text):
    """Returns True when the given version string is inside the supported range.

    An unreadable version is not treated as unsupported: the capability report
    is the authoritative answer in that case.
    """
    number = version_number(version_text)
    if number is None:
        return True
    return SUPPORTED_MIN <= number <= SUPPORTED_MAX


class Report(object):
    """What the layer found and installed, for the log and the doctor."""

    def __init__(self):
        self.version = ""
        self.features = {}
        self.notes = []

    @property
    def supported(self):
        return is_supported(self.version)

    def set(self, name, value):
        self.features[name] = bool(value)
        return bool(value)

    def note(self, text):
        self.notes.append(text)

    def missing(self):
        return [name for name, value in self.features.items() if not value]

    def summary(self):
        version = self.version or "unknown"
        parts = ["Orca %s" % version]
        parts.append("supported" if self.supported else
                     "outside the supported range (%s)" % supported_version_text())
        installed = sorted(name for name, value in self.features.items() if value)
        missing = sorted(self.missing())
        parts.append("features: %s" % (", ".join(installed) or "none"))
        if missing:
            parts.append("unavailable: %s" % ", ".join(missing))
        if self.notes:
            parts.append("; ".join(self.notes))
        return "; ".join(parts)


class Hooks(object):
    """Callbacks the bridge calls into. Implemented by the add-on."""

    def focus_changed(self, obj, previous):
        """Called after Orca moved the focus to obj."""

    def presented(self, obj):
        """Called before Orca presents obj."""

    def caret_event(self, source):
        """Called for a text-caret-moved event."""

    def selection_event(self, source):
        """Called for a selection-changed event."""

    def key_event(self, event):
        """Called for a key event, before Orca handles it."""

    def run_shortcut(self, name):
        """Runs the named shortcut. Returns True when it was handled."""
        return False

    def role_speech_suppressed(self, obj):
        """True when the role name must not be spoken for obj."""
        return False

    def state_speech_suppressed(self, state_name, obj):
        """True when the named state must not be spoken for obj."""
        return False


class _Patch(object):
    """One installed replacement, with what is needed to restore it."""

    def __init__(self, owner, name, original, replacement):
        self.owner = owner
        self.name = name
        self.original = original
        self.replacement = replacement

    def restore(self):
        try:
            if getattr(self.owner, self.name, None) is self.replacement:
                setattr(self.owner, self.name, self.original)
                return True
        except Exception:
            pass
        return False


class Bridge(object):
    """Installs and removes every Orca hook this add-on needs."""

    def __init__(self, hooks, logger=None):
        self.hooks = hooks
        self._log = logger or (lambda message: None)
        self.report = Report()
        self._patches = []
        self._commands = []
        self._command_manager = None

    # -- helpers ---------------------------------------------------------
    def _safe(self, function, *args):
        try:
            return function(*args)
        except Exception as error:
            self._log("compat: hook failed: %r" % (error,))
            return None

    def _replace(self, owner, name, make):
        """Replaces owner.name with make(original) and records the patch."""
        try:
            original = getattr(owner, name, None)
            if original is None:
                return False
            replacement = make(original)
            setattr(owner, name, replacement)
        except Exception as error:
            self._log("compat: could not patch %s.%s: %r" % (owner, name, error))
            return False
        self._patches.append(_Patch(owner, name, original, replacement))
        return True

    # -- focus -----------------------------------------------------------
    def _install_focus(self):
        try:
            from orca import focus_manager
        except Exception:
            return False
        cls = getattr(focus_manager, "FocusManager", None)
        if cls is None:
            return False

        def make(original):
            def set_locus_of_focus(instance, event, obj, *args, **kwargs):
                try:
                    previous = instance.get_locus_of_focus()
                except Exception:
                    previous = None
                # Forward exactly what Orca passed: the argument list grew a
                # caret offset and a root object in newer releases.
                result = original(instance, event, obj, *args, **kwargs)
                self._safe(self.hooks.focus_changed, obj, previous)
                return result

            return set_locus_of_focus

        return self._replace(cls, "set_locus_of_focus", make)

    # -- presentation ----------------------------------------------------
    def _install_present(self):
        try:
            from orca.scripts import default as default_script
        except Exception:
            return False
        cls = getattr(default_script, "DefaultScript", None)
        if cls is None:
            return False
        name = "present_object" if hasattr(cls, "present_object") else "presentObject"

        def make(original):
            def present(instance, obj, *args, **kwargs):
                self._safe(self.hooks.presented, obj)
                return original(instance, obj, *args, **kwargs)

            return present

        return self._replace(cls, name, make)

    # -- caret and selection events --------------------------------------
    def _install_events(self):
        try:
            from orca.scripts import default as default_script
        except Exception:
            return False
        cls = getattr(default_script, "DefaultScript", None)
        if cls is None:
            return False
        installed = False
        for names, hook in (
            (("onCaretMoved", "_on_caret_moved"), self.hooks.caret_event),
            (("onSelectionChanged", "_on_selection_changed"), self.hooks.selection_event),
        ):
            name = next((candidate for candidate in names if hasattr(cls, candidate)), None)
            if name is None:
                continue

            def make(original, hook=hook):
                def handler(instance, *args, **kwargs):
                    source = getattr(args[0], "source", None) if args else None
                    self._safe(hook, source)
                    return original(instance, *args, **kwargs)

                return handler

            installed = self._replace(cls, name, make) or installed
        return installed

    # -- key events ------------------------------------------------------
    def _install_keys(self):
        try:
            from orca import input_event
        except Exception:
            return False
        cls = getattr(input_event, "KeyboardEvent", None)
        if cls is None:
            return False
        name = "shouldConsume" if hasattr(cls, "shouldConsume") else (
            "process" if hasattr(cls, "process") else None)
        if name is None:
            return False

        def make(original):
            def dispatch(instance, *args, **kwargs):
                self._safe(self.hooks.key_event, instance)
                return original(instance, *args, **kwargs)

            return dispatch

        return self._replace(cls, name, make)

    # -- shortcuts -------------------------------------------------------
    def _mask(self, keybindings, mask_name):
        attribute = MASK_ATTRS.get(mask_name or "")
        if not attribute:
            return None
        return getattr(keybindings, attribute, None)

    def _keybinding(self, keybindings, keysym, mask_name, click_count, keycode=None):
        """Builds a KeyBinding with whichever signature this Orca has."""
        mask = self._mask(keybindings, mask_name)
        if mask is None:
            return None
        cls = keybindings.KeyBinding
        try:
            parameters = list(inspect.signature(cls.__init__).parameters)
        except (TypeError, ValueError):
            parameters = []
        try:
            if "handler" in parameters:
                from orca import input_event

                handler = input_event.InputEventHandler(self._noop, "Navigation Sound Effects")
                default_mask = getattr(
                    keybindings, "DEFAULT_MODIFIER_MASK",
                    getattr(keybindings, "defaultModifierMask", 0))
                binding = cls(keysym, default_mask, mask, handler, click_count)
            else:
                binding = cls(keysym, mask, click_count=click_count)
        except Exception as error:
            self._log("compat: could not build a key binding: %r" % (error,))
            return None
        if keycode:
            try:
                binding.keycode = keycode
            except Exception:
                pass
        return binding

    @staticmethod
    def _noop(*_args, **_kwargs):
        return False

    def _register_with_manager(self, name, description, keysym, mask_name, click_count):
        """Registers a shortcut through the command manager (Orca 50 and newer)."""
        try:
            from orca import command_manager
        except Exception:
            return False
        manager = command_manager.get_manager() if hasattr(command_manager, "get_manager") else None
        if manager is None or not hasattr(manager, "register_command"):
            return False
        try:
            from orca import keybindings

            mask = self._mask(keybindings, mask_name)
            if mask is None:
                return False

            def handler(_script=None, _event=None, name=name):
                try:
                    return bool(self.hooks.run_shortcut(name))
                except Exception as error:
                    self._log("compat: shortcut %s failed: %r" % (name, error))
                    return False

            manager.register_command(
                name=name,
                function=handler,
                description=description,
                key=keysym,
                modifiers=mask,
                click_count=click_count,
                group_label="Navigation Sound Effects",
            )
        except Exception as error:
            self._log("compat: could not register %s: %r" % (name, error))
            return False
        self._command_manager = manager
        self._commands.append(name)
        return True

    def _install_binding_hook(self, shortcuts):
        """Registers shortcuts by extending the scripts' binding lists (46 to 49)."""
        try:
            from orca import input_event, keybindings, script
            from orca.scripts import default as default_script
        except Exception:
            return False
        classes = [script.Script, getattr(default_script, "DefaultScript", None)]
        installed = False
        for cls in classes:
            if cls is None:
                continue
            name = "get_key_bindings" if hasattr(cls, "get_key_bindings") else (
                "getKeyBindings" if hasattr(cls, "getKeyBindings") else None)
            if name is None:
                continue

            def make(original, cls=cls):
                def get_bindings(instance, *args, **kwargs):
                    result = original(instance, *args, **kwargs)
                    try:
                        for shortcut in shortcuts:
                            binding = self._keybinding(
                                keybindings,
                                shortcut["keysym"],
                                shortcut["mask"],
                                shortcut["click_count"],
                                shortcut.get("keycode"),
                            )
                            if binding is None:
                                continue
                            handler = input_event.InputEventHandler(
                                self._binding_handler(shortcut["name"]),
                                shortcut["description"],
                            )
                            if hasattr(binding, "handler"):
                                binding.handler = handler
                            result.add(binding)
                    except Exception as error:
                        self._log("compat: could not add bindings: %r" % (error,))
                    return result

                return get_bindings

            installed = self._replace(cls, name, make) or installed
        return installed

    def _binding_handler(self, name):
        def handler(*_args, **_kwargs):
            try:
                return bool(self.hooks.run_shortcut(name))
            except Exception as error:
                self._log("compat: shortcut %s failed: %r" % (name, error))
                return False

        return handler

    def register_shortcuts(self, shortcuts):
        """Registers every shortcut, returning True when all of them went in."""
        if not shortcuts:
            return False
        use_manager = all(
            self._register_with_manager(
                shortcut["name"], shortcut["description"], shortcut["keysym"],
                shortcut["mask"], shortcut["click_count"])
            for shortcut in shortcuts
        )
        if use_manager:
            return True
        if self._commands:
            self._remove_commands()
        return self._install_binding_hook(shortcuts)

    def _remove_commands(self):
        if self._command_manager is None or not self._commands:
            return
        try:
            self._command_manager.remove_commands(list(self._commands), "add-on disabled")
        except Exception:
            pass
        self._commands = []

    # -- speech ----------------------------------------------------------
    @staticmethod
    def _generator_classes(speech_generator):
        classes = [speech_generator.SpeechGenerator]

        def walk(cls):
            for child in cls.__subclasses__():
                classes.append(child)
                walk(child)

        try:
            walk(speech_generator.SpeechGenerator)
        except Exception:
            pass
        return classes

    def _install_role_speech(self):
        try:
            from orca import speech_generator
        except Exception:
            return False
        installed = False
        for cls in self._generator_classes(speech_generator):
            for name in ROLE_METHODS:
                if name not in cls.__dict__:
                    continue

                def make(original):
                    def role(instance, obj, *args, **kwargs):
                        if self._safe(self.hooks.role_speech_suppressed, obj):
                            return []
                        return original(instance, obj, *args, **kwargs)

                    return role

                installed = self._replace(cls, name, make) or installed
                break
        return installed

    @staticmethod
    def state_name_for_method(name):
        """Returns the state key a generator method speaks, or None.

        Handles both shapes: _generate_state_checked (47 and newer) and
        _generateCheckedState (46).
        """
        if not name or not name.startswith("_generate"):
            return None
        base = name[len("_generate"):]
        if base.startswith("_state_"):
            base = base[len("_state_"):]
        elif base.endswith("State"):
            base = base[:-len("State")]
        else:
            return None
        if not base:
            return None
        return re.sub(r"(?<!^)(?=[A-Z])", "_", base).lower()

    def _install_state_speech(self):
        try:
            from orca import speech_generator
        except Exception:
            return False
        installed = False
        for cls in self._generator_classes(speech_generator):
            for name in list(cls.__dict__):
                state_name = self.state_name_for_method(name)
                if not state_name or not name.startswith("_generate"):
                    continue

                def make(original, state_name=state_name):
                    def state(instance, obj, *args, **kwargs):
                        if self._safe(self.hooks.state_speech_suppressed, state_name, obj):
                            return []
                        return original(instance, obj, *args, **kwargs)

                    return state

                installed = self._replace(cls, name, make) or installed
        return installed

    # -- lifecycle -------------------------------------------------------
    def install(self, shortcuts=None):
        """Installs every hook and returns the report."""
        self.report.version = orca_version()
        self.report.set("focus", self._install_focus())
        self.report.set("present", self._install_present())
        self.report.set("events", self._install_events())
        self.report.set("keys", self._install_keys())
        self.report.set("shortcuts", self.register_shortcuts(shortcuts or []))
        self.report.set("role speech", self._install_role_speech())
        self.report.set("state speech", self._install_state_speech())
        if not self.report.supported:
            self.report.note(
                "this release supports %s; some features may not work"
                % supported_version_text())
        if self.report.missing():
            self.report.note("features that could not be installed are listed above")
        return self.report

    def uninstall(self):
        """Removes every hook and shortcut, restoring Orca's own methods."""
        self._remove_commands()
        for patch in reversed(self._patches):
            patch.restore()
        self._patches = []


def state_name_for_method(name):
    """Returns the state key a generator method speaks, or None."""
    return Bridge.state_name_for_method(name)


# ---------------------------------------------------------------------------
# Key event accessors. The attribute names changed in Orca 47; these helpers
# read whichever names the running release uses.
# ---------------------------------------------------------------------------


def _value(event, *names):
    for name in names:
        try:
            value = getattr(event, name, None)
        except Exception:
            value = None
        if value is None:
            continue
        try:
            return value() if callable(value) else value
        except Exception:
            continue
    return None


def key_is_pressed(event):
    pressed = _value(event, "is_pressed_key", "isPressedKey")
    return True if pressed is None else bool(pressed)


def key_is_modifier(event):
    return bool(_value(event, "is_modifier_key", "isModifierKey"))


def key_name(event):
    return _value(event, "keyval_name", "event_string", "get_key_name") or ""


def key_modifiers(event):
    return int(_value(event, "modifiers") or 0)


def key_click_count(event):
    try:
        return int(_value(event, "get_click_count", "getClickCount") or 1)
    except Exception:
        return 1
