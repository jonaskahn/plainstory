"""Review checks that the feature compiler and the lint gate share."""

from __future__ import annotations

import json
import re
from pathlib import Path

from kitlib import cite, ids, markdown, paths, rtm, schema
from kitlib import compile as compiler

_FILLER = (
    re.compile(r"<[^>\n]+>"),
    re.compile(r"is exercised", re.I),
    re.compile(r"the context of", re.I),
    re.compile(r"per-AC result", re.I),
    re.compile(r"observable:", re.I),
)
_OPTIONAL = tuple(n for n in schema.FEATURE_SECTIONS if n not in schema.FEATURE_REQUIRED)


def checks(doc, ctx, emit) -> None:
    """Emit L-071 and the later feature findings for one document."""
    if doc.feature_doc:
        _feature(doc, ctx, emit)
    if doc.tasks_raw:
        _filler(doc.tasks_raw, doc, emit)
    _links(doc, ctx, emit)
    _brief(doc, emit)
    _repeats(doc, emit)


def _brief(doc, emit) -> None:
    """L-087: the recap's brief says what the document is for and what it delivers, in one or
    two sentences of the agent's own words; a feature without one only warns. Only a feature
    takes a brief; the recap drops one from any other file."""
    from kitlib import recap  # recap reads groups; import here keeps it acyclic

    fm = doc.fm if isinstance(doc.fm, dict) else {}
    if recap.kind_of(Path(doc.path), fm) not in recap.BRIEFED:
        return
    stored = fm.get(recap.KEY) if isinstance(fm.get(recap.KEY), dict) else {}
    brief = str(stored.get("brief") or "").strip()
    if not brief:
        if doc.feature_doc:
            emit("L-087", 'no brief; write one with recap.py brief <file> --text "…"', sev="warn")
        return
    for problem in recap.brief_problems(brief, doc.body):
        emit("L-087", problem)
    if stored.get("brief_for") != recap.body_short(doc.body):
        emit(
            "L-087",
            "the brief was written for an older body; rewrite it, or keep it with "
            "recap.py brief <file> --confirm",
            sev="warn",
        )


def _feature(doc, ctx, emit) -> None:
    _filler(doc.body, doc, emit)
    _then(doc, emit)
    _frontmatter(doc, emit)
    _nones(doc, ctx, emit)
    _coverage(doc, ctx, emit)
    _size(doc, ctx, emit)
    _two_texts(doc, ctx, emit)


# A run of words this long, in two places, was copied (L-090). Shorter runs are how people name
# the same thing twice.
COPIED_WORDS = 14
_WORD = re.compile(r"[^\W_]+(?:[-.,/][^\W_]+)*", re.U)
_CITATION = re.compile(r"\([^()]*\b[A-Z]{2,}-\d{3,}[^()]*\)|\b[A-Z]{2,}-\d{3}(?:-\d+)*\b")


def _plain(line: str) -> str:
    return _CITATION.sub(" ", line.replace("**", "").replace("`", ""))


def _two_texts(doc, ctx, emit) -> None:
    """L-088: one rule ID with two wordings. Nobody can tell which one holds, so
    the owner decides; then one feature keeps the text and the others name the ID."""

    def key(text: str) -> str:
        return " ".join(_WORD.findall(re.split(r"\bExample:", _plain(text))[0].lower()))

    mine = rtm.rule_texts(doc.body)
    for other in ctx.docs if mine else []:
        if not other.feature_doc or other.spec_id >= doc.spec_id:
            continue
        if str(other.fm.get("status")) in ("withdrawn", "superseded"):
            continue
        theirs = rtm.rule_texts(other.body)
        for rule in sorted(mine.keys() & theirs.keys()):
            here, there = key(mine[rule]), key(theirs[rule])
            if here and there and here != there:
                line = _line_of(doc.raw, doc.raw.find(mine[rule][:40]))
                emit(
                    "L-088",
                    f"{rule} reads differently in {other.spec_id}; ask the owner which one holds",
                    line,
                    rule,
                )


def _units(body: str, first_line: int) -> list[tuple[str, int, list[str]]]:
    """(section, line, words) of every prose line; pictures, code and links are left out."""
    out = []
    for section in markdown.iter_sections(body, first_line=first_line):
        for number, line in section.lines:
            if line.lstrip().startswith(("#", "![", "- diagram", ">")):
                continue
            words = [w.lower() for w in _WORD.findall(_plain(line))]
            if len(words) >= COPIED_WORDS:
                out.append((section.name, number, words))
    return out


