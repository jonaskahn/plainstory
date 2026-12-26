#!/usr/bin/env python3
"""Status of the work in the files: read FROM the tracker, or set by the owner's own word.

Runs only when the person asks ("sync status", "what's the status", "update status"); never on
a schedule, never by itself. Nothing is written to the tracker.

    status_sync.py plan [--feat FEAT-NNN ...] [--remote KEY=Status ...] [--read | --jira]
    status_sync.py sync [same options]          write the statuses onto the tasks
    status_sync.py set TASK-001-1=done FEAT-002=in-progress ... [--reason "..."]
                                                write what the owner says, tracker or not
    status_sync.py map "In QA=in-progress" ...  save what a tracker status means here
    status_sync.py map                          show the map in use

Each published item (registry `Tracker key`) has a status on the tracker. The agent reads it
with the session's tracker tool and passes `--remote KEY=Status`, or `--read` reads it through
`gh` / `glab`, or `--jira` through the Jira REST client (PLAINSTORY_JIRA_SITE, _EMAIL, _TOKEN).
The status maps to a local task status (not-started, in-progress, blocked, done) through the
project's map: the seeds per tracker in kitlib/tracker.py plus the answers saved in
project.yaml `tracker.status_map`; case does not matter. A task takes its own item's status;
a task without an item of its own takes its feature's. Then each feature (and change request)
rolls up from its tasks. `plan` shows the table and writes nothing; `sync` writes it and saves
what was read in `.metadata/tracker-status.json`, which decides later whether a published
feature may still be edited in place (not done on the tracker) or needs a change request.

`set` needs no tracker and no published item. A feature or a change request sets its tasks and
then follows them. The tracker is not told: an item that is on the tracker takes the tracker's
status again at the next sync, and the output names those (`on_tracker`).

A status nobody has mapped yet stops both commands with exit 3 and a JSON question: ask the
person once, save the answer with `map`, run again.

Exit codes: 0 done, 2 blocked or usage (an item not read yet), 3 ask the person (unmapped
tracker statuses), 4 the tracker could not be read.
"""

import argparse
import json
import sys
from contextlib import contextmanager
from datetime import date
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402
    changes,
    featdoc,
    frontmatter,
    fsio,
    increment,
    live,
    markdown,
    miniyaml,
    paths,
    progress,
    tracker,
    tracker_cli,
    workspace,
    writelog,
)

ASK = 3


def registry(base: Path) -> dict[str, str]:
    """Bare item ID (FEAT-NNN, TASK-NNN-N) → Tracker key, from .metadata/id-registry.md."""
    path = base / paths.ID_REGISTRY
    out, header = {}, None
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= {"-"}:
            continue
        row = dict(zip(header, cells, strict=False))
        key = row.get("Tracker key", "")
        if key and key not in ("—", "-", ""):
            out[row.get("Spec ID", "").split(":")[-1]] = key
    return out


def _feat(item: str) -> str:
    return "FEAT-" + item.split("-")[1]


def _items(base: Path, feats: list[str]) -> dict[str, str]:
    wanted = {f.split(":")[-1] for f in feats}
    return {
        item: key
        for item, key in sorted(registry(base).items())
        if item.startswith(("FEAT-", "TASK-")) and (not wanted or _feat(item) in wanted)
    }


def _task_now(base: Path, tid: str) -> str | None:
    try:
        _, path, _ = progress.task_file(base, tid)
    except ValueError:
        return None
    block = featdoc.task_blocks(path.read_text(encoding="utf-8")).get(tid)
    return markdown.task_progress(block) if block else None


