#!/usr/bin/env python3
"""Find a folder's docs and plans, read-only, only after the person agreed to the scan.

    discover_docs.py --cwd <folder> --confirm-scan [--batch-size N] [--offset N] [--snapshot S]

Without --confirm-scan it returns the consent question and exits 3. Matches to existing items
are proposals only: nothing is imported, linked or approved.
Common: --scope S, --format text|json.
Exit codes: 0 ok, 2 usage or file error, 3 consent required.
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
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import discovery, workspace  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--confirm-scan", action="store_true", help="the person approved this scan")
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--snapshot", help="fingerprint returned by the first batch")
    parser.add_argument("--format", choices=["text", "json"], default="json")
    a = parser.parse_args(argv)
    try:
        result = discovery.discover(
            Path(a.cwd).resolve(),
            consent=a.confirm_scan,
            scope=a.scope,
            batch_size=a.batch_size,
            offset=a.offset,
            snapshot=a.snapshot,
        )
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 3
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
    return 3 if result["state"] == "consent_required" else 0


if __name__ == "__main__":
    sys.exit(main())
