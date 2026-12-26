"""Status that follows the work: a task's recorded state moves its feature.

Every feature and task has one closed set of states (`schema.STATUSES`). People and agents set
the early states (draft, approved or accepted). The later ones (in-development, done) follow the
tasks: `sync` recomputes them from the tasks, so they are never typed by hand and never
disagree with them.

    task      Status: line in the feature file's Tasks section: not-started, in-progress,
              done (blocked and withdrawn too); it comes from the tracker, through the status
              sync, or from the owner's own word (both ps-ship's status_sync.py, on request)
    feature   accepted → in-development (a task started) → done (every task done and every
              criterion covered by a task)
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import featdoc, frontmatter, fsio, ids, markdown, paths, workspace

ACCEPTED = ("ready-to-publish", "published", "ready-for-dev")
FEATURE_FOLLOWS = (*ACCEPTED, "in-development", "done")
STARTED = ("in-progress", "done", "blocked")
INACTIVE = ("withdrawn", "superseded")
# `Status by` names who set the status and through which agent (kitlib/identity.py).
TASK_LINES = ("Status", "Status by", "Blocked because")
TASK_STATES = ("not-started", "in-progress", "blocked", "done")


def rewrite_block(text: str, tid: str, values: dict) -> str:
    """Set or drop the status lines inside one task block; everything else stays as written."""
    lines = text.splitlines()
    heading = re.compile(r"^###\s+" + re.escape(tid) + r"\b")
    start = end = None
    for number, line in enumerate(lines):
        if heading.match(line):
            start = number
        elif start is not None and re.match(r"^#{1,3}\s", line):
            end = number
            break
    if start is None:
        raise ValueError(f"no task block {tid}")
    end = len(lines) if end is None else end
    field = re.compile(r"^\s*-?\s*(" + "|".join(TASK_LINES) + r")\s*:")
    kept = [line for line in lines[start + 1 : end] if not field.match(line)]
    while kept and not kept[-1].strip():
        kept.pop()
    for name in TASK_LINES:
        if values.get(name):
            kept.append(f"{name}: {values[name]}")
    tail = lines[end:]
    return "\n".join([*lines[: start + 1], *kept, "", *tail]).rstrip("\n") + "\n"


def status_of(path: Path) -> str:
    if not path.is_file():
        return ""
    return str((frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}).get("status", ""))


def set_status(path: Path, new: str) -> bool:
    """Rewrite only the front matter `status:` line; True when the file changed."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return False
    head, sep, body = text[3:].partition("\n---")
    if re.search(r"^status:.*$", head, re.M):
        updated = re.sub(r"^status:.*$", f"status: {new}", head, count=1, flags=re.M)
    else:
        updated = head.rstrip("\n") + f"\nstatus: {new}\n"
    if updated == head:
        return False
    fsio.atomic_write(path, "---" + updated + sep + body)
    return True


def task_blocks(base: Path, feat: str) -> dict:
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        return {}
    return featdoc.task_blocks(path.read_text(encoding="utf-8"))


def criterion_evidence(
    feature_body: str,
    blocks: dict,
    states: dict | None = None,
    proven: frozenset | set = frozenset(),
) -> list[str]:
    """What still keeps the feature from done: criteria without a done task that covers them.
    `states` overrides task statuses (a dry run of a status sync); `proven` are the criteria a
    delivered change request added (changes.proven_elsewhere)."""
    states = states or {}
    section = markdown.sections(feature_body).get("Acceptance criteria")
    covering: dict[str, list[str]] = {ac: [] for ac in markdown.ac_blocks(section)}
    for tid, block in blocks.items():
        for ref in ids.find_refs(block.field_line("Traces to")):
            if ref.id in covering:
                covering[ref.id].append(tid)
    missing = []
    for ac in sorted(covering):
        if not covering[ac] and ac not in proven:
            missing.append(f"{ac}: no task covers it")
        for tid in covering[ac]:
            state = states.get(tid) or markdown.task_progress(blocks[tid])
            if state != "done":
                missing.append(f"{ac}: {tid} is {state}")
    return missing


def feature_condition(status: str, states: dict, missing: list[str]) -> str:
    if status not in FEATURE_FOLLOWS:
        return status
    if states and all(s == "done" for s in states.values()) and not missing:
        return "done"
    if any(s in STARTED for s in states.values()) or status == "done":
        # Work has started, or a reopened task put it back under way.
        return "in-development"
    return status


def sync(root: Path, scope: str, feat: str) -> dict:
    """Recompute the feature status from the tasks; write only what changed."""
    base = workspace.scope_dir(root, scope)
    blocks = task_blocks(base, feat)
    states = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    out: dict = {"tasks": states, "open_tasks": sorted(t for t, s in states.items() if s != "done")}
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        out["feature"] = "missing"
        out["changed"] = False
        return out
    parsed = frontmatter.parse(feature_doc.read_text(encoding="utf-8"))
    before = str((parsed.fm or {}).get("status", "draft"))
    from kitlib import changes

    missing = criterion_evidence(parsed.body, blocks, None, changes.proven_elsewhere(base, feat))
    after = feature_condition(before, states, missing)
    if after != before:
        set_status(feature_doc, after)
    out.update(feature=after, previous=before, changed=after != before)
    out["criteria_missing_evidence"] = missing
    return out


