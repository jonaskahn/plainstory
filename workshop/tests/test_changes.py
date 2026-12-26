"""A change to a feature done on the tracker is a nested CR: one file, changes/CR-NNN.md, with
its tasks; published, its tasks become new items linked to the done one."""

import contextlib
import io
import json
import re
import unittest

from kitlib import (
    chain,
    changes,
    console_act,
    data_export,
    featdoc,
    frontmatter,
    hashing,
    increment,
    landing,
    lifecycle,
    miniyaml,
    paths,
    progress,
    recordops,
    review,
)
from tests import test_increment

DELTA = """# Refund shipping too

## Why

Customers asked for the shipping fee back as well.

## Delta

| Target | Action | Source |
| --- | --- | --- |
| AC-001-1 | change | "refund the shipping fee too", ticket 7 |
| new | add | "tell the customer the refund amount", ticket 7 |

## Delta criteria

### CR-001-AC-1 — Shipping is refunded with the order
Changes: AC-001-1
Given order "ORD-1001" for 1,200,000 VND with 30,000 VND shipping was delivered 5 days ago
When the customer submits a refund request
Then a request for 1,230,000 VND is stored with status "Pending approval"

### CR-001-AC-2 — The amount is shown
Changes: new
Given a refund request was stored
When the customer opens it
Then the refund amount is shown

## Must not change

- AC-001-2 — the 14-day window still applies.
"""


def _lint():
    from tests.test_lint_rules import lint

    return lint


class Nested(test_increment.Base):
    """FEAT-001 is built (touched); one nested CR is opened on it, not yet completed."""

    def ctx(self):
        return recordops.Ctx(self.root, "REF", "ps-craft")

    def open(self, title="Refund shipping too", why="customers asked"):
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", title, why, {"decided_by": "self"})
        self.assertEqual(kind, "nested")
        recordops.execute(self.ctx(), plan, "change-nested", ", ".join(plan.made))
        return plan.made[0]

    def write(self, cr, body=DELTA):
        """The author completes the CR; front matter is kept, the body replaced."""
        path = paths.cr_file(self.base, cr)
        fm = frontmatter.parse(path.read_text()).fm
        text = frontmatter.render(fm, body.replace("CR-001", cr))
        path.write_text(text)
        return path

    def accept(self, cr):
        plan = recordops.accept_change(self.ctx(), "FEAT-001", cr)
        recordops.execute(self.ctx(), plan, "accept-change", cr)
        return plan.summary

    def split(self, cr):
        """The author splits the drafted task in two, one per delta criterion."""
        first = changes.next_task_number(self.base, "FEAT-001")
        path = changes.draft_tasks(self.base, "FEAT-001", cr)
        text = path.read_text()
        head = text[: text.index("### TASK-")]
        blocks = [
            f"### TASK-001-{first + n} — Meet {cr}-AC-{n + 1}\nTraces to: {cr}-AC-{n + 1}\n"
            f"Do: as {cr}-AC-{n + 1}\n"
            for n in (0, 1)
        ]
        path.write_text(head + "\n".join(blocks))
        return path

    def deliver(self, cr):
        for tid in sorted(changes.task_blocks(self.base, "FEAT-001", cr)):
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            result = changes.set_task_status(self.base, "FEAT-001", cr, tid, "done")
        return result

    def setUp(self):
        super().setUp()
        self.build()
        self.feature_files = self.snapshot()

    def snapshot(self):
        """The feature's files, without the `changes:` link a nested CR adds to its front
        matter (outside every hash)."""
        folder = paths.feature_doc(self.base, "FEAT-001").parent
        return {
            p.name: re.sub(rb"(?m)^changes:.*\n", b"", p.read_bytes())
            for p in folder.glob("FEAT-001.*")
            if p.is_file()
        }

    def run_to_build(self, cr):
        self.write(cr)
        self.accept(cr)
        self.split(cr)
        changes.confirm_tasks(self.base, "FEAT-001", cr)


class CreationTests(Nested):
    def test_the_cr_nests_under_the_feature_with_no_new_feature(self):
        cr = self.open()
        self.assertEqual(cr, "CR-001")
        nested = self.base / "changes/CR-001.md"
        self.assertTrue(nested.is_file())
        fm = frontmatter.parse(nested.read_text()).fm
        self.assertEqual(fm["type"], "cr")
        self.assertEqual(fm["subtype"], "nested")
        self.assertEqual(fm["status"], "proposed")
        self.assertEqual(fm["affects"], ["REF:FEAT-001"])
        self.assertEqual(fm["base"], "REF:FEAT-001")
        self.assertNotIn("increment", fm)
        self.assertNotIn("increment_of", fm)
        self.assertEqual(fm["feat"], "FEAT-001")
        self.assertEqual(paths.feature_ids(self.base), ["FEAT-001"])
        self.assertEqual(paths.crs_of(self.base, "FEAT-001"), ["CR-001"])
        self.assertFalse(list((self.base / "changes").glob("CR-*--*")), "not an in-place CR")
        linked = frontmatter.parse(self.draft.read_text()).fm
        self.assertEqual(linked["changes"], ["CR-001"], "linked both ways")

    def test_the_layout_holds_delta_and_tasks_in_one_file(self):
        self.open()
        self.run_to_build("CR-001")
        names = sorted(p.name for p in (self.base / "changes").glob("CR-*"))
        self.assertEqual(names, ["CR-001.md"])
        text = paths.cr_file(self.base, "CR-001").read_text()
        self.assertTrue(featdoc.has_tasks(text))
        self.assertIn("## Must not change", featdoc.without_tasks(text))
        self.assertEqual(paths.find_cr(self.base, "CR-001")[0], "FEAT-001")

    def test_a_second_cr_takes_the_next_id(self):
        self.open()
        self.assertEqual(self.open("Another change"), "CR-002")
        self.assertEqual(paths.crs_of(self.base, "FEAT-001"), ["CR-001", "CR-002"])

    def test_the_cli_opens_it(self):
        record = _load("skills/_shared/scripts/record.py", "record_cli")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = record.main(
                [
                    "change",
                    "--of",
                    "FEAT-001",
                    "--title",
                    "Refund shipping",
                    "--cwd",
                    str(self.root),
                    "--decided-by-role",
                    "PO",
                    "--decided-by-name",
                    "Lan",
                    "--evidence-kind",
                    "url",
                    "--evidence-ref",
                    "https://example.test/decision/7",
                ]
            )
        self.assertEqual(code, 0, out.getvalue() + err.getvalue())
        self.assertTrue((self.base / "changes/CR-001.md").is_file())

    def test_the_forced_increment_command_is_gone(self):
        record = _load("skills/_shared/scripts/record.py", "record_cli2")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            record.main(["increment", "--of", "FEAT-001", "--title", "x", "--cwd", str(self.root)])
        self.assertFalse(hasattr(recordops, "increment_of"))
        self.assertNotIn("increment", [a for a in console_act.ACTIONS])


