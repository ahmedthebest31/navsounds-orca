#!/usr/bin/env python3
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

"""Checks that the version and the supported Orca range agree everywhere.

The same two facts are written down in several places: the version in
navsounds_core.VERSION, the range in navsounds_compat, the range in the
installer, the range and the release asset names in the README, the top
heading of the CHANGELOG, and the files the installer copies. Bumping one and
forgetting another is the kind of mistake nobody notices until a release is
out, so this script reads all of them and reports every disagreement at once.

Run it from anywhere:

    python3 scripts/check_consistency.py
    python3 scripts/check_consistency.py --tag v1.0.0

--tag compares the version in the code with the tag being released, which is
what the release workflow does. Exit status is 0 when everything agrees and 1
when it does not.
"""

import argparse
import ast
import re
import sys
from pathlib import Path

ASSETS = (
    "navsounds-orca-install.sh",
    "navsounds-orca.tar.gz",
    "navsounds-orca.tar.gz.sha256",
)

VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
RANGE_PATTERN = re.compile(r"Orca (\d+) to (\d+)")
UNSUPPORTED_PATTERN = re.compile(r"Orca (\d+) is not supported")
CHANGELOG_VERSION_PATTERN = re.compile(r"^## (\d+\.\d+\.\d+)", re.MULTILINE)


def module_constant(path, name):
    """Returns a module-level constant assigned to a literal, or None."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == name:
                return ast.literal_eval(node.value)
    return None


def shell_variable(text, name):
    """Returns the value of a top-level NAME="value" line, or None."""
    match = re.search(r'^%s="?([^"\n]*)"?\s*$' % re.escape(name), text, re.MULTILINE)
    return match.group(1) if match else None


def check(root, tag=None):
    """Returns a list of problems; an empty list means everything agrees."""
    root = Path(root)
    problems = []

    def problem(where, message):
        problems.append("%s: %s" % (where, message))

    core = root / "navsounds_core.py"
    compat = root / "navsounds_compat.py"
    installer = root / "install.sh"
    readme = root / "README.md"
    changelog = root / "CHANGELOG.md"

    for path in (core, compat, installer, readme, changelog):
        if not path.is_file():
            problem(path.name, "missing")
    if problems:
        return problems

    version = module_constant(core, "VERSION")
    minimum = module_constant(compat, "SUPPORTED_MIN")
    maximum = module_constant(compat, "SUPPORTED_MAX")

    if not isinstance(version, str) or not VERSION_PATTERN.match(version):
        problem("navsounds_core.py", "VERSION is not a x.y.z string: %r" % (version,))
        version = None
    if not isinstance(minimum, int) or not isinstance(maximum, int):
        problem(
            "navsounds_compat.py",
            "SUPPORTED_MIN and SUPPORTED_MAX must be integers: %r, %r"
            % (minimum, maximum),
        )
        minimum = maximum = None
    elif minimum >= maximum:
        problem(
            "navsounds_compat.py",
            "SUPPORTED_MIN (%d) is not below SUPPORTED_MAX (%d)" % (minimum, maximum),
        )

    shell = installer.read_text(encoding="utf-8")
    shell_min = shell_variable(shell, "ORCA_MIN")
    shell_max = shell_variable(shell, "ORCA_MAX")
    asset_name = shell_variable(shell, "ASSET_NAME")
    files = shell_variable(shell, "FILES")

    if shell_min is None or shell_max is None:
        problem("install.sh", "ORCA_MIN or ORCA_MAX is missing")
    elif minimum is not None and maximum is not None:
        if (shell_min, shell_max) != (str(minimum), str(maximum)):
            problem(
                "install.sh",
                "ORCA_MIN=%s ORCA_MAX=%s, but navsounds_compat says %d to %d"
                % (shell_min, shell_max, minimum, maximum),
            )

    if asset_name is None:
        problem("install.sh", "ASSET_NAME is missing")
    elif asset_name != ASSETS[1].split(".tar.gz")[0]:
        problem(
            "install.sh",
            'ASSET_NAME="%s", but the release assets are named %s'
            % (asset_name, ASSETS[1]),
        )

    if files is None:
        problem("install.sh", "FILES is missing")
    else:
        listed = files.split()
        for name in listed:
            if not (root / name).is_file():
                problem("install.sh", "FILES names %s, which does not exist" % name)
        for path in sorted(root.glob("*.py")):
            if path.name not in listed:
                problem(
                    "install.sh",
                    "FILES does not copy %s, so an installed add-on would miss it"
                    % path.name,
                )

    readme_text = readme.read_text(encoding="utf-8")
    changelog_text = changelog.read_text(encoding="utf-8")

    for where, text in (("README.md", readme_text), ("CHANGELOG.md", changelog_text)):
        ranges = RANGE_PATTERN.findall(text)
        if not ranges:
            problem(where, "does not state the supported range as 'Orca N to M'")
        for low, high in ranges:
            if minimum is None or maximum is None:
                break
            if (int(low), int(high)) != (minimum, maximum):
                problem(
                    where,
                    "says 'Orca %s to %s', but navsounds_compat says %d to %d"
                    % (low, high, minimum, maximum),
                )

    unsupported = UNSUPPORTED_PATTERN.findall(readme_text)
    for number in unsupported:
        if maximum is not None and int(number) != maximum + 1:
            problem(
                "README.md",
                "says Orca %s is not supported, but the supported range ends at %d"
                % (number, maximum),
            )

    for asset in ASSETS:
        if asset not in readme_text:
            problem("README.md", "does not mention the release asset %s" % asset)

    one_line = "releases/latest/download/%s" % ASSETS[0]
    if one_line not in readme_text:
        problem("README.md", "the one-line install does not point at %s" % one_line)

    if version is not None:
        headings = CHANGELOG_VERSION_PATTERN.findall(changelog_text)
        if not headings:
            problem("CHANGELOG.md", "has no '## x.y.z' heading")
        elif headings[0] != version:
            problem(
                "CHANGELOG.md",
                "the newest heading is %s, but navsounds_core.VERSION is %s"
                % (headings[0], version),
            )

    workflow = root / ".github" / "workflows" / "release.yml"
    if workflow.is_file():
        workflow_text = workflow.read_text(encoding="utf-8")
        for asset in ASSETS:
            if asset not in workflow_text:
                problem(
                    "release.yml",
                    "does not build or publish the asset %s" % asset,
                )

    if tag is not None:
        wanted = tag[1:] if tag.startswith("v") else tag
        if version is not None and wanted != version:
            problem(
                "tag",
                "the tag is %s but navsounds_core.VERSION is %s" % (tag, version),
            )
        if not VERSION_PATTERN.match(wanted):
            problem("tag", "the tag %s is not a x.y.z version" % tag)

    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check that the version and the Orca range agree everywhere."
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="repository root (default: the parent of this script's folder)",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="tag being released, for example v1.0.0; the code version must match",
    )
    args = parser.parse_args(argv)

    problems = check(args.root, args.tag)
    if not problems:
        print("consistent: version, Orca range and release assets all agree")
        return 0

    print("inconsistent:")
    for item in problems:
        print("  " + item)
    return 1


if __name__ == "__main__":
    sys.exit(main())
