#!/usr/bin/env python3
"""Draw on request: find what the picture is of, then keep it where the person says.

A picture someone asks for is drawn into a working folder first (`.metadata/run/draw/`,
git-ignored). `target` says what the picture is of and where it would go; `save` moves it there.

    draw_request.py target FEAT-004 --cwd <project>
    draw_request.py target AC-004-2 AC-004-3 --cwd <project>
    draw_request.py target refunds --cwd <project>          a group or a milestone
    draw_request.py target IDEA-refunds --cwd <project>    an idea brief
    draw_request.py target project --cwd <project>

    draw_request.py save .metadata/run/draw/FEAT-004.flow.svg --cwd <project> [--alt "…"]
                    [--to diagrams | <path the person named>] [--change CR-NNN]

`target` prints JSON: the kind, the item, its status, the base name of the file
(`FEAT-004`, the group's or milestone's name, `IDEA-<slug>`, `project`), the pictures a feature
already has and `save`: what happens to the picture.

    embed      a draft or in-review feature: saved in diagrams/ and shown in the feature at once
    ask        anything else: ask whether to keep it, and where (diagrams/ by default)
    change     an accepted feature: saved beside it; showing it in the feature is a change
               (`record.py change --of FEAT-NNN`, then `save … --change CR-NNN`)
    beside     a feature done on the tracker: saved beside it, never shown in it

`save` moves the SVG with its JSON (and `.mmd`, `.html`) out of the working folder and makes a PNG
beside it (`png`; with no program for it on this machine `png` is null and `note` says so).
A feature's picture is also embedded when its `save` says embed, or with `--change`.
"Don't keep it" is no command: the picture stays in the working folder, which nothing reads.

Exit codes: 0 done, 1 refused (a third picture of a feature, a target that is not there, a file
outside the working folder), 2 usage or file error.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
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

import embed_diagram  # noqa: E402

from kitlib import (  # noqa: E402
    groups,
    ids,
    illustration,
    increment,
    labels,
    paths,
    raster,
    workspace,
)

WORK = f"{paths.RUN}/draw"
MAX_PICTURES = 2
COMPANIONS = (".json", ".mmd", ".html")
_IDEA = re.compile(r"^IDEA-[a-z0-9][a-z0-9-]*$")


class Refused(ValueError):
    """The request cannot be carried out as asked; the message says what to ask."""


def project(cwd: Path) -> tuple[Path, str]:
    root = workspace.find_root(cwd)
    if root is None:
        raise ValueError("no project folder here; pass --cwd <project>")
    scope = workspace.resolve(root, cwd=cwd)
    return workspace.scope_dir(root, scope), scope


def _feature(base: Path, feat: str, scope: str, criteria: list[str]) -> dict:
    status = increment.status(base, feat)
    if not status:
        raise Refused(f"{feat} has no feature file")
    text = paths.feature_doc(base, feat).read_text(encoding="utf-8")
    own, _ = illustration.pictures(text, base, scope, feat, ids.feat_number(feat))
    if status in embed_diagram.EDITABLE:
        save = "embed"
    elif increment.touched(base, feat):
        save = "beside"
    elif status in increment.IN_PLACE:
        save = "change"
    else:
        save = "beside"
    return {
        "kind": "criteria" if criteria else "feature",
        "item": feat,
        "criteria": criteria,
        "status": status,
        "name": feat,
        "pictures": [row["svg"] for row in own],
        "full": len(own) >= MAX_PICTURES,
        "save": save,
    }


def target(base: Path, scope: str, refs: list[str]) -> dict:
    """What the picture is of, and what saving it does."""
    refs = [r.split(":")[-1].strip() for r in refs if r.strip()]
    if not refs:
        raise ValueError(
            "name what to draw: FEAT-NNN, AC-NNN-n, a group, a milestone, IDEA-… or project"
        )
    feats = {r for r in refs if ids.matches_type("feature", r)}
    acs = [r for r in refs if ids.parse_ac(r) is not None]
    if acs:
        numbers = {ids.parse_ac(a)[0] for a in acs} | {ids.feat_number(f) for f in feats}
        if len(numbers) > 1:
            raise Refused("criteria of several features: draw each feature, or name their group")
        feat = f"FEAT-{numbers.pop():03d}"
        return _feature(base, feat, scope, acs)
    if len(refs) == 1 and len(feats) == 1:
        return _feature(base, refs[0], scope, [])
    if feats:
        raise Refused("several features: name their group or milestone, or draw each one")
    ref = " ".join(refs)
    if ref.lower() == "project":
        return {"kind": "project", "item": "project", "name": "project", "save": "ask"}
    if _IDEA.match(ref):
        if not (base / paths.IDEAS / f"{ref}.md").is_file():
            raise Refused(f"no idea brief {ref} in {paths.IDEAS}/")
        return {"kind": "idea", "item": ref, "name": ref, "save": "ask"}
    if ref in groups.names(base):
        return {"kind": "group", "item": ref, "name": paths.group_slug(ref), "save": "ask"}
    if ref in [m.get("name") for m in labels.milestones(base)]:
        return {"kind": "milestone", "item": ref, "name": ref, "save": "ask"}
    raise Refused(
        f"{ref!r} is not a feature, criterion, group, milestone or idea; look it up with "
        "graph.py find and name what it finds"
    )


def _inside(path: Path, folder: Path) -> bool:
    return path.resolve().is_relative_to(folder.resolve())


def save(
    base: Path,
    scope: str,
    picture: Path,
    to: str = paths.DIAGRAMS,
    alt: str = "",
    change: str | None = None,
) -> dict:
    """Move a drawn picture out of the working folder; embed a feature's own when allowed."""
    svg = picture if picture.is_absolute() else base / picture
    if svg.suffix != ".svg" or not svg.is_file():
        raise ValueError(f"{picture} is not a drawn .svg")
    if not _inside(svg, base / WORK):
        raise Refused(f"save takes a picture from {WORK}/, where requests are drawn")
    feat = svg.name.split(".", 1)[0]
    is_feature = ids.matches_type("feature", feat)
    folder = Path(to) if Path(to).is_absolute() else base / to
    if is_feature and folder.resolve() != (base / paths.DIAGRAMS).resolve():
        raise Refused(f"a feature's picture lives in {paths.DIAGRAMS}/, where the feature finds it")
    info = _feature(base, feat, scope, []) if is_feature else {"save": "ask"}
    dest = folder / svg.name
    if is_feature and info["full"] and dest.relative_to(base).as_posix() not in info["pictures"]:
        raise Refused(
            f"{feat} already has {MAX_PICTURES} pictures ({', '.join(info['pictures'])}); "
            "ask which one this replaces, remove it, then save"
        )
    folder.mkdir(parents=True, exist_ok=True)
    moved = []
    for suffix in (".svg", *COMPANIONS):
        source = svg.with_suffix(suffix)
        if source.is_file():
            shutil.move(str(source), str(folder / source.name))
            kept = folder / source.name
            moved.append(kept.relative_to(base).as_posix() if _inside(folder, base) else str(kept))
    result = {"saved": moved, "embedded": False}
    embed = is_feature and (info["save"] == "embed" or change)
    if embed:
        if not alt.strip():
            result.update(_png(base, dest))
            result["next"] = "embed_diagram.py with --alt: say what it shows and its criteria"
            return result
        rel = dest.relative_to(base).as_posix()
        try:
            embed_diagram.run(base, feat, rel, alt, scope, change)
        except ValueError:
            for name in moved:
                kept = base / name
                shutil.move(str(kept), str(svg.parent / kept.name))
            raise
        result["embedded"] = True
    result.update(_png(base, dest))
    if is_feature and info["save"] == "change" and not embed:
        result["next"] = (
            f"showing it in {feat} is a change: on the person's yes, record.py change --of "
            f"{feat}, then embed_diagram.py {feat} {dest.relative_to(base).as_posix()} "
            "--change CR-NNN --alt '…'"
        )
    return result


