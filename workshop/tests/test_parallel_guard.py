import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/_shared/scripts/parallel_guard.py"
ALLOW = (
    "FEAT-001=features/general/FEAT-001.*,diagrams/FEAT-001-*",
    "FEAT-002=features/general/FEAT-002.*,diagrams/FEAT-002-*",
)


class ParallelGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "scope"
        for folder in ("features/general", "diagrams", ".metadata"):
            (self.root / folder).mkdir(parents=True)
        (self.root / "questions").mkdir(parents=True, exist_ok=True)
        (self.root / "questions/Q-001.md").write_text("question\n", encoding="utf-8")
        (self.root / ".metadata/id-registry.md").write_text("registry\n", encoding="utf-8")
        self.before = Path(self.temp.name) / "before.json"
        self.run_cli("snapshot", "--scope-root", str(self.root), "--out", str(self.before))

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=15
        )

    def verify(self, *allow, extra=()):
        flags = [a for item in (allow or ALLOW) for a in ("--allow", item)]
        return self.run_cli(
            "verify", "--scope-root", str(self.root), "--before", str(self.before), *flags, *extra
        )

    def write(self, rel, text="x\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_each_worker_in_its_own_files_is_clean(self):
        self.write("features/general/FEAT-001.md")
        self.write("diagrams/FEAT-001-flow.svg")
        self.write("features/general/FEAT-002.md")
        self.write("diagrams/FEAT-002-flow.json")
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("clean", result.stdout)

    def test_write_to_a_shared_file_is_stray(self):
        self.write("features/general/FEAT-001.md")
        self.write(".metadata/id-registry.md", "tampered\n")
        result = self.verify()
        self.assertEqual(result.returncode, 1)
        self.assertIn("STRAY changed .metadata/id-registry.md", result.stdout)

    def test_new_record_and_deletion_are_stray(self):
        self.write("questions/Q-002.md")
        (self.root / "questions/Q-001.md").unlink()
        result = self.verify("FEAT-001=features/general/FEAT-001.*", extra=("--json",))
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertEqual(data["stray"], ["questions/Q-001.md", "questions/Q-002.md"])
        self.assertEqual(data["changes"]["questions/Q-001.md"], "deleted")

    def test_sibling_write_is_attributed_to_the_sibling(self):
        self.write("features/general/FEAT-002.md")
        result = self.verify("FEAT-001=features/general/FEAT-001.*")
        self.assertEqual(result.returncode, 1)
        self.assertIn("STRAY created features/general/FEAT-002.md", result.stdout)

    def test_two_owners_of_one_file_collide(self):
        self.write("features/general/FEAT-001.md")
        result = self.verify("A=features/general/FEAT-001.*", "B=features/general/*.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("COLLISION features/general/FEAT-001.md: owned by A, B", result.stdout)

    def test_star_does_not_cross_a_folder(self):
        self.write("features/general/FEAT-001.assets/extra.md")
        result = self.verify()
        self.assertEqual(result.returncode, 1)
        self.assertIn("STRAY", result.stdout)

    def test_double_star_crosses_folders(self):
        self.write("features/general/FEAT-001.assets/extra.md")
        result = self.verify("FEAT-001=features/general/**")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_only_checks_one_finished_worker_while_a_sibling_still_writes(self):
        self.write("features/general/FEAT-001.md")
        self.write("features/general/FEAT-002.md")
        result = self.verify(extra=("--only", "FEAT-001", "--json"))
        self.assertEqual(result.returncode, 0, result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual(data["owned"], {"FEAT-001": ["features/general/FEAT-001.md"]})
        self.assertNotIn("features/general/FEAT-002.md", data["changes"])

    def test_only_still_fails_on_a_stray_write(self):
        self.write("features/general/FEAT-001.md")
        self.write(".metadata/id-registry.md", "tampered\n")
        result = self.verify(extra=("--only", "FEAT-001"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("STRAY changed .metadata/id-registry.md", result.stdout)

    def test_only_needs_a_known_worker(self):
        self.assertEqual(self.verify(extra=("--only", "FEAT-009")).returncode, 2)

    def test_ignored_files_are_left_out(self):
        self.write(".metadata/generated/data/tasks.json")
        self.write(".metadata/run/progress/FEAT-001.json")
        result = self.verify(
            extra=("--ignore", ".metadata/generated/**", "--ignore", ".metadata/run/progress/*")
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.verify(extra=("--ignore", "../x")).returncode, 2)

    def test_bad_input_exits_two(self):
        self.assertEqual(self.verify("no-equals-sign").returncode, 2)
        self.assertEqual(self.verify("W=../outside").returncode, 2)
        self.assertEqual(self.run_cli("verify", "--scope-root", "/missing").returncode, 2)


FEATURE = (
    "---\nid: FEAT-002\nstatus: ready-for-dev\naliases: []\ntasks_hash: abc\n---\n\n# Feature\n"
)
TASKS = (
    FEATURE
    + """
## Tasks

Status: this line is not a task's progress

### TASK-002-1 - Build the list

Do:
- Write the query.

Done when: the list shows.
Status: not-started

### TASK-002-2 - Show it

Done when: it renders.
"""
)
FILE = "features/general/FEAT-002.md"  # the feature and, under ## Tasks, its tasks


class BuilderProgressTests(unittest.TestCase):
    """An external builder moves its own fields by hand; anything more is a stray write."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "scope"
        self.write(FILE, TASKS)
        self.write("features/general/FEAT-001.md", "feature\n")
        self.before = Path(self.temp.name) / "before.json"
        self.run_cli("snapshot", "--scope-root", str(self.root), "--out", str(self.before))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=15
        )

    def verify(self, *extra, before=None, flag=True):
        return self.run_cli(
            "verify",
            "--scope-root",
            str(self.root),
            "--before",
            str(before or self.before),
            "--allow",
            "FEAT-001=features/general/FEAT-001.*",
            *(["--builder-progress"] if flag else []),
            "--json",
            *extra,
        )

    def judge(self, **kwargs):
        result = self.verify(**kwargs)
        return result.returncode, json.loads(result.stdout)

    def edit_tasks(self, old, new):
        self.write(FILE, self.read(FILE).replace(old, new))

    def test_the_snapshot_keeps_the_text_of_feature_files(self):
        data = json.loads(self.before.read_text())
        self.assertEqual(data["version"], 2)
        self.assertEqual(sorted(data["baseline"]), ["features/general/FEAT-001.md", FILE])

    def test_every_field_a_builder_owns_passes_in_the_tasks_section(self):
        self.edit_tasks("Status: not-started\n", "Status: done\nStatus by: tuyen via codex\n")
        self.edit_tasks(
            "Done when: it renders.\n",
            "Done when: it renders.\nStatus: blocked\nBlocked because: waits for DEC-001\n"
            "- Evidence: test_list passes\nChecks: make test\n",
        )
        code, data = self.judge()
        self.assertEqual((code, data["stray"]), (0, []))
        self.assertEqual(data["progress"], [FILE])
        report = self.run_cli(
            "verify",
            "--scope-root",
            str(self.root),
            "--before",
            str(self.before),
            "--builder-progress",
            "--allow",
            "FEAT-001=features/general/FEAT-001.*",
        )
        self.assertIn(f"progress by another agent: {FILE}", report.stdout)
        self.assertNotIn("STRAY", report.stdout)

    def test_without_the_flag_the_same_edit_is_stray(self):
        self.edit_tasks("Status: not-started", "Status: done")
        code, data = self.judge(flag=False)
        self.assertEqual((code, data["stray"]), (1, [FILE]))
        self.assertEqual(data["progress"], [])

    def test_a_rewritten_task_step_is_stray_with_its_reason(self):
        self.edit_tasks("Status: not-started", "Status: done")
        self.edit_tasks("Write the query.", "Write another query.")
        code, data = self.judge()
        self.assertEqual(code, 1)
        self.assertIn("content other than", data["reasons"][FILE])
        report = self.run_cli(
            "verify",
            "--scope-root",
            str(self.root),
            "--before",
            str(self.before),
            "--builder-progress",
            "--allow",
            "FEAT-001=features/general/FEAT-001.*",
        )
        self.assertIn("STRAY changed", report.stdout)
        self.assertIn("not builder progress (content other than", report.stdout)

    def test_front_matter_and_a_deleted_task_are_stray(self):
        self.edit_tasks("tasks_hash: abc", "tasks_hash: changed")
        code, data = self.judge()
        self.assertEqual(code, 1)
        self.assertEqual(data["reasons"][FILE], "front matter other than status changed")
        self.write(FILE, TASKS.split("### TASK-002-2")[0])
        code, data = self.judge()
        self.assertEqual(code, 1)
        self.assertIn("content other than", data["reasons"][FILE])

    def test_a_status_line_outside_a_task_block_is_content(self):
        self.edit_tasks("this line is not a task's progress", "it was edited")
        code, data = self.judge()
        self.assertEqual((code, data["stray"]), (1, [FILE]))

    def test_a_progress_line_inside_a_code_fence_is_content(self):
        self.edit_tasks("Do:\n", "Do:\n```\nStatus: x\n```\n")
        self.before.unlink()
        self.run_cli("snapshot", "--scope-root", str(self.root), "--out", str(self.before))
        self.edit_tasks("Status: x", "Status: y")
        code, _ = self.judge()
        self.assertEqual(code, 1)

    def test_deleting_or_creating_a_file_is_never_progress(self):
        (self.root / FILE).unlink()
        self.write("features/general/FEAT-003.md", "new\n")
        code, data = self.judge()
        self.assertEqual(code, 1)
        self.assertEqual(data["stray"], [FILE, "features/general/FEAT-003.md"])
        self.assertIn("never progress", data["reasons"][FILE])

    def test_a_feature_may_move_only_its_status(self):
        self.write(FILE, TASKS.replace("ready-for-dev", "in-development"))
        code, data = self.judge()
        self.assertEqual((code, data["stray"]), (0, []))
        self.assertEqual(len(data["progress"]), 1)

    def test_a_status_the_builder_does_not_own_is_stray(self):
        for rel, text, old, new in (
            (FILE, TASKS, "ready-for-dev", "approved"),
            (FILE, TASKS, "ready-for-dev", "published"),
        ):
            with self.subTest(rel=rel, status=new):
                self.write(rel, text.replace(f"status: {old}", f"status: {new}"))
                code, data = self.judge()
                self.assertEqual((code, data["stray"]), (1, [rel]))
                self.write(rel, text)

    def test_other_front_matter_or_body_changes_are_stray(self):
        moved = TASKS.replace("ready-for-dev", "in-development")
        self.write(FILE, moved.replace("[]", "[x]"))
        code, data = self.judge()
        self.assertEqual(data["reasons"][FILE], "front matter other than status changed")
        self.write(FILE, moved.replace("# Feature\n", "# Feature\nmore\n"))
        code, data = self.judge()
        self.assertIn("content other than", data["reasons"][FILE])

    def test_a_file_that_is_not_a_snapshot_is_refused(self):
        old = Path(self.temp.name) / "old.json"
        old.write_text(json.dumps(json.loads(self.before.read_text())["files"]), encoding="utf-8")
        self.assertEqual(self.verify(before=old).returncode, 2)

    def test_a_tampered_baseline_is_not_trusted(self):
        data = json.loads(self.before.read_text())
        data["baseline"][FILE] = TASKS.replace("Status: not-started", "Status: done")
        self.before.write_text(json.dumps(data), encoding="utf-8")
        self.edit_tasks("Status: not-started", "Status: done")
        code, data = self.judge()
        self.assertEqual(code, 1)

    def test_a_file_a_worker_owns_is_judged_as_the_workers_not_as_progress(self):
        self.edit_tasks("Write the query.", "Write another query.")
        result = self.run_cli(
            "verify",
            "--scope-root",
            str(self.root),
            "--before",
            str(self.before),
            "--allow",
            f"W={FILE}",
            "--builder-progress",
            "--json",
        )
        data = json.loads(result.stdout)
        self.assertEqual(
            (result.returncode, data["owned"]["W"], data["progress"]),
            (0, [FILE], []),
        )

    def test_an_unrelated_file_is_stray_without_a_builder_reason(self):
        self.write("questions/Q-001.md", "q\n")
        code, data = self.judge()
        self.assertEqual((code, data["reasons"]), (1, {}))


if __name__ == "__main__":
    unittest.main()
