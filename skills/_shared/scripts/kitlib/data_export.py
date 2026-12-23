"""One exporter per data kind: map what the owner skill already reads into the schema.

Every exporter is ``export_<kind>(root, scope) -> payload`` for the one project and only reads.
It returns the lists (and top-level fields) that ``dataformat.KINDS`` names for the kind;
``dataformat.write_kind`` orders, validates and writes them.
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from kitlib import (
    activity,
    chain,
    changes,
    dataformat,
    decisionlog,
    deps,
    frontmatter,
    graph,
    graph_query,
    hashing,
    history,
    identity,
    ids,
    increment,
    labels,
    lifecycle,
    markdown,
    paths,
    progress,
    purpose,
    rtm,
    schema,
    tables,
    workspace,
)
from kitlib import tracker as tracker_lib
from kitlib.dataformat import DataError, norm, norm_date, posix
from kitlib.writelog import REMOTE_SKILLS
from kitlib.writelog import read as read_write_log

RECORD_KINDS = ("q", "dec", "cr", "amendment")
SOURCE_KINDS = ("src", "snapshot")
_GATE = re.compile(r"Gate:\s*([a-z-]+)")
_SPLIT = re.compile(r"[|,;]")
ACTIVITY_MAX = 40


def _base(root: Path, scope: str) -> Path:
    return workspace.scope_dir(root, scope)


def _rel(path: Path, base: Path) -> str | None:
    try:
        return posix(path.resolve().relative_to(base.resolve()))
    except ValueError:
        return None


def _scope_of(key: str) -> str | None:
    head, sep, _ = key.partition(":")
    return head if sep and ids.is_scope(head) else None


def _in(key: str, scope: str) -> bool:
    return _scope_of(key) == scope


def _list(value: Any) -> list[str]:
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple, set)) else [value]
    return sorted({text for item in items if (text := norm(item))})


def _gate(base: Path) -> str | None:
    path = base / paths.LINT_REPORT
    if not path.is_file():
        return None
    found = _GATE.search(path.read_text(encoding="utf-8"))
    return found.group(1) if found else None


def _entities(root: Path) -> dict[str, rtm.Entity]:
    try:
        return rtm.scan(root)[0]
    except ValueError as exc:
        raise DataError(f"cannot read the spec files: {exc}") from exc


def _table(base: Path, rel: str, header: list[str]) -> list[list[str]]:
    try:
        doc = rtm.read_table(base / rel, header)
    except ValueError as exc:
        raise DataError(str(exc)) from exc
    return doc.table.rows if doc.table else []


# ---------------------------------------------------------------------------- graph


def export_graph(root: Path, scope: str) -> dict[str, Any]:
    store = graph_query.Store(root, scope)
    fresh = store.freshness()
    if fresh != "fresh":
        raise DataError(
            f"the knowledge graph is {fresh}; "
            f"run: python3 <skill>/_shared/scripts/graph.py build --cwd {root}"
        )
    nodes = []
    for node in store.nodes():
        loc, _, line = node["loc"].rpartition(":")
        if not line.isdigit():
            loc, line = node["loc"], "0"
        row: dict[str, Any] = {
            "key": node["key"],
            "kind": node["kind"],
            "status": norm(node["status"]),
            "title": dataformat.clean_text(node["title"]) or node["key"],
            "scope": _scope_of(node["key"]),
            "path": posix(loc),
            "line": int(line),
            "tracker": None,
            "aliases": sorted({a for a in node.get("aliases", "").split("|") if a}),
            "station": None,
            "condition": None,
        }
        if node["kind"] == "feat":
            shard = store.shard(node)
            lifecycle = shard.get("lifecycle") or {}
            row["tracker"] = norm(shard.get("tracker"))
            row["station"] = norm(lifecycle.get("station"))
            row["condition"] = norm(lifecycle.get("condition"))
        nodes.append(row)
    edges = [
        {
            "from": e.src,
            "rel": e.rel,
            "to": e.dst,
            "class": e.cls,
            "file": posix(e.file),
            "line": e.line,
            "resolution": norm(e.res),
        }
        for e in store.edges("out")
    ]
    nodes.sort(key=lambda r: r["key"])
    edges.sort(
        key=lambda r: (
            r["from"],
            r["rel"],
            r["to"],
            r["class"],
            r["file"] or "",
            r["line"],
            r["resolution"] or "",
        )
    )
    return {"nodes": nodes, "edges": edges}


# ---------------------------------------------------------------------------- features


def _status_module():
    scripts = Path(__file__).resolve().parent.parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    try:
        import status  # noqa: PLC0415
    except ImportError as exc:  # a skill that does not ship the status capability
        raise DataError("features.json needs the status capability (ps-start ships it)") from exc
    return status


def _pulled(base: Path) -> dict[str, dict]:
    """The last tracker status pull of one project: bare ID → {key, tracker, local}."""
    items = tracker_lib.read_pulled(base).get("items") or {}
    return {
        str(ident).split(":")[-1]: entry
        for ident, entry in items.items()
        if isinstance(entry, dict)
    }


def _tracker_update(base: Path, key: str, path: Path | None) -> bool:
    """Published, and the feature text changed since: its tracker item needs an update. The item
    of a done feature stays as it was delivered: a change to it went out as items of its own."""
    published = lifecycle.publication(base, key)
    if not published["published"] or path is None or not path.is_file():
        return False
    if increment.is_done(base, path.stem):
        return False
    return hashing.draft_hash(path.read_text(encoding="utf-8")) != published["hash"]


def _tracker_keys(base: Path) -> dict[str, str]:
    """Bare ID → tracker key, from the ID registry (ps-ship writes it when it publishes)."""
    columns = list(schema.REGISTRY_COLUMNS)
    out = {}
    for row in _table(base, paths.ID_REGISTRY, columns):
        key = norm(row[columns.index("Tracker key")])
        if key:
            out[row[0].split(":")[-1]] = key
    return out


def export_features(root: Path, scope: str) -> dict[str, Any]:
    status = _status_module()
    report = status.build_report(root, [scope], today=date(2000, 1, 1))
    entities = _entities(root)
    rows = []
    base = _base(root, scope)
    lanes = chain.status(base)["groups"]
    pulled_all = _pulled(base)
    for item in report["features"]:
        key = item["id"]
        entity = entities.get(key)
        fm = entity.fm if entity else {}
        feat = key.split(":", 1)[1]
        group = paths.group_of(base, feat)
        chain_row = chain.feature_state(base, feat)
        lane = next((g for g in lanes if g["group"] == group), None)
        pulled = pulled_all.get(feat) or {}
        rows.append(
            {
                "group": group,
                "groupOrder": lanes.index(lane) + 1 if lane else 0,
                "groupGoal": norm(dataformat.clean_text(lane.get("goal") or "")) if lane else None,
                "groupRound": lane["round"] if lane else None,
                "milestone": norm(str(fm.get("milestone") or "").strip() or None),
                "tags": _list(fm.get("tags")),
                "dependsOn": [
                    d if ":" in d else f"{scope}:{d}" for d in _list(fm.get("depends_on"))
                ],
                # What still holds it back, here or in another project (kitlib/deps.py):
                # `done:API:FEAT-003` waits for it to be done.
                # Sorted: the console's data contract requires every list to be ordered.
                "waitsFor": sorted(
                    f"done:{d.key}"
                    for d in deps.of_feature(root, scope, feat)
                    if deps.unmet(root, d)
                ),
                "featureState": chain_row["feature"]["state"],
                "tasksState": chain_row["tasks"]["state"],
                "id": key,
                "scope": scope,
                "title": dataformat.clean_text(fm.get("title") or key),
                "state": str(item["state"]),
                "station": norm(item["station"]),
                "condition": norm(item["condition"]),
                "blockers": _list(item["blockers"]),
                "tracker": norm(item["tracker"]),
                "trackerStatus": norm(pulled.get("tracker")),
                "trackerUpdate": _tracker_update(base, key, entity.path if entity else None),
                "openQuestions": _list(item["open_questions"]),
                "acceptedBy": norm(identity.words(fm.get("confirmed_by")) or None),
                "tasksConfirmedBy": norm(identity.words(chain_row["tasks"].get("by")) or None),
                "updated": norm_date(fm.get("updated")),
                "path": _rel(entity.path, base) if entity else None,
                "line": 1,
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {
        "rows": rows,
        "ideas": _ideas(root, scope, entities),
        "changes": _changes(root, scope),
    }


def _changes(root: Path, scope: str) -> list[dict]:
    """Every nested change request with its own stage, accept and tasks state."""
    out = []
    base = _base(root, scope)
    for feat, found in changes.all_states(base).items():
        for item in found:
            out.append(
                {
                    "id": f"{scope}:{item['id']}",
                    "feature": f"{scope}:{feat}",
                    "features": [f"{scope}:{f}" for f in item["features"]],
                    "scope": scope,
                    "title": dataformat.clean_text(item["title"]),
                    "status": norm(item["status"]),
                    "stage": item["stage"],
                    "acceptState": item["accept"]["state"],
                    "acceptedBy": norm(identity.words(item["accept"]["by"]) or None),
                    "tasksState": item["tasks"]["state"],
                    "tasksConfirmedBy": norm(identity.words(item["tasks"]["by"]) or None),
                    "taskCount": item["tasks"]["tasks"],
                    "doneTasks": item["done_tasks"],
                    "criteria": sorted(item["criteria"]),
                    "changes": [f"{scope}:{c}" for c in item["changes"]],
                    "mustNotChange": sorted(item["must_not_change"]),
                    "tasks": sorted(
                        f"{scope}:{t}" for t in changes.task_blocks(base, feat, item["id"])
                    ),
                    "blockers": sorted(dataformat.clean_text(b) for b in item["blockers"]),
                    "next": norm(dataformat.clean_text(item["next"])),
                    "created": norm_date(item["created"]),
                    "path": item["path"],
                    "line": 1,
                }
            )
    out.sort(key=lambda r: r["id"])
    return out


def _ideas(root: Path, scope: str, entities: dict[str, rtm.Entity]) -> list[dict]:
    """Each idea brief: its agreement, whether it can be agreed, its slices and features."""
    out = []
    base = _base(root, scope)
    depth = workspace.governance(root, scope)["depth"]
    folder = base / paths.IDEAS
    for path in sorted(folder.glob("IDEA-*.md")) if folder.is_dir() else []:
        idea = path.stem
        try:
            fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
            agreement = purpose.status(base, idea)
            errors, _ = purpose.check(base, idea, depth)
        except ValueError:
            continue
        shaped = sorted(
            e.key
            for e in entities.values()
            if e.kind == "feature"
            and e.key.startswith(scope + ":")
            and idea in _list(e.fm.get("idea"))
            and not e.withdrawn
        )
        out.append(
            {
                "id": f"{scope}:{idea}",
                "scope": scope,
                "title": dataformat.clean_text(fm.get("title") or idea),
                "status": norm(fm.get("status")),
                "agreement": agreement if agreement in ("none", "fresh", "stale") else "none",
                "ready": not errors,
                "slices": _slices(path),
                "features": shaped,
                "updated": norm_date(fm.get("updated")),
                "path": _rel(path, base),
            }
        )
    return sorted(out, key=lambda r: r["id"])


def _slices(path: Path) -> int:
    """Rows of the brief's Proposed slices table, placeholders left out."""
    body = frontmatter.parse(path.read_text(encoding="utf-8")).body
    section = markdown.sections(body).get("Proposed slices")
    if section is None:
        return 0
    doc = tables.parse("\n".join(line for _, line in section.lines))
    rows = doc.table.rows if doc.table else []
    return sum(1 for row in rows if row and row[0].strip() and not row[0].strip().startswith("<"))