def rolled_up(base: Path, feat: str, states: dict[str, str]) -> str:
    """The feature status its tasks would give it with `states` (a dry run of a status sync)."""
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return "missing"
    parsed = frontmatter.parse(feature_doc.read_text(encoding="utf-8"))
    blocks = task_blocks(base, feat)
    now = {tid: states.get(tid) or markdown.task_progress(b) for tid, b in blocks.items()}
    before = str((parsed.fm or {}).get("status", "draft"))
    from kitlib import changes

    proven = changes.proven_elsewhere(base, feat)
    return feature_condition(before, now, criterion_evidence(parsed.body, blocks, states, proven))


def task_file(base: Path, tid: str) -> tuple[str, Path, str | None]:
    """(feature, file, change request or None) that holds a task: the feature file, or the
    `changes/CR-NNN.md` of one of its change requests."""
    feat = "FEAT-" + tid.split("-")[1]
    if tid in task_blocks(base, feat):
        return feat, paths.feature_doc(base, feat), None
    for cr in paths.crs_of(base, feat):
        path = paths.cr_file(base, cr)
        if tid in featdoc.task_blocks(path.read_text(encoding="utf-8")):
            return feat, path, cr
    raise ValueError(f"{feat} has no task {tid}")


def set_task_status(
    root: Path, scope: str, tid: str, state: str, reason: str = "", source: str = ""
) -> dict:
    """Write one task's Status line and move its feature (or its change request).

    `source="tracker"` is the status sync: the tracker is the record of delivery, so its word
    is written as it is, on a feature's task or a change request's, and the feature or the CR
    rolls up. `source="owner"` is the owner's word about where the work stands (`owner_sets`):
    a dependency that is not done is told, never a reason to refuse a fact. Without either a
    task starts (in-progress or done) only when every task it depends
    on is done, and a built feature's tasks do not move again (a change to it is a CR)."""
    from kitlib import changes, identity, increment

    if state not in TASK_STATES:
        raise ValueError(f"status must be one of {', '.join(TASK_STATES)}")
    base = workspace.scope_dir(root, scope)
    feat, path, cr = task_file(base, tid)
    if source != "tracker":
        if not cr and source != "owner":
            increment.guard(base, feat, "move a task")
        elif cr and source != "owner":
            raise ValueError(f"{tid} belongs to {cr}: its status comes from the tracker")
        if source != "owner" and state in ("in-progress", "done"):
            unmet = unmet_dependencies(root, scope, tid)
            if unmet:
                raise ValueError(f"{tid} waits for {', '.join(unmet)}")
    if state == "blocked" and not reason.strip():
        raise ValueError(f"{tid}: blocked needs a reason (what is missing)")
    values = {"Status": state, "Status by": identity.short(base)}
    if state == "blocked":
        values["Blocked because"] = reason.strip()
    fsio.atomic_write(path, rewrite_block(path.read_text(encoding="utf-8"), tid, values))
    if cr:
        return changes.sync(base, feat, cr)
    return sync(root, scope, feat)


def _owner_blocks(base: Path, item: str) -> tuple[str, str | None, dict]:
    """What the owner's word about one item covers: its feature, its change request if it is
    one's, and the task blocks."""
    from kitlib import changes

    if item.startswith("TASK-"):
        feat, path, cr = task_file(base, item)
        blocks = {
            t: b
            for t, b in featdoc.task_blocks(path.read_text(encoding="utf-8")).items()
            if t == item
        }
    elif item.startswith("CR-"):
        cr = item
        feat, path = changes.locate(base, item)
        blocks = featdoc.task_blocks(path.read_text(encoding="utf-8"))
    elif item.startswith("FEAT-"):
        feat, cr, blocks = item, None, task_blocks(base, item)
    else:
        raise ValueError(f"{item}: a status belongs to a task, a feature or a change request")
    if cr:
        fm, _, text = changes._read(paths.cr_file(base, cr))
        if changes.accept_state(fm, text) != "fresh":
            raise ValueError(f"{cr} is not accepted yet; its status is set once it is")
    else:
        status = status_of(paths.feature_doc(base, feat))
        if status not in FEATURE_FOLLOWS:
            raise ValueError(
                f"{feat} is {status or 'not written yet'}: a status is set once it is accepted"
            )
    if not blocks:
        raise ValueError(
            f"{item} has no tasks yet, and its status follows them: write them first (ps-craft)"
        )
    return feat, cr, blocks


