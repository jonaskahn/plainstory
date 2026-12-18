"""debate.py on an idea brief: the gap review and optional critics at Discover checkpoints."""

import contextlib
import io
import json

from tests.test_analysis_first import SKILLS, _load, write_brief
from tests.test_workflow import WorkflowTestCase

debate = _load(SKILLS / "ps-craft/scripts/debate.py", "ps_craft_debate_idea")

PEOPLE = """
## People

- Office worker — orders on the phone on the way in, in a hurry.
- Shop owner — confirms orders at the counter during the lunch peak.
"""

ROW = "| 1 | {role} | {sev} | {finding} | {evidence} | {resp} | {res} | {reply} |"


class IdeaReviewTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.brief_file = write_brief(self.base)
        self.brief_file.write_text(self.brief_file.read_text() + PEOPLE)
        sources = self.base / "inputs/sources"
        sources.mkdir(parents=True, exist_ok=True)
        (sources / "SRC-0003--apps.md").write_text("---\nid: SRC-0003\n---\n\nFees are monthly.\n")
        research = self.base / "analysis/research/IDEA-preorder.md"
        research.parent.mkdir(parents=True, exist_ok=True)
        research.write_text("---\nkind: research\n---\n\n- evidence: monthly (SRC-0003:L5)\n")

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = debate.main([*args, "--idea", "IDEA-preorder", "--cwd", str(self.root)])
        return code, out.getvalue()

    def add_row(self, checkpoint, **cells):
        values = {
            "role": "gap",
            "sev": "major",
            "finding": "No refund path",
            "evidence": "L14",
            "resp": "",
            "res": "",
            "reply": "",
        }
        values.update(cells)
        path = self.base / f"review/IDEA-preorder/IDEA-preorder.{checkpoint}.debate.md"
        text = path.read_text().replace(
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n",
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n" + ROW.format(**values) + "\n",
        )
        path.write_text(text)
        return path

    def test_brief_reads_the_idea_its_research_and_cited_sources(self):
        code, out = self.cli("brief", "--checkpoint", "synthesis", "--lens", "critic:pre-mortem")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "review/IDEA-preorder/IDEA-preorder.synthesis.brief.md")
        text = (self.base / out.strip()).read_text()
        self.assertIn("- analysis/ideas/IDEA-preorder.md", text)
        self.assertIn("- analysis/research/IDEA-preorder.md", text)
        self.assertIn("- inputs/sources/SRC-0003--apps.md", text)
        self.assertIn("does every claim rest on a cited source", text)
        self.assertIn("critic:pre-mortem: It is a year later", text)

    def test_critics_are_free_viewpoints_for_ideas_only(self):
        self.assertEqual(
            debate.check_lenses(["critic:sceptical-buyer"], debate.IDEA_ROLES),
            ["critic:sceptical-buyer"],
        )
        with self.assertRaisesRegex(ValueError, "unknown lens"):
            debate.check_lenses(["critic:sceptical-buyer"], debate.ROLES)
        with self.assertRaisesRegex(ValueError, "at most 3"):
            debate.check_lenses(
                ["critic:a-b", "critic:c-d", "critic:e-f", "critic:g-h"], debate.IDEA_ROLES
            )

    def test_personas_come_from_the_briefs_own_people(self):
        code, out = self.cli("lenses")
        self.assertEqual(code, 0)
        found = [p["persona"] for p in json.loads(out)["people"]]
        self.assertEqual(found, ["persona:office-worker", "persona:shop-owner"])
        code, _ = self.cli("start", "--lens", "persona:shop-owner")
        self.assertEqual(code, 0)
        code, _ = self.cli("start", "--checkpoint", "intent", "--lens", "persona:barista")
        self.assertEqual(code, 2)

    def test_check_counts_findings_and_keeps_disputes_for_the_owner(self):
        self.assertEqual(self.cli("start", "--checkpoint", "purpose")[0], 0)
        self.add_row(
            "purpose", resp="open", res="owner", sev="blocker", finding="Who refunds a no-show?"
        )
        code, out = self.cli("check", "--checkpoint", "purpose")
        result = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(result["checkpoint"], "purpose")
        self.assertEqual(result["counts"]["blocker_open"], 1)
        self.assertEqual(len(result["disputes"]), 1)

    def test_a_brief_edited_after_review_is_a_note_not_a_failure(self):
        self.cli("start")
        self.add_row("gap", resp="rebutted", res="SRC-0003:L5 says so", reply="withdrawn — fine")
        self.brief_file.write_text(
            self.brief_file.read_text() + "\n## Out of scope\n\n- Delivery\n"
        )
        code, out = self.cli("check")
        result = json.loads(out)
        self.assertEqual(code, 0, result)
        self.assertEqual(
            result["notes"], ["the draft changed after review; review the change again"]
        )

    def test_no_pack_and_no_checkpoint_on_a_feature(self):
        code, _ = self.cli("pack")
        self.assertEqual(code, 2)
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = debate.main(
                ["check", "--feat", "FEAT-001", "--checkpoint", "intent", "--cwd", str(self.root)]
            )
        self.assertEqual(code, 2)
        self.assertIn("--checkpoint is for an idea brief", err.getvalue())
