"""The Decisions table in an idea brief: questions answered in the conversation, one row each."""

import contextlib
import io
import json
from datetime import date

from kitlib import data_export, decisionlog, frontmatter, purpose
from tests.test_analysis_first import SKILLS, _load, write_brief
from tests.test_workflow import WorkflowTestCase

TODAY = date(2026, 12, 18)


class DecisionTableTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_brief_without_the_table_gets_one_before_the_mockup_map(self):
        path = write_brief(self.base)
        row = decisionlog.append(path, "Who pays?", "The shop, monthly.", "human", TODAY)
        text = path.read_text()
        self.assertLess(text.index("## Decisions"), text.index("## Mockup map"))
        self.assertEqual((row.number, row.by, row.date), (1, "human", "2026-12-18"))
        self.assertEqual(
            text.splitlines()[row.line - 1],
            "| Who pays? | The shop, monthly. | human | 2026-12-18 |",
        )
        second = decisionlog.append(path, "Which city?", "Hanoi | Da Nang", "both", TODAY)
        self.assertEqual(second.number, 2)
        self.assertEqual(
            [r.answer for r in decisionlog.rows(path.read_text())],
            ["The shop, monthly.", "Hanoi | Da Nang"],
        )

    def test_the_template_placeholder_row_is_replaced(self):
        template = (SKILLS / "ps-craft/assets/idea-brief.md").read_text()
        path = self.base / "analysis/ideas/IDEA-x.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(template)
        self.assertEqual(decisionlog.rows(template), [])
        decisionlog.append(path, "Pilot length?", "Four weeks.", "human", TODAY)
        text = path.read_text()
        self.assertNotIn("| <question> |", text)
        self.assertEqual([r.question for r in decisionlog.rows(text)], ["Pilot length?"])
        self.assertLess(text.index("Pilot length?"), text.index("## Proposed slices"))

    def test_a_vague_answer_or_an_unknown_decider_is_refused(self):
        path = write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "say what was decided"):
            decisionlog.append(path, "Who pays?", "not sure", "human", TODAY)
        with self.assertRaisesRegex(ValueError, "--by"):
            decisionlog.append(path, "Who pays?", "The shop.", "boss", TODAY)
        self.assertNotIn("## Decisions", path.read_text())

    def test_a_decision_is_part_of_what_the_owner_agrees_to(self):
        path = write_brief(self.base)
        purpose.agree(self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()))
        decisionlog.append(path, "Who pays?", "The shop.", "human", TODAY)
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "stale")

    def test_discover_decide_writes_a_row_and_names_it(self):
        write_brief(self.base)
        before = sorted(p.name for p in self.base.rglob("DEC-*.md"))
        discover = _load(SKILLS / "ps-craft/scripts/discover.py", "discover_decide")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = discover.main(
                [
                    "decide",
                    "IDEA-preorder",
                    "--question",
                    "Who pays?",
                    "--answer",
                    "The shop.",
                    "--by",
                    "human",
                    "--cwd",
                    str(self.base),
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["decision"], "IDEA-preorder.D1")
        self.assertEqual(sorted(p.name for p in self.base.rglob("DEC-*.md")), before)

    def test_the_console_reads_each_row_as_a_decision_on_the_idea_and_its_features(self):
        path = write_brief(self.base)
        self.draft.write_text(
            frontmatter.update(self.draft.read_text(), {"idea": ["IDEA-preorder"]})
        )
        row = decisionlog.append(path, "Who pays?", "The shop.", "human", TODAY)
        rows = data_export.export_records(self.root, "REF")["rows"]
        found = next(r for r in rows if r["id"] == "REF:IDEA-preorder.D1")
        self.assertEqual(
            (found["kind"], found["status"], found["line"]), ("dec", "accepted", row.line)
        )
        self.assertEqual(found["affects"], ["REF:FEAT-001", "REF:IDEA-preorder"])
        self.assertEqual(found["path"], "analysis/ideas/IDEA-preorder.md")
        self.assertEqual(found["title"], "Who pays? The shop.")
        self.assertEqual(found["pendingIn"], [])
