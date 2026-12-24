# Changelog

All notable changes to the Orca port are recorded here. The version numbers are
the port's own; the NVDA add-on it is based on is versioned separately.

## 1.0.0 - 2026-12-24

First release of Navigation Sound Effects for Orca, based on Navigation Sound
Effects 2.3.0 for NVDA.

### Added

- A language setting, in the settings window and in the settings file: English,
  Arabic, or automatic, which follows the desktop's language and picks Arabic
  only when the system is Arabic. The settings window, the sound explorer and
  everything the add-on speaks follow it, and the window switches over as soon
  as the language is picked.
- Arabic for every message and every role and state name. The English names are
  unchanged, so the words are still NVDA's; the Arabic names follow NVDA's
  Arabic translation where it has one and Modern Standard Arabic everywhere
  else.
- GitHub Actions on every push and pull request: the test suite on Python 3.10
  to 3.14 under Xvfb, compilation, `shellcheck`, a consistency check between the
  version, the Orca range, the installer's file list and the release asset names,
  the sound pack manifest check, and an installer smoke test that installs,
  reinstalls, removes and installs from a local release mirror.
- A tag starting with `v` now runs all of that and then builds, verifies and
  publishes the three release assets.
- One compatibility layer (`navsounds_compat.py`) that detects what the running
  Orca provides instead of comparing versions, and supports Orca 46 to 51.
- Shortcuts registered as real Orca commands where Orca has a command manager
  (50 and newer), and through the scripts' key binding lists before that. They
  appear in Orca's keyboard preferences and can be rebound there.
- The installer reports the detected Orca version next to the supported range,
  refuses to run without Orca, and names missing helper packages.
- `--install-deps` for the installer, for people who want it to install them.
- A doctor check for the Orca version.
- Tests that run the compatibility layer and the add-on wiring against stand-in
  Orca 46, 47, 49, 50, 51 and 52 modules.
- English README and this changelog. GPLv2 headers in every source file.
- Buttons for the sound store, the imported themes folder and the bundled
  sounds folder, as in the NVDA add-on's panel.
- The typing options hide when typing sounds are off, and the mouse delay greys
  out when mouse sounds are off.
- One-line installation from a release: the installer downloads the archive and
  its SHA256 checksum, verifies it and installs. `--version` pins a release.
  The zip stays as the offline path. A separate Uninstallation section in the
  README.

### Fixed

- The settings window and the sound explorer were always laid out right to
  left, even with English text in them. The direction now follows the language.
- The installer exited 0 even when it refused to install, for example when Orca
  is not installed, so a script that ran it could not tell. It now exits with
  the status of the action.

- The installer no longer deletes wav files from the folder the user unpacked.
  It replaces only its own installed folder, and the manifest is used to verify
  and copy, never to prune.
- The installer no longer drops unrelated lines from
  `orca-customizations.py`; it removes only its own block and an old import.
- One press of `Insert+Shift+M` switches the element sounds and leaves the
  typing sounds alone. The double press still toggles typing.
- One sound at a time: a new sound stops the one playing instead of stacking on
  top of it, matching the NVDA add-on's single player.
- The installer refuses to run without Orca, and `--version` is only accepted
  for install.
- Say element roles (off by default) and say element states (on by default)
  match the NVDA add-on. The prototype's single "hide the role name" switch is
  migrated to the new setting.
- Hooks can no longer raise inside Orca: every callback is guarded, and a
  failure is logged instead.
- The add-on reports the features it could not install instead of silently
  loading half of them.

### Changed

- The installer prints one line per step and nothing else: it used to print
  seven numbered steps and a page of detail, and Orca reads every line of that
  aloud while it installs. The detail is still there behind `status` and
  `doctor`. The add-on itself prints nothing when it loads and every hook went
  in; it prints one short line when something could not be installed.
- The installer, `status`, `doctor` and `packs_check` print in English, as the
  README does. The log keeps its Arabic tags so an existing log still reads, and
  the Arabic user guide stays in `Navigation-Sound-Effects-ar.txt`.
- Six more packs ship alongside the original ones, generated from code by
  `make_packs.py`: `tones`, `wood` and `bells` for elements and `soft`,
  `mechanical` and `typewriter` for typing. The generator now covers every role
  and state the add-on asks for. The default packs stay `default` for elements
  and `1blueSwitch` for typing.

- Every bundled sound file ships without the metadata a wav can carry. A new
  `wav_meta.py` removes the RIFF metadata chunks (the `LIST`/`INFO` tags such as
  IART, INAM and ISFT, embedded `id3` tags and `bext`), `packs_check.py strip`
  applies it to the repository, the installer strips again while copying, and an
  imported pack is stripped as it arrives. The audio is untouched: all 412 files
  decode to the same frames before and after, and `packs_check.py verify` now
  fails if metadata ever comes back.

### Notes

- The bundled sound packs are the author's own recordings and designs. Their
  names describe the style each one imitates, not the source of the audio: no
  TalkBack or VoiceOver sound set was published by Google or Apple, and nothing
  here is redistributed from those products. An earlier pass on this branch
  removed the packs on the opposite assumption; that was wrong, and they are
  back, byte for byte.

### Known limits

- Orca 52 is not supported yet.
- Typing sounds need Orca's key event hook, which is not part of Orca's user
  extension API, so they stay on the customizations route.
- Mouse hover sounds need an X11 session.

## 0.1.0 - 2026-12-23

The first prototype of the Orca port, received from Khaled El-Sharkawy and
committed unchanged as the starting point. It targets Orca 46 only.
