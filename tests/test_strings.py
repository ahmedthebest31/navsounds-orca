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

"""Tests for the language layer.

What has to hold: the two languages carry exactly the same keys, the fields in
a message survive translation, the English wording is the one NVDA uses, and
the desktop's own language picks the language unless the settings say
otherwise.
"""

import os
import re
import string
import sys
import unittest

sys.path.insert(0, __file__.rsplit("/", 2)[0])

import navsounds_strings as strings  # noqa: E402

FIELDS = re.compile(r"\{(\w+)\}")


class TablesTest(unittest.TestCase):
    def tearDown(self):
        strings.set_language("en")

    def test_both_languages_have_the_same_keys(self):
        for kind in ("roles", "states", "messages"):
            english = set(strings.LANGUAGES["en"][kind])
            arabic = set(strings.LANGUAGES["ar"][kind])
            self.assertEqual(english - arabic, set(), "missing in Arabic: %s" % kind)
            self.assertEqual(arabic - english, set(), "missing in English: %s" % kind)

    def test_no_string_is_empty(self):
        for language in ("en", "ar"):
            for kind in ("roles", "states", "messages"):
                for key, value in strings.LANGUAGES[language][kind].items():
                    self.assertTrue(value.strip(), "%s %s %s" % (language, kind, key))

    def test_a_message_keeps_its_fields_in_every_language(self):
        english = strings.LANGUAGES["en"]["messages"]
        for key, template in english.items():
            wanted = sorted(FIELDS.findall(template))
            for language in ("ar",):
                other = strings.LANGUAGES[language]["messages"][key]
                self.assertEqual(sorted(FIELDS.findall(other)), wanted, key)

    def test_the_english_names_are_the_ones_nvda_uses(self):
        expected = {
            "push_button": "button",
            "check_box": "check box",
            "entry": "edit",
            "tree_item": "tree view item",
            "page_tab": "page tab",
            "combo_box": "combo box",
        }
        for key, name in expected.items():
            self.assertEqual(strings.role(key), name)

    def test_the_english_states_are_the_ones_nvda_uses(self):
        expected = {
            "checked": "checked",
            "not_checked": "not checked",
            "read_only": "read only",
            "has_popup": "has popup",
        }
        for key, name in expected.items():
            self.assertEqual(strings.state(key), name)


class LanguageChoiceTest(unittest.TestCase):
    def setUp(self):
        self._env = {name: os.environ.get(name) for name in
                     ("LANG", "LC_ALL", "LC_MESSAGES", "LANGUAGE")}
        for name in self._env:
            os.environ.pop(name, None)

    def tearDown(self):
        for name, value in self._env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        strings.set_language("en")

    def test_an_arabic_desktop_picks_arabic(self):
        os.environ["LANG"] = "ar_EG.UTF-8"
        self.assertEqual(strings.system_language(), "ar")
        self.assertEqual(strings.resolve("auto"), "ar")

    def test_any_other_desktop_picks_english(self):
        os.environ["LANG"] = "de_DE.UTF-8"
        self.assertEqual(strings.system_language(), "en")

    def test_an_unset_locale_picks_english(self):
        os.environ["LANG"] = ""
        self.assertEqual(strings.system_language(), "en")

    def test_lc_all_wins_over_lang(self):
        os.environ["LANG"] = "ar_EG.UTF-8"
        os.environ["LC_ALL"] = "en_US.UTF-8"
        self.assertEqual(strings.system_language(), "en")

    def test_a_language_list_is_read_from_its_first_entry(self):
        os.environ["LANGUAGE"] = "ar:en"
        self.assertEqual(strings.system_language(), "ar")

    def test_a_named_language_overrides_the_desktop(self):
        os.environ["LANG"] = "ar_EG.UTF-8"
        self.assertEqual(strings.resolve("en"), "en")
        self.assertEqual(strings.resolve("ar"), "ar")

    def test_an_unknown_choice_follows_the_desktop(self):
        os.environ["LANG"] = "ar_EG.UTF-8"
        self.assertEqual(strings.resolve("klingon"), "ar")
        self.assertEqual(strings.resolve(None), "ar")

    def test_setting_the_language_changes_what_is_returned(self):
        strings.set_language("ar")
        self.assertTrue(strings.is_rtl())
        self.assertEqual(strings.role("check_box"), "مربع تحديد")
        self.assertEqual(strings.text("speak.elements_on"), "أصوات العناصر مفعّلة")
        strings.set_language("en")
        self.assertFalse(strings.is_rtl())
        self.assertEqual(strings.role("check_box"), "check box")

    def test_a_message_fills_its_fields(self):
        strings.set_language("en")
        self.assertEqual(
            strings.text("settings.config_path", path="/tmp/x"),
            "Settings file: /tmp/x")
        strings.set_language("ar")
        self.assertEqual(
            strings.text("settings.config_path", path="/tmp/x"),
            "ملف الإعدادات: /tmp/x")

    def test_an_unknown_key_comes_back_as_itself(self):
        self.assertEqual(strings.text("no.such.key"), "no.such.key")
        self.assertEqual(strings.role("no_such_role"), "no_such_role")


if __name__ == "__main__":
    unittest.main()
