"""ps-explain: one read-only pack per item, from what the project already holds."""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import hashing, rtm, tracker
from tests import test_increment

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
_spec = importlib.util.spec_from_file_location(
    "explain_cli", ROOT / "skills/ps-explain/scripts/explain.py"
)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def digests(base: Path) -> dict[str, str]:
    """Every file of the project but the derived graph."""
    return {
        path.relative_to(base).as_posix(): hashing.bytes_hash(path.read_bytes())
        for path in sorted(base.rglob("*"))
        if path.is_file() and ".metadata/generated/" not in path.as_posix()
    }


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FixtureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "refunds"
        shutil.copytree(FIXTURE, self.root)
        (self.root / ".gitignore").write_text(".metadata/generated/\nconsole/\n")

    def pack(self, ref):
        return cli.pack(self.root, None, ref)

    def test_a_feature_pack_holds_state_next_helps_impact_and_gaps(self):
        data = self.pack("FEAT-001")
        self.assertEqual(data["item"]["key"], "REF:FEAT-001")
        self.assertEqual(data["state"]["station"], "review")
        self.assertEqual(data["state"]["questions"], {"Q-001": "open"})
        self.assertEqual(data["next"][0]["skill"], "ps-craft")
        self.assertIn("Q-001", data["next"][0]["what"])
        self.assertIn("review FEAT-001", [s["say"] for s in data["next"]])
        self.assertIn("objective", data["helps"])
        self.assertEqual(data["impact"]["criteria"], ["AC-001-1", "AC-001-2"])
        self.assertIn("question Q-001 is open", [g["what"] for g in data["gaps"]])

    def test_it_writes_nothing_but_the_derived_graph(self):
        self.pack("FEAT-001")
        before = digests(self.root)
        for ref in ("FEAT-001", "Q-001", "general", "AC-001-2", "CR-001", "nothing here"):
            run("pack", ref, "--cwd", str(self.root))
        run("search", "refund", "--cwd", str(self.root))
        self.assertEqual(digests(self.root), before)
        fresh = digests(FIXTURE)
        self.assertEqual({k: v for k, v in before.items() if k in fresh}, fresh)

    def test_a_criterion_or_a_question_explains_its_feature(self):
        self.assertEqual(self.pack("AC-001-2")["features"], ["FEAT-001"])
        question = self.pack("Q-001")
        self.assertEqual(question["features"], ["FEAT-001"])
        self.assertIn("FEAT-001", question["impact"]["features"])

    def test_a_group_lists_its_features_without_one_state(self):
        data = self.pack("general")
        self.assertEqual(data["features"], ["FEAT-001", "FEAT-002"])
        self.assertNotIn("state", data)
        self.assertEqual([r["feature"] for r in data["feature_states"]], ["FEAT-001", "FEAT-002"])

    def test_a_name_that_fits_several_items_lists_them_and_never_picks(self):
        code, out, err = run("pack", "refund", "--cwd", str(self.root))
        self.assertEqual((code, out), (3, ""))
        self.assertIn("candidate: REF:FEAT-001", err)
        self.assertIn("candidate: REF:FEAT-002", err)

    def test_an_unknown_name_offers_the_files_that_hold_the_words(self):
        code, out, err = run("pack", "approved window", "--cwd", str(self.root))
        self.assertEqual((code, out), (3, ""))
        self.assertIn("no item is known as", err)
        hits = cli.search(self.root, ["refund", "window"])
        self.assertTrue(hits)
        self.assertEqual(cli.search(self.root, ["refund", "zebra-word"]), [])
        with self.assertRaises(ValueError):
            cli.search(self.root, [" "])

    def test_no_project_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as empty:
            code, _, err = run("pack", "FEAT-001", "--cwd", empty)
        self.assertEqual(code, 2)
        self.assertIn("/ps-start", err)

    def test_it_names_no_script_and_no_code_in_what_a_person_reads(self):
        for ref in ("FEAT-001", "FEAT-002"):
            data = self.pack(ref)
            told = json.dumps([data["next"], data["gaps"]])
            self.assertNotRegex(told, r"\.py\b|plan\b|code\b|design")

    def test_it_works_installed_alone(self):
        with tempfile.TemporaryDirectory() as alone:
            shutil.copytree(ROOT / "skills/ps-explain", Path(alone) / "ps-explain")
            script = Path(alone) / "ps-explain/scripts/explain.py"
            done = subprocess.run(
                [sys.executable, "-B", script, "pack", "FEAT-001", "--cwd", self.root],
                capture_output=True,
                text=True,
            )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("item: REF:FEAT-001", done.stdout)


class AcceptedTests(test_increment.Base):
    """FEAT-001 accepted, its tasks written and confirmed."""

    def change(self, data):
        return [s for s in data["next"] if s["say"].startswith("change FEAT-001")]

    def test_an_accepted_feature_changes_in_place_and_takes_a_status(self):
        data = cli.pack(self.root, None, "FEAT-001")
        self.assertIn("edit FEAT-001 itself", self.change(data)[0]["what"])
        self.assertTrue(data["state"]["tasks"])
        self.assertTrue(data["helps"]["rule"][0].startswith("BR-001: "))
        missing = " ".join(g["what"] for g in data["gaps"])
        self.assertIn("BO-001, which is nowhere", missing)
        self.assertNotIn("BR-001", missing, "a rule the feature states is defined")
        self.assertIn("FEAT-001 is done", [s["say"] for s in data["next"]])
        self.assertNotIn("sync the status of FEAT-001", [s["say"] for s in data["next"]])

    def test_a_done_feature_takes_a_change_request(self):
        self.build()
        data = cli.pack(self.root, None, "TASK-001-1")
        self.assertEqual(data["features"], ["FEAT-001"])
        self.assertIn("open a change request", self.change(data)[0]["what"])
        self.assertEqual(len(data["next"]), 1)

    def test_a_published_feature_shows_its_key_and_the_status_there(self):
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "PROJ-7", "State": "published"},
            "ps-ship",
        )
        tracker.write_pulled(
            self.base,
            {
                "synced": "2026-01-02",
                "items": {
                    "REF:FEAT-001": {
                        "key": "PROJ-7",
                        "tracker": "In QA",
                        "local": "in-progress",
                    }
                },
            },
        )
        data = cli.pack(self.root, None, "FEAT-001")
        self.assertEqual(data["state"]["tracker"]["statuses"], {"FEAT-001": "In QA"})
        self.assertEqual(data["state"]["tracker"]["last_sync"], "2026-01-02")
        self.assertIn("sync the status of FEAT-001", [s["say"] for s in data["next"]])
        by_key = cli.pack(self.root, None, "tracker:PROJ-7")
        self.assertEqual(by_key["features"], ["FEAT-001"])


if __name__ == "__main__":
    unittest.main()
