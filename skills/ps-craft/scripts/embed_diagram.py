#!/usr/bin/env python3
"""Show a rendered diagram inside its feature: a Visuals line and an image line under UI/UX.

The picture is `diagrams/FEAT-NNN.<type>.svg`, drawn from the JSON beside it, and that JSON must
cite this feature or one of its criteria. The image line is written relative to the feature file,
so a Markdown viewer, an editor and the console all draw it. The draft hash is restamped. The
PNG beside the picture is made too; without a program for it here, a `note:` line says so.

An accepted feature is embedded only under its open in-place change request (`--change CR-NNN`,
from `record.py change --of FEAT-NNN`): the hash moves, so the owner accepts it again, as for any
in-place edit. A feature done on the tracker is never embedded; its picture stays beside it.

Exit codes: 0 written, 1 invalid input, 2 usage or file error, 3 refused because the feature is
accepted and no open in-place change request names it (raise one with `record.py change`).
"""

from __future__ import annotations

import argparse
import os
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
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

from check_offline import check_text  # noqa: E402

from kitlib import (  # noqa: E402
    embedding,
    frontmatter,
    fsio,
    hashing,
    ids,
    illustration,
    increment,
    live,
    paths,
    raster,
)
from kitlib.borders import find_one_sided  # noqa: E402

EDITABLE = {"draft", "in-review"}


class Refused(ValueError):
    """The feature is accepted, so the picture is drawn but not embedded."""


def _change(base: Path, feature: str, change: str) -> None:
    """Refuse unless `change` is an in-place change request that names this feature while the
    feature still changes in place."""
    found = paths.record_file(base, change) if change.startswith("CR-") else None
    fm = frontmatter.parse(found.read_text(encoding="utf-8")).fm if found else None
    if not fm or fm.get("type") != "cr" or fm.get("subtype") != "in-place":
        raise Refused(f"{change} is not an in-place change request in changes/")
    named = {str(a).split(":")[-1] for a in [fm.get("base"), *(fm.get("affects") or [])] if a}
    if feature not in named:
        raise Refused(f"{change} does not change {feature}")
    if increment.route(base, feature) != "in-place":
        raise Refused(f"{feature} no longer changes in place; its picture stays beside it")


def _svg(base: Path, name: str) -> Path:
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts or rel.parts[:-1] != (paths.DIAGRAMS,):
        raise ValueError(
            "the picture must be a project-relative path inside the diagrams/ folder, such as "
            "diagrams/FEAT-002.flow.svg"
        )
    if rel.suffix != ".svg":
        raise ValueError("embed an .svg file; render one with render_diagram.py spec.json out.svg")
    path = base / rel
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{name} does not exist")
    return path


def run(
    base: Path,
    feature: str,
    name: str,
    alt: str,
    scope: str | None = None,
    change: str | None = None,
) -> str:
    if not ids.matches_type("feature", feature):
        raise ValueError(f"{feature} is not a feature ID such as FEAT-002")
    feature_doc = paths.feature_doc(base, feature)
    if not feature_doc.is_file():
        raise ValueError(f"{feature_doc} does not exist")
    text = feature_doc.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error or not parsed.fm:
        raise ValueError(parsed.error or "feature requires front matter")
    status = str(parsed.fm.get("status") or "")
    chosen = scope or str(parsed.fm.get("scope") or "")
    if status not in EDITABLE and not change:
        raise Refused(
            f"{feature} is {status}: embedding changes its draft hash, so open an in-place "
            f"change (record.py change --of {feature}) and embed with --change CR-NNN; the "
            "picture stays drawn"
        )
    if status not in EDITABLE:
        _change(base, feature, change)
    path = _svg(base, name)
    number = ids.feat_number(feature)
    found, _ = illustration.pictures(text, base, chosen, feature, number)
    if name not in {row["svg"] for row in found}:
        raise ValueError(
            f"{name} needs a JSON spec of the same name that cites {feature} or one of its criteria"
        )
    flaws = [f"line {n}: offline forbids {token}" for n, token in check_text(path.read_text())]
    flaws += [f"line {n}: {message}" for n, message in find_one_sided(path.read_text())]
    if flaws:
        raise ValueError(f"{name} fails its checks: " + "; ".join(flaws))
    link = Path(os.path.relpath(path, feature_doc.parent)).as_posix()
    updated = hashing.stamp(embedding.embed(text, name, embedding.alt_text(alt), link))
    if updated != text:
        fsio.atomic_write(feature_doc, updated)
    return str(feature_doc)


@live.fresh_after
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature", help="feature ID such as FEAT-002")
    parser.add_argument("picture", help="project-relative path, such as diagrams/FEAT-002.flow.svg")
    parser.add_argument("--alt", required=True, help="one sentence, with the criteria it shows")
    parser.add_argument("--scope-root", required=True, type=Path, help="resolved project folder")
    parser.add_argument("--scope", help="project scope when the feature front matter has none")
    parser.add_argument(
        "--change", help="an accepted feature: its open in-place change request, CR-NNN"
    )
    args = parser.parse_args(argv)
    try:
        target = run(args.scope_root, args.feature, args.picture, args.alt, args.scope, args.change)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(target)
    kept = raster.keep(args.scope_root, args.picture)
    print(kept["png"] or f"note: {kept['note']}", file=sys.stdout if kept["png"] else sys.stderr)
    print("next: ps_lint.py --gate review", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
