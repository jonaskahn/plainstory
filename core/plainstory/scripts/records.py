"""Everything this skill writes into a project: sources, questions, decisions, features, agreements.

Each file has the shape the full edition writes (the same templates, IDs, hashes and front matter
keys), so a project made here opens there without a step in between. Nothing is agreed here on its
own: every agreement needs the person's name and the hash of the text they saw.
"""

from __future__ import annotations

import hashlib
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import secrets_scan

from kitlib import (
    cite,
    decisionlog,
    featdoc,
    frontmatter,
    fsio,
    groups,
    hashing,
    identity,
    ids,
    miniyaml,
    paths,
    project,
    purpose,
    scanlog,
    schema,
    tables,
    text_rules,
    writelog,
)

SKILL = "plainstory"
ASSETS = Path(__file__).resolve().parent.parent / "_shared" / "assets"
# An accepted feature changes only through a change record; a built one only in the full edition.
ACCEPTED = ("ready-to-publish", "published", "ready-for-dev", "in-development")
BUILT = ("done", "shipped")
WIDTHS = {"SRC": 4}


class Refused(ValueError):
    """The step would break a rule; nothing was written."""


def today() -> str:
    return date.today().isoformat()


def person(name: str) -> dict[str, Any]:
    """Who agrees: the name the person gave in the chat, never one taken from the machine."""
    clean = identity.clean_name(name)
    if not clean:
        raise Refused("ask the person for their name: an agreement carries it")
    digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()[:8]
    os.environ[identity.USER_ENV] = identity.slug(clean) or f"person-{digest}"
    os.environ[identity.NAME_ENV] = clean
    os.environ[identity.AGENT_ENV] = "chat"
    identity.current.cache_clear()
    return identity.stamp("human")


def decided_by(name: str) -> dict[str, Any]:
    who = person(name)
    return {
        "decided_by": {
            "role": "owner",
            "name": "self",
            "account_id": "",
            "user": who["user"],
            "via": who["via"],
            "at": who["at"],
            "person": who["name"],
        },
        "evidence_kind": schema.SESSION_EVIDENCE,
        "evidence_ref": today(),
    }


def scope_of(base: Path) -> str:
    return str(project.load(base / project.FLAT_MANIFEST).get("scope") or "")


def next_id(base: Path, kind: str) -> str:
    """The next free ID of a kind; a number that was ever used, also a withdrawn one, stays used."""
    prefix = kind.upper()
    if not re.fullmatch(r"FEAT|Q|DEC|CR|BO|BR|SRC|N?FR-[A-Z]{2,5}", prefix):
        raise Refused(f"no ID is made for {kind}; use feat, q, dec, cr, bo, br, src or nfr-perf")
    return ids.next_id(prefix, ids.taken_ids(base), WIDTHS.get(prefix, 3))


# ---- the files around a write -------------------------------------------------------------------


def _register(base: Path, rows: dict[str, dict[str, str]]) -> None:
    path = base / paths.ID_REGISTRY
    doc = tables.parse(path.read_text(encoding="utf-8"))
    if doc.table is None:
        raise Refused(f"{paths.ID_REGISTRY} holds no table; it must stay as it was made")
    scope = scope_of(base)
    for ident, cells in rows.items():
        doc.table.upsert(ids.qualify(scope, ident), cells)
    fsio.atomic_write(path, doc.render())


def write(base: Path, action: str, files: dict[Path, str], rows=None) -> list[str]:
    """Write files under one line of the write log, then their registry rows."""
    names = ", ".join(sorted(rows or {})) or ", ".join(p.name for p in files)
    with writelog.operation(base / paths.WRITE_LOG, SKILL, action, names) as op:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            fsio.atomic_write(path, text)
            op.wrote(path)
        if rows:
            _register(base, rows)
            op.wrote(base / paths.ID_REGISTRY)
    return [p.relative_to(base).as_posix() for p in files]


