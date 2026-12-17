import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from kitlib import gitignore, ids, miniyaml, paths, schema, tables, workspace


def git_init(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(folder)], check=True)


class WorkspaceTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "refunds"


class FlatTests(WorkspaceTestCase):
    def init_flat(self):
        return workspace.init(
            self.root,
            "REF",
            "Refunds",
            "example.atlassian.net",
            "PROJ",
            approvers=[{"role": "PO", "name": "Lan Nguyen", "account_id": "712020:aa11"}],
        )

    def test_init_creates_manifest_tree_and_meta_files(self):
        created = self.init_flat()
        self.assertIn("project.yaml", created)
        manifest = miniyaml.loads((self.root / "project.yaml").read_text())
        self.assertEqual(manifest["scope"], "REF")
        self.assertNotIn("transitions", manifest["publish"])
        self.assertEqual(
            manifest["tracker"],
            {"kind": "jira", "site": "example.atlassian.net", "project_key": "PROJ"},
        )
        self.assertIs(manifest["publish"]["sandbox"], True)
        self.assertEqual(manifest["approvers"][0]["account_id"], "712020:aa11")
        for folder in (
            "inputs/sources",
            "inputs/assets",
            "inputs/snapshots",
            "analysis/ideas",
            "features",
            "diagrams",
            "review",
            "questions",
            "decisions",
            "changes",
            ".metadata",
        ):
            self.assertTrue((self.root / folder).is_dir(), folder)
        registry = tables.parse((self.root / ".metadata" / "id-registry.md").read_text())
        self.assertEqual(registry.table.header, schema.REGISTRY_COLUMNS)
        self.assertEqual(registry.table.rows, [])
        rtm = tables.parse((self.root / paths.RTM).read_text())
        self.assertEqual(rtm.table.header[0], "Spec ID")
        self.assertIn("Tracker [ps-ship]", rtm.table.header)
        index = (self.root / "GUIDE.md").read_text()
        self.assertTrue(index.startswith(workspace.DOC_INDEX_BANNER))
        self.assertIn("FEAT-001.md", index)
        self.assertNotIn(".feature.md", index)
        self.assertEqual(manifest["kit"], "plainstory")
        self.assertIn("never FEATURE", index)
        self.assertFalse((self.root.parent / "AGENTS.md").exists())
        taken = ids.taken_ids(self.root)
        self.assertNotIn("FEAT-001", taken)

    def test_init_and_refresh_never_touch_the_repository_agent_files(self):
        repo = self.root.parent / "with-agents"
        repo.mkdir()
        (repo / "AGENTS.md").write_text("# Rules\n\nKeep this.\n")
        workspace.init(repo / "refunds", "REF", "Refunds")
        workspace.refresh(repo / "refunds", "REF", apply=True)
        self.assertEqual((repo / "AGENTS.md").read_text(), "# Rules\n\nKeep this.\n")

    def test_refresh_rewrites_a_banner_index_and_leaves_a_foreign_one(self):
        self.init_flat()
        path = self.root / "GUIDE.md"
        path.write_text(workspace.DOC_INDEX_BANNER + "\n\nstale\n")
        (self.root / paths.READ_FIRST).write_text("old\n")
        plan = workspace.refresh(self.root, "REF")
        self.assertIn("refresh GUIDE.md", plan)
        self.assertTrue(any(line.startswith(f"write {paths.READ_FIRST}") for line in plan))
        self.assertIn("stale", path.read_text())
        workspace.refresh(self.root, "REF", apply=True)
        self.assertEqual(path.read_text(), workspace.doc_index_text())
        self.assertEqual((self.root / paths.READ_FIRST).read_text(), workspace.read_first_text())
        path.write_text("# Mine\n")
        workspace.refresh(self.root, "REF", apply=True)
        self.assertEqual(path.read_text(), "# Mine\n")

    def test_init_creates_the_named_folder_and_marks_it(self):
        repo = self.root.parent / "plain"
        workspace.init(repo / "payroll", "PAY", "Payroll")
        self.assertTrue(workspace.is_project(repo / "payroll"))
        self.assertFalse((repo / "project.yaml").exists())
        self.assertEqual(sorted(p.name for p in repo.iterdir()), ["payroll"])
        self.assertEqual(workspace.layout_of(repo / "payroll"), "folder")

    def test_init_refuses_a_folder_that_already_holds_a_manifest(self):
        repo = self.root.parent / "old"
        repo.mkdir()
        (repo / "project.yaml").write_text("scope: OLD\nname: Old\n")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.init(repo, "NEW", "New")
        self.assertEqual((repo / "project.yaml").read_text(), "scope: OLD\nname: Old\n")

    def test_new_manifest_has_sources_evidence_and_ignore_folders(self):
        self.init_flat()
        data = miniyaml.loads((self.root / "project.yaml").read_text())
        self.assertEqual(data["sources"], [])
        self.assertEqual(
            data["evidence"]["allowed_kinds"], ["url", "ticket", "document", "meeting"]
        )
        self.assertEqual(
            workspace.evidence_kinds(self.root, "REF"), data["evidence"]["allowed_kinds"]
        )

    def test_approvers_are_added_once_and_blank_values_are_refused(self):
        self.init_flat()
        workspace.add_approver(self.root, "REF", "BA", "An Tran", "712020:bb22")
        self.assertEqual(
            [a["name"] for a in workspace.approver_list(self.root, "REF")],
            ["Lan Nguyen", "An Tran"],
        )
        for bad in (
            ("BA", "", "x:1"),
            ("", "N", "x:1"),
            ("BA", "TBD", "x:1"),
            ("BA", "N", "unknown"),
        ):
            with self.assertRaises(workspace.WorkspaceError):
                workspace.add_approver(self.root, "REF", *bad)
        with self.assertRaises(workspace.WorkspaceError):
            workspace.add_approver(self.root, "REF", "PO", "Lan", "712020:aa11")

    def test_source_registry_validates_and_round_trips(self):
        self.init_flat()
        pattern = r"^LEG-\d{3}$"
        workspace.add_source(
            self.root, "REF", "wiki-1", "confluence", "SPACE/Home", "2026-11-01", 104, pattern
        )
        found = workspace.source_list(self.root, "REF")
        self.assertEqual(
            found,
            [
                {
                    "id": "wiki-1",
                    "system": "confluence",
                    "root": "SPACE/Home",
                    "snapshot_date": "2026-11-01",
                    "expected_count": 104,
                    "legacy_id_pattern": pattern,
                }
            ],
        )
        cases = [
            ("Wiki 1", "c", "r", "2026-11-01", 1, ""),
            ("wiki-2", "", "r", "2026-11-01", 1, ""),
            ("wiki-2", "c", "r", "01/11/2026", 1, ""),
            ("wiki-2", "c", "r", "2026-11-01", -1, ""),
            ("wiki-2", "c", "r", "2026-11-01", 1, "("),
            ("wiki-1", "c", "r", "2026-11-01", 1, ""),
        ]
        for case in cases:
            with self.assertRaises(workspace.WorkspaceError, msg=case):
                workspace.add_source(self.root, "REF", *case)

    def test_init_makes_import_folders_and_ignores_generated_and_run_files(self):
        git_init(self.root.parent)
        self.init_flat()
        self.assertTrue((self.root / "inputs/sources/imports").is_dir())
        self.assertTrue((self.root / "analysis/candidates").is_dir())
        for folder in (paths.GENERATED, paths.RUN):
            self.assertTrue((self.root / folder).is_dir(), folder)
            self.assertFalse((self.root / folder / ".gitkeep").exists(), folder)
        ignored = (self.root / ".gitignore").read_text().splitlines()
        self.assertIn(f"/{paths.GENERATED}/", ignored)
        self.assertIn(f"/{paths.RUN}/", ignored)
        self.assertIn("/**/INDEX.md", ignored)
        # Truth stays flat and is never ignored.
        for truth in (paths.ID_REGISTRY, paths.WRITE_LOG, paths.READ_FIRST):
            self.assertTrue((self.root / truth).is_file(), truth)
            self.assertNotIn(f"/{truth}", ignored)

    def test_init_in_a_plain_folder_skips_every_git_step(self):
        self.init_flat()
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / ".gitignore").exists())
        self.assertEqual(workspace.resolve(self.root), "REF")
        gitignore.merge_union(self.root / paths.META, "activity.log merge=union")
        self.assertFalse((self.root / paths.META / ".gitattributes").exists())
        plan = workspace.refresh(self.root, "REF")
        self.assertFalse(any(".gitignore" in line for line in plan), plan)

    def test_refresh_adds_the_git_lines_once_the_folder_joins_a_repository(self):
        self.init_flat()
        git_init(self.root)
        plan = workspace.refresh(self.root, "REF")
        self.assertTrue(any(".gitignore" in line for line in plan), plan)
        workspace.refresh(self.root, "REF", apply=True)
        ignored = (self.root / ".gitignore").read_text().splitlines()
        self.assertIn(f"/{paths.GENERATED}/", ignored)
        gitignore.merge_union(self.root, "*.log merge=union")
        self.assertIn("*.log merge=union", (self.root / ".gitattributes").read_text())
        self.assertFalse(any(".gitignore" in line for line in workspace.refresh(self.root, "REF")))

    def test_stray_folders_are_reported_but_known_and_hidden_ones_are_not(self):
        self.init_flat()
        self.assertEqual(workspace.stray_folders(self.root), [])
        for name in ("scratch", "old-notes", ".git", "node_modules", "skills", ".hidden"):
            (self.root / name).mkdir(exist_ok=True)
        (self.root / "README.md").write_text("a file, not a folder")
        self.assertEqual(workspace.stray_folders(self.root), ["old-notes", "scratch"])
        self.assertEqual(workspace.stray_folders(self.root, ["scratch/"]), ["old-notes"])

    def test_init_refuses_to_overwrite(self):
        self.init_flat()
        with self.assertRaises(workspace.WorkspaceError):
            self.init_flat()

    def test_invalid_scope_is_rejected(self):
        with self.assertRaises(workspace.WorkspaceError):
            workspace.init(self.root, "ref", "x")

    def test_no_manifest_means_no_mode(self):
        self.assertEqual(workspace.mode_of(self.root), "none")

    def test_path_traversal_scope_is_rejected(self):
        with self.assertRaises(workspace.WorkspaceError):
            workspace.scope_dir(self.root, "../../outside")

    def test_detect_and_resolve_in_flat_mode(self):
        self.assertEqual(workspace.detect(self.root)["mode"], "none")
        self.init_flat()
        info = workspace.detect(self.root / "features")
        self.assertEqual((info["mode"], info["scopes"]), ("project", ["REF"]))
        self.assertEqual(workspace.resolve(self.root, cwd=self.root / "features"), "REF")
        self.assertEqual(workspace.scope_dir(self.root, "REF"), self.root)


