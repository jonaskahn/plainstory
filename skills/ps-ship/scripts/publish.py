#!/usr/bin/env python3
"""Check publication preconditions and render a dry-run plan.

`--cr CR-NNN` plans a change request of a feature that is done on the tracker: its tasks
become new items linked to the done one (`PUBLISH <S>:CR-NNN <hash>`).

Diagrams: `plan` first makes the missing or stale PNG twin of every diagram the items embed
(`diagrams/FEAT-001.flow.png` beside its SVG, kitlib/raster.py); the plan lists them as
attachments per item. No converter on this machine → exit 3 with a JSON question (install one,
or run again with `--skip-png`: those diagrams are then named as kept in the project docs).

Exit codes: 0 valid, 2 blocked plan or usage, 3 ask the person (no PNG converter).
Execution stays an explicit library call.
"""

from __future__ import annotations

import argparse
import json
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

from kitlib import (  # noqa: E402
    featdoc,
    jira_diff,
    live,
    miniyaml,
    paths,
    publish,
    raster,
    writelog,
)

ASK = 3


def _pngs(ctx, args) -> int | None:
    """Make the PNG twins this publish attaches; ASK when no converter can and none is skipped."""
    if args.command != "plan":
        return None
    svgs = publish.diagrams_to_publish(ctx.base, ctx.scope_id, args.level, args.cr)
    made = raster.ensure(ctx.base, svgs, skip=args.skip_png)
    if made["made"]:
        # Logged, so Finish commits the pictures with the publish record.
        log = ctx.base / paths.WRITE_LOG
        with writelog.operation(log, "ps-ship", "png", ctx.scope_id) as op:
            op.wrote(*(ctx.base / png for png in made["made"]), ctx.base / paths.DIAGRAM_PNG)
    for png in made["made"]:
        print(f"png: made {png} with {made['converter']}", file=sys.stderr)
    if made["ask"] and not args.skip_png:
        print(json.dumps({"ask": made["ask"]}, indent=1, ensure_ascii=False))
        return ASK
    for png in made["left"]:
        print(f"png: skipped {png}; that diagram stays in the project docs", file=sys.stderr)
    return None


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["levels", "plan", "confirm"])
    parser.add_argument("--root", default=".")
    parser.add_argument("--feat", required=True)
    parser.add_argument("--scope")
    parser.add_argument("--confirm")
    parser.add_argument(
        "--level",
        choices=publish.LEVELS,
        help="feature or task; without it the feature-level plan is shown",
    )
    parser.add_argument(
        "--cr", help="a change request of a feature done on the tracker: publish its tasks"
    )
    parser.add_argument(
        "--skip-png",
        action="store_true",
        help="plan: go on without making diagram PNGs (the person chose not to install one)",
    )
    args = parser.parse_args(argv)
    try:
        ctx = publish.context(Path(args.root).resolve(), args.feat, args.scope)
        if args.cr:
            # New items linked to the done one; the feature itself is not published again.
            asked = _pngs(ctx, args)
            if asked:
                return asked
            change = publish.confirmed_change(ctx.base, ctx.scope, args.cr)
            if args.command == "confirm":
                print(
                    json.dumps(
                        {
                            "confirmed": publish.confirmed(args.confirm or "", change),
                            "short_hash": change["short_hash"],
                        }
                    )
                )
            else:
                print(publish.render_levels(change), end="")
                print(f"PUBLISH {change['scope_id']} {change['short_hash']}")
            return 0
        errors = publish.preconditions(ctx)
        if errors:
            raise publish.PublishError("; ".join(errors))
        asked = _pngs(ctx, args) if args.command != "levels" else None
        if asked:
            return asked
        draft = featdoc.for_tracker(ctx.draft.read_text(encoding="utf-8"))
        if args.command == "levels":
            # What the scope question may offer for this feature.
            manifest = miniyaml.loads((ctx.base / "project.yaml").read_text(encoding="utf-8"))
            print(json.dumps(publish.level_options(ctx.base, ctx.scope_id, manifest), indent=1))
            return 0
        if args.level:
            # One level at a time; the hash binds this table plus the feature it names.
            levels = publish.confirmed_levels(ctx, args.level)
            if args.command == "confirm":
                print(
                    json.dumps(
                        {
                            "confirmed": publish.confirmed(args.confirm or "", levels),
                            "short_hash": levels["short_hash"],
                        }
                    )
                )
            else:
                print(publish.render_levels(levels), end="")
                print(f"PUBLISH {ctx.scope_id} {levels['short_hash']}")
            return 0
        feature_row = {"level": "feature", "id": ctx.scope_id}
        publish.attach_rows(ctx.base, [feature_row])
        result = jira_diff.plan(
            "",
            "",
            draft,
            scope_id=ctx.scope_id,
            jira_key=publish.registry_key(ctx) or "NEW",
            attachments=feature_row.get("attachments"),
        )
        # Names are shown beside the ID; they are not part of what the plan hash binds.
        result["name"], result["aliases"] = publish.names(ctx, draft)
        if args.command == "confirm":
            print(
                json.dumps(
                    {
                        "confirmed": publish.confirmed(args.confirm or "", result),
                        "short_hash": result["short_hash"],
                    }
                )
            )
        else:
            print(jira_diff.render_plan(result), end="")
        return 0
    except (publish.PublishError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