def _load(rel, name):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, test_increment.ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RefusalTests(Nested):
    def test_refusal_text_points_to_change(self):
        text = increment.refusal("FEAT-001")
        self.assertIn("record.py change --of FEAT-001", text)
        self.assertNotIn("increment", text.lower().replace("increment.py", ""))
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")

    def test_no_script_still_names_record_increment(self):
        for path in (test_increment.ROOT / "skills/_shared").rglob("*.py"):
            self.assertNotIn("record.py increment", path.read_text(), path.name)
        for path in (test_increment.ROOT / "skills/_shared").rglob("*.md"):
            self.assertNotIn("record.py increment", path.read_text(), path.name)


class FlowTests(Nested):
    def test_a_proposal_cannot_be_accepted_while_it_is_a_stub(self):
        cr = self.open()
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertFalse(found["pass"])
        with self.assertRaisesRegex(recordops.RecordError, "not ready to accept"):
            recordops.accept_change(self.ctx(), "FEAT-001", cr)

    def test_tasks_wait_for_the_accept_and_the_build_for_the_confirm(self):
        cr = self.open()
        self.write(cr)
        self.assertTrue(
            changes.check(self.base, "FEAT-001", cr)["pass"],
            changes.check(self.base, "FEAT-001", cr),
        )
        self.assertTrue(changes.tasks_gate(self.base, "FEAT-001", cr), "not accepted yet")
        with self.assertRaises(ValueError):
            changes.draft_tasks(self.base, "FEAT-001", cr)
        self.accept(cr)
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "tasks")
        self.assertEqual(changes.tasks_gate(self.base, "FEAT-001", cr), [])
        changes.draft_tasks(self.base, "FEAT-001", cr)
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "unconfirmed")
        self.assertTrue(changes.start_gate(self.base, "FEAT-001", cr), "tasks not confirmed")
        with self.assertRaises(ValueError):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-3", "in-progress")
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "confirmed")
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "build")
        self.assertEqual(changes.start_gate(self.base, "FEAT-001", cr), [])

    def test_own_hashes_go_stale_top_down(self):
        cr = self.open()
        self.run_to_build(cr)
        state = changes.state_of(self.base, "FEAT-001", cr)
        self.assertEqual(
            (state["stage"], state["accept"]["state"], state["tasks"]["state"]),
            ("build", "fresh", "confirmed"),
        )
        # Editing the CR stales its accept, and through it the tasks.
        path = paths.cr_file(self.base, cr)
        path.write_text(path.read_text().replace("tell the customer", "show the customer"))
        state = changes.state_of(self.base, "FEAT-001", cr)
        self.assertEqual(state["accept"]["state"], "stale")
        self.assertEqual(state["tasks"]["state"], "stale-cr")
        self.assertEqual(state["stage"], "accept")
        with self.assertRaises(ValueError):
            changes.confirm_tasks(self.base, "FEAT-001", cr)

    def test_a_changed_task_stales_the_confirm(self):
        cr = self.open()
        self.run_to_build(cr)
        tasks = paths.cr_file(self.base, cr)
        tasks.write_text(tasks.read_text().replace("Meet CR-001-AC-1", "Meet CR-001-AC-1 fully"))
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "stale")
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "tasks")

    def test_building_the_cr_applies_it(self):
        cr = self.open()
        self.run_to_build(cr)
        ids = sorted(changes.task_blocks(self.base, "FEAT-001", cr))
        self.assertEqual(ids, ["TASK-001-3", "TASK-001-4"])
        for tid in ids:
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            result = changes.set_task_status(self.base, "FEAT-001", cr, tid, "done")
        self.assertEqual(result["status"], "applied")
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "done")
        self.assertEqual(
            frontmatter.parse(paths.cr_file(self.base, cr).read_text()).fm["status"],
            "applied",
        )
        with self.assertRaisesRegex(ValueError, "open a new change request"):
            changes.set_task_status(self.base, "FEAT-001", cr, ids[0], "not-started")

    def test_a_task_is_done_only_after_it_started_and_its_dependencies(self):
        cr = self.open()
        self.run_to_build(cr)
        with self.assertRaisesRegex(ValueError, "mark it in-progress"):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-3", "done")
        with self.assertRaisesRegex(ValueError, "blocked needs"):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-3", "blocked")

    def test_the_cli_runs_the_chain(self):
        cr = self.open()
        self.write(cr)
        record = _load("skills/_shared/scripts/record.py", "record_cli3")
        cli = _load("skills/_shared/scripts/chain.py", "chain_cli")
        cwd = ["--cwd", str(self.root)]

        def run(module, *argv):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = module.main([*argv, *cwd])
            return code, out.getvalue()

        accept = ("accept-change", "--of", "FEAT-001", "--cr", cr, "--by", "human")
        self.assertEqual(run(record, *accept)[0], 0)
        self.assertEqual(run(cli, "check", "FEAT-001", "--cr", cr)[0], 0)
        self.assertEqual(run(cli, "draft", "FEAT-001", "--cr", cr)[0], 0)
        self.assertEqual(
            run(cli, "confirm", "FEAT-001", "--tasks", "--cr", cr, "--by", "human")[0], 0
        )
        code, text = run(cli, "changes", "FEAT-001", "--json")
        self.assertEqual(code, 0)
        item = json.loads(text)[0]
        self.assertEqual(item["stage"], "build")
        self.assertIn("deliver TASK-001-3", item["next"])


