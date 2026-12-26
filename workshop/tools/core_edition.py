#!/usr/bin/env python3
"""Keep the core edition (``core/plainstory``) on the same rules as the full one.

Core is one small skill for chat apps that take an uploaded ZIP. Its guide, its references and
its two scripts are written by hand. Everything under ``core/plainstory/_shared`` comes from the
full edition and is never edited there:

- the Python modules its scripts import, followed through the AST, from ``skills/_shared`` and
  the drawing engine of ``ps-craft``;
- the rule files both editions follow, with the edits listed below where a line names a script or
  a file core does not have;
- the feature and idea templates, the drawing theme and the licence.

An edit names the words it replaces. When full's text changes there, ``--write`` stops and asks
for a new edit, so a rule cannot change in one edition only. ``--check`` fails on any difference,
on a file core names but does not ship, and past the file budget.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "_shared" / "scripts"))
import bundle  # noqa: E402

CORE = Path("core/plainstory")
NAME = "plainstory"
SHARED = "_shared"
# Gemini Enterprise takes 100 files in one skill; the rest is room to grow.
FILE_CAP = 90
DESCRIPTION_CAP = 1024
# Loaded only for drawing types core does not have.
NOT_NEEDED = {"draw_boards", "draw_plots"}
TYPES = ("flowchart", "swimlane", "sequence", "state", "journey", "feature-map")
CRAFT = Path("skills/ps-craft")
FULL = Path("skills/_shared")

Edit = tuple[str, str]
# From the line that starts with the first text to the line that starts with the second (or to
# the end): left out.
Cut = tuple[str, str]


class CoreError(ValueError):
    """Core and full no longer fit together; the message says what to change."""


# ---- what is copied, and the few words that change on the way -----------------------------------

RULES: dict[str, tuple[Path, list[Edit], list[Cut]]] = {
    "ac-writing.md": (
        CRAFT,
        [
            (
                "lint, the task trace and the console\n  read it so.",
                "the check and the full edition\n  read it so.",
            ),
            (
                "also\npass lint and the illustration count. Put them in this layout when "
                "you\namend one.",
                "also\npass the check. Put them in this layout when you amend one.",
            ),
            ("Reviewers run these checks (`references/debate.md`); they are not", "They are not"),
        ],
        [],
    ),
    "business-rules.md": (CRAFT, [], []),
    "invest.md": (
        CRAFT,
        [
            ("- `depth: light`: usually", "- A small idea: usually"),
            ("- `depth: full`: as many", "- A large one: as many"),
            (
                "A six-column INVEST table\n(`scripts/invest.py check`) is also accepted and shown "
                "on the board, but optional.",
                "",
            ),
        ],
        [],
    ),
    "coverage.md": (
        CRAFT,
        [("test (`references/discover.md`).", "test (`references/discover.md`, Not sure).")],
        [],
    ),
    "intent-check.md": (
        CRAFT,
        [
            ("(`discover.py decide`)", "(`project.py decide`)"),
            (
                "  - `research`: the web can say (`references/research-tracks.md`);",
                "  - `research`: published facts can say; search the web when this chat can, "
                "and cite the page;",
            ),
        ],
        [],
    ),
    "question-bank.md": (
        CRAFT,
        [
            (
                "for Discover (`references/discover.md`) and the clarity gate, grouped",
                "for Discover (`references/discover.md`), grouped",
            ),
        ],
        [
            ("When the owner answers in the same conversation during Discover", "## Common level"),
            ("## Recording answers", ""),
        ],
    ),
    "nfr-defaults.md": (CRAFT, [], []),
    "untrusted-content.md": (FULL, [], []),
    "agent-style.md": (
        FULL,
        [
            ("(lint L-014 counts it)", "(the check counts it)"),
            (" Lint warns (L-088, L-090).", ""),
            (
                "The one home of these lists: `style_check.py` reads them from here. A Vague",
                "A Vague",
            ),
        ],
        [("## Check", "## Example")],
    ),
    "stop-and-ask.md": (
        FULL,
        [
            (
                "In a parallel batch the lead merges the workers' questions and asks five at a "
                "time. Use this shape:",
                "Use this shape:",
            ),
            ("question (`--non-blocking`) changes", "question (`--minor`) changes"),
            (
                '(`record.py q answer Q-NNN --answer "Assumed <value>"`), decided by the owner, or '
                "by the agent\nwhere ps-craft's `governance.md` (Who confirmed) allows it. A",
                '(`project.py answer Q-NNN "Assumed <value>"`), decided by the owner. A',
            ),
            (
                " Before an item has an ID, use ASK-n in\nthe provisional analysis. Once the item "
                "exists, move it to a Q with the shared script.",
                "",
            ),
        ],
        [("Finishing a station alone", 'Offer "show evidence"')],
    ),
    "task-format.md": (
        FULL,
        [
            ("is accepted (`chain.md`). Everything", "is accepted. Everything"),
            (" (`chain.py confirm`). A nested CR", " (`project.py confirm`). A nested CR"),
            (" It sets the task's wave (`chain.md`).", ""),
            (" The task check (`chain.py check FEAT-NNN`) checks", " The check looks at"),
            (
                " Task progress differs from the graph's delivery states\n(`status-map.md`).",
                "",
            ),
        ],
        [
            ("ps-craft owns the breakdown", "## Shape"),
            ("- ps-ship writes `Blocked because:`", "The task check refuses"),
        ],
    ),
}
TEMPLATES: dict[str, list[Edit]] = {
    "idea-brief.md": [
        ("(references/intent-check.md)", "(_shared/references/intent-check.md)"),
        ("(`discover.py decide`)", "(`project.py decide`)"),
    ],
    "jira-feature.md": [],
}


# ---- the parts ----------------------------------------------------------------------------------


def _sources(root: Path) -> dict[str, Path]:
    """Module name -> file, for every module core may take from full."""
    found = {}
    for path in (root / CRAFT / "scripts").glob("*.py"):
        found[path.stem] = path
    for path in (root / FULL / "scripts/kitlib").glob("*.py"):
        found[f"kitlib.{path.stem}"] = path
    found["draw_types"] = root / CRAFT / "scripts/draw_types/__init__.py"
    return found


def _imports(path: Path, known: dict[str, Path]) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
    return {name for name in names if name in known and name not in NOT_NEEDED}


def modules(root: Path) -> dict[str, Path]:
    """Path under ``_shared`` -> source, for every module core's own scripts lead to."""
    known = _sources(root)
    todo = {n for p in (root / CORE / "scripts").glob("*.py") for n in _imports(p, known)}
    seen: set[str] = {"kitlib.__init__"}
    while todo:
        name = todo.pop()
        if name not in seen:
            seen.add(name)
            todo |= _imports(known[name], known)
    out = {}
    for name in seen:
        path = known[name]
        home = root / (FULL if name.startswith("kitlib.") else CRAFT)
        out[path.relative_to(home).as_posix()] = path
    return out


