"""The delivery chain: feature, then tasks; one group at a time; hashes link the layers."""

import re

from kitlib import chain, frontmatter, groups, hashing, identity, paths, waves
from tests.support import put, put_tasks
from tests.test_workflow import WorkflowTestCase

TASKS = (
    "### TASK-001-1 — [backend] Record a refund\n"
    "Status: {one}\n"
    "Traces to: AC-001-1\n"
    "Do:\n"
    "  1. Record the request as pending.\n"
    "Done when: one pending request exists\n"
    "\n"
    "### TASK-001-2 — [backend] Refuse a late refund\n"
    "Status: {two}\n"
    "Traces to: AC-001-2\n"
    "Do:\n"
    "  1. Refuse a request after the window.\n"
    "Done when: a late request is refused\n"
)
FEATURE = (
    "---\nid: {feat}\ntype: feature\nscope: REF\nstatus: draft\n{extra}---\n"
    "## Goal\nNot written yet.\n"
)


class ChainTests(WorkflowTestCase):
    signoff = "optional"

    def tasks(self, feat="FEAT-001", one="not-started", two="not-started"):
        body = TASKS.format(one=one, two=two)
        path = paths.feature_doc(self.base, feat)
        return put_tasks(path, body, spec_hash=hashing.draft_hash(self.draft.read_text()))

    def accepted(self, status="ready-to-publish"):
        text = self.draft.read_text()
        head, sep, body = text.partition("\n---\n")
        head = re.sub(r"^status:.*$", f"status: {status}", head, count=1, flags=re.M)
        digest = hashing.short(hashing.draft_hash(text))
        head = (
            head.rstrip("\n") + f"\nsignoffs:\n  - self | accept | sha256:{digest} | 2026-01-01\n"
        )
        self.draft.write_text(head + sep + body)

    def accept_feature(self):
        self.accepted()
        stamp = chain.feature_stamp(self.base, "FEAT-001")
        self.draft.write_text(frontmatter.update(self.draft.read_text(), stamp))

    def dec(self, ident="DEC-009", affects="REF:FEAT-001"):
        put(
            self.base / f"decisions/{ident}.md",
            f"---\nid: {ident}\ntype: dec\nstatus: accepted\naffects: [{affects}]\n---\n\n"
            "Use cards only.\n",
        )

    def feature_doc(self, feat, group="general", extra=""):
        return put(
            self.base / f"features/{group}/{feat}.md",
            FEATURE.format(feat=feat, extra=extra),
        )

    def whole(self):
        self.accept_feature()
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_group_runs_its_features_round_then_its_tasks_round(self):
        self.assertEqual(chain.group_state(self.base, "general")["round"], "features")
        self.assertEqual(chain.gate(self.base, "features"), [])
        self.assertIn("FEAT-001: feature is unconfirmed", chain.gate(self.base, "tasks"))
        self.accept_feature()
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "missing")
        self.tasks()
        self.assertEqual(
            chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "unconfirmed"
        )
        chain.confirm_tasks(self.base, "FEAT-001", "both")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        by = chain.feature_state(self.base, "FEAT-001")["tasks"]["by"]
        self.assertEqual(identity.mode_of(by), "both")
        self.assertEqual((by["user"], by["name"]), ("tester", "Test Person"))

    def accept(self, feat, group="general"):
        path = self.base / f"features/{group}/{feat}.md"
        text = path.read_text().replace("status: draft", "status: ready-to-publish", 1)
        head, sep, body = text.partition("\n---\n")
        digest = hashing.short(hashing.draft_hash(text))
        head += f"\nsignoffs:\n  - self | accept | sha256:{digest} | 2026-01-01"
        path.write_text(head + sep + body)

    def test_every_feature_of_the_group_is_accepted_before_any_feature_goes_deeper(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.assertEqual(chain.gate(self.base, "tasks"), ["FEAT-002: feature is unconfirmed"])
        held = chain.tasks_gate(self.base, "FEAT-001")
        self.assertEqual(len(held), 1)
        self.assertIn("FEAT-002 (group general): feature is not accepted yet", held[0])
        self.tasks()
        with self.assertRaisesRegex(ValueError, "every feature of its group is accepted"):
            chain.confirm_tasks(self.base, "FEAT-001")
        self.accept("FEAT-002")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_change_to_an_accepted_feature_holds_nothing_but_itself(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["feature"]["state"], "stale")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.gate(self.base, "features", "reports"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), ["FEAT-001: feature is stale"])

    def test_a_change_keeps_a_done_round_and_a_new_feature_still_opens_it(self):
        self.whole()
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.feature_doc("FEAT-002")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "features")

    def test_a_feature_is_delivered_as_soon_as_its_own_tasks_are_confirmed(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        # FEAT-002 has no tasks yet; FEAT-001 does not wait for it.
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")
        self.assertEqual(chain.feature_state(self.base, "FEAT-002")["tasks"]["state"], "missing")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")

    def test_tasks_follow_the_order_of_depends_on(self):
        self.accept_feature()
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        self.accept("FEAT-002")
        self.assertEqual(
            chain.tasks_gate(self.base, "FEAT-002"),
            ["FEAT-002: waits for FEAT-001, whose tasks are not written yet"],
        )
        self.tasks()
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])

    def test_the_next_group_waits_only_for_the_features_of_the_group_before_it(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.assertEqual(groups.names(self.base), ["general", "reports"])
        self.assertEqual(chain.current_group(self.base), "general")
        held = chain.gate(self.base, "features", "reports")
        self.assertEqual(held, ["group general still has features to accept; finish them first"])
        self.accept_feature()
        # general has no tasks yet, and reports may already write its features.
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.gate(self.base, "features", "reports"), [])
        self.assertEqual(chain.current_group(self.base), "reports")
        self.accept("FEAT-003", "reports")
        self.assertEqual(chain.current_group(self.base), "general")
        with self.assertRaisesRegex(ValueError, "unknown group"):
            chain.gate(self.base, "tasks", "nowhere")

    def test_groups_keep_the_order_they_were_added_in(self):
        groups.ensure(self.base, "general")
        groups.ensure(self.base, "reports")
        self.assertEqual(groups.names(self.base), ["general", "reports"])

    def test_waves_keep_the_order_parallel_writers_must_respect(self):
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        self.feature_doc("FEAT-003", extra="depends_on: [REF:FEAT-002]\n")
        self.assertEqual(
            waves.feature_docs(self.base, "general"), {"FEAT-001": 1, "FEAT-002": 2, "FEAT-003": 3}
        )
        self.assertEqual(waves.order_problems(self.base), [])
        body = (
            "### TASK-001-1 — [backend] A\nStatus: not-started\n\n"
            "### TASK-001-2 — [backend] B\nStatus: not-started\nDepends on: TASK-001-1\n\n"
            "### TASK-001-3 — [qa] C\nStatus: not-started\n"
        )
        self.assertEqual(waves.tasks(body), {"TASK-001-1": 1, "TASK-001-2": 2, "TASK-001-3": 1})

    def test_a_dependency_on_a_later_group_or_a_cycle_is_reported(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-004", "reports")
        groups.ensure(self.base, "reports")
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-004, FEAT-009]\n")
        found = waves.order_problems(self.base)
        self.assertTrue(any("FEAT-004 in group reports, which is worked after" in f for f in found))
        self.assertTrue(any("FEAT-009, which has no folder" in f for f in found))
        self.feature_doc("FEAT-005", extra="depends_on: [FEAT-006]\n")
        self.feature_doc("FEAT-006", extra="depends_on: [FEAT-005]\n")
        self.assertTrue(any("cycle" in f for f in waves.order_problems(self.base)))

    def test_stale_tasks_cannot_be_confirmed(self):
        self.accept_feature()
        self.tasks()
        self.draft.write_text(self.draft.read_text().replace("I want a refund", "I want money"))
        with self.assertRaisesRegex(ValueError, "stale against the feature"):
            chain.confirm_tasks(self.base, "FEAT-001")

    def test_the_accept_confirms_tasks_written_for_this_draft(self):
        self.tasks()
        self.accept_feature()
        found = chain.confirm_at_accept(self.base, "FEAT-001", "both")
        self.assertEqual(found["state"], "confirmed")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")

    def test_the_accept_leaves_missing_stale_or_failing_tasks_unconfirmed(self):
        self.accept_feature()
        self.assertEqual(chain.confirm_at_accept(self.base, "FEAT-001")["state"], "missing")
        path = self.tasks()
        path.write_text(path.read_text().replace("Traces to: AC-001-2", "Traces to: AC-001-1"))
        found = chain.confirm_at_accept(self.base, "FEAT-001")
        self.assertEqual(found["state"], "check")
        self.assertIn("AC-001-2: no task covers this criterion", found["findings"])
        self.draft.write_text(self.draft.read_text().replace("I want a refund", "I want money"))
        found = chain.confirm_at_accept(self.base, "FEAT-001")
        self.assertEqual(found["state"], "stale")
        self.assertIn("chain.py confirm FEAT-001 --tasks", found["next"])
        self.assertEqual(
            chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "stale-feature"
        )

    def test_the_accept_leaves_tasks_waiting_while_the_group_is_open(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.tasks()
        found = chain.confirm_at_accept(self.base, "FEAT-001")
        self.assertEqual(found["state"], "waiting")
        self.assertIn("FEAT-002", found["next"])

    def test_a_decision_flows_down_to_every_layer_until_taken_in(self):
        self.whole()
        self.dec()
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["feature"]["pending"], ["DEC-009"])
        self.assertEqual(row["tasks"]["pending"], ["DEC-009"])
        # a pending decision never holds the BA round
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        chain.apply(self.base, "DEC-009", "FEAT-001", "feature")
        chain.confirm_tasks(self.base, "FEAT-001")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual([row[k]["pending"] for k in ("feature", "tasks")], [[], []])

    def test_unknown_confirmer_is_refused(self):
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            chain.confirm_tasks(self.base, "FEAT-001", "robot")

    def test_status_writes_do_not_make_confirmed_tasks_stale(self):
        """The status sync writes Status/Status by/Blocked because lines; they are progress.

        A feature is built only after every task reports done, so the tasks file always carries
        those lines by then. Hashing them into `confirmed_hash` would make every built feature
        report `tasks stale`.
        """
        self.whole()
        tasks_path = paths.feature_doc(self.base, "FEAT-001")
        before = chain.feature_state(self.base, "FEAT-001")["tasks"]["state"]
        self.assertEqual(before, "confirmed")

        # What a status write puts into the body.
        text = tasks_path.read_text().replace(
            "Status: not-started", "Status: done\nStatus by: tester via codex", 1
        )
        tasks_path.write_text(text)
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")

        # A real content change still reads stale, so the progress exemption is not a hole.
        tasks_path.write_text(text.replace("one pending request exists", "two exist"))
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "stale")


class TaskCheckCommandTests(WorkflowTestCase):
    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature

    def run_check(self):
        import contextlib
        import importlib.util
        import io
        import json
        from pathlib import Path

        script = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/chain.py"
        spec = importlib.util.spec_from_file_location("chain_cli_check", script)
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["check", "FEAT-001", "--cwd", str(self.base)])
        return code, json.loads(out.getvalue())

    def test_the_task_check_passes_covered_tasks_and_names_a_gap(self):
        self.accept_feature()
        path = self.tasks()
        code, result = self.run_check()
        self.assertEqual((code, result["findings"]), (0, []))
        path.write_text(path.read_text().replace("Traces to: AC-001-2", "Traces to: AC-001-1"))
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("AC-001-2: no task covers this criterion", result["findings"])