class FindRootTests(WorkspaceTestCase):
    """A project folder is found above the current folder, else among its children."""

    def setUp(self):
        super().setUp()
        self.here = self.root.parent
        workspace.init(self.here / "refunds", "REF", "Refunds")

    def test_root_is_found_from_a_folder_inside_the_project(self):
        nested = self.here / "refunds" / "features"
        self.assertEqual(workspace.find_root(nested), self.here / "refunds")

    def test_root_is_found_in_a_child_folder(self):
        self.assertEqual(workspace.find_root(self.here), self.here / "refunds")

    def test_a_manifest_without_the_marker_is_not_a_project(self):
        other = self.here / "other"
        other.mkdir()
        (other / "project.yaml").write_text("scope: OTH\nname: Other\n")
        self.assertEqual(workspace.find_root(other), None)
        self.assertEqual(workspace.find_root(self.here), self.here / "refunds")

    def test_two_child_projects_are_never_guessed(self):
        workspace.init(self.here / "orders", "ORD", "Orders")
        with self.assertRaises(workspace.AskUser) as ctx:
            workspace.find_root(self.here)
        self.assertEqual(
            ctx.exception.options, [str(self.here / "orders"), str(self.here / "refunds")]
        )

    def test_a_named_key_must_be_this_projects(self):
        root = self.here / "refunds"
        self.assertEqual(workspace.resolve(root, arg="REF"), "REF")
        self.assertEqual(workspace.resolve(root, ref="REF:FEAT-001"), "REF")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.resolve(root, arg="NOPE")

    def test_folder_and_key_come_from_the_name(self):
        self.assertEqual(workspace.folder_slug("Payroll"), "payroll")
        self.assertEqual(workspace.folder_slug("Refund requests"), "refund-requests")
        self.assertEqual(workspace.key_of("Payroll"), "PAY")
        self.assertEqual(workspace.key_of("Refund requests"), "RR")


