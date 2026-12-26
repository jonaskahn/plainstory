"""One small project made with the core edition the way a chat makes it: by its own commands, from
a copy of the skill folder alone. The tests and the sample project share it."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "core/plainstory"
OWNER = "Lan Pham"
IDEA = "IDEA-refunds-without-a-call"

MEETING = """# Meeting on refunds

Customers can ask for a refund up to 14 days after delivery.
Up to day 7 they get the full amount, from day 8 to day 14 half of it.
Finance decides each request within 2 working days.
"""
BRIEF = {
    "Purpose card": """Customers ask for a refund online and finance decides, so shops get no calls.

- Direction: build — reason: the shop system has no refund step.
- Appetite: light; first release in one month.
- Value: about three hours of calls saved per shop and week.""",
    "People": "- Customer: wants the money back without calling.\n- Finance: decides each request.",
    "Today": "Customers call the shop; staff write a note for finance.",
    "Problem": "Shops lose about three hours a week on refund calls.",
    "Intent": """- When an order disappoints me, I want my money back online, so I need no call.

If this works, a customer can ask in one minute instead of calling the shop.""",
    "Riskiest assumptions": "- Finance answers within 2 working days: {policy}.",
    "Out of scope": "- Refund of a single item — reason: finance has no rule for it yet.",
    "Proposed slices": """| Slice | Actor | Outcome | Ships alone | Depends on | Milestone |
|---|---|---|---|---|---|
| Request a refund | Customer | asks without a call | yes | none | m1 |
| Decide a refund | Finance | answers each request | yes | Request a refund | m1 |""",
}
REQUEST = """## Goal

As a customer, I want to ask for a refund on the order page, so that I need no call. BO-001.

## Check before you accept

- The page names the last day for a request. It changes one sentence on the order page.

## Acceptance criteria

### BR-001 Window and amount

- **Given** an order of 1,200,000 VND delivered on 1 November
- **When** its customer asks for a refund

| ID | When | Then |
|---|---|---|
| AC-001-1 | on 8 November (day 7) | recorded as "Pending approval" for 1,200,000 VND |
| AC-001-2 | on 9 November (day 8) | recorded as "Pending approval" for 600,000 VND |
| AC-001-3 | on 16 November (day 15) | nothing recorded; the page says "The refund time is over" |

## Business rules

- BR-001: days 0 to 7 after delivery give 100% of the paid amount, days 8 to 14 give 50% ({window}).

## UI/UX

- States: default shows the last day; empty without an order; loading; error keeps the reason.

## Out of scope

- Refund of a single item — reason: finance has no rule for it yet.
"""
DECIDE = """## Goal

As a finance clerk, I want to decide a refund request, so that the customer gets an answer. BO-001.

## Acceptance criteria

### AC-002-1 — Approve

- **Given** a request over 600,000 VND with status "Pending approval"
- **When** finance approves it
- **Then** its status is "Approved" and the customer sees "Your refund is on its way"

### AC-002-2 — Refuse

- **Given** a request over 600,000 VND with status "Pending approval"
- **When** finance refuses it with a reason
- **Then** its status is "Refused" and the customer sees that reason

## Business rules

- BR-002: finance decides a request within 2 working days ({policy}). Example: a request of Monday
  9 AM has its answer on Wednesday 9 AM.
"""
TASKS = """
## Tasks

