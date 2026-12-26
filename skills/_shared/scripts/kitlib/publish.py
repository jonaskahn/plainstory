"""Prepare and execute one explicitly confirmed Jira feature change."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from kitlib import (
    adf,
    featdoc,
    frontmatter,
    hashing,
    ids,
    jira_diff,
    jira_port,
    markdown,
    miniyaml,
    paths,
    raster,
    tables,
    workspace,
)

CONFIRM = re.compile(r"^PUBLISH ([A-Z]{2,5}:(?:FEAT|CR)-\d{3}) ([0-9a-f]{8})$")
PROPERTY = "plainstory.identity"

# Every accepted state publishes, and so does work under way: a published item keeps updating.
PUBLISHABLE = ("ready-to-publish", "published", "ready-for-dev", "in-development")


class PublishError(ValueError):
    """A precondition failed; no external write is allowed."""


@dataclass
class Context:
    root: Path
    base: Path
    scope: str
    scope_id: str
    draft: Path
    registry: Path
    rtm: Path
    log: Path
    manifest: dict
    jira_key: str | None = None


def context(root: Path, feat: str, scope: str | None = None) -> Context:
    base_root = workspace.find_root(root) or root
    selected = workspace.resolve(base_root, scope, None, root)
    base = workspace.scope_dir(base_root, selected)
    manifest = miniyaml.loads((base / "project.yaml").read_text(encoding="utf-8"))
    scope_id = f"{selected}:{feat}"
    draft = paths.feature_doc(base, feat)
    return Context(
        base_root,
        base,
        selected,
        scope_id,
        draft,
        base / ".metadata/id-registry.md",
        base / ".metadata/generated/rtm.md",
        base / ".metadata/write-log.md",
        manifest,
    )


def preconditions(ctx: Context, lint_report: str = "") -> list[str]:
    """What must hold before a remote write. A plan is not one: the level is the user's choice."""
    from kitlib import lifecycle

    errors = []
    draft = ctx.draft.read_text(encoding="utf-8")
    if lifecycle.approval_state(ctx.base, ctx.scope_id.split(":")[-1], draft) != "fresh":
        errors.append("active approval is absent, stale or invalidated")
    fm, _ = frontmatter.split(draft)
    status = str(fm.get("status") or "draft")
    if status == "done" and registry_key(ctx):
        feat = ctx.scope_id.split(":")[-1]
        errors.append(
            f"{feat} is done, so its published item stays as it is: put the change in a change "
            f"request (record.py change --of {feat}) and publish that with --cr"
        )
    elif status not in (*PUBLISHABLE, "done"):
        errors.append(f"the feature is {status}, not accepted")
    report = ctx.base / ".metadata/generated/lint-report.md"
    if lint_report:
        if "0 blocking error(s)" not in lint_report:
            errors.append("publish lint gate is not clean")
    elif not report.is_file() or "0 blocking error(s)" not in report.read_text():
        errors.append("publish lint report is absent or not clean")
    return errors


def names(ctx: Context, draft: str) -> tuple[str, list[str]]:
    """The feature's name and aliases, so a report shows more than a bare ID."""
    fm = frontmatter.parse(draft).fm or {}
    aliases = [str(a) for a in fm.get("aliases") or []]
    row = tables.parse(ctx.registry.read_text(encoding="utf-8")).table
    if row is not None and "Aliases" in row.header:
        aliases += [a for a in row.value(ctx.scope_id, "Aliases").split("|") if a]
    return str(fm.get("title") or fm.get("jira_summary") or ""), list(dict.fromkeys(aliases))


def registry_key(ctx: Context) -> str | None:
    table = tables.parse(ctx.registry.read_text(encoding="utf-8")).table
    value = table.get(ctx.scope_id, "Tracker key") if table else None
    return None if value in (None, tables.EMPTY) else value


def identity(ctx: Context, port: jira_port.Port, project: str, feat: str) -> str:
    """Registry wins; labels and properties only identify candidates to verify."""
    known = registry_key(ctx)
    if known:
        return known
    candidates = port.search_by_label(project, f"feat:{feat}")
    if len(candidates) > 1:
        raise PublishError(f"duplicate identity candidates: {[c.get('key') for c in candidates]}")
    if not candidates:
        return "NEW"
    key = str(candidates[0].get("key"))
    value = port.get_property(key, PROPERTY)
    if isinstance(value, dict) and value.get("id") not in (None, ctx.scope_id):
        raise PublishError("entity property identifies another feature")
    return key


