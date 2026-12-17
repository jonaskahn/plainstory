"""The BA line never waits for the Dev role: tasks route to ps-craft from a generic continue."""

import unittest

from kitlib import chain, groups, handoff, lifecycle
from tests.support import put
from tests.test_chain import ChainTests
from tests.test_workflow import WorkflowTestCase


def row(feat, station, condition, **extra):
    return {"id": f"REF:{feat}", "station": station, "condition": condition, **extra}


class HandoffTests(unittest.TestCase):
    def test_tasks_to_write_continue_into_sw_craft_while_a_feature_is_built(self):
        rows = [
            row("FEAT-001", "deliver", "in-progress", status="in-development"),
            row("FEAT-002", "tasks", "not-started", tasks="missing"),
            row("FEAT-003", "tasks", "in-progress", tasks="stale-feature"),
        ]
        answer = handoff.decide(rows)
        self.assertEqual(answer["mode"], "continue")
        self.assertEqual(answer["next_skill"], "ps-craft")
        self.assertEqual(answer["items"], ["REF:FEAT-002", "REF:FEAT-003"])
        self.assertEqual(answer["building"], ["REF:FEAT-001"])

    def test_a_feature_being_built_leaves_nothing_for_the_ba(self):
        answer = handoff.decide(
            [row("FEAT-001", "deliver", "in-progress", status="in-development")]
        )
        self.assertEqual(answer["mode"], "done")
        self.assertIn("Being built: REF:FEAT-001", answer["say"])

    def test_written_tasks_wait_for_the_owner_after_sw_craft(self):
        rows = [row("FEAT-002", "tasks", "in-progress", tasks="unconfirmed")]
        answer = handoff.decide(rows, done="ps-craft")
        self.assertEqual(answer["mode"], "stop")
        self.assertEqual(answer["waiting"][0]["kind"], "decision")

    def test_held_tasks_go_back_to_sw_craft(self):
        held = row("FEAT-002", "tasks", "blocked", blockers=["FEAT-003 feature not accepted"])
        self.assertEqual(handoff.fixer(held, "FEAT-003 feature not accepted"), "ps-craft")

    def test_until_review_holds_the_tasks_station(self):
        answer = handoff.decide([row("FEAT-002", "tasks", "not-started")], until="review")
        self.assertEqual(answer["held_by_until"], ["REF:FEAT-002"])


class LifecycleTasksStationTests(WorkflowTestCase):
    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature

    def test_an_accepted_feature_sits_at_tasks_until_they_are_confirmed(self):
        self.accept_feature()
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "tasks")
        self.tasks()
        board = lifecycle.feature(self.base, "REF:FEAT-001")
        self.assertEqual((board["station"], board["tasks"]), ("tasks", "unconfirmed"))
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "deliver")


class IsolationCase(WorkflowTestCase):
    """The helpers of ChainTests, without running its tests again."""

    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature
    accept = ChainTests.accept
    dec = ChainTests.dec
    feature_doc = ChainTests.feature_doc
    whole = ChainTests.whole

    def question(self, ident="Q-001", stage="dev", feat="FEAT-001", status="open"):
        put(
            self.base / f"questions/{ident}.md",
            f"---\nid: {ident}\ntype: q\nscope: REF\ntitle: Which queue\nstatus: {status}\n"
            f"stage: {stage}\nblocking: true\naffects: [REF:{feat}]\n---\n\nWhich queue?\n",
        )


class PendingDecisionIsolationTests(IsolationCase):
    def test_a_pending_decision_never_holds_ba_rounds_or_tasks(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.dec("DEC-009", "REF:FEAT-001")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["feature"]["pending"], ["DEC-009"])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")

    def test_a_sibling_decision_does_not_stop_another_feature_confirming_tasks(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.dec("DEC-009", "REF:FEAT-002")
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")


class DevQuestionIsolationTests(IsolationCase):
    def test_a_dev_question_never_holds_ba_rounds_or_tasks(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.question(stage="dev", feat="FEAT-001")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")

    def test_a_spec_question_still_stops_review(self):
        self.question(ident="Q-002", stage="spec")
        self.draft.write_text(self.draft.read_text().replace("status: in-review", "status: draft"))
        with self.assertRaisesRegex(ValueError, "open questions are unanswered: Q-002"):
            lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")

    def test_a_dev_question_does_not_stop_review(self):
        self.question(ident="Q-002", stage="dev")
        self.draft.write_text(self.draft.read_text().replace("status: in-review", "status: draft"))
        preview = lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")
        self.assertFalse(preview["applied"])


class GroupOrderIsolationTests(IsolationCase):
    def test_an_earlier_business_group_still_holds_a_later_one(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.assertEqual(
            chain.gate(self.base, "features", "reports"),
            ["group general still has features to accept; finish them first"],
        )

    def test_sibling_approval_and_dependency_waits_are_kept(self):
        self.accept_feature()
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        held = chain.tasks_gate(self.base, "FEAT-001")
        self.assertEqual(len(held), 1)
        self.assertIn("FEAT-002 (group general): feature is not accepted yet", held[0])
        self.accept("FEAT-002")
        self.assertEqual(
            chain.tasks_gate(self.base, "FEAT-002"),
            ["FEAT-002: waits for FEAT-001, whose tasks are not written yet"],
        )


if __name__ == "__main__":
    unittest.main()