# ---------------------------------------------------------------------------- project


def export_project(root: Path, scope: str) -> dict[str, Any]:
    """The one project this console shows: its name, tracker and counts, with its groups in
    work order and its milestones in delivery order."""
    base = _base(root, scope)
    manifest_file = base / workspace.FLAT_MANIFEST
    manifest = workspace.load(manifest_file) if manifest_file.is_file() else {}
    mine = [
        e for e in _entities(root).values() if e.key.startswith(scope + ":") and not e.withdrawn
    ]

    def count(*kinds: str) -> int:
        return sum(1 for e in mine if e.kind in kinds)

    found = tracker_lib.of(manifest)
    work = chain.status(base)
    groups = [
        {
            "name": lane["group"],
            "order": order,
            "goal": norm(dataformat.clean_text(lane.get("goal") or "")),
            "round": lane["round"],
            "current": lane["group"] == work["current"],
            "features": len(lane["features"]),
        }
        for order, lane in enumerate(work["groups"], 1)
    ]
    milestones = []
    current_milestone = None
    for order, item in enumerate([m for m in labels.summary(base) if m.get("name")], 1):
        current_milestone = item["name"] if item["current"] else current_milestone
        milestones.append(
            {
                "name": item["name"],
                "order": order,
                "goal": norm(dataformat.clean_text(item.get("goal") or "")),
                "due": item.get("due") or None,
                "current": item["current"],
                "features": len(item["features"]),
                "done": item["done"],
            }
        )
    return {
        "name": dataformat.clean_text(manifest.get("name") or scope),
        "trackerKind": found.kind,
        "trackerPlace": norm(found.place if found.configured else None),
        "trackerSynced": norm_date(tracker_lib.read_pulled(base).get("synced")),
        "currentGroup": work["current"],
        "currentMilestone": current_milestone,
        "features": count("feature"),
        "acs": count("ac"),
        "tasks": count("task"),
        "records": count(*RECORD_KINDS) + len(_brief_decisions(root, scope, _entities(root))),
        "sources": count(*SOURCE_KINDS),
        "gate": _gate(base),
        "groups": groups,
        "milestones": milestones,
    }


