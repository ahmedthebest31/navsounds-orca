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

"""استكشاف الأصوات: نافذة تسمع فيها صوت كل دور ودور في الحزمة.

الفكرة: خالد مش عارف يوصف الصوت الغلط بالكلام، فبنخليه يلف بالقائمة
بسهم فوق وتحت. أوركا بتنطق اسم الدور والصوت اللي بيتشغّل، وبعدها الصوت
نفسه بيتشغّل، فيقدر يقول: الزرار صح، اللينك غلط.

كل حاجة على الكيبورد: فوق وتحت للتنقل، Enter يعيد الصوت، Escape يقفل.
"""

import os
import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import navsounds_core as core
import navsounds_strings as strings  # noqa: E402

# اسم الدور بالعربي زي ما أوركا بتنطقه


# الحالات اللي بتغلب الدور، وبنعرضها هنا عشان يسمعها
STATE_ROWS = (
    "checked", "pressed", "selected", "focused", "halfchecked",
    "expanded", "collapsed", "haspopup", "readonly", "required",
    "protected", "unavailable", "invalidentry", "visited",
)


class Explorer(Gtk.Window):
    def __init__(self):
        # The language comes from the settings file, before any label exists.
        self.config = core.load_config()
        strings.set_language(self.config.get("language", strings.DEFAULT_CHOICE))
        direction = (Gtk.TextDirection.RTL if strings.is_rtl()
                     else Gtk.TextDirection.LTR)
        Gtk.Widget.set_default_direction(direction)
        super().__init__(title=strings.text("explorer.title"))
        self.set_direction(direction)
        self.set_default_size(620, 460)
        self.engine = core.SoundEngine(config=self.config)
        self.rows = []
        self._timer = None
        self._pack = self.config.get("nav_pack", "default")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(10)
        self.add(box)

        self.intro = Gtk.Label(label=strings.text("explorer.hint"))
        self.intro.set_line_wrap(True)
        self.intro.set_xalign(0)
        box.pack_start(self.intro, False, False, 0)

        pack_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.pack_combo = Gtk.ComboBoxText()
        for pack in core.list_packs("nav"):
            self.pack_combo.append(pack["name"], core.pack_title("nav", pack["name"]))
        index = 0
        for position, pack in enumerate(core.list_packs("nav")):
            if pack["name"] == self._pack:
                index = position
        self.pack_combo.set_active(index)
        self.pack_combo.connect("changed", self.on_pack_changed)
        pack_label = Gtk.Label(label=strings.text("explorer.pack"))
        pack_label.set_mnemonic_widget(self.pack_combo)
        pack_row.pack_start(pack_label, False, False, 0)
        pack_row.pack_start(self.pack_combo, True, True, 0)
        box.pack_start(pack_row, False, False, 0)

        self.store = Gtk.ListStore(str)
        self.view = Gtk.TreeView(model=self.store)
        self.view.set_headers_visible(False)
        renderer = Gtk.CellRendererText()
        column = Gtk.TreeViewColumn(strings.text("explorer.column"), renderer, text=0)
        self.view.append_column(column)
        self.view.connect("cursor-changed", self.on_cursor_changed)
        self.view.connect("row-activated", self.on_row_activated)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.add(self.view)
        box.pack_start(scroller, True, True, 0)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.replay = Gtk.Button(label=strings.text("explorer.replay"))
        self.replay.connect("clicked", self.on_row_activated)
        buttons.pack_start(self.replay, False, False, 0)
        close = Gtk.Button(label=strings.text("explorer.close"))
        close.connect("clicked", lambda *_: self.close())
        buttons.pack_end(close, False, False, 0)
        box.pack_start(buttons, False, False, 0)

        self.status = Gtk.Label(label="")
        self.status.set_xalign(0)
        box.pack_start(self.status, False, False, 0)

        self.connect("key-press-event", self.on_key)
        self.rebuild()
        self.show_all()
        self.view.grab_focus()

    # -- القائمة ---------------------------------------------------------

    def rebuild(self):
        self.store.clear()
        self.rows = []
        available = self.engine.nav_names

        for role in sorted(core.ROLE_SOUNDS):
            name = core.sound_for(role, set(), available)
            label = strings.role(role)
            if name:
                line = strings.text("explorer.playing", name=label, sound=name)
            else:
                line = strings.text("explorer.no_sound", name=label)
            self.rows.append((line, role, set(), name))
            self.store.append([line])

        for state in STATE_ROWS:
            name = core.sound_for("", {state}, available)
            label = strings.state(state)
            if name:
                line = strings.text("explorer.state_playing", name=label, sound=name)
            else:
                line = strings.text("explorer.state_no_sound", name=label)
            self.rows.append((line, "", {state}, name))
            self.store.append([line])

        count = len(self.rows)
        with_sound = sum(1 for row in self.rows if row[3])
        self.status.set_text(
            strings.text(
                "explorer.summary",
                pack=core.pack_title("nav", self._pack),
                total=count,
                with_sound=with_sound,
                silent=count - with_sound,
            ))

    def current_row(self):
        path, _column = self.view.get_cursor()
        if path is None:
            return None
        index = path.get_indices()[0]
        if 0 <= index < len(self.rows):
            return self.rows[index]
        return None

    def play_current(self):
        self._timer = None
        row = self.current_row()
        if row is None:
            return False
        _text, role, states, name = row
        if not name:
            return False
        return self.engine.play_name(name)

    def on_cursor_changed(self, *_):
        # بنستنى شوية لحد ما أوركا تخلص نطق السطر، وبعدها الصوت
        if self._timer is not None:
            GLib.source_remove(self._timer)
        self._timer = GLib.timeout_add(700, self.play_current)

    def on_row_activated(self, *_):
        self.play_current()
        return True

    def on_pack_changed(self, *_):
        index = self.pack_combo.get_active()
        packs = core.list_packs("nav")
        if 0 <= index < len(packs):
            self._pack = packs[index]["name"]
            self.config["nav_pack"] = self._pack
            self.engine.config["nav_pack"] = self._pack
            self.engine.reload()
            self.rebuild()
        return True

    def on_key(self, _widget, event):
        from gi.repository import Gdk

        if event.keyval == Gdk.KEY_Escape:
            self.close()
            return True
        return False


def main(argv):
    app = Explorer()
    app.connect("destroy", Gtk.main_quit)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
