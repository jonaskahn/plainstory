"""What this skill reads out of a project: checks, where an item stands, what a change reaches.

The rules are the full edition's own (kitlib/text_rules.py, purpose.py, cite.py); this file only
applies them to one file at a time and never writes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import records

from kitlib import (
    cite,
    featdoc,
    frontmatter,
    groups,
    hashing,
    ids,
    markdown,
    paths,
    project,
    purpose,
    schema,
    text_rules,
)


@dataclass(frozen=True)
class Finding:
    item: str
    line: int
    text: str
    holds: bool = True  # False: advice, which holds nothing back

    def __str__(self) -> str:
        where = f"{self.item} line {self.line}" if self.line else self.item
        return f"{'fix' if self.holds else 'weigh'}: {where}: {self.text}"


# ---- the texts of a project ---------------------------------------------------------------------


def documents(base: Path) -> dict[str, Path]:
    """ID -> file of every idea, objective, feature, question, decision, change and source."""
    found = {p.stem: p for p in sorted((base / paths.IDEAS).glob("IDEA-*.md"))}
    found |= {p.stem: p for p in sorted((base / paths.ANALYSIS).glob("B[OR]-*.md"))}
    found |= {p.stem: p for p in paths.feature_docs(base)}
    for path in [*paths.all_records(base), *sorted((base / paths.SOURCES).glob("SRC-*.md"))]:
        if ident := ids.id_from_name(path.name):
            found[ident] = path
    return found


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def defined(base: Path) -> set[str]:
    """Every ID a text of this project may name."""
    out: set[str] = set()
    for ident, path in documents(base).items():
        out.add(ident)
        if ident.startswith("FEAT-"):
            body = frontmatter.parse(_read(path)).body
            out |= set(markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria")))
            out |= set(ids.tombstones(body)) | set(ids.task_tombstones(body))
            out |= set(text_rules.rule_texts(body)) | set(markdown.task_blocks(body))
    return out


# ---- checks -------------------------------------------------------------------------------------


def check_idea(base: Path, ident: str) -> list[Finding]:
    errors, advice = purpose.check(base, ident, records.depth_of(base))
    out = [Finding(ident, 0, text) for text in errors]
    out += [Finding(ident, 0, text, holds=False) for text in advice]
    waiting = records.open_questions(base, ident)
    return out + [Finding(ident, 0, f"{q} has no answer yet") for q in waiting]


def check_feature(base: Path, feat: str, known: set[str] | None = None) -> list[Finding]:
    """Everything that holds a feature back before its owner reads it, then what to weigh."""
    path, text, fm = records.read_feature(base, feat)
    doc = text_rules.Doc.read(path, base)
    out: list[Finding] = []

    def emit(rule: str, message: str, line: int = 0, subject: str = "", **_: Any) -> None:
        holds = rule not in text_rules.ADVICE | text_rules.ADVICE_IN_REVIEW
        out.append(Finding(subject or feat, line, message, holds))

    names = [s.name for s in markdown.iter_sections(doc.body)]
    if not schema.feature_section_names(names):
        order = ", ".join(schema.FEATURE_SECTIONS)
        emit("", f"keep the headings of the template, in their order: {order}")
    if text_rules.placeholder_title(fm.get("title", ""), feat):
        emit("", "the title names nothing yet")
    text_rules.criteria(doc, feat, emit)
    text_rules.ui_states(doc, emit)
    text_rules.exclusions(doc, emit)
    if text_rules.unknowns(doc, emit):
        emit("", "it still holds an unknown: [NEEDS CLARIFICATION: Q-NNN]")
    text_rules.wording(doc, emit)
    text_rules.measures(doc, emit)
    text_rules.filler(doc.raw, doc, emit)
    text_rules.then_repeats_given(doc, emit)
    text_rules.listed_ids(doc, emit)
    text_rules.empty_sections(doc, emit)
    text_rules.repeats(doc, emit)
    for problem in cite.problems(cite.Sources(base), doc.raw):
        out.append(Finding(feat, problem.line, problem.message, problem.severity == "error"))
    known = defined(base) if known is None else known
    for number, line in enumerate(doc.raw.splitlines(), 1):
        for ref in ids.find_refs(line):
            if not ref.scope and ref.id not in known:
                emit("", f"{ref.id} is named but nothing in the project defines it", number)
    for question in records.open_questions(base, feat):
        emit("", f"{question} has no answer yet")
    for match in re.finditer(r"!\[[^\]]*\]\(([^)\s]+)\)", doc.body):
        if not (path.parent / match.group(1)).is_file():
            emit("", f"the picture {match.group(1)} is not there")
    return out


def check_tasks(base: Path, feat: str) -> list[Finding]:
    _, text, fm = records.read_feature(base, feat)
    tasks = featdoc.tasks_doc(text)
    if tasks is None:
        return [Finding(feat, 0, "it has no tasks yet")]
    parsed = frontmatter.parse(tasks)
    found: list[str] = []
    body = frontmatter.parse(text).body
    criteria = set(markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria")))
    blocks = markdown.task_blocks(parsed.body)
    if not blocks:
        found.append("the Tasks section holds no task")
    if (parsed.fm or {}).get("spec_hash") != hashing.draft_hash(text):
        found.append("its tasks were written for an earlier text of the feature")
    covered: set[str] = set()
    for tid, block in blocks.items():
        traced, wrong = text_rules.task_traces(tid, block, criteria, fm.get("scope"))
        covered |= traced
        found += [*text_rules.task_layer(tid, block), *wrong]
        found += text_rules.task_text(tid, block, parsed.body)
        if ids.parse_task(tid)[0] != ids.feat_number(feat):
            found.append(f"{tid}: a task carries the number of its feature")
    found += [f"{ac}: no task covers this criterion" for ac in sorted(criteria - covered)]
    return [Finding(feat, 0, line) for line in found]


def check(base: Path, item: str = "") -> list[Finding]:
    """One item, or every idea and feature that has text."""
    if item:
        if item.startswith("IDEA-"):
            return check_idea(base, item)
        out = check_feature(base, item)
        if featdoc.has_tasks(_read(paths.feature_doc(base, item))):
            out += check_tasks(base, item)
        return out
    out = []
    for ident in documents(base):
        if ident.startswith(("IDEA-", "FEAT-")):
            out += check(base, ident)
    return out


# ---- where it stands ----------------------------------------------------------------------------


def _is_template(text: str) -> bool:
    return bool(re.search(r"As a <role>|<state>|<verb-first", text))


def state_of(base: Path, feat: str) -> dict[str, Any]:
    """Where one feature stands, what is missing and the next step, in words."""
    _, text, fm = records.read_feature(base, feat)
    held = [f for f in check_feature(base, feat) if f.holds]
    status = str(fm.get("status"))
    has_tasks = featdoc.has_tasks(text)
    tfm = featdoc.tasks_fm(fm)
    tasks = "none"
    if has_tasks:
        tasks = "written"
        if tfm.get("confirmed_hash") == hashing.tasks_hash(featdoc.tasks_doc(text) or ""):
            tasks = "agreed"
        if tfm.get("spec_hash") != hashing.draft_hash(text):
            tasks = "older than the feature"
    if status in records.BUILT:
        where, step = "built", "a change to it is made in the full edition"
    elif records.accepted(fm, text):
        where = "accepted"
        step = {
            "none": "write its tasks",
            "written": "agree its tasks",
            "older than the feature": "bring its tasks up to date",
        }.get(tasks, "hand it over to the team")
    elif _is_template(text):
        where, step = "only a title", "write it"
    elif held:
        where, step = "being written", f"settle {len(held)} point(s)"
    elif fm.get("signoffs"):
        where, step = "changed since it was accepted", "read it again and say yes"
    else:
        where, step = "ready to read", "read it and say yes, or say what to change"
    criteria = text_rules.Doc.from_text(feat, text).ac
    return {
        "item": feat,
        "title": str(fm.get("title") or ""),
        "where": where,
        "criteria": len(criteria),
        "tasks": tasks,
        "next": step,
        "missing": [str(f) for f in held],
        "hash": hashing.short(hashing.draft_hash(text)),
    }


def board(base: Path) -> str:
    """The project at a glance, as Markdown: ideas, features by group, open questions."""
    manifest = project.load(base / project.FLAT_MANIFEST)
    lines = [f"# {manifest.get('name')} ({manifest.get('scope')})", ""]
    docs = documents(base)
    ideas = [i for i in docs if i.startswith("IDEA-")]
    words = {"fresh": "purpose agreed", "stale": "changed since agreed", "none": "being discussed"}
    for ident in ideas:
        title = (frontmatter.parse(_read(docs[ident])).fm or {}).get("title")
        state = words[purpose.status(base, ident)]
        lines.append(f"- [{ident}]({docs[ident].relative_to(base).as_posix()}) {title}: {state}")
    if ideas:
        lines.append("")
    rows = []
    for group in groups.names(base):
        for feat in groups.features(base, group):
            if feat not in docs:
                rows.append([feat, "", group, "only a number", "", "", "write it"])
                continue
            now = state_of(base, feat)
            link = f"[{feat}]({docs[feat].relative_to(base).as_posix()})"
            count = str(now["criteria"]) if now["where"] != "only a title" else ""
            rows.append([link, now["title"], group, now["where"], count, now["tasks"], now["next"]])
    if rows:
        lines += ["| Feature | Title | Group | Where it stands | Criteria | Tasks | Next |"]
        lines += ["|---|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(c.replace("|", "/") for c in row) + " |" for row in rows]
        lines.append("")
    waiting = []
    for ident, path in docs.items():
        fm = frontmatter.parse(_read(path)).fm or {} if ident.startswith("Q-") else {}
        if fm.get("status") in schema.OPEN_Q:
            holds = ", ".join(str(a) for a in fm.get("affects") or [])
            waiting.append(f"- {ident} {fm.get('title')} (holds {holds or 'nothing'})")
    if waiting:
        lines += ["## Questions without an answer", "", *waiting, ""]
    pictures = [p.name for p in paths.diagram_files(base, "*.svg")]
    if pictures:
        lines += ["## Pictures", "", *(f"- [{n}](diagrams/{n})" for n in pictures), ""]
    return "\n".join(lines).rstrip() + "\n"


def show(base: Path, item: str) -> str:
    """One item: where it stands, what is missing, what names it and what it names."""
    path = records.known(base, item)
    text = _read(path)
    fm = frontmatter.parse(text).fm or {}
    out = [f"{item}: {fm.get('title') or ''}", f"file: {path.relative_to(base).as_posix()}"]
    if item.startswith("FEAT-"):
        now = state_of(base, item)
        out += [f"stands: {now['where']}; tasks {now['tasks']}", f"next: {now['next']}"]
        out += [f"hash: {now['hash']}", *now["missing"]]
    elif item.startswith("IDEA-"):
        out += [f"purpose: {purpose.status(base, item)}"]
        out += [f"hash: {hashing.short(purpose.purpose_hash(text))}"]
        out += [str(f) for f in check_idea(base, item)]
    elif item.startswith(("AC-", "TASK-", "BR-", "NFR-")):
        out[0] = f"{item} of {fm.get('id')} {fm.get('title')}"
    elif fm.get("status"):
        out.append(f"status: {fm['status']}")
    found = reach(base, item)
    if found:
        out += ["named in:", *(f"  {row}" for row in found)]
    return "\n".join(out)


# ---- what a change reaches ----------------------------------------------------------------------


def _place(ident: str, text: str, number: int) -> str:
    """The criterion, rule, task or section a line of a file stands in."""
    lines = text.splitlines()
    own = lines[number - 1]
    row = re.match(r"^\s*[-*|]\s*(?:\*\*)?((?:AC-\d{3}-\d+)|(?:BR|NFR)-(?:[A-Z]+-)?\d+)\b", own)
    if row:
        return row.group(1)
    for line in reversed(lines[:number]):
        block = re.match(r"^### ((?:AC|TASK)-\d{3}-\d+)", line)
        if block:
            return block.group(1)
        if line.startswith("## "):
            return f"{ident}, {line[3:].strip()}"
    return ident


def reach(base: Path, wanted: str) -> list[str]:
    """Every place that names an ID, or says some words: what a change to it has to look at.

    A criterion or a rule also leads to the tasks and pictures that name it."""
    plain = " ".join(wanted.split())
    if ids.parse_ref(plain) or re.fullmatch(r"IDEA-[a-z0-9-]+", plain):
        pattern = re.compile(rf"(?<![\w-]){re.escape(plain.split(':')[-1])}(?![\w-])")
    else:
        pattern = re.compile(re.escape(plain).replace(r"\ ", r"[\s-]+"), re.I)
    found: list[str] = []
    for ident, path in documents(base).items():
        text = _read(path)
        start = frontmatter.parse(text).body_line
        for number, line in enumerate(text.splitlines(), 1):
            if number < start or not pattern.search(line):
                continue
            place = _place(ident, text, number)
            if place.split(",")[0] != plain or plain.startswith(("BR-", "NFR-")):
                found.append(f"{place}: {' '.join(line.split())[:140]}")
    for path in paths.diagram_files(base, "*.json"):
        if pattern.search(_read(path)):
            found.append(f"picture diagrams/{path.stem}.svg")
    return list(dict.fromkeys(found))
