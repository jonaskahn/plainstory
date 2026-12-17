"""Changing a feature after it was accepted: in place until it is done, as a CR after.

What decides is the item's status on the tracker as of the last status sync (ps-ship's
`status_sync.py`, saved in `.metadata/tracker-status.json`), not whether a task started:

- **not done on the tracker** (or never published): the change is made in place. A change
  request (CR, subtype `in-place`) records why and the feature's base hash, the feature and
  its tasks are edited, the tasks are confirmed again, the feature is accepted again, and the
  next publish (ps-ship) updates the same tracker items. A task that is already done on the
  tracker is not rewritten: new work becomes a new task.
- **done on the tracker** (the feature's own item, or every task, which leaves the feature
  `done` locally): the feature stays as it is. The agent proposes a change request and opens it
  only on the person's yes: a nested CR (subtype `nested`), `changes/CR-NNN.md`
  (`feat: FEAT-NNN`), with its own delta criteria and tasks under the SAME feature ID
  (kitlib/changes.py). Published, its tasks become new tracker items linked to the done one.

A done feature is the record of what was built. The scripts that could change it in place (a
backward lifecycle move, a task status, a tasks confirm, an accept) refuse it with `refusal()`,
which points to `record.py change`, and lint L-085 flags a built feature edited by hand.
"""

from __future__ import annotations

from pathlib import Path

from kitlib import frontmatter, paths

BUILT = ("done", "shipped")


def status(base: Path, feat: str) -> str:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return ""
    fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
    return str(fm.get("status") or "")


def done_on_tracker(base: Path, feat: str) -> str:
    """Why the feature's own tracker item counts as done at the last sync; empty if not."""
    from kitlib import tracker

    entry = tracker.pulled_of(base, feat).get(feat)
    if entry and entry.get("local") == "done":
        synced = tracker.read_pulled(base).get("synced") or "the last sync"
        return f"{entry.get('key')} is {entry.get('tracker')} on the tracker ({synced})"
    return ""


def done_tasks(base: Path, feat: str) -> list[str]:
    """The feature's own tasks that were done on the tracker at the last sync."""
    from kitlib import tracker

    return sorted(
        ident
        for ident, entry in tracker.pulled_of(base, feat).items()
        if ident != feat and entry.get("local") == "done"
    )


def tracker_key(base: Path, feat: str) -> str | None:
    """The feature's tracker key from the registry; None while it is not published."""
    from kitlib import tables, workspace

    path = base / ".metadata/id-registry.md"
    table = tables.parse(path.read_text(encoding="utf-8")).table if path.is_file() else None
    if not table or "Tracker key" not in table.header:
        return None
    scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
    value = table.get(f"{scope}:{feat}", "Tracker key")
    return None if value in (None, tables.EMPTY) else value


def is_done(base: Path, feat: str) -> bool:
    """Done: its tracker item was done at the last sync, or every task was (status `done`,
    which only the sync writes), or it shipped."""
    return status(base, feat) in BUILT or bool(done_on_tracker(base, feat))


def touched(base: Path, feat: str) -> list[str]:
    """Why a change to the feature must be a change request; empty when it changes in place."""
    reasons = []
    state = status(base, feat)
    on_tracker = done_on_tracker(base, feat)
    if on_tracker:
        reasons.append(on_tracker)
    elif state in BUILT:
        reasons.append(f"feature is {state}: every task is done on the tracker")
    if state in ACCEPTED and _origin(base, feat) == "as-is":
        reasons.append("version 1 of a feature live before the kit")
    return reasons


def _origin(base: Path, feat: str) -> str:
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        return ""
    return str((frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}).get("origin") or "")


def refusal(feat: str, what: str = "change") -> str:
    return (
        f"{feat} is built (done on the tracker): it does not {what} in place. Propose a "
        f"change request and, on the person's yes, open it: record.py change --of {feat} "
        f"--title '<the change>' (a nested CR inside {feat}, with its own delta criteria and "
        "tasks)"
    )


