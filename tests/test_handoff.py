"""Hand-off decisions between stations (kitlib.handoff). Pure logic; no workspace needed."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import handoff  # noqa: E402


def row(rid, station, condition, kind="feat", questions=None, blockers=None, split=False):
    r = {"id": rid, "station": station, "condition": condition, "kind": kind}
    r["blockers"] = blockers or []
    if questions:
        r["questions"] = questions
    if split:
        r["split_accepted"] = True
    return r


F1, F2 = "REF:FEAT-001", "REF:FEAT-002"


class AutoFlow(unittest.TestCase):
    def test_finished_spec_submits_and_continues_to_review(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], done="ps-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("continue", "ps-craft"))
        self.assertEqual(a["transitions"], [{"item": F1, "action": "submit-review"}])

    def test_blocking_question_waits_and_siblings_go_on(self):
        rows = [
            row(F1, "spec", "in-progress"),
            row(F2, "spec", "in-progress", questions=["Q-001 x"]),
        ]
        a = handoff.decide(rows, done="ps-craft")
        self.assertEqual(a["items"], [F1])
        self.assertEqual([w["kind"] for w in a["waiting"]], ["input"])

    def test_review_is_a_human_gate(self):
        a = handoff.decide([row(F1, "review", "in-progress")], done="ps-craft")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["waiting"][0]["kind"], "decision")

    def test_a_named_delivered_item_is_done(self):
        a = handoff.decide([row(F1, "deliver", "complete")], named=True)
        self.assertEqual((a["mode"], a["next_skill"]), ("done", None))
        self.assertEqual(a["complete"], [F1])

    def test_ba_line_ends_in_every_flow_and_signoff_mode(self):
        for flow in ("auto", "guided", "step"):
            for signoff in ("optional", "required"):
                with self.subTest(flow=flow, signoff=signoff):
                    a = handoff.decide(
                        [row(F1, "deliver", "complete")],
                        done="ps-craft",
                        flow=flow,
                        signoff=signoff,
                    )
                    self.assertEqual((a["mode"], a["next_skill"]), ("done", None))

    def test_ba_work_keeps_running_beside_a_delivered_row(self):
        rows = [row(F1, "spec", "in-progress"), row(F2, "deliver", "in-progress")]
        a = handoff.decide(rows)
        self.assertEqual((a["mode"], a["next_skill"], a["items"]), ("continue", "ps-craft", [F1]))
        self.assertNotIn(F2, a["items"])

    def test_ba_work_continues_after_craft_beside_a_delivered_row(self):
        rows = [row(F1, "deliver", "complete"), row(F2, "spec", "in-progress")]
        a = handoff.decide(rows, done="ps-craft")
        self.assertEqual((a["mode"], a["next_skill"], a["items"]), ("continue", "ps-craft", [F2]))
        self.assertEqual(a["transitions"], [{"item": F2, "action": "submit-review"}])
        self.assertNotIn(F1, a["items"])

    def test_finished_ba_line_hands_over_the_delivered_items_by_name(self):
        a = handoff.decide([row(F1, "deliver", "complete")], done="ps-craft")
        self.assertEqual(a["mode"], "done")
        self.assertIn(F1, a["say"])
        self.assertIn("ready for the team", a["say"])

    def test_a_built_feature_is_reported_not_waited_on(self):
        r = row(F1, "deliver", "in-progress")
        r["status"] = "in-development"
        a = handoff.decide([r], done="ps-craft")
        self.assertEqual((a["mode"], a["building"]), ("done", [F1]))
        self.assertIn("Being built", a["say"])

    def test_done_never_offers_publication(self):
        a = handoff.decide([row(F1, "deliver", "complete")], done="ps-craft")
        self.assertEqual(a["mode"], "done")
        self.assertNotIn("publish", a["reason"].lower())

    def test_publish_station_never_continues(self):
        self.assertEqual(handoff.decide([row(F1, "publish", "in-progress")])["mode"], "stop")

    def test_unknown_state_waits_without_blocking_siblings(self):
        rows = [row(F1, "spec", "unknown", blockers=["forked"]), row(F2, "spec", "not-started")]
        a = handoff.decide(rows)
        self.assertEqual((a["next_skill"], a["items"]), ("ps-craft", [F2]))
        self.assertEqual(a["waiting"][0]["kind"], "blocked")

    def test_shape_ends_at_split_acceptance(self):
        a = handoff.decide([row(F1, "shape", "in-progress")], done="ps-craft")
        self.assertEqual(a["mode"], "stop")

    def test_until_stops_after_the_named_station(self):
        # A finished draft submits to review, which is the station beyond the limit.
        submitted = row(F1, "spec", "in-progress")
        submitted["feature_written"] = True
        a = handoff.decide([submitted], done="ps-craft", until="spec")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["held_by_until"], [F1])

    def test_no_progress_is_a_stop(self):
        # The run wrote features and this one still has none: nothing moved, so it stops.
        written = row(F1, "spec", "not-started")
        written["feature_written"] = True
        a = handoff.decide([written], done="ps-craft")
        self.assertEqual(a["mode"], "stop")

    def test_empty_board_uses_routed_fallback(self):
        a = handoff.decide([], fallback="ps-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("continue", "ps-craft"))


class OtherFlows(unittest.TestCase):
    def test_guided_asks_once(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], flow="guided", done="ps-craft")
        self.assertEqual(a["mode"], "confirm")
        self.assertIn("ps-craft", a["ask"])

    def test_step_stops_and_names_the_next_station(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], flow="step", done="ps-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("stop", "ps-craft"))

    def test_required_signoff_waits_for_evidence(self):
        a = handoff.decide([row(F1, "review", "in-progress")], signoff="required", done="ps-craft")
        self.assertIn("evidence", a["waiting"][0]["why"])


if __name__ == "__main__":
    unittest.main()
