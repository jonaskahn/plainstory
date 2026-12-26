"""The delivery chain: feature → tasks, worked one group at a time.

A project's features lie in groups (`features/<group>/FEAT-NNN.md`, order in project.yaml). Work
goes group by group, and inside a group in two rounds:

    features  every feature of the group is written (parallel, by wave) and accepted
    tasks    the tasks of every feature of the group are written and confirmed
    then the next group starts.

Each item keeps the hash of what it was built on, so an edit marks everything below it stale:

- feature: accepted by review (approval hash) plus `decisions`.
- tasks: `tasks_hash` (the feature) plus `tasks_confirmed_by`, `tasks_confirmed_hash` (the tasks
  without their progress lines), `tasks_decisions`. The tasks share the feature's file, under
  `## Tasks` (kitlib/featdoc.py); read as a tasks document, these keys lose their prefix.

A decision (an accepted DEC record) applies to the features it `affects`. Each layer lists the
decisions it has taken in (`decisions:`); one that is missing is *pending* there until that
layer is updated and confirmed again. Front matter is outside every hash, so stamping never
makes an item stale by itself.

The BA line never waits for a decision or a team question: the feature and tasks rounds,
`tasks_gate` and `confirm_tasks` look at accepted features and written tasks alone. A pending
decision shows on the layer that has not taken it in yet (`feature_state`).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import (
    featdoc,
    frontmatter,
    fsio,
    groups,
    hashing,
    identity,
    increment,
    paths,
    task_validation,
    waves,
    workspace,
)

CONFIRMERS = ("human", "agent", "both")
LAYERS = ("features", "tasks")
ROUNDS = ("empty", "features", "tasks", "done")
# Every line a status update writes into a task, and only those: progress, not the task's
# content (kitlib/progress.py; the tracker status sync sets them).
_PROGRESS = re.compile(r"^\s*(?:[-*]\s+)?(Status by|Status|Evidence|Checks|Blocked because)\s*:")


def _read(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{path.name}: {parsed.error}")
    return dict(parsed.fm or {}), text


def _write_fm(path: Path, updates: dict[str, Any]) -> None:
    text = path.read_text(encoding="utf-8")
    fsio.atomic_write(path, frontmatter.update(text, updates))


def _bare(value: object) -> str:
    return str(value).split(":")[-1].strip()


def _ids(value: object) -> list[str]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [_bare(v) for v in items if str(v).strip()]


def decisions(base: Path) -> list[dict[str, Any]]:
    """Accepted DEC records with the bare IDs they affect."""
    folder = base / paths.DECISIONS
    out = []
    for path in sorted(folder.glob("DEC-*.md")) if folder.is_dir() else []:
        fm, _ = _read(path)
        if fm.get("type") != "dec" or fm.get("status") != "accepted":
            continue
        # A lifecycle move (submit, publish, defer) records where an item went, not a rule to
        # take in: it never makes a feature or its tasks wait.
        if fm.get("subtype") == "lifecycle":
            continue
        out.append({"id": str(fm.get("id") or path.stem), "affects": _ids(fm.get("affects"))})
    return out


def applicable(base: Path, item: str, ancestors: list[str] | None = None, decs=None) -> list[str]:
    """Decisions that reach this item: they affect it (or one of `ancestors`)."""
    reach = {item, *(ancestors or [])}
    found = decs if decs is not None else decisions(base)
    return [d["id"] for d in found if reach & set(d["affects"])]


def _pending(fm: dict[str, Any], wanted: list[str]) -> list[str]:
    have = set(_ids(fm.get("decisions")))
    return [d for d in wanted if d not in have]


# ---- task hashes ---------------------------------------------------------------------------


def _texts(tasks_text: str) -> tuple[str, str]:
    """The tasks body as written, and the same without the progress lines a status update writes."""
    body = frontmatter.parse(tasks_text).body
    kept = [ln for ln in body.splitlines() if not _PROGRESS.match(ln)]
    return body, "\n".join(kept) + "\n"


def confirmed_tasks_hash(tasks_text: str) -> str:
    """The hash a tasks file confirms to: its body as written, without the progress lines.

    A status update writes `Status:` lines into the tasks file as work moves, so a started
    feature always carries them. Hashing them in would make every started feature read `tasks
    stale`, and `confirm` refuses a started feature: its confirmation could never hold.
    """
    return hashing.body_hash(_texts(tasks_text)[1])


def _confirms(tasks_text: str, stored: str) -> bool:
    """Whether `stored` is what this tasks file confirms to."""
    return stored == confirmed_tasks_hash(tasks_text)


# ---- confirmations -------------------------------------------------------------------------


def _check_by(by: str) -> None:
    if by not in CONFIRMERS:
        raise ValueError("by must be human, agent or both")


def feature_stamp(base: Path, feat: str, fm: dict[str, Any] | None = None) -> dict[str, Any]:
    """Front matter to add when a feature is accepted: the decisions it has taken in."""
    return {"decisions": applicable(base, feat)}


def confirm_tasks(base: Path, feat: str, by: str = "human") -> str:
    _check_by(by)
    increment.guard(base, feat, "confirm changed tasks")
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        raise ValueError(f"{feat}: no feature")
    _, stext = _read(feature_doc)
    text = featdoc.tasks_doc(stext)
    if text is None:
        raise ValueError(f"{feat}: no tasks yet; write the tasks first")
    fm = dict(frontmatter.parse(text).fm or {})
    if fm.get("spec_hash") != hashing.draft_hash(stext):
        raise ValueError(f"{feat}: tasks are stale against the feature; update them first")
    waiting = _open_features(base, groups.of(base, feat), decisions(base), skip=feat)
    if waiting:
        raise ValueError(
            f"{feat}: tasks are confirmed only after every feature of its group is accepted: "
            + "; ".join(waiting)
        )
    identity.require_confirmed(
        workspace.signoff_mode(base), f"confirming the tasks of {feat}", base
    )
    digest = confirmed_tasks_hash(text)
    fsio.atomic_write(
        feature_doc,
        featdoc.update_tasks_fm(
            stext,
            {
                "confirmed_by": identity.stamp(by, base),
                "confirmed_hash": digest,
                "decisions": applicable(base, feat),
            },
        ),
    )
    return digest


def confirm_at_accept(base: Path, feat: str, by: str = "human") -> dict[str, Any]:
    """At the feature's accept, confirm its tasks too when they were written for this draft.

    Tasks written with the feature need no second yes: the accept confirms them when they are
    fresh, every other feature of the group is accepted and the task check passes. Otherwise
    the answer says what is left; the feature's accept stands either way.
    """
    state = tasks_freshness(base, feat)
    if state == "missing":
        return {"state": "missing"}
    if state == "stale":
        return {
            "state": "stale",
            "next": f"update them to this feature, chain.py check {feat}, "
            f"then chain.py confirm {feat} --tasks",
        }
    waiting = _open_features(base, groups.of(base, feat), decisions(base), skip=feat)
    if waiting:
        return {"state": "waiting", "next": waiting[0]}
    _, findings, _ = task_validation.check(base, feat)
    if findings:
        return {
            "state": "check",
            "findings": findings[:5],
            "next": f"fix them, then chain.py confirm {feat} --tasks",
        }
    try:
        digest = confirm_tasks(base, feat, by)
    except ValueError as exc:
        return {"state": "unconfirmed", "next": str(exc)}
    return {"state": "confirmed", "hash": digest[:19]}


def tasks_freshness(base: Path, feat: str) -> str:
    """`missing`, `fresh` or `stale`: the tasks against the feature as it is now."""
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return "missing"
    sfm, stext = _read(feature_doc)
    if not featdoc.has_tasks(stext):
        return "missing"
    fm = featdoc.tasks_fm(sfm)
    return "fresh" if fm.get("spec_hash") == hashing.draft_hash(stext) else "stale"


def apply(base: Path, dec: str, feat: str, layer: str) -> None:
    """Record that one layer has taken a decision in."""
    if layer not in ("feature", "tasks"):
        raise ValueError("layer must be feature or tasks")
    path = paths.feature_doc(base, feat)
    if not path.is_file() or (
        layer == "tasks" and not featdoc.has_tasks(path.read_text(encoding="utf-8"))
    ):
        raise ValueError(f"{feat}: no {layer} yet")
    if dec not in {d["id"] for d in decisions(base)}:
        raise ValueError(f"{dec} is not an accepted decision")
    fm, text = _read(path)
    if layer == "tasks":
        have = _ids(featdoc.tasks_fm(fm).get("decisions"))
        if dec not in have:
            fsio.atomic_write(path, featdoc.update_tasks_fm(text, {"decisions": [*have, dec]}))
        return
    have = _ids(fm.get("decisions"))
    if dec not in have:
        _write_fm(path, {"decisions": [*have, dec]})


# ---- status --------------------------------------------------------------------------------


def feature_state(base: Path, feat: str, decs=None) -> dict[str, Any]:
    """Feature and tasks of one feature, each with its state and pending decisions."""
    from kitlib.lifecycle import approval_state

    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        gone = {"state": "missing", "pending": []}
        return {"feature": dict(gone), "tasks": dict(gone)}
    out: dict[str, Any] = {}
    sfm, stext = _read(feature_doc)
    wanted = applicable(base, feat, None, decs)
    approval = approval_state(base, feat, stext)
    if approval != "fresh":
        state = "unconfirmed" if approval in ("none", "unknown", None) else "stale"
    else:
        state = "confirmed"
    out["feature"] = {
        "state": state,
        "by": sfm.get("confirmed_by"),
        "pending": _pending(sfm, wanted) if approval == "fresh" else [],
    }
    ttext = featdoc.tasks_doc(stext)
    if ttext is None:
        out["tasks"] = {"state": "missing", "pending": []}
    else:
        tfm = dict(frontmatter.parse(ttext).fm or {})
        if tfm.get("spec_hash") != hashing.draft_hash(stext):
            tstate = "stale-feature"
        elif not tfm.get("confirmed_by"):
            tstate = "unconfirmed"
        elif not _confirms(ttext, str(tfm.get("confirmed_hash") or "")):
            tstate = "stale"
        else:
            tstate = "confirmed"
        out["tasks"] = {
            "state": tstate,
            "by": tfm.get("confirmed_by"),
            "pending": _pending(tfm, wanted) if tfm.get("confirmed_by") else [],
        }
    return out


def _changing(base: Path, feat: str, row: dict[str, Any]) -> bool:
    """An accepted feature whose text changed since its accept (an open in-place change). For its
    group it still counts as accepted: the change is tracked on the feature, so it never sets the
    round back and holds no other feature. Its own tasks wait for its next accept."""
    from kitlib import increment

    return row["feature"]["state"] == "stale" and increment.status(base, feat) in increment.IN_PLACE


def group_state(base: Path, group: str, decs=None) -> dict[str, Any]:
    """The features of one group and the round the group is in."""
    feats = {f: feature_state(base, f, decs) for f in groups.features(base, group)}
    changing = {f for f, r in feats.items() if _changing(base, f, r)}
    if not feats:
        round_ = "empty"
    elif any(r["feature"]["state"] != "confirmed" and f not in changing for f, r in feats.items()):
        round_ = "features"
    elif any(
        r["tasks"]["state"] != "confirmed" and not (f in changing and r["tasks"].get("by"))
        for f, r in feats.items()
    ):
        round_ = "tasks"
    else:
        round_ = "done"
    return {"group": group, "round": round_, "features": feats}


def status(base: Path) -> dict[str, Any]:
    decs = decisions(base)
    rows = []
    for item in groups.listed(base):
        rows.append({**group_state(base, item["name"], decs), "goal": item["goal"]})
    # Features come first: the group whose features are still open is the one to work on. With
    # every feature accepted, it is the first group that still has a feature without its tasks.
    current = next((r["group"] for r in rows if r["round"] == "features"), None) or next(
        (r["group"] for r in rows if r["round"] == "tasks"), None
    )
    return {"groups": rows, "current": current}


def current_group(base: Path) -> str | None:
    """The first group whose features are still open; else the first with tasks to write."""
    return status(base)["current"]


# ---- gates ---------------------------------------------------------------------------------


def _open_features(base: Path, group: str | None, decs, skip: str | None = None) -> list[str]:
    """Features of a group that are not accepted yet: every feature is written before any feature
    of the group goes deeper."""
    if not group or group not in groups.names(base):
        return []
    out = []
    for feat, row in group_state(base, group, decs)["features"].items():
        if feat == skip or _changing(base, feat, row):
            continue
        if row["feature"]["state"] != "confirmed":
            out.append(
                f"{feat} (group {group}): feature is not accepted yet; every feature of the "
                "group is written first"
            )
    return out


def tasks_gate(base: Path, feat: str) -> list[str]:
    """What holds the tasks of ONE feature back.

    Its own feature is accepted, every other feature of its group is accepted too, and each
    feature it depends on already has its tasks (a task may wait for a task of that feature).
    Nothing else: the feature does not wait for its siblings' tasks, and a pending decision or
    an open question never holds the tasks.
    """
    decs = decisions(base)
    row = feature_state(base, feat, decs)
    feature_doc = row["feature"]
    problems = []
    if feature_doc["state"] != "confirmed":
        problems.append(f"{feat}: feature is {feature_doc['state']}")
    problems += _open_features(base, groups.of(base, feat), decs, skip=feat)
    for needed in waves.feature_deps(base, feat):
        if paths.feature_doc(base, needed).is_file() and not featdoc.has_feature_tasks(
            base, needed
        ):
            problems.append(f"{feat}: waits for {needed}, whose tasks are not written yet")
    # Another project's feature holds no tasks back: tasks are written from this feature alone.
    return problems


def _earlier(base: Path, group: str, decs) -> list[str]:
    """Groups worked before `group` whose features are not all accepted yet. Their tasks do not
    hold a later group's features back."""
    out = []
    for name in groups.names(base):
        if name == group:
            break
        if group_state(base, name, decs)["round"] == "features":
            out.append(f"group {name} still has features to accept; finish them first")
    return out


def gate(base: Path, layer: str, group: str | None = None) -> list[str]:
    """What still holds a round back, for one group (the current group by default).

    features: every feature of every earlier group is accepted.
    tasks:   the same, and every feature of the group is accepted (a pending decision or an open
             question holds no tasks; one feature alone: `tasks_gate`).
    """
    if layer not in LAYERS:
        raise ValueError("layer must be features or tasks")
    decs = decisions(base)
    names = groups.names(base)
    if group is None:
        group = current_group(base) or (names[-1] if names else None)
    if group is None:
        return []
    if group not in names:
        raise ValueError(f"unknown group {group}; known: {names}")
    problems = _earlier(base, group, decs)
    if layer == "features":
        return problems
    for feat, row in group_state(base, group, decs)["features"].items():
        feature_doc = row["feature"]
        if feature_doc["state"] != "confirmed":
            problems.append(f"{feat}: feature is {feature_doc['state']}")
    return problems