def payload(ctx: Context, fields: dict) -> dict:
    """Convert only owned fields; foreign labels and workflow data stay untouched."""
    draft = featdoc.for_tracker(ctx.draft.read_text(encoding="utf-8"))
    fm, body = frontmatter.split(draft)
    owned = dict(fields)
    # A diagram goes as its attached PNG twin; the description says which file to open.
    owned["description"] = adf.md_to_adf(raster.for_tracker(body, ctx.draft.parent, ctx.base))
    owned["summary"] = str(fm.get("title") or fm.get("jira_summary") or "")
    labels = set(owned.get("labels") or [])
    labels |= {"plainstory", f"feat:{fm['id']}", f"proj:{ctx.scope}"}
    owned["labels"] = sorted(labels)
    return owned


def operations(
    ctx: Context,
    action: str,
    fields: dict,
    key: str,
    updated: str,
    attachments: list[str] | None = None,
) -> list[jira_port.Operation]:
    """Include dependent property writes and diagram uploads in the same hash-bound plan."""
    if action == "no-op":
        return []
    result = []
    if action == "create":
        result.append(
            jira_port.Operation(
                "create", {"fields": fields}, idempotency_note="ambiguous create is never retried"
            )
        )
        result.append(
            jira_port.Operation(
                "set_property",
                {
                    "key": "$created",
                    "property_key": PROPERTY,
                    "value": {
                        "id": ctx.scope_id,
                        "draft": hashing.draft_hash(ctx.draft.read_text()),
                    },
                },
                idempotency_note="runs only after the create result supplies its key",
            )
        )
    else:
        result.append(
            jira_port.Operation(
                "edit",
                {"key": key, "fields": fields},
                expect_updated=updated,
                idempotency_note="rechecks updated before edit",
            )
        )
    for png in attachments or []:
        result.append(
            jira_port.Operation(
                "attach",
                {
                    "key": "$created" if action == "create" else key,
                    "path": str((ctx.base / png).resolve()),
                },
                idempotency_note=f"diagram {png}",
            )
        )
    return result


def substitute(operation: jira_port.Operation, created_key: str) -> jira_port.Operation:
    """Resolve the one advertised dependent path; never mutate the confirmed plan."""
    data = json.loads(json.dumps(operation.payload))
    if data.get("key") == "$created":
        data["key"] = created_key
    return jira_port.Operation(
        operation.kind, data, operation.expect_updated, operation.idempotency_note
    )


def confirmed(token: str, result: dict) -> bool:
    match = CONFIRM.match(token.strip())
    return bool(
        match and match.group(1) == result["scope_id"] and match.group(2) == result["short_hash"]
    )


def execute(
    ctx: Context, port: jira_port.Port, plan: jira_port.Plan, run: str
) -> jira_port.Outcome:
    """Bind every dependent operation to the original confirmed plan hash."""
    errors = preconditions(ctx)
    if errors:
        raise PublishError("; ".join(errors))
    original = [asdict(operation) for operation in plan.operations]
    completed, results, created_key = 0, [], None
    for operation in plan.operations:
        if asdict(operation) not in original:
            raise PublishError("operation is not part of the confirmed plan")
        if created_key:
            operation = substitute(operation, created_key)
        outcome = jira_port.apply_plan(
            port,
            jira_port.Plan([operation]),
            ctx.log,
            run,
            ctx.scope_id,
            plan_hash=plan.short_hash,
        )
        if not outcome.ok:
            return outcome
        completed += outcome.completed
        results.extend(outcome.results)
        if operation.kind == "create" and outcome.results:
            created_key = str(outcome.results[0].get("key"))
    return jira_port.Outcome("ok", completed, results)


def record(ctx: Context, key: str, draft: str) -> None:
    """Update local indexes only after all external operations succeeded."""
    doc = tables.parse(ctx.registry.read_text(encoding="utf-8"))
    doc.table.upsert(
        ctx.scope_id,
        {
            "Kind": "feature",
            "Tracker key": key,
            "Label": f"feat:{ctx.draft.stem}",
            "Entity property": PROPERTY,
            "Last published draft hash": hashing.draft_hash(draft),
            "State": "published",
        },
    )
    ctx.registry.write_text(doc.render(), encoding="utf-8")
    matrix = tables.parse(ctx.rtm.read_text(encoding="utf-8"))
    matrix.table.upsert(ctx.scope_id, {"Tracker [ps-ship]": key})
    ctx.rtm.write_text(matrix.render(), encoding="utf-8")


LEVELS = ("feature", "task")
DEFAULT_PRIORITY = {"must": "High", "should": "Medium", "could": "Low"}


def _priority(base: Path, key: str, manifest: dict) -> str | None:
    """Jira priority derived from the feature. It is not stored on the feature."""
    feature_doc = paths.feature_doc(base, key.split(":")[-1])
    if not feature_doc.is_file():
        return None
    fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
    raw = str(fm.get("priority") or "").lower()
    table = (manifest.get("publish") or {}).get("priority_map") or DEFAULT_PRIORITY
    value = table.get(raw)
    return str(value) if value else None