class CommandLineTests(WorkspaceTestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = workspace.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_needs_choice_exits_with_three(self):
        workspace.init(self.root.parent / "refunds", "REF", "R")
        workspace.init(self.root.parent / "orders", "ORD", "O")
        code, _, err = self.run_cli("resolve", "--cwd", str(self.root.parent))
        self.assertEqual(code, workspace.EXIT_ASK)
        self.assertIn("refunds", err)

    def test_init_then_detect(self):
        code, out, _ = self.run_cli(
            "init",
            "--root",
            str(self.root.parent),
            "--folder",
            "refunds",
            "--scope",
            "REF",
            "--name",
            "R",
            "--approver",
            "PO|Lan|712020:aa11",
        )
        self.assertEqual(code, 0)
        self.assertIn("project.yaml", out)
        code, out, _ = self.run_cli("detect", "--cwd", str(self.root))
        self.assertIn('"project"', out)

    def test_missing_workspace_exits_with_error(self):
        code, _, err = self.run_cli("resolve", "--cwd", str(self.root))
        self.assertEqual(code, workspace.EXIT_ERROR)
        self.assertIn("init", err)

    def test_bad_approver_is_reported(self):
        code, _, err = self.run_cli(
            "init",
            "--root",
            str(self.root.parent),
            "--folder",
            "refunds",
            "--scope",
            "REF",
            "--name",
            "R",
            "--approver",
            "only-two|parts",
        )
        self.assertEqual(code, workspace.EXIT_ERROR)
        self.assertIn("approver", err)

    def test_cli_adds_and_lists_approvers_and_sources(self):
        workspace.init(self.root, "REF", "Refunds")
        where = ["--cwd", str(self.root)]
        code, out, _ = self.run_cli(
            "approvers", "add", "--role", "BA", "--name", "An", "--account-id", "9:z", *where
        )
        self.assertEqual(code, 0)
        self.assertIn("An", out)
        code, _, err = self.run_cli("approvers", "add", "--role", "BA", *where)
        self.assertEqual(code, workspace.EXIT_ERROR)
        self.assertIn("needs a real", err)
        code, out, _ = self.run_cli(
            "source",
            "add",
            "--id",
            "wiki",
            "--system",
            "confluence",
            "--root",
            "S/H",
            "--snapshot-date",
            "2026-11-01",
            "--expected-count",
            "3",
            *where,
        )
        self.assertEqual(code, 0)
        self.assertIn('"expected_count": 3', out)


if __name__ == "__main__":
    unittest.main()