def _repeats(doc, emit) -> None:
    """L-090: the same long wording in two sections of a feature."""
    if not doc.feature_doc or doc.snapshot:
        return
    seen: dict[tuple[str, ...], str] = {}
    for section, number, words in _units(doc.body, doc.parsed.body_line):
        runs = [tuple(words[i : i + COPIED_WORDS]) for i in range(len(words) - COPIED_WORDS + 1)]
        hit = next((seen[r] for r in runs if seen.get(r, section) != section), None)
        if hit:
            emit("L-090", f"repeats {hit}; keep one and name its ID", number)
        for run in runs:
            seen.setdefault(run, section)


def _filler(text: str, doc, emit) -> None:
    for pattern in _FILLER:
        match = pattern.search(text)
        if match:
            emit(
                "L-074",
                f"template filler {match.group(0)!r}",
                _line_of(text, match.start()),
                doc.spec_id,
            )


def _then(doc, emit) -> None:
    for acid, ac in doc.ac.items():
        given, then = _clause(ac.text, "Given"), _clause(ac.text, "Then")
        if given and then and (given in then or re.search(r"\bGiven\b", then)):
            emit("L-075", f"{acid}: Then repeats Given", ac.line, acid)


def _frontmatter(doc, emit) -> None:
    fm = doc.fm
    for key in schema.DROPPED_FEATURE_KEYS:
        if key in fm:
            emit(
                "L-077",
                f"drop stored {key}; publish derives it or aliases already hold it",
                1,
                doc.spec_id,
            )
    pairs = (
        ("br", "Business rules", "BR-"),
        ("nfr", "Non-functional", "NFR-"),
        ("assets", "UI/UX", "ASSET-"),
    )
    for key, section, prefix in pairs:
        body_ids = _prefixed(doc.text(section) + "\n" + doc.text("Context"), prefix)
        fm_ids = _listed(fm.get(key), prefix)
        if body_ids != fm_ids:
            emit(
                "L-077",
                f"{key}: {sorted(fm_ids) or '[]'} disagrees with {sorted(body_ids) or '[]'}",
                doc.line(section),
                doc.spec_id,
            )
    cited = {item.source for item in cite.find(doc.raw)}
    listed = {str(item).split(":")[-1] for item in (fm.get("sources") or [])}
    if cited != listed:
        emit(
            "L-077",
            f"sources: {sorted(listed) or '[]'} does not match citations {sorted(cited) or '[]'}",
            1,
            doc.spec_id,
        )


def _nones(doc, ctx, emit) -> None:
    """L-078: a section with nothing to say is left out, never written as None."""
    for name in _OPTIONAL:
        if name in doc.sec and doc.text(name).strip().lower().startswith("none"):
            emit("L-078", f"{name} says None; drop the section", doc.line(name), doc.spec_id)
    legacy = [str(item) for item in doc.fm.get("legacy_ids") or []]
    coverage = _load_coverage(ctx.base, doc.spec_id) if legacy else None
    if coverage is None:
        return
    kinds = {row.get("disposition") for row in coverage.get("items") or []}
    if "ui" in kinds and not doc.text("UI/UX").strip():
        emit("L-078", "UI/UX is missing while the coverage map has a mockup", doc.line("UI/UX"))


def _coverage(doc, ctx, emit) -> None:
    legacy = [str(item) for item in doc.fm.get("legacy_ids") or []]
    if not legacy:
        return
    path = _coverage_path(ctx.base, doc.spec_id)
    if not path.is_file():
        emit("L-071", f"no coverage file at {path.name}", 1, doc.spec_id)
        return
    try:
        coverage = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        emit("L-071", f"coverage file is not readable: {exc}", 1, doc.spec_id)
        return
    source = str(coverage.get("source") or "")
    snapshot = ids.find_record(ctx.base / paths.SOURCES, source) if source else None
    if snapshot is None:
        emit(
            "L-071",
            f"coverage names {source or 'no snapshot'}, which is not in sources/",
            1,
            source,
        )
        return
    for problem in compiler.coverage_problems(
        snapshot.read_text(encoding="utf-8"), source, coverage
    ):
        emit("L-071", problem, 1, doc.spec_id)
    known = {d.spec_id for d in ctx.docs if d.spec_id} | set(doc.ac)
    for row in coverage.get("items") or []:
        for key in ("target", "question"):
            ref = str(row.get(key) or "")
            ident = ref.split(":")[-1]
            if ident and ident not in known and not ident.startswith("AC-"):
                emit(
                    "L-071", f"coverage target {ident} does not exist", row.get("start") or 1, ident
                )


