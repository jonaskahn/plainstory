#!/usr/bin/env python3
"""Everything the project already holds about one item, in one read-only answer.

    explain.py pack <ref>          the item, where it stands, the next step and who takes it,
                                   what helps (objective, rules, decisions, questions, sources),
                                   what a change reaches, and what is missing
    explain.py search <words>...   spec files whose text holds every word, when no ID, alias
                                   or title names the item

<ref> is an ID (FEAT-004, AC-004-2, TASK-004-1, BR-002, Q-003, DEC-001, CR-001), a group, an
alias, a tracker key (`tracker:PROJ-12`) or a title fragment. A name that fits several items
lists them and exits 3; it never picks one. Writes no feature, record, board or tracker item: at
most it rebuilds the derived graph under `.metadata/generated/` when it is stale.

Common: --cwd <project> [--scope S] [--format text|json].
Exit codes: 0 ok, 2 usage or no project here, 3 unknown or ambiguous name (candidates are
listed).
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(
        f"error: shared library missing at {_shared}/kitlib; "
        "reinstall this skill from a zip that includes its _shared folder"
    )
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

import argparse  # noqa: E402
import json  # noqa: E402
from typing import Any  # noqa: E402

from kitlib import (  # noqa: E402
    graph,
    graph_query,
    increment,
    paths,
    recap,
    text_rules,
    tracker,
    workspace,
)

EXIT_ERROR, EXIT_ASK = 2, 3
SEARCH_LIMIT, SEARCH_FILES, SEARCH_BYTES = 10, 2000, 1_000_000
SEARCH_FOLDERS = ("features", "questions", "decisions", "changes", "analysis")

# What each station waits for: the skill that takes it, the step, and what the person says.
STATION_NEXT = {
    "shape": ("ps-craft", "shape the idea and split it into features", "continue"),
    "spec": ("ps-craft", "write or finish the feature", "continue with {feat}"),
    "review": ("ps-craft", "review the feature, then accept it", "review {feat}"),
    "tasks": ("ps-craft", "write and confirm the feature's tasks", "write the tasks of {feat}"),
    "publish": ("ps-ship", "publish it to the tracker", "publish {feat}"),
}
ROLE_ORDER = (
    "objective",
    "rule",
    "decision",
    "question",
    "change-request",
    "amendment",
    "source",
    "snapshot",
    "idea",
    "diagram",
    "artifact",
)


class Ask(Exception):
    """The name fits no item, or several: the caller lists the candidates."""

    def __init__(self, message: str, options: list[str]) -> None:
        super().__init__(message)
        self.options = options


def _open(cwd: Path, scope: str | None):
    root = workspace.find_root(cwd)
    if root is None:
        raise ValueError("no project here; run /ps-start first")
    if scope is None:
        scope = workspace.resolve(root, None, None, cwd)
    workspace.resolve(root, scope, None, cwd)
    return root, scope, workspace.scope_dir(root, scope)


def _fresh_store(root: Path, scope: str) -> tuple[graph_query.Store, bool]:
    store = graph_query.Store(root, scope)
    if store.freshness() == "fresh":
        return store, False
    graph.build(root, scope)
    return graph_query.Store(root, scope), True


def _bare(key: str) -> str:
    return key.split(":", 1)[1] if ":" in key else key


# ---- search: plain words inside the spec files ---------------------------------------------


def _owner_of(rel: str) -> str:
    for part in rel.split("/"):
        if part.startswith(("FEAT-", "CR-", "Q-", "DEC-", "BO-", "BR-", "NFR-", "IDEA-")):
            return part.split(".")[0].split("--")[0]
    return "-"


def _spec_files(base: Path):
    seen = 0
    for folder in SEARCH_FOLDERS:
        for path in sorted((base / folder).rglob("*.md")):
            if path.is_symlink() or paths.is_view(path, base):
                continue
            seen += 1
            if seen > SEARCH_FILES:
                return
            if path.stat().st_size <= SEARCH_BYTES:
                yield path


def search(base: Path, words: list[str], limit: int = SEARCH_LIMIT) -> list[dict[str, Any]]:
    needles = [w.casefold() for w in words if w.strip()]
    if not needles:
        raise ValueError("give at least one word to search for")
    hits = []
    for path in _spec_files(base):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        low = [line.casefold() for line in lines]
        whole = "\n".join(low)
        if not all(n in whole for n in needles):
            continue
        first = next((i for i, line in enumerate(low) if needles[0] in line), 0)
        rel = path.relative_to(base).as_posix()
        hits.append(
            {
                "item": _owner_of(rel),
                "file": f"{rel}:{first + 1}",
                "count": sum(line.count(n) for line in low for n in needles),
                "line": lines[first].strip()[:160] if lines else "",
            }
        )
    hits.sort(key=lambda h: (-h["count"], h["file"]))
    return hits[:limit]


# ---- pack: one item and everything the project knows about it ------------------------------


def _resolve(store: graph_query.Store, base: Path, ref: str) -> str:
    try:
        return store.resolve(ref, fuzzy=True)
    except graph_query.QueryError as exc:
        if exc.options:
            raise Ask(str(exc), exc.options) from exc
        found = search(base, ref.split())
        options = [f"{h['item']}  {h['file']}  {h['line']}" for h in found]
        raise Ask(f"no item is known as: {ref}", options) from exc


def _features_of(store: graph_query.Store, key: str) -> list[str]:
    node = store.node(key)
    if node and node["kind"] == "feat":
        return [key]
    incoming = store.edges_for({key}, "in")
    if ":group/" in key:
        return sorted(e.src for e in incoming if e.rel == "member_of")
    parents = {e.src for e in incoming if e.rel in ("has_ac", "has_task", "published_as")}
    parents = {_parent(store, p) for p in parents}
    if parents:
        return sorted(parents)
    affected = {
        e.dst for e in store.edges_for({key}, "out") if e.rel == "affects" and ":FEAT-" in e.dst
    }
    return sorted(affected | set(graph_query.impact(store, key)["features"]))


def _parent(store: graph_query.Store, key: str) -> str:
    """The feature that holds a task (a tracker key can belong to either)."""
    if ":FEAT-" in key:
        return key
    return next((e.src for e in store.edges_for({key}, "in") if e.rel == "has_task"), key)


def _related(store: graph_query.Store, base: Path, feat: str) -> dict[str, list[str]]:
    """What helps, by kind. A rule with no file of its own is shown as the feature states it."""
    text = _read(paths.feature_doc(base, _bare(feat)))
    rules = list(text_rules.rule_texts(text).values())
    out: dict[str, list[str]] = {"rule": rules} if rules else {}
    for line in graph_query.context(store, feat, False, 0):
        role, _, rest = line.partition(": ")
        if role in ("self", "feature", "group"):
            continue
        key, _, loc = rest.partition(" ")
        if loc == "UNRESOLVED":
            continue  # the gaps name it
        loc = loc.split(" hash=")[0]
        out.setdefault(role, []).append(f"{_bare(key)} @ {loc}" if loc else _bare(key))
    ordered = [role for role in ROLE_ORDER if role in out]
    return {role: out[role] for role in [*ordered, *(r for r in out if r not in ordered)]}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _stated_rules(base: Path) -> set[str]:
    """Rules some feature states in its own text: that line defines them."""
    docs = (p for p in (base / "features").rglob("*.md") if not paths.is_view(p, base))
    return {rule for doc in docs for rule in text_rules.rule_texts(_read(doc))}


def _on_tracker(base: Path, bare: str) -> dict[str, Any]:
    """The feature's key, and what each item said at the last status sync."""
    pulled = tracker.pulled_of(base, bare)
    return {
        "key": increment.tracker_key(base, bare),
        "last_sync": tracker.read_pulled(base).get("synced") if pulled else None,
        "statuses": {ident: entry.get("tracker") for ident, entry in sorted(pulled.items())},
    }


