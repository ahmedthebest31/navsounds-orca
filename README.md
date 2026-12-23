# Navigation Sound Effects for Orca

The [Orca](https://help.gnome.org/users/orca/stable/) screen reader port of
[Navigation Sound Effects](https://github.com/ahmedthebest31/navsounds), the
NVDA add-on by Ahmed Samy. Every element you move to plays a sound for its
role and state, typing plays a keyboard sound, and the whole thing is switched
on and off with one shortcut.

This is the Linux side of the same add-on, with the same sounds, the same
default packs and the same behaviour.

## Status

Early. The first release targets Orca 46 to 51 on Linux with X11 or Wayland.
Orca 52 is not supported yet: it moved shortcuts into its command system and
made the focus manager arguments keyword-only, and that work is not done here.

The typing sounds and the on/off shortcut depend on Orca internals that changed
several times between 46 and 51. The add-on detects what the running Orca
offers, installs what it can, and writes exactly what it found to its log, so a
missing feature is visible instead of silent.

## Requirements

- Orca 46 to 51, installed and working.
- Python 3.8 or newer (Orca brings it).
- One audio player: `paplay` (pulseaudio-utils), `pw-play` (pipewire),
  `aplay` (alsa-utils), `play` (sox) or `ffplay` (ffmpeg).
- `python3-gi`, GTK 3 and Atspi for the settings window and the doctor.

## Installation

```sh
cd navsounds-orca
bash install.sh
orca --replace
```

`install.sh` copies the add-on to `~/.local/share/orca/navsounds-orca`, adds one
line to `~/.local/share/orca/orca-customizations.py` (with a backup first),
and creates `navsounds-settings` and `navsounds-explorer` in `~/.local/bin`
plus a menu entry.

It never deletes anything of yours: it replaces only its own folder, and
removes only its own line from the customizations file. Missing helper packages
are reported with the exact command; `bash install.sh install --install-deps`
installs them on request.

```sh
bash install.sh status     # what is installed, and which Orca
bash install.sh remove     # uninstall; your settings and imported packs stay
bash install.sh doctor     # full check, including the Orca version
```

## Settings

`Insert+Shift+S` opens the settings window, or run `navsounds-settings`.
Everything is saved to `~/.config/navsounds-orca/config.json`.

- Sound pack for elements and sound pack for typing.
- Volume.
- Say element roles: off by default, so the role name is not spoken when the
  element has a sound.
- Say element states: on by default.
- Typing sounds in text fields only.
- Mouse hover sounds and their delay (X11 only).
- Object sounds, arrow-key sounds, typing sounds, and a master switch.
- Import a sound pack from a zip file.
- Sound explorer (`Insert+Alt+L`): plays every role's sound by name, so you can
  tell which sound is wrong.

## Shortcuts

- `Insert+Shift+M` once: turns the element sounds off or on. Typing keeps
  working.
- `Insert+Shift+M` twice: turns the typing sounds off or on.
- `Insert+Shift+S`: settings.
- `Insert+Alt+L`: sound explorer.

All of them are ordinary Orca commands, so they can be rebound in Orca's
keyboard preferences, and they show up there under "Navigation Sound Effects".

## Differences from the NVDA add-on

- The shortcut is `Insert+Shift+M`, not `NVDA+Alt+N`.
- The settings window is its own window; Orca has no per-add-on settings page
  for this kind of hook.
- There is no sound store and no donation reminder in this port. The NVDA
  add-on's store is at https://ahmedthebest31.github.io/navsounds/store/ and its
  packs can be imported here with the zip importer.
- Orca reports roles and states differently from NVDA, so the role names are
  mapped to the add-on's sound file names (`push button` to `button`,
  `entry` to `editabletext`, and so on).

## How it hooks Orca

Orca has no add-on API for this kind of work. The add-on is loaded from
`orca-customizations.py` and installs a small set of hooks through
`navsounds_compat.py`, which detects what the running Orca provides: the focus
manager, the presentation method, the caret and selection handlers, the key
event API, the key binding or command registration, and the speech generator
methods. Every hook is guarded, so a failure inside this add-on is logged and
Orca carries on.

Orca 51 and newer also have a user extension system. It does not provide a
keystroke hook, so the typing sounds cannot move there yet; that is why this
release still uses customizations.

## Development

```sh
python3 -m unittest discover -s tests
```

The tests run the compatibility layer and the add-on wiring against stand-in
Orca 46, 47, 49, 50, 51 and 52 modules. They do not need Orca, a display or an
audio device. They are not a substitute for trying the build on a real desktop.

## Credits

- The original NVDA add-on, its behaviour and all the bundled sounds:
  Ahmed Samy, https://github.com/ahmedthebest31/navsounds (version 2.3.0).
- The first Orca prototype: Khaled El-Sharkawy.

## Licence

GNU General Public License, version 2. See `LICENSE-navsounds-GPLv2.txt`.