def _size(doc, ctx, emit) -> None:
    # One table is one shape, however many rows it has.
    shapes = sum(not ac.row for ac in doc.ac.values())
    shapes += len(markdown.ac_tables(doc.sec.get("Acceptance criteria")))
    if shapes > 7:
        emit(
            "L-080",
            f"{shapes} acceptance criteria; the sizer target is 7 (a table counts once)",
            doc.line("Acceptance criteria"),
            doc.spec_id,
            "warn",
        )
    mine = _load_coverage(ctx.base, doc.spec_id)
    legacy = [str(item) for item in doc.fm.get("legacy_ids") or []]
    if not mine or len(legacy) != 1 or mine.get("sizing_dec"):
        return
    actor, page, source = mine.get("actor") or "", mine.get("page") or "", mine.get("source") or ""
    if not actor or not page:
        return
    for other in ctx.docs:
        if other.spec_id == doc.spec_id or not other.feature_doc:
            continue
        other_ids = [str(item) for item in other.fm.get("legacy_ids") or []]
        if len(other_ids) != 1:
            continue
        theirs = _load_coverage(ctx.base, other.spec_id)
        if not theirs or theirs.get("sizing_dec"):
            continue
        if (
            theirs.get("source") == source
            and (theirs.get("actor") or "").casefold() == actor.casefold()
            and (theirs.get("page") or "").casefold() == page.casefold()
        ):
            emit(
                "L-080",
                f"{legacy[0]} and {other_ids[0]} share an actor and screen and were not bundled",
                1,
                doc.spec_id,
            )
            return


def _links(doc, ctx, emit) -> None:
    """Relative Markdown links must resolve.

    An imported snapshot keeps its source's own relative links, whose targets the importer
    flattens into one file per source. A link in a snapshot is evidence of what the source
    said, not a claim about this project, so a broken one is reported once per snapshot — as
    a note, never per line and never per link.
    """
    base = Path(ctx.base)
    source = (base / doc.path).parent
    if str(doc.path).startswith(f"{paths.SOURCES}/"):
        broken = 0
        for match in re.finditer(r"\[[^\]]*\]\(([^)\s]+)", doc.raw):
            href = match.group(1)
            if href.startswith(("#", "http://", "https://", "mailto:")):
                continue
            path = href.split("#", 1)[0]
            if not path.endswith(".md"):
                continue
            target = (source / path).resolve()
            try:
                inside = target.is_relative_to(base.resolve())
            except OSError:
                inside = False
            if not inside or not target.is_file():
                broken += 1
        if broken:
            emit(
                "L-072",
                f"snapshot keeps {broken} relative link(s) from its source that do not resolve "
                "here; the source text is evidence, so this is a note",
                1,
                doc.spec_id,
                sev="warn",
            )
        return
    for match in re.finditer(r"\[[^\]]*\]\(([^)\s]+)", doc.raw):
        href = match.group(1)
        if href.startswith(("#", "http://", "https://", "mailto:")):
            continue
        path = href.split("#", 1)[0]
        if not path.endswith(".md"):
            continue
        target = (source / path).resolve()
        try:
            target.relative_to(base.resolve())
        except ValueError:
            emit("L-072", f"link leaves the project: {href}", 1, doc.spec_id)
            continue
        if not target.is_file():
            emit("L-072", f"link does not resolve: {href}", 1, doc.spec_id)


def _clause(text: str, word: str) -> str:
    match = re.search(rf"(?im)^\s*-?\s*\*\*{word}\*\*\s*(.+)$", text)
    if match:
        return match.group(1).strip()
    match = re.search(rf"(?im)^\s*{word}\s+(.+)$", text)
    return match.group(1).strip() if match else ""


def _prefixed(text: str, prefix: str) -> set[str]:
    return {ref.id for ref in ids.find_refs(text) if ref.id.startswith(prefix)}


def _listed(value, prefix: str) -> set[str]:
    values = value if isinstance(value, list) else []
    return {
        str(item).split(":")[-1] for item in values if str(item).split(":")[-1].startswith(prefix)
    }


def _coverage_path(base: Path, feat: str) -> Path:
    return paths.coverage_file(base, feat)


def _load_coverage(base: Path, feat: str) -> dict | None:
    if not ids.matches_type("feature", feat):
        return None
    path = _coverage_path(base, feat)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _line_of(text: str, offset: int) -> int:
    return text[:offset].count("\n") + 1
