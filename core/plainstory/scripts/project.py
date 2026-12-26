#!/usr/bin/env python3
"""Make, check and hand over a Plainstory project in a chat.

    project.py new NAME [--key REF]             a project folder here
    project.py open FILE.zip                    unpack a project the person attached
    project.py show [ITEM]                      where the project, or one item, stands
    project.py check [ITEM]                     what is wrong with it; exit 1 when a point holds it
    project.py pack [--out FILE.zip]            check, then one ZIP to give to the person

    project.py source FILE [--title T] [--from WHERE] [--original FILE] [--redact]
    project.py cite SRC-0001 "14 days"          the lines that say it, each with its citation
    project.py idea TITLE                       an idea brief from its template
    project.py next br                          the next free ID of a kind: br, bo, nfr-perf …
    project.py objective TITLE [--why W]        a business objective a Goal points to
    project.py ask QUESTION --affects ITEM --option "answer -> what it changes" (two or more)
                   [--suggest A --why REASON] [--matters TEXT] [--minor]
    project.py answer Q-001 ANSWER --name NAME
    project.py decide IDEA-x QUESTION ANSWER    a choice made while talking about the idea

    project.py agree IDEA-x --hash H --name N   the person's yes to the purpose they were shown
    project.py split IDEA-x --group G --feature TITLE (one or more) --name N
    project.py accept FEAT-001 --hash H --name N    their yes to the feature they were shown
    project.py tasks FEAT-001                   the tasks fit the feature as it reads now
    project.py confirm FEAT-001 --name N        their yes to the tasks
    project.py change FEAT-001 --title T --why W --row "AC-001-2 | change | owner" --name N
    project.py reach ITEM | "some words"        every place a change has to look at

Every command takes --project FOLDER; without it the project is the current folder, or the one
project folder inside it. NAME after --name is the person's own, as they gave it in the chat.
Exit codes: 0 done, 1 refused or something to fix, 2 wrong use or a file that cannot be read.
"""

from __future__ import annotations

import argparse
import json
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

_shared = Path(__file__).resolve().parent.parent / "_shared" / "scripts"
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: {_shared} is missing; unpack the whole skill folder again")
sys.path.insert(0, str(_shared))

import checks  # noqa: E402
import records  # noqa: E402

from kitlib import fsio, hashing, paths, project, purpose  # noqa: E402

# A project is text and pictures. A bigger or stranger archive is not one, so it is not unpacked.
MAX_FILES, MAX_BYTES = 5000, 200 * 1024 * 1024
LEFT_OUT = (paths.GENERATED, paths.RUN, ".git")
CLOCK = (2020, 1, 1, 0, 0, 0)


def find(given: Path | None) -> Path:
    start = (given or Path.cwd()).resolve()
    if project.is_project(start):
        return start
    inside = [p for p in sorted(start.iterdir()) if p.is_dir() and project.is_project(p)]
    if len(inside) == 1:
        return inside[0]
    if inside:
        names = ", ".join(p.name for p in inside)
        raise records.Refused(f"there are several projects here ({names}); name one with --project")
    raise records.Refused(f"no project in {start}: make one (new) or open the person's ZIP (open)")


def unpack(archive: Path, into: Path) -> Path:
    """The project in a ZIP, unpacked under `into`. Nothing outside that folder is written."""
    with zipfile.ZipFile(archive) as zipped:
        entries = [i for i in zipped.infolist() if not i.is_dir()]
        if len(entries) > MAX_FILES or sum(i.file_size for i in entries) > MAX_BYTES:
            raise records.Refused("this ZIP is too big to be a project")
        homes = [
            PurePosixPath(i.filename).parent
            for i in entries
            if PurePosixPath(i.filename).name == project.FLAT_MANIFEST
        ]
        if not homes:
            raise records.Refused(f"this ZIP holds no project ({project.FLAT_MANIFEST} is missing)")
        home = min(homes, key=lambda p: len(p.parts))
        name = home.name or archive.stem
        root = (into / project.folder_slug(name)).resolve()
        if root.exists():
            raise records.Refused(f"{root} exists already; work there, or remove it first")
        for info in entries:
            path = PurePosixPath(info.filename)
            if not path.is_relative_to(home):
                continue
            inner = path.relative_to(home)
            target = (root / Path(*inner.parts)).resolve()
            unsafe = path.is_absolute() or ".." in path.parts or "\\" in info.filename
            if unsafe or stat.S_ISLNK(info.external_attr >> 16) or not target.is_relative_to(root):
                raise records.Refused(f"this ZIP holds an unsafe path: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zipped.read(info))
    if not project.is_project(root):
        raise records.Refused(f"{project.FLAT_MANIFEST} in this ZIP is not a Plainstory project")
    return root


def pack(base: Path, out: Path) -> int:
    """Every file of the project but the ones the full edition makes again; returns the count."""
    records.note_edits(base)
    fsio.atomic_write(base / paths.VIEW_NAME, checks.board(base))
    files = []
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base).as_posix()
        kept = path.is_file() and not path.is_symlink() and path.resolve() != out.resolve()
        if kept and not any(rel == skip or rel.startswith(f"{skip}/") for skip in LEFT_OUT):
            files.append((path, rel))
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zipped:
        for path, rel in files:
            info = zipfile.ZipInfo(f"{base.name}/{rel}", CLOCK)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            zipped.writestr(info, path.read_bytes())
    return len(files)