# Default Jira issue types per level; a manifest `publish.issue_types` may override them.
ISSUE_TYPES = {"feature": "Story", "task": "Sub-task"}


def issue_types(manifest: dict) -> dict[str, str]:
    given = (manifest.get("publish") or {}).get("issue_types") or {}
    return {level: str(given.get(level) or name) for level, name in ISSUE_TYPES.items()}


def _registry_table(base: Path):
    path = base / ".metadata/id-registry.md"
    return tables.parse(path.read_text(encoding="utf-8")).table if path.is_file() else None


def _registry_cell(base: Path, key: str, column: str) -> str | None:
    table = _registry_table(base)
    value = table.get(key, column) if table and column in table.header else None
    return None if value in (None, tables.EMPTY) else value


def dependencies(base: Path, row: dict) -> list[str]:
    """Qualified IDs this item must wait for: front matter `depends_on` of a feature,
    the `Depends on:` line of a task."""
    from kitlib import progress

    scope, _, ident = row["id"].partition(":")
    if row["level"] == "task":
        try:
            _, path, _ = progress.task_file(base, ident)
            block = featdoc.task_blocks(path.read_text(encoding="utf-8")).get(ident)
        except ValueError:
            block = None
        refs = ids.find_refs(block.field_line("Depends on")) if block else []
        return sorted({f"{r.scope or scope}:{r.id}" for r in refs if r.id.startswith("TASK-")})
    path = paths.feature_doc(base, ident)
    if not path.is_file():
        return []
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    raw = fm.get("depends_on") or []
    out = set()
    for item in raw if isinstance(raw, list) else [raw]:
        dep_scope, _, dep = str(item).rpartition(":")
        if dep:
            out.add(f"{dep_scope or scope}:{dep}")
    return sorted(out)


def _item(base: Path, row: dict) -> tuple[str, str, Path, str]:
    """Title, Markdown text and home folder of one plan row, and any text that goes with it:
    a change request's task carries its CR's own text (its diagrams travel with the task)."""
    _, _, ident = row["id"].partition(":")
    if row["level"] == "task":
        feat = "FEAT-" + ident.split("-")[1]
        source = paths.cr_file(base, row["cr"]) if row.get("cr") else paths.feature_doc(base, feat)
        whole = source.read_text(encoding="utf-8")
        body = featdoc.tasks_body(whole)
        block = markdown.task_blocks(body)[ident]
        lines = body.splitlines()[block.line : block.end] if hasattr(block, "end") else []
        text = "\n".join(lines).strip() or "\n".join(
            f"{name}: {value}" for name, value in block.fields.items()
        )
        extra = frontmatter.parse(featdoc.without_tasks(whole)).body if row.get("cr") else ""
        return f"{ident} {block.title}".strip(), text, source.parent, extra
    path = paths.feature_doc(base, ident)
    if not path.is_file():
        raise PublishError(f"{row['id']}: no file to publish")
    parsed = frontmatter.parse(featdoc.for_tracker(path.read_text(encoding="utf-8")))
    return str((parsed.fm or {}).get("title") or ident), parsed.body.strip(), path.parent, ""


def item_diagrams(base: Path, row: dict) -> list[str]:
    """The diagrams (`diagrams/*.svg`) one plan row's text embeds."""
    _, text, home, extra = _item(base, row)
    found = raster.embedded(text, home, base) + raster.embedded(extra, home, base)
    return list(dict.fromkeys(f["svg"] for f in found))


def diagrams_to_publish(base: Path, scope_id: str, level: str | None, cr: str | None) -> list[str]:
    """Every diagram the items of one publish embed: their PNG twins go to the tracker, so
    ps-ship makes the missing or stale ones right before the plan (`raster.ensure`)."""
    scope, _, feat = scope_id.partition(":")
    rows: list[dict] = []
    if cr:
        found = paths.find_cr(base, cr)
        if found:
            rows = [
                {"level": "task", "id": f"{scope}:{tid}", "cr": cr}
                for tid in sorted(featdoc.task_blocks(found[1].read_text(encoding="utf-8")))
            ]
    elif level == "task":
        doc = paths.feature_doc(base, feat)
        if doc.is_file():
            rows = [
                {"level": "task", "id": f"{scope}:{tid}"}
                for tid in sorted(featdoc.task_blocks(doc.read_text(encoding="utf-8")))
            ]
    else:
        rows = [{"level": "feature", "id": scope_id}]
    out: list[str] = []
    for row in rows:
        out += item_diagrams(base, row)
    return list(dict.fromkeys(out))