def _edited(name: str, text: str, edits: list[Edit], cuts: list[Cut] = ()) -> str:
    for old, new in edits:
        if text.count(old) != 1:
            raise CoreError(
                f"{name}: full's text changed at {old[:60]!r}; decide what core says there and "
                "change its edit in workshop/tools/core_edition.py"
            )
        text = text.replace(old, new)
    lines = text.split("\n")
    for start, end in cuts:
        first = next((i for i, line in enumerate(lines) if line.startswith(start)), None)
        after = range(first + 1, len(lines)) if first is not None else ()
        last = next((i for i in after if lines[i].startswith(end)), None) if end else len(lines)
        if first is None or last is None:
            raise CoreError(f"{name}: the part from {start!r} to {end!r} is no longer there")
        del lines[first:last]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).rstrip() + "\n"


def _own_paths(text: str, copied: set[str]) -> str:
    """Point `references/x.md` at the copy when x.md is one, else at core's own file."""

    def place(match: re.Match) -> str:
        return f"{SHARED}/{match[0]}" if match[1] in copied else match[0]

    text = re.sub(r"_shared/references/", "references/", text)
    return re.sub(r"(?<![\w/-])references/([\w-]+\.md)", place, text)


def _type_text(root: Path, kind: str) -> str:
    name = f"type-{kind}.md"
    text = (root / CRAFT / "references" / name).read_text(encoding="utf-8")
    shared = "Shared fields, colours and checks: `references/style.md`. The"
    edits = [(shared, "Fields every type shares: `references/pictures.md`. The")]
    return _edited(name, text, edits, [("## Files", "")])


def expected(root: Path) -> dict[str, bytes]:
    """Path under ``core/plainstory`` -> content, for every generated file."""
    out = {f"{SHARED}/{rel}": p.read_bytes() for rel, p in sorted(modules(root).items())}
    copied = {*RULES, *(f"type-{kind}.md" for kind in TYPES)}
    texts = {f"type-{kind}.md": _type_text(root, kind) for kind in TYPES}
    for name, (home, edits, cuts) in RULES.items():
        text = (root / home / "references" / name).read_text(encoding="utf-8")
        texts[name] = _edited(name, text, edits, cuts)
    for name, text in texts.items():
        out[f"{SHARED}/references/{name}"] = _own_paths(text, copied).encode("utf-8")
    for name, edits in TEMPLATES.items():
        text = (root / CRAFT / "assets" / name).read_text(encoding="utf-8")
        out[f"{SHARED}/assets/{name}"] = _edited(name, text, edits).encode("utf-8")
    out[f"{SHARED}/assets/theme.css"] = (root / CRAFT / "assets/theme.css").read_bytes()
    out["LICENSE"] = (root / "LICENSE").read_bytes()
    return out


