"""The core edition: on full's rules, small enough to upload, and its projects open in full."""

import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from kitlib import frontmatter, raster, writelog
from tests.core_story import IDEA, OWNER, ROOT, Chat

sys.path.insert(0, str(ROOT / "workshop/tools"))
import core_edition  # noqa: E402

FULL = ROOT / "skills"


class RuleTests(unittest.TestCase):
    """Nothing in core says something else than full."""

    def test_core_is_what_full_gives(self):
        self.assertEqual(core_edition.check(ROOT), [])

    def test_a_rule_that_changes_in_full_alone_is_found(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            for part in ("core", "skills", "LICENSE"):
                source = ROOT / part
                if source.is_dir():
                    shutil.copytree(
                        source, root / part, ignore=shutil.ignore_patterns("ps-s*", "ps-[ve]*")
                    )
                else:
                    shutil.copy2(source, root / part)
            self.assertEqual(core_edition.check(root), [])
            rules = root / "skills/ps-craft/references/business-rules.md"
            rules.write_text(rules.read_text(encoding="utf-8") + "\nOne more rule.\n", "utf-8")
            code = root / "skills/_shared/scripts/kitlib/text_rules.py"
            code.write_text(code.read_text("utf-8").replace("MIN_CRITERIA = 2", "MIN_CRITERIA = 3"))
            found = "\n".join(core_edition.check(root))
            self.assertIn("references/business-rules.md differs", found)
            self.assertIn("kitlib/text_rules.py differs", found)
            core_edition.write(root)
            self.assertEqual(core_edition.check(root), [])
            # A line core words in its own way: full changed it, so a person decides.
            limits = root / "skills/_shared/references/stop-and-ask.md"
            text = limits.read_text("utf-8").replace("(`--non-blocking`)", "(`--later`)")
            limits.write_text(text, "utf-8")
            with self.assertRaisesRegex(core_edition.CoreError, "stop-and-ask.md"):
                core_edition.expected(root)

    def test_core_fits_an_upload(self):
        files = core_edition.files(ROOT)
        self.assertLessEqual(len(files), core_edition.FILE_CAP)
        kinds = {p.suffix for p in files if p.parent.name == "scripts" or "scripts" in p.parts}
        self.assertEqual(kinds, {".py"})  # Gemini Enterprise runs Python and Bash only

    def test_full_does_not_install_core(self):
        self.assertFalse((FULL / "plainstory").exists())
        for name in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            self.assertNotIn("core/", (ROOT / name).read_text(encoding="utf-8"))


class ChatTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.chat = Chat(Path(tmp.name))

    def test_a_secret_is_never_kept_and_personal_data_waits_for_a_word(self):
        self.chat.run("new", "Shop")
        self.chat.base = self.chat.files / "shop"
        note = self.chat.files / "note.md"
        note.write_text("Ask lan@shop.vn, password: hunter22", encoding="utf-8")
        said = self.chat.refused("source", "note.md")
        self.assertIn("email on line 1", said)
        self.assertNotIn("hunter22", said)
        self.assertEqual(list(self.chat.base.glob("inputs/sources/SRC-*")), [])
        self.chat.run("source", "note.md", "--redact")
        kept = "".join(
            p.read_text(encoding="utf-8") for p in self.chat.base.rglob("*") if p.is_file()
        )
        self.assertNotIn("hunter22", kept)
        self.assertNotIn("lan@shop.vn", kept)

    def test_nothing_is_agreed_on_an_old_text_or_with_a_point_open(self):
        self.chat.discover()
        self.chat.write()
        self.assertIn("changed since it was shown", self.old("FEAT-001"))
        self.chat.run(
            *("ask", "Which days count?", "--affects", "FEAT-001", "--option", "All -> as written"),
            *("--option", "Working days -> the dates move", "--suggest", "A", "--why", "simple"),
        )
        shown = self.chat.hash_of("FEAT-001")
        said = self.chat.refused("accept", "FEAT-001", "--hash", shown, "--name", OWNER)
        self.assertIn("Q-001 has no answer yet", said)
        self.assertIn("name", self.chat.call("project.py", "answer", "Q-001", "All").stderr)
        self.chat.run("answer", "Q-001", "All days count", "--name", OWNER)
        self.chat.run("accept", "FEAT-001", "--hash", shown, "--name", OWNER)
        self.assertIn("its tasks wait", self.chat.refused("confirm", "FEAT-002", "--name", OWNER))

    def old(self, feat):
        return self.chat.refused("accept", feat, "--hash", "0" * 12, "--name", OWNER)

    def test_a_change_names_what_it_touches_and_needs_a_new_yes(self):
        self.chat.tell()
        touched = self.chat.run("reach", "BR-001")
        for place in ("BR-001:", "TASK-001-1:", "picture diagrams/FEAT-001.flow.svg"):
            self.assertIn(place, touched)
        self.assertIn("SRC-0001", self.chat.run("reach", "14 days"))
        self.chat.run(
            *("change", "FEAT-001", "--title", "Window is 30 days", "--why", "Shops asked for it"),
            *("--row", "BR-001 | change | owner", "--name", OWNER),
        )
        path = self.chat.feature("FEAT-001")
        path.write_text(path.read_text("utf-8").replace("days 8 to 14", "days 8 to 30"), "utf-8")
        self.assertIn("changed since it was accepted", self.chat.run("show", "FEAT-001"))
        self.assertIn("not accepted", self.chat.refused("confirm", "FEAT-001", "--name", OWNER))
        shown = self.chat.hash_of("FEAT-001")
        self.chat.run("accept", "FEAT-001", "--hash", shown, "--name", OWNER)
        self.assertIn("tasks older than the feature", self.chat.run("show", "FEAT-001"))
        self.chat.run("tasks", "FEAT-001")
        self.chat.run("confirm", "FEAT-001", "--name", OWNER)
        self.assertIn("hand it over", self.chat.run("show", "FEAT-001"))

    @unittest.skipUnless(raster.candidates(), "nothing here makes a PNG")
    def test_a_picture_is_an_svg_and_a_png(self):
        self.chat.discover()
        self.chat.write()
        done = self.chat.draw()
        self.assertEqual(done["shown_in"], "FEAT-001")
        self.assertIn("<svg", (self.chat.base / done["svg"]).read_text(encoding="utf-8"))
        self.assertEqual((self.chat.base / done["png"]).read_bytes()[:8], raster.PNG_MAGIC)
        self.assertIn("../../diagrams/FEAT-001.flow.svg", self.chat.feature("FEAT-001").read_text())

    def test_the_next_chat_goes_on_from_the_zip(self):
        self.chat.tell()
        archive = self.chat.files / "shop-refunds.zip"
        there = self.chat.files / "later"
        there.mkdir()
        said = self.chat.run("open", archive, cwd=there)
        self.assertIn("| accepted | 3 | agreed |", said)
        self.assertIn("exists already", self.chat.refused("open", archive))
        base = there / "shop-refunds"
        self.assertEqual(
            self.chat.run("show", cwd=base), (base / "INDEX.md").read_text(encoding="utf-8")
        )

    def test_a_zip_that_writes_elsewhere_is_refused(self):
        bad = self.chat.files / "bad.zip"
        for name in ("../out.md", "/tmp/out.md", "p/../../out.md"):
            with zipfile.ZipFile(bad, "w") as zipped:
                zipped.writestr("p/project.yaml", "kit: plainstory\nscope: REF\nname: P\n")
                zipped.writestr(name, "x")
            self.chat.call("project.py", "open", bad)
            self.assertFalse((self.chat.files / "out.md").exists(), name)
            self.assertFalse((self.chat.files.parent / "out.md").exists(), name)
            shutil.rmtree(self.chat.files / "p", ignore_errors=True)


class RoundTripTests(unittest.TestCase):
    """A project made with core passes full's own checks and goes on there."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        chat = Chat(Path(tmp.name))
        chat.tell()
        with zipfile.ZipFile(chat.files / "shop-refunds.zip") as zipped:
            zipped.extractall(Path(tmp.name) / "full")
        cls.base = Path(tmp.name) / "full/shop-refunds"
        cls.env = {
            "PATH": "/usr/bin:/bin",
            "HOME": tmp.name,
            "PLAINSTORY_HOME": str(Path(tmp.name) / "home"),
            "PLAINSTORY_USER": "lan",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        cls.full("_shared/scripts/graph.py", "build", "--cwd", cls.base)

    @classmethod
    def full(cls, script, *args, code=0):
        done = subprocess.run(
            [sys.executable, str(FULL / script), *map(str, args)],
            cwd=cls.base,
            env=cls.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if done.returncode != code:
            raise AssertionError(f"{script} {args}: {done.returncode}\n{done.stdout}{done.stderr}")
        return done.stdout + done.stderr

    def test_1_full_finds_no_error_and_knows_every_yes(self):
        for gate in ("draft", "review", "publish"):
            said = self.full("_shared/scripts/ps_lint.py", "--root", self.base, "--gate", gate)
            self.assertIn("0 blocking error(s)", said, gate)
        self.assertEqual(writelog.drift(self.base / ".metadata/write-log.md"), [])
        self.assertIn("refunds: done round", self.full("_shared/scripts/chain.py", "status"))
        for feat in ("FEAT-001", "FEAT-002"):
            self.assertIn('"pass": true', self.full("_shared/scripts/chain.py", "check", feat))
        said = self.full("ps-start/scripts/start.py", "--cwd", self.base)
        self.assertIn("BA line finished", said)
        brief = frontmatter.parse((self.base / f"analysis/ideas/{IDEA}.md").read_text("utf-8")).fm
        self.assertEqual(brief["agreed_by"]["name"], OWNER)

    def test_2_full_goes_on_with_it(self):
        said = self.full(
            *("_shared/scripts/record.py", "change", "--of", "FEAT-002"),
            *("--title", "Decide within 3 working days", "--why", "Finance is short of people"),
        )
        self.assertIn("in-place change of FEAT-002", said)
        path = self.base / "features/refunds/FEAT-002.md"
        path.write_text(path.read_text("utf-8").replace("within 2 working", "within 3 working"))
        self.full("ps-craft/scripts/spec_hash.py", "FEAT-002", "--scope-root", ".", "--stamp")
        self.full("_shared/scripts/graph.py", "build", "--cwd", self.base)
        self.full("_shared/scripts/ps_lint.py", "--root", self.base, "--gate", "review")
        self.full(
            *("ps-craft/scripts/review.py", "accept", "--by", "human", "--scope-id", "REF"),
            *("--draft", path, "--manifest", "project.yaml", "--skip-debate", "owner said so"),
        )
        state = self.full("_shared/scripts/chain.py", "status")
        self.assertIn("FEAT-002: feature ok", state)
        asked = ("q", "new", "--title", "Who pays the fee?", "--affects", "FEAT-002")
        said = self.full("_shared/scripts/record.py", *asked)
        self.assertIn("Q-001", said)


if __name__ == "__main__":
    unittest.main()
