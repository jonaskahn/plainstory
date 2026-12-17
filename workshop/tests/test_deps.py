"""Dependencies inside a project; a prefixed ID names another project (kitlib/deps.py)."""

import tempfile
import unittest
from pathlib import Path

from kitlib import deps, waves, workspace
from tests.support import put, put_tasks


def feature_doc(scope: str, feat: str, **fm) -> str:
    lines = [f"id: {feat}", "type: feature", f"scope: {scope}", f"title: {feat} feature"]
    lines += [f"{k}: [{', '.join(v)}]" for k, v in fm.items()]
    return "---\n" + "\n".join(lines) + "\n---\n# Feature\n"


def tasks_body(feat: str, *states: str) -> str:
    n = feat.split("-")[1]
    blocks = "".join(
        f"\n### TASK-{n}-{i} — [backend] Step\nTraces to: AC-{n}-{i}\nDo:\n  1. Do it.\n"
        f"Done when: ok\nStatus: {s}\n"
        for i, s in enumerate(states, 1)
    )
    return blocks


class PrefixTests(unittest.TestCase):
    """One folder is one project: a prefixed ID names another project, never ours."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "mobile"
        workspace.init(self.root, "MOB", "Mobile")
        put(
            self.root / "features/login/FEAT-001.md",
            feature_doc("MOB", "FEAT-001", depends_on=["API:FEAT-001"]),
        )
        put(
            self.root / "features/login/FEAT-002.md",
            feature_doc("MOB", "FEAT-002", depends_on=["API:FEAT-001", "FEAT-001"]),
        )

    def test_a_prefixed_id_is_never_read_as_this_projects_feature(self):
        self.assertEqual(waves.feature_deps(self.root, "FEAT-002"), ["FEAT-001"])
        self.assertEqual(waves.feature_deps(self.root, "FEAT-001"), [], "API:FEAT-001 is not ours")
        found = deps.of_feature(self.root, "MOB", "FEAT-002")
        self.assertEqual(
            [(d.kind, d.key) for d in found],
            [("depends_on", "API:FEAT-001"), ("depends_on", "MOB:FEAT-001")],
        )
        self.assertEqual([d.label("MOB") for d in found], ["API:FEAT-001", "FEAT-001"])

    def test_depends_on_waits_until_every_task_is_done(self):
        put_tasks(
            self.root / "features/login/FEAT-001.md", tasks_body("FEAT-001", "done", "in-progress")
        )
        lines = deps.waits(self.root, "MOB", "FEAT-002", ("depends_on",))
        self.assertIn("waits for FEAT-001 to be done (Depends on)", lines)
        put_tasks(self.root / "features/login/FEAT-001.md", tasks_body("FEAT-001", "done", "done"))
        lines = deps.waits(self.root, "MOB", "FEAT-002", ("depends_on",))
        self.assertNotIn("waits for FEAT-001 to be done (Depends on)", lines)

    def test_lint_finds_another_project_a_missing_feature_and_a_cycle(self):
        put(
            self.root / "features/other/FEAT-003.md",
            feature_doc("MOB", "FEAT-003", depends_on=["FEAT-009", "FEAT-004"]),
        )
        put(
            self.root / "features/next/FEAT-004.md",
            feature_doc("MOB", "FEAT-004", depends_on=["FEAT-003"]),
        )
        found = deps.problems(self.root, "MOB")
        self.assertIn(("FEAT-001", "depends_on API:FEAT-001: API is not this project"), found)
        self.assertIn(("FEAT-003", "depends_on FEAT-009, which has no feature"), found)
        self.assertIn(("FEAT-003", "depends_on forms a cycle"), found)

    def test_needed_by_lists_the_features_that_wait(self):
        names = sorted((d.kind, d.key) for d in deps.needed_by(self.root, "MOB", "FEAT-001"))
        self.assertEqual(names, [("depends_on", "MOB:FEAT-002")])


class AppsTests(unittest.TestCase):
    """One folder with several apps: one project for all, or one project folder per app."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)

    def apps_here(self):
        for folder, marker in (
            ("mobile", "pubspec.yaml"),
            ("frontend", "package.json"),
            ("backend", "pom.xml"),
        ):
            put(self.repo / folder / marker, "x\n")
        put(self.repo / "docs/README.md", "# docs\n")

    def test_app_folders_are_found_from_names_and_build_files_alone(self):
        from kitlib import coderoots

        self.apps_here()
        found = {a["folder"]: (a["scope"], a["kind"]) for a in coderoots.apps(self.repo)}
        self.assertEqual(
            found,
            {
                "backend": ("API", "service"),
                "frontend": ("WEB", "web"),
                "mobile": ("MOB", "mobile"),
            },
        )
        lone = self.repo / "lone"
        put(lone / "package.json", "{}\n")
        self.assertEqual(coderoots.apps(lone), [], "one app at the root is not a program")

    def test_intake_asks_one_project_or_one_per_app(self):
        from tests.test_analysis_first import SKILLS, _load

        start = _load(SKILLS / "ps-start/scripts/start.py", "start_apps")
        self.apps_here()
        seen = start.glance(self.repo)
        self.assertEqual(len(seen["apps"]), 3)
        question = next(q for q in start.intake_questions(seen) if "apps" in q)
        self.assertIn("MOB → mobile/", question["q"])
        self.assertEqual(question["default"], "one project for all, each app a code root")


if __name__ == "__main__":
    unittest.main()