def plan(base: Path, scope: str, manifest: dict, feats: list[str], remote: dict[str, str]) -> dict:
    """What the tracker says and what that changes locally; writes nothing."""
    found = tracker.of(manifest)
    items = _items(base, feats)
    blocked, unread, unknown = [], [], {}
    mapped: dict[str, dict] = {}
    for item, key in items.items():
        said = remote.get(key)
        if said is None:
            unread.append(key)
            continue
        local = tracker.local_status(found, manifest, said)
        if local is None:
            unknown.setdefault(" ".join(said.split()), []).append(key)
            continue
        mapped[item] = {"key": key, "tracker": said, "local": local}
    if unread:
        blocked.append(
            "read the tracker status first (--remote, --read or --jira): " + ", ".join(unread)
        )
    # Task statuses to write: a task's own item, else its feature's item.
    wanted: dict[str, tuple[str, dict]] = {}
    for item, entry in mapped.items():
        if item.startswith("TASK-"):
            wanted[item] = (entry["local"], entry)
    for item, entry in mapped.items():
        if item.startswith("FEAT-"):
            for tid in progress.task_blocks(base, item):
                if tid not in items and tid not in wanted:
                    wanted[tid] = (entry["local"], {**entry, "via": item})
    rows, per_feature = [], {}
    for tid, (state, entry) in sorted(wanted.items()):
        before = _task_now(base, tid)
        if before is None:
            continue
        per_feature.setdefault(_feat(tid), {})[tid] = state
        row = {
            "item": tid,
            "key": entry["key"],
            "tracker": entry["tracker"],
            "before": before,
            "after": state,
            "changed": before != state,
        }
        if entry.get("via"):
            row["via"] = entry["via"]
        rows.append(row)
    for feat in sorted({_feat(i) for i in mapped} | set(per_feature)):
        before = increment.status(base, feat)
        own_tasks = progress.task_blocks(base, feat)
        own = {t: s for t, s in per_feature.get(feat, {}).items() if t in own_tasks}
        after = progress.rolled_up(base, feat, own) if before else "missing"
        entry = mapped.get(feat) or {}
        rows.append(
            {
                "item": feat,
                "key": entry.get("key") or items.get(feat, ""),
                "tracker": entry.get("tracker", ""),
                "before": before,
                "after": after,
                "changed": before != after,
            }
        )
    done = sorted(
        r["item"]
        for r in rows
        if r["item"].startswith("FEAT-")
        and (r["after"] == "done" or (mapped.get(r["item"]) or {}).get("local") == "done")
    )
    out = {
        "scope": scope,
        "tracker": found.kind,
        "rows": rows,
        "table": table(rows),
        "done_on_tracker": done,
        "pulled": mapped,
        "blocked": blocked,
    }
    if done:
        out["note"] = (
            "Done on the tracker: " + ", ".join(done) + ". A change to one of them is not an "
            "edit: propose a change request and open it only on the person's yes."
        )
    if unknown:
        out["ask"] = {
            "question": "What does each of these tracker statuses mean for a task here?",
            "unknown": [{"status": s, "items": k} for s, k in sorted(unknown.items())],
            "choices": list(tracker.LOCAL_STATES),
            "save": "status_sync.py map " + " ".join(f'"{s}=<choice>"' for s in sorted(unknown)),
        }
    return out