def note_edits(base: Path) -> None:
    """Texts edited by hand since a script wrote them, noted in the write log as they are now."""
    log = base / paths.WRITE_LOG
    edited = [base / line.split(" ")[0] for line in writelog.drift(log)]
    edited = [path for path in edited if path.is_file()]
    if edited:
        with writelog.operation(log, SKILL, "edit", ", ".join(p.stem for p in edited)) as op:
            op.wrote(*edited)


def _record(base: Path, prefix: str, title: str, fm: dict[str, Any], body: str) -> tuple[str, str]:
    ident = next_id(base, prefix)
    head = {"id": ident, "type": prefix.lower(), "scope": scope_of(base), "title": title}
    head |= {"aliases": [], **fm, "created": today()}
    path = paths.record_dir(base, ident) / ids.record_filename(ident, title)
    text = frontmatter.render(head, body)
    write(base, "record", {path: text}, {ident: {"Kind": prefix.lower(), "Title": title}})
    return ident, path.relative_to(base).as_posix()


# ---- a project ----------------------------------------------------------------------------------


def create(where: Path, name: str, key: str = "") -> Path:
    key = key.upper() or project.key_of(name)
    if not ids.is_scope(key):
        raise Refused("a project key is two to five capital letters, such as REF")
    root = where / project.folder_slug(name)
    if root.exists():
        raise Refused(f"{root} exists already; open it instead of making it again")
    project.project_files(root, project.project_manifest(key, name, "", "", []))
    fsio.atomic_write(root / project.DOC_INDEX_NAME, project.doc_index_text())
    return root


def _template(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


def idea(base: Path, title: str, slug: str = "") -> str:
    ident = "IDEA-" + (ids.slugify(slug or title) or "main")
    path = purpose.brief_path(base, ident)
    if path.exists():
        raise Refused(f"{ident} exists already: analysis/ideas/{ident}.md")
    text = _template("idea-brief.md").replace("IDEA-<slug>.md", f"{ident}.md")
    text = text.replace("<SCOPE>", scope_of(base))
    text = frontmatter.update(text, {"id": ident, "title": title})
    return write(base, "idea", {path: text}, {ident: {"Kind": "idea", "Title": title}})[0]


def objective(base: Path, title: str, why: str = "") -> tuple[str, str]:
    """A business objective: what a feature's Goal points to."""
    ident = next_id(base, "BO")
    fm = {"id": ident, "type": "bo", "scope": scope_of(base), "status": "approved"}
    fm |= {"title": title, "aliases": []}
    path = base / paths.ANALYSIS / f"{ident}.md"
    text = frontmatter.render(fm, f"# {title}\n" + (f"\n{why.strip()}\n" if why.strip() else ""))
    write(base, "objective", {path: text}, {ident: {"Kind": "bo", "Title": title}})
    return ident, path.relative_to(base).as_posix()


# ---- sources ------------------------------------------------------------------------------------


def add_source(
    base: Path,
    file: Path,
    title: str = "",
    origin: str = "",
    original: Path | None = None,
    redact: bool = False,
) -> dict[str, Any]:
    """Keep what the person gave as a source nobody edits, so a fact can name its line.

    Secrets are never kept. Personal data stops the import until the person decides: the found
    values are masked in the kept copy, and the file as it came is then not kept."""
    data = (original or file).read_bytes()
    text = file.read_text(encoding="utf-8").replace("\r\n", "\n")
    digest = hashing.bytes_hash(data)
    for path in sorted((base / paths.SOURCES).glob("SRC-*.md")):
        if (frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}).get("sha256") == digest:
            return {"id": ids.id_from_name(path.name), "duplicate": True}
    found = secrets_scan.scan(text)
    if found and not redact:
        kinds = ", ".join(f"{f['type']} on line {f['line']}" for f in found[:5])
        raise Refused(
            f"the file holds {kinds}. Ask the person: mask these values in the kept copy "
            "(--redact), or leave the file out"
        )
    if found:
        text = secrets_scan.redact(text, found)
    ident = next_id(base, "SRC")
    heading = next((ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("#")), "")
    name = " ".join((title or heading or file.stem).split())[:100]
    fm: dict[str, Any] = {
        "id": ident,
        "type": "snapshot",
        "title": name,
        "aliases": [],
        "source_kind": "other",
        "source": origin or (original or file).name,
        "source_version": "UNKNOWN",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": digest,
        "converter": f"plainstory-core {schema.KIT_VERSION}",
        "status": "raw",
        "warnings": ["sensitive-content"] if found else [],
        "degraded": False,
        "scope": scope_of(base),
    }
    path = base / paths.SOURCES / ids.record_filename(ident, name)
    files = {path: frontmatter.render(fm, "\n" + text.rstrip() + "\n")}
    row = {"Kind": "snapshot", "State": "raw", "Title": name}
    row["Last snapshot"] = path.relative_to(base).as_posix()
    write(base, "import", files, {ident: row})
    if not found:
        raw = base / paths.SOURCES / "raw" / f"{digest[:12]}-{(original or file).name}"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(data)
    kind = found[0]["type"] if found else "-"
    scanlog.append(
        base / paths.SCAN_DECISIONS,
        {"source_hash": digest, "line": "-", "type": kind, "by": SKILL, "ref": ident}
        | {"decision": "redact" if found else "retain", "date": today()},
    )
    return {"id": ident, "file": path.relative_to(base).as_posix(), "duplicate": False}