class CollisionTests(Nested):
    def test_cr_tasks_continue_after_every_task_of_the_feature(self):
        cr = self.open()
        self.assertEqual(changes.next_task_number(self.base, "FEAT-001"), 3)
        self.write(cr)
        self.accept(cr)
        self.split(cr)
        held = changes.feature_task_ids(self.base, "FEAT-001")
        self.assertEqual(held["TASK-001-1"], "FEAT-001")
        self.assertEqual(held["TASK-001-3"], cr)
        self.assertEqual(changes.next_task_number(self.base, "FEAT-001"), 5)

    def test_a_second_cr_does_not_reuse_the_first_crs_ids(self):
        first = self.open()
        self.write(first)
        self.accept(first)
        changes.draft_tasks(self.base, "FEAT-001", first)
        second = self.open("Another")
        self.write(second)
        self.accept(second)
        changes.draft_tasks(self.base, "FEAT-001", second)
        one = set(changes.task_blocks(self.base, "FEAT-001", first))
        two = set(changes.task_blocks(self.base, "FEAT-001", second))
        built = set(progress.task_blocks(self.base, "FEAT-001"))
        self.assertFalse(one & two or one & built or two & built, (one, two, built))

    def test_a_task_reusing_a_built_id_is_refused(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        tasks = changes.draft_tasks(self.base, "FEAT-001", cr)
        tasks.write_text(tasks.read_text().replace("TASK-001-3", "TASK-001-2"))
        problems = changes.check_tasks(self.base, "FEAT-001", cr)
        self.assertTrue(
            any("TASK-001-2" in p and "already a task" in p for p in problems), problems
        )
        with self.assertRaises(ValueError):
            changes.confirm_tasks(self.base, "FEAT-001", cr)

    def test_delta_criteria_are_named_for_the_cr_not_the_feature(self):
        cr = self.open()
        self.write(cr)
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertEqual(found["criteria"], ["CR-001-AC-1", "CR-001-AC-2"])
        self.assertNotIn("AC-001-3", json.dumps(found))
        feature_doc = frontmatter.parse(self.draft.read_text()).body
        self.assertNotIn("CR-001-AC", feature_doc)


class ImmutabilityTests(Nested):
    def test_a_done_feature_takes_its_new_text_only_when_the_change_is_delivered(self):
        cr = self.open()
        self.run_to_build(cr)
        self.assertEqual(self.snapshot(), self.feature_files, "accepted, confirmed: untouched")
        self.deliver(cr)
        acs = changes.feature_criteria(self.base, "FEAT-001")
        self.assertEqual(list(acs), ["AC-001-1", "AC-001-2", "AC-001-3"])
        self.assertIn("1,230,000 VND is stored", acs["AC-001-1"].text)
        self.assertEqual(acs["AC-001-3"].title, "The amount is shown")
        text = self.draft.read_text()
        self.assertNotIn("CR-001-AC", text)
        fm = frontmatter.parse(text).fm
        self.assertFalse(review.stale(text, fm["signoffs"]), "still accepted, sign-off or not")
        self.assertEqual(fm["tasks_hash"], hashing.draft_hash(text))
        progress.sync(self.root, "REF", "FEAT-001")
        self.assertEqual(progress.status_of(self.draft), "done", "the CR proved the new criterion")
        lint = LintTests.run_lint(self)
        self.assertFalse([f for f in lint if f["rule"] in ("L-042", "L-045", "L-085", "L-086")])
        self.assertTrue(increment.is_done(self.base, "FEAT-001"))

    def test_the_scripts_that_edit_a_built_feature_still_refuse(self):
        cr = self.open()
        self.run_to_build(cr)
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")
        with self.assertRaisesRegex(ValueError, "is built"):
            chain.confirm_tasks(self.base, "FEAT-001")
        with self.assertRaisesRegex(ValueError, "is built"):
            self.move("TASK-001-1", "in-progress")
        self.assertEqual(self.snapshot(), self.feature_files)

    def test_a_cr_task_is_never_a_task_of_the_feature(self):
        cr = self.open()
        self.run_to_build(cr)
        own = set(progress.task_blocks(self.base, "FEAT-001"))
        self.assertEqual(own, {"TASK-001-1", "TASK-001-2"})
        with self.assertRaises(ValueError):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-1", "not-started")

    def test_a_feature_edit_after_the_cr_opened_is_caught(self):
        cr = self.open()
        self.write(cr)
        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertTrue(any("feature changed" in f for f in found["findings"]), found["findings"])


class GroupRoundTests(Nested):
    def test_a_cr_never_enters_a_group_round(self):
        before = json.dumps(chain.status(self.base), sort_keys=True)
        cr = self.open()
        self.run_to_build(cr)
        for tid in sorted(changes.task_blocks(self.base, "FEAT-001", cr)):
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "done")
        after = json.dumps(chain.status(self.base), sort_keys=True)
        self.assertEqual(before, after)
        group = chain.status(self.base)["groups"][0]
        self.assertEqual(list(group["features"]), ["FEAT-001"])
        self.assertNotIn("CR-001", before)

    def test_no_group_enumeration_sees_cr_tasks_as_features(self):
        cr = self.open()
        self.run_to_build(cr)
        self.assertEqual(paths.feature_ids(self.base), ["FEAT-001"])
        self.assertEqual(sorted(featdoc.tasks_ids(self.base)), ["FEAT-001"])