def _change_step(base: Path, bare: str) -> dict[str, str] | None:
    try:
        route = increment.route(base, bare)
    except ValueError:
        return None
    if route == "edit":
        return None
    if route == "in-place":
        what = f"to change it: edit {bare} itself, then accept it again; it is not done yet"
    else:
        why = "; ".join(increment.touched(base, bare))
        what = f"to change it: open a change request, and {bare} stays as it is ({why})"
    return {"skill": "ps-craft", "what": what, "say": f"change {bare}: <what changes>"}


def _next(
    base: Path, bare: str, life: dict[str, Any], on: dict[str, Any], configured: bool
) -> list[dict]:
    steps: list[dict[str, str]] = []

    def add(skill: str, what: str, say: str = "") -> None:
        steps.append({"skill": skill, "what": what, "say": say})

    for q in life.get("blocked_by_q") or []:
        add("ps-craft", f"answer {_bare(q)} first: it holds {bare}", f"{_bare(q)}: <your answer>")
    for blocker in life.get("blockers") or []:
        add("-", f"clear the blocker: {blocker}")
    station = life.get("station", "")
    if station in STATION_NEXT:
        skill, what, say = STATION_NEXT[station]
        add(skill, what, say.format(feat=bare))
    elif station == "deliver" and not increment.is_done(base, bare):
        if on["key"]:
            add("ps-ship", "bring the statuses in from the tracker", f"sync the status of {bare}")
        elif configured:
            add("ps-ship", "publish it to the tracker", f"publish {bare}")
        add("ps-ship", "say where the work stands", f"{bare} is done")
    change = _change_step(base, bare)
    return [*steps, change] if change else steps


