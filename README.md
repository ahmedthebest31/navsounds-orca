# Navigation Sound Effects for Orca

![License: GPLv2](https://img.shields.io/badge/License-GPLv2-blue)
![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![Platform: Linux](https://img.shields.io/badge/Platform-Linux-lightgrey)
![Orca: 46 to 51](https://img.shields.io/badge/Orca-46%20to%2051-lightgrey)
![tests: passing](https://github.com/ahmedthebest31/navsounds-orca/actions/workflows/tests.yml/badge.svg)
![release: v1.0.0](https://img.shields.io/github/v/release/ahmedthebest31/navsounds-orca)
![downloads: 0](https://img.shields.io/github/downloads/ahmedthebest31/navsounds-orca/total)

Navigation Sound Effects lets you scan a page or an app by ear. Every element plays a sound for its type and its state, so you know where you are in a fraction of a second instead of reading every word.

A screen reader tells you what an element is by saying it. That is accurate, and it is slow: a dialog with twenty controls costs twenty sentences, and by the fifteenth you stop listening. A sound says the same thing at once. A button sounds like a button, a heading like a heading, a checked box like a checked box, an edit field like an edit field.

It is not only the type. You hear the state too: a checkbox that is checked, a control that is disabled, a link you have already visited. On YouTube, or in a page of search results, flick through the links and the ones you have opened before sound different, so you know where you have been without reading the titles again.

What it changes in practice:

- A list of forty items can be skimmed in seconds, because every item sounds like an item and the selected one sounds selected.
- You can tell a checkbox from a button without waiting for the word, and a disabled control from a working one.
- Typing has a sound, so you hear a key register, and a different one when a field refuses it.
- Hovering the mouse plays the same sounds, so you are just as fast with it.
- You can download the packs you want, for the element sounds or for the typing sounds, and every group can be switched off on its own.

It does not replace speech. The screen reader says everything it always said; the sound arrives with it, so you can move quickly and still have the words when you need them.

Free and open source, GPL v2, no telemetry: nothing here talks to anything.

This is the Linux side of the same add-on: the same behaviour, the same
settings and the same sound packs. The shortcuts are Orca's own; see
[Shortcuts](#shortcuts). Six more packs, generated from code in this
repository, ship alongside them.

## Status

This is the first release. It targets Orca 46 to 51 on Linux with X11 or
Wayland, and it was tested on Ubuntu with Orca 51. Orca 52 is not supported
yet: it made the focus manager arguments keyword-only, and that work is not done
here.

The typing sounds and the on/off shortcut depend on Orca internals that changed
several times between 46 and 51. The add-on detects what the running Orca
offers, installs what it can, and writes exactly what it found to its log, so a
missing feature is visible instead of silent.

## Requirements

- Orca 46 to 51, installed and working.
- Python 3.10 or newer (the oldest Orca this supports brings it; the tests run
  on 3.10 to 3.14).
- One audio player: `paplay` (pulseaudio-utils), `pw-play` (pipewire),
  `aplay` (alsa-utils), `play` (sox) or `ffplay` (ffmpeg).
- `python3-gi`, GTK 3 and Atspi for the settings window and the doctor.

## Installation

### One command

```sh
curl -fsSL https://github.com/ahmedthebest31/navsounds-orca/releases/latest/download/navsounds-orca-install.sh | bash
orca --replace
```

The script downloads the release archive and its SHA256 checksum, verifies the
checksum, and only then installs. Nothing needs root, everything lands in your
home directory, and the script itself is not left behind.

### Download it first, then run it

The same install, for anyone who wants to read the script before running it:

```sh
curl -fsSLO https://github.com/ahmedthebest31/navsounds-orca/releases/latest/download/navsounds-orca-install.sh
less navsounds-orca-install.sh
bash navsounds-orca-install.sh
orca --replace
```

To install a named release instead of the latest one, add `--version`:

```sh
bash navsounds-orca-install.sh install --version 1.0.0
```

### From a downloaded archive, offline

If you already have the release archive or a checkout, unpack it and run the
installer from inside the folder. Nothing is downloaded in that case.

```sh
tar xzf navsounds-orca.tar.gz
cd navsounds-orca
bash install.sh
orca --replace
```

### What the installer does

It prints one line per step and nothing else, because Orca reads the terminal
aloud while it runs. A good install looks like this:

```
Installing Navigation Sound Effects for Orca 1.0.0
Orca 51.2 (supported: 46 to 51)
Files installed in ~/.local/share/orca/navsounds-orca
Hooked into ~/.local/share/orca/orca-customizations.py
Restart Orca to load it: orca --replace
Insert+Shift+M toggles the element sounds, Insert+Shift+S opens the settings.
```

Warnings and errors are one line each, and anything longer lives behind
`status` and `doctor`.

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

### Installing again

Running the installer when the installed version is already the version it
would install does nothing. It prints one line and stops before downloading
anything:

```
already on 1.0.0, nothing to do
```

`--force` installs anyway, over the same version, when a file was changed by
hand or the copy looks wrong:

```sh
bash navsounds-orca-install.sh install --force
```

The same rule holds for an install from a folder or an unpacked archive, and
for a pinned `--version`: same version, nothing to do, unless `--force` is
there. `--force` is only accepted with `install`.

### Other actions

The same script does more, whether you run it from a folder or download it
again:

```sh
bash navsounds-orca-install.sh status      # what is installed, and which Orca
bash navsounds-orca-install.sh doctor      # the full check, with the Orca version
bash navsounds-orca-install.sh debug       # the log, by section: focus, arrows, typing, selection
bash navsounds-orca-install.sh restart     # restart Orca and confirm the add-on loaded
bash navsounds-orca-install.sh settings    # open the settings window
bash navsounds-orca-install.sh samples     # play the element sounds one by one, by name
bash navsounds-orca-install.sh arrow folder  # one sound for every file-manager item
bash navsounds-orca-install.sh arrow auto    # back to one sound per role
bash navsounds-orca-install.sh loud        # write every event to the log, for a diagnosis
bash navsounds-orca-install.sh quiet       # errors only, the default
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
- Volume, full scale by default.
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

The window, the explorer and everything the add-on says come in English and in
Arabic. The default follows the desktop: Arabic when the system is Arabic,
English otherwise, and the Language list in the window overrides it. The role
and state names are the ones NVDA uses in English, so someone coming from the
Windows add-on hears the same words; the Arabic names follow NVDA's Arabic
translation where it has one and Modern Standard Arabic everywhere else. The
installer and the command-line tools print in English; the Arabic user guide is
in `Navigation-Sound-Effects-ar.txt`.

## Shortcuts

- `Insert+Shift+M` once: turns the element sounds off or on. Typing keeps
  working.
- `Insert+Shift+M` twice: turns the typing sounds off or on, or speaks the role
  of the element you are on, whichever the settings say.
- `Insert+Shift+S`: settings.
- `Insert+Alt+L`: sound explorer.

They are ordinary Orca commands on 50 and newer, so they can be rebound in
Orca's keyboard preferences and they show up there under "Navigation Sound
Effects". On 46 to 49 they are key bindings, which Orca lists in the same
place.

## The sound store

The packs are the same ones the Windows add-on uses, and they are made and
shared in the same place. This port ships the built-in packs and imports
everything else from the store:

**[Open the sound store](https://ahmedthebest31.github.io/navsounds/store/)**

The store is a page that lists downloadable sound packs. Every pack shows its
name, a description, who made it, an audio preview you can play on the page,
and a download link, and you can filter the list down to navigation sounds,
typing sounds, or everything. The archives there are built from the packs in
the [NVDA add-on's repository](https://github.com/ahmedthebest31/navsounds) with
the wav metadata stripped, so a pack you download carries no author, encoder or
date tags.

### Installing a pack from the store

1. Install the add-on first, using the steps above.
2. Open the store, from the link above or with the "Open the sound store"
   button in the settings window.
3. Download the pack you want. You get a single `.zip` file.
4. In the settings window, press "Import a pack from a zip file", pick the
   `.zip`, and answer whether it holds element sounds or typing sounds.
5. Choose the new pack in "Sound pack:" or "Typing pack:", then press Save.

A pack made for the Windows add-on imports here unchanged: it is the same
folder of wav files with the same names. Imported packs live in
`~/.config/navsounds-orca/themes`, so an update to the add-on never touches
them, and a newer copy of a pack you imported is added beside the older one
rather than replacing it.

## Differences from the NVDA add-on

Each of these is a difference that cannot be closed, with the reason:

- The shortcut is `Insert+Shift+M`, not `NVDA+Alt+N`: the modifiers and the
  insert key belong to the screen reader, and Orca's own key map decides them.
- The settings window is its own window. Orca has no per-add-on settings page
  for this kind of hook, so there is nowhere else to put it.
- Orca reports roles and states differently from NVDA, so the names are mapped
  to the add-on's sound file names (`push button` to `button`, `entry` to
  `editabletext`, and so on). The mapping is `ROLE_SOUNDS` in
  `navsounds_core.py`, and it is the one place to change when Orca renames
  something.
- The Windows add-on carries a donation link
  ([paypal.me/ahmedthebest31](https://www.paypal.me/ahmedthebest31)) and shows
  a reminder now and then. This port shows no reminder and asks for nothing;
  the link belongs to the original project and is here so it is not lost.

Everything else is the same add-on: the same sounds, the same packs, the same
settings, and the store packs import unchanged.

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
Orca 46, 47, 49, 50, 51 and 52 modules. They do not need Orca or an audio
device. The settings-window tests need a display and skip without one, which is
why CI runs them under Xvfb. None of it is a substitute for trying the build on
a real desktop.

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
  `orca`, proves a second run does nothing, reinstalls with `--force`, asks for
  status, removes, and installs from a local release mirror, including a
  tampered archive and a missing checksum.

What none of that can prove is how the add-on behaves inside a real Orca. No
runner has Orca, a desktop or an audio device, so the last word is still a
person on a real machine.

## Releasing

Pushing a tag that starts with `v` publishes the release, and nothing else does.
The workflow runs the whole test suite and the checks first, compares the tag
with the version in the code, builds the three assets below, verifies them,
installs from them, and only then uploads them. There is nothing to do by hand.

A release publishes three assets:

- `navsounds-orca-install.sh`, this repository's `install.sh`;
- `navsounds-orca.tar.gz`, the repository contents inside a `navsounds-orca/`
  folder;
- `navsounds-orca.tar.gz.sha256`, the `sha256sum` output for that tarball.

The installer refuses to continue without the checksum file, so publish all
three together. To build them by hand from the repository root, exactly as the
workflow does:

```sh
cp install.sh navsounds-orca-install.sh
git archive --format=tar --prefix=navsounds-orca/ HEAD | gzip -9 > navsounds-orca.tar.gz
sha256sum navsounds-orca.tar.gz > navsounds-orca.tar.gz.sha256
```

## Sounds

The sound packs are recorded and designed for this add-on, with REAPER and
similar tools. Their names describe the style a pack imitates, not where the
audio came from: there is no TalkBack or VoiceOver sound set published by Google
or Apple that these are taken from.

Eight element packs and fifteen typing packs ship with the add-on. The default
pair is `default` for elements and `1blueSwitch` for typing.

Element sounds:

| Pack | Source |
| --- | --- |
| `default` | recorded |
| `voiceover` | recorded |
| `TalkBack` | recorded |
| `jieshuoSounds` | recorded |
| `kf` | recorded |
| `tones` | generated by `make_packs.py` |
| `wood` | generated by `make_packs.py` |
| `bells` | generated by `make_packs.py` |

Typing sounds:

| Pack | Source |
| --- | --- |
| `1blueSwitch` | recorded |
| `2redSwitch` | recorded |
| `3brownSwitche` | recorded |
| `Classic Typewriter` | recorded |
| `Perkins Braill` | recorded |
| `androidKeyboard1` | recorded |
| `androidKeyboard2` | recorded |
| `iPhoneKeyboard` | recorded |
| `key1` | recorded |
| `key2` | recorded |
| `samsung1` | recorded |
| `samsung2` | recorded |
| `soft` | generated by `make_packs.py` |
| `mechanical` | generated by `make_packs.py` |
| `typewriter` | generated by `make_packs.py` |

`packs.manifest` records the checksum of every bundled file, and the installer
verifies each one before it copies anything. Running `python3 make_packs.py`
regenerates the generated packs from code. A pack you import yourself lives in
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

## When something is wrong

Start with the check:

```sh
bash navsounds-orca-install.sh doctor
```

It prints one line per thing it looked at, `ok`, `problem` or `note`, and ends
with how many problems it found. Then the log:

```sh
bash navsounds-orca-install.sh debug
```

The log is `~/.cache/navsounds-orca/addon.log`. `debug` prints it by section:
focus, arrows, typing, selection, and the lines written at load. In the default
quiet mode only errors are written; `bash navsounds-orca-install.sh loud` writes
every event until you run `quiet` again.

If Orca starts but the add-on does not load, look at
`~/.local/share/orca/orca-customizations.py`: it holds one marked block between
`>>> navsounds-orca >>>` and `<<< navsounds-orca <<<`, and `doctor` says whether
that block is there and whether the file still compiles.

## Licence

GNU General Public License, version 2, as the NVDA add-on it ports uses. See
`LICENSE-navsounds-GPLv2.txt`.

The add-on is a port of the Navigation Sound Effects NVDA add-on and follows
its behaviour and its design. The six packs that `make_packs.py` generates are
built from code in this repository. The first Orca prototype was released by
Khaled El-Sharkawy under the MIT licence, which is compatible with this one.