def attach_rows(base: Path, rows: list[dict]) -> None:
    """Name on each row the PNG twins that go to its item; the plan hash binds them."""
    for row in rows:
        try:
            _, text, home, extra = _item(base, row)
        except (PublishError, KeyError, OSError):
            continue  # an item with no text to read has no pictures either
        ready, left = raster.attachments(text + "\n" + extra, home, base)
        if ready:
            row["attachments"] = ready
        if left:
            row["attachments_left"] = left


def content(base: Path, row: dict) -> tuple[str, str]:
    """Title and Markdown body a GitHub or GitLab issue gets for one plan row. The body ends
    with the hidden identity marker; Jira bodies are converted by the Jira tool instead.
    An embedded diagram becomes a line naming its attached PNG (`raster.for_tracker`)."""
    from kitlib import tracker as tracker_lib

    title, text, home, _ = _item(base, row)
    text = raster.for_tracker(text, home, base).strip()
    waits = ""
    if row.get("changes"):
        # What to do in full (a change task has no parent item to read it on) and the link to
        # each done item it changes, readable on every tracker.
        text = f"{text}\n\n{raster.for_tracker(change_text(base, row['cr']), home, base).strip()}"
        waits += f"\n\n{_changes_line(row, row['changes_ref'])}"
    if row.get("blocked_by"):
        # Plain text too, so every tier shows it: GitLab Free has no blocking link.
        waits += "\n\nBlocked by: " + ", ".join(row["blocked_by"]) + " (must be done first)"
    return title[:250], f"{text}{waits}\n\n{tracker_lib.marker(row['id'])}\n"


def change_text(base: Path, cr: str) -> str:
    """The Delta and its criteria, as a change request states them, for the item that carries
    the change to the team."""
    whole = paths.cr_file(base, cr).read_text(encoding="utf-8")
    parts = markdown.sections(frontmatter.parse(featdoc.without_tasks(whole)).body)
    found = [
        (name, parts[name].text.strip()) for name in ("Delta", "Delta criteria") if name in parts
    ]
    titles = {"Delta": "What changes", "Delta criteria": "New criteria"}
    out = [f"## {titles[name]}\n\n{text}" for name, text in found if text]
    early = [str(f) for f in (frontmatter.parse(whole).fm or {}).get("landed_at_accept") or []]
    if early:
        out.append(f"{', '.join(early)}: not done yet, so its own item carries this change.")
    return "\n\n".join(out)


def _changes_line(row: dict, refs: list[str]) -> str:
    return f"Changes {', '.join(refs)} ({row['cr']} of {', '.join(row['changes_of'])})"


def feat_of(row: dict) -> str:
    ident = row["id"].split(":")[-1]
    return ident if ident.startswith("FEAT-") else "FEAT-" + ident.split("-")[1]


def short_ref(found, key: str) -> str:
    """How a body names another item: `#45` in the same repository or project, else its key."""
    if found.kind != "jira" and key.startswith(f"{found.place}#"):
        return "#" + key.rpartition("#")[2]
    return key


def _milestone(base: Path, feat: str) -> str | None:
    """The tracker's own milestone name, when the project's milestone exists on the tracker
    (`workspace.py milestone add <m> --from tracker`); publish then sets it by that name."""
    from kitlib import labels

    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        return None
    name = str((frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}).get("milestone") or "")
    for entry in labels.milestones(base):
        if entry.get("name") == name.strip() and entry.get("source") == "tracker":
            return str(entry.get("tracker_name") or name)
    return None


