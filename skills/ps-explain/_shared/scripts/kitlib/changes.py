"""Change requests: one change to one feature or to several, a done one among them or not.

A feature that is touched (done on the tracker at the last status sync, or `done` or
`shipped` locally, kitlib/increment.py `touched`) does not change in place and does not get a
sibling feature. `record.py change --of FEAT-NNN` opens a change request for it (on the
person's yes), one file:

    changes/CR-001.md     front matter `feat: FEAT-001`, `subtype: nested`; the change request
                          (Delta, Delta criteria), then, under `## Tasks`, its tasks (written
                          after the CR is accepted, confirmed after that)

One change request can change several features: `affects` lists them, `feat:` names the first one,
its home, and each lists the CR under `changes:`. Each feature keeps its ID and tasks. Its text
follows the change (`landing_writes`, kitlib/landing.py): a feature that is not done takes the new
text when the owner accepts the request, a done one takes it when the request's tasks are done on
the tracker. Until then the feature is not edited, and the scripts that could (kitlib/increment.py
`guard`) refuse. The CR runs its own short chain with its own hashes, each step stale as soon as
the one above it changes:

    accept   `accepted_hash` (front matter of CR-001.md) = the CR body, set by `record.py
             accept-change`; any edit of the body after that makes the acceptance `stale`.
    tasks    `tasks_hash` = the CR body hash (its Tasks section left out); `tasks_confirmed_hash`
             = the tasks without progress lines (kitlib/featdoc.py keeps both parts apart).

A CR never enumerates groups: its file names its features, and a gate looks at the CR and the
features it names.

Names. A delta criterion is `CR-001-AC-1` (a criterion of the CR, never an `AC-001-n` of the
feature); an added one takes the feature's next free ID when it lands. A CR task is
`TASK-001-<n>`: the number continues after every task of its home feature and of that feature's
other CRs, so a CR task never collides with a built one (`next_task_number`, and `check_tasks`
refuses a collision).

The CLI surface is `chain.py ... --cr CR-NNN --feat FEAT-NNN` (changes, check, rebase, draft,
confirm, gate) and `record.py accept-change`; the functions below are what those call. Once its
tasks are confirmed the CR is in delivery (`build`): the tracker status sync moves its tasks, and
the CR is applied when every task is done.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from kitlib import (
    featdoc,
    frontmatter,
    fsio,
    hashing,
    identity,
    landing,
    markdown,
    paths,
    progress,
    workspace,
)

SUBTYPE = "nested"
OPEN = ("proposed", "in-review", "approved")
CLOSED = ("applied", "withdrawn")
ACTIONS = landing.ACTIONS
STAGES = ("accept", "tasks", "build", "done", "withdrawn")
CONFIRMERS = ("human", "agent", "both")
TASK_STATES = ("not-started", "in-progress", "blocked", "done")

CR_ID = re.compile(r"^CR-\d{3}$")
CR_AC = re.compile(r"\bCR-\d{3}-AC-\d+\b")
_CR_AC_HEADING = re.compile(r"^### +(CR-\d{3}-AC-\d+)\b\s*(?:[—–-]+\s*(.*))?$")
_AC = re.compile(r"\bAC-\d{3}-\d+\b")
_CR_REF = re.compile(r"\bCR-\d{3}\b(?!-AC)")
_TASK = re.compile(r"\bTASK-(\d{3})-(\d+)\b")
_PLACEHOLDER = re.compile(r"<[^<>\n]+>")
_GWT = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(Given|When|Then|And)\b(?:\*\*)?\s*:?\s*(.*)$", re.I)
_CHANGES = re.compile(r"^\s*Changes\s*:\s*(.*)$", re.I)
_DIAGRAM = re.compile(r"\bdiagrams/([\w.-]+\.svg)\b")
# A criterion's steps, one bold bullet each, as in a feature (ac-writing.md, Layout).
_STEPS = "- **Given** <the context>\n- **When** <the action>\n- **Then** <the observable result>"


# ---- locating ---------------------------------------------------------------------------------


def bare(value: object) -> str:
    return str(value).split(":")[-1].strip()


def locate(base: Path, cr: str, feat: str | None = None) -> tuple[str, Path]:
    """(home feature, file) of a nested CR. `feat` may be any feature the CR changes."""
    cr = bare(cr)
    if not CR_ID.match(cr):
        raise ValueError(f"{cr} is not a change request ID (CR-NNN)")
    found = paths.find_cr(base, cr)
    if found is None:
        raise ValueError(f"no change request {cr} of a built feature (changes/{cr}.md)")
    if feat and bare(feat) != found[0]:
        fm = frontmatter.parse(found[1].read_text(encoding="utf-8")).fm or {}
        if bare(feat) not in affected(fm, found[0]):
            raise ValueError(f"{bare(feat)} is not in change request {cr} (changes/{cr}.md)")
    return found


def is_nested(base: Path, cr: str) -> bool:
    return paths.find_cr(base, cr) is not None


def _read(path: Path) -> tuple[dict[str, Any], str, str]:
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{path.name}: {parsed.error}")
    return dict(parsed.fm or {}), parsed.body, text


def cr_hash(text: str) -> str:
    """The hash of a change request: its body without its Tasks, as the feature's draft hash."""
    return hashing.draft_hash(text)


def _parse(text: str) -> tuple[dict[str, Any], str, str]:
    parsed = frontmatter.parse(text)
    return dict(parsed.fm or {}), parsed.body, text


def _chain():
    # Imported late: the delivery chain may in turn import this module.
    from kitlib import chain

    return chain


# ---- reading the change request ---------------------------------------------------------------


@dataclass
class Criterion:
    id: str
    line: int
    title: str
    changes: str = ""  # an active AC of the feature, or `new`
    feature: str = ""  # with `new`: the feature it is added to, when the request has several
    given: str = ""
    when: str = ""
    then: str = ""
    text: str = ""


