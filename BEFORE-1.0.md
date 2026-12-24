# Before 1.0

Notes from the first real test: Ubuntu in a VM, Orca 51, installed from
`fix/orca-46-51-support`. Nothing failed. These are the changes Ahmed asked for
after that test, kept here so they are not lost between sessions.

## 1. English everywhere, and the Arabic kept for now

Done in the interface: the settings window, the explorer, and everything the
add-on speaks now use NVDA's English names, through `navsounds_strings.py`.

Still Arabic, and staying that way for now: the installer's output, the terminal
output of the helper scripts, the log, and the desktop entry. The Arabic helps
the users who have it today, and there is no time to rewrite and re-check all of
it before his own presentation. The plan for 1.0 is English in those places too,
with the Arabic kept only in `Navigation-Sound-Effects-ar.txt`, which is a
document, not the program speaking.

A language switch for the settings window is under discussion; nothing is built
for it yet, but the strings are already behind keys so it is a dictionary and a
setting, not a rewrite.

When that work starts, the log tags change too: `install.sh` and
`navsounds_doctor.py` read the log with `grep` for `تركيز:`, `مؤشر:`, `كتابة:`,
`اختيار:`, `مدير ملفات:`, `تحميل:` and `اختصار:`, so the reader and the writer
have to move together.

## 2. One installer command that needs nothing

Installing today means a checkout (which needs git) and then `bash install.sh`,
which prints seven steps and a page of output. The test machine had no git, so
the checkout route failed before it started.

What is wanted:

- one command, fetched with `curl` or `wget`, no git and no manual unpacking;
- it downloads the branch or release tarball, checks it, installs, and prints
  `ok` when it worked;
- the long output stays available behind a flag, not in the default path.

The branch tarball route works without git today:

	curl -fsSL https://github.com/ahmedthebest31/navsounds-orca/archive/refs/heads/fix/orca-46-51-support.tar.gz -o nso.tar.gz
	tar xzf nso.tar.gz
	cd navsounds-orca-fix-orca-46-51-support
	bash install.sh

That is three commands and a folder name to know, which is what the single
command should hide.

## 3. Role and ordering differences are not ours

Some elements read differently from Windows Explorer: roles that arrive with
different names, and the order of items inside a list. Ahmed tested this
himself and the cause is Caja and the default file manager reporting roles and
ordering their own way, not this add-on.

Do not "fix" that in the hook code. If it is worth doing at all, it is a
per-file-manager mapping, decided with evidence from each file manager, and it
is not part of 1.0.

## 4. Latency

The first test felt slower than the NVDA add-on. Part of that is the VM and the
Neural Voices install, which is slow on its own. The other cost we could see in
the code was a player process for every sound, so that is what was removed.

What changed: `paplay` now stays open and reads raw samples from a pipe, so a
sound is a write instead of a fork, an exec and a device open. No measurement
has been taken on a machine with a working sound server yet, so this is a
removed cost, not a demonstrated gain. Every other
player (`pw-play`, `aplay`, `play`, `ffplay`) keeps the old path, and so does
anything else if the stream fails, so nothing depends on the new path working.
`"streaming_player": false` in the config turns it off.

What is still open:

- The before and after numbers have to come from a real desktop. Run
  `python3 scripts/measure_latency.py` on the machine that feels slow, with the
  same sound, and compare `new process per sound` with `stream player`. A
  container with no sound server cannot answer this.
- The first sound after Orca starts pays the process start once, because the
  stream opens on demand. If that is noticeable, opening it during load is the
  next step.
- GStreamer through `gi` was considered and not taken: `python3-gi` does not
  bring the GStreamer typelibs with it (`gir1.2-gstreamer-1.0` is a separate
  package), so it would have added a dependency that the settings window does
  not need, for the same saving the open pipe already gives.

## 5. Defaults

Two defaults changed after this round of testing, and no others:

- Volume starts at 100, full scale, instead of 50. A saved configuration keeps
  whatever volume it already has.
- Typing sounds start off, unchecked in the settings, the same way the mouse
  hover sounds start off. Turning them on is one checkbox.

## Where this stands at 1.0.0

Closed for 1.0:

- The language switch is built, not just planned. The settings window, the
  explorer and everything the add-on speaks come in English and in Arabic
  (فصحى), the default is automatic and follows the desktop's language, and the
  Arabic role and state names follow NVDA's Arabic translation where it has one.
  The English names are untouched, so they are still NVDA's words.
- The installer prints one line per step, and the add-on prints nothing when it
  loads and every hook went in. The seven numbered steps and the page of detail
  are behind `status` and `doctor`, as asked.
- The terminal output is English now: the installer, `status`, `doctor` and
  `packs_check`. The Arabic guide stays in `Navigation-Sound-Effects-ar.txt`.
  The log keeps its Arabic tags (`تركيز:` and the rest), because `doctor`,
  `debug` and the installer read it by those tags and an existing log would
  otherwise stop being readable. Changing those tags is a separate job: the
  reader and the writer have to move together.

Still open, and deliberately not touched for 1.0:

- The latency numbers in section 4 still have to come from a real desktop.
- `install.sh samples` still speaks Arabic numbers and names. It is the tool
  used to audition sounds, not part of installing, and nothing in it depends on
  the language setting.
- Section 3 (file-manager roles and ordering) stays untouched: it is Caja's
  reporting, not this add-on.
- Orca 52 is still not supported.