def levels_plan(base: Path, key: str, level: str, manifest: dict) -> dict:
    """One dry-run row per requested level; nothing is written and nothing is assumed."""
    from kitlib import tracker as tracker_lib

    if level not in LEVELS:
        raise PublishError(f"unknown level: {level}; choose {', '.join(LEVELS)}")
    found = tracker_lib.of(manifest)
    if not found.configured:
        raise PublishError(
            f"no {found.kind} target set; run workspace.py tracker set --kind ... first"
        )
    overrides = (manifest.get("publish") or {}).get("issue_types") or {}
    types = {lv: tracker_lib.item_type(found, lv, overrides) for lv in LEVELS}
    column = tracker_lib.KEY_COLUMN
    rows: list[dict] = []
    # The group, the milestone and the feature's tags travel as labels; no item is created for a
    # group or a milestone.
    feat = key.split(":")[-1]
    feature_fm = {}
    if paths.feature_doc(base, feat).is_file():
        feature_fm = (
            frontmatter.parse(paths.feature_doc(base, feat).read_text(encoding="utf-8")).fm or {}
        )
    tags = feature_fm.get("tags") or []
    extra = [f"group:{paths.group_of(base, feat)}"] if paths.group_of(base, feat) else []
    if str(feature_fm.get("milestone") or "").strip():
        extra.append(f"milestone:{str(feature_fm['milestone']).strip()}")
    # A plain tag travels as `tag:<word>`; a `key:value` tag travels as itself.
    extra += [
        str(t) if ":" in str(t) else f"tag:{t}"
        for t in (tags if isinstance(tags, list) else [tags])
        if str(t).strip()
    ]
    if level == "feature":
        row = {
            "level": "feature",
            "id": key,
            "type": types["feature"],
            "action": "update" if _registry_cell(base, key, column) else "create",
            "key": _registry_cell(base, key, column),
            "parent": None,
        }
        priority = _priority(base, key, manifest) if found.kind == "jira" else None
        if priority:
            row["priority"] = priority
        milestone = _milestone(base, feat)
        if milestone:
            row["milestone"] = milestone
        rows.append(row)
    else:
        feature_file = paths.feature_doc(base, key.split(":")[-1])
        if not featdoc.has_feature_tasks(base, key.split(":")[-1]):
            raise PublishError(f"{key} has no tasks to publish")
        blocks = featdoc.task_blocks(feature_file.read_text(encoding="utf-8"))
        feature_key = _registry_cell(base, key, column)
        for tid in sorted(blocks):
            task_key = f"{key.split(':')[0]}:{tid}"
            rows.append(
                {
                    "level": "task",
                    "id": task_key,
                    "type": types["task"],
                    "action": "update" if _registry_cell(base, task_key, column) else "create",
                    "key": _registry_cell(base, task_key, column),
                    "parent": feature_key,
                    "status": markdown.task_progress(blocks[tid]),
                }
            )
    # Depends on means "complete first": each row names the published keys it waits on, so the
    # tracker shows a blocking link, never a plain relation.
    for row in rows:
        waits = dependencies(base, row)
        row["blocked_by"] = [k for k in (_registry_cell(base, d, column) for d in waits) if k]
        unpublished = [d for d in waits if not _registry_cell(base, d, column)]
        if unpublished:
            row["blocked_by_unpublished"] = unpublished
    attach_rows(base, rows)
    if found.kind != "jira":
        for row in rows:
            if row["level"] == "task" and not row["parent"]:
                raise PublishError(
                    f"{row['id']}: publish the feature first (its key is the parent)"
                )
            title, body = content(base, row)
            row.update(
                title=title,
                labels=[*tracker_lib.labels(found, row["id"], row["level"]), *extra],
                body_hash=hashing.short(hashing.text_hash(body), 12),
            )
    # A published item keeps its place: only a create is filed under a parent. An update
    # changes title, body, labels and blocking links, whatever the layout says today.
    for row in rows:
        if row["action"] == "update":
            row["parent"] = None
            row["keeps"] = "parent and place as published"
    return {
        "scope_id": key,
        "level": level,
        "group": paths.group_of(base, key.split(":")[-1]),
        "tracker": found.kind,
        "place": found.place,
        "rows": rows,
    }


def level_options(base: Path, key: str, manifest: dict) -> dict:
    """What can be published for one feature now, per level.

    The scope question is built from this, so it never offers tasks before their feature has a
    tracker key. Published items are listed with their keys; an update never moves one.
    """
    from kitlib import tracker as tracker_lib

    found = tracker_lib.of(manifest)
    column = tracker_lib.KEY_COLUMN
    feat = key.split(":")[-1]
    feature_file = paths.feature_doc(base, feat)
    tasks = (
        sorted(featdoc.task_blocks(feature_file.read_text(encoding="utf-8")))
        if feature_file.is_file()
        else []
    )
    scope = key.split(":")[0]
    feature_key = _registry_cell(base, key, column)
    task_keys = {t: _registry_cell(base, f"{scope}:{t}", column) for t in tasks}
    levels = []
    levels.append(
        {
            "level": "feature",
            "item": key,
            "action": "update" if feature_key else "create",
            "key": feature_key,
            "available": True,
        }
    )
    if tasks:
        published = sum(1 for k in task_keys.values() if k)
        levels.append(
            {
                "level": "task",
                "items": len(tasks),
                "published": published,
                "available": bool(feature_key),
                "why_not": None
                if feature_key
                else "publish the feature first: its key is the parent",
            }
        )
    notes = ["group, milestone and feature tags become labels; a feature has no parent item"]
    return {
        "scope_id": key,
        "group": paths.group_of(base, feat),
        "tracker": found.kind,
        "place": found.place,
        "configured": found.configured,
        "levels": levels,
        "notes": notes,
    }


def confirmed_levels(ctx: Context, level: str) -> dict:
    """The per-level plan with the hash a confirmation binds: the table, the bodies' hashes
    and the feature's draft hash. Recomputed from the files at every step, never stored."""
    manifest = miniyaml.loads((ctx.base / "project.yaml").read_text(encoding="utf-8"))
    levels = levels_plan(ctx.base, ctx.scope_id, level, manifest)
    levels["draft_hash"] = hashing.draft_hash(ctx.draft.read_text(encoding="utf-8"))
    levels["short_hash"] = hashing.short(hashing.text_hash(json.dumps(levels, sort_keys=True)), 8)
    return levels