def _png(base: Path, svg: Path) -> dict:
    """The PNG beside a kept picture, or a note for the person when none could be made."""
    if svg.parent.resolve() == (base / paths.DIAGRAMS).resolve():
        return raster.keep(base, f"{paths.DIAGRAMS}/{svg.name}")
    return raster.keep_beside(svg)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("target", help="what the picture is of, and what saving does")
    one.add_argument(
        "refs", nargs="+", help="FEAT-NNN, AC-NNN-n…, a group, a milestone, IDEA-…, project"
    )
    one.add_argument("--cwd", type=Path, default=Path("."))
    two = sub.add_parser("save", help="move a picture out of the working folder")
    two.add_argument("picture", type=Path, help=f"the drawn .svg in {WORK}/")
    two.add_argument(
        "--to", default=paths.DIAGRAMS, help="diagrams (default) or a path the person named"
    )
    two.add_argument(
        "--alt", default="", help="a feature's picture: what it shows, with its criteria"
    )
    two.add_argument("--change", help="an accepted feature: its open in-place change request")
    two.add_argument("--cwd", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    try:
        base, scope = project(args.cwd)
        if args.command == "target":
            found = target(base, scope, args.refs)
            found["work"] = WORK
            print(json.dumps(found, indent=2))
        else:
            print(
                json.dumps(
                    save(base, scope, args.picture, args.to, args.alt, args.change), indent=2
                )
            )
        return 0
    except (Refused, embed_diagram.Refused) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
