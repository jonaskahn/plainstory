"""The person says where the work stands ("FEAT-001 is done"): no tracker is needed."""

import io
import json
from contextlib import redirect_stderr, redirect_stdout

from kitlib import increment, markdown, progress, recordops, rtm, tracker, workspace
from tests import test_increment, test_tracker

status_sync = test_tracker.status_sync


class ByWordCase(test_increment.Base):
    def say(self, *pairs):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = status_sync.main(["set", *pairs, "--cwd", str(self.root)])
        return code, json.loads(out.getvalue() or "{}"), err.getvalue()

    def states(self):
        blocks = progress.task_blocks(self.base, "FEAT-001")
        return [markdown.task_progress(b) for b in blocks.values()]

    def status(self):
        return progress.status_of(self.draft)


class SetByWordTests(ByWordCase):
    def test_a_task_then_the_whole_feature_without_a_tracker(self):
        code, said, err = self.say("TASK-001-1=in-progress")
        self.assertEqual(code, 0, err)
        self.assertEqual(said["written"], ["TASK-001-1: not-started → in-progress"])
        self.assertEqual(self.status(), "in-development")
        self.assertNotIn("on_tracker", said)
        code, said, err = self.say("FEAT-001=done")
        self.assertEqual((code, said["features"]), (0, {"FEAT-001": "done"}), err)
        self.assertEqual(self.states(), ["done", "done"])
        self.assertEqual(increment.route(self.base, "FEAT-001"), "nested")

    def test_in_progress_and_blocked_leave_finished_tasks_alone(self):
        self.say("TASK-001-1=done")
        self.say("FEAT-001=in-progress")
        self.assertEqual(self.states(), ["done", "in-progress"])
        code, _, err = self.say("FEAT-001=blocked")
        self.assertEqual(code, 2)
        self.assertIn("--reason", err)
        self.say("FEAT-001=blocked", "--reason", "the bank has not answered")
        self.assertEqual(self.states(), ["done", "blocked"])
        self.assertIn("Blocked because: the bank has not answered", self.draft.read_text())

    def test_an_open_dependency_is_told_and_the_status_stands(self):
        head, mark, tail = self.draft.read_text().partition("### TASK-001-2")
        self.draft.write_text(head + mark + tail.replace("\n", "\nDepends on: TASK-001-1\n", 1))
        code, said, err = self.say("TASK-001-2=done")
        self.assertEqual(code, 0, err)
        self.assertEqual(said["waits"], ["TASK-001-2 was waiting for TASK-001-1 (not-started)"])
        self.assertEqual(self.states(), ["not-started", "done"])

    def test_what_cannot_take_a_status_says_why(self):
        for pair, words in (
            ("FEAT-001=shipped", "one of not-started"),
            ("BR-001=done", "belongs to a task, a feature or a change request"),
            ("TASK-001-9=done", "has no task TASK-001-9"),
            ("FEAT-009=done", "not written yet"),
        ):
            code, _, err = self.say(pair)
            self.assertEqual(code, 2, pair)
            self.assertIn(words, err)
        self.assertEqual(self.states(), ["not-started", "not-started"])

    def test_a_feature_that_is_not_accepted_takes_no_status(self):
        progress.set_status(self.draft, "in-review")
        code, _, err = self.say("FEAT-001=done")
        self.assertEqual(code, 2)
        self.assertIn("once it is accepted", err)

    def test_the_tracker_wins_at_the_next_sync(self):
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        rtm.registry_upsert(
            self.root / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "acme/shop#5", "State": "published"},
            "ps-ship",
        )
        _, said, _ = self.say("FEAT-001=done")
        self.assertEqual(said["on_tracker"], {"FEAT-001": "acme/shop#5"})
        self.assertIn("The tracker was not told", said["note"])
        out = io.StringIO()
        with redirect_stdout(out):
            status_sync.main(
                ["sync", "--cwd", str(self.root), "--remote", "acme/shop#5=In progress"]
            )
        self.assertIn(
            "| FEAT-001 | acme/shop#5 | In progress | done → in-development |",
            (json.loads(out.getvalue())["table"]),
        )
        self.assertEqual(self.states(), ["in-progress", "in-progress"])


class TakenBackTests(ByWordCase):
    """A status set by mistake is taken back, unless something already relies on it."""

    def test_a_done_feature_goes_back_to_accepted(self):
        self.say("FEAT-001=done")
        code, said, err = self.say("FEAT-001=not-started")
        self.assertEqual((code, said["features"]), (0, {"FEAT-001": "ready-to-publish"}), err)
        self.assertEqual(self.states(), ["not-started", "not-started"])
        self.assertEqual(increment.route(self.base, "FEAT-001"), "in-place")

    def test_one_task_or_the_whole_feature_reopens(self):
        self.say("FEAT-001=done")
        _, said, _ = self.say("TASK-001-2=in-progress")
        self.assertEqual(said["features"], {"FEAT-001": "in-development"})
        self.assertEqual(self.states(), ["done", "in-progress"])
        self.say("FEAT-001=done")
        self.say("FEAT-001=in-progress")
        self.assertEqual(self.states(), ["in-progress", "in-progress"])

    def test_what_the_tracker_calls_done_is_reopened_there(self):
        self.say("FEAT-001=done")
        tracker.write_pulled(
            self.base,
            {
                "synced": "2026-12-20",
                "items": {"REF:FEAT-001": {"key": "SHOP-1", "tracker": "Done", "local": "done"}},
            },
        )
        code, _, err = self.say("FEAT-001=in-progress")
        self.assertEqual(code, 2)
        self.assertIn("SHOP-1 is Done on the tracker", err)
        self.assertEqual(self.status(), "done")

    def test_a_change_request_on_the_done_feature_holds_it(self):
        self.say("FEAT-001=done")
        ctx = recordops.Ctx(self.root, "REF", "ps-craft")
        plan, _ = recordops.change_of(
            ctx, "FEAT-001", "Refund shipping too", "customers asked", {"decided_by": "self"}
        )
        recordops.execute(ctx, plan, "change-nested", "CR")
        code, _, err = self.say("FEAT-001=in-progress")
        self.assertEqual(code, 2)
        self.assertIn(f"Withdraw {plan.made[0]} first", err)
