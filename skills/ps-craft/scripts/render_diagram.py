#!/usr/bin/env python3
"""Render validated offline HTML or standalone SVG. Exit 0 written, 2 invalid, 3 use prose,
4 written but the drawing has faults a reader will see.

    render_diagram.py spec.json diagrams/FEAT-001.flow.svg
    render_diagram.py png --scope-root <project> [--all | --feat FEAT-NNN] [--force]

`png` makes the PNG twin of each diagram (`diagrams/FEAT-001.flow.png` beside its SVG). A picture
that is kept gets one by itself (draw_request.py save, embed_diagram.py), and ps-ship makes the
missing or stale ones before a publish; `png` makes them by hand. The docs embed the SVG. It uses
the first converter on this machine (kitlib/raster.py). Without `--feat` it does every diagram.
Exit 0 made or fresh, 2 usage or file error, 3 no converter: a JSON question on stdout (ask the
person to install one, or to skip the PNGs; the SVGs are untouched).
"""

from __future__ import annotations

import argparse
import importlib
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
import draw_check
import draw_choice
import draw_engine
import draw_legacy
import draw_look
import draw_page
from draw_common import ParagraphRequired
from draw_page import standalone
from draw_types import LEGACY, MERMAID, STRUCTURED, TEMPLATES, TYPES, available

from kitlib import ids, live, paths, raster, workspace  # noqa: E402
from kitlib.fsio import atomic_write

WIDE = 1500


def module(kind):
    if kind not in STRUCTURED:
        raise ValueError("unknown structured type")
    return importlib.import_module("draw_types." + kind.replace("-", "_"))


def validate(spec):
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("type"), str)
        or spec["type"] not in TYPES
    ):
        raise ValueError("choose one of the supported visual types")
    kind = spec["type"]
    if kind not in available():
        raise ValueError(f"type {kind} is not in this build; available: {', '.join(available())}")
    if kind in TEMPLATES:
        raise ValueError(
            f"{kind} is a template type; copy assets/{kind}-template.html "
            "and edit, then check offline/borders"
        )
    if kind in LEGACY:
        return draw_legacy.validate(spec)
    return module(kind).validate(spec)


def render(spec):
    validate(spec)
    return draw_page.render(spec)


def review(spec):
    """(faults, notes) of the finished drawing: the best of the layouts that were tried."""
    validate(spec)
    canvas = draw_engine.build(spec)
    count = len(draw_check.crossings(canvas))
    notes = [f"lines cross in {count} place{'s' if count > 1 else ''}"] if count else []
    width = canvas.bounds[2] - canvas.bounds[0]
    if width > WIDE:
        notes.append(f"{round(width)} pixels wide, so the text gets small on a page")
    return draw_check.faults(canvas), notes


def layout(spec):
    validate(spec)
    return draw_engine.layout(spec)


def mermaid(spec):
    validate(spec)
    if spec["type"] not in MERMAID:
        return None
    return draw_page.mermaid(spec)


def feature_diagrams(base: Path, feat: str) -> list[str]:
    """The diagrams one feature shows: those its file (tasks included) and its change requests
    embed, and those named after it (`diagrams/FEAT-001.*.svg`)."""
    if not ids.matches_type("feature", feat):
        raise ValueError(f"{feat} is not a feature ID such as FEAT-002")
    found: list[str] = []
    doc = paths.feature_doc(base, feat)
    texts = [doc] if doc.is_file() else []
    texts += [p for p in sorted((base / paths.CHANGES).glob("CR-*.md")) if _cr_of(base, p) == feat]
    for path in texts:
        found += [r["svg"] for r in raster.embedded(path.read_text("utf-8"), path.parent, base)]
    found += [f"{paths.DIAGRAMS}/{p.name}" for p in paths.diagram_files(base, f"{feat}.*.svg")]
    if not found and not doc.is_file():
        raise ValueError(f"{feat} has no feature file and no diagrams")
    return list(dict.fromkeys(found))


def _cr_of(base: Path, path: Path) -> str | None:
    found = paths.find_cr(base, path.stem)
    return found[0] if found else None


def png_main(argv) -> int:
    parser = argparse.ArgumentParser(prog="render_diagram.py png", description=__doc__)
    parser.add_argument("--scope-root", type=Path, default=Path("."), help="project folder")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--all", action="store_true", help="every diagram (the default)")
    which.add_argument("--feat", help="only the diagrams of this feature, such as FEAT-001")
    parser.add_argument("--force", action="store_true", help="remake fresh PNGs too")
    args = parser.parse_args(argv)
    base = args.scope_root.resolve()
    try:
        if not (base / paths.MANIFEST).is_file():
            raise ValueError(f"{base} is not a project folder (no {paths.MANIFEST})")
        if args.feat:
            svgs = feature_diagrams(base, args.feat)
        else:
            svgs = [f"{paths.DIAGRAMS}/{p.name}" for p in paths.diagram_files(base, "*.svg")]
        result = raster.ensure(base, svgs, force=args.force)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if result["ask"]:
        print(json.dumps({"ask": result["ask"], "made": result["made"]}, indent=1))
        return 3
    result.pop("ask")
    result.pop("left")
    print(json.dumps(result, indent=1))
    return 0


@live.fresh_after
def main(argv=None):
    args_in = sys.argv[1:] if argv is None else list(argv)
    if args_in[:1] == ["png"]:
        return png_main(args_in[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "spec", type=Path, nargs="?", help="validated JSON, see the matching type reference"
    )
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="separate .html or .svg output; supported Mermaid sidecar",
    )
    parser.add_argument(
        "--list-types", action="store_true", help="print the types this build supports and exit"
    )
    parser.add_argument(
        "--style",
        choices=list(draw_look.STYLES),
        help="draw in this style once; the saved choice lives in project.yaml (drawing_style.py)",
    )
    args = parser.parse_args(args_in)
    if args.list_types:
        print("\n".join(available()))
        return 0
    if args.spec is None or args.output is None:
        parser.error("spec and output are required unless --list-types is given")
    try:
        if (
            args.output.suffix not in {".html", ".svg"}
            or args.output.resolve() == args.spec.resolve()
        ):
            raise ValueError("output must be a separate .html or .svg file")
        project = draw_choice.project_of(args.spec)
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        spec = draw_choice.resolve(spec, project, args.style)
        page, source = render(spec)
        faults, notes = review(spec)
        output = standalone(page) if args.output.suffix == ".svg" else page
        # Preflight all sidecars before writing any artifact.
        paths = [args.output] + ([args.output.with_suffix(".mmd")] if source is not None else [])
        if any(p.resolve() == args.spec.resolve() or p.is_dir() for p in paths):
            raise ValueError("output or companion collides with input/directory")
        atomic_write(args.output, output)
        if source is not None:
            atomic_write(paths[1], source)
        print(args.output)
        if project is not None and "style" not in spec:
            notes.append("no style chosen for this project yet: drawing_style.py recommend")
        for row in notes:
            print(f"note: {row}", file=sys.stderr)
        for row in faults:
            print(f"fault: {row}", file=sys.stderr)
        if faults:
            print(
                "No layout draws this cleanly. Shorten the text or split it into two drawings.",
                file=sys.stderr,
            )
            return 4
        return 0
    except ParagraphRequired as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except workspace.WorkspaceError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
