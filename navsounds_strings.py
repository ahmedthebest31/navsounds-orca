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

"""Every user-facing string in one place.

The names here are the ones NVDA uses, so someone coming from the Windows
add-on hears the same words: "check box", "edit", "tree view item", not this
port's own vocabulary.

Nothing outside this file should hold a user-facing literal. The code asks for
a key, so a language layer can be added later by adding one dictionary to
LANGUAGES and setting LANGUAGE, without touching a single call site.
"""

LANGUAGE = "en"

ROLES = {
	"push_button": "button",
	"toggle_button": "toggle button",
	"button": "button",
	"check_box": "check box",
	"radio_button": "radio button",
	"combo_box": "combo box",
	"link": "link",
	"visited": "visited link",
	"heading": "heading",
	"list_item": "list item",
	"tree_item": "tree view item",
	"menu_item": "menu item",
	"check_menu_item": "check menu item",
	"radio_menu_item": "radio menu item",
	"page_tab": "page tab",
	"table": "table",
	"table_cell": "table cell",
	"slider": "slider",
	"spin_button": "spin button",
	"entry": "edit",
	"password_text": "password edit",
	"terminal": "terminal",
	"text": "text",
	"static": "text",
	"paragraph": "paragraph",
	"icon": "icon",
	"dialog": "dialog",
	"alert": "alert",
	"status_bar": "status bar",
	"progress_bar": "progress bar",
	"tool_tip": "tool tip",
	"editbar": "edit bar",
	"tree": "tree view",
	"column_header": "column header",
	"table_row": "table row",
	"row_header": "row header",
	"push_button_menu": "button menu",
	"tearoff_menu_item": "tear off menu item",
	"tree_table": "tree table",
	"document_frame": "document",
	"document_web": "document",
	"document_text": "document",
	"document_email": "document",
	"document_presentation": "document",
	"document_spreadsheet": "document",
}

STATES = {
	"checked": "checked",
	"not_checked": "not checked",
	"pressed": "pressed",
	"not_pressed": "not pressed",
	"half_pressed": "half pressed",
	"expanded": "expanded",
	"collapsed": "collapsed",
	"selected": "selected",
	"not_selected": "not selected",
	"focused": "focused",
	"focusable": "focusable",
	"editable": "editable",
	"read_only": "read only",
	"required": "required",
	"invalid_entry": "invalid entry",
	"unavailable": "unavailable",
	"visited": "visited",
	"has_popup": "has popup",
}