def _gaps(
    store: graph_query.Store, base: Path, feat: str, life: dict[str, Any], rec: dict[str, Any]
) -> list[dict[str, str]]:
    bare = _bare(feat)
    gaps: list[dict[str, str]] = []

    def add(what: str, fix: str) -> None:
        gaps.append({"what": what, "fix": fix})

    if rec.get("feature_document") is None:
        add(f"{bare} is reserved but not written", f"ps-craft writes {bare}")
        return gaps
    for q, state in sorted((rec.get("questions") or {}).items()):
        if state in ("open", "missing"):
            add(f"question {q} is {state}", "answer it, here or in the console")
    if life.get("approval") in ("stale", "invalidated"):
        add(f"the accept of {bare} no longer holds: its text changed", f"review {bare} again")
    if not (rec.get("feature_document") or {}).get("criteria"):
        add(f"{bare} has no acceptance criteria", "ps-craft adds them")
    if rec.get("status", "") in increment.ACCEPTED and not rec.get("tasks"):
        add(f"{bare} is accepted but has no tasks", "ps-craft writes the tasks")
    unknown = [e for e in store.edges_for({feat}, "out") if e.res == "unresolved"]
    stated = _stated_rules(base) if unknown else set()
    for edge in unknown:
        if _bare(edge.dst) not in stated:
            add(
                f"it names {_bare(edge.dst)}, which is nowhere in the project",
                f"correct {edge.file}:{edge.line} or write {_bare(edge.dst)}",
            )
    if recap.brief_state(paths.feature_doc(base, bare)) in ("missing", "stale"):
        add(f"{bare} has no up-to-date short summary", "ps-craft writes it with the next change")
    return gaps


def _state(base: Path, feat: str, life: dict, rec: dict, on: dict) -> dict[str, Any]:
    skipped = ("questions", "layers")
    counts = {
        name: value
        for name, value in (rec.get("feature_document") or {}).items()
        if name not in skipped and value not in ([], "", None)
    }
    return {
        "station": life.get("station"),
        "condition": life.get("condition"),
        "status": rec.get("status") or "",
        "approval": life.get("approval_label"),
        "brief": recap.brief_of(paths.feature_doc(base, _bare(feat))),
        "counts": counts,
        "tasks": rec.get("tasks") or [],
        "progress": rec.get("progress", ""),
        "questions": rec.get("questions") or {},
        "tracker": on,
    }


