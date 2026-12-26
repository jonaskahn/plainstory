"""What ps-ship writes in the project ends in a commit: keys after a publish. Real git."""

import shutil
import subprocess
import unittest

from kitlib import checkpoint, gitignore, publish
from tests import test_tracker, test_workflow
from tests.test_checkpoint import GIT, git

KEY = "REF:FEAT-001=acme/shop#3"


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


if __name__ == "__main__":
    unittest.main()
