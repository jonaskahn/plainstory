#!/usr/bin/env python3
"""The delivery chain feature → tasks, features first: status, confirm, gates.

    chain.py status                                 every group in work order, its round, and
                                                    each feature with its tasks
    chain.py confirm FEAT-NNN --tasks --by human|agent|both
                                                    confirm a feature's tasks
    chain.py gate features|tasks [--group G]        exit 1 while that round of the group (the
                                                    current group by default) must still wait
    chain.py gate tasks --feat FEAT-NNN             may this feature's tasks be written: every
                                                    feature of its group is accepted
    chain.py check FEAT-NNN                         the task check: every criterion covered, layers,
                                                    traces, no code file names (exit 1 on findings)
    chain.py apply DEC-NNN --to FEAT-NNN --layer feature|tasks
                                                    record that a layer has taken a decision in

A nested change request (changes/CR-NNN.md, opened by `record.py change`
once the feature is done on the tracker) runs its own short chain under the same feature, with
`--cr CR-NNN` (kitlib/changes.py); the feature's own feature and tasks never move:

    chain.py changes [FEAT-NNN] [--cr CR-NNN]       state of the nested CRs (stage, accept,
                                                    tasks, next step); --json
    chain.py check FEAT-NNN --cr CR-NNN             what keeps the CR from being accepted
    chain.py draft FEAT-NNN --cr CR-NNN             write the CR's tasks (one per delta criterion)
    chain.py confirm FEAT-NNN --tasks --cr CR-NNN --by human|agent|both
    chain.py gate tasks --feat FEAT-NNN --cr CR-NNN

Once its tasks are confirmed a CR is in delivery: the tracker status sync (ps-ship) moves its
tasks, and the CR is applied when every task is done.

The owner accepts a nested CR with `record.py accept-change --of FEAT-NNN --cr CR-NNN --by …`.

Features are confirmed by `ps-craft/scripts/review.py accept`. Common: --cwd <project>
[--scope S]. Exit codes: 0 ok, 1 gate held or refused, 2 usage or file error.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import chain, changes, identity, live, recap, task_validation, workspace  # noqa: E402

MARK = {
    "confirmed": "ok",
    "missing": "--",
    "unconfirmed": "needs confirm",
}


def _word(row: dict) -> str:
    text = MARK.get(row["state"], row["state"])
    if row.get("by") and row["state"] == "confirmed":
        text += f" ({identity.words(row['by'])})"
    if row.get("pending"):
        text += f", decisions to take in: {', '.join(row['pending'])}"
    return text


def _feature_line(feat: str, row: dict, indent: str) -> str:
    return f"{indent}{feat}: feature {_word(row['feature'])} · tasks {_word(row['tasks'])}"


def _change_line(item: dict, indent: str) -> str:
    others = item["features"][1:]
    also = f" (also {', '.join(others)})" if others else ""
    return (
        f"{indent}{item['id']} ({item['stage']}): {item['title']}{also} · accept "
        f"{item['accept']['state']} · tasks {item['tasks']['state']} "
        f"({item['done_tasks']}/{item['tasks']['tasks']} done) · next: {item['next']}"
    )


def _print(report: dict) -> None:
    if not report["groups"]:
        print("no groups yet")
    nested = report.get("changes") or {}
    for group in report["groups"]:
        mark = "  <- current" if group["group"] == report["current"] else ""
        goal = f" ({group['goal']})" if group.get("goal") else ""
        print(f"{group['group']}{goal}: {group['round']} round{mark}")
        for feat, row in group["features"].items():
            print(_feature_line(feat, row, "  "))
            for item in nested.get(feat, []):
                print(_change_line(item, "    change "))


def _with_changes(report: dict, base) -> dict:
    """The chain report plus each feature's nested change requests, by feature ID."""
    return {**report, "changes": changes.all_states(base)}


READ_ONLY = ("status", "changes", "check")
NESTED = ("changes", "check", "draft", "rebase")