### TASK-{n}-1 — [backend] {title}
Traces to: {criteria}
Depends on: None
Do: Count days in the shop's time zone.
Status: not-started
"""
PICTURE = {
    "type": "flowchart",
    "title": "A refund is full for a week, half for the next, then over",
    "actors": ["Customer", "Shop", "Finance"],
    "nodes": [
        {"id": "ask", "label": "Ask for a refund", "spec_ids": [], "kind": "start"},
        {"id": "day", "label": "Day since delivery?", "spec_ids": ["BR-001"], "kind": "decision"},
        {"id": "full", "label": "Full amount", "spec_ids": ["AC-001-1"], "kind": "end"},
        {"id": "half", "label": "Half the amount", "spec_ids": ["AC-001-2"], "kind": "end"},
        {"id": "late", "label": "Refused: too late", "spec_ids": ["AC-001-3"], "kind": "end"},
    ],
    "edges": [
        {"from": "ask", "to": "day", "label": "order"},
        {"from": "day", "to": "full", "label": "day 0 to 7"},
        {"from": "day", "to": "half", "label": "day 8 to 14"},
        {"from": "day", "to": "late", "label": "day 15 or later"},
    ],
}
ACTORS = {"ask": "Customer", "day": "Shop", "full": "Finance", "half": "Finance", "late": "Shop"}
for _node in PICTURE["nodes"]:
    _node["actor"] = ACTORS[_node["id"]]


class Chat:
    """A chat with the skill unpacked in one folder and its files in another."""

    def __init__(self, folder: Path):
        self.skill = folder / "skill/plainstory"
        self.files = folder / "files"
        self.files.mkdir(parents=True)
        shutil.copytree(CORE, self.skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.base = self.files / "shop-refunds"

    def call(self, script: str, *args, cwd: Path | None = None) -> subprocess.CompletedProcess:
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.files), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(
            [sys.executable, str(self.skill / "scripts" / script), *map(str, args)],
            cwd=cwd or self.files,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def run(self, *args, script: str = "project.py", cwd: Path | None = None) -> str:
        done = self.call(script, *args, cwd=cwd)
        if done.returncode:
            raise AssertionError(f"{args}: exit {done.returncode}\n{done.stdout}{done.stderr}")
        return done.stdout

    def refused(self, *args, script: str = "project.py") -> str:
        done = self.call(script, *args)
        if done.returncode != 1:
            raise AssertionError(f"{args}: exit {done.returncode}, not 1\n{done.stdout}")
        return done.stderr + done.stdout

    def hash_of(self, item: str) -> str:
        return re.search(r"^hash: (\w+)", self.run("show", item), re.M).group(1)

    # ---- the story ------------------------------------------------------------------------------

    def cited(self, words: str) -> str:
        return self.run("cite", "SRC-0001", words).split("  ")[0]

    def discover(self) -> None:
        self.run("new", "Shop refunds", "--key", "REF")
        (self.files / "meeting.md").write_text(MEETING, encoding="utf-8")
        self.run("source", "meeting.md")
        self.run("objective", "Fewer refund calls", "--why", "Calls cost three hours a week.")
        self.run("idea", "Refunds without a call")
        path = self.base / f"analysis/ideas/{IDEA}.md"
        head = path.read_text(encoding="utf-8").split("\n---\n")[0] + "\n---\n"
        policy = self.cited("working days")
        body = "".join(f"\n## {k}\n\n{v.format(policy=policy)}\n" for k, v in BRIEF.items())
        path.write_text(head + body, encoding="utf-8")
        self.run("decide", IDEA, "Who decides a refund?", "Finance decides every request")
        self.run("agree", IDEA, "--hash", self.hash_of(IDEA), "--name", OWNER)

    def write(self) -> None:
        self.run(
            *("split", IDEA, "--group", "refunds", "--name", OWNER),
            *("--feature", "Request a refund", "--feature", "Decide a refund"),
        )
        window, policy = self.cited("full amount"), self.cited("working days")
        self.body("FEAT-001", REQUEST.format(window=window), "BR-001")
        self.body("FEAT-002", DECIDE.format(policy=policy), "BR-002", "depends_on: [FEAT-001]")

    def feature(self, feat: str) -> Path:
        return self.base / f"features/refunds/{feat}.md"

    def body(self, feat: str, text: str, rule: str, extra: str = "depends_on: []") -> None:
        path = self.feature(feat)
        head = path.read_text(encoding="utf-8").split("\n---\n")[0]
        for old, new in (
            ("bo: []", "bo: [BO-001]"),
            ("br: []", f"br: [{rule}]"),
            ("sources: []", "sources: [SRC-0001]"),
            ("depends_on: []", extra),
        ):
            head = head.replace(old, new, 1)
        path.write_text(f"{head}\n---\n\n{text}", encoding="utf-8")

    def draw(self) -> dict:
        spec = self.files / "flow.json"
        spec.write_text(json.dumps(PICTURE), encoding="utf-8")
        alt = "Which part of the amount a customer gets back (AC-001-1, AC-001-2, AC-001-3)"
        args = (spec, "--name", "FEAT-001.flow", "--alt", alt)
        return json.loads(self.run(*args, script="draw.py"))

    def accept(self) -> None:
        for feat in ("FEAT-001", "FEAT-002"):
            self.run("accept", feat, "--hash", self.hash_of(feat), "--name", OWNER)

    def tasks(self) -> None:
        for feat, title, criteria in (
            ("FEAT-001", "Record a request", "AC-001-1, AC-001-2, AC-001-3, BR-001"),
            ("FEAT-002", "Record a decision", "AC-002-1, AC-002-2, BR-002"),
        ):
            with self.feature(feat).open("a", encoding="utf-8") as file:
                file.write(TASKS.format(n=feat[5:], title=title, criteria=criteria))
            self.run("tasks", feat)
            self.run("confirm", feat, "--name", OWNER)

    def tell(self) -> Path:
        """The whole story; returns the project folder."""
        self.discover()
        self.write()
        self.draw()
        self.accept()
        self.tasks()
        self.run("pack")
        return self.base
