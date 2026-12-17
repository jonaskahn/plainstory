import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import dataformat, gitignore, graph, graph_query, schema, workspace
from tests.support import put

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "skills/_shared/scripts/data.py"
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
OWNER_OF = {name: kind.owner for name, kind in dataformat.KINDS.items()}


def git(path, *args):
    return subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, text=True, check=True
    ).stdout


class DataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "docs"
        shutil.copytree(FIXTURE, self.root)
        graph.build(self.root, "REF")

    def export_all(self):
        for kind, owner in OWNER_OF.items():
            dataformat.write_kind(self.root, kind, owner)

    def cli(self, *args):
        done = subprocess.run(
            [sys.executable, str(DATA), *args, "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return done.returncode, done.stdout, done.stderr

    def test_every_kind_is_written_valid_and_indexed(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        index = json.loads((folder / "index.json").read_text())
        self.assertEqual(sorted(index["files"]), sorted(k.file for k in dataformat.KINDS.values()))
        for kind in dataformat.KINDS:
            doc = json.loads((folder / f"{kind}.json").read_text())
            self.assertEqual(dataformat.validate(doc, kind), [], kind)
        self.assertEqual(dataformat.check(self.root), [])

    def test_rows_carry_qualified_keys_and_null_placeholders(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        features = json.loads((folder / "features.json").read_text())["rows"]
        self.assertEqual([r["id"] for r in features], ["REF:FEAT-001", "REF:FEAT-002"])
        first = features[0]
        self.assertIsNone(first["tracker"])
        self.assertEqual(
            (first["trackerStatus"], first["trackerUpdate"], first["state"]),
            (None, False, "in-review"),
        )
        self.assertEqual(first["openQuestions"], ["REF:Q-001"])
        nodes = json.loads((folder / "graph.json").read_text())["nodes"]
        self.assertTrue(all(n["key"].startswith("REF:") for n in nodes))

    def test_the_last_tracker_pull_shows_beside_features_and_tasks(self):
        from kitlib import data_export, tracker

        base = workspace.scope_dir(self.root, "REF")
        tracker.write_pulled(
            base,
            {
                "synced": "2026-12-10",
                "items": {
                    "REF:FEAT-001": {"key": "PROJ-1", "tracker": "In Progress", "local": "x"},
                    "REF:TASK-001-1": {"key": "PROJ-2", "tracker": "To Do", "local": "y"},
                },
            },
        )
        feature = next(
            r
            for r in data_export.export_features(self.root, "REF")["rows"]
            if r["id"] == "REF:FEAT-001"
        )
        self.assertEqual(feature["trackerStatus"], "In Progress")
        self.assertFalse(feature["trackerUpdate"])  # never published: nothing to update
        project = data_export.export_project(self.root, "REF")
        self.assertEqual(project["trackerSynced"], "2026-12-10")
        tasks = data_export.export_tasks(self.root, "REF")["rows"]
        for task in tasks:
            if task["id"] == "REF:TASK-001-1":
                self.assertEqual((task["trackerKey"], task["trackerStatus"]), ("PROJ-2", "To Do"))
            else:
                self.assertIsNone(task["trackerStatus"])

    def test_output_is_byte_deterministic(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        first = {p.name: p.read_bytes() for p in folder.glob("*.json")}
        self.export_all()
        self.assertEqual(first, {p.name: p.read_bytes() for p in folder.glob("*.json")})

    def test_a_skill_cannot_write_another_skills_kind(self):
        with self.assertRaises(dataformat.DataError):
            dataformat.write_kind(self.root, "tasks", "ps-ship")
        code, _, err = self.cli("export", "tasks", "--as", "ps-ship")
        self.assertEqual(code, 2)
        self.assertIn("owned by ps-craft", err)

    def test_export_all_writes_only_what_the_skill_may_write(self):
        code, out, _ = self.cli("export", "all", "--as", "ps-ship")
        self.assertEqual(code, 0, out)
        names = {p.name for p in (self.root / ".metadata/generated/data").glob("*.json")}
        self.assertEqual(
            names, {"index.json", "graph.json", "registry.json", "quality.json", "rtm.json"}
        )

    def test_every_relation_the_graph_emits_is_in_the_schema(self):
        """A relation outside schema.RELATIONS makes graph.json fail validation and go stale."""
        source = Path(graph.__file__).read_text()
        emitted = set(graph.FM_RELATIONS.values()) | set(
            re.findall(r'Edge\([^,()]+,\s*"(\w+)"', source)
        )
        self.assertIn("uses_asset", emitted)
        self.assertEqual(emitted - set(schema.RELATIONS), set())

    def test_validation_rejects_bad_rows(self):
        self.export_all()
        doc = json.loads((self.root / ".metadata/generated/data/graph.json").read_text())
        doc["edges"][0]["rel"] = "invented"
        doc["nodes"][0]["extra"] = 1
        doc["nodes"][1]["title"] = None
        errors = "\n".join(dataformat.validate(doc, "graph"))
        self.assertIn("edges[0].rel", errors)
        self.assertIn("nodes[0].extra: unknown field", errors)
        self.assertIn("nodes[1].title: must not be null", errors)

    def test_check_names_the_owner_of_a_missing_or_stale_file(self):
        self.export_all()
        (self.root / ".metadata/generated/data/tasks.json").unlink()
        put(
            self.root / "features/general/FEAT-002.md",
            (self.root / "features/general/FEAT-002.md").read_text() + "\nmore\n",
        )
        found = {f["kind"]: f for f in dataformat.check(self.root)}
        self.assertEqual(found["tasks"]["status"], "missing")
        self.assertEqual(found["tasks"]["owner"], "ps-craft")
        self.assertEqual(found["records"]["status"], "stale")
        code, out, _ = self.cli("check")
        self.assertEqual(code, 4)
        self.assertIn("ps-craft owns it", out)

    def test_graph_export_refuses_a_stale_graph(self):
        put(
            self.root / "features/general/FEAT-002.md",
            (self.root / "features/general/FEAT-002.md").read_text() + "\nmore\n",
        )
        with self.assertRaises(dataformat.DataError) as caught:
            dataformat.write_kind(self.root, "graph", "ps-start")
        self.assertIn("graph.py build", str(caught.exception))

    def test_graph_build_script_refreshes_graph_json(self):
        script = ROOT / "skills/_shared/scripts/graph.py"
        done = subprocess.run(
            [sys.executable, str(script), "build", "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.root / ".metadata/generated/data/graph.json").is_file())

    def test_no_body_text_leaves_the_project(self):
        feature_doc = self.root / "features/general/FEAT-001.md"
        feature_doc.write_text(feature_doc.read_text() + "\nPlain secret sentence for the body.\n")
        graph.build(self.root, "REF")
        self.export_all()
        blob = "".join(
            p.read_text() for p in (self.root / ".metadata/generated/data").glob("*.json")
        )
        self.assertNotIn("Plain secret sentence", blob)


class ConsoleFolderTests(unittest.TestCase):
    """The console folder sits beside the spec folders in both layouts and is never evidence."""

    def check(self, base, root, scope):
        before = graph.check(root, scope)
        (base / "console").mkdir()
        (base / "console/index.html").write_text("<p>FEAT-009</p>")
        (base / "console/notes.md").write_text("---\nid: FEAT-009\n---\nnot evidence\n")
        graph.build(root, scope)
        self.assertEqual(graph.check(root, scope), before)
        self.assertEqual(workspace.stray_folders(base), [])
        self.assertIsNone(graph_query.Store(root, scope).node(f"{scope}:FEAT-009"))

    def test_docs_layout(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "docs"
        shutil.copytree(FIXTURE, root)
        graph.build(root, "REF")
        self.check(root, root, "REF")


class GitHygieneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        git(self.repo, "init", "-q")
        self.root = self.repo / "docs"
        shutil.copytree(FIXTURE, self.root)
        graph.build(self.root, "REF")
        for kind, owner in OWNER_OF.items():
            dataformat.write_kind(self.root, kind, owner)

    def test_generated_folders_stay_out_of_git(self):
        git(self.repo, "add", "-A")
        staged = git(self.repo, "diff", "--cached", "--name-only")
        # Generated output never reaches git; the truth beside it does.
        self.assertNotIn(".metadata/generated/", staged)
        self.assertIn("docs/.metadata/id-registry.md", staged)
        self.assertEqual(
            git(self.repo, "status", "--porcelain", "docs/.metadata/generated/data"), ""
        )

    def test_the_repository_gitignore_is_not_touched(self):
        self.assertFalse((self.repo / ".gitignore").exists())
        self.assertEqual((self.root / ".metadata/generated/data/.gitignore").read_text(), "*\n")

    def test_an_existing_folder_keeps_its_own_gitignore(self):
        (self.root / ".metadata/generated/data/.gitignore").unlink()
        dataformat.write_kind(self.root, "tasks", "ps-craft")
        self.assertFalse((self.root / ".metadata/generated/data/.gitignore").exists())

    def test_check_warns_and_never_runs_git_changes(self):
        (self.root / ".metadata/generated/data/.gitignore").unlink()
        git(self.repo, "add", "-f", "docs/.metadata/generated/data")
        findings = gitignore.git_findings(self.root / ".metadata/generated/data", ["index.json"])
        self.assertTrue(any("git rm -r --cached" in f for f in findings))
        self.assertIn("docs/.metadata/generated/data/index.json", git(self.repo, "ls-files"))


if __name__ == "__main__":
    unittest.main()


class ConsoleFieldsTests(unittest.TestCase):
    """The fields the console's decision and trace screens read."""

    setUp = DataTests.setUp
    export_all = DataTests.export_all

    def rows(self, kind):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        return json.loads((folder / f"{kind}.json").read_text())

    def test_a_question_says_whether_it_blocks_but_keeps_its_options_home(self):
        question = next(self.root.rglob("Q-001.md"))
        question.write_text(
            question.read_text().replace(
                "updated: 2026-11-10\n", "updated: 2026-11-10\ncreated: 2026-11-01\n"
            )
        )
        graph.build(self.root, "REF")
        rows = self.rows("records")["rows"]
        row = next(r for r in rows if r["id"] == "REF:Q-001")
        self.assertEqual(
            (row["blocking"], row["stage"], row["created"]), (True, "spec", "2026-11-01")
        )
        self.assertNotIn("options", row)  # body text: the console server serves it on demand
        other = next(r for r in rows if r["kind"] != "q")
        self.assertEqual((other["blocking"], other["stage"]), (False, None))

    def test_the_project_lists_every_group_in_work_order(self):
        doc = self.rows("project")
        self.assertIsNone(doc["trackerSynced"])  # no tracker status pulled yet
        names = [(g["order"], g["name"]) for g in doc["groups"]]
        self.assertEqual(names, sorted(names))
        self.assertEqual(sum(g["current"] for g in doc["groups"]), 1)
        self.assertEqual(
            doc["currentGroup"], next(g["name"] for g in doc["groups"] if g["current"])
        )

    def test_features_carry_no_plan_fields(self):
        for row in self.rows("features")["rows"]:
            self.assertNotIn("planStatus", row)
            self.assertNotIn("hasContract", row)


class SuggestionTests(unittest.TestCase):
    def test_a_default_that_names_an_option_is_written_with_its_letter(self):
        from kitlib import questions

        options = ["14 days from delivery", "30 days from delivery"]
        line = questions.suggestion_line("30 days from delivery", "the shop terms say so", options)
        self.assertEqual(
            line,
            "Suggested answer (not applied): B) 30 days from delivery. Why: the shop terms say so.",
        )
        self.assertEqual(
            questions.suggestion_line("A", "", options),
            "Suggested answer (not applied): A) 14 days from delivery.",
        )
        self.assertEqual(questions.suggestion_line("", "why", options), "")
        body = "## Options\n\n- A) 14 days\n- B) 30 days\n\n" + line + "\n"
        self.assertEqual(
            questions.question_choices(body),
            {
                "options": ["A) 14 days", "B) 30 days"],
                "suggested": "B",
                "why": "the shop terms say so",
            },
        )

    def test_free_words_stay_a_suggestion_without_a_letter(self):
        from kitlib import questions

        body = "## Options\n\n- Not yet listed.\n\nSuggested answer (not applied): ask finance.\n"
        self.assertEqual(
            questions.question_choices(body),
            {"options": [], "suggested": "ask finance", "why": None},
        )


class ActivityTests(unittest.TestCase):
    """A script that changes spec files leaves one note; the console's activity list shows it."""

    setUp = DataTests.setUp
    export_all = DataTests.export_all

    def record(self, *args, env=None):
        import os

        return subprocess.run(
            [sys.executable, str(ROOT / "skills/_shared/scripts/record.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
            env={**os.environ, **(env or {})},
        )

    def test_a_write_is_noted_once_the_console_shows_the_project(self):
        self.record(
            "q",
            "new",
            "--title",
            "Before any data",
            "--affects",
            "FEAT-001",
            "--cwd",
            str(self.root),
            env={"PLAINSTORY_AGENT": "Codex"},
        )
        self.assertFalse((self.root / ".metadata/activity.log").exists())  # nothing shown yet
        self.export_all()
        done = self.record(
            "q",
            "new",
            "--title",
            "Is shipping refunded",
            "--affects",
            "FEAT-001",
            "--status",
            "open",
            "--cwd",
            str(self.root),
            env={"PLAINSTORY_AGENT": "Codex"},
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        notes = [
            json.loads(x) for x in (self.root / ".metadata/activity.log").read_text().splitlines()
        ]
        self.assertEqual(
            [(n["who"], n["skill"], n["verb"], n["item"], n["mark"]) for n in notes],
            [("codex", "ps-craft", "asked", "REF:FEAT-001", "change")],
        )
        # A plain folder, not a git repository: no merge rule is written.
        self.assertFalse((self.root / ".metadata/.gitattributes").exists())
        rows = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())[
            "rows"
        ]
        self.assertEqual((rows[0]["who"], rows[0]["verb"]), ("codex", "asked"))
        self.assertNotIn("shipping", json.dumps(rows))  # no field value leaves the project

    def test_the_console_runs_are_the_person_and_a_read_leaves_no_note(self):
        self.export_all()
        self.record(
            "q",
            "new",
            "--title",
            "Is shipping refunded",
            "--affects",
            "FEAT-001",
            "--cwd",
            str(self.root),
            env={"PLAINSTORY_ACTOR": "you"},
        )
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills/_shared/scripts/status.py"),
                "--cwd",
                str(self.root),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        notes = (self.root / ".metadata/activity.log").read_text().splitlines()
        self.assertEqual(len(notes), 1)
        self.assertEqual(json.loads(notes[0])["who"], "you")

    def agents(self, *args, name="codex"):
        import os

        env = {k: v for k, v in os.environ.items() if k not in ("PLAINSTORY_ACTOR",)}
        return subprocess.run(
            [sys.executable, str(ROOT / "skills/_shared/scripts/agents.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
            env={**env, "PLAINSTORY_AGENT": name},
        )

    def test_agents_report_what_they_work_on_and_others_see_it(self):
        self.export_all()
        done = self.agents(
            "working", "FEAT-001", "--skill", "ps-craft", "--doing", "writing the feature",
            "--cwd", str(self.root),
        )  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        mine = self.agents("now", "--cwd", str(self.root))
        self.assertIn("No other agent", mine.stdout)  # an agent never sees itself
        seen = self.agents("now", "--cwd", str(self.root), name="claude-code")
        self.assertIn("codex is working on REF:FEAT-001 (writing the feature)", seen.stdout)
        self.assertIn("Leave it alone unless the person says", seen.stdout)
        data = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())
        self.assertEqual(
            [(a["who"], a["item"], a["doing"]) for a in data["agents"]],
            [("codex", "REF:FEAT-001", "writing the feature")],
        )  # the console shows it without any spec change
        self.agents("done", "FEAT-001", "--skill", "ps-craft", "--cwd", str(self.root))
        seen = self.agents("now", "--cwd", str(self.root), name="claude-code")
        self.assertIn("No other agent", seen.stdout)  # finished: no longer working
        data = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())
        self.assertEqual(data["agents"], [])
        self.assertEqual(data["rows"][0]["mark"], "done")

    def test_an_old_note_without_a_mark_reads_as_a_change(self):
        from kitlib import activity, data_export

        activity.note(
            self.root,
            {"at": "2026-12-06T10:06:00Z", "who": "x", "verb": "y", "item": "REF:FEAT-001"},
        )
        data = data_export.export_activity(self.root, "REF")
        self.assertNotIn("credits", data)
        self.assertEqual(data["rows"][0]["mark"], "change")


class AgentNoteTests(unittest.TestCase):
    """Who an agent is, when it went quiet, and who worked on each item: report only."""

    def setUp(self):
        import os
        import tempfile

        from kitlib import activity

        self.activity = activity
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.env = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self.env)))
        for var in ("PLAINSTORY_ACTOR", "PLAINSTORY_AGENT", *(v for v, _ in activity.HOSTS)):
            os.environ.pop(var, None)

    def test_an_agent_names_itself_or_is_recognised_by_its_host(self):
        import os

        self.assertEqual(self.activity.who(), "agent")
        os.environ["CLAUDECODE"] = "1"
        self.assertEqual(self.activity.who(), "claude-code")
        os.environ["PLAINSTORY_AGENT"] = "  My Agent!  "
        self.assertEqual(self.activity.who(), "my-agent")
        self.assertEqual(self.activity.who(None, ["agree", "--by", "human"]), "you")
        os.environ["PLAINSTORY_ACTOR"] = "you"
        self.assertEqual(self.activity.who(), "you")

    def test_the_skill_and_step_come_from_the_script(self):
        script = Path("/kit/ps-craft/scripts/review.py")
        self.assertEqual(self.activity.skill(script, ["accept", "FEAT-001"]), "ps-craft")
        self.assertEqual(self.activity.step(script, ["accept", "FEAT-001"]), "feature")
        self.assertEqual(
            self.activity.skill(Path("/x/record.py"), ["q", "--as", "ps-ship"]), "ps-ship"
        )
        self.assertEqual(self.activity.step(Path("/x/chain.py"), ["check", "FEAT-001"]), "tasks")
        self.assertIsNone(self.activity.step(Path("/x/record.py"), ["q", "new"]))

    def test_working_quiet_and_finished(self):
        from datetime import datetime, timedelta, timezone

        now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
        at = lambda minutes: (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731

        def n(minutes, who, verb, item, mark="change", doing=None):
            return {"at": at(minutes), "who": who, "verb": verb, "item": item, "mark": mark,
                    "doing": doing}  # fmt: skip

        notes = [
            n(5, "codex", "wrote the tasks of", "R:TASK-001-1"),
            n(30, "codex", "is working on", "R:FEAT-001", "working", "writing tasks"),
            n(200, "gemini-cli", "wrote the tasks of", "R:FEAT-002"),
            n(300, "claude-code", "finished", "R:FEAT-003", "done"),
            n(400, "claude-code", "is working on", "R:FEAT-003", "working"),
            n(10, "you", "answered", "R:Q-001"),
            n(60 * 72, "old", "wrote the tasks of", "R:FEAT-004"),
        ]
        notes.sort(key=lambda n: n["at"], reverse=True)
        rows = self.activity.agents(notes, now)
        self.assertEqual(
            [(r["who"], r["item"], r["doing"], r["active"]) for r in rows],
            [
                ("codex", "R:FEAT-001", "writing tasks", True),
                ("gemini-cli", "R:FEAT-002", None, False),
            ],
        )  # the person, a finished agent and one quiet for days are left out
        self.assertEqual(rows[0]["lastItem"], "R:TASK-001-1")
        text = self.activity.describe(rows, "codex", now)
        self.assertEqual(len(text), 1)
        self.assertIn("gemini-cli went quiet on R:FEAT-002 3 h ago", text[0])
        self.assertIn("Ask the person before you carry it on", text[0])

    def test_finish_names_work_that_never_noted_its_start(self):
        import importlib.util

        script = ROOT / "skills/_shared/scripts/finish.py"
        spec = importlib.util.spec_from_file_location("finish_status_first", script)
        finish = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(finish)
        self.assertEqual(finish._not_started(self.base, "R", ["FEAT-001"]), ["FEAT-001"])
        self.activity.mark(self.base, "R", "working", ["FEAT-001"], "ps-craft", "writing")
        self.assertEqual(
            finish._not_started(self.base, "R", ["FEAT-001", "FEAT-002"]), ["FEAT-002"]
        )
        self.activity.mark(self.base, "R", "done", ["FEAT-001"], "ps-craft", "written")
        self.assertEqual(finish._not_started(self.base, "R", ["FEAT-001"]), ["FEAT-001"])

    def test_marks_are_shared_in_the_project_log(self):
        self.activity.mark(self.base, "R", "working", ["FEAT-001"], "ps-craft", "writing tasks")
        notes = self.activity.read(self.base)
        self.assertEqual([n["verb"] for n in notes], ["is working on"])
        self.assertEqual(notes[0]["item"], "R:FEAT-001")
        with self.assertRaises(ValueError):
            self.activity.mark(self.base, "R", "claimed", [])
