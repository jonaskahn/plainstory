"""What ps-ship writes in the project ends in a commit: keys after a publish, statuses
after a sync. Real git."""

import io
import json
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import checkpoint, gitignore, publish, writelog
from tests import test_tracker, test_workflow
from tests.test_checkpoint import GIT, git

KEY = "REF:FEAT-001=acme/shop#3"
FINISH = str(Path(__file__).resolve().parents[2] / "skills/_shared/scripts/finish.py")


@unittest.skipUnless(GIT, "git is not installed")
class SavedCase(test_workflow.WorkflowTestCase):
    promote = test_workflow.PublishTests.promote
    cli = test_tracker.PublishToGitHubTests.cli
    token = test_tracker.PublishToGitHubTests.token

    def setUp(self):
        super().setUp()
        test_tracker.workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        self.promote()
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "user.email", "t@example.test")
        git(self.root, "config", "commit.gpgsign", "false")
        gitignore.ensure_spec_ignores(self.root)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "start")

    def record(self):
        _, levels = self.token()
        confirm = f"PUBLISH REF:FEAT-001 {levels['short_hash']}"
        code, out, err = self.cli(
            "record", "--level", "feature", "--confirm", confirm, "--key", KEY
        )
        self.assertEqual(code, 0, out + err)

    def finish(self):
        return checkpoint.commit(self.root, "REF", "ps-ship", "FEAT-001 publish record")


class PublishSavedTests(SavedCase):
    def test_the_keys_are_committed_and_a_fresh_clone_updates(self):
        self.record()
        self.assertEqual(self.finish().status, "committed")
        self.assertIn("acme/shop#3", git(self.root, "show", "HEAD:.metadata/id-registry.md"))
        clone = self.root.parent / "clone"
        subprocess.run([GIT, "clone", "-q", str(self.root), str(clone)], check=True)
        report = clone / ".metadata/generated/lint-report.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(self.root / ".metadata/generated/lint-report.md", report)
        row = publish.confirmed_levels(publish.context(clone, "FEAT-001", "REF"), "feature")
        self.assertEqual(
            (row["rows"][0]["action"], row["rows"][0]["key"]), ("update", "acme/shop#3")
        )

    def test_the_commit_leaves_another_skills_work_alone(self):
        self.record()
        other = self.root / "features/general/FEAT-002.md"
        other.write_text("# feature\n")
        result = self.finish()
        self.assertEqual(result.left, ["features/general/FEAT-002.md"])


class StatusSavedTests(SavedCase):
    """A sync writes `Status:` lines into the BA's files; its commit takes them and no more."""

    def setUp(self):
        super().setUp()
        self.record()
        self.finish()

    def sync(self, status="In progress"):
        out = io.StringIO()
        with redirect_stdout(out):
            code = test_tracker.status_sync.main(
                ["sync", "--cwd", str(self.root), "--remote", f"acme/shop#3={status}"]
            )
        self.assertEqual(code, 0, out.getvalue())

    def test_the_statuses_and_the_last_sync_are_committed(self):
        self.sync()
        self.assertEqual(self.finish().status, "committed")
        text = git(self.root, "show", "HEAD:features/general/FEAT-001.md")
        self.assertIn("Status: in-progress", text)
        self.assertIn("status: in-development", text)
        self.assertIn("in-progress", git(self.root, "show", "HEAD:.metadata/tracker-status.json"))
        self.assertEqual(git(self.root, "status", "--short"), "")

    def finish_script(self):
        done = subprocess.run(
            [sys.executable, FINISH, "--skill", "ps-ship", "--subject", "status sync"]
            + ["--cwd", str(self.root), "--item", "REF:FEAT-001"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return " ".join(json.loads(done.stdout)["checkpoint"])

    def test_the_finish_step_commits_a_feature_another_skill_logged_first(self):
        # As in a real project: ps-craft reserved the feature in a logged write, wrote it by hand
        # and committed it. Finish then stamps the recap on top of the status.
        log = self.base / ".metadata/write-log.md"
        run = writelog.new_run_id()
        writelog.intent(log, run, 1, "ps-craft", "reserve", "FEAT-001")
        name = "features/general/FEAT-001.md"
        writelog.result(log, run, 1, "ok", f"file={name}@e3b0c44298fc")
        git(self.root, "commit", "-q", "-am", "reserved")
        self.sync()
        self.assertIn("committed", self.finish_script())
        text = git(self.root, "show", f"HEAD:{name}")
        self.assertIn("Status: in-progress", text)
        self.assertIn("progress: in-progress", text, "the recap goes in with the status")

    def test_the_finish_step_stops_at_an_edit_made_after_the_sync(self):
        self.sync()
        self.draft.write_text(self.draft.read_text().replace("## Goal", "## The goal", 1))
        self.assertIn("blocked", self.finish_script())

    def test_two_syncs_before_one_commit_are_one_change(self):
        self.sync()
        self.sync("Done")
        self.assertEqual(self.finish().status, "committed")
        self.assertIn("status: done", git(self.root, "show", "HEAD:features/general/FEAT-001.md"))

    def test_an_edit_made_before_the_sync_is_never_taken_along(self):
        self.draft.write_text(self.draft.read_text().replace("## Goal", "## The goal", 1))
        self.assertNotEqual(git(self.root, "status", "--short"), "", "the edit is not committed")
        self.sync()
        result = self.finish()
        self.assertEqual(result.status, "blocked")
        self.assertIn("features/general/FEAT-001.md", result.detail)


if __name__ == "__main__":
    unittest.main()