# ---------------------------------------------------------------------------- spec records


def _task_places(base: Path, feat: str) -> dict[str, dict[str, str | None]]:
    """Per task of one feature: why it is blocked and who set its status."""
    out: dict[str, dict[str, str | None]] = {}
    for tid, block in progress.task_blocks(base, feat).items():
        out[tid] = {
            "blockedBecause": norm(block.field_line("Blocked because")),
            "statusBy": norm(block.field_line("Status by")),
        }
    return out


def export_tasks(root: Path, scope: str) -> dict[str, Any]:
    rows = []
    places: dict[str, dict[str, dict[str, str | None]]] = {}
    base = _base(root, scope)
    keys = _tracker_keys(base)
    pulled = _pulled(base)
    for entity in _entities(root).values():
        if entity.kind != "task" or not _in(entity.key, scope):
            continue
        tid = entity.key.split(":", 1)[1]
        feat = (entity.parent or "").split(":")[-1]
        where = f"{scope}:{feat}"
        if feat and where not in places:
            places[where] = _task_places(base, feat)
        place = places.get(where, {}).get(tid, {})
        rows.append(
            {
                "id": entity.key,
                "feature": entity.parent or "",
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": "withdrawn" if entity.withdrawn else "active",
                "progress": norm(entity.fm.get("progress")) or "not-started",
                "traces": sorted(entity.refs - {entity.parent or ""}),
                "path": _rel(entity.path, base),
                "line": int(entity.fm.get("line") or 0),
                "trackerKey": keys.get(tid) or norm((pulled.get(tid) or {}).get("key")),
                "trackerStatus": norm((pulled.get(tid) or {}).get("tracker")),
                "blockedBecause": place.get("blockedBecause"),
                "statusBy": place.get("statusBy"),
                "change": None,
            }
        )
    rows += _change_task_rows(root, scope, keys, pulled)
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def _change_task_rows(
    root: Path, scope: str, keys: dict[str, str], pulled: dict[str, dict]
) -> list[dict]:
    """The tasks of nested change requests, as rows of the feature they belong to."""
    base = _base(root, scope)
    out = []
    for path in paths.nested_cr_files(base):
        cr = path.stem
        found = paths.find_cr(base, cr)
        if found is None:
            continue
        feat = found[0]
        for tid, block in changes.task_blocks(base, feat, cr).items():
            out.append(
                {
                    "id": f"{scope}:{tid}",
                    "feature": f"{scope}:{feat}",
                    "scope": scope,
                    "title": dataformat.clean_text(block.title or tid),
                    "status": "active",
                    "progress": markdown.task_progress(block),
                    "traces": sorted(
                        f"{scope}:{r}" for r in changes.refs(block.field_line("Traces to"), cr)
                    ),
                    "path": _rel(path, base),
                    "line": block.line,
                    "trackerKey": keys.get(tid) or norm((pulled.get(tid) or {}).get("key")),
                    "trackerStatus": norm((pulled.get(tid) or {}).get("tracker")),
                    "blockedBecause": norm(block.field_line("Blocked because")),
                    "statusBy": norm(block.field_line("Status by")),
                    "change": f"{scope}:{cr}",
                }
            )
    return out


