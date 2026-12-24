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

"""Tests for the settings window. They need a display and skip without one.

Run them headless with: xvfb-run -a python3 -m unittest discover -s tests
"""

import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, __file__.rsplit("/", 2)[0])


def display_available():
    """True only when a window can really be created here."""
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk

        if not Gtk.init_check(sys.argv):
            return False
        probe = Gtk.Window()
        probe.destroy()
        return True
    except Exception:
        return False


HAVE_DISPLAY = display_available()


@unittest.skipUnless(HAVE_DISPLAY, "needs a display; run under xvfb-run")
class SettingsWindowTests(unittest.TestCase):
    def setUp(self):
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk

        self.Gtk = Gtk
        self.tmp = tempfile.mkdtemp(prefix="navsounds-ui-")
        self._env = {key: os.environ.get(key) for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME")}
        os.environ["XDG_CONFIG_HOME"] = self.tmp
        os.environ["XDG_CACHE_HOME"] = os.path.join(self.tmp, "cache")
        folder = pathlib.Path(self.tmp, "navsounds-orca")
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "config.json", "w", encoding="utf-8") as handle:
            json.dump({"typing_sounds": True, "mouse_sounds": False}, handle)
        sys.modules.pop("navsounds_settings", None)
        sys.modules.pop("navsounds_core", None)
        import navsounds_settings

        self.module = navsounds_settings
        self.window = navsounds_settings.SettingsWindow()
        self.window.window.show_all()
        self.pump()

    def tearDown(self):
        try:
            self.window.window.destroy()
        except Exception:
            pass
        self.pump()
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def pump(self):
        for _ in range(10):
            self.Gtk.main_iteration_do(False)

    def test_typing_options_hide_when_typing_is_off(self):
        self.assertTrue(all(widget.get_visible() for widget in self.window._typing_widgets()))
        self.window.typing_check.set_active(False)
        self.pump()
        self.assertFalse(any(widget.get_visible() for widget in self.window._typing_widgets()))
        self.window.typing_check.set_active(True)
        self.pump()
        self.assertTrue(all(widget.get_visible() for widget in self.window._typing_widgets()))

    def test_mouse_delay_follows_the_mouse_switch(self):
        self.assertFalse(self.window.mouse_delay.get_sensitive())
        self.window.mouse_check.set_active(True)
        self.pump()
        self.assertTrue(self.window.mouse_delay.get_sensitive())
        self.assertTrue(self.window.mouse_delay_label.get_sensitive())

    def test_store_and_folder_buttons_exist(self):
        for button in (self.window.store_button, self.window.themes_button,
                       self.window.bundled_button):
            self.assertTrue(button.get_visible())
        self.assertIn("navsounds/store", self.module.STORE_URL)

    def test_saved_values_come_back_from_the_widgets(self):
        self.window.typing_check.set_active(False)
        self.window.mouse_check.set_active(True)
        self.window.roles_check.set_active(True)
        self.window.states_check.set_active(False)
        self.pump()
        config = self.window.collect()
        self.assertFalse(config["typing_sounds"])
        self.assertTrue(config["mouse_sounds"])
        self.assertTrue(config["say_roles"])
        self.assertFalse(config["say_states"])

    def test_the_language_option_switches_the_window_over(self):
        import navsounds_strings as strings

        self.assertEqual(self.window.language_combo.get_model()[0][0],
                         strings.text("settings.language_auto"))
        self.window.language_combo.set_active(2)   # Arabic
        self.pump()
        self.assertEqual(strings.language(), "ar")
        self.assertEqual(self.window.master_check.get_label(),
                         "الأصوات مفعّلة (المفتاح الرئيسي)")
        self.window.language_combo.set_active(1)   # English
        self.pump()
        self.assertEqual(strings.language(), "en")
        self.assertEqual(self.window.master_check.get_label(),
                         "Sounds are on (master switch)")
        self.assertEqual(self.window.collect()["language"], "en")

    def test_arabic_is_written_right_to_left(self):
        from gi.repository import Gtk

        self.window.language_combo.set_active(2)
        self.pump()
        self.assertEqual(self.window.window.get_direction(),
                         Gtk.TextDirection.RTL)
        self.window.language_combo.set_active(1)
        self.pump()
        self.assertEqual(self.window.window.get_direction(),
                         Gtk.TextDirection.LTR)

    def test_mouse_delay_range_matches_the_original(self):
        adjustment = self.window.mouse_delay.get_adjustment()
        self.assertEqual(adjustment.get_lower(), 50)
        self.assertEqual(adjustment.get_upper(), 2000)


if __name__ == "__main__":
    unittest.main()
