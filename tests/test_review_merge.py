"""Debate record check (ps-craft) and change merge checks (ps-craft)."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "ps-craft" / "scripts"))

import debate  # noqa: E402

from kitlib import frontmatter, review, workspace  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "review_cli", ROOT / "skills/ps-craft/scripts/review.py"
)
review_cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_cli)

FEATURE = (
    "---\nid: FEAT-001\ntype: feature\nstatus: in-review\n---\n\n## Goal\n\nAs a user, I want x.\n"
)


class Debate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "features/general/FEAT-001.md"
        self.feature_doc.parent.mkdir(parents=True)
        self.feature_doc.write_text(FEATURE)
        debate.start(self.base, "FEAT-001", "subagent")
        self.record = self.base / "review/FEAT-001" / "FEAT-001.debate.md"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, rows):
        t = self.record.read_text()
        t = t.replace(
            "| --- | --- | --- | --- | --- | --- | --- |\n",
            "| --- | --- | --- | --- | --- | --- | --- |\n" + rows,
        )
        self.record.write_text(t)

    def test_accepted_fix_needs_seal(self):
        self.add("| F-1 | delivery | major | x | AC-001-1 | accepted | added AC-001-3 |\n")
        self.feature_doc.write_text(FEATURE + "\nmore\n")
        self.assertIn("seal", " ".join(debate.check(self.base, "FEAT-001")["findings"]))
        debate.seal(self.base, "FEAT-001")
        self.assertTrue(debate.check(self.base, "FEAT-001")["finalizable"])

    def test_open_blocker_blocks_and_held_major_is_a_dispute(self):
        self.add(
            "| F-1 | delivery | blocker | y | AC-001-1 | open | Q-001 | |\n"
            "| F-2 | quality | major | z | AC-001-2 | rebutted | BR-001 says so "
            "| holds — AC-001-2 still has no error case |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertFalse(r["finalizable"])
        self.assertEqual(len(r["disputes"]), 2)

    def test_one_round_sends_each_held_rebuttal_to_the_owner_with_both_sides(self):
        self.add(
            "| F-1 | delivery | major | z | AC-001-2 | rebutted | BR-001 says so "
            "| holds — BR-001 covers refunds, not AC-001-2 |\n"
            "| F-2 | quality | major | w | AC-001-1 | rebutted | BR-001 covers it "
            "| withdrawn — BR-001 settles it |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertEqual([d.split(" ")[0] for d in r["disputes"]], ["F-1"])
        self.assertIn("author: BR-001 says so", r["disputes"][0])
        self.assertIn("reviewer: holds — BR-001 covers refunds", r["disputes"][0])
        self.assertEqual(r["findings"], [])
        self.assertNotIn("Second round", debate.brief(self.base, "FEAT-001").read_text())

    def test_the_pack_leads_with_the_goal_and_the_choices_to_check(self):
        feature = next(self.base.rglob("FEAT-001.md"))
        text = feature.read_text(encoding="utf-8")
        chosen = "## Check before you accept\n\n- The newest request comes first.\n\n"
        feature.write_text(f"{text.rstrip()}\n\n{chosen}", encoding="utf-8")
        pack = debate.pack(self.base, "FEAT-001").read_text(encoding="utf-8")
        self.assertLess(pack.index("The newest request"), pack.index("Not yet reviewed"))

    def test_a_rebutted_major_waits_for_the_reviewers_one_reply(self):
        self.add(
            "| F-1 | delivery | major | z | AC-001-2 | rebutted | BR-001 says so | |\n"
            "| F-2 | quality | minor | w | AC-001-1 | rebutted | BR-001 says so | |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertFalse(r["finalizable"])
        self.assertIn("has not answered the rebuttal", r["findings"][0])
        self.assertEqual(len(r["findings"]), 1, "a rebutted minor needs no reply")
        waiting = debate.rebuttals(self.base, "FEAT-001")
        self.assertEqual(list(waiting), ["delivery"])
        self.assertEqual(waiting["delivery"][0]["#"], "F-1")

    def test_a_reply_says_withdrawn_or_holds_and_holds_needs_evidence(self):
        self.add(
            "| F-1 | delivery | blocker | z | AC-001-2 | rebutted | BR-001 says so | maybe |\n"
            "| F-2 | quality | major | w | AC-001-1 | rebutted | BR-001 says so | holds |\n"
        )
        text = " ".join(debate.check(self.base, "FEAT-001")["findings"])
        self.assertIn("F-1: Reply must start with withdrawn or holds", text)
        self.assertIn("F-2: a reply that holds needs evidence", text)

    def test_a_record_from_before_replies_still_reads(self):
        rule = "| --- | --- | --- | --- | --- | --- | --- | --- |"
        old = self.record.read_text()
        old = old.replace(" Reply |", "").replace(rule, rule[: -len(" --- |")])
        old = old.replace("core: [delivery, quality]\n", "")
        self.record.write_text(
            old.replace(
                "| --- | --- | --- | --- | --- | --- | --- |\n",
                "| --- | --- | --- | --- | --- | --- | --- |\n"
                "| F-1 | delivery | major | z | AC-001-2 | rebutted | BR-001 says so |\n",
            )
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertEqual((r["findings"], len(r["disputes"])), ([], 1))

    def test_evidence_and_response_required(self):
        self.add("| F-1 | critic | minor | vague | none | rebutted | no |\n")
        text = " ".join(debate.check(self.base, "FEAT-001")["findings"])
        self.assertIn("no evidence", text)
        self.assertIn("rebuttal needs evidence", text)

    def test_changed_draft_opens_new_round(self):
        debate.seal(self.base, "FEAT-001")
        self.feature_doc.write_text(FEATURE + "\nchanged\n")
        self.assertFalse(debate.check(self.base, "FEAT-001")["finalizable"])
        debate.start(self.base, "FEAT-001", "subagent")
        self.assertIn("Earlier findings", self.record.read_text())
        self.assertEqual(
            debate.check(self.base, "FEAT-001")["findings"],
            ["no findings and no round recorded; run the reviewers"],
        )


class Lenses(unittest.TestCase):
    """Extra reviewers come from what the feature is about, not from a fixed list."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "features/general/FEAT-001.md"
        self.feature_doc.parent.mkdir(parents=True)

    def write(self, body, idea=""):
        head = "---\nid: FEAT-001\ntype: feature\nstatus: in-review\n"
        self.feature_doc.write_text(head + (f"idea: {idea}\n" if idea else "") + "---\n\n" + body)

    def names(self):
        return [row["lens"] for row in debate.lenses(self.base, "FEAT-001")["suggested"]]

    def test_a_plain_feature_gets_no_lens(self):
        self.write("## Goal\n\nAs a reader, I want the list sorted by title.\n")
        found = debate.lenses(self.base, "FEAT-001")
        self.assertEqual((found["suggested"], found["core"]), ([], ["delivery", "quality"]))

    def test_lenses_follow_the_feature_with_the_lines_that_call_for_them(self):
        self.write(
            "## Goal\n\nAs a customer, I want a refund to my card.\n\n"
            "## Business rules\n\n- A refund over 500 USD needs an admin role.\n"
            "- The payment provider is called once per refund.\n"
        )
        found = debate.lenses(self.base, "FEAT-001")["suggested"]
        self.assertEqual([row["lens"] for row in found][0], "money")
        self.assertIn("security", [row["lens"] for row in found])
        self.assertTrue(found[0]["evidence"][0].startswith("features/general/FEAT-001.md:"))

    def test_the_idea_brief_counts_and_a_source_does_not(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n", idea="IDEA-ward")
        self.assertEqual(self.names(), [])
        ideas = self.base / "analysis/ideas"
        ideas.mkdir(parents=True)
        (ideas / "IDEA-ward.md").write_text(
            "---\nid: IDEA-ward\n---\n\nNames hold personal data.\n"
        )
        sources = self.base / "inputs/sources"
        sources.mkdir(parents=True)
        (sources / "SRC-0001--old.md").write_text("payment refund invoice tax\n")
        self.assertEqual(self.names(), ["privacy"])

    def test_at_most_three_are_suggested_and_the_rest_are_listed(self):
        self.write(
            "## Goal\n\nLogin with a password, then pay the invoice.\n\n"
            "The API of the payment provider is called; we migrate old records.\n\n"
            "The page has one button; latency stays under 2 s at peak.\n"
        )
        found = debate.lenses(self.base, "FEAT-001")
        self.assertEqual(len(found["suggested"]), debate.MAX_LENSES)
        self.assertTrue(found["also_seen"])

    def test_chosen_lenses_reach_the_brief_and_the_record(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n")
        text = debate.brief(self.base, "FEAT-001", ["privacy", "domain:clinical"]).read_text()
        self.assertIn("- privacy: Act for the person the data is about", text)
        self.assertIn("- domain:clinical: Act as an expert in clinical", text)
        record = debate.start(self.base, "FEAT-001", "subagent", ["privacy", "domain:clinical"])
        self.assertEqual(
            frontmatter.parse(record.read_text()).fm["lenses"], ["privacy", "domain:clinical"]
        )
        row = "| 1 | privacy | major | Names shown to all staff | L7 | open | owner |\n"
        rule = "| --- | --- | --- | --- | --- | --- | --- |\n"
        record.write_text(record.read_text().replace(rule, rule + row))
        result = debate.check(self.base, "FEAT-001")
        self.assertEqual(
            (result["findings"], result["lenses"]), ([], ["privacy", "domain:clinical"])
        )

    def test_a_finding_from_a_lens_nobody_chose_is_refused(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n")
        record = debate.start(self.base, "FEAT-001", "subagent")
        row = "| 1 | money | major | Rounding unclear | L7 | open | owner |\n"
        rule = "| --- | --- | --- | --- | --- | --- | --- |\n"
        record.write_text(record.read_text().replace(rule, rule + row))
        self.assertIn("role must be", debate.check(self.base, "FEAT-001")["findings"][0])

    def test_an_unknown_lens_is_refused(self):
        self.write("## Goal\n\nx\n")
        with self.assertRaisesRegex(ValueError, "unknown lens"):
            debate.brief(self.base, "FEAT-001", ["astrology"])

    def test_lenses_are_capped_at_three(self):
        self.write("## Goal\n\nx\n")
        with self.assertRaisesRegex(ValueError, "at most 3 lenses"):
            debate.brief(self.base, "FEAT-001", ["money", "privacy", "data", "security"])


IDEA = """---
id: IDEA-ward
type: idea
---

## Purpose card

Nurses hand over the ward faster.

## People

- Ward nurse — reads the list on a shared tablet at shift handover, gloves on, every shift.
- **Charge nurse**: assigns beds from the desk PC, twice a day.
- The patient's family, who phone the ward for news.
- <Who decides>

## Today

Paper list on a clipboard, copied by hand.
"""


class Personas(unittest.TestCase):
    """A persona walks the criteria as one of the People of the agreed idea brief."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "features/general/FEAT-001.md"
        self.feature_doc.parent.mkdir(parents=True)
        self.feature_doc.write_text(
            "---\nid: FEAT-001\ntype: feature\nstatus: in-review\nidea: IDEA-ward\n---\n\n"
            "## Goal\n\nAs a nurse, I want the ward list.\n"
        )
        ideas = self.base / "analysis/ideas"
        ideas.mkdir(parents=True)
        (ideas / "IDEA-ward.md").write_text(IDEA)

    def test_people_lines_become_persona_hints(self):
        found = debate.lenses(self.base, "FEAT-001")
        names = [p["persona"] for p in found["people"]]
        self.assertEqual(
            names, ["persona:ward-nurse", "persona:charge-nurse", "persona:patient-s-family"]
        )
        self.assertTrue(found["people"][0]["line"].startswith("analysis/ideas/IDEA-ward.md:"))
        self.assertIn("persona:<role>", found["available"])
        self.assertEqual(found["max_personas"], debate.MAX_PERSONAS)

    def test_a_persona_brief_carries_the_usage_context_and_the_idea_brief(self):
        text = debate.brief(self.base, "FEAT-001", ["persona:ward-nurse"]).read_text()
        self.assertIn("## Personas from the idea brief", text)
        self.assertIn("shared tablet at shift handover", text)
        self.assertIn("- analysis/ideas/IDEA-ward.md", text)
        self.assertIn("## Reply to a rebuttal (once)", text)

    def test_a_persona_matches_a_people_line_by_its_words(self):
        text = debate.brief(self.base, "FEAT-001", ["persona:family"]).read_text()
        self.assertIn("who phone the ward", text)

    def test_a_persona_the_brief_does_not_name_is_refused(self):
        with self.assertRaisesRegex(ValueError, "not in the idea brief's People"):
            debate.brief(self.base, "FEAT-001", ["persona:pharmacist"])
        with self.assertRaisesRegex(ValueError, "not in the idea brief's People"):
            debate.start(self.base, "FEAT-001", "subagent", ["persona:pharmacist"])

    def test_no_idea_brief_means_no_persona(self):
        (self.base / "analysis/ideas/IDEA-ward.md").unlink()
        with self.assertRaisesRegex(ValueError, "People of the agreed idea brief"):
            debate.brief(self.base, "FEAT-001", ["persona:ward-nurse"])

    def test_personas_have_their_own_cap_and_leave_the_lenses_free(self):
        chosen = ["money", "privacy", "data", "persona:ward-nurse", "persona:charge-nurse"]
        record = debate.start(self.base, "FEAT-001", "subagent", chosen)
        self.assertEqual(frontmatter.parse(record.read_text()).fm["lenses"], chosen)
        with self.assertRaisesRegex(ValueError, "at most 2 personas"):
            debate.check_lenses([*chosen, "persona:family"])

    def test_a_persona_finding_is_checked_like_any_other(self):
        record = debate.start(self.base, "FEAT-001", "subagent", ["persona:ward-nurse"])
        rule = "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        row = (
            "| 1 | persona:ward-nurse | major | Gloves on: no typing at handover | L9 "
            "| accepted | AC-001-3 adds tap-only confirm | |\n"
        )
        record.write_text(record.read_text().replace(rule, rule + row))
        self.feature_doc.write_text(self.feature_doc.read_text() + "\nAC-001-3\n")
        debate.seal(self.base, "FEAT-001")
        result = debate.check(self.base, "FEAT-001")
        self.assertTrue(result["finalizable"], result)


class LightDepth(unittest.TestCase):
    """At light depth one critic reviews: a lighter review, never none."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        doc = self.base / "features/general/FEAT-001.md"
        doc.parent.mkdir(parents=True)
        doc.write_text(FEATURE)

    def test_the_critic_is_the_only_core_reviewer(self):
        text = debate.brief(self.base, "FEAT-001", core=debate.LIGHT_ROLES).read_text()
        self.assertIn("## Reviewer\n- critic:", text)
        self.assertNotIn("- delivery:", text)
        record = debate.start(self.base, "FEAT-001", "subagent", ["critic"], debate.LIGHT_ROLES)
        fm = frontmatter.parse(record.read_text()).fm
        self.assertEqual((fm["core"], fm["lenses"]), (["critic"], []))
        rule = "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        rows = (
            "| 1 | critic | minor | vague | AC-001-1 | rebutted | BR-001 | |\n"
            "| 2 | delivery | minor | x | AC-001-1 | rebutted | BR-001 | |\n"
        )
        record.write_text(record.read_text().replace(rule, rule + rows))
        found = debate.check(self.base, "FEAT-001")["findings"]
        self.assertEqual(len(found), 1)
        self.assertIn("2: role must be critic", found[0])

    def test_light_depth_comes_from_governance(self):
        with patch.object(
            debate.workspace, "governance", return_value={"depth": "light", "signoff": "optional"}
        ):
            self.assertEqual(debate.review_core(self.base, "REF"), debate.LIGHT_ROLES)
        with patch.object(
            debate.workspace, "governance", return_value={"depth": "light", "signoff": "required"}
        ):
            self.assertEqual(debate.review_core(self.base, "REF"), debate.ROLES)


class FormalReviewGate(unittest.TestCase):
    def test_verify_is_read_only_and_promote_requires_debate(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "FEAT-001.feature.md"
            draft.write_text(FEATURE)
            flags = [
                "--draft",
                str(draft),
                "--scope-id",
                "REF",
                "--manifest",
                str(Path(tmp) / "manifest.json"),
                "--author",
                "owner",
                "--role",
                "owner",
                "--name",
                "Owner",
                "--url",
                "https://example.invalid/approval",
                "--kind",
                "comment",
            ]
            # Evidence verification is isolated here; these assertions cover CLI write routing.
            flags[flags.index("--kind") + 1] = sorted(review.KINDS)[0]
            with (
                patch.object(review_cli.review, "verify_evidence", return_value={}),
                patch.object(review_cli.review, "promote", return_value="promoted\n"),
                patch.object(review_cli, "_require_debate", return_value=None) as gate,
            ):
                self.assertEqual(review_cli.main(["verify", *flags]), 0)
                gate.assert_not_called()
                self.assertEqual(draft.read_text(), FEATURE)
                gate.side_effect = review.ApprovalError("independent review required")
                self.assertEqual(review_cli.main(["promote", *flags]), 2)
                self.assertEqual(draft.read_text(), FEATURE)
                gate.side_effect = None
                self.assertEqual(review_cli.main(["promote", *flags]), 0)
                self.assertEqual(draft.read_text(), "promoted\n")


@unittest.skipUnless(shutil.which("git"), "git needed")
class PromotionDebateGate(unittest.TestCase):
    """`review.py promote` obeys the same independent-review gate as `accept`."""

    key = "REF:FEAT-001"
    feature_text = (
        "---\nid: FEAT-001\ntype: feature\nscope: REF\nstatus: in-review\n---\n\n"
        "## Goal\n\nAs a user, I want x.\n"
    )

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "refunds"
        workspace.init(
            self.root,
            "REF",
            "Refunds",
            approvers=[{"role": "PO", "name": "Lan", "account_id": "712020:aa11"}],
            governance={"signoff": "required"},
        )
        self.draft = self.root / "features/general/FEAT-001.md"
        self.draft.parent.mkdir(parents=True, exist_ok=True)
        self.draft.write_text(self.feature_text)
        self.manifest = self.root / "project.yaml"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "skills/ps-craft/scripts/review.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
        )

    def evidence_args(self):
        return [
            "--draft",
            str(self.draft),
            "--scope-id",
            self.key,
            "--manifest",
            str(self.manifest),
            "--author",
            "712020:aa11",
            "--role",
            "PO",
            "--name",
            "Lan",
            "--url",
            "https://example.test/c/1",
            "--kind",
            "comment",
            "--body",
            review.marker_for(self.draft.read_text(), self.key),
        ]

    def test_promote_refuses_without_a_passing_debate_or_a_recorded_reason(self):
        before = self.draft.read_text()
        done = self.run_cli("promote", *self.evidence_args())
        self.assertEqual(done.returncode, 2)
        self.assertIn("not finalizable", done.stderr)
        self.assertEqual(self.draft.read_text(), before)

    def test_promote_runs_when_the_owner_records_a_skip_reason(self):
        done = self.run_cli("promote", *self.evidence_args(), "--skip-debate", "owner decided")
        self.assertEqual(done.returncode, 0, done.stderr)
        fm, _ = frontmatter.split(self.draft.read_text())
        self.assertEqual(fm["status"], "ready-to-publish")
        record = self.root / "review/FEAT-001/FEAT-001.debate.md"
        self.assertIn("owner decided", record.read_text(encoding="utf-8"))

    def test_promote_runs_on_a_passing_debate(self):
        base = self.root
        debate.start(base, "FEAT-001", "subagent")
        debate.seal(base, "FEAT-001")
        self.assertTrue(debate.check(base, "FEAT-001")["finalizable"])
        done = self.run_cli("promote", *self.evidence_args())
        self.assertEqual(done.returncode, 0, done.stderr)
        fm, _ = frontmatter.split(self.draft.read_text())
        self.assertEqual(fm["status"], "ready-to-publish")

    def test_verify_stays_read_only(self):
        before = self.draft.read_text()
        done = self.run_cli("verify", *self.evidence_args())
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.draft.read_text(), before)
        self.assertFalse((self.draft.parent / "review/FEAT-001.debate.md").exists())


if __name__ == "__main__":
    unittest.main()