def guard(base: Path, feat: str, what: str = "change") -> None:
    """Raise ValueError when the feature is built."""
    if is_done(base, feat):
        raise ValueError(refusal(feat, what))


ACCEPTED = ("ready-to-publish", "published", "ready-for-dev")
# Accepted, or being built while nothing of it is done on the tracker: still changes in place.
IN_PLACE = (*ACCEPTED, "in-development")
DELTA_STUB = (
    "| Target | Action | Source |\n| --- | --- | --- |\n"
    "| AC-<n>-1 | change | <the new wording's source> |\n"
    "| new | add | <the new criterion> |\n"
)


def route(base: Path, feat: str) -> str:
    """How a change to the feature lands: `edit` (not accepted yet: edit the draft, no record),
    `in-place` (accepted, maybe in development, not done on the tracker: a CR, then edit feature
    and tasks), `nested` (done on the tracker, or version 1 of a feature live before the kit: a
    nested CR inside the feature carries the change, opened only on the person's yes)."""
    state = status(base, feat)
    if not state:
        raise ValueError(f"{feat} has no feature to change")
    if state in ("withdrawn", "superseded"):
        raise ValueError(f"{feat} is {state}; it does not change")
    if touched(base, feat):
        return "nested"
    if state in IN_PLACE:
        return "in-place"
    return "edit"


def decide(base: Path, feat: str) -> dict:
    """What the agent says before it edits a feature: the route, why, and what to ask."""
    from kitlib import tracker

    kind = route(base, feat)
    pulled = tracker.read_pulled(base)
    entry = tracker.pulled_of(base, feat).get(feat) or {}
    out = {
        "feature": feat,
        "route": {"nested": "change-request", "in-place": "in-place", "edit": "edit"}[kind],
        "status": status(base, feat),
        "tracker": {"key": entry.get("key"), "status": entry.get("tracker")} if entry else None,
        "last_sync": pulled.get("synced"),
        "why": touched(base, feat),
        "done_tasks": done_tasks(base, feat),
    }
    if kind == "nested":
        out["say"] = (
            f"{feat} is done on the tracker, so it stays as it is. Propose a change request "
            f"for this change and ask the person; open it only on yes (record.py change --of "
            f"{feat} --title '<the change>'). Published, its tasks become new items linked to "
            f"{entry.get('key') or 'the done item'}."
        )
    elif kind == "in-place":
        out["say"] = (
            f"{feat} is not done on the tracker: edit it in place (record.py change --of {feat} "
            "records why), confirm the tasks and accept it again; the next publish updates the "
            "same tracker items."
            + (
                f" Leave {', '.join(out['done_tasks'])} as written (done on the tracker): "
                "new work is a new task."
                if out["done_tasks"]
                else ""
            )
        )
    else:
        out["say"] = f"{feat} is not accepted yet: edit it directly."
    if entry or pulled.get("items"):
        out["ask_first"] = (
            "Before editing, offer to pull the latest status (status_sync.py sync --feat "
            f"{feat}); on yes run it, then decide again."
        )
    return out


def in_place_body(title: str, why: str, feat_key: str, delta: str | None = None) -> str:
    """The body of an in-place change request: what changes and the order to apply it."""
    return (
        f"# {title}\n\n## Why\n\n{why or 'Not given.'}\n\n"
        f"## Delta\n\n{(delta or DELTA_STUB).strip()}\n\n"
        "## Must not change\n\n"
        "<target criteria that stay as they are — regression tests stay green>\n\n"
        "## Proposed wording\n\n<the new criteria, rules and NFR lines, verbatim>\n\n"
        "## Apply in place\n\n"
        f"{feat_key} is not done on the tracker, so the change lands in its own files, top "
        "down. A task already done on the tracker stays as written; new work is a new task:\n\n"
        "1. Back up and edit the feature (`record.py backup`); its approval goes stale.\n"
        "2. Update the tasks; confirm them again (`chain.py confirm FEAT-NNN --tasks --by …`).\n"
        "3. The owner accepts the feature again (ps-craft review).\n"
        "4. If it was published, publish it again (ps-ship): the same tracker items are updated.\n"
    )