def delta_rows(body: str) -> list[dict[str, str]]:
    """The Delta table: one row per target criterion with an action and a source."""
    section = markdown.sections(body).get("Delta")
    rows: list[dict[str, str]] = []
    header = None
    for _, line in section.lines if section else []:
        text = line.strip()
        if not text.startswith("|"):
            continue
        cells = markdown.cells(text)
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(text.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        rows.append(dict(zip(header, cells, strict=False)))
    return rows


def criteria(body: str) -> dict[str, Criterion]:
    """The delta criteria: `### CR-001-AC-1 — title` blocks under `## Delta criteria`."""
    section = markdown.sections(body).get("Delta criteria")
    found: dict[str, Criterion] = {}
    current: Criterion | None = None
    for number, line in section.lines if section else []:
        head = _CR_AC_HEADING.match(line)
        if head:
            current = Criterion(head.group(1), number, (head.group(2) or "").strip())
            found.setdefault(current.id, current)
            continue
        if current is None:
            continue
        current.text += line + "\n"
        match = _CHANGES.match(line)
        if match:
            named = match.group(1).strip().strip("`")
            feature = re.search(r"\bFEAT-\d{3,}\b", named)
            if feature and named.lower().startswith("new"):
                named, current.feature = "new", feature.group(0)
            current.changes = named
            continue
        clause = _GWT.match(line)
        if clause:
            word = clause.group(1).lower()
            if word in ("given", "when", "then"):
                setattr(current, word, clause.group(2).strip())
            elif current.then:
                current.then += " and " + clause.group(2).strip()
    return found


def must_not_change(body: str) -> list[str]:
    """The criteria of the feature that must keep holding, as the CR names them."""
    section = markdown.sections(body).get("Must not change")
    return sorted(set(_AC.findall(section.text))) if section else []


def affected(fm: dict[str, Any], home: str) -> list[str]:
    """The features a CR changes, its home first."""
    named = [bare(a) for a in fm.get("affects") or []]
    return [home, *[a for a in dict.fromkeys(named) if a != home]]


def touching(base: Path, feat: str) -> list[tuple[str, str]]:
    """(home, CR) of every nested CR that changes a feature, its own and those of another home."""
    out = []
    for path in paths.nested_cr_files(base):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        home = paths.find_cr(base, path.stem)[0]
        if feat in affected(fm, home):
            out.append((home, path.stem))
    return out


def feature_rows(base: Path, feat: str, cr: str) -> list[landing.Row]:
    """The Delta of a CR by feature."""
    fm, body, _ = _read(paths.cr_file(base, cr))
    features = affected(fm, feat)
    return landing.rows(
        delta_rows(body), features, {f: landing.feature_body(base, f) for f in features}
    )


def guarded(base: Path, feat: str, cr: str) -> list[str]:
    """The criteria that must keep holding: the ones the CR names, else every criterion no Delta
    row touches, of the features that still wait for the change."""
    fm, body, _ = _read(paths.cr_file(base, cr))
    named = must_not_change(body)
    if named or str(fm.get("status")) == "applied":
        return named
    moved: set[str] = set()
    waiting = pending(fm, feat)
    for row in feature_rows(base, feat, cr):
        if row.action != "keep" and row.feat in waiting:
            moved |= set(landing.reworded(row, landing.feature_body(base, row.feat)))
    return [ac for f in waiting for ac in feature_criteria(base, f) if ac not in moved]


def feature_criteria(base: Path, feat: str) -> dict[str, markdown.AcBlock]:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return {}
    body = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).body
    return markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria"))


def accept_state(fm: dict[str, Any], text: str) -> str:
    """`none` (never accepted), `fresh` (the accepted body is this body) or `stale`."""
    stored = str(fm.get("accepted_hash") or "")
    if not stored:
        return "none"
    return "fresh" if stored == cr_hash(text) else "stale"


# ---- the change request check -----------------------------------------------------------------


def _check_front(base: Path, feat: str, cr: str, fm: dict[str, Any]) -> list[str]:
    out: list[str] = []
    if fm.get("type") != "cr" or fm.get("subtype") != SUBTYPE:
        out.append(f"{cr}: front matter must say type: cr and subtype: {SUBTYPE}")
    if str(fm.get("id")) != cr:
        out.append(f"{cr}: front matter id is {fm.get('id')}")
    if str(fm.get("status")) not in (*OPEN, *CLOSED):
        out.append(f"{cr}: status {fm.get('status')} is not a change request status")
    if feat not in [bare(a) for a in fm.get("affects") or []]:
        out.append(f"{cr}: affects must name {feat}, the feature it is kept under")
    return out


def _check_bases(base: Path, feat: str, cr: str, fm: dict[str, Any]) -> list[str]:
    out = []
    stored = bases(fm, feat)
    for feature in pending(fm, feat):
        doc = paths.feature_doc(base, feature)
        if stored.get(feature) == hashing.draft_hash(doc.read_text(encoding="utf-8")):
            continue
        out.append(
            f"{feature}: the feature changed since {cr} was opened. Done on the tracker and edited "
            "by hand: put it back (lint L-085). Changed by another change request, or not done "
            f"yet: read it again, then chain.py rebase {feat} --cr {cr}"
        )
    return out


