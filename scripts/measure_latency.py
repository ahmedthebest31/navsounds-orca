#!/usr/bin/env python3
"""Measure where the time goes between a movement and the sound.

Run it on the machine that feels slow:

	python3 scripts/measure_latency.py

It prints milliseconds per stage, so the cost of this add-on can be told apart
from the cost of the machine, the sound server and the speech engine.
"""

import os
import statistics
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import navsounds_core as core


def timed(function, repeats=15):
	times = []
	for _ in range(repeats):
		start = time.perf_counter()
		function()
		times.append((time.perf_counter() - start) * 1000.0)
	return statistics.median(times), min(times)


def main():
	player = core.find_player()
	print("player:", player or "none found")
	sound = core.resolve_pack_dir("nav", "default")
	files = core.sound_files(sound)
	if not files:
		print("no bundled sounds found; run from the repository root")
		return 1
	path = files[sorted(files)[0]]
	target = core.canonical_wav(path, core.DEFAULTS["volume"])
	print("sound:", os.path.basename(target))

	# Stage 1: the work this add-on does before any player is involved.
	core._PCM_CACHE.clear()
	cold, _ = timed(lambda: core.canonical_wav(path, core.DEFAULTS["volume"]), 5)
	core.pcm_bytes(target)
	warm, _ = timed(lambda: core.pcm_bytes(target))
	print(f"canonical wav lookup: {warm:6.2f} ms (first time {cold:6.2f} ms)")

	# Stage 2: writing one sound into a player that is already open.
	stream = core.StreamPlayer(player)
	first, _ = timed(lambda: stream.play(target, replace=False), 1)
	write, _ = timed(lambda: stream.play(target, replace=False))
	stream.stop()
	print(f"stream player: {write:6.2f} ms per sound (first one {first:6.2f} ms)")

	# Stage 3: the old path, a process per sound, measured to the moment the
	# process is up. The sound itself plays after that.
	command = core.build_command(player, target)
	if not command:
		print("no command for this player")
		return 1

	def spawn():
		child = subprocess.Popen(
			command,
			stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			start_new_session=True,
		)
		child.terminate()

	spawned, _ = timed(spawn)
	print(f"new process per sound: {spawned:6.2f} ms")

	def full():
		child = subprocess.Popen(
			command,
			stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			start_new_session=True,
		)
		child.wait()

	played, _ = timed(full, 5)
	print(f"whole file in a new process: {played:6.2f} ms (startup plus the sound)")
	print()
	print("the difference between the last two lines, minus the sound's own length,")
	print("is the cost the open stream avoids on every movement. Whether it is felt")
	print("depends on the machine: this prints numbers, it does not promise any.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