class Several(Nested):
    """One change request changes several features: FEAT-001 is done, FEAT-002 is accepted and not
    done, FEAT-003 is a draft."""

    def setUp(self):
        super().setUp()
        self.sign_off("optional")
        self.twin("FEAT-002", "ready-to-publish")
        self.twin("FEAT-003", "draft")

    def sign_off(self, mode):
        manifest = self.base / "project.yaml"
        loaded = miniyaml.loads(manifest.read_text())
        loaded["governance"]["signoff"] = mode
        manifest.write_text(miniyaml.dumps(loaded))

    def twin(self, feat, status):
        """A feature like FEAT-001 under another ID, before any of its tasks started."""
        number = feat.split("-")[1]
        fm, body = frontmatter.split(self.draft.read_text())
        body = body.replace("-001-", f"-{number}-").replace("BR-001", f"BR-{number}")
        body = re.sub(r"\n(Status|Status by): .*", "", body)
        fm = {**fm, "id": feat, "status": status, "signoffs": []}
        digest = hashing.draft_hash(frontmatter.render(fm, body))
        if status != "draft":
            seen = f"sha256:{hashing.short(digest)} | https://example.test/{number}"
            fm["signoffs"] = [f"712020:aa11 | comment | {seen} | 2026-01-01"]
        fm["tasks_hash"] = digest
        path = self.base / f"features/general/{feat}.md"
        path.write_text(frontmatter.render(fm, body))
        return path

    def body(self, feat):
        return landing.feature_body(self.base, feat)

    def fm(self, feat):
        return frontmatter.parse(paths.feature_doc(self.base, feat).read_text()).fm

    def rename(self, *feats):
        plan, kind = recordops.change_of(
            self.ctx(),
            list(feats),
            "Call it Waiting for finance",
            "Customers read the old words as a fault.",
            {"decided_by": "self"},
            words=("Pending approval", "Waiting for finance"),
        )
        self.assertEqual(kind, "nested")
        recordops.execute(self.ctx(), plan, "change-nested", ", ".join(plan.made))
        return plan.made[0]

    def confirm(self, cr):
        changes.confirm_tasks(self.base, "FEAT-001", cr)

    def publish(self, feat, key):
        from kitlib import rtm

        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            f"REF:{feat}",
            {
                "Tracker key": key,
                "State": "published",
                "Last published draft hash": hashing.draft_hash(
                    paths.feature_doc(self.base, feat).read_text()
                ),
            },
            "ps-ship",
        )


