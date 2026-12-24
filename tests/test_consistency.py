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

"""Tests for scripts/check_consistency.py.

The repository itself has to pass, and each kind of drift the script exists to
catch has to be caught: a range edited in one place only, a module missing
from the installer's copy list, a release asset renamed, and a tag that does
not match the version in the code.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_consistency  # noqa: E402

COPIED = (
    "README.md",
    "CHANGELOG.md",
    "install.sh",
)


class ConsistencyTest(unittest.TestCase):
    def test_repository_is_consistent(self):
        self.assertEqual(check_consistency.check(ROOT), [])

    def test_tag_that_does_not_match_the_version_is_reported(self):
        problems = check_consistency.check(ROOT, tag="v9.9.9")
        self.assertTrue(any("9.9.9" in item for item in problems), problems)

    def test_tag_that_matches_the_version_is_accepted(self):
        version = check_consistency.module_constant(
            ROOT / "navsounds_core.py", "VERSION"
        )
        self.assertEqual(check_consistency.check(ROOT, tag="v" + version), [])

    def test_a_range_edited_in_one_place_only_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy(tmp)
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8").replace(
                    "Orca 46 to 51", "Orca 46 to 52", 1
                ),
                encoding="utf-8",
            )
            problems = check_consistency.check(root)
            self.assertTrue(
                any("46 to 52" in item for item in problems), problems
            )

    def test_a_module_missing_from_the_installer_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy(tmp)
            (root / "navsounds_extra.py").write_text("VALUE = 1\n", encoding="utf-8")
            problems = check_consistency.check(root)
            self.assertTrue(
                any("navsounds_extra.py" in item for item in problems), problems
            )

    def test_a_release_asset_missing_from_the_readme_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy(tmp)
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8").replace(
                    "navsounds-orca.tar.gz.sha256", "checksum.txt"
                ),
                encoding="utf-8",
            )
            problems = check_consistency.check(root)
            self.assertTrue(
                any("navsounds-orca.tar.gz.sha256" in item for item in problems),
                problems,
            )

    def _copy(self, tmp):
        """Copies the files the checker reads into a scratch repository."""
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in COPIED:
            shutil.copy2(ROOT / name, root / name)
        for path in ROOT.glob("*.py"):
            shutil.copy2(path, root / path.name)
        workflow = ROOT / ".github" / "workflows" / "release.yml"
        if workflow.is_file():
            (root / ".github" / "workflows").mkdir(parents=True)
            shutil.copy2(workflow, root / ".github" / "workflows" / "release.yml")
        return root


if __name__ == "__main__":
    unittest.main()
