#!/usr/bin/env python3
"""Draw a picture from its JSON as an SVG and a PNG, and show it in its feature.

    draw.py SPEC.json --name FEAT-001.flow --alt "what it shows, with its criteria"
    draw.py SPEC.json --name project.map          kept in diagrams/, shown in no feature
    draw.py SPEC.json --out FOLDER/name.svg       without a project
    draw.py --types                               the types drawn here

With a project (--project FOLDER, else found as project.py finds it) the picture, its JSON and
its PNG go to diagrams/. A name that starts with a feature shows the picture in that feature
while its owner has not accepted it. A picture with a fault is not kept: shorten its text or
split it. Without a program that makes a PNG the SVG is kept and a line says so.
Exit codes: 0 done, 1 refused or a fault, 2 wrong use, 3 too small for a picture: write a
paragraph.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_shared = Path(__file__).resolve().parent.parent / "_shared" / "scripts"
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: {_shared} is missing; unpack the whole skill folder again")
sys.path.insert(0, str(_shared))

import draw_check  # noqa: E402
import draw_engine  # noqa: E402
import draw_legacy  # noqa: E402
import draw_page  # noqa: E402
import records  # noqa: E402
from check_offline import check_text  # noqa: E402
from draw_common import ParagraphRequired  # noqa: E402
from draw_types import LEGACY, available  # noqa: E402
from project import find  # noqa: E402

from kitlib import embedding, fsio, hashing, paths, project, raster  # noqa: E402
from kitlib.borders import find_one_sided  # noqa: E402

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.-]{1,60}$")
FEATURE = re.compile(r"^(FEAT-\d{3})\.")
PER_FEATURE = 2


def types() -> list[str]:
    return [name for name in available() if name in LEGACY]


def render(spec: dict) -> tuple[str, str | None]:
    """The SVG and its Mermaid text; refuses a drawing a reader would trip over."""
    if not isinstance(spec, dict) or spec.get("type") not in types():
        raise records.Refused(f"type must be one of {', '.join(types())}")
    draw_legacy.validate(spec)
    page, source = draw_page.render(spec)
    svg = draw_page.standalone(page)
    faults = [str(f) for f in draw_check.faults(draw_engine.build(spec))]
    faults += [message for _, message in find_one_sided(svg)]
    faults += [f"offline forbids {token}" for _, token in check_text(svg)]
    if faults:
        raise records.Refused(
            "the picture has faults: "
            + "; ".join(faults)
            + ". Shorten its text or split it into two pictures"
        )
    return svg, source


def _companions(svg: Path, text: str, source: str | None) -> None:
    fsio.atomic_write(svg, text)
    mermaid = svg.with_suffix(".mmd")
    if source is not None:
        fsio.atomic_write(mermaid, source)
    else:
        mermaid.unlink(missing_ok=True)


def keep(base: Path, spec: dict, name: str, alt: str) -> dict:
    """The picture in diagrams/, with its JSON and PNG, and shown in its feature."""
    if not NAME.fullmatch(name):
        raise records.Refused("name the picture after what it shows, such as FEAT-001.flow")
    match = FEATURE.match(name)
    feat = match.group(1) if match else ""
    rel = f"{paths.DIAGRAMS}/{name}.svg"
    accepted = False
    if feat:
        path, text, fm = records.read_feature(base, feat)
        accepted = fm.get("status") in (*records.ACCEPTED, *records.BUILT)
        if not accepted and not alt.strip():
            raise records.Refused("--alt says what the picture shows and which criteria")
        others = {p.stem for p in paths.diagram_files(base, f"{feat}.*.svg")} - {name}
        if len(others) >= PER_FEATURE:
            raise records.Refused(f"{feat} has two pictures already: {', '.join(sorted(others))}")
        if not re.search(rf"\b(?:{feat}|AC-{feat[5:]}-\d+)\b", json.dumps(spec)):
            raise records.Refused(f"its JSON names neither {feat} nor one of its criteria")
    svg, source = render({**records.style_of(base), **spec})
    fsio.atomic_write(
        base / paths.DIAGRAMS / f"{name}.json",
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
    )
    _companions(base / rel, svg, source)
    out = {"svg": rel, **raster.keep(base, rel), "shown_in": None}
    if feat and not accepted:
        text, said = embedding.with_place(text), embedding.alt_text(alt)
        new = embedding.embed(text, rel, said, f"../../{rel}")
        records.write(base, "draw", {path: hashing.stamp(new)})
        out["shown_in"] = feat
    elif accepted:
        out["next"] = f"{feat} is accepted: showing the picture in it is a change to it"
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("spec", type=Path, nargs="?")
    parser.add_argument("--name")
    parser.add_argument("--alt", default="")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--types", action="store_true")
    args = parser.parse_args(argv)
    if args.types:
        print("\n".join(types()))
        return 0
    if args.spec is None or bool(args.name) == bool(args.out):
        parser.error("give the JSON file, and --name (in a project) or --out (without one)")
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        if args.name:
            done = keep(find(args.project), spec, args.name, args.alt)
        else:
            if args.out.suffix != ".svg":
                raise records.Refused("--out names an .svg file; the PNG lands beside it")
            _companions(args.out, *render(spec))
            done = {"svg": str(args.out), **raster.keep_beside(args.out)}
        print(json.dumps(done, ensure_ascii=False, indent=1))
        return 0
    except ParagraphRequired as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except (project.WorkspaceError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
