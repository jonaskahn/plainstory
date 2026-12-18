"""Analysis-first rules: discovery questions on an idea, the split gate, light depth."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

from kitlib import purpose, recordops, workspace
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"

BRIEF = """---
id: IDEA-preorder
type: idea
title: Pre-order coffee
---

## Purpose card

Busy office workers in Hanoi get their morning coffee without queuing, so pilot shops sell more.

- Direction: test first — reason: three shop owners will try it.
- Appetite: light; first release a four-week pilot.
- Value: {value}

## Riskiest assumptions

- Shops can confirm an order within two minutes at peak — 90% — {who} (Q-002).

## Mockup map

{mockups}
"""


def write_brief(base, value="Shops pay a small monthly fee.", who="owner-stated", mockups=None):
    ideas = base / "analysis/ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    mockups = mockups or "- Shop list → finding an open shop → Order and pick up"
    path = ideas / "IDEA-preorder.md"
    path.write_text(BRIEF.format(value=value, who=who, mockups=mockups))
    return path


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryQuestionTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "ps-craft", today="2026-11-30")
        self.brief = write_brief(self.base)

    def ask(self, blocking=True):
        plan = recordops.question_new(
            self.ctx,
            "Pay in the app or at the counter?",
            ["IDEA-preorder"],
            "owner",
            blocking=blocking,
        )
        recordops.execute(self.ctx, plan, "q-new", ", ".join(plan.made))
        return plan.made[0]

    def split(self):
        who = recordops.decision_fields(self.ctx, "", "", "", "session", "")
        return recordops.accept_split(
            self.ctx, ["Order and pick up"], [], "Pre-order", who, ideas=["IDEA-preorder"]
        )

    def test_a_question_can_name_an_idea_brief_before_any_feature_exists(self):
        self.assertTrue(self.ask().startswith("Q-"))

    def test_an_idea_without_a_brief_is_refused(self):
        with self.assertRaisesRegex(recordops.RecordError, "no brief"):
            recordops.question_new(self.ctx, "Who pays?", ["IDEA-missing"], "owner")

    def test_the_split_waits_for_a_blocking_discovery_question(self):
        qid = self.ask()
        self.agree()
        with self.assertRaisesRegex(recordops.RecordError, qid):
            self.split()

    def agree(self):
        shown = purpose.purpose_hash(self.brief.read_text())
        purpose.agree(self.base, "IDEA-preorder", shown)

    def test_a_non_blocking_question_does_not_hold_the_split(self):
        self.ask(blocking=False)
        self.agree()
        self.assertIn("DEC-001", self.split().made)

    def test_the_split_needs_the_owners_agreement_to_the_purpose_card(self):
        with self.assertRaisesRegex(recordops.RecordError, "agreement .* is none"):
            self.split()

    def test_editing_the_brief_after_agreement_makes_it_stale(self):
        self.agree()
        self.brief.write_text(self.brief.read_text() + "\nA new thought.\n")
        with self.assertRaisesRegex(recordops.RecordError, "is stale"):
            self.split()


class PurposeCardTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_complete_card_passes(self):
        write_brief(self.base)
        self.assertEqual(purpose.check(self.base, "IDEA-preorder"), ([], []))

    def test_unknown_value_blocks_at_full_depth_and_warns_at_light(self):
        write_brief(self.base, value="Unknown — Q-004")
        errors, _ = purpose.check(self.base, "IDEA-preorder", "full")
        self.assertTrue(any("Value" in e for e in errors))
        errors, warnings = purpose.check(self.base, "IDEA-preorder", "light")
        self.assertEqual(errors, [])
        self.assertTrue(any("Value" in w for w in warnings))

    def test_an_analyst_recommended_assumption_is_raised_for_discussion(self):
        write_brief(self.base, who="analyst-recommended, accepted by the owner")
        errors, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertEqual(errors, [])
        self.assertTrue(any("discuss" in w for w in warnings))

    def test_an_unmapped_screen_blocks(self):
        write_brief(self.base, mockups="- Order status screen")
        errors, _ = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Mockup map" in e for e in errors))

    def test_agreement_needs_the_hash_the_owner_saw(self):
        write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "the brief changed"):
            purpose.agree(self.base, "IDEA-preorder", "sha256:000000000000")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "none")


class LightDepthTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_one_critic_by_default_and_the_full_set_at_full_depth(self):
        review = _load(SKILLS / "ps-craft/scripts/review.py", "ps_review_light")
        self.assertTrue(review._light(self.base))
        workspace.set_governance(self.root, "REF", "depth", "full")
        self.assertFalse(review._light(self.base))

    def test_depth_is_a_governance_setting(self):
        gov = workspace.governance(self.root, "REF")
        self.assertEqual(gov["depth"], "light")
        self.assertNotIn("session", gov)


class LoopholeTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_vague_value_still_blocks_at_full_depth(self):
        write_brief(self.base, value="TBD after the pilot.")
        errors, _ = purpose.check(self.base, "IDEA-preorder", "full")
        self.assertTrue(any("Value" in e for e in errors))

    def test_the_procedure_wording_is_also_raised_for_discussion(self):
        write_brief(self.base, who="recommended by the analyst, accepted by the owner")
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(warnings)

    def test_a_recommended_direction_is_raised_for_discussion(self):
        path = write_brief(self.base)
        path.write_text(
            path.read_text().replace(
                "test first — reason", "test first (analyst-recommended) — reason"
            )
        )
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Purpose card" in w for w in warnings))

    def test_not_decided_does_not_answer_a_question(self):
        write_brief(self.base)
        ctx = recordops.Ctx(self.root, "REF", "ps-craft", today="2026-11-30")
        plan = recordops.question_new(ctx, "How will it make money?", ["IDEA-preorder"], "owner")
        recordops.execute(ctx, plan, "q-new", plan.made[0])
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        with self.assertRaisesRegex(recordops.RecordError, "does not answer"):
            recordops.question_answer(ctx, plan.made[0], "Not decided", who)


class ConfirmedByTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_the_agreement_records_who_confirmed_it(self):
        path = write_brief(self.base)
        purpose.agree(
            self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="agent"
        )
        self.assertEqual(purpose.confirmed_by(self.base, "IDEA-preorder"), "agent")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "fresh")

    def test_an_unknown_confirmer_is_refused(self):
        path = write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            purpose.agree(
                self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="x"
            )


class AcceptWithOpenQuestionTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_feature_with_an_open_blocking_question_cannot_be_accepted(self):
        review = _load(SKILLS / "ps-craft/scripts/review.py", "ps_review_open_q")
        draft = self.base / "features/general/FEAT-001.md"
        found = [("Q-009", "Who confirms?")]
        args = SimpleNamespace(draft=draft, scope_id="REF")
        original = review.blockers.blocking_questions
        review.blockers.blocking_questions = lambda *a: found
        try:
            with self.assertRaisesRegex(review.review.ApprovalError, "Q-009"):
                review._require_no_open_questions(args)
            found.clear()
            review._require_no_open_questions(args)
        finally:
            review.blockers.blocking_questions = original


class MaterialQuestionTests(WorkflowTestCase):
    def test_the_first_run_always_asks_for_material_with_several_picks(self):
        start = _load(SKILLS / "ps-start/scripts/start.py", "ps_start_material")
        for surface in ({"empty": True}, {"readme": True, "docs": ["docs"]}):
            asked = start.intake_questions(surface)
            material = [q for q in asked if q["q"].startswith("What material")]
            self.assertEqual(len(material), 1)
            self.assertTrue(material[0]["multi"])
            self.assertIn("nothing yet, just the idea", material[0]["options"])
