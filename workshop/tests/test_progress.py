"""Every feature and task has one status set; the late feature states follow the tasks."""

import json
import unittest

from kitlib import chain, graph, live, markdown, progress, schema
from tests.test_chain import ChainTests
from tests.test_workflow import WorkflowTestCase


class StatusFlowTests(WorkflowTestCase):
    """Task statuses come from the tracker status sync; the feature follows them."""

    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature

    def setUp(self):
        super().setUp()
        self.accept_feature()
        self.tasks_path = self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")

    def move(self, tid, state, reason=""):
        return progress.set_task_status(self.root, "REF", tid, state, reason)

    def test_the_two_kinds_each_have_a_status_set(self):
        for kind in ("feature", "task"):
            self.assertIn("done", schema.STATUSES[kind])
        self.assertEqual(tuple(schema.STATUSES["task"]), markdown.TASK_PROGRESS)
        self.assertNotIn("plan", schema.STATUSES)

    def test_tasks_move_the_feature(self):
        out = self.move("TASK-001-1", "in-progress")
        self.assertEqual(out["feature"], "in-development")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        self.move("TASK-001-1", "done")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        out = self.move("TASK-001-2", "done")
        self.assertEqual(out["feature"], "done")
        self.assertEqual(out["criteria_missing_evidence"], [])
        self.assertEqual(progress.status_of(self.draft), "done")
        # Built: a task does not move again in place; a change is a nested CR.
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            self.move("TASK-001-2", "in-progress")
        self.assertEqual(progress.status_of(self.draft), "done")

    def test_status_writes_keep_the_confirmed_tasks_fresh(self):
        self.move("TASK-001-1", "in-progress")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")
        self.assertIn("Status by: ", self.tasks_path.read_text())

    def test_a_task_starts_only_after_its_dependencies_are_done(self):
        text = self.tasks_path.read_text()
        head, _, tail = text.partition("### TASK-001-2")
        self.tasks_path.write_text(
            head + "### TASK-001-2" + tail.replace("Do:", "Depends on: TASK-001-1\nDo:", 1)
        )
        with self.assertRaisesRegex(ValueError, r"waits for TASK-001-1 \(not-started\)"):
            self.move("TASK-001-2", "in-progress")
        self.move("TASK-001-1", "done")
        self.assertEqual(
            self.move("TASK-001-2", "in-progress")["tasks"]["TASK-001-2"], "in-progress"
        )

    def test_bad_states_and_unknown_tasks_are_refused(self):
        with self.assertRaisesRegex(ValueError, "status must be one of"):
            self.move("TASK-001-1", "planned")
        with self.assertRaisesRegex(ValueError, "has no task TASK-001-9"):
            self.move("TASK-001-9", "done")
        with self.assertRaisesRegex(ValueError, "blocked needs a reason"):
            self.move("TASK-001-1", "blocked")
        self.move("TASK-001-1", "blocked", "waiting for the card provider")
        self.assertIn("Blocked because: waiting for the card provider", self.tasks_path.read_text())

    def test_status_refreshes_the_console_data_once_it_exists(self):
        data = self.root / ".metadata/generated/data/tasks.json"
        self.assertFalse(data.exists(), "no data files are made for a project without them")
        self.assertEqual(live.refresh(self.root, "REF"), [])
        self.move("TASK-001-1", "done")
        live.refresh(self.root, "REF")
        rows = {t["id"]: t for t in json.loads(data.read_text())["rows"]}
        self.assertEqual(rows["REF:TASK-001-1"]["progress"], "done")
        digests = {
            json.loads(p.read_text()).get("inputsDigest")
            for p in data.parent.glob("*.json")
            if p.name != "index.json"
        }
        self.assertEqual(len(digests), 1, "every kind is rebuilt from the same inputs")

    def test_views_show_each_status_and_its_progress(self):
        self.move("TASK-001-1", "done")
        graph.build(self.root, "REF")
        # A feature has no folder of its own: the group board carries its progress.
        board = (self.root / "features/general/INDEX.md").read_text()
        self.assertEqual(board.splitlines()[0], "# features/general")
        self.assertRegex(board, r"\| \[FEAT-001\]\(FEAT-001.md\) \|[^\n]*\| 1/2 \|")
        self.assertIn("deliver TASK-001-2", board)
        root = (self.root / "INDEX.md").read_text().splitlines()
        self.assertEqual(root[1], "Up: none (this is the root board)")


class JiraStateTests(unittest.TestCase):
    """One feature-to-Jira mapping, keyed by the delivery state derived from the files."""

    def test_each_feature_status_has_one_delivery_state(self):
        cases = {
            "draft": "spec",
            "in-review": "review",
            "ready-to-publish": "accepted",
            "published": "accepted",
            "in-development": "in-development",
            "done": "done",
            "superseded": "withdrawn",
        }
        for status, want in cases.items():
            self.assertEqual(progress.delivery_state(status), want, status)
        self.assertEqual(progress.delivery_state("published", shipped=True), "shipped")

    def test_the_tracker_status_maps_to_a_task_status_and_a_saved_answer_wins(self):
        from kitlib import tracker

        manifest = tracker.save_map({"tracker": {"kind": "jira"}}, {"Selected": "in-progress"})
        mapping = tracker.status_map(tracker.of(manifest), manifest)
        self.assertTrue(set(mapping.values()) <= set(progress.TASK_STATES))
        self.assertEqual(mapping["in progress"], "in-progress")
        self.assertEqual(mapping["done"], "done")
        self.assertEqual(mapping["selected"], "in-progress")


if __name__ == "__main__":
    unittest.main()