def pack(cwd: Path, scope: str | None, ref: str) -> dict[str, Any]:
    root, scope, base = _open(cwd, scope)
    store, rebuilt = _fresh_store(root, scope)
    key = _resolve(store, base, ref)
    node = store.node(key) or {}
    feats = _features_of(store, key)
    out: dict[str, Any] = {
        "graph": "rebuilt" if rebuilt else "fresh",
        "item": {
            "key": key,
            "kind": node.get("kind", ""),
            "title": node.get("title", ""),
            "status": node.get("status", ""),
            "at": node.get("loc", ""),
            "aliases": [a for a in node.get("aliases", "").split("|") if a],
        },
        "features": [_bare(f) for f in feats],
    }
    if len(feats) == 1:
        feat, bare = feats[0], _bare(feats[0])
        boards = graph_query.board(store, feat)
        life = boards[0] if boards else {}
        rec = recap.feature(base, bare)
        on = _on_tracker(base, bare)
        out["state"] = _state(base, feat, life, rec, on)
        out["next"] = _next(base, bare, life, on, workspace.tracker_of(root, scope)["configured"])
        out["helps"] = _related(store, base, feat)
        out["gaps"] = _gaps(store, base, feat, life, rec)
    elif feats:
        out["feature_states"] = [
            {
                "feature": _bare(row["id"]),
                "station": row.get("station"),
                "status": row.get("status"),
                "open_q": [_bare(q) for q in row.get("open_q") or []],
            }
            for row in graph_query.board(store)
            if row.get("id") in feats
        ]
    if node:
        reach = {k: set(v) for k, v in graph_query.impact(store, key).items()}
        for feat in feats:
            for name, found in graph_query.impact(store, feat).items():
                reach[name] |= set(found)
        out["impact"] = {k: [_bare(v) for v in sorted(found)] for k, found in reach.items()}
    return out


# ---- output --------------------------------------------------------------------------------


def _state_lines(state: dict[str, Any]) -> list[str]:
    lines = [
        f"state: {state['station']} ({state['condition']}), status {state['status']}, "
        f"approval {state['approval']}"
    ]
    if state["brief"]:
        lines.append(f"brief: {state['brief']}")
    if state["counts"]:
        lines.append("counts: " + ", ".join(f"{k} {v}" for k, v in state["counts"].items()))
    lines += [f"task: {t['id']} {t['status']} {t['title']}" for t in state["tasks"]]
    lines += [f"question: {q} {s}" for q, s in state["questions"].items()]
    on = state["tracker"]
    if on["key"]:
        lines.append(f"tracker: {on['key']}, last sync {on['last_sync'] or 'never'}")
        lines += [f"tracker status: {i} {s}" for i, s in on["statuses"].items()]
    return lines


def _text(data: dict[str, Any]) -> str:
    item = data["item"]
    lines = [
        f"graph: {data['graph']}",
        f"item: {item['key']} [{item['kind']}] {item['status']} {item['title']} @ {item['at']}",
    ]
    if item["aliases"]:
        lines.append("aliases: " + ", ".join(item["aliases"]))
    lines.append("features: " + (", ".join(data["features"]) or "none"))
    for row in data.get("feature_states", []):
        held = f", held by {', '.join(row['open_q'])}" if row["open_q"] else ""
        lines.append(f"feature: {row['feature']} {row['station']} ({row['status']}){held}")
    if "state" in data:
        lines += _state_lines(data["state"])
    for step in data.get("next", []):
        say = f'  say: "{step["say"]}"' if step["say"] else ""
        lines.append(f"next: {step['skill']}: {step['what']}{say}")
    for role, rows in data.get("helps", {}).items():
        lines += [f"helps {role}: {row}" for row in rows]
    lines += [f"impact {k}: {', '.join(v) or 'none'}" for k, v in data.get("impact", {}).items()]
    if "gaps" in data:
        lines += [f"gap: {g['what']} -> {g['fix']}" for g in data["gaps"]] or ["gaps: none"]
    return "\n".join(lines)


def _json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("pack", "search"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
        cmd.add_argument("--format", choices=["text", "json"], default="text")
        if name == "pack":
            cmd.add_argument("ref")
        else:
            cmd.add_argument("words", nargs="+")
            cmd.add_argument("--limit", type=int, default=SEARCH_LIMIT)
    return parser


def _run(args: argparse.Namespace) -> str:
    cwd = Path(args.cwd).resolve()
    if args.command == "pack":
        data = pack(cwd, args.scope, args.ref)
        return _text(data) if args.format == "text" else _json(data)
    _root, _scope, base = _open(cwd, args.scope)
    hits = search(base, args.words, max(1, min(args.limit, 50)))
    if args.format == "json":
        return _json({"hits": hits})
    rows = [f"{h['item']}\t{h['file']}\t{h['line']}" for h in hits]
    return "\n".join(rows) or "no spec file holds every word"


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        print(_run(args))
        return 0
    except (Ask, workspace.AskUser) as ask:
        print(f"error: {ask}", file=sys.stderr)
        for option in ask.options:
            print(f"  candidate: {option}", file=sys.stderr)
        return EXIT_ASK
    except graph_query.QueryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