def _pending_decisions(root: Path, scope: str) -> dict[str, set[str]]:
    """Accepted decision → the features (qualified) that have not taken it in yet."""
    out: dict[str, set[str]] = {}
    base = _base(root, scope)
    for lane in chain.status(base)["groups"]:
        for feat, state in lane["features"].items():
            for layer in ("feature", "tasks"):
                for dec in state[layer].get("pending") or []:
                    out.setdefault(f"{scope}:{dec}", set()).add(f"{scope}:{feat}")
    return out


def export_records(root: Path, scope: str) -> dict[str, Any]:
    rows = []
    pending = _pending_decisions(root, scope)
    for entity in _entities(root).values():
        if entity.kind not in RECORD_KINDS or not _in(entity.key, scope):
            continue
        question = entity.kind == "q"
        rows.append(
            {
                "id": entity.key,
                "kind": entity.kind,
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": norm(entity.fm.get("status")),
                "affects": sorted(graph.declared_affects(entity.fm, scope)),
                "updated": norm_date(entity.fm.get("updated")),
                "path": _rel(entity.path, _base(root, scope)),
                "line": 1,
                "created": norm_date(entity.fm.get("created")),
                "blocking": question and graph.is_blocking(entity.fm),
                "stage": norm(entity.fm.get("stage", "spec")) if question else None,
                "pendingIn": sorted(pending.get(entity.key, ())),
            }
        )
    rows.extend(_brief_decisions(root, scope, _entities(root)))
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def _brief_decisions(root: Path, scope: str, entities: dict[str, rtm.Entity]) -> list[dict]:
    """Each row of an idea brief's Decisions table, as an accepted decision record that reaches
    the idea and the features shaped from it. Its ID is the brief's with the row number."""
    base = _base(root, scope)
    folder = base / paths.IDEAS
    out = []
    for path in sorted(folder.glob("IDEA-*.md")) if folder.is_dir() else []:
        idea = path.stem
        decided = decisionlog.rows(path.read_text(encoding="utf-8"))
        if not decided:
            continue
        shaped = sorted(
            e.key
            for e in entities.values()
            if e.kind == "feature"
            and e.key.startswith(scope + ":")
            and idea in _list(e.fm.get("idea"))
            and not e.withdrawn
        )
        for row in decided:
            out.append(
                {
                    "id": f"{scope}:{idea}.D{row.number}",
                    "kind": "dec",
                    "scope": scope,
                    "title": dataformat.clean_text(f"{row.question} {row.answer}"),
                    "status": "accepted",
                    "affects": sorted({f"{scope}:{idea}", *shaped}),
                    "updated": norm_date(row.date),
                    "path": _rel(path, base),
                    "line": row.line,
                    "created": norm_date(row.date),
                    "blocking": False,
                    "stage": None,
                    "pendingIn": [],
                }
            )
    return out