def _report(found: list[checks.Finding]) -> int:
    for item in found:
        print(item)
    holding = sum(f.holds for f in found)
    print(f"{holding} to fix, {len(found) - holding} to weigh")
    return 1 if holding else 0


def _hold(found: list[checks.Finding]) -> None:
    held = [str(f) for f in found if f.holds]
    if held:
        raise records.Refused("not yet:\n" + "\n".join(held))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--project", type=Path, help="the project folder")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name: str, *words: str) -> argparse.ArgumentParser:
        one = sub.add_parser(name)
        one.add_argument("--project", type=Path, default=argparse.SUPPRESS)
        for word in words:
            one.add_argument(word)
        return one

    add("new", "title").add_argument("--key", default="")
    add("open", "file")
    for name in ("show", "check"):
        add(name).add_argument("item", nargs="?", default="")
    add("pack").add_argument("--out", type=Path)
    one = add("source")
    one.add_argument("file", type=Path)
    one.add_argument("--title", default="")
    one.add_argument("--from", dest="origin", default="")
    one.add_argument("--original", type=Path)
    one.add_argument("--redact", action="store_true")
    add("cite", "item", "words")
    add("idea", "title")
    add("objective", "title").add_argument("--why", default="")
    add("next", "kind")
    one = add("ask", "title")
    one.add_argument("--affects", action="append", required=True)
    one.add_argument("--option", action="append", default=[])
    one.add_argument("--suggest", default="")
    one.add_argument("--why", default="")
    one.add_argument("--matters", default="")
    one.add_argument("--minor", action="store_true", help="it holds nothing back")
    add("answer", "item", "said").add_argument("--name", required=True)
    add("decide", "item", "title", "said")
    for name in ("agree", "accept"):
        one = add(name, "item")
        one.add_argument("--hash", required=True, help="the hash shown with the text")
        one.add_argument("--name", required=True)
    one = add("split", "item")
    one.add_argument("--group", required=True)
    one.add_argument("--feature", action="append", required=True)
    one.add_argument("--name", required=True)
    add("tasks", "item")
    add("confirm", "item").add_argument("--name", required=True)
    one = add("change", "item")
    for flag in ("--title", "--why", "--name"):
        one.add_argument(flag, required=True)
    one.add_argument("--row", action="append", required=True)
    add("reach", "item")
    return parser


def run(args: argparse.Namespace) -> int:
    if args.command == "new":
        print(records.create((args.project or Path.cwd()).resolve(), args.title, args.key))
        return 0
    if args.command == "open":
        root = unpack(Path(args.file), (args.project or Path.cwd()).resolve())
        print(f"{root}\n\n{checks.board(root)}", end="")
        return 0
    base = find(args.project)
    item = getattr(args, "item", "")
    if args.command == "show":
        print(checks.show(base, item) if item else checks.board(base).rstrip())
    elif args.command == "check":
        if item:
            records.known(base, item)
        return _report(checks.check(base, item))
    elif args.command == "pack":
        out = (args.out or base.parent / f"{base.name}.zip").resolve()
        count = pack(base, out)
        print(f"{out} ({count} files)")
        _report(checks.check(base))
    elif args.command == "source":
        found = records.add_source(
            base, args.file, args.title, args.origin, args.original, args.redact
        )
        print(json.dumps(found, ensure_ascii=False))
    elif args.command == "cite":
        print("\n".join(records.quote(base, item, args.words)))
    elif args.command == "next":
        print(records.next_id(base, args.kind))
    elif args.command == "idea":
        print(records.idea(base, args.title))
    elif args.command == "objective":
        print(*records.objective(base, args.title, args.why))
    elif args.command == "ask":
        asked = records.ask(
            base,
            args.title,
            args.affects,
            args.option,
            args.suggest,
            args.why,
            args.matters,
            not args.minor,
        )
        print(*asked)
    elif args.command == "answer":
        done = records.answer(base, item, args.said, args.name)
        print(f"{item} is answered; {done['decision']} keeps it")
        if done["affects"]:
            print(f"now bring its words into {', '.join(done['affects'])}, and show the new text")
    elif args.command == "decide":
        records.decide(base, item, args.title, args.said)
    elif args.command == "agree":
        _hold(checks.check_idea(base, item))
        print(f"{item} agreed: {hashing.short(records.agree(base, item, args.hash, args.name))}")
    elif args.command == "split":
        done = records.split(base, item, args.group, args.feature, args.name)
        for feat, title in done["features"].items():
            print(f"{feat} {title}: features/{done['group']}/{feat}.md")
    elif args.command == "accept":
        _hold(checks.check_feature(base, item))
        done = records.accept(base, item, args.hash, args.name)
        print(f"{item} accepted by {done['by']}: {hashing.short(done['hash'])}")
    elif args.command == "tasks":
        records.tasks_written(base, item)
        return _report(checks.check_tasks(base, item))
    elif args.command == "confirm":
        records.may_confirm(base, item)
        _hold(checks.check_tasks(base, item))
        records.confirm(base, item, args.name)
        print(f"the tasks of {item} are agreed")
    elif args.command == "change":
        print(records.change(base, item, args.title, args.why, args.row, args.name))
    elif args.command == "reach":
        found = checks.reach(base, item)
        print("\n".join(found) if found else "nothing names it")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return run(args)
    except (records.Refused, purpose.project.WorkspaceError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