def quote(base: Path, source: str, words: str) -> list[str]:
    """Each line of a source that says these words, behind the citation that stands for it."""
    text = known(base, source).read_text(encoding="utf-8")
    start = frontmatter.parse(text).body_line
    wanted = " ".join(words.casefold().split())
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if number >= start and wanted in " ".join(line.casefold().split()):
            mark = cite.stamp(cite.Sources(base), cite.parse_one(f"{source}:L{number}"))
            found.append(f"{mark}  {line.strip()}")
    if not found:
        raise Refused(f"no line of {source} says {words!r}; copy a few words of one line")
    return found


# ---- questions and decisions --------------------------------------------------------------------


def ask(
    base: Path,
    title: str,
    affects: list[str],
    options: list[str],
    suggested: str = "",
    why: str = "",
    matters: str = "",
    blocking: bool = True,
) -> tuple[str, str]:
    if len(options) < 2:
        raise Refused("give at least two answers to choose from, each with what it changes")
    letters = [chr(65 + n) for n in range(len(options))]
    if suggested and (suggested.upper() not in letters or not why.strip()):
        raise Refused("the suggested answer is one of the letters, with its reason (--why)")
    for item in affects:
        known(base, item)
    lines = [f"- {letter}) {text}" for letter, text in zip(letters, options, strict=True)]
    body = f"## Question\n\n{title}\n\n## Why it matters\n\n{matters or 'Not yet assessed.'}\n\n"
    body += "## Options\n\n" + "\n".join(lines) + "\n\n"
    if suggested:
        choice = options[letters.index(suggested.upper())]
        body += f"Suggested answer (not applied): {suggested.upper()}) {choice}. Why: {why}.\n\n"
    body += "Default if unanswered: stay unresolved; not approval.\n"
    fm = {"status": "open", "blocking": blocking, "stage": "spec", "affects": affects}
    fm |= {"owner": "owner", "due": "Unknown", "raised_from": [], "sources": [], "supersedes": []}
    return _record(base, "Q", title, fm, body)


