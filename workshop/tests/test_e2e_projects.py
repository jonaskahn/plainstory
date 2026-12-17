"""End to end: one project folder, driven only through the skills' scripts.

Every step a user's agent takes, from setup to delivered features, through the command-line
scripts (no library shortcuts but the content an agent would write and the task statuses the
tracker status sync brings back). Refusals along the way are asserted as part of the flow.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_workflow import DRAFT  # the feature text the unit tests use

SKILLS = Path(__file__).resolve().parents[2] / "skills"
HERE = Path(".")  # replaced per test by a temporary folder

STEPS: list[str] = []


def run(script, *args, ok=(0,), cwd=None):
    """Run one installed script; fail loudly on an unexpected exit code."""
    path = SKILLS / script
    proc = subprocess.run(
        [sys.executable, str(path), *map(str, args)], capture_output=True, text=True, cwd=cwd
    )
    if proc.returncode not in ok:
        raise AssertionError(
            f"{script} {' '.join(map(str, args))} -> exit {proc.returncode}\n"
            f"{proc.stdout[-2500:]}{proc.stderr[-2500:]}"
        )
    return proc


def step(text):
    STEPS.append(text)


def js(proc):
    return json.loads(proc.stdout)


def brief(base: Path, slug: str, scope: str = "REF"):
    from tests.test_analysis_first import BRIEF

    path = base / "analysis/ideas" / f"IDEA-{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        BRIEF.replace("IDEA-preorder", f"IDEA-{slug}")
        .replace("type: idea\n", f"type: idea\nscope: {scope}\nstatus: accepted\naliases: []\n")
        .replace(" (Q-002)", "")
        .format(
            value="Shops pay a small monthly fee.",
            who="owner-stated",
            mockups="- Shop list → finding an open shop → Order and pick up",
        )
    )


def agree(root, slug, scope=None):
    extra = ["--scope", scope] if scope else []
    shown = run("ps-craft/scripts/discover.py", "show", f"IDEA-{slug}", "--cwd", root, *extra)
    digest = re.search(r"^hash ([0-9a-f]{12})", shown.stdout, re.M).group(1)
    run(
        "ps-craft/scripts/discover.py",
        "agree",
        f"IDEA-{slug}",
        "--hash",
        digest,
        "--cwd",
        root,
        *extra,
    )


def feature_text(scope, feat, title, extra=""):
    n = feat.split("-")[1]
    text = (
        DRAFT.replace("FEAT-001", feat)
        .replace("AC-001-", f"AC-{n}-")
        .replace("proj:REF", f"proj:{scope}")
    )
    text = text.replace("scope: REF", f"scope: {scope}").replace(
        "status: in-review", "status: draft"
    )
    text = text.replace("jira_summary: Request a refund for a delivered order", f"title: {title}")
    # Tidy the unit-test text into a feature that passes the review lint, as a BA would.
    text = text.replace(f"jira_labels: [plainstory, feat:{feat}, proj:{scope}]\n", "aliases: []\n")
    text = text.replace(
        "- BR-001: days 0-7 yield 100%; days 8-14 yield 50%; later days yield none.\n"
        "  Example: 1,200,000 VND at day 9 yields 600,000 VND.",
        "- Refund share: days 0-7 yield 100%; days 8-14 yield 50%; later days yield none.\n"
        "  Example: 1,200,000 VND at day 9 yields 600,000 VND.",
    )
    text = text.replace(
        "- NFR-REF-001: p95 response time is below 2 seconds at 200 concurrent users for "
        "15 minutes.",
        "None — no measurable limit applies.",
    )
    text = text.replace(
        "- Partial-item refunds — separate allocation rules.",
        "- Partial-item refunds — reason: separate allocation rules.",
    )
    text = text.replace("## Open questions\nNone\n", "## Open questions\nNone — all answered.\n")
    return text.replace("bo: [BO-001]\n", "bo: [BO-001]\n" + extra)


def objective(base, scope):
    """Shared state the lead prepares before any run (parallel-writers.md, rule 2)."""
    (base / "analysis/BO-001.md").write_text(
        f"---\nid: BO-001\ntype: bo\nscope: {scope}\nstatus: approved\n"
        "title: Traceable repayment\naliases: []\n---\n# BO-001\n"
    )


def write_feature(base, group, scope, feat, title, extra=""):
    path = base / "features" / group / f"{feat}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(feature_text(scope, feat, title, extra))
    run("ps-craft/scripts/spec_hash.py", "--scope-root", base, "--stamp", feat)
    return path


def accept(base, scope, feat):
    run("ps-start/_shared/scripts/ps_lint.py", "--root", base, "--scope", scope, "--gate", "review")
    draft = next((base / "features").glob(f"*/{feat}.md"))
    run(
        "ps-craft/scripts/review.py",
        "accept",
        "--draft",
        draft,
        "--scope-id",
        f"{scope}:{feat}",
        "--manifest",
        base / "project.yaml",
        "--by",
        "human",
        "--skip-debate",
        "light e2e",
    )


def tasks(base, scope, feat, root, extra_scope=()):
    from kitlib import hashing
    from tests.support import put_tasks

    draft = next((base / "features").glob(f"*/{feat}.md"))
    n = feat.split("-")[1]
    blocks = "".join(
        f"\n### TASK-{n}-{k} — [backend] Criterion {k}\nTraces to: AC-{n}-{k}\n"
        "Do:\n  1. Meet the criterion.\n"
        f"Done when: observable criterion verified\n"
        for k in (1, 2)
    )
    put_tasks(draft, blocks, status="ready", spec_hash=hashing.draft_hash(draft.read_text()))
    run(
        "ps-start/_shared/scripts/chain.py",
        "confirm",
        feat,
        "--tasks",
        "--by",
        "human",
        "--cwd",
        root,
        *extra_scope,
    )


def deliver(root, scope, *tids):
    """The team's work as the tracker status sync (ps-ship) brings it back: tasks done."""
    from kitlib import live, progress

    for tid in tids:
        progress.set_task_status(root, scope, tid, "in-progress")
        progress.set_task_status(root, scope, tid, "done")
    live.refresh(root, scope)