def export_sources(root: Path, scope: str) -> dict[str, Any]:
    rows = []
    for entity in _entities(root).values():
        if entity.kind not in SOURCE_KINDS or not _in(entity.key, scope):
            continue
        rows.append(
            {
                "id": entity.key,
                "kind": entity.kind,
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": norm(entity.fm.get("status")),
                "fetchedAt": norm_date(entity.fm.get("fetched_at", entity.fm.get("updated"))),
                "path": _rel(entity.path, _base(root, scope)),
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


# ---------------------------------------------------------------------------- tables


def export_registry(root: Path, scope: str) -> dict[str, Any]:
    columns = list(schema.REGISTRY_COLUMNS)

    def cell(row: list[str], name: str) -> str | None:
        return norm(row[columns.index(name)])

    rows = []
    for row in _table(_base(root, scope), paths.ID_REGISTRY, columns):
        try:
            key = rtm.qualify(row[0], scope)
        except ValueError:
            key = f"{scope}:{row[0]}"
        rows.append(
            {
                "id": key,
                "scope": scope,
                "kind": cell(row, "Kind"),
                "trackerKey": cell(row, "Tracker key"),
                "confluenceId": cell(row, "Confluence id"),
                "label": cell(row, "Label"),
                "state": cell(row, "State"),
                "title": cell(row, "Title"),
                "aliases": _list(_SPLIT.split(row[columns.index("Aliases")])),
                "sourceRef": cell(row, "Source ref"),
                "lastSnapshot": cell(row, "Last snapshot"),
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def export_rtm(root: Path, scope: str) -> dict[str, Any]:
    names = (
        "bo",
        "brNfr",
        "featureDraft",
        "tracker",
        "trackerStatus",
        "signoff",
    )
    rows = []
    for row in _table(_base(root, scope), paths.RTM, rtm.rtm_header()):
        try:
            key = rtm.qualify(row[0], scope)
        except ValueError:
            key = f"{scope}:{row[0]}"
        rows.append(
            {"id": key, "scope": scope} | {name: norm(row[i + 1]) for i, name in enumerate(names)}
        )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def export_quality(root: Path, scope: str) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    gates: list[str] = []
    base = _base(root, scope)
    path = base / paths.LINT_REPORT
    gate = _gate(base)
    if gate:
        gates.append(f"{scope}:{gate}")
    table = tables.parse(path.read_text(encoding="utf-8")).table if path.is_file() else None
    header = table.header if table is not None else []

    def col(name: str, _header=header) -> int:
        return _header.index(name) if name in _header else -1

    for row in table.rows if table is not None else []:
        if "Severity" in header:
            waiver = col("Waiver")
            findings.append(
                {
                    "scope": scope,
                    "rule": dataformat.clean_text(row[0]),
                    "severity": norm(row[col("Severity")]),
                    "subject": norm(row[col("Subject")]) if col("Subject") >= 0 else None,
                    "location": norm(row[col("Location")]) if col("Location") >= 0 else None,
                    "waived": bool(waiver >= 0 and norm(row[waiver])),
                }
            )
        elif len(row) > 1:
            try:
                key = rtm.qualify(row[0], scope)
            except ValueError:
                key = f"{scope}:{row[0]}"
            results.append({"scope": scope, "id": key, "result": norm(row[1])})
    results.sort(key=lambda r: (r["scope"], r["id"]))
    findings.sort(key=lambda r: (r["scope"], r["rule"], r["subject"] or "", r["location"] or ""))
    return {"results": results, "findings": findings, "gates": sorted(gates)}


# ---------------------------------------------------------------------------- activity

# A write-log action, as words a person reads ("q-answer" → "answered").
VERBS = {
    "q-new": "asked",
    "q-answer": "answered",
    "q-stage": "moved",
    "q-withdraw": "withdrew",
    "dec-new": "decided",
    "cr-new": "opened",
    "amendment-new": "amended",
    "change-nested": "opened a change request on",
    "change-in-place": "opened a change request on",
    "accept-change": "accepted the change request",
    "change": "requested a change to",
    "cr-accept": "accepted the change request",
    "cr-tasks-confirm": "confirmed the tasks of",
    "status": "set the status of",
    "feature-accept": "accepted",
    "tasks-confirm": "confirmed the tasks of",
    "dec-apply": "applied",
    "create": "published",
    "update": "updated in the tracker",
    "link": "linked in the tracker",
}


def _verb(action: str) -> str:
    return VERBS.get(action, action.replace("-", " "))


def _item(scope: str, value: object) -> str | None:
    key = norm(value)
    return key if key and _scope_of(key) else None


def _text(value: object, limit: int) -> str | None:
    text = dataformat.clean_text(value or "", limit) if value else ""
    return text or None


def export_activity(root: Path, scope: str) -> dict[str, Any]:
    """Who did what lately, and which agent works on what.

    The notes come from the activity log (kitlib/activity.py): changes every writing script
    leaves, the person's console actions ("you") and the agents' own "working" and "done"
    notes. A tracker write that failed or never finished comes from the write log, where
    ps-ship records each one with its outcome; a write that went through already left a note.
    """
    rows: list[dict[str, Any]] = []
    agents: list[dict[str, Any]] = []
    base = _base(root, scope)
    notes = activity.read(base, 2 * activity.KEEP)
    mine: list[dict[str, Any]] = []
    for note in notes:
        mark = note.get("mark") if note.get("mark") in activity.MARKS else "change"
        step = note.get("step") if note.get("step") in activity.STEPS else None
        row = {
            "at": dataformat.clean_text(note.get("at") or "", 40),
            "scope": scope,
            "who": dataformat.clean_text(note.get("who") or "agent", 40),
            "user": _text(note.get("user"), 40),
            "name": _text(note.get("name"), 60),
            "skill": _text(note.get("skill"), 40),
            "verb": dataformat.clean_text(note.get("verb") or "updated", 60),
            "item": _item(scope, note.get("item")),
            "step": step,
            "mark": mark,
            "doing": _text(note.get("doing"), 80),
            "outcome": "ok",
        }
        mine.append(row)
    for agent in activity.agents(notes):
        agents.append(
            {
                "who": dataformat.clean_text(agent["who"], 40),
                "scope": scope,
                "item": _item(scope, agent.get("item")),
                "skill": _text(agent.get("skill"), 40),
                "doing": _text(agent.get("doing"), 80),
                "since": agent["since"],
                "last": agent["last"],
                "lastVerb": dataformat.clean_text(agent["lastVerb"], 60),
                "lastItem": _item(scope, agent.get("lastItem")),
            }
        )
    entries = read_write_log(base / paths.WRITE_LOG)
    ended = {(e.run, e.op): e for e in entries if e.kind == "RESULT"}
    for entry in entries:
        if entry.kind != "INTENT" or len(entry.fields) < 3:
            continue
        skill, action, target = entry.fields[:3]
        if skill not in REMOTE_SKILLS:
            continue
        done = ended.get((entry.run, entry.op))
        outcome = "pending" if done is None else "error" if done.fields[:1] == ["error"] else "ok"
        if outcome == "ok":
            continue
        item = target if ":" in target else f"{scope}:{target}"
        mine.append(
            {
                "at": entry.stamp,
                "scope": scope,
                "who": "agent",
                "user": None,
                "name": None,
                "skill": dataformat.clean_text(skill, 40),
                "verb": _verb(action),
                "item": item if ids.find_refs(item) else None,
                "step": "publish",
                "mark": "change",
                "doing": None,
                "outcome": outcome,
            }
        )
    mine.sort(key=lambda r: r["at"], reverse=True)
    rows += mine[:ACTIVITY_MAX]
    rows.sort(key=lambda r: (r["at"], r["scope"]), reverse=True)
    agents.sort(key=lambda r: (r["last"], r["who"]), reverse=True)
    return {
        "rows": rows[:ACTIVITY_MAX],
        "agents": agents,
        "history": _history(root, scope),
    }


def _history(root: Path, scope: str) -> list[dict[str, Any]]:
    """Every line of every spec file's history (kitlib/history.py), newest first."""
    out: list[dict[str, Any]] = []
    for row in history.rows(_base(root, scope), scope):
        e = row["entry"]
        action = e.get("action")
        if action not in dataformat.HISTORY_ACTIONS:
            continue
        out.append(
            {
                "scope": scope,
                "item": row["item"],
                "feature": row["feature"],
                "kind": row["kind"],
                "file": row["file"],
                "at": dataformat.clean_text(e.get("at") or "", 40),
                "action": action,
                "user": _text(e.get("user"), 40),
                "name": _text(e.get("name"), 60),
                "via": _text(e.get("via"), 40),
                "verb": _text(e.get("verb"), 60),
                "script": _text(e.get("script"), 40),
                "target": _item(scope, e.get("target")),
                "before": _text(e.get("before"), 40),
                "after": _text(e.get("after"), 40),
                "from": _text(e.get("from"), 200),
                "commit": _text(e.get("commit"), 40),
                "detected": bool(e.get("detected")),
                "backfilled": bool(e.get("backfilled")),
                "unconfirmed": bool(e.get("unconfirmed")),
            }
        )
    out.sort(key=lambda r: (r["at"], r["scope"], r["file"]), reverse=True)
    return out