MESSAGES = {
	"settings.title": "Navigation Sound Effects for Orca, version {version}. Every change is saved to the settings file.",
	"settings.config_path": "Settings file: {path}",
	"settings.import": "Import a pack from a zip file",
	"settings.cancel": "Cancel",
	"settings.save": "Save",
	"settings.open": "Open",
	"settings.zip_files": "zip files",
	"settings.chooser_title": "Choose a sound pack zip file",
	"settings.section.elements": "Element sounds",
	"settings.master": "Sounds are on (master switch)",
	"settings.pack": "Sound pack:",
	"settings.preview": "Preview",
	"settings.element_sounds": "Play element sounds",
	"settings.arrow_sounds": "Arrow navigation sounds inside content",
	"settings.say_roles": "Say the role name with the sound",
	"settings.say_states": "Say the element state with the sound",
	"settings.store": "Open the sound store",
	"settings.themes_folder": "Open the imported packs folder",
	"settings.bundled_folder": "Open the bundled sounds folder",
	"settings.explorer": "Sound explorer: hear every role",
	"settings.volume": "Volume:",
	"settings.mouse": "Mouse hover sounds",
	"settings.mouse_delay": "Mouse sound delay (milliseconds):",
	"settings.section.typing": "Typing sounds",
	"settings.typing_sounds": "Play typing sounds",
	"settings.typing_pack": "Typing pack:",
	"settings.typing_text_only": "Typing sounds in text fields only",
	"settings.section.shortcut": "Shortcut",
	"settings.shortcut": "On and off shortcut:",
	"settings.double": "Pressing twice does:",
	"settings.double.typing": "Toggle the typing sounds (as NVDA does)",
	"settings.double.role": "Say the role of the current element",
	"settings.shortcut_note": "If you change the shortcut, close Orca and open it again (orca --replace) so it takes effect. Opening these settings from inside Orca: {settings}. Sound explorer from inside Orca: {explorer}.",
	"settings.imported_pack": "{title} (imported)",
	"settings.import_done": "Pack {name} was added with {count} sounds, for {kind}.",
	"settings.import_cleaned": " Metadata was removed from {count} files.",
	"settings.import_press_save": " Press Save.",
	"settings.kind.elements": "element sounds",
	"settings.kind.typing": "typing sounds",
	"settings.empty_pack": "This pack has no sounds.",
	"settings.empty_typing": "This typing pack has no sounds.",
	"settings.store_opened": "The sound store opened in the browser.",
	"settings.store_failed": "Cannot open the store. Address: {url}",
	"settings.themes_opened": "The imported packs folder opened.",
	"settings.bundled_opened": "The bundled sounds folder opened.",
	"settings.folder_failed": "Cannot open the folder: {error}",
	"settings.explorer_failed": "Cannot open the sound explorer: {error}",
	"settings.import_failed": "The import failed: {error}",
	"settings.ask_kind": "Does this pack hold element sounds or typing sounds?",
	"settings.ask_elements": "Element sounds",
	"settings.ask_typing": "Typing sounds",
	"settings.saved_status": "The settings were saved.",
	"settings.saved": "The settings were saved.\nElement sounds: {nav}\nTyping sounds: {typing}",
	"settings.save_failed_status": "Cannot write the settings file: {path}",
	"settings.save_failed": "Cannot write the settings file at:\n{path}\n\nThe file or the folder is probably not yours. Try this command in a terminal:\n{sudo}",
	"explorer.title": "Sound explorer - Navigation Sound Effects",
	"explorer.hint": "Move through the list with the up and down arrows. You hear the role name, then the sound the pack plays for it. Enter plays it again.",
	"explorer.pack": "Pack:",
	"explorer.column": "Role",
	"explorer.replay": "Play again",
	"explorer.close": "Close",
	"explorer.playing": "{name}: plays sound {sound}",
	"explorer.no_sound": "{name}: no sound in this pack",
	"explorer.state_playing": "State {name}: plays sound {sound}",
	"explorer.state_no_sound": "State {name}: no sound in this pack",
	"explorer.summary": "Pack {pack}: {total} roles and states, {with_sound} with a sound and {silent} silent.",
	"speak.elements_on": "Element sounds on",
	"speak.elements_off": "Element sounds off",
	"speak.typing_on": "Typing sounds on",
	"speak.typing_off": "Typing sounds off",
	"speak.no_element": "Cannot tell the current element",
	"speak.settings_missing": "The settings file is missing",
	"speak.explorer_missing": "The sound explorer file is missing",
	"speak.explorer_opened": "Sound explorer opened",
}

LANGUAGES = {"en": {"roles": ROLES, "states": STATES, "messages": MESSAGES}}


def _table(kind):
	"""The table for the active language, with English filling any gap."""
	base = LANGUAGES["en"][kind]
	chosen = LANGUAGES.get(LANGUAGE, LANGUAGES["en"]).get(kind, base)
	if chosen is base:
		return base
	merged = dict(base)
	merged.update(chosen)
	return merged


def role(key, fallback=None):
	"""The NVDA name of a role, or the key itself when it has none."""
	table = _table("roles")
	if key in table:
		return table[key]
	return fallback if fallback is not None else key


def state(key, fallback=None):
	"""The NVDA name of a state, or the key with its underscores opened."""
	table = _table("states")
	if key in table:
		return table[key]
	if fallback is not None:
		return fallback
	return (key or "").replace("_", " ")


def text(key, **fields):
	"""A message for the active language, with its fields filled in."""
	template = _table("messages").get(key, key)
	if not fields:
		return template
	try:
		return template.format(**fields)
	except (KeyError, IndexError):
		return template
