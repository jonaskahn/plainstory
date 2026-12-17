"""A built feature does not change in place; a change to it is a nested CR. Hand-off menus."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import (
    chain,
    console_act,
    featdoc,
    frontmatter,
    handoff,
    hashing,
    increment,
    lifecycle,
    progress,
    recordops,
)
from tests import test_lifecycle, test_workflow
from tests.support import put_tasks

ROOT = Path(__file__).resolve().parents[2]


class Base(test_workflow.WorkflowTestCase):
    """FEAT-001 accepted, its two tasks written and confirmed."""

    approve = test_lifecycle.LifecycleTests.approve
    confirmed_tasks = test_lifecycle.LifecycleTests.confirmed_tasks

    def setUp(self):
        super().setUp()
        self.approve()
        self.confirmed_tasks()

    def move(self, tid, state, reason=""):
        """Set a task status the way the tracker status sync does."""
        return progress.set_task_status(self.root, "REF", tid, state, reason)

    def build(self):
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.move(tid, "in-progress")
            self.move(tid, "done")
        self.assertTrue(increment.is_done(self.base, "FEAT-001"))


class BuiltTests(Base):
    """FEAT-001 is built: every task done, every criterion covered."""

    def setUp(self):
        super().setUp()
        self.build()

    def test_nothing_changes_a_built_feature_in_place(self):
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")
        with self.assertRaisesRegex(ValueError, "is built"):
            chain.confirm_tasks(self.base, "FEAT-001")
        with self.assertRaisesRegex(ValueError, "is built"):
            self.move("TASK-001-1", "in-progress")
        self.assertEqual(progress.status_of(self.draft), "done")

    def test_a_change_to_a_built_feature_nests_inside_it(self):
        ctx = recordops.Ctx(self.root, "REF", "ps-craft")
        plan, kind = recordops.change_of(
            ctx, "FEAT-001", "Refund shipping too", "customers asked", {"decided_by": "self"}
        )
        self.assertEqual(kind, "nested")
        warnings = recordops.execute(ctx, plan, "change-nested", ", ".join(plan.made))
        self.assertEqual(warnings, [])
        self.assertEqual(len(plan.made), 1, "one CR and no new feature")
        cr = plan.made[0]
        nested = self.base / "changes" / f"{cr}.md"
        self.assertTrue(nested.is_file(), "one change request file")
        fm = frontmatter.parse(nested.read_text()).fm
        self.assertEqual(
            (fm["subtype"], fm["affects"], fm["status"]), ("nested", ["REF:FEAT-001"], "proposed")
        )
        self.assertEqual(fm["feat"], "FEAT-001")
        self.assertNotIn("increment", fm)
        self.assertEqual(progress.status_of(self.draft), "done", "the built feature stays")
        self.assertEqual(
            sorted(p.name for p in (self.base / "features/general").glob("FEAT-*.md")),
            ["FEAT-001.md"],
        )

    def test_the_console_offers_a_change_for_a_built_feature(self):
        offered = console_act.options(self.root, "REF:FEAT-001")
        self.assertEqual([a["action"] for a in offered["actions"]], ["change"])
        self.assertEqual(offered["actions"][0]["step"], "next")
        self.assertEqual(offered["changes"], [])
        checked = console_act.check(
            self.root,
            {
                "action": "change",
                "key": "REF:FEAT-001",
                "fields": {
                    "title": "Refund shipping too",
                    "role": "PO",
                    "name": "Lan",
                    "evidence_kind": "url",
                    "evidence": "https://example.test/decision/7",
                },
            },
        )
        self.assertTrue(checked["ok"], checked)
        self.assertTrue(
            any(c.startswith("new changes/CR-") for c in checked["changed"]),
            checked["changed"],
        )

    def test_lint_flags_a_built_feature_edited_by_hand(self):
        from tests.test_lint_rules import lint  # the linter module the rule tests load

        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            lint.main(["--root", str(self.root), "--gate", "review", "--format", "json"])
        rules = {f["rule"] for f in json.loads(out.getvalue())["findings"]}
        self.assertIn("L-085", rules)


def row(item, station, condition="in-progress", status="draft", blockers=()):
    return {
        "id": item,
        "station": station,
        "condition": condition,
        "status": status,
        "blockers": list(blockers),
    }


class MenuTests(Base):
    """What the person is offered when the chain ends."""

    def test_after_craft_craft_the_next_feature_or_later(self):
        rows = [
            row("REF:FEAT-001", "deliver", "complete", "ready-to-publish"),
            row("REF:FEAT-002", "spec", "not-started"),
        ]
        answer = {"mode": "done", "done": "ps-craft", "waiting": [], "complete": []}
        menu = handoff.suggest(answer, rows, self.base)
        self.assertEqual([m["skill"] for m in menu["menu"]], ["ps-craft", None])
        self.assertTrue(menu["menu"][0]["recommended"])
        self.assertIn("REF:FEAT-002", menu["menu"][0]["label"])

    def test_a_problem_an_earlier_step_owns_is_handed_back(self):
        rows = [
            row(
                "REF:FEAT-002",
                "tasks",
                "blocked",
                "ready-to-publish",
                ["TASK-002-1 traces AC-002-9, which the feature lacks"],
            )
        ]
        answer = handoff.decide(rows, done="ps-craft")
        self.assertEqual(answer["mode"], "stop")
        menu = handoff.suggest(answer, rows, self.base)
        first = menu["menu"][0]
        self.assertEqual(
            (first["kind"], first["skill"], first["recommended"]), ("handback", "ps-craft", True)
        )
        self.assertIn("Fix it first, or carry on?", menu["ask"])
        self.assertEqual(handoff.fixer({"station": "review"}, "approval is stale"), "ps-craft")

    def test_a_moving_chain_gets_no_menu(self):
        answer = {"mode": "continue", "done": "ps-craft"}
        self.assertNotIn("menu", handoff.suggest(answer, [], self.base))


class LayoutTests(Base):
    def test_actions_come_in_working_order(self):
        entries = [
            {"action": a, "enabled": e}
            for a, e in (
                ("return-spec", True),
                ("q-answer", False),
                ("tasks-confirm", True),
                ("q-withdraw", True),
                ("feature-accept", True),
            )
        ]
        laid = console_act._arrange(entries)
        self.assertEqual(
            [(e["action"], e["step"]) for e in laid],
            [
                ("feature-accept", "next"),
                ("tasks-confirm", "next"),
                ("return-spec", "back"),
                ("q-withdraw", "back"),
                ("q-answer", "next"),
            ],
        )


class NoInPlaceChange(Base):
    """Every other path that could edit a built feature points to a nested change request."""

    def setUp(self):
        super().setUp()
        self.build()

    def test_an_answer_cannot_amend_a_built_feature(self):
        ctx = recordops.Ctx(self.root, "REF", "ps-craft")
        with self.assertRaisesRegex(recordops.RecordError, "record.py change --of FEAT-001"):
            recordops.amendment_new(ctx, "FEAT-001", "5 days ago", "6 days ago")

    def test_an_in_place_change_request_points_to_the_nested_one(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "cr_cli", ROOT / "skills/ps-craft/scripts/cr.py"
        )
        cr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cr)

        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = cr.main(
                ["open", "--affects", "FEAT-001", "--title", "x", "--cwd", str(self.root)]
            )
        self.assertNotEqual(code, 0)
        self.assertIn("record.py change --of FEAT-001", err.getvalue())

    def test_the_board_sends_a_decision_on_a_built_feature_to_a_change_request(self):
        from kitlib import boards

        row = {
            "feature": {"state": "confirmed", "pending": ["DEC-004"]},
            "tasks": {"state": "confirmed", "pending": []},
            "built": True,
        }
        said = boards._feature_next(self.base, "REF", "FEAT-001", row, {}, "done")
        self.assertIn("record.py change --of FEAT-001", said)
        self.assertIn(
            "take decision DEC-004",
            boards._feature_next(self.base, "REF", "FEAT-001", {**row, "built": False}, {}, "done"),
        )


class ChangeTests(Base):
    """`record.py change`: in place while nothing is built, a nested CR once building began."""

    def ctx(self):
        return recordops.Ctx(self.root, "REF", "ps-craft")

    def test_an_untouched_accepted_feature_changes_in_place(self):
        before = self.draft.read_text()
        self.assertEqual(increment.route(self.base, "FEAT-001"), "in-place")
        plan, kind = recordops.change_of(
            self.ctx(), "FEAT-001", "Allow 7 days", "policy changed", {"decided_by": "self"}
        )
        self.assertEqual(kind, "in-place")
        recordops.execute(self.ctx(), plan, "change-in-place", ", ".join(plan.made))
        self.assertEqual(len(plan.made), 1, "no new feature is reserved")
        text = next((self.base / "changes").glob(f"{plan.made[0]}--*.md")).read_text()
        for line in ("subtype: in-place", "base: REF:FEAT-001", "## Apply in place"):
            self.assertIn(line, text)
        self.assertEqual(self.draft.read_text(), before, "the agent edits the feature next")

    def done_on_tracker(self, item="REF:FEAT-001", key="SHOP-1"):
        from kitlib import tracker

        pulled = tracker.read_pulled(self.base)
        items = {
            **(pulled.get("items") or {}),
            item: {"key": key, "tracker": "Done", "local": "done"},
        }
        tracker.write_pulled(self.base, {"synced": "2026-12-17", "items": items})

    def test_a_started_task_still_changes_in_place(self):
        self.move("TASK-001-1", "in-progress")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        self.assertEqual(increment.touched(self.base, "FEAT-001"), [])
        self.assertEqual(increment.route(self.base, "FEAT-001"), "in-place")
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", "Allow 7 days", "", {})
        self.assertEqual(kind, "in-place")
        decided = increment.decide(self.base, "FEAT-001")
        self.assertEqual(decided["route"], "in-place")
        self.assertIn("not done on the tracker", decided["say"])

    def test_a_published_feature_changed_in_place_updates_the_same_item(self):
        from kitlib import publish, rtm, workspace

        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "acme/shop#42", "State": "published"},
            "ps-ship",
        )
        self.move("TASK-001-1", "in-progress")
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", "Allow 7 days", "", {})
        self.assertEqual(kind, "in-place")
        recordops.execute(self.ctx(), plan, "change-in-place", ", ".join(plan.made))
        text = next((self.base / "changes").glob(f"{plan.made[0]}--*.md")).read_text()
        self.assertIn("publish: pending", text, "marked as needing a tracker update")
        manifest = workspace.load(self.base / "project.yaml")
        row = publish.levels_plan(self.base, "REF:FEAT-001", "feature", manifest)["rows"][0]
        self.assertEqual((row["action"], row["key"]), ("update", "acme/shop#42"), "no new issue")

    def test_a_task_done_on_the_tracker_stays_as_written_in_place(self):
        self.done_on_tracker("REF:TASK-001-1", "SHOP-2")
        decided = increment.decide(self.base, "FEAT-001")
        self.assertEqual((decided["route"], decided["done_tasks"]), ("in-place", ["TASK-001-1"]))
        self.assertIn("Leave TASK-001-1 as written", decided["say"])

    def test_done_on_the_tracker_turns_the_change_into_a_proposed_cr(self):
        self.done_on_tracker()
        self.assertIn("SHOP-1 is Done on the tracker", increment.touched(self.base, "FEAT-001")[0])
        self.assertTrue(increment.is_done(self.base, "FEAT-001"))
        self.assertEqual(increment.route(self.base, "FEAT-001"), "nested")
        decided = increment.decide(self.base, "FEAT-001")
        self.assertEqual(decided["route"], "change-request")
        self.assertIn("open it only on yes", decided["say"])
        self.assertTrue(decided["ask_first"].startswith("Before editing, offer to pull"))
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", "Allow 7 days", "", {})
        self.assertEqual(kind, "nested")
        self.assertEqual(len(plan.made), 1, "only the change request: same feature ID")

    def test_version_1_of_a_live_feature_changes_through_a_nested_cr(self):
        text = self.draft.read_text()
        self.draft.write_text(text.replace("\n---\n", "\norigin: as-is\n---\n", 1))
        self.assertIn(
            "version 1 of a feature live before the kit", increment.touched(self.base, "FEAT-001")
        )
        self.assertEqual(increment.route(self.base, "FEAT-001"), "nested")
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", "Allow 7 days", "", {})
        self.assertEqual(kind, "nested")

    def test_a_nested_change_needs_the_feature_done_on_the_tracker(self):
        with self.assertRaisesRegex(recordops.RecordError, "change it in place"):
            recordops.nested_change(self.ctx(), "FEAT-001", "x change", "", {})

    def test_a_draft_is_edited_directly(self):
        self.draft.write_text(
            self.draft.read_text().replace("status: ready-to-publish", "status: draft")
        )
        with self.assertRaisesRegex(recordops.RecordError, "edit its feature directly"):
            recordops.change_of(self.ctx(), "FEAT-001", "x change", "", {})


class LabelTests(Base):
    """A milestone and free tags live in the feature's front matter and never make it stale."""

    def test_labels_change_front_matter_only(self):
        from kitlib import chain as chain_lib
        from kitlib import labels

        before = hashing.draft_hash(self.draft.read_text())
        state = chain_lib.feature_state(self.base, "FEAT-001")["feature"]["state"]
        out = labels.set_labels(self.base, "FEAT-001", milestone="M1", add=["area:billing", "beta"])
        self.assertTrue(out["changed"] and out["milestone_added"])
        self.assertEqual(out["after"], {"milestone": "m1", "tags": ["area:billing", "beta"]})
        self.assertEqual(hashing.draft_hash(self.draft.read_text()), before)
        self.assertEqual(chain_lib.feature_state(self.base, "FEAT-001")["feature"]["state"], state)
        self.assertEqual([m["name"] for m in labels.milestones(self.base)], ["m1"])
        self.assertEqual(labels.current(self.base), "m1")
        self.assertEqual(labels.tags_in_use(self.base), {"": ["beta"], "area": ["billing"]})
        labels.set_labels(self.base, "FEAT-001", clear_milestone=True, remove=["beta"])
        self.assertEqual(
            labels.of(self.base, "FEAT-001"), {"milestone": None, "tags": ["area:billing"]}
        )

    def test_the_label_command_writes_and_reports(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "record_cli", ROOT / "skills/_shared/scripts/record.py"
        )
        record = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(record)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = record.main(
                ["label", "FEAT-001", "--milestone", "m2", "--add", "beta", "--cwd", str(self.root)]
            )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["after"], {"milestone": "m2", "tags": ["beta"]})

    def test_bad_labels_are_refused(self):
        from kitlib import labels

        for bad in ("two words", "group:x", "milestone:m1", ""):
            with self.assertRaises(labels.LabelError, msg=bad):
                labels.set_labels(self.base, "FEAT-001", add=[bad])
        with self.assertRaises(labels.LabelError):
            labels.set_labels(self.base, "FEAT-001", remove=["absent"])

    def test_milestones_keep_their_order(self):
        from kitlib import labels

        labels.add_milestone(self.base, "m1", "first usable refund")
        labels.add_milestone(self.base, "m2", due="2027-01-31")
        labels.order_milestones(self.base, ["m2", "m1"])
        self.assertEqual([m["name"] for m in labels.milestones(self.base)], ["m2", "m1"])
        self.assertEqual(labels.position(self.base, "m1"), 1)
        self.assertEqual(labels.position(self.base, None), 2)
        with self.assertRaises(labels.LabelError):
            labels.add_milestone(self.base, "m3", due="soon")