def record_levels(base: Path, plan: dict, keys: dict[str, str], draft_hash: str) -> list[str]:
    """Write the local index for every published level; the remote is already done. The write is
    logged as ps-ship's, so the checkpoint that ends the command commits the registry."""
    from kitlib import fsio, rtm, writelog

    written = []
    registry = base / paths.ID_REGISTRY
    with writelog.operation(base / paths.WRITE_LOG, "ps-ship", "record", plan["scope_id"]) as op:
        for row in plan["rows"]:
            key = keys.get(row["id"])
            if not key:
                continue
            rtm.registry_upsert(
                registry,
                row["id"],
                {
                    # Kind belongs to ps-craft; ps-ship writes only its own columns.
                    "Tracker key": key,
                    "Last published draft hash": draft_hash,
                    "State": "published",
                },
                "ps-ship",
            )
            op.wrote(registry)
            written.append(f"{row['id']} → {key}")
        # Only tasks went out: the feature's RTM row keeps the key it has.
        if plan["scope_id"] in keys:
            matrix = rtm.read_table(base / paths.RTM, rtm.rtm_header())
            matrix.table.upsert(plan["scope_id"], {"Tracker [ps-ship]": keys[plan["scope_id"]]})
            fsio.atomic_write(base / paths.RTM, matrix.render())
            op.wrote(base / paths.RTM)
    return written


def changed_items(base: Path, scope: str, feat: str, cr: str) -> dict[str, str]:
    """Done feature → its tracker key, for each done feature a change request changes and that was
    published. A feature that was not done takes the new text itself, so nothing links to it."""
    from kitlib import changes

    fm = frontmatter.parse(paths.cr_file(base, cr).read_text(encoding="utf-8")).fm or {}
    early = {changes.bare(f) for f in fm.get("landed_at_accept") or []}
    keys = {
        name: _registry_cell(base, f"{scope}:{name}", "Tracker key")
        for name in changes.affected(fm, feat)
        if name not in early
    }
    return {name: key for name, key in keys.items() if key}


def change_preconditions(base: Path, feat: str, cr: str) -> list[str]:
    """What must hold before a change request's tasks go to the tracker."""
    from kitlib import changes

    errors = []
    fm, _, text = changes._read(paths.cr_file(base, cr))
    if changes.accept_state(fm, text) != "fresh":
        errors.append(f"{cr} is not accepted, or changed since it was accepted")
    if changes.tasks_state(base, feat, cr)["state"] != "confirmed":
        errors.append(f"the tasks of {cr} are not confirmed (chain.py confirm {feat} --tasks --cr)")
    scope = str(miniyaml.loads((base / "project.yaml").read_text(encoding="utf-8"))["scope"])
    if not changed_items(base, scope, feat, cr):
        errors.append(f"{feat} was never published: publish the feature itself, not a change")
    return errors


def change_plan(base: Path, scope: str, cr: str, manifest: dict) -> dict:
    """A change request's tasks as NEW tracker items, each linked to the done item of every
    feature it changes: Jira "relates to"; GitHub and GitLab a "Changes #N" line in the body and
    a comment on each original. A done item itself is never edited."""
    from kitlib import changes
    from kitlib import tracker as tracker_lib

    found = tracker_lib.of(manifest)
    if not found.configured:
        raise PublishError(
            f"no {found.kind} target set; run workspace.py tracker set --kind ... first"
        )
    feat, path = changes.locate(base, cr)
    errors = change_preconditions(base, feat, cr)
    if errors:
        raise PublishError("; ".join(errors))
    originals = changed_items(base, scope, feat, cr)
    overrides = (manifest.get("publish") or {}).get("issue_types") or {}
    kind = tracker_lib.item_type(found, "change", overrides)
    rows = []
    for tid in sorted(featdoc.task_blocks(path.read_text(encoding="utf-8"))):
        item = f"{scope}:{tid}"
        known = _registry_cell(base, item, tracker_lib.KEY_COLUMN)
        rows.append(
            {
                "level": "task",
                "id": item,
                "cr": cr,
                "type": kind,
                "action": "update" if known else "create",
                "key": known,
                "parent": None,
                "changes": list(originals.values()),
                "changes_of": list(originals),
                "changes_ref": [short_ref(found, key) for key in originals.values()],
            }
        )
    attach_rows(base, rows)
    for row in rows:
        waits = dependencies(base, row)
        row["blocked_by"] = [
            k for k in (_registry_cell(base, d, tracker_lib.KEY_COLUMN) for d in waits) if k
        ]
        if found.kind != "jira":
            title, body = content(base, row)
            row.update(
                title=title,
                labels=[*tracker_lib.labels(found, row["id"], "task"), f"cr:{cr}"],
                body_hash=hashing.short(hashing.text_hash(body), 12),
            )
    return {
        "scope_id": f"{scope}:{cr}",
        "feature": f"{scope}:{feat}",
        "level": "change",
        "group": paths.group_of(base, feat),
        "tracker": found.kind,
        "place": found.place,
        "changes": list(originals.values()),
        "rows": rows,
    }


