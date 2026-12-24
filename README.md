# Navigation Sound Effects for Orca

The [Orca](https://help.gnome.org/users/orca/stable/) screen reader port of
[Navigation Sound Effects](https://github.com/ahmedthebest31/navsounds)
(https://github.com/ahmedthebest31/navsounds), the NVDA add-on. Every element
you move to plays a sound for its role and state, typing plays a keyboard
sound, and the whole thing is switched on and off with one shortcut.

This is the Linux side of the same add-on: the same behaviour, the same
settings, the same shortcuts and the same sound packs. Six more packs,
generated from code in this repository, ship alongside them.

## Why navsounds?

A screen reader tells you what an element is by saying it. That is accurate, and it is slow: a dialog with twenty controls costs twenty sentences, and by the fifteenth you stop listening.

A sound says the same thing in a fraction of a second. A button sounds like a button, a heading like a heading, a checked box like a checked box, an edit field like an edit field. You learn the shape of a window by ear instead of by counting words, and the one thing that is different is the one thing that sounds different.

What it changes in practice:

- A list of forty items can be skimmed in seconds, because every item sounds like an item and the selected one sounds selected.
- You can tell a checkbox from a button without waiting for the word.
- Typing has a sound, so you hear a key register, and a different one when a field refuses it.
- Hovering the mouse plays the same sounds on X11, so you are just as fast with it.
- The whole app gets faster to use, not just shorter to hear: you reach what you want in one sound instead of one sentence.

This add-on does not replace speech. Orca says everything it always said; the sound arrives with it, so you can move quickly and still have the words when you need them.

The add-on is very customizable. Every group has its own switch: roles, states, mouse hover, and the typing sound. And because the sound already tells you the type and the state, you can turn off the spoken role and state in the settings, so the same thing does not reach you twice.

The sounds come from packs you can swap or make yourself.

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

### One command

```sh
curl -fsSLO https://github.com/ahmedthebest31/navsounds-orca/releases/latest/download/navsounds-orca-install.sh
bash navsounds-orca-install.sh
orca --replace
```

The script downloads the release archive and its SHA256 checksum, verifies the
checksum, and only then installs. Nothing needs root; everything lands in your
home directory.

Piping the script into `bash` does the same:

```sh
curl -fsSL https://github.com/ahmedthebest31/navsounds-orca/releases/latest/download/navsounds-orca-install.sh | bash
```

To install a named release instead of the latest one:

```sh
curl -fsSLO https://github.com/ahmedthebest31/navsounds-orca/releases/latest/download/navsounds-orca-install.sh
bash navsounds-orca-install.sh install --version 1.0.0
```

### From a downloaded archive, offline

If you already have a release archive or a checkout, unpack it and run the
installer from inside the folder. Nothing is downloaded in that case.

```sh
tar xzf navsounds-orca-1.0.0.tar.gz     # or unzip a zip
cd navsounds-orca
bash install.sh
orca --replace
```

### What the installer does

It prints one line per step and nothing else, because Orca reads the terminal
aloud while it runs. Anything longer lives behind `status` and `doctor`.

- Checks that Orca is installed, prints the version it found next to the
  supported range, and warns when that version is outside it.
- Checks for an audio player and for GTK and Atspi, and prints the exact
  command for anything missing. `bash install.sh install --install-deps` asks
  before installing them.
- Copies the add-on into `~/.local/share/orca/navsounds-orca`, replacing only
  that folder.
- Adds one marked block to `~/.local/share/orca/orca-customizations.py`, with a
  backup first and a rollback if the file would end up broken.
- Creates `navsounds-settings` and `navsounds-explorer` in `~/.local/bin` and a
  menu entry.

It never deletes anything of yours, and it does not touch your settings or your
imported packs.

The same script takes other actions, whether you run it from a folder or
download it again:

```sh
bash navsounds-orca-install.sh status     # what is installed, and which Orca
bash navsounds-orca-install.sh doctor     # full check, including the Orca version
```

## Uninstallation

```sh
bash navsounds-orca-install.sh remove
orca --replace
```

From an unpacked folder the same command is `bash install.sh remove`.

That removes the add-on folder, its block from `orca-customizations.py`, the
two commands and the menu entry. Your settings and imported sound packs stay in
`~/.config/navsounds-orca`; delete that folder yourself if you want them gone
too.

## Settings

`Insert+Shift+S` opens the settings window, or run `navsounds-settings`.
Everything is saved to `~/.config/navsounds-orca/config.json`.

- Language: English or Arabic, or automatic, which follows the desktop's own
  language (Arabic when the system is Arabic, English otherwise).
- Sound pack for elements and sound pack for typing.
- Volume.
- Say element roles: off by default, so the role name is not spoken when the
  element has a sound.
- Say element states: on by default.
- Typing sounds in text fields only.
- Mouse hover sounds and their delay (X11 only).
- Object sounds, arrow-key sounds, typing sounds, and a master switch.
- Import a sound pack from a zip file.
- Buttons for the sound store page, the imported themes folder and the bundled
  sounds folder.
- Sound explorer (`Insert+Alt+L`): plays every role's sound by name, so you can
  tell which sound is wrong.

The typing options hide when typing sounds are off, and the mouse delay greys
out when mouse sounds are off, the same way the NVDA add-on's panel behaves.

The window is written right to left in Arabic and left to right in English, and
it switches as soon as the language is picked. The role and state names are the
ones NVDA uses in English, so someone coming from the Windows add-on hears the
same words; the Arabic names follow NVDA's Arabic translation where it has one
and Modern Standard Arabic everywhere else.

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

### Continuous integration

Every push and every pull request runs three jobs, all on Ubuntu:

- the whole test suite on Python 3.10, 3.11, 3.12, 3.13 and 3.14, under Xvfb,
  so the settings-window tests really open a window instead of skipping;
- the checks: every module compiles, every shell script parses and passes
  `shellcheck`, `scripts/check_consistency.py` proves the version and the Orca
  range agree everywhere they are written down, `packs_check.py verify` proves
  the bundled sounds still match `packs.manifest`, and the suite runs once more
  with no display;
- `scripts/smoke_install.sh`, which installs into a throwaway home with a fake
  `orca`, then reinstalls, asks for status, removes, and installs from a local
  release mirror, including a tampered archive and a missing checksum.

What none of that can prove is how the add-on behaves inside a real Orca. No
runner has Orca, a desktop or an audio device, so the last word is still a
person on a real machine.

## Releasing

Pushing a tag that starts with `v` publishes the release, and nothing else does.
The workflow runs the whole test suite and the checks first, compares the tag
with the version in the code, builds the three assets below, verifies them,
installs from them, and only then uploads them. There is nothing to do by hand.

The same three assets can be built by hand when you need them offline. A release
publishes three assets, all built from the repository root:

- `navsounds-orca-install.sh`, this repository's `install.sh`;
- `navsounds-orca.tar.gz`, the repository contents inside a `navsounds-orca/`
  folder;
- `navsounds-orca.tar.gz.sha256`, the `sha256sum` output for that tarball.

```sh
tar czf navsounds-orca.tar.gz -C .. navsounds-orca
sha256sum navsounds-orca.tar.gz > navsounds-orca.tar.gz.sha256
```

The installer refuses to continue without the checksum file, so publish all
three together.

## Sounds

The sound packs are recorded and designed for this add-on, with REAPER and
similar tools. Their names describe the style a pack imitates, not where the
audio came from: there is no TalkBack or VoiceOver sound set published by Google
or Apple that these are taken from.

Eight element packs and fifteen typing packs ship with the add-on:

- element sounds: `default`, `voiceover`, `TalkBack`, `jieshuoSounds` and `kf`,
  and `tones`, `wood` and `bells`, which `make_packs.py` generates from code;
- typing sounds: `1blueSwitch`, `2redSwitch`, `3brownSwitche`,
  `Classic Typewriter`, `Perkins Braill`, `androidKeyboard1`, `androidKeyboard2`,
  `iPhoneKeyboard`, `key1`, `key2`, `samsung1` and `samsung2`, and `soft`,
  `mechanical` and `typewriter`, which `make_packs.py` generates from code.

`packs.manifest` records the checksum of every bundled file, and the installer
verifies each one before it copies anything. Running `python3 make_packs.py`
rebuilds the generated packs byte for byte. A pack you import yourself lives in
your own config folder and is never touched by an update.

Every file ships without the metadata a wav can carry: an author, a title, the
encoder, a date. `packs_check.py strip` removes those chunks from the
repository, the installer strips again while it copies, and a pack you import is
stripped as it arrives. Only the format and the audio are kept, so a file plays
exactly as it did before.

## Pack authors

A pack is a folder of wav files; the importer takes its name from the folder, and
a pack you import lands in your own config folder. Ship it clean: the tags a
recording tool writes into a wav (the RIFF `LIST`/`INFO` fields such as author,
title and encoder, embedded `id3`, and `bext`) are stripped when the pack is
imported, and the window tells the user how many files were cleaned.

To clean a pack you already made, before you zip it:

```sh
python3 wav_meta.py strip path/to/mypack      # rewrite the files in place
python3 wav_meta.py check path/to/mypack      # just report; exits 1 if any are left
```

Only the metadata chunks are dropped. The audio, the sample rate and the
channel count are untouched, so the pack sounds exactly the same.

## Licence

GNU General Public License, version 2. See `LICENSE-navsounds-GPLv2.txt`.

The add-on is a port of the Navigation Sound Effects NVDA add-on and follows
its behaviour and its design. The six packs that `make_packs.py` generates are
built from code in this repository. The first Orca prototype was released by
Khaled El-Sharkawy under the MIT licence, which is compatible with this one.