def _nested(args, base) -> int:
    """The nested change request commands: every path starts from the feature."""
    if args.action == "changes":
        if args.cr:
            feat = args.feat or None
            feat, _ = changes.locate(base, args.cr, feat)
            found = [changes.state_of(base, feat, args.cr)]
        elif args.feat:
            found = changes.states(base, args.feat.split(":")[-1])
        else:
            found = [s for rows in changes.all_states(base).values() for s in rows]
        if args.json:
            print(json.dumps(found, indent=1))
        elif not found:
            print("no nested change requests")
        for item in [] if args.json else found:
            print(_change_line(item, f"{item['feature']} "))
        return 0
    feat = args.feat.split(":")[-1]
    if args.action == "check" and not args.cr:
        # The task check: coverage, layers, traces and wording of the feature's tasks.
        _, findings, _ = task_validation.check(base, feat)
        result = {
            "feat": feat,
            "label": task_validation.label(base, feat),
            "pass": not findings,
            "findings": findings,
        }
        print(json.dumps(result, indent=1))
        return 0 if result["pass"] else 1
    if args.action == "check":
        result = changes.check(base, feat, args.cr)
        print(json.dumps(result, indent=1))
        return 0 if result["pass"] else 1
    if args.action == "rebase":
        hashes = changes.rebase(base, feat, args.cr)
        print(json.dumps({"cr": args.cr, "bound_to": sorted(hashes)}))
        return 0
    if args.action == "draft":
        path = changes.draft_tasks(base, feat, args.cr)
        print(
            json.dumps(
                {"cr": args.cr, "layer": "tasks", "wrote": path.relative_to(base).as_posix()}
            )
        )
        return 0
    raise ValueError(f"unknown nested action: {args.action}")


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    st = sub.add_parser("status")
    st.add_argument("--json", action="store_true")
    cf = sub.add_parser("confirm")
    cf.add_argument("item")
    cf.add_argument("--tasks", action="store_true", help="confirm the feature's tasks")
    cf.add_argument(
        "--by", choices=list(chain.CONFIRMERS), required=True, help="who confirmed the tasks"
    )
    cf.add_argument("--cr", help="confirm the tasks of this nested change request instead")
    gt = sub.add_parser("gate")
    gt.add_argument("layer", choices=list(chain.LAYERS))
    gt.add_argument("--group", help="the group to check (default: the current group)")
    gt.add_argument("--feat", help="the gate of this one feature")
    gt.add_argument("--cr", help="with --feat: the gate of this nested change request")
    ap = sub.add_parser("apply")
    ap.add_argument("dec")
    ap.add_argument("--to", required=True)
    ap.add_argument("--layer", required=True, choices=["feature", "tasks"])
    ch = sub.add_parser("changes")
    ch.add_argument("feat", nargs="?")
    ch.add_argument("--cr")
    ch.add_argument("--json", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("feat")
    ck.add_argument("--cr", help="check this nested change request instead of the tasks")
    rb = sub.add_parser("rebase", help="bind an open change request to its features as they stand")
    rb.add_argument("feat")
    rb.add_argument("--cr", required=True)
    dr = sub.add_parser("draft")
    dr.add_argument("feat")
    dr.add_argument("--cr", required=True)
    for p in (st, cf, gt, ap, ch, ck, rb, dr):
        p.add_argument("--cwd", default=".")
        p.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the ps-start workspace setup first")
        scope = workspace.resolve(root, args.scope, None, cwd)
        base = workspace.scope_dir(root, scope)
        if args.action == "status":
            report = _with_changes(chain.status(base), base)
            print(json.dumps(report, indent=1)) if args.json else _print(report)
            return 0
        if args.action in NESTED:
            return _nested(args, base)
        if args.action == "confirm" and args.cr:
            item = args.item.split(":")[-1]
            if not (item.startswith("FEAT-") and args.tasks):
                raise ValueError(
                    "confirm the tasks of a change request: FEAT-NNN --tasks --cr CR-NNN"
                )
            digest = changes.confirm_tasks(base, item, args.cr, args.by)
            print(
                json.dumps({"confirmed": item, "cr": args.cr, "by": args.by, "hash": digest[:19]})
            )
            return 0
        if args.action == "confirm":
            item = args.item.split(":")[-1]
            if not (item.startswith("FEAT-") and args.tasks):
                raise ValueError(
                    "confirm a feature's tasks (FEAT-NNN --tasks); features are confirmed by "
                    "ps-craft review.py accept"
                )
            digest = chain.confirm_tasks(base, item, args.by)
            recap.stamp_feature(base, item)
            print(
                json.dumps(
                    {"confirmed": item, "tasks": args.tasks, "by": args.by, "hash": digest[:19]}
                )
            )
            return 0
        if args.action == "gate":
            if args.cr and not args.feat:
                raise ValueError("--cr needs --feat FEAT-NNN")
            if args.feat and args.cr:
                if args.layer != "tasks":
                    raise ValueError("--cr applies to the tasks gate")
                problems = changes.tasks_gate(base, args.feat.split(":")[-1], args.cr)
            elif args.feat:
                if args.layer != "tasks":
                    raise ValueError("--feat applies to the tasks gate")
                problems = chain.tasks_gate(base, args.feat.split(":")[-1])
            else:
                problems = chain.gate(base, args.layer, args.group)
            print(
                json.dumps(
                    {"layer": args.layer, "ready": not problems, "holding": problems}, indent=1
                )
            )
            return 1 if problems else 0
        chain.apply(base, args.dec, args.to.split(":")[-1], args.layer)
        print(json.dumps({"applied": args.dec, "to": args.to, "layer": args.layer}))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