class SeveralFeaturesTests(Several):
    def test_words_find_their_features_and_make_one_complete_request(self):
        cr = self.rename()
        path = paths.cr_file(self.base, cr)
        fm = frontmatter.parse(path.read_text()).fm
        self.assertEqual(fm["feat"], "FEAT-001")
        self.assertEqual(fm["affects"], ["REF:FEAT-001", "REF:FEAT-002", "REF:FEAT-003"])
        self.assertIn('| FEAT-002 | AC-002-1 | reword | "Pending approval" |', path.read_text())
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertEqual(found["findings"], [])
        self.assertEqual((found["size"]["form"], found["size"]["features"]), ("small", 3))
        self.assertEqual(found["keep"], ["AC-001-2", "AC-002-2", "AC-003-2"])
        self.assertLess(len(path.read_text().split()), 160, "a small change is a short request")
        for feat in ("FEAT-001", "FEAT-002", "FEAT-003"):
            self.assertEqual(self.fm(feat)["changes"], [cr], "linked both ways")
            self.assertEqual([s["id"] for s in changes.states(self.base, feat)], [cr])
            self.assertEqual(changes.locate(self.base, cr, feat)[0], "FEAT-001")

    def test_one_accept_reaches_every_feature_each_in_its_time(self):
        cr = self.rename()
        self.accept(cr)
        for feat in ("FEAT-002", "FEAT-003"):
            self.assertIn("Waiting for finance", self.body(feat), "not done: new text now")
            self.assertNotIn("Pending approval", self.body(feat))
        self.assertIn("Pending approval", self.body("FEAT-001"), "done: once it is delivered")
        waiting = paths.feature_doc(self.base, "FEAT-002").read_text()
        self.assertEqual(lifecycle.approval_state(self.base, "FEAT-002", waiting), "fresh")
        self.assertFalse(self.fm("FEAT-003")["signoffs"], "a draft stays a draft")
        path = changes.draft_tasks(self.base, "FEAT-001", cr)
        tasks = featdoc.tasks_body(path.read_text())
        self.assertEqual(tasks.count("### TASK-"), 1, "one task for one change")
        self.assertIn("Traces to: CR-001\n", tasks)
        self.assertEqual(LintTests.run_lint(self, "L-086"), [], "half carried, still sound")
        self.confirm(cr)
        self.assertEqual(self.deliver(cr)["status"], "applied")
        self.assertNotIn("Pending approval", self.body("FEAT-001"))
        self.assertEqual(self.fm("FEAT-001")["status"], "done")

    def test_a_published_feature_that_is_not_done_waits_for_its_next_publish(self):
        path = self.twin("FEAT-002", "published")
        self.publish("FEAT-002", "SHOP-2")
        said = " ".join(self.accept(self.rename("FEAT-001", "FEAT-002")))
        self.assertIn("publish FEAT-002 again", said)
        self.assertEqual(frontmatter.parse(path.read_text()).fm["status"], "ready-to-publish")
        rows = data_export.export_features(self.root, "REF")["rows"]
        flags = {r["id"]: r["trackerUpdate"] for r in rows}
        self.assertTrue(flags["REF:FEAT-002"])

    def test_a_delivered_change_leaves_the_done_item_as_it_was(self):
        self.publish("FEAT-001", "SHOP-1")
        cr = self.rename("FEAT-001")
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        self.confirm(cr)
        self.deliver(cr)
        rows = data_export.export_features(self.root, "REF")["rows"]
        flags = {r["id"]: r["trackerUpdate"] for r in rows}
        self.assertFalse(flags["REF:FEAT-001"], "its change went out as an item of its own")

    def test_a_change_of_features_that_are_not_done_is_applied_on_accept(self):
        cr = self.rename("FEAT-002", "FEAT-003")
        plan = recordops.accept_change(self.ctx(), "FEAT-002", cr)
        recordops.execute(self.ctx(), plan, "accept-change", cr)
        state = changes.state_of(self.base, "FEAT-002", cr)
        self.assertEqual((state["status"], state["stage"]), ("applied", "done"))
        self.assertIn("Waiting for finance", self.body("FEAT-003"))
        self.assertEqual(changes.sync(self.base, "FEAT-002", cr)["status"], "applied")

    def test_drafts_alone_need_no_request(self):
        with self.assertRaisesRegex(recordops.RecordError, "edit its feature directly"):
            self.rename("FEAT-003")

    def test_where_a_formal_sign_off_is_required_a_new_text_asks_for_it_again(self):
        from kitlib import identity

        cr = self.rename("FEAT-001", "FEAT-002")
        self.sign_off("required")
        asked, identity.require_confirmed = identity.require_confirmed, lambda *a, **k: None
        self.addCleanup(setattr, identity, "require_confirmed", asked)
        said = " ".join(self.accept(cr))
        self.assertIn("sign it off again", said)
        self.assertEqual(
            lifecycle.approval_state(
                self.base, "FEAT-002", paths.feature_doc(self.base, "FEAT-002").read_text()
            ),
            "stale",
        )
        changes.draft_tasks(self.base, "FEAT-001", cr)
        self.confirm(cr)
        self.deliver(cr)
        text = self.draft.read_text()
        self.assertEqual(lifecycle.approval_state(self.base, "FEAT-001", text), "fresh")

    def test_the_home_is_the_feature_that_is_done(self):
        cr = self.rename("FEAT-003", "FEAT-001")
        self.assertEqual(paths.find_cr(self.base, cr)[0], "FEAT-001")
        notes = changes.check(self.base, "FEAT-001", cr)["notes"]
        self.assertIn("FEAT-002 also says", " ".join(notes))

    def test_a_request_adds_changes_and_withdraws_across_features(self):
        cr = self.rename("FEAT-001", "FEAT-002")
        path = paths.cr_file(self.base, cr)
        fm = frontmatter.parse(path.read_text()).fm
        body = (
            "# Audit rules\n\n## Why\n\nAudit asked.\n\n## Delta\n\n"
            "| Feature | Target | Action | Was | Now | Source |\n|---|---|---|---|---|---|\n"
            '| FEAT-001 | BR-001 | reword | "50%" | "60%" | |\n'
            "| FEAT-001 | AC-001-2 | remove | | | audit 3 |\n"
            "| FEAT-001 | new | add | | | audit 4 |\n"
            "| FEAT-002 | AC-002-1 | change | | | audit 5 |\n\n## Delta criteria\n\n"
            f"### {cr}-AC-1 — Logged\nChanges: new\nGiven a refund\nWhen it is stored\n"
            f"Then a log line is kept\n\n### {cr}-AC-2 — Stored once\nChanges: AC-002-1\n"
            "Given a refund\nWhen it is sent twice\nThen one is stored\n"
        )
        path.write_text(frontmatter.render(fm, body))
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertEqual(found["findings"], [])
        self.assertEqual(found["size"]["form"], "medium")
        said = " ".join(self.accept(cr))
        self.assertIn("update its tasks", said)
        self.assertIn("then one is stored", self.body("FEAT-002").lower())
        self.assertEqual(changes.check(self.base, "FEAT-001", cr)["findings"], [])
        meets = changes.to_build(self.base, "FEAT-001", cr)
        self.assertEqual(set(meets), {"BR-001", "AC-001-2", f"{cr}-AC-1"})
        changes.draft_tasks(self.base, "FEAT-001", cr)
        self.confirm(cr)
        self.deliver(cr)
        text = self.body("FEAT-001")
        self.assertIn("days 8-14 yield 60%", text)
        self.assertIn(f"~~AC-001-2~~ withdrawn, {cr}", text)
        self.assertIn("### AC-001-3 — Logged", text)
        self.assertEqual(set(changes.to_build(self.base, "FEAT-001", cr)), set(meets))

    def test_a_request_of_the_earlier_shape_still_lands(self):
        """One feature, no Feature column, a Must not change list and one task per criterion."""
        cr = self.open()
        self.write(
            cr,
            DELTA.replace(
                "| new | add |", "| AC-001-2 | remove | dropped, ticket 7 |\n| new | add |"
            ).partition("## Must not change")[0],
        )
        self.accept(cr)
        self.split(cr)
        self.confirm(cr)
        self.assertEqual(self.deliver(cr)["status"], "applied")
        self.assertIn("~~AC-001-2~~", self.body("FEAT-001"))

    def test_what_cannot_be_applied_is_refused_before_the_accept(self):
        cr = self.rename("FEAT-001", "FEAT-002")
        path = paths.cr_file(self.base, cr)
        good = path.read_text()

        def findings(old, new):
            path.write_text(good.replace(old, new))
            return " ".join(changes.check(self.base, "FEAT-001", cr)["findings"])

        self.assertIn("does not say", findings('"Pending approval"', '"Never written"'))
        self.assertIn("Was and under Now", findings('"Waiting for finance"', ""))
        self.assertIn("BR-009: does not say", findings("AC-002-1 |", "BR-009 |"))
        self.assertIn("FEAT-009 is not in affects", findings("AC-002-1 |", "AC-009-1 |"))
        self.assertIn(
            "names nothing of FEAT-002", findings("| FEAT-002 | AC-002-1", "| - | AC-001-1")
        )

    def test_another_open_request_stands_unless_it_touches_the_same_text(self):
        first = self.rename("FEAT-001", "FEAT-002")
        same = self.open("Same criterion")
        self.accept(first)
        changes.draft_tasks(self.base, "FEAT-001", first)
        self.confirm(first)
        self.deliver(first)
        said = " ".join(changes.check(self.base, "FEAT-001", same)["findings"])
        self.assertIn("feature changed since CR-002", said)
        changes.rebase(self.base, "FEAT-001", same)
        said = " ".join(changes.check(self.base, "FEAT-001", same)["findings"])
        self.assertNotIn("feature changed", said)

    def test_the_console_shows_one_request_with_every_feature(self):
        cr = self.rename()
        data = data_export.export_features(self.root, "REF")
        self.assertEqual([c["id"] for c in data["changes"]], [f"REF:{cr}"], "one row")
        self.assertEqual(
            data["changes"][0]["features"], ["REF:FEAT-001", "REF:FEAT-002", "REF:FEAT-003"]
        )
        self.assertEqual(
            [c["id"] for c in console_act.options(self.root, "REF:FEAT-002")["changes"]], [cr]
        )