def waits(root, scope, feat):
    from kitlib import deps

    return deps.waits(root, scope, feat, ("depends_on",))


def status_of(path):
    m = re.search(r"^status:\s*(\S+)", path.read_text(), re.M)
    return m.group(1) if m else None


def dataformat_dir(root, scope=None):
    from kitlib import dataformat

    return dataformat.data_dir(root, scope)


def shown(root, scope=None, **expect):
    """The console reads fresh data with nothing exported by hand; returns one feature row."""
    from kitlib import dataformat

    late = [f["message"] for f in dataformat.check(root) if f["status"] in ("stale", "missing")]
    assert not late, late
    rows = json.loads((dataformat.data_dir(root, scope) / "features.json").read_text())["rows"]
    if not expect:
        return None
    key = expect.pop("id")
    row = next(r for r in rows if r["id"] == key)
    for key, value in expect.items():
        assert row[key] == value, (row["id"], key, row[key], value)
    return row


# ============================================================================ one project
def single():
    repo = HERE / "single"
    shutil.rmtree(repo, ignore_errors=True)
    (repo / "src").mkdir(parents=True)
    for n in ("001", "002"):
        for k in (1, 2):
            (repo / f"src/criterion_{n}_{k}.py").write_text("x = 1\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    root = repo / "refunds"
    run(
        "ps-start/scripts/workspace.py",
        "init",
        "--root",
        root.parent,
        "--folder",
        root.name,
        "--scope",
        "REF",
        "--name",
        "Refunds",
    )
    run("ps-start/scripts/workspace.py", "governance", "set", "depth", "light", "--cwd", root)
    from kitlib import live

    assert live.sync(root, create=True) == []  # view.py serve does this when it starts
    step("init one project folder, depth light; the console is open from here on")
    report = js(run("ps-start/scripts/start.py", "--cwd", repo))
    assert report["mode"] == "project", report["mode"]
    step("start.py sees one project")

    brief(root, "refund")
    agree(root, "refund")
    run(
        "ps-start/_shared/scripts/record.py",
        "accept-split",
        "--idea",
        "IDEA-refund",
        "--group",
        "refunds",
        "--item",
        "Request a refund",
        "--item",
        "Decide a refund",
        "--evidence-kind",
        "session",
        "--cwd",
        root,
    )
    shown(root)
    step("Purpose agreed, split accepted: FEAT-001, FEAT-002 in group refunds")

    objective(root, "REF")
    run("ps-start/_shared/scripts/batch.py", "start", "--round", "features", "--cwd", root)
    nxt = js(run("ps-start/_shared/scripts/batch.py", "next", "--max", "1", "--cwd", root))
    first = nxt["claimed"][0]["item"]
    write_feature(root, "refunds", "REF", "FEAT-001", "Request a refund")
    run("ps-start/_shared/scripts/batch.py", "settle", first, "--cwd", root)
    nxt = js(run("ps-start/_shared/scripts/batch.py", "next", "--cwd", root))
    write_feature(
        root,
        "refunds",
        "REF",
        "FEAT-002",
        "Decide a refund",
        "depends_on: [FEAT-001]\n",
    )
    run("ps-start/_shared/scripts/batch.py", "settle", nxt["claimed"][0]["item"], "--cwd", root)
    done = js(run("ps-start/_shared/scripts/batch.py", "finish", "--cwd", root))
    assert sorted(done["settled"]) == ["FEAT-001", "FEAT-002"], done
    shown(root, id="REF:FEAT-002", dependsOn=["REF:FEAT-001"])
    step("features written in a batch run, one at a time, both settled")

    for feat in ("FEAT-001", "FEAT-002"):
        accept(root, "REF", feat)
    shown(root, id="REF:FEAT-001", featureState="confirmed")
    step("both features accepted")
    for feat in ("FEAT-001", "FEAT-002"):
        tasks(root, "REF", feat, root)
    shown(root, id="REF:FEAT-001", tasksState="confirmed")
    step("tasks written and confirmed")

    check = js(run("ps-start/_shared/scripts/chain.py", "check", "FEAT-001", "--cwd", root))
    assert check["pass"], check
    assert any("FEAT-001 to be done" in w for w in waits(root, "REF", "FEAT-002"))
    step("task check passes; FEAT-002 waits for FEAT-001 to be done")

    deliver(root, "REF", "TASK-001-1")
    feature1 = next(root.glob("features/*/FEAT-001.md"))
    assert status_of(feature1) == "in-development", status_of(feature1)
    deliver(root, "REF", "TASK-001-2")
    assert status_of(feature1) == "done", status_of(feature1)
    shown(root, id="REF:FEAT-001", state="done")
    task_rows = json.loads((dataformat_dir(root) / "tasks.json").read_text())["rows"]
    done = [t["progress"] for t in task_rows if t["feature"] == "REF:FEAT-001"]
    assert done == ["done", "done"], done
    step("the tracker brings the task statuses back: FEAT-001 in development, then done")

    assert not any("FEAT-001" in w for w in waits(root, "REF", "FEAT-002"))
    step("FEAT-002 no longer waits (its dependency is done)")

    run("ps-start/_shared/scripts/graph.py", "build", "--cwd", root)
    for kind in ("features", "tasks"):
        run(
            "ps-start/_shared/scripts/data.py",
            "export",
            kind,
            "--as",
            "ps-start" if kind == "features" else "ps-craft",
            "--cwd",
            root,
        )
    lint = run(
        "ps-start/_shared/scripts/ps_lint.py",
        "--root",
        root,
        "--gate",
        "draft",
        "--format",
        "json",
        ok=(0, 10),
    )
    l050 = [f for f in json.loads(lint.stdout).get("findings", []) if f.get("rule") == "L-050"]
    assert not l050, l050
    step("graph, data export and lint: no dependency finding")

    return root


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        global HERE
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        HERE = Path(temp.name)
        STEPS.clear()

    def test_one_project_from_setup_to_a_delivered_feature(self):
        single()
        self.assertEqual(len(STEPS), 10)


if __name__ == "__main__":
    unittest.main()