def confirmed_change(base: Path, scope: str, cr: str) -> dict:
    """The change plan with the hash its PUBLISH line binds (the table and the CR's hash)."""
    from kitlib import changes

    manifest = miniyaml.loads((base / "project.yaml").read_text(encoding="utf-8"))
    plan = change_plan(base, scope, cr, manifest)
    plan["draft_hash"] = changes.cr_hash(paths.cr_file(base, cr).read_text(encoding="utf-8"))
    plan["short_hash"] = hashing.short(hashing.text_hash(json.dumps(plan, sort_keys=True)), 8)
    return plan


def jira_change_ops(base: Path, plan: dict, manifest: dict) -> list[jira_port.Operation]:
    """The Jira operations of a change plan: create each new task, then link it to the done
    item ("relates to"). `$created` is the key the create before it returned."""
    from kitlib import progress
    from kitlib import tracker as tracker_lib

    found = tracker_lib.of(manifest)
    ops = []
    for row in plan["rows"]:
        if row["action"] != "create":
            continue
        _, path, _ = progress.task_file(base, row["id"].split(":")[-1])
        block = featdoc.task_blocks(path.read_text(encoding="utf-8"))[row["id"].split(":")[-1]]
        text = "\n".join(f"{n}: {v}" for n, v in block.fields.items())
        text += f"\n\n{raster.for_tracker(change_text(base, row['cr']), path.parent, base).strip()}"
        text += f"\n\n{_changes_line(row, row['changes'])}"
        for png in row.get("attachments", []):
            text += f"\n\nDiagram: see attached {Path(png).name}"
        fields = {
            "project": {"key": found.place},
            "issuetype": {"name": row["type"]},
            "summary": f"{row['id'].split(':')[-1]} {block.title}".strip()[:250],
            "description": adf.md_to_adf(text),
            "labels": sorted({*tracker_lib.labels(found, row["id"], "task"), f"cr:{row['cr']}"}),
        }
        ops.append(jira_port.Operation("create", {"fields": fields}, idempotency_note=row["id"]))
        ops += [
            jira_port.Operation(
                "link",
                {
                    "payload": {
                        "type": {"name": "Relates"},
                        "inwardIssue": {"key": "$created"},
                        "outwardIssue": {"key": done},
                    }
                },
                idempotency_note="runs only after the create result supplies its key",
            )
            for done in row["changes"]
        ]
        for png in row.get("attachments", []):
            ops.append(
                jira_port.Operation(
                    "attach",
                    {"key": "$created", "path": str((base / png).resolve())},
                    idempotency_note=f"{row['id']} {png}",
                )
            )
    return ops


def apply_change_jira(
    base: Path, plan: dict, port: jira_port.Port, log: Path, report: dict | None = None
) -> dict[str, str]:
    """Run a confirmed change plan on Jira (the REST client): item → new key.

    A diagram PNG that fails to upload does not stop the run (the item exists and is
    recorded): it is listed in `report["not_attached"]` for the person to upload by hand."""
    from kitlib import writelog

    manifest = miniyaml.loads((base / "project.yaml").read_text(encoding="utf-8"))
    run = writelog.new_run_id()
    keys: dict[str, str] = {}
    created = None
    for op in jira_change_ops(base, plan, manifest):
        if op.kind == "link":
            data = json.loads(json.dumps(op.payload))
            data["payload"]["inwardIssue"]["key"] = created
            op = jira_port.Operation(op.kind, data, op.expect_updated, op.idempotency_note)
        elif op.kind == "attach":
            op = substitute(op, str(created))
        outcome = jira_port.apply_plan(
            port, jira_port.Plan([op]), log, run, plan["scope_id"], plan_hash=plan["short_hash"]
        )
        if op.kind == "attach":
            if report is not None:
                entry = f"{op.payload['key']}: {Path(op.payload['path']).name}"
                report.setdefault("attached" if outcome.ok else "not_attached", []).append(entry)
            continue
        if not outcome.ok:
            raise PublishError(f"{op.kind} stopped: {outcome.error} ({outcome.status})")
        if op.kind == "create":
            created = str(outcome.results[0].get("key"))
            keys[op.idempotency_note] = created
    return keys