class SeveralOnTheTrackerTests(Several):
    """The same request through the tracker: links, the status sync, and what can go wrong."""

    def setUp(self):
        super().setUp()
        from kitlib import workspace

        self.twin("FEAT-002", "done")
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        self.publish("FEAT-001", "acme/shop#11")
        self.publish("FEAT-002", "acme/shop#12")
        self.publish("FEAT-003", "acme/shop#13")
        self.cr = self.rename()
        self.accept(self.cr)
        changes.draft_tasks(self.base, "FEAT-001", self.cr)
        self.confirm(self.cr)

    def sync(self, *pairs):
        status_sync = _load("skills/ps-ship/scripts/status_sync.py", "status_sync_cr")
        manifest = miniyaml.loads((self.base / "project.yaml").read_text())
        remote = {f"acme/shop#{n}": word for n, word in pairs}
        for n in (11, 12):
            remote.setdefault(f"acme/shop#{n}", "closed")
        remote.setdefault("acme/shop#13", "open")
        plan = status_sync.plan(self.base, "REF", manifest, [], remote)
        self.assertEqual((plan["blocked"], plan.get("ask")), ([], None))
        return status_sync.write(self.root, "REF", self.base, plan)

    def send(self):
        from kitlib import publish, tracker, workspace
        from tests import test_tracker

        plan = publish.confirmed_change(self.base, "REF", self.cr)
        runner = test_tracker.FakeRunner("gh")
        ctx = publish.context(self.root, "FEAT-001")
        found = tracker.of(workspace.load(self.base / "project.yaml"))
        keys = test_tracker.tracker_apply.apply(ctx, plan, found, runner)
        publish.record_levels(self.base, plan, keys, plan["draft_hash"])
        return plan, runner, int(next(iter(keys.values())).split("#")[1])

    def test_the_new_item_links_every_done_item_and_only_those(self):
        plan, runner, _ = self.send()
        row = plan["rows"][0]
        self.assertEqual(row["changes"], ["acme/shop#11", "acme/shop#12"])
        made = next(c for c in runner.calls if c[0] == "POST" and c[1].endswith("/issues"))
        self.assertIn("Changes #11, #12 (CR-001 of FEAT-001, FEAT-002)", made[2]["body"])
        self.assertIn("Waiting for finance", made[2]["body"], "the team reads what changes")
        self.assertIn("FEAT-003: not done yet, so its own item carries", made[2]["body"])
        told = [c[1].split("/")[-2] for c in runner.calls if c[1].endswith("/comments")]
        self.assertEqual(sorted(told), ["11", "12"])

    def test_the_status_sync_delivers_the_text(self):
        _, _, number = self.send()
        self.assertIn("Pending approval", self.body("FEAT-001"))
        said = " ".join(self.sync((number, "closed")))
        self.assertIn("CR-001: approved → applied; FEAT-001, FEAT-002 now read as it says", said)
        for feat in ("FEAT-001", "FEAT-002"):
            self.assertIn("Waiting for finance", self.body(feat))
            self.assertEqual(self.fm(feat)["status"], "done")
        self.assertEqual(self.sync((number, "closed")), [], "a second sync changes nothing")

    def test_a_reopened_task_opens_the_request_again_and_the_text_stays(self):
        _, _, number = self.send()
        self.sync((number, "closed"))
        self.assertIn("CR-001: applied → approved", " ".join(self.sync((number, "open"))))
        self.assertIn("Waiting for finance", self.body("FEAT-001"))
        self.assertEqual(changes.check(self.base, "FEAT-001", self.cr)["findings"], [])
        self.assertIn("CR-001: approved → applied", " ".join(self.sync((number, "closed"))))

    def test_a_feature_edited_by_hand_holds_the_text_back(self):
        _, _, number = self.send()
        original = self.draft.read_text()
        self.draft.write_text(original.replace("5 days ago", "6 days ago"))
        said = " ".join(self.sync((number, "closed")))
        self.assertIn("CR-001: delivered, but its text is not in the features yet", said)
        self.assertIn("Pending approval", self.body("FEAT-002"), "all of it or nothing")
        state = changes.state_of(self.base, "FEAT-001", self.cr)
        self.assertIn("feature changed", " ".join(state["blockers"]))
        self.draft.write_text(original)
        self.assertIn("applied", " ".join(self.sync((number, "closed"))))

    def test_an_edit_after_the_accept_does_not_reach_a_feature_that_has_the_text(self):
        path = paths.cr_file(self.base, self.cr)
        path.write_text(path.read_text().replace("Waiting for finance", "With finance"))
        notes = " ".join(changes.check(self.base, "FEAT-001", self.cr)["notes"])
        self.assertIn("FEAT-003 already took the text accepted before", notes)