class NextTaskTests(Base):
    """`Next:` names a task that can start, not one still waiting for the task it split from.

    `Base.confirmed_tasks` writes two tasks; this class rewrites them as three and adds a
    dependency, then confirms the tasks again.
    """

    def setUp(self):
        super().setUp()
        from tests.support import task_block

        blocks = "\n".join(
            [task_block(n, done="observable criterion verified") for n in (1, 2)]
            + [task_block(3, done="observable criterion verified") + "Depends on: TASK-001-1\n"]
        )
        put_tasks(
            self.base / "features/general/FEAT-001.md",
            blocks,
            **{
                "feat": "FEAT-001",
                "status": "ready",
                "spec_hash": hashing.draft_hash(self.draft.read_text()),
            },
        )
        chain.confirm_tasks(self.base, "FEAT-001")

    def _next(self) -> str:
        from kitlib import boards, markdown

        body = featdoc.tasks_body(self.draft.read_text())
        states = {t: markdown.task_progress(b) for t, b in markdown.task_blocks(body).items()}
        row = {
            "feature": {"state": "confirmed", "pending": []},
            "tasks": {"state": "confirmed", "pending": []},
            "built": False,
        }
        return boards._feature_next(self.base, "REF", "FEAT-001", row, states, "tasks")

    def test_a_task_waiting_for_its_dependency_is_not_named(self):
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.move(tid, "done")
        self.assertIn("deliver TASK-001-3", self._next())

    def test_among_the_open_tasks_the_lowest_id_starts(self):
        self.assertIn("deliver TASK-001-1", self._next())

    def test_when_every_open_task_waits_the_lowest_is_named(self):
        self.move("TASK-001-2", "done")
        self.assertIn("deliver TASK-001-1", self._next())


class ProgressLines(unittest.TestCase):
    """Progress lines are left out of the tasks hashes in every form the task parser reads."""

    TEXT = (
        "---\nfeat: FEAT-001\n---\n\n### TASK-001-1 — [backend] Do it\nTraces to: AC-001-1\n"
        "Do:\n  1. Do it.\nDone when: done\n{status}\n"
    )

    def test_every_form_is_a_progress_line(self):
        plain = chain.confirmed_tasks_hash(self.TEXT.format(status="Status: not-started"))
        for form in ("- Status: done", "* Status: done", "  Status : done", "Status by: anh"):
            self.assertEqual(chain.confirmed_tasks_hash(self.TEXT.format(status=form)), plain, form)