# ---- the folder as it ships ---------------------------------------------------------------------


def files(root: Path) -> list[Path]:
    """Every file of core, own and generated."""
    folder = root / CORE
    found = [p for p in folder.rglob("*") if p.is_file()]
    return sorted(p for p in found if not bundle.is_junk(p.relative_to(folder)))


_NAMED = re.compile(
    r"(?<![\w./-])((?:_shared/)?(?:references|assets|scripts)/[\w./-]+\.(?:md|py|css|html|json))"
)
_COMMAND = re.compile(r"\b(project|draw)\.py ([a-z]+)\b")
_FULL_ONLY = re.compile(r"\bps-(?:start|craft|ship|view|explain)\b|\b(?:record|chain|graph)\.py\b")


def _text_problems(root: Path, path: Path, commands: set[str]) -> list[str]:
    rel = path.relative_to(root / CORE).as_posix()
    text = path.read_text(encoding="utf-8")
    out = []
    for name in sorted(set(_NAMED.findall(text))):
        if not (root / CORE / name).is_file():
            out.append(f"{rel} names {name}, which core does not ship")
    for script, command in sorted(set(_COMMAND.findall(text))):
        if script == "project" and command not in commands:
            out.append(f"{rel} names project.py {command}, which is no command")
    for name in sorted(set(_FULL_ONLY.findall(text))):
        out.append(f"{rel} names {name}, which only the full edition has")
    return out


def commands(root: Path) -> set[str]:
    """The commands project.py lists in its own help."""
    text = (root / CORE / "scripts/project.py").read_text(encoding="utf-8")
    return set(re.findall(r"^    project\.py ([a-z]+)", text, re.M))


def frontmatter_problems(root: Path) -> list[str]:
    from kitlib import frontmatter

    parsed = frontmatter.parse((root / CORE / "SKILL.md").read_text(encoding="utf-8"))
    fm = parsed.fm or {}
    out = [] if not parsed.error else [f"SKILL.md: {parsed.error}"]
    if fm.get("name") != NAME or CORE.name != NAME:
        out.append(f"SKILL.md: the name must be {NAME}, like its folder")
    description = str(fm.get("description") or "")
    if not description or len(description) > DESCRIPTION_CAP or re.search(r"[<>]", description):
        out.append(f"SKILL.md: the description needs 1 to {DESCRIPTION_CAP} characters, no < or >")
    return out


def check(root: Path) -> list[str]:
    folder = root / CORE
    want = expected(root)
    have = {p.relative_to(folder).as_posix(): p for p in files(root)}
    generated = {rel for rel in have if rel.startswith(f"{SHARED}/") or rel == "LICENSE"}
    out = [f"{CORE}/{rel} is missing" for rel in sorted(set(want) - set(have))]
    out += [f"{CORE}/{rel} is not made from full" for rel in sorted(generated - set(want))]
    out += [
        f"{CORE}/{rel} differs from what full gives"
        for rel in sorted(generated & set(want))
        if have[rel].read_bytes() != want[rel]
    ]
    if out:
        out.append("run: python3 workshop/tools/core_edition.py --write")
    if len(have) > FILE_CAP:
        out.append(f"core holds {len(have)} files; at most {FILE_CAP}")
    if "SKILL.md" not in have:
        return [*out, "core/plainstory/SKILL.md is missing"]
    out += frontmatter_problems(root)
    known = commands(root)
    for rel, path in have.items():
        if rel.endswith(".md"):
            out += _text_problems(root, path, known)
    if (root / "skills" / NAME).exists():
        out.append(f"skills/{NAME} would be installed next to full; core lives in {CORE}")
    return out


def write(root: Path) -> list[str]:
    """Write every generated file that differs and drop the ones full no longer gives."""
    folder = root / CORE
    want = expected(root)
    changed = []
    for rel, data in want.items():
        path = folder / rel
        if not path.is_file() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            changed.append(rel)
    for path in files(root):
        rel = path.relative_to(folder).as_posix()
        if rel.startswith(f"{SHARED}/") and rel not in want:
            path.unlink()
            changed.append(rel)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="fail when core and full differ")
    group.add_argument("--write", action="store_true", help="make core's shared files again")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.write:
            for rel in write(root):
                print(f"updated {CORE}/{rel}")
            return 0
        problems = check(root)
        for problem in problems:
            print(problem, file=sys.stderr)
        if not problems:
            print(f"core: {len(files(root))} files, on full's rules")
        return 1 if problems else 0
    except CoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
