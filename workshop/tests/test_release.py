"""The two ZIPs of a release, its version check and its publish script."""

import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from kitlib import schema

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "workshop/tools"))
import release  # noqa: E402
import verify_package  # noqa: E402

SCRIPT = ROOT / "workshop/tools/publish_release.sh"
# A gh that keeps its releases in a folder: one file per ZIP, one per state.
GH = """#!/usr/bin/env bash
set -e
echo "$*" >> "$GH_HOME/calls"
case "$1 $2" in
  "release view")
    [[ -d "$GH_HOME/$3" ]] || exit 1
    case "$*" in
      *assets*) ls "$GH_HOME/$3" ;;
      *isDraft*) [[ -f "$GH_HOME/draft" ]] && echo true || echo false ;;
    esac ;;
  "release create")
    mkdir "$GH_HOME/$3"
    cp "$4" "$5" "$GH_HOME/$3/"
    cp "${10}" "$GH_HOME/notes" ;;
  "release upload") cp "$4" "$GH_HOME/$3/" ;;
  "release edit") rm "$GH_HOME/draft" ;;
esac
"""


class ZipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        cls.core, cls.full = release.zips(ROOT, cls.folder / "one")

    def names(self, archive):
        with zipfile.ZipFile(archive) as zipped:
            return zipped.namelist()

    def test_core_is_one_skill_folder_for_an_upload(self):
        self.assertEqual(self.core.name, f"plainstory-core-{schema.KIT_VERSION}.zip")
        names = self.names(self.core)
        self.assertEqual({n.split("/")[0] for n in names}, {"plainstory"})
        self.assertIn("plainstory/SKILL.md", names)
        self.assertFalse([n for n in names if "__pycache__" in n])
        self.assertLessEqual(len(names), 90)

    def test_full_is_the_five_skills_with_every_type(self):
        names = self.names(self.full)
        skills = {f"ps-{n}" for n in ("start", "craft", "ship", "view", "explain")}
        self.assertEqual({n.split("/")[0] for n in names}, skills)
        self.assertIn("ps-craft/references/type-gantt.md", names)

    def test_each_edition_works_alone(self):
        for number, archive in enumerate((self.core, self.full)):
            home = self.folder / f"alone-{number}"
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(home)
        for skill in sorted((self.folder / "alone-1").iterdir()):
            self.assertEqual(verify_package.dangling_references(skill), [])
        scripts = self.folder / "alone-0/plainstory/scripts"
        for name in ("project.py", "draw.py"):
            done = subprocess.run(
                [sys.executable, str(scripts / name), "--help"], capture_output=True, text=True
            )
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_same_commit_gives_the_same_bytes(self):
        again = release.zips(ROOT, self.folder / "two")
        self.assertEqual(self.core.read_bytes(), again[0].read_bytes())
        self.assertEqual(self.full.read_bytes(), again[1].read_bytes())


class VersionTests(unittest.TestCase):
    def test_every_place_names_the_same_version(self):
        self.assertEqual(release.check(ROOT), [])
        self.assertEqual(release.check(ROOT, f"v{schema.KIT_VERSION}"), [])
        self.assertIn("not 9.9.9", release.check(ROOT, "v9.9.9")[0])

    def test_the_notes_are_that_versions_part_of_the_changelog(self):
        notes = release.notes(ROOT, "v0.4.0")
        self.assertIn("ps-explain", notes)
        self.assertNotIn("## 0.3.0", notes)
        with self.assertRaises(ValueError):
            release.notes(ROOT, "9.9.9")


@unittest.skipUnless(os.name == "posix", "the release runs on Linux")
class PublishTests(unittest.TestCase):
    """The publish script against a stand-in for gh: no network, no real release."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.tag = f"v{schema.KIT_VERSION}"
        tools = self.home / "bin"
        tools.mkdir()
        (tools / "gh").write_text(GH)
        # Only the question whether the tag exists goes to git.
        answer = f'case "$*" in *refs/tags/{self.tag}) ;; *) exit 1; esac'
        (tools / "git").write_text(f"#!/bin/sh\n{answer}\n")
        for tool in tools.iterdir():
            tool.chmod(0o755)
        path = f"{tools}:{os.environ['PATH']}"
        self.env = {**os.environ, "PATH": path, "GH_HOME": str(self.home), "PYTHON": sys.executable}

    def publish(self, tag):
        return subprocess.run(
            ["bash", str(SCRIPT), tag], env=self.env, capture_output=True, text=True
        )

    def test_a_tag_becomes_a_release_and_a_second_run_only_adds_what_is_missing(self):
        done = self.publish(self.tag)
        self.assertEqual(done.returncode, 0, done.stderr)
        made = {p.name for p in (self.home / self.tag).iterdir()}
        self.assertEqual(made, {release.zip_name("core"), release.zip_name("full")})
        self.assertEqual((self.home / "notes").read_text(), release.notes(ROOT))
        (self.home / self.tag / release.zip_name("core")).unlink()
        (self.home / "draft").touch()
        done = self.publish(self.tag)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"Kept {release.zip_name('full')}", done.stdout)
        self.assertEqual({p.name for p in (self.home / self.tag).iterdir()}, made)
        self.assertFalse((self.home / "draft").exists())
        calls = (self.home / "calls").read_text()
        self.assertEqual(calls.count("release create"), 1)
        self.assertEqual(calls.count("release upload"), 1)

    def test_a_tag_that_is_no_version_or_not_there_publishes_nothing(self):
        for tag in ("1.0.0", "v1.0", "v9.9.9", ""):
            self.assertEqual(self.publish(tag).returncode, 2, tag)
        self.assertFalse((self.home / "calls").exists())


if __name__ == "__main__":
    unittest.main()