def _check_rows(cr: str, rows: list[landing.Row], bodies: dict[str, str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for row in rows:
        name = ", ".join(row.targets)
        if row.action not in ACTIONS:
            out.append(f"Delta {name}: action must be one of {', '.join(ACTIONS)}")
            continue
        out += [f"Delta {problem}" for problem in row.problems]
        if row.problems:
            continue
        if row.action == "reword":
            if not row.was or not row.now or row.was == row.now:
                out.append(f"Delta {name}: reword needs the words under Was and under Now")
            elif _PLACEHOLDER.search(row.was) or _PLACEHOLDER.search(row.now):
                out.append(f"Delta {name}: Was or Now is still a placeholder")
            else:
                out += [f"Delta {p}" for p in landing.reword(bodies[row.feat], row)[1]]
            continue
        if row.action == "add":
            if row.targets != [landing.NEW]:
                out.append(f"Delta {name}: an added criterion has target 'new'")
        else:
            acs = _acs(bodies[row.feat])
            for target in row.targets:
                if target not in acs:
                    rule = target.startswith(("BR-", "NFR-"))
                    why = "reword a rule with Was and Now" if rule else "not an active criterion"
                    out.append(f"Delta {target}: {why} of {row.feat}")
                elif target in seen:
                    out.append(f"Delta {target}: named twice")
                seen.add(target)
        if row.action != "keep" and (not row.source.strip() or _PLACEHOLDER.search(row.source)):
            word = "a reason" if row.action == "remove" else "a source (the wording it comes from)"
            out.append(f"Delta {name}: {row.action} needs {word}")
    return out


def _check_criteria(cr: str, rows: list[landing.Row], blocks: dict[str, Criterion]) -> list[str]:
    out: list[str] = []
    actions = {t: row.action for row in rows if row.action != "reword" for t in row.targets}
    wanted = {t for t, action in actions.items() if action == "change"}
    adds = [row.feat for row in rows if row.action == "add"]
    several = len({*adds}) > 1
    covered: set[str] = set()
    fresh: list[str] = []
    for item in blocks.values():
        if not item.id.startswith(f"{cr}-AC-"):
            out.append(f"{item.id}: a criterion of {cr} is named {cr}-AC-<n>")
        if item.changes == landing.NEW:
            fresh.append(item.feature or (adds[0] if adds and not several else ""))
            if several and not item.feature:
                out.append(f"{item.id}: say which feature it is added to (Changes: new FEAT-NNN)")
        elif item.changes in wanted and item.changes not in covered:
            covered.add(item.changes)
        elif item.changes in covered:
            out.append(f"{item.id}: {item.changes} already has a changed criterion")
        elif item.changes in actions:
            out.append(f"{item.id}: Changes {item.changes}, but Delta says {actions[item.changes]}")
        else:
            out.append(f"{item.id}: Changes must be `new` or a criterion the Delta table changes")
        for word in ("given", "when", "then"):
            value = getattr(item, word)
            if not value:
                out.append(f"{item.id}: needs a {word.title()} line")
            elif _PLACEHOLDER.search(value):
                out.append(f"{item.id}: {word.title()} is still a placeholder")
        if _PLACEHOLDER.search(item.title):
            out.append(f"{item.id}: the title is still a placeholder")
    out += [
        f"Delta changes {target}: write its changed criterion under Delta criteria "
        f"(### {cr}-AC-<n> with `Changes: {target}`)"
        for target in sorted(wanted - covered)
    ]
    if len(fresh) != len(adds):
        out.append(
            f"Delta adds {len(adds)} criterion(s) but Delta criteria holds {len(fresh)} with "
            "`Changes: new`"
        )
    return out


def _acs(body: str) -> dict[str, markdown.AcBlock]:
    return markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria"))


def bases(fm: dict[str, Any], home: str) -> dict[str, str]:
    """The hash each feature had when the CR was opened, or last rebased."""
    others = fm.get("base_hashes")
    return {home: str(fm.get("base_hash") or ""), **(others if isinstance(others, dict) else {})}


def pending(fm: dict[str, Any], home: str) -> list[str]:
    """The features whose text does not carry the change yet."""
    done = [bare(a) for a in fm.get("landed") or []]
    return [feat for feat in affected(fm, home) if feat not in done]


def check(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """Everything that keeps a CR from being accepted; `pass` is true when nothing does.

    `size` says how big the change is and which form suits it, and `notes` names what the owner
    may want to know; neither holds the CR back."""
    feat, path = locate(base, cr, feat)
    try:
        fm, body, text = _read(path)
    except ValueError as exc:
        return {"cr": cr, "feature": feat, "findings": [str(exc)], "pass": False}
    findings = _check_front(base, feat, cr, fm)
    features = pending(fm, feat)
    missing = [s for s in features if not paths.feature_doc(base, s).is_file()]
    if missing:
        findings += [f"{s} has no feature" for s in missing]
        return {"cr": cr, "feature": feat, "findings": findings, "pass": False}
    findings += _check_bases(base, feat, cr, fm)
    bodies = {s: landing.feature_body(base, s) for s in affected(fm, feat)}
    rows = landing.rows(delta_rows(body), affected(fm, feat), bodies)
    known = {row.feat for row in rows}
    findings += [f"Delta: {s} is not in affects" for s in sorted(known - {"", *bodies})]
    blocks = criteria(body)
    paired = _check_criteria(cr, rows, blocks)
    rows = [row for row in rows if not row.feat or row.feat in features]
    if not known:
        findings.append(
            "Delta table is empty: name the criteria this change adds, changes or removes"
        )
    findings += [f"Delta names nothing of {s}" for s in features if known and s not in known]
    held = _check_rows(cr, rows, bodies) + paired
    findings += held
    if not held:
        for feature in features:
            findings += landing.rewrite(bodies[feature], feature, rows, blocks, cr).problems
    acs = {ac: s for s, text in bodies.items() for ac in _acs(text)}
    changed = {t for row in rows if row.action in ("change", "remove") for t in row.targets}
    if "Must not change" in markdown.sections(body) and not must_not_change(body):
        findings.append(
            "Must not change names no criterion: name them, or leave the section out (then it is "
            "every criterion the Delta leaves alone)"
        )
    for item in must_not_change(body):
        if item not in acs:
            findings.append(f"Must not change: {item} is not an active criterion of {feat}")
        elif item in changed:
            findings.append(f"Must not change: {item} is changed or removed by the Delta")
    if _PLACEHOLDER.search(markdown.sections(body).get("Why", markdown.Section("", 0)).text):
        findings.append("Why is still a placeholder")
    return {
        "cr": cr,
        "feature": feat,
        "features": affected(fm, feat),
        "status": fm.get("status"),
        "rows": [
            {"feature": r.feat, "target": ", ".join(r.targets), "action": r.action} for r in rows
        ],
        "criteria": sorted(blocks),
        "keep": guarded(base, feat, cr) if not held else must_not_change(body),
        "size": size(rows, bodies),
        "notes": [*_carried(fm, feat, text), *_notes(base, rows, bodies)],
        "findings": findings,
        "pass": not findings,
    }


def _carried(fm: dict[str, Any], feat: str, text: str) -> list[str]:
    """A CR edited after its accept: the features that already took the accepted text keep it."""
    done = [f for f in affected(fm, feat) if f not in pending(fm, feat)]
    if not done or accept_state(fm, text) != "stale":
        return []
    return [
        f"{', '.join(done)} already took the text accepted before; a later edit of its rows "
        "does not reach it: open another change request for that"
    ]


def size(rows: list[landing.Row], bodies: dict[str, str]) -> dict[str, Any]:
    """How big a change is, and the form that suits it. Advice only: the person decides."""
    count = {action: 0 for action in ACTIONS}
    for row in rows:
        if row.action in count:
            reached = landing.reworded(row, bodies.get(row.feat, "")) if row.was else row.targets
            count[row.action] += len(reached)
    written = count["add"] + count["change"]
    if count["add"] >= 4 and count["add"] > count["change"] + count["remove"]:
        form = "new-feature"
        why = "mostly new behaviour: a feature of its own reads better than a change request"
    elif written > 12:
        form = "split"
        why = "too much to judge in one accept: open one change request per outcome"
    elif written > 4:
        form = "large"
        why = "group the tasks by outcome, so the team can deliver them one by one"
    elif written:
        form = "medium"
        why = "one accept; one task, or one per layer when both sides change"
    else:
        form = "small"
        why = "the table says it all: one accept, one task"
    features = sorted({row.feat for row in rows if row.feat})
    return {
        "form": form,
        "why": why,
        "features": len(features),
        **{k: v for k, v in count.items() if v},
    }


def _pictures(base: Path, feat: str, words: str) -> list[str]:
    """The diagrams of a feature that show `words`."""
    text = paths.feature_doc(base, feat).read_text(encoding="utf-8")
    files = [paths.diagrams_dir(base) / name for name in dict.fromkeys(_DIAGRAM.findall(text))]
    return [p.name for p in files if p.is_file() and words in p.read_text(encoding="utf-8")]


def _notes(base: Path, rows: list[landing.Row], bodies: dict[str, str]) -> list[str]:
    """Words a reword leaves behind: elsewhere in its features, in other ones and in pictures."""
    out: list[str] = []
    for words in dict.fromkeys(row.was for row in rows if row.action == "reword" and row.was):
        mine = [row for row in rows if row.was == words]
        for feat in dict.fromkeys(row.feat for row in mine):
            named = {t for row in mine if row.feat == feat for t in row.targets}
            left = [i for i in landing.holding(bodies.get(feat, ""), words) if i not in named]
            if landing.ALL not in named and left:
                out.append(f"{feat} still says {words!r} in {', '.join(left)}")
            pictures = _pictures(base, feat, words)
            if pictures:
                out.append(f"{feat}: draw {', '.join(pictures)} again; it says {words!r}")
        others = [f for f in landing.mentions(base, words) if f not in {row.feat for row in mine}]
        if others:
            out.append(f"{', '.join(others)} also says {words!r} and is not in this change")
    return out


# ---- tasks --------------------------------------------------------------------------------------


def _task_ids_in(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    body = featdoc.tasks_body(path.read_text(encoding="utf-8"))
    return set(markdown.task_blocks(body)) | set(markdown.task_tombstones(body))


def tasks_text(base: Path, cr: str) -> str | None:
    """The tasks of a change request as a tasks document, or None when it has none yet."""
    path = paths.cr_file(base, cr)
    return featdoc.tasks_doc(path.read_text(encoding="utf-8")) if path.is_file() else None


def feature_task_ids(base: Path, feat: str, skip: str | None = None) -> dict[str, str]:
    """Every task ID the feature holds: its own tasks and those of its other CRs, with owner."""
    owners = {tid: feat for tid in _task_ids_in(paths.feature_doc(base, feat))}
    for other in paths.crs_of(base, feat):
        if other != skip:
            for tid in _task_ids_in(paths.cr_file(base, other)):
                owners.setdefault(tid, other)
    return owners


def next_task_number(base: Path, feat: str) -> int:
    """The sequence number after every task of the feature and of all its CRs."""
    numbers = [int(tid.rsplit("-", 1)[1]) for tid in feature_task_ids(base, feat)]
    return max(numbers, default=0) + 1


def refs(value: str, cr: str) -> set[str]:
    """What a CR task traces to: delta criteria, items the Delta names, or the whole CR."""
    found = set(CR_AC.findall(value)) | set(landing.item_ids(CR_AC.sub("", value)))
    return found | ({cr} if cr in _CR_REF.findall(value) else set())


def to_build(base: Path, feat: str, cr: str) -> dict[str, str]:
    """What the CR's tasks must meet: each delta criterion, reworded item and withdrawn criterion
    of a feature that was done when the CR was accepted, with its feature."""
    fm, body, _ = _read(paths.cr_file(base, cr))
    early = {bare(a) for a in fm.get("landed_at_accept") or []}
    landed = set(affected(fm, feat)) - set(pending(fm, feat))
    features = [f for f in affected(fm, feat) if f not in early]
    out: dict[str, str] = {}
    blocks = criteria(body)
    for row in feature_rows(base, feat, cr):
        if row.feat not in features:
            continue
        if row.action == "add":
            out |= {
                c.id: row.feat
                for c in blocks.values()
                if c.changes == landing.NEW and (c.feature or row.feat) == row.feat
            }
        elif row.action == "change":
            out |= {c.id: row.feat for c in blocks.values() if c.changes in row.targets}
        elif row.action in ("reword", "remove"):
            words = row.now if row.feat in landed else row.was
            for target in landing.reworded(row, landing.feature_body(base, row.feat), words):
                out.setdefault(target, row.feat)
    return out


def _optional(base: Path, feat: str, cr: str, wanted: set[str]) -> set[str]:
    """Withdrawn criteria need no task of their own beside other work: older requests never traced
    them."""
    gone = {t for r in feature_rows(base, feat, cr) if r.action == "remove" for t in r.targets}
    return gone if wanted - gone else set()


def _tasks_body(base: Path, feat: str, cr: str, title: str) -> str:
    number = next_task_number(base, feat)
    return (
        f"### TASK-{feat.split('-')[1]}-{number} — {title}\n"
        f"Traces to: {cr}\n"
        f"Do: make every change in the Delta of {cr} true\n"
    )


def draft_tasks(base: Path, feat: str, cr: str) -> Path:
    """Write the CR's tasks into its file: one task that meets the whole request, numbered after
    every task of its home feature. It is a complete draft (no placeholders): the agent says what
    to do and splits it where the work differs by outcome or layer, then the owner confirms
    (`chain.py confirm FEAT --tasks --cr CR --by …`). Never overwrites tasks that are there."""
    feat, path = locate(base, cr, feat)
    problems = tasks_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    cr_fm, _, text = _read(path)
    if featdoc.has_tasks(text):
        raise ValueError(f"{cr} has its tasks; edit them, or update them after the CR changed")
    if not to_build(base, feat, cr):
        raise ValueError(f"{cr} has nothing to deliver: its features carry the change already")
    title = str(cr_fm.get("title") or cr)
    fm = {"feat": feat, "cr": cr, "status": "draft", "spec_hash": cr_hash(text)}
    tasks = frontmatter.render(fm, "## Tasks\n\n" + _tasks_body(base, feat, cr, title))
    fsio.atomic_write(path, featdoc.with_tasks(text, tasks))
    return path


def check_tasks(base: Path, feat: str, cr: str) -> list[str]:
    """Why the CR's tasks cannot be confirmed; empty when they are sound."""
    path = paths.cr_file(base, cr)
    try:
        _, _, cr_text = _read(path)
        wanted = set(to_build(base, feat, cr))
    except (OSError, ValueError) as exc:
        return [str(exc)]
    tasks = featdoc.tasks_doc(cr_text)
    if tasks is None:
        return [f"{cr}: no tasks yet; write the tasks first (chain.py draft {feat} --cr {cr})"]
    fm, body = frontmatter.parse(tasks).fm or {}, featdoc.tasks_body(cr_text)
    out = []
    if bare(fm.get("feat", "")) != feat or str(fm.get("cr", "")) != cr:
        out.append(f"{path.name}: front matter must name feat: {feat}")
    blocks = markdown.task_blocks(body)
    if not blocks:
        return [*out, f"{path.name}: holds no task"]
    prefix = feat.split("-")[1]
    held = feature_task_ids(base, feat, skip=cr)
    traced: set[str] = set()
    for tid, block in blocks.items():
        if not tid.startswith(f"TASK-{prefix}-"):
            out.append(f"{tid}: a task of {feat} is TASK-{prefix}-<n>")
        if tid in held:
            out.append(f"{tid}: already a task of {held[tid]}; a CR task takes a free number")
        found = refs(block.field_line("Traces to"), cr)
        if not found:
            out.append(
                f"{tid}: Traces to must name {cr}, a delta criterion ({cr}-AC-<n>) or an item its "
                "Delta names"
            )
        for ref in sorted(found - wanted - {cr}):
            out.append(f"{tid}: traces to {ref}, which {cr} does not have")
        traced |= wanted if cr in found else found
        if not block.field_line("Do"):
            out.append(f"{tid}: needs a Do step")
        if any(_PLACEHOLDER.search(block.field_line(k)) for k in ("Do", "Done when", "Traces to")):
            out.append(f"{tid}: still holds a placeholder")
        for ref in _TASK.findall(block.field_line("Depends on")):
            dep = f"TASK-{ref[0]}-{ref[1]}"
            if dep not in blocks and dep not in held:
                out.append(f"{tid}: depends on {dep}, which the feature does not have")
    owed = wanted - traced - _optional(base, feat, cr, wanted)
    out += [f"{item}: no task traces to it" for item in sorted(owed)]
    return out


def tasks_state(base: Path, feat: str, cr: str, text_hash: str | None = None) -> dict[str, Any]:
    """`missing`, `stale-cr`, `unconfirmed`, `stale` or `confirmed`, with who confirmed."""
    cr_text = paths.cr_file(base, cr).read_text(encoding="utf-8")
    text = featdoc.tasks_doc(cr_text)
    if text is None:
        return {"state": "missing", "by": None, "tasks": 0}
    fm, body, _ = _parse(text)
    ids = sorted(markdown.task_blocks(body))
    if text_hash is None:
        text_hash = cr_hash(cr_text)
    if fm.get("spec_hash") != text_hash:
        state = "stale-cr"
    elif not fm.get("confirmed_by"):
        state = "unconfirmed"
    elif not _confirms(text, str(fm.get("confirmed_hash") or "")):
        state = "stale"
    else:
        state = "confirmed"
    return {"state": state, "by": fm.get("confirmed_by"), "tasks": len(ids)}


def _confirms(text: str, stored: str) -> bool:
    """The tasks match what was confirmed: progress lines are not part of that hash."""
    return stored == _chain().confirmed_tasks_hash(text)


# ---- gates --------------------------------------------------------------------------------------


def _guard_open(base: Path, feat: str, cr: str, what: str) -> dict[str, Any]:
    _, path = locate(base, cr, feat)
    fm, _, _ = _read(path)
    if fm.get("status") in CLOSED:
        raise ValueError(
            f"{cr} is {fm.get('status')}: it does not {what}; open a new change request"
        )
    return fm


def tasks_gate(base: Path, feat: str, cr: str) -> list[str]:
    """What holds the CR's tasks back: the CR itself is sound and accepted (fresh). Nothing about
    the feature's group or siblings."""
    try:
        feat, path = locate(base, cr, feat)
        fm, _, text = _read(path)
    except ValueError as exc:
        return [str(exc)]
    if fm.get("status") in CLOSED:
        return [f"{cr} is {fm.get('status')}"]
    problems = []
    state = accept_state(fm, text)
    if state != "fresh":
        word = "not accepted yet" if state == "none" else "changed since it was accepted"
        problems.append(
            f"{cr}: change request is {word}; accept it (record.py accept-change "
            f"--by … --of {feat} "
            f"--cr {cr})"
        )
        problems += [f"{cr}: {line}" for line in check(base, feat, cr)["findings"][:5]]
    return problems


def start_gate(base: Path, feat: str, cr: str) -> list[str]:
    """What holds the CR's delivery back: its tasks are confirmed and still match."""
    problems = tasks_gate(base, feat, cr)
    if problems:
        return problems
    state = tasks_state(base, feat, cr)["state"]
    if state != "confirmed":
        return [
            f"{cr}: tasks are {state}; confirm them "
            f"(chain.py confirm {feat} --tasks --cr {cr} --by …)"
        ]
    return []


def confirm_tasks(base: Path, feat: str, cr: str, by: str = "human") -> str:
    if by not in CONFIRMERS:
        raise ValueError("by must be human, agent or both")
    feat, _ = locate(base, cr, feat)
    _guard_open(base, feat, cr, "confirm changed tasks")
    problems = tasks_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    sound = check_tasks(base, feat, cr)
    path = paths.cr_file(base, cr)
    _, _, cr_text = _read(path)
    text = featdoc.tasks_doc(cr_text)
    if text is not None and frontmatter.parse(text).fm.get("spec_hash") != cr_hash(cr_text):
        raise ValueError(f"{cr}: tasks are stale against the change request; update them first")
    if sound:
        raise ValueError("; ".join(sound[:6]))
    identity.require_confirmed(workspace.signoff_mode(base), f"confirming the tasks of {cr}", base)
    digest = _chain().confirmed_tasks_hash(text)
    updates = {
        "confirmed_by": identity.stamp(by, base),
        "confirmed_hash": digest,
        "status": "ready",
    }
    fsio.atomic_write(path, featdoc.update_tasks_fm(cr_text, updates))
    return digest


# ---- progress -----------------------------------------------------------------------------------


def task_blocks(base: Path, feat: str, cr: str) -> dict[str, markdown.TaskBlock]:
    path = paths.cr_file(base, cr)
    if not path.is_file():
        return {}
    return featdoc.task_blocks(path.read_text(encoding="utf-8"))


def _state_of(base: Path, feat: str, tid: str, mine: dict[str, markdown.TaskBlock]) -> str:
    if tid in mine:
        return markdown.task_progress(mine[tid])
    block = progress.task_blocks(base, feat).get(tid)
    if block is not None:
        return markdown.task_progress(block)
    for other in paths.crs_of(base, feat):
        found = task_blocks(base, feat, other).get(tid)
        if found is not None:
            return markdown.task_progress(found)
    return "missing"


def unmet_dependencies(base: Path, feat: str, cr: str, tid: str) -> list[str]:
    mine = task_blocks(base, feat, cr)
    block = mine.get(tid)
    if block is None:
        return []
    unmet = []
    for ref in _TASK.findall(block.field_line("Depends on")):
        dep = f"TASK-{ref[0]}-{ref[1]}"
        state = _state_of(base, feat, dep, mine)
        if state != "done":
            unmet.append(f"{dep} ({state})")
    return unmet


def set_task_status(
    base: Path,
    feat: str,
    cr: str,
    tid: str,
    state: str,
    reason: str = "",
) -> dict[str, Any]:
    """Move one CR task: in-progress, blocked, done or not-started.

    A task starts only when the CR's tasks are confirmed and unchanged and every task it
    depends on is done; the feature's own tasks are never touched."""
    if state not in TASK_STATES:
        raise ValueError(f"status must be one of {', '.join(TASK_STATES)}")
    feat, _ = locate(base, cr, feat)
    _guard_open(base, feat, cr, "move a task")
    blocks = task_blocks(base, feat, cr)
    if tid not in blocks:
        raise ValueError(f"{cr} has no task {tid}")
    if state != "not-started":
        problems = start_gate(base, feat, cr)
        if problems:
            raise ValueError("; ".join(problems[:4]))
    if state in ("in-progress", "done"):
        unmet = unmet_dependencies(base, feat, cr, tid)
        if unmet:
            raise ValueError(f"{tid} waits for {', '.join(unmet)}")
    now = markdown.task_progress(blocks[tid])
    if state == "done" and now != "in-progress":
        raise ValueError(
            f"{tid} is {now}; mark it in-progress as the first step of the work, "
            "then done as the last"
        )
    if state == "blocked" and not reason.strip():
        raise ValueError(f"{tid}: blocked needs --reason (what is missing)")
    path = paths.cr_file(base, cr)
    text = path.read_text(encoding="utf-8")
    values = {"Status": state, "Status by": identity.short(base)}
    if state == "blocked":
        values["Blocked because"] = reason.strip()
    fsio.atomic_write(path, progress.rewrite_block(text, tid, values))
    return sync(base, feat, cr)


def sync(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """Recompute the CR status from the CR's tasks, as `progress.sync` does for a feature.

    CR: `approved` → `applied` once every task is done and everything it changes is traced by a
    done task; that writes the new text into every feature that did not have it yet. When a feature
    cannot take it, the CR stays open and `held` says why. A task reopened on the tracker opens the
    CR again; the text stays."""
    feat, path = locate(base, cr, feat)
    blocks = task_blocks(base, feat, cr)
    states = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    out: dict[str, Any] = {"cr": cr, "tasks": states}
    fm, _, _ = _read(path)
    missing = _missing_evidence(base, feat, cr, blocks)
    done = bool(states) and all(s == "done" for s in states.values())
    before = str(fm.get("status"))
    after = before
    fresh = accept_state(fm, path.read_text(encoding="utf-8")) == "fresh"
    if before in OPEN and done and not missing and fresh:
        out["held"] = land(base, feat, cr)
        after = before if out["held"] else "applied"
        out["features"] = [] if out["held"] else pending(fm, feat)
    elif before == "applied" and states and not done:
        after = "approved"
    if after != before:
        progress.set_status(path, after)
    out.update(status=after, previous=before, criteria_missing_evidence=missing)
    return out


def _missing_evidence(base: Path, feat: str, cr: str, blocks: dict) -> list[str]:
    wanted = to_build(base, feat, cr)
    covering: dict[str, list[str]] = {item: [] for item in wanted}
    for tid, block in blocks.items():
        found = refs(block.field_line("Traces to"), cr)
        for item in wanted if cr in found else found & set(wanted):
            covering[item].append(tid)
    missing = []
    optional = _optional(base, feat, cr, set(wanted))
    for ac in sorted(covering):
        if not covering[ac] and ac not in optional:
            missing.append(f"{ac}: no task covers it")
        for tid in covering[ac]:
            if markdown.task_progress(blocks[tid]) != "done":
                missing.append(f"{ac}: {tid} is {markdown.task_progress(blocks[tid])}")
    return missing


# ---- landing: the feature text follows the change ----------------------------------------------


def _reword_values(value: Any, rows: list[landing.Row]) -> Any:
    if isinstance(value, str):
        for row in rows:
            value = value.replace(row.was, row.now)
        return value
    if isinstance(value, dict):
        return {k: _reword_values(v, rows) for k, v in value.items()}
    return value


def _recap(doc: Path, before: str, after: str, rows: list[landing.Row]) -> dict[str, Any] | None:
    """The feature's recap for its new body. New words alone do not make its brief wrong, so a
    brief that fitted the old body keeps fitting."""
    from kitlib import recap

    stored = (frontmatter.parse(before).fm or {}).get(recap.KEY)
    fresh = recap.build(doc, after) if isinstance(stored, dict) else None
    if fresh and fresh.get("brief") and all(row.action == "reword" for row in rows):
        fresh["brief"] = _reword_values(fresh["brief"], rows)
        if stored.get("brief_for") == recap.brief_hash(doc, before):
            fresh["brief_for"] = recap.brief_hash(doc, after)
    return fresh


def _accept_line(cr: str, text: str, today: str) -> str:
    """The accept of a feature text that came with a change request (kitlib/review.py)."""
    return f"{cr} | accept | sha256:{hashing.short(hashing.draft_hash(text))} | {today}"


def landing_writes(
    base: Path,
    feat: str,
    cr: str,
    features: list[str],
    cr_text: str | None = None,
    *,
    delivered: bool,
) -> tuple[dict[Path, str], dict[str, Any]]:
    """The files that write the change into the text of `features`, and what becomes of each.

    The owner's accept of the CR is the accept of the new text, so an accepted feature gets an
    accept line for it. `delivered` is the change of a done feature, once its tasks are done: the
    feature stays done and its tasks stand. Before that (`delivered` false, a feature not done yet)
    the feature waits for its next publish, needs a formal sign-off again where the project asks
    for one, and its tasks go stale unless the change only rewords text they never quote.
    `cr_text` is the CR's text when it is about to change too."""
    from kitlib.lifecycle import approval_state

    path = paths.cr_file(base, cr)
    cr_text = cr_text or path.read_text(encoding="utf-8")
    fm, body = frontmatter.split(cr_text)
    rows, blocks = feature_rows(base, feat, cr), criteria(body)
    today = date.today().isoformat()
    covers = delivered or workspace.signoff_mode(base) == "optional"
    added = dict(fm.get("added") or {})
    writes: dict[Path, str] = {}
    out: dict[str, Any] = {}
    for name in features:
        new = landing.rewrite(landing.feature_body(base, name), name, rows, blocks, cr)
        if new.problems:
            raise ValueError(f"{cr} cannot be written into {name}: {new.problems[0]}")
        doc = paths.feature_doc(base, name)
        text = doc.read_text(encoding="utf-8")
        old_fm, old_hash = frontmatter.parse(text).fm or {}, hashing.draft_hash(text)
        accepted = approval_state(base, name, text) == "fresh"
        mine = [r for r in rows if r.feat == name]
        wide = [r for r in mine if r.action == "reword" and landing.ALL in r.targets]
        changed = {
            k: _reword_values(old_fm[k], wide)
            for k in ("title", "jira_summary")
            if wide and k in old_fm
        }
        if accepted and not delivered:
            changed["status"] = "ready-to-publish"  # as after any accept: publish it again
        landed = frontmatter.render({**old_fm, **changed}, new.body)
        fresh = _recap(doc, text, landed, mine)
        if fresh:
            landed = frontmatter.update(landed, {"recap": fresh})
        if accepted and covers:
            line = _accept_line(cr, landed, today)
            landed = frontmatter.update(landed, {"signoffs": [*old_fm["signoffs"], line]})
        digest = hashing.draft_hash(landed)
        tasks = featdoc.tasks_body(text) if featdoc.has_tasks(text) else None
        stale = tasks is not None and featdoc.tasks_fm(old_fm).get("spec_hash") != old_hash
        if tasks is not None and not stale:
            quiet = all(r.action == "reword" and r.was not in tasks for r in mine)
            stale = not (delivered or quiet)
            if not stale:
                landed = featdoc.update_tasks_fm(landed, {"spec_hash": digest})
        writes[doc] = landed
        if delivered:
            added |= new.added
        writes |= _rebase_others(base, cr, name, old_hash, digest, mine, writes)
        out[name] = {
            "added": sorted(new.added.values()),
            "tasks_stale": stale,
            "signoff": accepted and not covers,
        }
    values: dict[str, Any] = {"landed": [*(fm.get("landed") or []), *features]}
    if not delivered:
        values["landed_at_accept"] = [*(fm.get("landed_at_accept") or []), *features]
    if added:
        values["added"] = added
    writes[path] = frontmatter.update(cr_text, values)
    return writes, out


def land(base: Path, feat: str, cr: str) -> str:
    """Write a delivered change into the done features that wait for it; what holds it back, or
    an empty string when it is written."""
    fm = _read(paths.cr_file(base, cr))[0]
    held = _check_bases(base, feat, cr, fm)
    if held:
        return held[0]
    try:
        writes, _ = landing_writes(base, feat, cr, pending(fm, feat), delivered=True)
    except ValueError as exc:
        return str(exc)
    for target, text in writes.items():
        fsio.atomic_write(target, text)
    return ""


def _rebase_others(
    base: Path,
    cr: str,
    feature: str,
    old: str,
    new: str,
    rows: list[landing.Row],
    writes: dict[Path, str],
) -> dict[Path, str]:
    """Other open requests on the same feature keep standing when they touch other items of it."""
    moved = {t for r in rows for t in r.targets}
    out: dict[Path, str] = {}
    for home, other in touching(base, feature):
        path = paths.cr_file(base, other)
        text = writes.get(path) or path.read_text(encoding="utf-8")
        fm = frontmatter.parse(text).fm or {}
        if other == cr or fm.get("status") in CLOSED or bases(fm, home).get(feature) != old:
            continue
        theirs = {
            t for r in feature_rows(base, home, other) if r.feat == feature for t in r.targets
        }
        if landing.ALL not in moved | theirs and not (moved & theirs) - {landing.NEW}:
            out[path] = _with_bases(text, home, {feature: new})
    return out


def _with_bases(text: str, home: str, hashes: dict[str, str]) -> str:
    fm = frontmatter.parse(text).fm or {}
    values: dict[str, Any] = {}
    if home in hashes:
        values["base_hash"] = hashes[home]
    others = {k: v for k, v in hashes.items() if k != home}
    if others:
        values["base_hashes"] = {**(fm.get("base_hashes") or {}), **others}
    return frontmatter.update(text, values)


def rebase(base: Path, feat: str, cr: str) -> dict[str, str]:
    """Bind an open CR to its features as they stand now, after someone read them again."""
    feat, path = locate(base, cr, feat)
    fm = _guard_open(base, feat, cr, "rebase")
    hashes = {
        feature: hashing.draft_hash(paths.feature_doc(base, feature).read_text(encoding="utf-8"))
        for feature in pending(fm, feat)
    }
    fsio.atomic_write(path, _with_bases(path.read_text(encoding="utf-8"), feat, hashes))
    return hashes


def proven_elsewhere(base: Path, feat: str) -> set[str]:
    """Criteria of a feature that an applied CR added and its own tasks proved."""
    out: set[str] = set()
    for _, cr in touching(base, feat):
        added = _read(paths.cr_file(base, cr))[0].get("added")
        out |= set(added.values()) if isinstance(added, dict) else set()
    return out


# ---- state: what a reader (the chain board, the console) shows -------------------------------


def state_of(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """One CR, as the console and `chain.py status` read it.

    Keys: id, feature, title, status, subtype, stage (accept, tasks, build, done, withdrawn),
    accept {state none|fresh|stale, by}, tasks {state missing|stale-cr|unconfirmed|stale|
    confirmed, by, tasks}, features (every feature it changes, its home first), criteria,
    changes (what its tasks must meet), must_not_change, done_tasks, blockers, next, path.
    """
    feat, path = locate(base, cr, feat)
    fm, body, text = _read(path)
    accept = accept_state(fm, text)
    tasks = tasks_state(base, feat, cr, cr_hash(text))
    blocks = task_blocks(base, feat, cr)
    done_tasks = sum(1 for b in blocks.values() if markdown.task_progress(b) == "done")
    status = str(fm.get("status") or "")
    blockers: list[str] = []
    if status == "withdrawn":
        stage, nxt = "withdrawn", "nothing: withdrawn"
    elif status == "applied":
        stage, nxt = "done", "nothing: applied"
    elif accept != "fresh":
        stage = "accept"
        found = check(base, feat, cr)["findings"]
        blockers = found[:6]
        nxt = (
            f"complete {cr} (its Delta rows and criteria), then accept it"
            if found
            else f"accept {cr} (record.py accept-change --of {feat} --cr {cr} --by …)"
        )
        if accept == "stale":
            nxt = f"show {cr} again and accept it: it changed since it was accepted"
    elif tasks["state"] != "confirmed":
        stage = "tasks"
        nxt = {
            "missing": f"write the tasks of {cr} (chain.py draft {feat} --cr {cr})",
            "stale-cr": f"update the tasks of {cr} (the change request changed)",
            "unconfirmed": (
                f"confirm the tasks of {cr} (chain.py confirm {feat} --tasks --cr {cr} --by …)"
            ),
            "stale": f"confirm the tasks of {cr} again (they changed)",
        }[tasks["state"]]
        blockers = check_tasks(base, feat, cr)[:6] if tasks["state"] != "missing" else []
    else:
        stage = "build"
        waiting = sorted(t for t, b in blocks.items() if markdown.task_progress(b) != "done")
        ready = next((t for t in waiting if not unmet_dependencies(base, feat, cr, t)), None)
        nxt = (
            f"deliver {ready or waiting[0]}: a status sync or your word (ps-ship) moves its status"
            if waiting
            else "sync the status again (ps-ship): every task is done"
        )
        if not waiting:
            blockers = _check_bases(base, feat, cr, fm)
    return {
        "id": cr,
        "feature": feat,
        "features": affected(fm, feat),
        "title": str(fm.get("title") or cr),
        "status": status,
        "subtype": fm.get("subtype"),
        "stage": stage,
        "accept": {"state": accept, "by": fm.get("accepted_by")},
        "tasks": tasks,
        "criteria": sorted(criteria(body)),
        "changes": sorted(to_build(base, feat, cr)),
        "must_not_change": guarded(base, feat, cr),
        "done_tasks": done_tasks,
        "blockers": blockers,
        "next": nxt,
        "created": fm.get("created"),
        "path": path.relative_to(base).as_posix(),
    }


def states(base: Path, feat: str) -> list[dict[str, Any]]:
    """Every nested CR that changes one feature, in ID order, also one whose home is another."""
    return [state_of(base, home, cr) for home, cr in touching(base, feat)]


def all_states(base: Path) -> dict[str, list[dict[str, Any]]]:
    """Home feature ID -> the nested CRs kept under it, each once (data export, boards)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path in paths.nested_cr_files(base):
        found = paths.find_cr(base, path.stem)
        if found:
            out.setdefault(found[0], []).append(state_of(base, found[0], path.stem))
    return out


def open_for(base: Path, feat: str) -> list[str]:
    """IDs of the feature's nested CRs that are not applied or withdrawn."""
    return [s["id"] for s in states(base, feat) if s["status"] not in CLOSED]


# ---- creating -----------------------------------------------------------------------------------


@dataclass
class Opened:
    path: Path
    text: str
    summary: list[str] = field(default_factory=list)


def _table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return "\n".join([*out, *("| " + " | ".join(row) + " |" for row in rows)])


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def reword_delta(base: Path, features: list[str], was: str, now: str) -> str:
    """The whole Delta of a change of words: per feature, the items that hold them, or `all` when
    they also stand outside a criterion or rule."""
    rows = []
    for feat in features:
        body = landing.feature_body(base, feat)
        items = landing.holding(body, was)
        inside = {n for item in items for n in landing.spans(body)[item]}
        lines = body.splitlines()
        loose = [n for n in landing.open_lines(body) if was in lines[n - 1] and n not in inside]
        target = landing.ALL if loose or not items else ", ".join(items)
        rows.append([feat, target, "reword", f'"{_cell(was)}"', f'"{_cell(now)}"'])
    return _table(["Feature", "Target", "Action", "Was", "Now"], rows)


def stub_delta(base: Path, features: list[str], cr: str) -> tuple[str, str]:
    """(Delta table, Delta criteria) a new CR starts from: per feature one criterion to change, and
    one criterion to add. The author rewrites them; `check` refuses what is still a placeholder."""
    rows = []
    for feat in features:
        acs = sorted(feature_criteria(base, feat))
        rows.append([feat, acs[0] if acs else "AC-000-0", "change", "<the new wording's source>"])
    first = rows[0][1]
    rows.append([features[0], landing.NEW, "add", "<the new criterion's source>"])
    blocks = (
        f"### {cr}-AC-1 — <what {first} now says>\n\nChanges: {first}\n\n{_STEPS}\n\n"
        f"### {cr}-AC-2 — <the added behaviour>\n\nChanges: new"
        f"{' ' + features[0] if len(features) > 1 else ''}\n\n{_STEPS}"
    )
    return _table(["Feature", "Target", "Action", "Source"], rows), blocks


def record_body(
    base: Path,
    features: list[str],
    cr: str,
    title: str,
    why: str,
    wording: tuple[str, str] | None = None,
    words: tuple[str, str] | None = None,
) -> str:
    """The body of a new CR: complete when it only changes words, else a stub to fill in."""
    if words:
        delta, blocks = reword_delta(base, features, *words), ""
    else:
        delta, blocks = stub_delta(base, features, cr)
    quoted = ""
    if wording:
        current, proposed = ("\n".join("> " + ln for ln in w.strip().splitlines()) for w in wording)
        quoted = f"\n## Proposed wording\n\nCurrent:\n\n{current}\n\nProposed:\n\n{proposed}\n"
    return (
        f"# {title}\n\n## Why\n\n{why}\n\n## Delta\n\n{delta}\n\n"
        "Everything this table does not name stays as it is.\n"
        + (f"\n## Delta criteria\n\n{blocks}\n" if blocks else "")
        + quoted
    )