def answer(base: Path, question: str, said: str, name: str) -> dict[str, Any]:
    """The answer in the question and as a decision. The features it touches are named, not
    changed: their new wording is shown to the person first."""
    path = paths.record_file(base, question)
    if path is None:
        raise Refused(f"{question} is not a question of this project")
    text = path.read_text(encoding="utf-8")
    fm = frontmatter.parse(text).fm or {}
    if fm.get("status") not in ("open", "proposed"):
        raise Refused(f"{question} is {fm.get('status')} already")
    if purpose.VAGUE.match(said):
        raise Refused("the answer must say what was decided; until then the question stays open")
    affects = [str(a) for a in fm.get("affects") or []]
    who = decided_by(name)
    title = f"Answer to {question}: {fm.get('title')}"
    body = f"## Context\n\nAnswers {question}.\n\n## Decision\n\n{said.strip()}\n"
    head = {"subtype": "decision", "status": "accepted", **who, "date": today()}
    head |= {"affects": affects, "supersedes": [], "answers": [question]}
    decision, file = _record(base, "DEC", title, head, body)
    changed = frontmatter.update(
        text, {"status": "answered", "decision": decision, "answered_on": today()}
    )
    write(base, "answer", {path: changed.rstrip() + f"\n\n## Answer\n\n{said.strip()}\n"})
    return {"decision": decision, "file": file, "affects": affects}


def decide(base: Path, ident: str, question: str, said: str) -> None:
    """A choice made in the talk about an idea: one row of its Decisions table."""
    path = purpose.brief_path(base, ident)
    decisionlog.append(path, question, said, "human")
    write(base, "decide", {path: path.read_text(encoding="utf-8")})


# ---- purpose and split --------------------------------------------------------------------------


def depth_of(base: Path) -> str:
    depth = project.governance_of(project.load(base / project.FLAT_MANIFEST))["depth"]
    return depth if depth == "full" else "light"


def agree(base: Path, ident: str, shown: str, name: str) -> str:
    person(name)
    _no_open_question(base, ident)
    done = purpose.agree(base, ident, shown, depth_of(base), "human")
    path = purpose.brief_path(base, ident)
    text = path.read_text(encoding="utf-8")
    write(base, "agree", {path: frontmatter.update(text, {"status": "accepted"})})
    return done


