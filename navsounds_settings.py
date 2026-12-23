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

"""نافذة إعدادات أصوات التنقل. عربي، من اليمين للشمال."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import navsounds_core as core
import navsounds_strings as strings  # noqa: E402

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

# نفس صفحة المتجر اللي في إضافة NVDA.
STORE_URL = "https://ahmedthebest31.github.io/navsounds/store/"


def pack_label(pack):
    if pack["builtin"]:
        return pack["title"]
    return strings.text("settings.imported_pack", title=pack["title"])



def import_message(name, count, kind, cleaned):
    """السطر اللي بيظهر بعد الاستيراد: الحزمة، وعدد الأصوات، والميتاداتا اللي اتشالت."""
    what = strings.text("settings.kind.elements" if kind == "nav" else "settings.kind.typing")
    message = strings.text("settings.import_done", name=name, count=count, kind=what)
    if cleaned:
        message += strings.text("settings.import_cleaned", count=cleaned)
    return message + strings.text("settings.import_press_save")

class SettingsWindow(object):
    def __init__(self):
        self.config = core.load_config()
        self.engine = core.SoundEngine(self.config)

        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        self.window = Gtk.Window(title="Navigation Sound Effects")
        self.window.set_default_size(620, 760)
        self.window.set_border_width(12)
        self.window.connect("destroy", self._on_destroy)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_margin_start(8)
        outer.set_margin_end(8)
        self.window.add(outer)

        title = Gtk.Label()
        title.set_markup("<b>Navigation Sound Effects</b>")
        outer.pack_start(title, False, False, 0)

        note = Gtk.Label(
            label=strings.text("settings.title", version=core.VERSION))
        note.set_line_wrap(True)
        note.set_xalign(0)
        outer.pack_start(note, False, False, 0)

        outer.pack_start(self._build_elements(), False, False, 0)
        outer.pack_start(self._build_typing(), False, False, 0)
        outer.pack_start(self._build_shortcut(), False, False, 0)

        self.status = Gtk.Label(label="")
        self.status.set_xalign(0)
        self.status.set_line_wrap(True)
        outer.pack_start(self.status, False, False, 0)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.import_button = Gtk.Button(label=strings.text("settings.import"))
        self.import_button.connect("clicked", self.on_import)
        buttons.pack_start(self.import_button, False, False, 0)

        cancel = Gtk.Button(label=strings.text("settings.cancel"))
        cancel.connect("clicked", lambda *_: self.window.destroy())
        buttons.pack_end(cancel, False, False, 0)

        self.save_button = Gtk.Button(label=strings.text("settings.save"))
        self.save_button.connect("clicked", self.on_save)
        self.save_button.set_can_default(True)
        buttons.pack_end(self.save_button, False, False, 0)
        outer.pack_end(buttons, False, False, 0)

        # إنتر بيحفظ، Escape بيقفل. من غير كده المفتاحين مالهمش أي معنى في النافذة.
        self.window.set_default(self.save_button)
        self.save_button.grab_default()
        self.window.connect("key-press-event", self.on_key)

        self.refresh_packs()
        self._apply_conditional_state()
        self.say_where = Gtk.Label(label=strings.text("settings.config_path", path=core.config_path()))
        self.say_where.set_xalign(0)
        self.say_where.set_line_wrap(True)
        self.say_where.set_selectable(True)
        outer.pack_start(self.say_where, False, False, 0)

    def _on_destroy(self, *_):
        # Gtk.main_quit بيعمل تحذير لو مفيش دورة أحداث شغالة (زي --selftest)
        try:
            if Gtk.main_level() > 0:
                Gtk.main_quit()
        except Exception:
            pass

    @staticmethod
    def labelled(grid, text, row, widget):
        """عنوان جنب العنصر، مربوط بيه عشان أوركا تقرا اسم الإعداد نفسه."""
        label = Gtk.Label(label=text, xalign=0)
        try:
            label.set_mnemonic_widget(widget)
        except Exception:
            pass
        grid.attach(label, 0, row, 1, 1)
        grid.attach(widget, 1, row, 1, 1)
        return label

    # -- بناء الأجزاء -----------------------------------------------------
    def _build_elements(self):
        frame = Gtk.Frame(label=strings.text("settings.section.elements"))
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, border_width=8)
        frame.add(grid)
        row = 0

        self.master_check = Gtk.CheckButton(
            label=strings.text("settings.master"))
        self.master_check.set_active(self.config.get("enabled", True))
        grid.attach(self.master_check, 0, row, 3, 1)
        row += 1

        self.nav_combo = Gtk.ComboBoxText()
        self.labelled(grid, strings.text("settings.pack"), row, self.nav_combo)
        preview = Gtk.Button(label=strings.text("settings.preview"))
        preview.connect("clicked", self.on_preview_nav)
        grid.attach(preview, 2, row, 1, 1)
        row += 1

        self.element_check = Gtk.CheckButton(label=strings.text("settings.element_sounds"))
        self.element_check.set_active(self.config["element_sounds"])
        grid.attach(self.element_check, 0, row, 3, 1)
        row += 1

        self.arrow_check = Gtk.CheckButton(
            label=strings.text("settings.arrow_sounds"))
        self.arrow_check.set_active(self.config["arrow_nav_sounds"])
        grid.attach(self.arrow_check, 0, row, 3, 1)
        row += 1

        self.roles_check = Gtk.CheckButton(
            label=strings.text("settings.say_roles"))
        self.roles_check.set_active(self.config["say_roles"])
        grid.attach(self.roles_check, 0, row, 3, 1)
        row += 1

        self.states_check = Gtk.CheckButton(
            label=strings.text("settings.say_states"))
        self.states_check.set_active(self.config["say_states"])
        grid.attach(self.states_check, 0, row, 3, 1)
        row += 1

        links = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.store_button = Gtk.Button(label=strings.text("settings.store"))
        self.store_button.connect("clicked", self.on_open_store)
        links.pack_start(self.store_button, False, False, 0)
        self.themes_button = Gtk.Button(label=strings.text("settings.themes_folder"))
        self.themes_button.connect("clicked", self.on_open_themes)
        links.pack_start(self.themes_button, False, False, 0)
        self.bundled_button = Gtk.Button(label=strings.text("settings.bundled_folder"))
        self.bundled_button.connect("clicked", self.on_open_bundled)
        links.pack_start(self.bundled_button, False, False, 0)
        grid.attach(links, 0, row, 3, 1)
        row += 1

        self.explore_button = Gtk.Button(label=strings.text("settings.explorer"))
        self.explore_button.connect("clicked", self.on_explore)
        grid.attach(self.explore_button, 0, row, 3, 1)
        row += 1

        self.volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        self.volume.set_value(self.config["volume"])
        self.volume.set_hexpand(True)
        self.volume.set_draw_value(True)
        self.labelled(grid, strings.text("settings.volume"), row, self.volume)
        row += 1

        self.mouse_check = Gtk.CheckButton(label=strings.text("settings.mouse"))
        self.mouse_check.set_active(self.config["mouse_sounds"])
        self.mouse_check.connect("toggled", self.on_mouse_toggled)
        grid.attach(self.mouse_check, 0, row, 3, 1)
        row += 1

        self.mouse_delay = Gtk.SpinButton.new_with_range(50, 2000, 50)
        self.mouse_delay.set_value(self.config["mouse_delay_ms"])
        self.mouse_delay_label = self.labelled(
            grid, strings.text("settings.mouse_delay"), row, self.mouse_delay)
        return frame

    def _build_typing(self):
        frame = Gtk.Frame(label=strings.text("settings.section.typing"))
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, border_width=8)
        frame.add(grid)
        row = 0

        self.typing_check = Gtk.CheckButton(label=strings.text("settings.typing_sounds"))
        self.typing_check.set_active(self.config["typing_sounds"])
        self.typing_check.connect("toggled", self.on_typing_toggled)
        grid.attach(self.typing_check, 0, row, 3, 1)
        row += 1

        self.typing_combo = Gtk.ComboBoxText()
        self.typing_label = self.labelled(grid, strings.text("settings.typing_pack"), row, self.typing_combo)
        self.typing_preview = Gtk.Button(label=strings.text("settings.preview"))
        self.typing_preview.connect("clicked", self.on_preview_typing)
        grid.attach(self.typing_preview, 2, row, 1, 1)
        row += 1

        self.only_text_check = Gtk.CheckButton(
            label=strings.text("settings.typing_text_only"))
        self.only_text_check.set_active(self.config["typing_only_in_text"])
        grid.attach(self.only_text_check, 0, row, 3, 1)
        row += 1

        return frame

    def _typing_widgets(self):
        return (self.typing_label, self.typing_combo, self.typing_preview,
                self.only_text_check)

    def _apply_conditional_state(self):
        """يخفي أو يعطّل اللي مالوش لازمة، زي لوحة NVDA بالظبط."""
        typing_on = self.typing_check.get_active()
        for widget in self._typing_widgets():
            widget.set_visible(typing_on)
        mouse_on = self.mouse_check.get_active()
        for widget in (self.mouse_delay_label, self.mouse_delay):
            widget.set_sensitive(mouse_on)

    def on_typing_toggled(self, *_):
        self._apply_conditional_state()

    def on_mouse_toggled(self, *_):
        self._apply_conditional_state()

    def _build_shortcut(self):
        frame = Gtk.Frame(label=strings.text("settings.section.shortcut"))
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, border_width=8)
        frame.add(grid)

        self.shortcut_combo = Gtk.ComboBoxText()
        self.shortcut_order = [
            key for key in core.SHORTCUTS if key != core.EXPLORER_SHORTCUT]
        for key in self.shortcut_order:
            self.shortcut_combo.append_text(core.SHORTCUTS[key]["text_ar"])
        self.labelled(grid, strings.text("settings.shortcut"), 0, self.shortcut_combo)

        self.double_combo = Gtk.ComboBoxText()
        self.double_combo.append_text(strings.text("settings.double.typing"))
        self.double_combo.append_text(strings.text("settings.double.role"))
        self.labelled(grid, strings.text("settings.double"), 1, self.double_combo)

        hint = Gtk.Label(
            label=strings.text(
                "settings.shortcut_note",
                settings=core.SHORTCUTS[core.SETTINGS_SHORTCUT]["text"],
                explorer=core.SHORTCUTS[core.EXPLORER_SHORTCUT]["text"],
            ))
        hint.set_line_wrap(True)
        hint.set_xalign(0)
        hint.set_max_width_chars(58)
        grid.attach(hint, 0, 2, 2, 1)
        return frame

    # -- الحزم ------------------------------------------------------------
    def refresh_packs(self):
        self.nav_combo.remove_all()
        self.nav_order = []
        for pack in core.list_packs("nav"):
            self.nav_combo.append_text(pack_label(pack))
            self.nav_order.append(pack["name"])
        if self.config["nav_pack"] in self.nav_order:
            self.nav_combo.set_active(self.nav_order.index(self.config["nav_pack"]))
        elif self.nav_order:
            self.nav_combo.set_active(0)

        self.typing_combo.remove_all()
        self.typing_order = []
        for pack in core.list_packs("typing"):
            self.typing_combo.append_text(pack_label(pack))
            self.typing_order.append(pack["name"])
        if self.config["typing_pack"] in self.typing_order:
            self.typing_combo.set_active(self.typing_order.index(self.config["typing_pack"]))
        elif self.typing_order:
            self.typing_combo.set_active(0)

        for index, key in enumerate(self.shortcut_order):
            if key == self.config["toggle_shortcut"]:
                self.shortcut_combo.set_active(index)
                break
        else:
            self.shortcut_combo.set_active(0)

        self.double_combo.set_active(0 if self.config["double_press"] == "typing" else 1)

    def selected_nav_pack(self):
        index = self.nav_combo.get_active()
        if 0 <= index < len(self.nav_order):
            return self.nav_order[index]
        return self.config["nav_pack"]

    def selected_typing_pack(self):
        index = self.typing_combo.get_active()
        if 0 <= index < len(self.typing_order):
            return self.typing_order[index]
        return self.config["typing_pack"]

    # -- أفعال ------------------------------------------------------------
    def on_explore(self, *_):
        import subprocess
        import sys

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "navsounds_explorer.py")
        try:
            subprocess.Popen(
                [sys.executable, path],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception as error:
            self.message(strings.text("settings.explorer_failed", error=error), "error")
        return True

    def open_uri(self, uri, done, failed):
        """Opens a link or a folder with whatever the desktop uses."""
        try:
            from gi.repository import Gio

            Gio.AppInfo.launch_default_for_uri(uri, None)
            self.status.set_text(done)
            return True
        except Exception:
            pass
        try:
            import subprocess

            subprocess.Popen(
                ["xdg-open", uri],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
            self.status.set_text(done)
            return True
        except Exception:
            self.status.set_text(failed)
            return False

    def on_open_store(self, *_):
        self.open_uri(
            STORE_URL,
            strings.text("settings.store_opened"),
            strings.text("settings.store_failed", url=STORE_URL),
        )

    def on_open_themes(self, *_):
        path = core.user_packs_root()
        try:
            os.makedirs(path, exist_ok=True)
        except Exception:
            pass
        self.open_uri(
            "file://" + path,
            strings.text("settings.themes_opened"),
            strings.text("settings.folder_failed", error=path),
        )

    def on_open_bundled(self, *_):
        path = core.BUNDLED_PACKS
        self.open_uri(
            "file://" + path,
            strings.text("settings.bundled_opened"),
            strings.text("settings.folder_failed", error=path),
        )

    def on_preview_nav(self, *_):
        pack = core.resolve_pack_dir("nav", self.selected_nav_pack())
        sounds = core.sound_files(pack)
        for name in ("button", "link", "heading", "tab"):
            if name in sounds:
                self.engine.play_file(sounds[name])
                return
        for name in sorted(sounds):
            self.engine.play_file(sounds[name])
            return
        self.status.set_text(strings.text("settings.empty_pack"))

    def on_preview_typing(self, *_):
        pack = core.resolve_pack_dir("typing", self.selected_typing_pack())
        sounds = core.sound_files(pack)
        for name in sorted(sounds):
            self.engine.play_file(sounds[name])
            return
        self.status.set_text(strings.text("settings.empty_typing"))

    def on_import(self, *_):
        chooser = Gtk.FileChooserDialog(
            title=strings.text("settings.chooser_title"),
            transient_for=self.window,
            action=Gtk.FileChooserAction.OPEN)
        chooser.add_buttons(strings.text("settings.cancel"), Gtk.ResponseType.CANCEL,
                            strings.text("settings.open"), Gtk.ResponseType.ACCEPT)
        filter_zip = Gtk.FileFilter()
        filter_zip.set_name(strings.text("settings.zip_files"))
        filter_zip.add_pattern("*.zip")
        chooser.add_filter(filter_zip)
        response = chooser.run()
        path = chooser.get_filename()
        chooser.destroy()
        if response != Gtk.ResponseType.ACCEPT or not path:
            return
        kind = self._ask_kind()
        if kind is None:
            return
        try:
            name, count, real_kind, cleaned = core.import_pack(path, kind)
        except Exception as error:
            self.status.set_text(strings.text("settings.import_failed", error=error))
            return
        self.refresh_packs()
        order = self.nav_order if real_kind == "nav" else self.typing_order
        combo = self.nav_combo if real_kind == "nav" else self.typing_combo
        if name in order:
            combo.set_active(order.index(name))
        self.status.set_text(import_message(name, count, real_kind, cleaned))

    def _ask_kind(self):
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=strings.text("settings.ask_kind"))
        dialog.add_button(strings.text("settings.ask_elements"), 1)
        dialog.add_button(strings.text("settings.ask_typing"), 2)
        dialog.add_button(strings.text("settings.cancel"), Gtk.ResponseType.CANCEL)
        response = dialog.run()
        dialog.destroy()
        if response == 1:
            return "nav"
        if response == 2:
            return "typing"
        return None

    def collect(self):
        config = dict(self.config)
        config["nav_pack"] = self.selected_nav_pack()
        config["typing_pack"] = self.selected_typing_pack()
        config["enabled"] = self.master_check.get_active()
        config["element_sounds"] = self.element_check.get_active()
        config["arrow_nav_sounds"] = self.arrow_check.get_active()
        config["mouse_sounds"] = self.mouse_check.get_active()
        config["mouse_delay_ms"] = int(self.mouse_delay.get_value())
        config["typing_sounds"] = self.typing_check.get_active()
        config["typing_only_in_text"] = self.only_text_check.get_active()
        config["say_roles"] = self.roles_check.get_active()
        config["say_states"] = self.states_check.get_active()
        config["volume"] = int(self.volume.get_value())
        index = self.shortcut_combo.get_active()
        if 0 <= index < len(self.shortcut_order):
            config["toggle_shortcut"] = self.shortcut_order[index]
        config["double_press"] = "typing" if self.double_combo.get_active() == 0 else "role"
        return config

    def on_key(self, _widget, event):
        from gi.repository import Gdk

        try:
            if event.keyval == Gdk.KEY_Escape:
                self.window.destroy()
                return True
            control = event.state & Gdk.ModifierType.CONTROL_MASK
            if control and event.keyval in (Gdk.KEY_s, Gdk.KEY_S):
                self.on_save()
                return True
            if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self.on_save()
                return True
        except Exception:
            pass
        return False

    def message(self, text, kind="info"):
        """رسالة أوركا بتنطقها فعلاً، مش سطر في النافذة محدش بيسمعه."""
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            flags=0,
            message_type=(Gtk.MessageType.INFO if kind == "info"
                          else Gtk.MessageType.ERROR),
            buttons=Gtk.ButtonsType.OK,
            text=text)
        # بدون run(): النافذة بتظهر وأوركا بتنطقها، ومابتقفلش دورة الأحداث.
        dialog.connect("response", lambda d, _r: d.destroy())
        self._dialog = dialog
        dialog.show_all()

    def on_save(self, *_):
        config = self.collect()
        if core.save_config(config):
            self.config = core.normalize(config)
            self.engine.config = self.config
            self.engine.reload()
            self.status.set_text(strings.text("settings.saved_status"))
            self.message(strings.text(
                "settings.saved",
                nav=self.config["nav_pack"],
                typing=self.config["typing_pack"],
            ))
        else:
            path = core.config_path()
            self.status.set_text(strings.text("settings.save_failed_status", path=path))
            self.message(strings.text(
                "settings.save_failed",
                path=path,
                sudo='sudo chown -R "$USER" "%s"' % os.path.dirname(path),
            ), kind="error")

    def run(self):
        self.window.show_all()
        # التركيز يبدأ على قايمة حزم العناصر، فأوركا بتنطق الحزمة الحالية
        # أول ما النافذة تفتح، وده اللي بيوضح إنها بادئة على المحفوظ.
        try:
            self.nav_combo.grab_focus()
        except Exception:
            pass
        Gtk.main()


def main(argv):
    window = SettingsWindow()
    if "--selftest" in argv:
        window.window.show_all()
        window.window.destroy()
        return 0
    window.run()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
