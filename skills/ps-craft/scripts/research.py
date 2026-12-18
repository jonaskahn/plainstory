#!/usr/bin/env python3
"""Keep the web research behind an idea brief: a synthesis file, its citations, a checklist.

    research.py new       IDEA-<slug> [--cwd <project>] [--scope S]
    research.py check     IDEA-<slug>   every finding labelled; evidence cites a saved source
    research.py checklist IDEA-<slug>   open points and assumptions to research, for the owner

The host agent searches and reads the web; this script never does. Pages it cites are saved
as source snapshots with `to_md.py --source web --remote-url <url>` and cited as
`SRC-NNNN:Lx-Ly`. The synthesis lives in `analysis/research/IDEA-<slug>.md`; every finding is a
bullet that starts with `evidence:`, `reading:` or `guess:`. Evidence and reading cite a saved
source; a guess cites none and never closes a question.

Exit codes: 0 ok, 1 check failed or refused, 2 usage or file error.
"""

import argparse
import json
import re
import sys
from datetime import date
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

from kitlib import cite, frontmatter, fsio, markdown, paths, purpose, workspace  # noqa: E402

TEMPLATE = _here.parent / "assets" / "research.md"
LABELS = ("evidence", "reading", "guess")
FINDING = re.compile(r"^\s*[-*]\s+(?:\*\*)?([a-z]+)(?:\*\*)?\s*:\s*(.*)$", re.I)
QUESTION = re.compile(r"\bQ-\d{3}\b")
OPEN = re.compile(r"unknown\s*[—–-]+\s*open question", re.I)
CHANGES = "What this changes in the brief"


def research_path(base: Path, idea: str) -> Path:
    return base / paths.ANALYSIS / "research" / f"{idea}.md"


def new(base: Path, idea: str, today: date | None = None) -> Path:
    """Start the synthesis from the template; refuse when it exists or the brief does not."""
    if not purpose.brief_path(base, idea).is_file():
        raise ValueError(f"{idea} has no brief in analysis/ideas/; start the brief first")
    path = research_path(base, idea)
    if path.exists():
        raise ValueError(
            f"{path.relative_to(base).as_posix()} exists; add the next round to it and raise "
            "its `round`"
        )
    text = TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("<IDEA-slug>", idea)
    text = text.replace("<YYYY-MM-DD>", (today or date.today()).isoformat())
    fsio.atomic_write(path, text)
    return path


def _placeholder(text: str) -> bool:
    return bool(re.fullmatch(r"\s*<[^>]*>.*", text)) or "SRC-NNNN" in text


def check(base: Path, idea: str) -> dict:
    """Errors: an unlabelled finding, evidence without a saved source, a guess closing a Q."""
    path = research_path(base, idea)
    if not path.is_file():
        raise ValueError(f"no research for {idea}; run `research.py new {idea}`")
    parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
    if parsed.error:
        raise ValueError(f"{path.name}: {parsed.error}")
    fm = parsed.fm or {}
    errors: list[str] = []
    warnings: list[str] = []
    counts = dict.fromkeys(LABELS, 0)
    sources = cite.Sources(base)
    changes = 0
    for sec in markdown.iter_sections(parsed.body, 2, parsed.body_line):
        for number, line in sec.lines:
            text = line.strip()
            if not text.startswith(("- ", "* ")):
                continue
            if sec.name == CHANGES:
                if not _placeholder(text[2:]):
                    changes += 1
                continue
            match = FINDING.match(text)
            label = match.group(1).lower() if match else ""
            content = match.group(2) if match else text[2:]
            if _placeholder(content):
                continue
            where = f"L{number}"
            if label not in LABELS:
                errors.append(f"{where}: a finding starts with evidence:, reading: or guess:")
                continue
            counts[label] += 1
            found = cite.find(content)
            if label == "guess":
                if found:
                    errors.append(f"{where}: a guess cites a source; make it evidence or reading")
                if QUESTION.search(content):
                    errors.append(
                        f"{where}: a guess cannot close {QUESTION.search(content).group(0)}; "
                        "ask the owner or research it"
                    )
                continue
            if not found:
                errors.append(f"{where}: {label} needs a citation to a saved source (SRC-NNNN:Lx)")
                continue
            for problem in cite.problems(sources, content):
                bucket = errors if problem.severity == "error" else warnings
                bucket.append(f"{where}: {problem.message}")
    if counts["evidence"] + counts["reading"] and not changes:
        warnings.append(f"'{CHANGES}' is empty: say which brief sections the findings change")
    policy = str(fm.get("query_policy") or "")
    if policy not in ("owner-approved", "generalised"):
        errors.append("query_policy must be owner-approved or generalised")
    return {
        "idea": idea,
        "file": path.relative_to(base).as_posix(),
        "round": fm.get("round", 1),
        "counts": counts,
        "errors": errors,
        "warnings": warnings,
    }


def checklist(base: Path, idea: str) -> dict:
    """What to look up: assumptions marked research or test, and Unknown points in the brief."""
    brief = purpose.brief_path(base, idea)
    if not brief.is_file():
        raise ValueError(f"{idea} has no brief in analysis/ideas/")
    parsed = frontmatter.parse(brief.read_text(encoding="utf-8"))
    rel = brief.relative_to(base).as_posix()
    items: list[dict] = []
    for sec in markdown.iter_sections(parsed.body, 2, parsed.body_line):
        if sec.name == "Assumptions map":
            for number, line in sec.lines:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 4 or not line.strip().startswith("|"):
                    continue
                step = cells[3].lower()
                if cells[0].lower() == "assumption" or set(cells[0]) <= set("-: "):
                    continue
                if _placeholder(cells[0]) or step not in ("research", "test"):
                    continue
                items.append(
                    {
                        "point": cells[0],
                        "kind": "assumption",
                        "how": "web research" if step == "research" else "ask real users",
                        "importance": cells[1],
                        "line": f"{rel}:{number}",
                    }
                )
            continue
        for number, line in sec.lines:
            if OPEN.search(line) and not _placeholder(line.strip().lstrip("-* ")):
                items.append(
                    {
                        "point": line.strip().lstrip("-* ")[:160],
                        "kind": "unknown",
                        "section": sec.name,
                        "how": "web research or the owner",
                        "line": f"{rel}:{number}",
                    }
                )
    return {
        "idea": idea,
        "items": items,
        "note": (
            "Give the owner one line per item: the point, what to look for, where, why it "
            "matters. Keep each point `Unknown — open question` until a source or the owner "
            "settles it."
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("action", choices=["new", "check", "checklist"])
    parser.add_argument("idea")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.idea, cwd)
        base = workspace.scope_dir(root, scope)
        idea = args.idea.split(":")[-1]
        if args.action == "new":
            print(new(base, idea).relative_to(base).as_posix())
            return 0
        if args.action == "checklist":
            print(json.dumps(checklist(base, idea), indent=1))
            return 0
        result = check(base, idea)
        print(json.dumps(result, indent=1))
        return 1 if result["errors"] else 0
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