def _may_take_back(base: Path, feat: str) -> None:
    """Refuse to reopen a done feature the owner's word did not close, or that a change request
    already treats as built."""
    from kitlib import changes, increment

    said = increment.done_on_tracker(base, feat)
    if said:
        raise ValueError(f"{feat}: {said}. Reopen it there, then sync the status")
    if status_of(paths.feature_doc(base, feat)) != "done":
        return
    for _, cr in changes.touching(base, feat):
        if status_of(paths.cr_file(base, cr)) != "withdrawn":
            raise ValueError(
                f"{feat} stays done: {cr} changes it as a finished feature. Withdraw {cr} first, "
                "or set the status of its tasks"
            )


def _back_to_accepted(base: Path, feat: str) -> None:
    """A feature whose tasks are all back at `not-started` reads as accepted again, when its
    accept still holds. A sync never does this: there the tracker says work began."""
    from kitlib import lifecycle

    doc = paths.feature_doc(base, feat)
    states = {markdown.task_progress(b) for b in task_blocks(base, feat).values()}
    if status_of(doc) != "in-development" or states - {"not-started", *INACTIVE}:
        return
    if lifecycle.approval_state(base, feat, doc.read_text(encoding="utf-8")) == "fresh":
        set_status(doc, "ready-to-publish")


def owner_sets(root: Path, scope: str, item: str, state: str, reason: str = "") -> dict:
    """Write where the work stands as the owner says it: one task, or every task of a feature
    or a change request. The feature or the change request then follows its tasks, as after a
    sync. `in-progress` and `blocked` leave tasks that are done as they are."""
    base = workspace.scope_dir(root, scope)
    item = item.split(":")[-1]
    if state not in TASK_STATES:
        raise ValueError(f"status must be one of {', '.join(TASK_STATES)}")
    feat, cr, blocks = _owner_blocks(base, item)
    if not cr and state != "done":
        _may_take_back(base, feat)
    now = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    # Finished tasks stay finished while others are open; a feature that is done reopens whole.
    keep = (
        state in ("in-progress", "blocked")
        and not item.startswith("TASK-")
        and any(s not in (*INACTIVE, "done") for s in now.values())
    )
    moved = [
        tid
        for tid, was in now.items()
        if was not in (*INACTIVE, state) and not (keep and was == "done")
    ]
    last: dict = {}
    for tid in moved:
        last = set_task_status(root, scope, tid, state, reason, source="owner")
    if not cr:
        _back_to_accepted(base, feat)
    # Asked for done, and still open: a criterion no done task covers, a text not landed.
    missing = [*(last.get("criteria_missing_evidence") or []), last.get("held") or ""]
    waits = {tid: unmet_dependencies(root, scope, tid) for tid in moved if state in STARTED[:2]}
    return {
        "feature": feat,
        "cr": cr,
        "moved": moved,
        "written": [f"{tid}: {now[tid]} → {state}" for tid in moved],
        "status": status_of(paths.cr_file(base, cr) if cr else paths.feature_doc(base, feat)),
        "waits": [f"{tid} was waiting for {', '.join(w)}" for tid, w in waits.items() if w],
        "missing": [line for line in missing if line] if state == "done" else [],
    }


def counts(states) -> str:
    """`2/5 done` for a list of task or feature states, ignoring inactive ones."""
    active = [s for s in states if s not in INACTIVE]
    if not active:
        return ""
    return f"{sum(1 for s in active if s == 'done')}/{len(active)} done"


def delivery_state(status: str, *, shipped: bool = False) -> str:
    """The delivery state a feature shows in its tracker, from its status and a few file facts.

    spec and review are never synced; withdrawn and superseded both read withdrawn.
    """
    if status in INACTIVE:
        return "withdrawn"
    if shipped:
        return "shipped"  # a merged change
    if status in ("in-development", "done"):
        return status
    if status in ACCEPTED:
        return "accepted"
    return "review" if status == "in-review" else "spec"


def feature_delivery_state(base: Path, feat: str) -> str:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return "unknown"
    fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
    return delivery_state(
        str(fm.get("status", "draft")),
        shipped=bool(fm.get("shipped") or fm.get("merged_into")),
    )


def unmet_dependencies(root: Path, scope: str, tid: str) -> list[str]:
    """Tasks this task depends on that are not done yet. `Depends on` means "complete first":
    a task starts (in-progress or done) only when this is empty."""
    feat = "FEAT-" + tid.split("-")[1]
    block = task_blocks(workspace.scope_dir(root, scope), feat).get(tid)
    if block is None:
        return []
    unmet = []
    for ref in ids.find_refs(block.field_line("Depends on")):
        if not ref.id.startswith("TASK-"):
            continue
        other_scope = ref.scope or scope
        other_feat = "FEAT-" + ref.id.split("-")[1]
        other = task_blocks(workspace.scope_dir(root, other_scope), other_feat).get(ref.id)
        state = markdown.task_progress(other) if other else "missing"
        if state != "done":
            label = ref.id if other_scope == scope else f"{other_scope}:{ref.id}"
            unmet.append(f"{label} ({state})")
    return unmet
