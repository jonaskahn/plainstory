#!/usr/bin/env python3
"""Write a demo data set for the console: one lifelike project, in the real format.

The golden fixtures are small and exact; this one is large and lifelike, so the console can be
developed and looked at with the volume real work has (many groups, waves, missing links, open
questions, a run of activity). Every file passes
``dataformat.validate`` and ``index.json`` carries real checksums, so the console loads it like
data a skill wrote. Nothing here is read by a skill.

    python3 workshop/tools/gen_console_demo.py            # writes workshop/fixtures/console-demo
    cd console && npm run dev:demo
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))

from kitlib import dataformat, schema  # noqa: E402

OUT = ROOT / "workshop" / "fixtures" / "console-demo" / "data"
# People (kitlib/identity.py) and the agent each one mostly works through.
PEOPLE = (("tuyen", "claude-code"), ("anh", "console"), ("duc", "codex"))
NAMES = {"tuyen": "Tuyen Nguyen", "anh": "Anh Bui", "duc": "Duc Tran"}
FOLDERS = {"Q": "questions", "DEC": "decisions", "CR": "changes"}
KEY, NAME = "SHOP", "Online shop"
GOALS = {
    "login": "Sign in with email or Google, stay signed in.",
    "checkout": "Pay for a cart in one page.",
    "refunds": "Customers ask for a refund and get it back on the card they paid with.",
    "order-history": "See past orders and reorder.",
    "notifications": "Tell the customer when something changes.",
    "admin": "Staff manage orders and refunds.",
    "offline": "The app works without a network.",
}
SLICES = {
    "login": ["Sign in with email", "Sign in with Google", "Stay signed in", "Reset password"],
    "checkout": ["Pay with a card", "Apply a coupon", "Choose a delivery slot", "Order summary"],
    "refunds": [
        "Submit a refund request",
        "Decide a refund request",
        "Refund to the original card",
        "Partial refunds",
        "Refund status",
    ],
    "order-history": ["List past orders", "Order detail", "Reorder"],
    "notifications": [
        "Push on refund decision",
        "Email on refund decision",
        "Notification settings",
    ],
    "admin": ["Refund queue", "Staff roles", "Audit log"],
    "offline": ["Cache last orders", "Queue actions offline"],
}
ORDER = ["login", "checkout", "refunds", "order-history", "notifications", "admin"]
CURRENT = "refunds"
CRITERIA = [
    "works from the main screen",
    "shows a clear error",
    "is logged for audit",
    "respects the user role",
    "handles an empty list",
    "keeps the old value on cancel",
    "works with a slow network",
]
QUESTIONS = [
    "Which refund window applies?",
    "Do partial refunds need a manager's OK?",
    "Should Google sign-in link to an existing email account?",
    "How long does a session stay signed in?",
    "Which push provider do we use?",
    "Can staff refund without a request?",
    "Do coupons stack?",
    "What does the app show offline for prices?",
]
DECISIONS = [
    "Refunds go back to the original payment method",
    "Store amounts in cents",
    "Audit entries are never edited",
    "Sessions use refresh tokens",
    "One error format for every endpoint",
]
LAYERS = ("backend", "frontend", "mobile")
STATE = {  # the console's stage → (state, station, condition)
    "shape": ("draft", "shape", "in-progress"),
    "spec": ("draft", "spec", "in-progress"),
    "review": ("in-review", "review", "in-progress"),
    "tasks": ("published", "tasks", "in-progress"),
    "ready": ("ready-for-dev", "deliver", "complete"),
    "build": ("in-development", "deliver", "in-progress"),
    "done": ("done", "deliver", "complete"),
}


def envelope(kind: str, scope: str) -> dict:
    spec = dataformat.KINDS[kind]
    return {
        "format": dataformat.FORMAT,
        "formatVersion": dataformat.FORMAT_VERSION,
        "kind": kind,
        "scope": scope,
        "owner": spec.owner,
        "kit": schema.KIT_VERSION,
        "inputsDigest": "sha256:demo",
        "banner": dataformat.BANNER,
    }


def build(seed: int) -> dict[str, dict]:
    rnd = random.Random(seed)
    features, tasks, records, nodes, edges, groups, activity = [], [], [], [], [], [], []
    edge = lambda a, rel, b: edges.append(  # noqa: E731
        {
            "from": a,
            "rel": rel,
            "to": b,
            "class": "declared",
            "file": None,
            "line": 0,
            "resolution": "resolved",
        }
    )

    def node(key, kind, title, status=None, path=None, station=None, condition=None):
        nodes.append(
            {
                "key": key,
                "kind": kind,
                "status": status,
                "title": title,
                "scope": key.split(":")[0],
                "path": path,
                "line": 1,
                "tracker": None,
                "aliases": [],
                "station": station,
                "condition": condition,
            }
        )

    scope = KEY
    order = ORDER
    cur = order.index(CURRENT)
    number = 0
    node(f"{scope}:BO-001", "bo", "Halve the time to handle a refund", "approved")
    for gi, gname in enumerate(order):
        rel = gi - cur
        slices = list(SLICES[gname])
        if rel >= 2 and rnd.random() < 0.35:
            slices = []
        feats_here: list[dict] = []
        for title in slices:
            if rel < 0:
                stage = "done"
            elif rel == 0:
                stage = rnd.choice(["build", "build", "ready", "done", "build"])
            elif rel == 1:
                stage = rnd.choice(["spec", "review", "review", "shape", "spec"])
            else:
                stage = rnd.choice(["spec", "shape", "shape"])
            if title == "Submit a refund request":
                stage = "build"
            if title == "Decide a refund request":
                stage = "tasks"
            fid = f"FEAT-{(number := number + 1):03d}"
            key = f"{scope}:{fid}"
            state, station, condition = STATE[stage]
            feat = {
                "id": key,
                "scope": scope,
                "title": title,
                "state": state,
                "station": station,
                "condition": condition,
                "blockers": [],
                "lint": None,
                "illustration": None,
                "tracker": None,
                "drift": None,
                "openQuestions": [],
                "openChanges": [],
                "signoff": None,
                "confirmedBy": None,
                "acceptedBy": None,
                "tasksConfirmedBy": None,
                "updated": f"2026-12-{rnd.randint(1, 6):02d}" if rel >= 0 else "2026-11-20",
                "snapshotDate": None,
                "next": None,
                "turn": None,
                "bo": [f"{scope}:BO-001"],
                "acCount": 0,
                "taskCount": 0,
                "path": f"features/{gname}/{fid}.md",
                "line": 1,
                "group": gname,
                "groupOrder": gi + 1,
                "groupGoal": GOALS[gname],
                "groupRound": None,
                "wave": 1,
                "milestone": None,
                "tags": [],
                "dependsOn": [],
                "waitsFor": [],
                "featureState": "confirmed"
                if stage in ("tasks", "ready", "build", "done")
                else "unconfirmed",
                "tasksState": "confirmed"
                if stage in ("ready", "build", "done")
                else ("unconfirmed" if stage == "tasks" else "missing"),
                "doneTasks": 0,
                "_stage": stage,
            }
            features.append(feat)
            feats_here.append(feat)
            node(key, "feat", title, state, feat["path"], station, condition)
            edge(key, "member_of", f"{scope}:GROUP-{gname}")
            edge(key, "realizes", f"{scope}:BO-001")
        # waves: a feature may wait for an earlier one of its group
        for i, feat in enumerate(feats_here):
            if i and rnd.random() < 0.5:
                dep = feats_here[rnd.randint(0, i - 1)]
                feat["dependsOn"] = [dep["id"]]
                feat["wave"] = min(3, dep["wave"] + 1)
        rounds = {f["_stage"] for f in feats_here}
        round_ = (
            "empty"
            if not feats_here
            else "features"
            if rounds & {"shape", "spec", "review"}
            else "tasks"
            if rounds & {"tasks", "ready"}
            else "done"
        )
        for feat in feats_here:
            feat["groupRound"] = round_
        groups.append(
            {
                "name": gname,
                "order": gi + 1,
                "goal": GOALS[gname],
                "round": round_,
                "current": rel == 0,
                "features": len(feats_here),
            }
        )
        node(f"{scope}:GROUP-{gname}", "group", gname)
    # criteria and tasks
    ac_n = 0
    for feat in list(features):
        stage = feat.pop("_stage")
        if stage in ("shape",):
            continue
        fnum = feat["id"].split("-")[-1]
        n = 3 if feat["title"] == "Submit a refund request" else rnd.randint(2, 4)
        acs = []
        for i in range(n):
            ac_n += 1
            akey = f"{scope}:AC-{fnum}-{i + 1}"
            title = (
                [
                    "Request from the order page",
                    "Refund window is enforced",
                    "One open request per order",
                ][i]
                if feat["title"] == "Submit a refund request"
                else f"{feat['title']} {rnd.choice(CRITERIA)}"
            )
            node(akey, "ac", title, "active", feat["path"])
            edge(feat["id"], "has_ac", akey)
            acs.append(akey)
        feat["acCount"] = len(acs)
        if stage not in ("tasks", "ready", "build", "done"):
            continue
        mine = []
        for i, akey in enumerate(acs):
            gap = (feat["title"] == "Submit a refund request" and i == 2) or (rnd.random() < 0.05)
            if gap:
                continue
            for _ in range(rnd.randint(1, 2)):
                k = len(mine) + 1
                tkey = f"{scope}:TASK-{fnum}-{k}"
                layer = rnd.choice([*LAYERS, "qa"])
                progress = (
                    "done"
                    if stage == "done"
                    else "not-started"
                    if stage in ("tasks", "ready")
                    else rnd.choice(
                        ["done", "in-progress", "not-started", "not-started", "blocked", "done"]
                    )
                )
                verb = "Test" if layer == "qa" else "Build"
                node(
                    tkey,
                    "task",
                    f"{verb}: {nodes_title(nodes, akey).lower()}",
                    "active",
                    feat["path"],
                )
                edge(feat["id"], "has_task", tkey)
                edge(tkey, "implements", akey)
                mine.append(
                    {
                        "id": tkey,
                        "feature": feat["id"],
                        "scope": scope,
                        "title": f"[{layer}] {'Test' if layer == 'qa' else 'Build'}: "
                        f"{nodes_title(nodes, akey).lower()}",
                        "status": "active",
                        "progress": progress,
                        "traces": [akey],
                        "layer": layer,
                        "visuals": None,
                        "path": feat["path"],
                        "line": 40 + 8 * k,
                        "blockedBecause": None,
                        "statusBy": None,
                        "change": None,
                    }
                )
        feat["taskCount"] = len(mine)
        feat["doneTasks"] = sum(1 for t in mine if t["progress"] == "done")
        tasks += mine
    # the example of the mockup: one task of each status on the refund request feature
    example = next(f for f in features if f["title"] == "Submit a refund request")
    shown = [t for t in tasks if t["feature"] == example["id"]]
    for task, progress in zip(
        shown, ["done", "in-progress", "blocked", "not-started"], strict=False
    ):
        task["progress"] = progress
    if len(shown) > 2:
        shown[2]["blockedBecause"] = f"Waits for {KEY}:Q-001: the refund window is not decided"
    for task, (who, agent) in zip(shown, PEOPLE * 2, strict=False):
        task["statusBy"] = f"{who} via {agent}, 2026-12-06T11:0{len(task['id']) % 10}:00Z"
    example["confirmedBy"] = "human"
    example["acceptedBy"] = "Tuyen Nguyen (tuyen) · via claude-code · human"
    example["tasksConfirmedBy"] = "Anh Bui (anh) · via console · human"
    example["doneTasks"] = sum(1 for t in shown if t["progress"] == "done")
    index = {f["id"]: f for f in features}
    for feat in features:
        feat["dependsOn"] = sorted(set(feat["dependsOn"]))
        waits = []
        for dep in feat["dependsOn"]:
            if index.get(dep, {}).get("state") != "done":
                waits.append(f"done:{dep}")
        feat["waitsFor"] = sorted(waits)
        for dep in feat["dependsOn"]:
            edge(feat["id"], "depends_on", dep)
    # records
    numbers = {"Q": 0, "DEC": 0, "CR": 0}

    def record(prefix, kind, title, status, affects, **extra):
        numbers[prefix] += 1
        rid = f"{scope}:{prefix}-{numbers[prefix]:03d}"
        row = {
            "id": rid,
            "kind": kind,
            "scope": scope,
            "title": title,
            "status": status,
            "affects": sorted(set(affects)),
            "updated": f"2026-12-0{rnd.randint(1, 5)}",
            "path": f"{FOLDERS[prefix]}/{rid.split(':')[1]}.md",
            "line": 1,
            "created": f"2026-11-{rnd.randint(10, 28)}",
            "blocking": False,
            "stage": None,
            "pendingIn": [],
        }
        row.update(extra)
        records.append(row)
        node(rid, kind, title, status, row["path"])
        for a in row["affects"]:
            edge(rid, "affects", a)
        return rid

    decide = next(f for f in features if f["title"] == "Decide a refund request")
    record(
        "Q",
        "q",
        QUESTIONS[0],
        "open",
        [example["id"], decide["id"]],
        blocking=False,
        stage="spec",
    )
    record("Q", "q", QUESTIONS[1], "open", [decide["id"]], blocking=True, stage="spec")
    for _ in range(34):
        pool = [f["id"] for f in features if f["state"] != "done"]
        record(
            "Q",
            "q",
            rnd.choice(QUESTIONS),
            "open" if rnd.random() < 0.4 else "answered",
            [rnd.choice(pool), rnd.choice(pool)],
            blocking=rnd.random() < 0.18,
            stage="dev" if rnd.random() < 0.15 else "spec",
        )
    for _ in range(14):
        pool = [f["id"] for f in features]
        record(
            "DEC",
            "dec",
            rnd.choice(DECISIONS),
            "accepted",
            [rnd.choice(pool), rnd.choice(pool)],
        )
    for _ in range(6):
        pool = [f["id"] for f in features if f["state"] == "done"]
        record(
            "CR",
            "cr",
            rnd.choice(["Extra approval over 500 EUR", "Show refund reason to the customer"]),
            rnd.choice(["proposed", "accepted"]),
            [rnd.choice(pool)],
        )
    # a decision some features have not taken in yet: their features came before it
    for r in records:
        if r["kind"] == "dec" and rnd.random() < 0.4:
            r["pendingIn"] = sorted(a for a in r["affects"] if index[a]["state"] != "done")
    # ideas: one agreed and shaped, one waiting for the owner's yes, one agreed with slices to split
    ideas = [
        {
            "id": f"{KEY}:IDEA-refunds",
            "scope": KEY,
            "title": "Customers get refunds without a call",
            "status": "accepted",
            "agreement": "fresh",
            "ready": True,
            "slices": 5,
            "features": sorted(f["id"] for f in features if f["group"] == "refunds"),
            "updated": "2026-11-12",
            "path": "analysis/ideas/IDEA-refunds.md",
        },
        {
            "id": f"{KEY}:IDEA-loyalty",
            "scope": KEY,
            "title": "Reward repeat customers",
            "status": "draft",
            "agreement": "none",
            "ready": True,
            "slices": 0,
            "features": [],
            "updated": "2026-12-05",
            "path": "analysis/ideas/IDEA-loyalty.md",
        },
        {
            "id": f"{KEY}:IDEA-offline",
            "scope": KEY,
            "title": "The app works on the subway",
            "status": "accepted",
            "agreement": "fresh",
            "ready": True,
            "slices": 2,
            "features": [],
            "updated": "2026-12-03",
            "path": "analysis/ideas/IDEA-offline.md",
        },
    ]
    for feat in features:
        feat["openQuestions"] = sorted(
            r["id"]
            for r in records
            if r["kind"] == "q" and r["status"] == "open" and feat["id"] in r["affects"]
        )
    # activity, newest first: three agents and the person, each naming itself
    t = [x["id"] for x in shown] or [example["id"]]
    other = next((f for f in features if f["group"] == "order-history"), example)
    web = next((f for f in features if f["group"] == "notifications"), example)
    said = [
        # (time, who, skill, verb, item, step, mark, doing, outcome)
        (
            "11:36",
            "claude-code",
            "ps-ship",
            "synced the tracker status of",
            t[1 % len(t)],
            "publish",
            "change",
            None,
            "ok",
        ),
        (
            "11:30",
            "codex",
            "ps-craft",
            "wrote the feature of",
            other["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        (
            "11:12",
            "claude-code",
            "ps-ship",
            "synced the tracker status of",
            t[0],
            "publish",
            "change",
            None,
            "ok",
        ),
        (
            "11:05",
            "codex",
            "ps-craft",
            "is working on",
            other["id"],
            None,
            "working",
            "writing the features",
            "ok",
        ),
        ("10:58", "claude-code", "ps-craft", "asked", f"{KEY}:Q-002", None, "change", None, "ok"),
        (
            "10:44",
            "claude-code",
            "ps-ship",
            "is working on",
            example["id"],
            None,
            "working",
            "syncing the tracker",
            "ok",
        ),
        (
            "10:40",
            "you",
            "ps-craft",
            "accepted the feature of",
            example["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        (
            "10:31",
            "claude-code",
            "ps-ship",
            "finished",
            example["id"],
            None,
            "done",
            "publish complete",
            "ok",
        ),
        (
            "10:20",
            "codex",
            "ps-craft",
            "checked the tasks of",
            example["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "10:02",
            "codex",
            "ps-ship",
            "published",
            example["id"],
            "publish",
            "change",
            None,
            "ok",
        ),
        (
            "09:47",
            "you",
            "ps-craft",
            "confirmed the tasks of",
            example["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "09:30",
            "codex",
            "ps-craft",
            "wrote the tasks of",
            example["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "09:15",
            "claude-code",
            "ps-craft",
            "wrote the feature of",
            example["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        (
            "08:52",
            "gemini-cli",
            "ps-craft",
            "wrote the tasks of",
            web["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "08:40",
            "gemini-cli",
            "ps-craft",
            "is working on",
            web["id"],
            None,
            "working",
            "writing the tasks",
            "ok",
        ),
        ("08:31", "you", "ps-craft", "answered", f"{KEY}:Q-003", None, "change", None, "ok"),
        (
            "08:15",
            "agent",
            "ps-ship",
            "published",
            f"{KEY}:FEAT-001",
            "publish",
            "change",
            None,
            "error",
        ),
    ]
    by_agent = {"claude-code": "tuyen", "you": "anh", "codex": "duc", "gemini-cli": "duc"}
    for stamp, who, skill, verb, item, step, mark, doing, outcome in said:
        at = f"2026-12-06T{stamp}:00Z"
        user = by_agent.get(who)
        activity.append(
            {
                "at": at,
                "scope": item.split(":")[0],
                "who": who,
                "user": user,
                "name": NAMES.get(user or ""),
                "skill": skill,
                "verb": verb,
                "item": item,
                "step": step,
                "mark": mark,
                "doing": doing,
                "outcome": outcome,
            }
        )
    agents = [
        {
            "who": "claude-code",
            "scope": KEY,
            "item": example["id"],
            "skill": "ps-ship",
            "doing": "syncing the tracker",
            "since": "2026-12-06T10:44:00Z",
            "last": "2026-12-06T11:36:00Z",
            "lastVerb": "synced the tracker status of",
            "lastItem": t[1 % len(t)],
        },
        {
            "who": "codex",
            "scope": KEY,
            "item": other["id"],
            "skill": "ps-craft",
            "doing": "writing the features",
            "since": "2026-12-06T11:05:00Z",
            "last": "2026-12-06T11:30:00Z",
            "lastVerb": "wrote the feature of",
            "lastItem": other["id"],
        },
        {
            "who": "gemini-cli",
            "scope": KEY,
            "item": web["id"],
            "skill": "ps-craft",
            "doing": "writing the tasks",
            "since": "2026-12-06T08:40:00Z",
            "last": "2026-12-06T08:52:00Z",
            "lastVerb": "wrote the tasks of",
            "lastItem": web["id"],
        },
    ]
    project = {
        "name": NAME,
        "trackerKind": "jira",
        "trackerPlace": KEY,
        "trackerSynced": "2026-12-06",
        "currentGroup": CURRENT,
        "currentMilestone": None,
        "features": len(features),
        "acs": sum(f["acCount"] for f in features),
        "tasks": sum(f["taskCount"] for f in features),
        "records": len(records),
        "sources": 0,
        "gate": "review",
    }
    history = demo_history(example, shown)
    sort = lambda rows, *k: sorted(rows, key=lambda r: tuple(r[x] for x in k))  # noqa: E731
    # One change request of the first built feature and another one, so the console shows both.
    built = next(f for f in sort(features, "id") if f["state"] == "done")
    feat = built["id"].split(":")[1]
    cr = f"{scope}:CR-900"
    other = next(f for f in features if f is not built)
    for f in features:
        f["changeIds"] = [cr] if f in (built, other) else []
    changes = [
        {
            "id": cr,
            "feature": built["id"],
            "features": [built["id"], other["id"]],
            "scope": scope,
            "title": "Also refund the shipping fee",
            "status": "approved",
            "stage": "tasks",
            "acceptState": "fresh",
            "acceptedBy": "Tuyen (tuyen) · via claude-code · human",
            "tasksState": "unconfirmed",
            "tasksConfirmedBy": None,
            "taskCount": 2,
            "doneTasks": 0,
            "criteria": [f"{scope}:CR-900-AC-1"],
            "changes": [f"{scope}:CR-900-AC-1"],
            "mustNotChange": [f"{scope}:AC-{feat.split('-')[1]}-1"],
            "tasks": [],
            "blockers": [],
            "next": "confirm the CR tasks",
            "created": "2026-12-05",
            "path": "changes/CR-900.md",
            "line": 1,
        }
    ]
    pull_tracker(features, tasks)
    return {
        "project": {**project, "groups": sort(groups, "order"), "milestones": []},
        "features": {"rows": sort(features, "id"), "changes": changes, "ideas": ideas},
        "tasks": {"rows": sort(tasks, "id")},
        "records": {"rows": sort(records, "id")},
        "graph": {"nodes": sort(nodes, "key"), "edges": sort(edges, "from", "rel", "to")},
        "activity": {
            "rows": activity,
            "agents": agents,
            "history": history,
        },
        "sources": {"rows": []},
        "registry": {"rows": []},
        "quality": {"results": [], "findings": [], "gates": []},
        "rtm": {"rows": []},
    }


DROPPED = (
    "lint",
    "illustration",
    "drift",
    "openChanges",
    "signoff",
    "confirmedBy",
    "snapshotDate",
    "next",
    "turn",
    "bo",
    "acCount",
    "taskCount",
    "wave",
    "doneTasks",
    "changeIds",
)
TRACKER_WORD = {"done": "Done", "in-progress": "In Progress", "blocked": "Blocked"}


def pull_tracker(features: list[dict], tasks: list[dict]) -> None:
    """Tracker keys of each handed-over feature and its tasks, as the last status pull saw them."""
    numbers = {KEY: 100}
    by_feature: dict[str, list[dict]] = {}
    for task in tasks:
        by_feature.setdefault(task["feature"], []).append(task)
    for feat in sorted(features, key=lambda f: f["id"]):
        for name in DROPPED:
            feat.pop(name, None)
        handed = feat["state"] in ("ready-for-dev", "in-development", "done", "published")
        scope = feat["scope"]
        feat["trackerStatus"] = None
        feat["trackerUpdate"] = False
        if handed:
            numbers[scope] += 1
            feat["tracker"] = f"{scope}-{numbers[scope]}"
            feat["trackerStatus"] = (
                "Done"
                if feat["state"] == "done"
                else "In Progress"
                if feat["state"] == "in-development"
                else "To Do"
            )
        for task in by_feature.get(feat["id"], []):
            task.pop("layer", None)
            task.pop("visuals", None)
            task["trackerKey"] = None
            task["trackerStatus"] = None
            if handed:
                numbers[scope] += 1
                task["trackerKey"] = f"{scope}-{numbers[scope]}"
                task["trackerStatus"] = TRACKER_WORD.get(task["progress"], "To Do")
    ready = [f for f in features if f["state"] == "ready-for-dev"]
    if ready:
        ready[0]["trackerUpdate"] = True  # edited after it was published


def demo_history(feature: dict, tasks: list[dict]) -> list[dict]:
    """The example feature with its tasks, changed by three people over a week."""
    scope, feat = feature["id"].split(":")
    # One file holds the feature and its tasks, so every line names it.
    files = {"feature": (f"features/{feature['group']}/{feat}.md", feature["id"])}
    lines = [
        ("2026-11-28T09:12:00Z", "feature", "created", "tuyen", "git", None, None, True),
        (
            "2026-12-02T14:05:00Z",
            "feature",
            "changed",
            "tuyen",
            "claude-code",
            "wrote the feature of",
            feature["id"],
            False,
        ),
        ("2026-12-02T16:40:00Z", "feature", "edited", "anh", "claude-code", None, None, False),
        (
            "2026-12-03T10:02:00Z",
            "feature",
            "changed",
            "anh",
            "console",
            "accepted the feature of",
            feature["id"],
            False,
        ),
        (
            "2026-12-04T09:30:00Z",
            "feature",
            "changed",
            "tuyen",
            "claude-code",
            "wrote the tasks of",
            feature["id"],
            False,
        ),
        (
            "2026-12-04T11:15:00Z",
            "feature",
            "changed",
            "anh",
            "console",
            "confirmed the tasks of",
            feature["id"],
            False,
        ),
        ("2026-12-05T08:47:00Z", "feature", "edited", "duc", "codex", None, None, False),
    ]
    for n, task in enumerate(tasks[:3]):
        lines.append(
            (
                f"2026-12-06T1{n}:0{n}:00Z",
                "feature",
                "changed",
                PEOPLE[n % 3][0],
                PEOPLE[n % 3][1],
                "set the status of",
                task["id"],
                False,
            )
        )
    out = []
    for digest, (at, kind, action, user, via, verb, target, backfilled) in enumerate(lines, 1):
        path, item = files[kind]
        detected = action == "edited" or (action == "created" and verb is None and not backfilled)
        out.append(
            {
                "scope": scope,
                "item": item,
                "feature": feature["id"],
                "kind": kind,
                "file": path,
                "at": at,
                "action": action,
                "user": user,
                "name": NAMES[user],
                "via": via,
                "verb": verb,
                "script": None if detected or backfilled else verb and verb.split()[0],
                "target": target,
                "before": None if action == "created" else f"{digest - 1:07x}a1b2c",
                "after": f"{digest:07x}a1b2c",
                "from": None,
                "commit": "3f9c2e1a7b40" if backfilled else None,
                "detected": detected,
                "backfilled": backfilled,
                "unconfirmed": False,
            }
        )
    out.sort(key=lambda r: (r["at"], r["scope"], r["file"]), reverse=True)
    return out


def nodes_title(nodes: list[dict], key: str) -> str:
    return next(n["title"] for n in nodes if n["key"] == key)


def write(out: Path, seed: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for kind, payload in build(seed).items():
        doc = envelope(kind, KEY) | payload
        errors = dataformat.validate(doc, kind)
        if errors:
            raise SystemExit(f"{kind}: {errors[:3]}")
        text = dataformat.render(doc)
        (out / f"{kind}.json").write_text(text, encoding="utf-8")
        spec = dataformat.KINDS[kind]
        files[spec.file] = {
            "owner": spec.owner,
            "sha256": "sha256:" + hashlib.sha256(text.encode()).hexdigest(),
            "bytes": len(text.encode()),
            "rows": dataformat.row_count(doc, spec),
            "inputsDigest": "sha256:demo",
        }
    index = envelope("features", KEY) | {
        "kind": dataformat.INDEX,
        "owner": "ps-start",
        "inputsDigest": None,
        "files": dict(sorted(files.items())),
        "idleAfterDays": dataformat.IDLE_AFTER_DAYS,
        "layout": "folder",
        "mode": "project",
        "digest": "sha256:"
        + hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
    }
    (out / "index.json").write_text(dataformat.render(index), encoding="utf-8")
    print(f"wrote {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    write(args.out, args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
