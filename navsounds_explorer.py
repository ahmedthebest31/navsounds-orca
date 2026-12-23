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

import navsounds_core as core  # noqa: E402

# اسم الدور بالعربي زي ما أوركا بتنطقه
ROLE_NAMES_AR = {
    "push_button": "زر",
    "toggle_button": "زر تبديل",
    "button": "زر",
    "check_box": "خانة اختيار",
    "radio_button": "زر اختيار",
    "combo_box": "قائمة منسدلة",
    "link": "رابط",
    "heading": "عنوان",
    "list_item": "عنصر قائمة",
    "tree_item": "عنصر شجرة",
    "menu_item": "عنصر قائمة",
    "check_menu_item": "عنصر قائمة عليه علامة",
    "radio_menu_item": "عنصر قائمة اختيار",
    "page_tab": "تبويب",
    "table": "جدول",
    "table_cell": "خلية جدول",
    "slider": "شريط تمرير",
    "spin_button": "حقل رقمي",
    "entry": "حقل كتابة",
    "password_text": "حقل كلمة سر",
    "terminal": "طرفية",
    "text": "نص",
    "static": "نص ثابت",
    "paragraph": "فقرة",
    "icon": "أيقونة",
    "dialog": "نافذة حوار",
    "alert": "تنبيه",
    "status_bar": "شريط حالة",
    "progress_bar": "شريط تقدم",
    "tool_tip": "تلميح",
    "editbar": "شريط تحرير",
    "tree": "شجرة",
    "column_header": "رأس عمود",
    "table_row": "صف جدول",
    "row_header": "رأس صف",
    "push_button_menu": "زر بقائمة",
    "tearoff_menu_item": "عنصر قائمة منفصل",
    "tree_table": "جدول شجرة",
    "document_frame": "مستند",
    "document_web": "صفحة ويب",
    "document_text": "مستند نصي",
    "document_email": "رسالة بريد",
    "document_presentation": "عرض تقديمي",
    "document_spreadsheet": "جدول بيانات",
}

STATE_NAMES_AR = {
    "checked": "معلّم عليه",
    "pressed": "مضغوط",
    "selected": "مختار",
    "focused": "عليه التركيز",
    "halfchecked": "معلّم نص",
    "expanded": "مفتوح",
    "collapsed": "مقفول",
    "haspopup": "بتفتح قائمة",
    "readonly": "قراءة فقط",
    "required": "مطلوب",
    "protected": "محمي",
    "unavailable": "مش متاح",
    "invalidentry": "إدخال غلط",
    "visited": "رابط مزار",
}

# الحالات اللي بتغلب الدور، وبنعرضها هنا عشان يسمعها
STATE_ROWS = (
    "checked", "pressed", "selected", "focused", "halfchecked",
    "expanded", "collapsed", "haspopup", "readonly", "required",
    "protected", "unavailable", "invalidentry", "visited",
)


class Explorer(Gtk.Window):
    def __init__(self):
        super().__init__(title="استكشاف الأصوات - Navigation Sound Effects")
        self.set_default_size(620, 460)
        self.config = core.load_config()
        self.engine = core.SoundEngine(config=self.config)
        self.rows = []
        self._timer = None
        self._pack = self.config.get("nav_pack", "default")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(10)
        self.add(box)

        self.intro = Gtk.Label(
            label="لف بالقائمة بسهم فوق وتحت. هتسمع اسم الدور، وبعده الصوت "
                  "اللي بيتشغّل له في الحزمة. Enter يعيد الصوت.")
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
        pack_label = Gtk.Label(label="الحزمة:")
        pack_label.set_mnemonic_widget(self.pack_combo)
        pack_row.pack_start(pack_label, False, False, 0)
        pack_row.pack_start(self.pack_combo, True, True, 0)
        box.pack_start(pack_row, False, False, 0)

        self.store = Gtk.ListStore(str)
        self.view = Gtk.TreeView(model=self.store)
        self.view.set_headers_visible(False)
        renderer = Gtk.CellRendererText()
        column = Gtk.TreeViewColumn("الدور", renderer, text=0)
        self.view.append_column(column)
        self.view.connect("cursor-changed", self.on_cursor_changed)
        self.view.connect("row-activated", self.on_row_activated)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.add(self.view)
        box.pack_start(scroller, True, True, 0)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.replay = Gtk.Button(label="أعد الصوت")
        self.replay.connect("clicked", self.on_row_activated)
        buttons.pack_start(self.replay, False, False, 0)
        close = Gtk.Button(label="اقفل")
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
            arabic = ROLE_NAMES_AR.get(role, role)
            if name:
                text = "%s: بيشغّل صوت %s" % (arabic, name)
            else:
                text = "%s: مفيش صوت في الحزمة دي" % arabic
            self.rows.append((text, role, set(), name))
            self.store.append([text])

        for state in STATE_ROWS:
            name = core.sound_for("", {state}, available)
            arabic = STATE_NAMES_AR.get(state, state)
            if name:
                text = "حالة %s: بيشغّل صوت %s" % (arabic, name)
            else:
                text = "حالة %s: مفيش صوت في الحزمة دي" % arabic
            self.rows.append((text, "", {state}, name))
            self.store.append([text])

        count = len(self.rows)
        with_sound = sum(1 for row in self.rows if row[3])
        self.status.set_text(
            "الحزمة %s: %d دور وحالة، منهم %d ليهم صوت و%d ساكتين."
            % (core.pack_title("nav", self._pack), count, with_sound, count - with_sound))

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