def open_questions(base: Path, item: str) -> list[str]:
    """Business questions that name this item and have no answer yet."""
    found = []
    for path in paths.record_files(base, "Q"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        named = {str(a).split(":")[-1] for a in fm.get("affects") or []}
        if fm.get("status") in schema.OPEN_Q and fm.get("stage") != "dev" and item in named:
            found.append(str(fm.get("id")))
    return found


def _no_open_question(base: Path, item: str) -> None:
    waiting = open_questions(base, item)
    if waiting:
        raise Refused(f"{', '.join(waiting)} about {item} has no answer yet")


def split(base: Path, ident: str, group: str, titles: list[str], name: str) -> dict[str, Any]:
    """The features the person agreed to: a file each, their group and the decision about it."""
    if purpose.status(base, ident) != "fresh":
        raise Refused(f"the purpose of {ident} is not agreed, or it changed since")
    _no_open_question(base, ident)
    plain = [" ".join(t.split()) for t in titles]
    if not plain or any(not t for t in plain) or len({t.casefold() for t in plain}) != len(plain):
        raise Refused("give each feature its own title")
    who = decided_by(name)
    first = int(next_id(base, "FEAT").split("-")[1])
    feats = {f"FEAT-{first + n:03}": title for n, title in enumerate(plain)}
    slug = groups.ensure(base, group)
    files, rows = {}, {}
    for feat, title in feats.items():
        files[paths.group_dir(base, slug) / f"{feat}.md"] = _feature(base, feat, title)
        rows[feat] = {"Kind": "feature", "State": "reserved", "Title": title}
    write(base, "accept-split", files, rows)
    scope = scope_of(base)
    named = [ids.qualify(scope, f) for f in feats]
    fm = {"subtype": "accepted-split", "status": "accepted", **who, "date": today()}
    fm |= {"affects": named, "supersedes": [], "group": slug, "features": named}
    body = (
        f"## Context\n\nFeatures worked under group `{slug}`.\n\n"
        "## Decision\n\nThe named decider accepted this split.\n"
    )
    title = f"Accepted split of group {slug}: {', '.join(feats)}"
    decision, _ = _record(base, "DEC", title, fm, body)
    return {"decision": decision, "group": slug, "features": feats}


def _feature(base: Path, feat: str, title: str) -> str:
    text = _template("jira-feature.md").replace("<SCOPE>", scope_of(base))
    text = text.replace("FEAT-NNN", feat).replace("AC-NNN", f"AC-{feat[5:]}")
    return hashing.stamp(frontmatter.update(text, {"title": title}))


# ---- a feature and its tasks --------------------------------------------------------------------


def read_feature(base: Path, feat: str) -> tuple[Path, str, dict[str, Any]]:
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        raise Refused(f"{feat} has no file in features/")
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error or not parsed.fm:
        raise Refused(f"{feat}: {parsed.error or 'the lines between --- at the top are missing'}")
    return path, text, parsed.fm


def accepted(fm: dict[str, Any], text: str) -> bool:
    """The owner's yes is still about this text: any edit since makes it old."""
    digest = hashing.short(hashing.draft_hash(text))
    return any(f"sha256:{digest}" in str(s) for s in fm.get("signoffs") or [])


def _taken_in(base: Path, feat: str) -> list[str]:
    found = []
    for path in paths.record_files(base, "DEC"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        named = {str(a).split(":")[-1] for a in fm.get("affects") or []}
        if fm.get("status") == "accepted" and fm.get("subtype") != "lifecycle" and feat in named:
            found.append(str(fm.get("id")))
    return found


def accept(base: Path, feat: str, shown: str, name: str) -> dict[str, Any]:
    """The owner's yes to a feature, bound to the text they saw. The caller ran the checks."""
    path, text, fm = read_feature(base, feat)
    if fm.get("status") in BUILT:
        raise Refused(f"{feat} is built; a change to it is made in the full edition")
    if project.signoff_mode(base) == "required":
        raise Refused("this project wants a formal sign-off, which the full edition records")
    current = hashing.draft_hash(text)
    if hashing.short(shown) != hashing.short(current):
        raise Refused(
            f"{feat} changed since it was shown (shown {hashing.short(shown)}, now "
            f"{hashing.short(current)}); show the text again"
        )
    who = person(name)
    line = f"self | accept | sha256:{hashing.short(current)} | {today()}"
    signed = [*(fm.get("signoffs") or [])]
    updates: dict[str, Any] = {
        "status": fm["status"] if fm.get("status") in ACCEPTED else "ready-to-publish",
        "draft_hash": current,
        "signoffs": signed if line in signed else [*signed, line],
        "confirmed_by": who,
        "decisions": _taken_in(base, feat),
    }
    write(base, "accept", {path: frontmatter.update(text, updates)})
    return {"feature": feat, "hash": current, "by": who["name"]}


def tasks_written(base: Path, feat: str) -> None:
    """The tasks in the file were written for the feature as it reads now."""
    path, text, _ = read_feature(base, feat)
    if not featdoc.has_tasks(text):
        raise Refused(f"{feat} has no tasks yet: add them under `## Tasks` at the end of its file")
    update = {"spec_hash": hashing.draft_hash(text), "status": "ready"}
    write(base, "tasks", {path: featdoc.update_tasks_fm(text, update)})


def may_confirm(base: Path, feat: str) -> None:
    """Tasks are agreed only once every feature of the group is accepted as it reads now."""
    _, text, fm = read_feature(base, feat)
    if not accepted(fm, text):
        raise Refused(f"{feat} is not accepted as it reads now; its tasks wait for that")
    open_ = [f for f in groups.features(base, paths.group_of(base, feat) or "") if f != feat]
    open_ = [f for f in open_ if not _is_accepted(base, f)]
    if open_:
        raise Refused(f"{', '.join(open_)} of the same group is not accepted yet")


def confirm(base: Path, feat: str, name: str) -> str:
    """The person's yes to the tasks. The caller ran `may_confirm` and the checks."""
    path, text, _ = read_feature(base, feat)
    tasks = featdoc.tasks_doc(text) or ""
    who = person(name)
    digest = hashing.tasks_hash(tasks)
    updates = {"confirmed_by": who, "confirmed_hash": digest, "decisions": _taken_in(base, feat)}
    write(base, "confirm", {path: featdoc.update_tasks_fm(text, updates)})
    return digest


def _is_accepted(base: Path, feat: str) -> bool:
    path = paths.feature_doc(base, feat)
    if not paths.written(path):
        return False
    text = path.read_text(encoding="utf-8")
    return accepted(frontmatter.parse(text).fm or {}, text)


# ---- a change -----------------------------------------------------------------------------------


def change(base: Path, feat: str, title: str, why: str, rows: list[str], name: str) -> str:
    """The record of a change to an accepted feature: why, what, and the text it started from.

    `rows` are `target | what happens | source`, such as `AC-001-2 | change | SRC-0002:L4`."""
    _, text, fm = read_feature(base, feat)
    if fm.get("status") in BUILT:
        raise Refused(f"{feat} is built; a change to it is made in the full edition")
    if fm.get("status") not in ACCEPTED:
        raise Refused(f"{feat} is not accepted yet: edit it, no change record is needed")
    cells = [[c.strip() for c in row.split("|")] for row in rows]
    if not cells or any(len(c) != 3 or not all(c) for c in cells):
        raise Refused("each --row is: what it touches | add, change or remove | its source")
    key = ids.qualify(scope_of(base), feat)
    fm = {"subtype": "in-place", "status": "approved", **decided_by(name)}
    fm |= {"affects": [key], "base": key, "base_hash": hashing.draft_hash(text)}
    table = "\n".join("| " + " | ".join(c) + " |" for c in cells)
    body = (
        f"# {title}\n\n## Why\n\n{why.strip()}\n\n## Delta\n\n"
        f"| Target | Action | Source |\n| --- | --- | --- |\n{table}\n\n"
        f"## Apply in place\n\n{key} is not built yet, so the change is made in its own file. "
        "Its owner accepts it again.\n"
    )
    return _record(base, "CR", title, fm, body)[0]


# ---- what is known ------------------------------------------------------------------------------


def known(base: Path, ref: str) -> Path:
    """The file that holds an item; refuses one the project does not have."""
    ident = ref.split(":")[-1]
    found: Path | None = None
    if ident.startswith("IDEA-"):
        found = purpose.brief_path(base, ident)
    elif match := re.fullmatch(r"(?:AC|TASK)-(\d{3})-\d+", ident):
        found = paths.feature_doc(base, f"FEAT-{match.group(1)}")
        if found.is_file() and ident not in found.read_text(encoding="utf-8"):
            found = None
    elif ident.startswith("FEAT-"):
        found = paths.feature_doc(base, ident)
    elif ident.startswith(("BR-", "NFR-")):
        for path in paths.feature_docs(base):
            if ident in text_rules.rule_texts(frontmatter.parse(path.read_text("utf-8")).body):
                found = path
                break
    elif ident.startswith("SRC-"):
        found = next(iter(sorted((base / paths.SOURCES).glob(f"{ident}*.md"))), None)
    elif ident.startswith("BO-"):
        found = base / paths.ANALYSIS / f"{ident}.md"
    elif ident.split("-")[0] in ("Q", "DEC", "CR"):
        found = paths.record_file(base, ident)
    if found is None or not found.is_file():
        raise Refused(f"{ref} is not in this project")
    return found


def style_of(base: Path) -> dict[str, str]:
    """The drawing style the project chose, as the drawing's own fields."""
    try:
        chosen = miniyaml.loads((base / project.FLAT_MANIFEST).read_text("utf-8")).get("diagrams")
    except (OSError, miniyaml.YamlError):
        return {}
    chosen = chosen if isinstance(chosen, dict) else {}
    return {key: str(chosen[key]) for key in ("style", "ink") if chosen.get(key)}
