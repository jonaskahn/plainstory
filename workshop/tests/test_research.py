"""Web research behind an idea brief: the synthesis file, its citations and the checklist."""

import contextlib
import io
import json
from datetime import date

from kitlib import purpose
from tests.test_analysis_first import SKILLS, _load, write_brief
from tests.test_workflow import WorkflowTestCase

research = _load(SKILLS / "ps-craft/scripts/research.py", "ps_craft_research")

PAGE = """---
id: SRC-0001
source: web
remote_url: https://example.com/coffee-apps
---

# Coffee pre-order apps

Most pre-order apps charge shops a monthly fee.
Shops say lunch peaks make five-minute confirmation hard.
"""

MAP = """
## Assumptions map

| Assumption | Importance | Evidence | Next step |
| --- | --- | --- | --- |
| Shops confirm within two minutes at peak | high | none | research |
| Office workers order before leaving home | high | weak | test |
| Shops have a phone at the counter | low | strong | keep |

## Success

Unknown — open question
"""


class ResearchTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.brief = write_brief(self.base)
        sources = self.base / "inputs/sources"
        sources.mkdir(parents=True, exist_ok=True)
        (sources / "SRC-0001--coffee-apps.md").write_text(PAGE)

    def start(self, findings: str, policy: str = "generalised", changes: str = "") -> None:
        path = research.new(self.base, "IDEA-preorder", date(2026, 12, 18))
        text = path.read_text()
        text = text.replace("<owner-approved | generalised>", policy)
        head, _, _ = text.partition("## <Track name>")
        changes = changes or "- Assumptions map: confirmation time is weak, not none."
        path.write_text(
            head
            + "## Existing alternatives\n\n"
            + findings
            + "\n\n## What this changes in the brief\n\n"
            + changes
            + "\n"
        )

    def test_new_starts_the_synthesis_once_and_only_for_a_brief(self):
        path = research.new(self.base, "IDEA-preorder", date(2026, 12, 18))
        self.assertEqual(
            path.relative_to(self.base).as_posix(), "analysis/research/IDEA-preorder.md"
        )
        text = path.read_text()
        self.assertIn("idea: IDEA-preorder", text)
        self.assertIn("date: 2026-12-18", text)
        with self.assertRaisesRegex(ValueError, "exists"):
            research.new(self.base, "IDEA-preorder")
        with self.assertRaisesRegex(ValueError, "no brief"):
            research.new(self.base, "IDEA-missing")

    def test_cited_evidence_and_reading_pass(self):
        self.start(
            "- evidence: Pre-order apps charge a monthly fee (SRC-0001:L9).\n"
            "- reading: A monthly fee is what shops expect (SRC-0001:L9-L10).\n"
            "- guess: Most shops in Hanoi use one app."
        )
        result = research.check(self.base, "IDEA-preorder")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["counts"], {"evidence": 1, "reading": 1, "guess": 1})

    def test_evidence_needs_a_saved_source_in_range(self):
        self.start(
            "- evidence: Shops struggle at lunch.\n"
            "- evidence: A fee is common (SRC-0009:L2).\n"
            "- reading: Peaks are hard (SRC-0001:L40)."
        )
        errors = research.check(self.base, "IDEA-preorder")["errors"]
        self.assertEqual(len(errors), 3)
        self.assertIn("needs a citation", errors[0])
        self.assertIn("no snapshot SRC-0009", errors[1])
        self.assertIn("has 10 lines", errors[2])

    def test_a_guess_cites_nothing_and_closes_no_question(self):
        self.start(
            "- guess: Shops answer fast (SRC-0001:L10).\n"
            "- guess: This settles Q-002.\n"
            "- Shops like apps."
        )
        errors = research.check(self.base, "IDEA-preorder")["errors"]
        self.assertTrue(any("guess cites a source" in e for e in errors))
        self.assertTrue(any("cannot close Q-002" in e for e in errors))
        self.assertTrue(any("starts with evidence:" in e for e in errors))

    def test_query_policy_must_be_stated(self):
        path = research.new(self.base, "IDEA-preorder")
        self.assertIn(
            "query_policy must be owner-approved or generalised",
            research.check(self.base, "IDEA-preorder")["errors"],
        )
        self.assertTrue(path.is_file())

    def test_findings_without_changes_to_the_brief_warn(self):
        self.start(
            "- evidence: A fee is common (SRC-0001:L9).",
            changes="- <Brief section>: <what changes>.",
        )
        result = research.check(self.base, "IDEA-preorder")
        self.assertEqual(result["errors"], [])
        self.assertTrue(any("What this changes" in w for w in result["warnings"]))

    def test_checklist_lists_assumptions_to_research_or_test_and_unknowns(self):
        self.brief.write_text(self.brief.read_text() + MAP)
        items = research.checklist(self.base, "IDEA-preorder")["items"]
        self.assertEqual(
            [(i["kind"], i["how"]) for i in items],
            [
                ("assumption", "web research"),
                ("assumption", "ask real users"),
                ("unknown", "web research or the owner"),
            ],
        )
        self.assertEqual(items[2]["section"], "Success")

    def test_the_command_line_exits_one_on_errors(self):
        self.start("- evidence: no citation here.")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = research.main(["check", "IDEA-preorder", "--cwd", str(self.root)])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())["counts"]["evidence"], 1)


class BriefEvidenceTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_plain_brief_still_passes_without_the_research_loop(self):
        write_brief(self.base)
        self.assertEqual(purpose.check(self.base, "IDEA-preorder"), ([], []))

    def test_the_research_loop_is_checked_once_it_is_used(self):
        path = write_brief(self.base)
        path.write_text(
            path.read_text()
            + MAP.replace("| research |", "| keep |", 1)
            + "\n## Research\n\nSee analysis/research/IDEA-preorder.md (SRC-0042:L3).\n"
        )
        errors, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertEqual(errors, ["Research: cites SRC-0042, which is not a saved source"])
        self.assertTrue(any(w.startswith("Intent:") for w in warnings))
        self.assertTrue(any("two minutes at peak' is high importance" in w for w in warnings))
        self.assertTrue(any("is named but missing" in w for w in warnings))
