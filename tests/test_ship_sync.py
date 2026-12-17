"""Pre-ship verification rows (kitlib.analysis) and status pulled from Jira (ps-ship)."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "ps-ship" / "scripts"))

# kitlib must be imported before status_sync: status_sync prepends its own _shared on import.
from kitlib import analysis  # noqa: E402,I001

import status_sync  # noqa: E402

FEATURE = (
    "---\nid: FEAT-003\ntype: feature\nstatus: {status}\n{extra}---\n\n"
    "## Acceptance criteria\n\n"
    "### AC-003-1 — Refuse after 10 days\n\n- **Given** a\n- **When** b\n- **Then** c\n\n"
    "### AC-003-2 — Save within 10 days\n\n- **Given** a\n- **When** b\n- **Then** c\n"
)
REGISTRY = (
    "| Spec ID | Kind | Tracker key | State |\n|---|---|---|---|\n"
    "| S:FEAT-003 | feature | S-14 | x |\n"
)


class Workspace(unittest.TestCase):
    @staticmethod
    def put(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        for d in ("features/general", "analysis/as-is", ".metadata", "code/src"):
            (self.base / d).mkdir(parents=True)
        (self.base / "code/src/S.java").write_text("int W = 10;\n")
        (self.base / ".metadata/id-registry.md").write_text(REGISTRY)

    def tearDown(self):
        self.tmp.cleanup()

    def feature_doc(self, status="ready-to-publish", extra=""):
        self.put(
            self.base / "features/general/FEAT-003.md",
            FEATURE.format(status=status, extra=extra),
        )


class Verify(Workspace):
    def table(self, rows):
        path = self.base / "analysis/as-is/FEAT-003.verify.analysis.md"
        path.write_text(
            "---\nkind: analysis\nverifies: FEAT-003\ntarget: FEAT-003\nstatus: draft\n---\n\n"
            "## Criteria\n\n| # | Criterion | Intended | Actual | Status | Confidence | Notes |\n"
            "| --- | --- | --- | --- | --- | --- | --- |\n" + rows + "\n## Conflicts\n\nNone\n"
        )
        return analysis.check(path, {"code": self.base / "code"})

    def test_every_ac_needs_a_row_and_done(self):
        self.feature_doc()
        c = analysis.cite({"code": self.base / "code"}, "code/src/S.java", 1)
        r = self.table(f"| AC-003-1 | x | AC-003-1 | {c} | done | high | |\n")
        self.assertFalse(r["verified"])
        self.assertIn("AC-003-2: no verification row", " ".join(r["findings"]))
        r = self.table(
            f"| AC-003-1 | x | AC-003-1 | {c} | done | high | |\n"
            f"| AC-003-2 | y | AC-003-2 | {c} | done | high | |\n"
        )
        self.assertTrue(r["verified"])
        self.assertIn("can be marked done", r["recommend"])


class Sync(Workspace):
    """Status comes from Jira to the files; an unmapped status is asked, never guessed."""

    def manifest(self):
        return {"jira": {"site": "https://x.atlassian.net", "project_key": "S"}}

    def tasks(self):
        self.put(
            self.base / "features/general/FEAT-003.md",
            FEATURE.format(status="ready-to-publish", extra="")
            + "\n## Tasks\n\n### TASK-003-1 — Refuse\nTraces to: AC-003-1\n\n"
            "### TASK-003-2 — Save\nTraces to: AC-003-2\n",
        )

    def test_plan_needs_every_item_read(self):
        self.tasks()
        r = status_sync.plan(self.base, "S", self.manifest(), [], {})
        self.assertEqual(len(r["blocked"]), 1)
        self.assertIn("S-14", r["blocked"][0])

    def test_jira_status_flows_to_the_tasks_and_the_feature(self):
        self.tasks()
        r = status_sync.plan(self.base, "S", self.manifest(), [], {"S-14": "In Progress"})
        rows = {row["item"]: row for row in r["rows"]}
        self.assertEqual(rows["TASK-003-1"]["after"], "in-progress")
        self.assertEqual(rows["FEAT-003"]["after"], "in-development")
        self.assertEqual(r["done_on_tracker"], [])
        r = status_sync.plan(self.base, "S", self.manifest(), [], {"S-14": "Done"})
        self.assertEqual(r["done_on_tracker"], ["FEAT-003"])

    def test_an_unmapped_status_is_asked(self):
        self.tasks()
        r = status_sync.plan(self.base, "S", self.manifest(), [], {"S-14": "Waiting for QA"})
        self.assertEqual(r["ask"]["unknown"], [{"status": "Waiting for QA", "items": ["S-14"]}])
        self.assertIn('map "Waiting for QA=<choice>"', r["ask"]["save"])


if __name__ == "__main__":
    unittest.main()