def table(rows: list[dict]) -> str:
    """The short table shown to the person: item, tracker status, local before → after."""
    lines = [
        "| Item | Tracker | Tracker status | Local before → after |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        move = f"{r['before']} → {r['after']}" if r["changed"] else f"{r['after']} (no change)"
        lines.append(f"| {r['item']} | {r['key']} | {r['tracker'] or '—'} | {move} |")
    return "\n".join(lines)


def _status_files(base: Path) -> list[Path]:
    """Every file a status can move: the features, the change requests and the last sync."""
    return [
        *sorted((base / "features").glob("*/FEAT-*.md")),
        *sorted((base / "changes").glob("CR-*.md")),
        base / paths.TRACKER_STATUS,
    ]


@contextmanager
def saved(base: Path, target: str):
    """Log what one status write changed as ps-ship's, so Finish commits it."""
    files = _status_files(base)
    with writelog.operation(base / paths.WRITE_LOG, "ps-ship", "status", target) as op:
        op.found(*files)
        yield
        for path in files:
            if path.is_file() and writelog.file_hash(path) != op.before[path]:
                op.wrote(path)


def write(root: Path, scope: str, base: Path, result: dict) -> list[str]:
    """Write each changed task status as the tracker gave it; every feature and change request
    rolls up from its tasks. Saves what was read for the in-place or change-request decision."""
    with saved(base, scope):
        return _write(root, scope, base, result)


def _write(root: Path, scope: str, base: Path, result: dict) -> list[str]:
    written = []
    requests = _open_requests(base, result)
    for row in result["rows"]:
        if not row["item"].startswith("TASK-") or not row["changed"]:
            continue
        reason = (
            f"{row['key']} is {row['tracker']} on the tracker" if row["after"] == "blocked" else ""
        )
        progress.set_task_status(root, scope, row["item"], row["after"], reason, source="tracker")
        written.append(f"{row['item']}: {row['before']} → {row['after']}")
    for feat in sorted({r["item"] for r in result["rows"] if r["item"].startswith("FEAT-")}):
        progress.sync(root, scope, feat)
    written += _sync_changes(root, scope, base, requests)
    pulled = tracker.read_pulled(base)
    items = dict(pulled.get("items") or {})
    for item, entry in result["pulled"].items():
        items[f"{scope}:{item}"] = entry
    tracker.write_pulled(base, {"synced": date.today().isoformat(), "items": items})
    return written


def _open_requests(base: Path, result: dict) -> dict[tuple[str, str], dict]:
    """(home, CR) → front matter of each change request that touches a synced feature."""
    synced = {r["item"] for r in result["rows"] if r["item"].startswith("FEAT-")}
    pairs = {pair for feat in synced for pair in changes.touching(base, feat)}
    return {
        (home, cr): frontmatter.parse(paths.cr_file(base, cr).read_text(encoding="utf-8")).fm or {}
        for home, cr in sorted(pairs)
    }


def _sync_changes(root: Path, scope: str, base: Path, before: dict) -> list[str]:
    """Roll up each change request; one that is delivered writes its new text into the done
    features it changes, which stay done. Returns what changed, in a line each."""
    said = []
    for (home, cr), old in before.items():
        held = changes.sync(base, home, cr).get("held")
        now = frontmatter.parse(paths.cr_file(base, cr).read_text(encoding="utf-8")).fm or {}
        took = [f for f in now.get("landed") or [] if f not in (old.get("landed") or [])]
        if held:
            said.append(f"{cr}: delivered, but its text is not in the features yet: {held}")
        elif now.get("status") != old.get("status"):
            text = f"; {', '.join(took)} now read as it says" if took else ""
            said.append(f"{cr}: {old.get('status')} → {now.get('status')}{text}")
        for feat in took:
            progress.sync(root, scope, feat)
    return said


def owner_set(root: Path, scope: str, base: Path, pairs: list[str], reason: str = "") -> dict:
    """The statuses the owner stated (`ITEM=status`), written onto the tasks."""
    wanted = {}
    for pair in pairs:
        item, _, state = pair.partition("=")
        item, state = item.strip().split(":")[-1], state.strip().lower()
        if not item or state not in tracker.LOCAL_STATES:
            raise ValueError(
                f"set takes ITEM=status with one of {', '.join(tracker.LOCAL_STATES)}; got {pair!r}"
            )
        wanted[item] = state
    if not wanted:
        raise ValueError("name what to set: TASK-001-1=done, FEAT-001=in-progress or CR-001=done")
    if "blocked" in wanted.values() and not reason.strip():
        raise ValueError("blocked needs --reason (what is missing)")
    with saved(base, scope):
        said = [
            progress.owner_sets(root, scope, item, state, reason) for item, state in wanted.items()
        ]
    moved = {tid for one in said for tid in one["moved"]}
    named = moved | {one["feature"] for one in said if not one["cr"]}
    out = {
        "written": [line for one in said for line in one["written"]],
        "features": {one["feature"]: one["status"] for one in said},
        "waits": [line for one in said for line in one["waits"]],
        "not_done_because": sorted({line for one in said for line in one["missing"]}),
        "on_tracker": {item: key for item, key in registry(base).items() if item in named},
    }
    if out["on_tracker"]:
        out["note"] = (
            "The tracker was not told. The next status sync takes the tracker's status again: "
            "change it there too if this one should stay."
        )
    return {name: value for name, value in out.items() if value or name == "written"}


def read_remote(manifest: dict, base: Path, feats: list[str], runner=None) -> dict[str, str]:
    """Each item's status through `gh` / `glab`, in one status word."""
    found = tracker.of(manifest)
    remote = tracker_cli.adapter(found, runner)
    return {key: tracker.remote_word(remote.read(key)) for key in _items(base, feats).values()}


def read_jira(base: Path, feats: list[str], port=None) -> dict[str, str]:
    """Each item's status name through the Jira REST client (kitlib/jira_rest.py)."""
    from kitlib import jira_port, jira_rest

    port = port or jira_rest.JiraREST()
    out = {}
    for key in _items(base, feats).values():
        try:
            issue = port.get_issue(key)
        except jira_port.JiraError as exc:
            raise tracker_cli.CliError(f"{key}: {exc}", sent=False) from exc
        out[key] = str(((issue.get("fields") or {}).get("status") or {}).get("name") or "")
    return out


def save_map(mpath: Path, manifest: dict, pairs: list[str]) -> dict:
    """Save the person's answers in project.yaml `tracker.status_map`."""
    given = {}
    for pair in pairs:
        name, _, local = pair.rpartition("=")
        if not name.strip() or local.strip() not in tracker.LOCAL_STATES:
            raise ValueError(
                'map takes "Tracker status=local status" with one of '
                f"{', '.join(tracker.LOCAL_STATES)}; got {pair!r}"
            )
        given[name.strip()] = local.strip()
    tracker.save_map(manifest, given)
    fsio.atomic_write(mpath, miniyaml.dumps(manifest))
    return given


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("command", choices=["plan", "sync", "set", "map"])
    parser.add_argument(
        "pairs", nargs="*", help='set: ITEM=status; map: "Tracker status=local status"'
    )
    parser.add_argument("--reason", default="", help="set: what is missing, for blocked")
    parser.add_argument("--feat", action="append", default=[])
    parser.add_argument(
        "--remote", action="append", default=[], help="KEY=Status read with a session tool"
    )
    parser.add_argument("--read", action="store_true", help="read the status with gh/glab")
    parser.add_argument("--jira", action="store_true", help="read the status with Jira REST")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat[0] if args.feat else None, cwd)
        base = workspace.scope_dir(root, scope)
        mpath = base / workspace.FLAT_MANIFEST
        manifest = workspace.load(mpath)
        if args.command == "map":
            saved = save_map(mpath, manifest, args.pairs) if args.pairs else {}
            found = tracker.of(manifest)
            print(
                json.dumps(
                    {"saved": saved, "map": tracker.status_map(found, manifest)},
                    indent=1,
                    ensure_ascii=False,
                )
            )
            return 0
        if args.command == "set":
            print(
                json.dumps(
                    owner_set(root, scope, base, args.pairs, args.reason),
                    indent=1,
                    ensure_ascii=False,
                )
            )
            return 0
        if args.pairs:
            raise ValueError(f"{args.command} takes no positional values")
        remote = {}
        for pair in args.remote:
            key, _, status = pair.partition("=")
            if not status.strip():
                raise ValueError(f"--remote needs KEY=Status, got {pair!r}")
            remote[key.strip()] = status.strip()
        feats = [f.split(":")[-1] for f in args.feat]
        if args.read:
            remote.update(read_remote(manifest, base, feats))
        if args.jira:
            remote.update(read_jira(base, feats))
        result = plan(base, scope, manifest, feats, remote)
        if result["blocked"]:
            print(json.dumps({"blocked": result["blocked"]}, indent=1, ensure_ascii=False))
            return 2
        if result.get("ask"):
            print(json.dumps({"ask": result["ask"]}, indent=1, ensure_ascii=False))
            return ASK
        if args.command == "sync":
            result["written"] = write(root, scope, base, result)
        result.pop("pulled", None)
        result.pop("blocked", None)
        print(json.dumps(result, indent=1, ensure_ascii=False))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except tracker_cli.CliError as exc:
        print(f"remote: {exc}", file=sys.stderr)
        return 4
    except (OSError, ValueError, workspace.WorkspaceError, tracker.TrackerError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
