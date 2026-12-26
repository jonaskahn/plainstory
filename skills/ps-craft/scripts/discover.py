#!/usr/bin/env python3
"""Check an idea brief's Purpose card and record the owner's agreement to it.

    discover.py check  IDEA-<slug> [--cwd <project>] [--scope S]
    discover.py show   IDEA-<slug>   prints the whole brief and its hash for the owner
    discover.py agree  IDEA-<slug> --hash <hash shown> --by human|agent|both
    discover.py decide IDEA-<slug> --question <q> --answer <a> --by human|agent|both

check: errors hold the split (Purpose sentence, Direction, Appetite, Value at full depth,
Mockup map); warnings are points to discuss with the owner (analyst-recommended assumptions).
agree: binds the agreement to the brief's body hash and records who confirmed it (human: the
person said yes; agent: the owner handed the agent this decision; both). Editing the
brief makes it stale.
`record.py accept-split --idea IDEA-<slug>` needs a fresh agreement.
decide: adds a row to the brief's Decisions table for a question answered in the conversation,
in place of a Q record and its DEC file. A question that stays open still gets a Q record.

Exit codes: 0 ok, 1 errors or refused, 2 usage or file error.
"""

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

from kitlib import decisionlog, frontmatter, hashing, live, purpose, workspace  # noqa: E402


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "show", "agree", "decide"])
    parser.add_argument("idea")
    parser.add_argument("--hash", default="", help="the hash the owner was shown (agree)")
    parser.add_argument("--question", default="", help="the question that was answered (decide)")
    parser.add_argument("--answer", default="", help="what was decided (decide)")
    parser.add_argument(
        "--by",
        choices=["human", "agent", "both"],
        help="who confirmed (agree, decide; required): the person (human), the agent, or both",
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, None, cwd)
        base = workspace.scope_dir(root, scope)
        depth = workspace.governance(root, scope)["depth"]
        if args.action == "check":
            errors, warnings = purpose.check(base, args.idea, depth)
            print(
                json.dumps(
                    {
                        "idea": args.idea,
                        "depth": depth,
                        "agreement": purpose.status(base, args.idea),
                        "confirmed_by": purpose.confirmed_by(base, args.idea),
                        "errors": errors,
                        "discuss": warnings,
                    },
                    indent=1,
                )
            )
            return 1 if errors else 0
        if args.action == "show":
            # The owner agrees to the whole brief, so the whole brief is shown with its hash.
            text = purpose.brief_path(base, args.idea).read_text(encoding="utf-8")
            print(frontmatter.parse(text).body.strip())
            print(f"\nhash {hashing.short(purpose.purpose_hash(text))}")
            return 0
        if not args.by:
            raise ValueError(f"{args.action} needs --by human|agent|both: who confirmed it")
        if args.action == "decide":
            path = purpose.brief_path(base, args.idea)
            if not path.is_file():
                raise ValueError(f"no idea brief {args.idea}")
            row = decisionlog.append(path, args.question, args.answer, args.by)
            decision = f"{args.idea}.D{row.number}"
            print(json.dumps({"idea": args.idea, "decision": decision, "line": row.line}))
            return 0
        if not args.hash:
            raise ValueError("agree needs --hash: the hash the owner saw with the card")
        done = purpose.agree(base, args.idea, args.hash, depth, args.by)
        print(json.dumps({"idea": args.idea, "agreed": hashing.short(done), "by": args.by}))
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