def attach_jira(
    base: Path, plan: dict, keys: dict[str, str], port: jira_port.Port, log: Path
) -> dict[str, list[str]]:
    """Upload each row's diagram PNGs to its Jira item through the REST client, once the
    items exist (a session tool made them). A file already on the item with the same name and
    size is skipped, so a second publish adds only a changed picture; nothing is deleted."""
    from kitlib import writelog

    report: dict[str, list[str]] = {"attached": [], "already_there": [], "not_attached": []}
    run = writelog.new_run_id()
    for row in plan["rows"]:
        key = keys.get(row["id"]) or row.get("key")
        if not row.get("attachments") or not key:
            continue
        try:
            fields = (port.get_issue(key) or {}).get("fields") or {}
        except jira_port.JiraError as exc:
            report["not_attached"] += [
                f"{key}: {p} ({type(exc).__name__})" for p in row["attachments"]
            ]
            continue
        there = {(a.get("filename"), a.get("size")) for a in fields.get("attachment") or []}
        for png in row["attachments"]:
            path = (base / png).resolve()
            entry = f"{key}: {path.name}"
            if (path.name, path.stat().st_size) in there:
                report["already_there"].append(entry)
                continue
            op = jira_port.Operation(
                "attach", {"key": key, "path": str(path)}, idempotency_note=f"{row['id']} {png}"
            )
            outcome = jira_port.apply_plan(
                port, jira_port.Plan([op]), log, run, plan["scope_id"], plan_hash=plan["short_hash"]
            )
            report["attached" if outcome.ok else "not_attached"].append(entry)
    return {name: items for name, items in report.items() if items}


def by_hand(plan: dict, keys: dict[str, str] | None = None) -> dict[str, list[str]]:
    """Item (its key once known) → the PNG files the person adds by hand."""
    out = {}
    for row in plan["rows"]:
        if row.get("attachments"):
            out[(keys or {}).get(row["id"]) or row.get("key") or row["id"]] = row["attachments"]
    return out


def render_levels(plan: dict) -> str:
    """The per-level dry-run table shown before any confirmation."""
    where = f"{plan.get('tracker', 'jira')} {plan.get('place', '')}".strip()
    lines = [f"{plan['scope_id']} → publish {plan['level']} to {where}", ""]
    for row in plan["rows"]:
        parent = f" of {row['parent']}" if row.get("parent") else ""
        target = f" {row['key']}" if row.get("key") else ""
        kept = "; keeps its place" if row.get("keeps") else ""
        lines.append(f"{row['id']} → {row['action']}{target} ({row['type']}{parent}{kept})")
        if row.get("changes"):
            how = (
                "relates to"
                if plan.get("tracker", "jira") == "jira"
                else "Changes line + comment on"
            )
            word = "item" if len(row["changes"]) == 1 else "items"
            lines.append(f"    changes the done {word}: {how} {', '.join(row['changes'])}")
        if row.get("milestone"):
            lines.append(f"    milestone: {row['milestone']} (the tracker's own)")
        if row.get("blocked_by"):
            lines.append(f"    blocked by: {', '.join(row['blocked_by'])}")
        if row.get("blocked_by_unpublished"):
            lines.append(
                f"    waits on unpublished {', '.join(row['blocked_by_unpublished'])}: "
                "publish them first, or the link is added on a later update"
            )
        if row.get("labels"):
            lines.append(f"    labels: {', '.join(row['labels'])} · body {row['body_hash']}")
        if row.get("attachments"):
            how = (
                "upload to the issue"
                if plan.get("tracker", "jira") == "jira"
                else "by hand: drag each into a comment on the issue"
            )
            lines.append(f"    attach ({how}): {', '.join(row['attachments'])}")
        if row.get("attachments_left"):
            lines.append(
                f"    no PNG yet, not attached: {', '.join(row['attachments_left'])} "
                "(render_diagram.py png, or ps-ship makes it before the plan)"
            )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "verify"])
    parser.add_argument("--root", default=".")
    parser.add_argument("--feat", required=True)
    parser.add_argument("--scope")
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    try:
        ctx = context(Path(args.root).resolve(), args.feat, args.scope)
        errors = preconditions(ctx)
        if errors:
            raise PublishError("; ".join(errors))
        draft = featdoc.for_tracker(ctx.draft.read_text(encoding="utf-8"))
        if args.command == "verify":
            result = jira_diff.plan("", "", draft, scope_id=ctx.scope_id)
            print(
                json.dumps(
                    {
                        "confirm": confirmed(args.confirm or "", result),
                        "short_hash": result["short_hash"],
                    }
                )
            )
            return 0
        print(json.dumps({"scope_id": ctx.scope_id, "draft_hash": hashing.draft_hash(draft)}))
        return 0
    except (PublishError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