class LintTests(Nested):
    def run_lint(self, rule=""):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            _lint().main(["--root", str(self.root), "--gate", "review", "--format", "json"])
        return [f for f in json.loads(out.getvalue())["findings"] if rule in f["rule"]]

    def l086(self):
        return [f for f in self.run_lint() if f["rule"] == "L-086"]

    def test_a_proposal_being_written_is_not_held_to_the_guard(self):
        self.open()
        self.assertEqual(self.l086(), [])

    def test_an_accepted_cr_that_passes_is_clean(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        self.assertEqual(self.l086(), [])

    def test_the_must_not_change_list_is_checked_when_it_is_written(self):
        cr = self.open()
        self.write(cr)
        findings = changes.check(self.base, "FEAT-001", cr)
        self.assertTrue(findings["pass"])
        self.assertEqual(findings["keep"], ["AC-001-2"])
        path = paths.cr_file(self.base, cr)
        original = path.read_text()
        path.write_text(original.partition("## Must not change")[0])
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertTrue(found["pass"], "unwritten, it is every criterion the Delta leaves alone")
        self.assertEqual(found["keep"], ["AC-001-2"])
        path.write_text(
            original.replace("- AC-001-2 — the 14-day window still applies.", "- nothing")
        )
        self.assertTrue(
            any(
                "Must not change" in f for f in changes.check(self.base, "FEAT-001", cr)["findings"]
            )
        )
        path.write_text(original.replace("AC-001-2 — the", "AC-001-9 — the"))
        self.assertTrue(
            any("AC-001-9" in f for f in changes.check(self.base, "FEAT-001", cr)["findings"])
        )
        path.write_text(original.replace("AC-001-2 — the", "AC-001-1 — the"))
        self.assertTrue(
            any(
                "changed or removed" in f
                for f in changes.check(self.base, "FEAT-001", cr)["findings"]
            )
        )

    def test_an_accepted_cr_edited_into_a_broken_guard_is_flagged(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        path = paths.cr_file(self.base, cr)
        path.write_text(path.read_text().replace("AC-001-2 — the", "AC-001-1 — the"))
        messages = " ".join(f.get("message") or f.get("detail") or str(f) for f in self.l086())
        self.assertIn("AC-001-1", messages)
        self.assertIn("accept it again", messages)


class ExportTests(Nested):
    def test_the_feature_export_carries_its_change_requests(self):
        cr = self.open()
        self.run_to_build(cr)
        data = data_export.export_features(self.root, "REF")
        row = next(r for r in data["rows"] if r["id"] == "REF:FEAT-001")
        self.assertEqual(
            [c["id"] for c in data["changes"] if c["feature"] == row["id"]], ["REF:CR-001"]
        )
        self.assertEqual([r["id"] for r in data["rows"]], ["REF:FEAT-001"], "no CR feature row")
        item = data["changes"][0]
        self.assertEqual(item["id"], "REF:CR-001")
        self.assertEqual(item["feature"], "REF:FEAT-001")
        self.assertEqual(item["stage"], "build")
        self.assertEqual(item["acceptState"], "fresh")
        self.assertEqual(item["tasksState"], "confirmed")
        self.assertEqual(item["criteria"], ["CR-001-AC-1", "CR-001-AC-2"])
        self.assertEqual(item["changes"], ["REF:CR-001-AC-1", "REF:CR-001-AC-2"])
        self.assertEqual(item["features"], ["REF:FEAT-001"])
        self.assertEqual(item["mustNotChange"], ["AC-001-2"])
        self.assertEqual(item["tasks"], ["REF:TASK-001-3", "REF:TASK-001-4"])
        self.assertEqual((item["taskCount"], item["doneTasks"]), (2, 0))
        self.assertEqual(item["path"], "changes/CR-001.md")

    def test_cr_tasks_are_rows_of_the_same_feature(self):
        cr = self.open()
        self.run_to_build(cr)
        rows = data_export.export_tasks(self.root, "REF")["rows"]
        mine = [r for r in rows if r["change"]]
        self.assertEqual([r["id"] for r in mine], ["REF:TASK-001-3", "REF:TASK-001-4"])
        self.assertTrue(all(r["feature"] == "REF:FEAT-001" for r in mine))
        self.assertTrue(all(r["change"] == "REF:CR-001" for r in mine))
        own = [r for r in rows if not r["change"]]
        self.assertEqual([r["id"] for r in own], ["REF:TASK-001-1", "REF:TASK-001-2"])


class ConsoleTests(Nested):
    def test_options_list_the_nested_crs_and_offer_change(self):
        cr = self.open()
        offered = console_act.options(self.root, "REF:FEAT-001")
        self.assertEqual([a["action"] for a in offered["actions"]], ["change"])
        self.assertEqual([c["id"] for c in offered["changes"]], [cr])
        self.assertNotIn("increment", [a for a in console_act.ACTIONS])

    def test_the_cr_page_offers_accept_then_confirm(self):
        cr = self.open()
        self.write(cr)
        offered = console_act.options(self.root, f"REF:{cr}")
        by = {a["action"]: a for a in offered["actions"]}
        self.assertTrue(by["cr-accept"]["enabled"], by["cr-accept"])
        self.assertFalse(by["cr-tasks-confirm"]["enabled"])
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        offered = console_act.options(self.root, f"REF:{cr}")
        by = {a["action"]: a for a in offered["actions"]}
        self.assertFalse(by["cr-accept"]["enabled"])
        self.assertTrue(by["cr-tasks-confirm"]["enabled"], by["cr-tasks-confirm"])


class AnswerRoutingTests(Nested):
    def test_a_wording_answer_on_a_touched_feature_opens_a_nested_cr(self):
        self.assertTrue(recordops._needs_change_request(self.ctx(), "FEAT-001"))
        plan = recordops.new_plan(self.ctx())
        made = recordops._answer_change(
            self.ctx(),
            "FEAT-001",
            "5 days ago",
            "6 days ago",
            {"decided_by": "self"},
            "DEC-001",
            plan,
            {"title": "Window"},
        )
        self.assertEqual(made, "CR-001")
        path = plan.creates[paths.cr_file(self.base, "CR-001")]
        self.assertIn("## Proposed wording", path)
        self.assertIn("decision: DEC-001", path)


class PublishLinkTests(Nested):
    """A CR's tasks become NEW tracker items linked to the done item, which is never edited."""

    def published(self, kind, settings, key):
        from kitlib import rtm, workspace

        workspace.set_tracker(self.root, "REF", kind, settings)
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": key, "State": "published"},
            "ps-ship",
        )
        cr = self.open()
        self.run_to_build(cr)
        return cr

    def test_github_tasks_say_changes_and_the_done_issue_gets_one_comment(self):
        from kitlib import publish, tracker, workspace
        from tests import test_tracker

        cr = self.published("github", {"repo": "acme/shop"}, "acme/shop#42")
        plan = publish.confirmed_change(self.base, "REF", cr)
        self.assertEqual(plan["scope_id"], "REF:CR-001")
        self.assertTrue(all(r["action"] == "create" and not r["parent"] for r in plan["rows"]))
        self.assertTrue(all(r["changes"] == ["acme/shop#42"] for r in plan["rows"]))
        self.assertIn("changes the done item", publish.render_levels(plan))
        self.assertTrue(publish.confirmed(f"PUBLISH REF:CR-001 {plan['short_hash']}", plan))
        runner = test_tracker.FakeRunner("gh")
        ctx = publish.context(self.root, "FEAT-001")
        manifest = workspace.load(self.base / "project.yaml")
        keys = test_tracker.tracker_apply.apply(ctx, plan, tracker.of(manifest), runner)
        made = [c for c in runner.calls if c[0] == "POST" and c[1].endswith("/issues")]
        self.assertEqual(len(made), len(plan["rows"]))
        self.assertTrue(all("Changes #42 (CR-001 of FEAT-001)" in c[2]["body"] for c in made))
        self.assertTrue(all("cr:CR-001" in c[2]["labels"] for c in made))
        self.assertTrue(all("1,230,000 VND is stored" in c[2]["body"] for c in made), "readable")
        comments = [c for c in runner.calls if c[1].endswith("/issues/42/comments")]
        self.assertEqual(len(comments), len(plan["rows"]))
        self.assertFalse([c for c in runner.calls if c[0] == "PATCH" and c[1].endswith("/42")])
        publish.record_levels(self.base, plan, keys, plan["draft_hash"])
        again = publish.change_plan(self.base, "REF", cr, manifest)
        self.assertTrue(all(r["action"] == "update" for r in again["rows"]))

    def test_jira_tasks_are_created_and_linked_relates_to_the_done_story(self):
        from kitlib import jira_mock, jira_rest, publish, workspace

        cr = self.published(
            "jira", {"site": "https://x.atlassian.net", "project_key": "SHOP"}, "SHOP-1"
        )
        with jira_mock.MockJira() as mock:
            mock.seed("SHOP-1", {"summary": "Refund", "status": {"name": "Done"}})
            port = jira_rest.JiraREST(mock.url, "a@b.test", "t", allow_http=True)
            plan = publish.confirmed_change(self.base, "REF", cr)
            keys = publish.apply_change_jira(
                self.base, plan, port, self.base / ".metadata/write-log.md"
            )
            self.assertEqual(sorted(keys.values()), ["SHOP-2", "SHOP-3"][: len(keys)])
            for new in keys.values():
                self.assertEqual(mock.issues[new]["fields"]["issuetype"], {"name": "Task"})
                self.assertIn("cr:CR-001", mock.issues[new]["fields"]["labels"])
            self.assertEqual(
                [(link["type"]["name"], link["outwardIssue"]["key"]) for link in mock.links],
                [("Relates", "SHOP-1")] * len(keys),
            )
            self.assertEqual(
                sorted(link["inwardIssue"]["key"] for link in mock.links), sorted(keys.values())
            )
            edits = [r for r in mock.requests if r["method"] == "PUT" and "SHOP-1" in r["path"]]
            self.assertEqual(edits, [], "the done story is never edited")
        self.assertEqual(workspace.load(self.base / "project.yaml")["tracker"]["kind"], "jira")

    def test_a_cr_diagram_goes_to_each_new_jira_task_as_an_attached_png(self):
        from kitlib import jira_mock, jira_rest, publish, raster, rtm, workspace

        workspace.set_tracker(
            self.root, "REF", "jira", {"site": "https://x.atlassian.net", "project_key": "SHOP"}
        )
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "SHOP-1", "State": "published"},
            "ps-ship",
        )
        svg = self.base / "diagrams/CR-001.flow.svg"
        svg.parent.mkdir(exist_ok=True)
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>\n')
        cr = self.open()
        self.write(cr, DELTA + "\n![Shipping refund](../diagrams/CR-001.flow.svg)\n")
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        self.assertEqual(
            publish.diagrams_to_publish(self.base, "REF:FEAT-001", None, cr),
            ["diagrams/CR-001.flow.svg"],
        )
        (self.base / "diagrams/CR-001.flow.png").write_bytes(raster.PNG_MAGIC + b"x")
        raster.remember(self.base, "diagrams/CR-001.flow.svg", "test")
        plan = publish.confirmed_change(self.base, "REF", cr)
        self.assertTrue(all(r["attachments"] == ["diagrams/CR-001.flow.png"] for r in plan["rows"]))
        with jira_mock.MockJira() as mock:
            mock.seed("SHOP-1", {"summary": "Refund", "status": {"name": "Done"}})
            port = jira_rest.JiraREST(mock.url, "a@b.test", "t", allow_http=True)
            report: dict = {}
            keys = publish.apply_change_jira(
                self.base, plan, port, self.base / ".metadata/write-log.md", report
            )
            self.assertEqual(sorted(a["key"] for a in mock.attachments), sorted(keys.values()))
            self.assertTrue(all(a["filename"] == "CR-001.flow.png" for a in mock.attachments))
            self.assertEqual(len(report["attached"]), len(keys))
            for new in keys.values():
                self.assertIn("see attached CR-001.flow.png", str(mock.issues[new]["fields"]))

    def test_a_cr_is_not_published_before_its_tasks_are_confirmed(self):
        from kitlib import publish

        self.published("github", {"repo": "acme/shop"}, "acme/shop#42")
        cr = self.open("Another change")
        with self.assertRaisesRegex(publish.PublishError, "not accepted"):
            publish.confirmed_change(self.base, "REF", cr)


if __name__ == "__main__":
    unittest.main()
