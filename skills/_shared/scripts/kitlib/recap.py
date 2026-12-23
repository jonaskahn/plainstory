"""Recaps: what a feature (and its tasks) or a source holds, without reading it whole.

Every authored file carries a `recap` block in its front matter: the brief and the counts and
names an agent needs to decide whether to open the file at all.

    feature   criteria, rules, non-functional, edge cases, questions, depends_on; and, once the
              file has its `## Tasks`: tasks, progress counts (done 2 · in-progress 1), layers
    snapshot  headings (the outline), words — written when a source is imported
    record    a decision or change request: counts only; it is read by its title

`brief` is the one part the agent writes, on a feature only (`recap.py brief <file> --text
"…"`): one or two sentences, at most BRIEF_MAX characters, that say what the document is for
and what it delivers, in the agent's own words and never a sentence copied from the body.
`brief_for` is the body hash it was written for (a feature's Tasks section left out, so moving
a task keeps it);
when the body moves on, the brief is stale and `finish.py` lists it to be rewritten or
confirmed (`--confirm`). Everything else is counted by the kit.

`body` in each recap is the short hash of the body it describes: a recap whose `body` no longer
matches is stale and is rebuilt on read (the brief is kept), so a recap is never trusted past
an edit. Front matter
is outside every approval hash (`hashing.draft_hash`), so stamping a recap never stales an
accept or a tasks confirm.

The read side (`feature`, `task`, `group`) answers from the files in one call: a skill asks
`recap.py feature FEAT-001` for the state of a feature, or `recap.py task TASK-001-2` for one
task's block, instead of loading the feature and its tasks.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import featdoc, frontmatter, fsio, groups, hashing, ids, markdown, paths

KEY = "recap"
HEADINGS_MAX = 12
BRIEF_MAX = 240
BRIEF_SENTENCES = 2
RECORD_TYPES = ("dec", "cr")
# Only a feature (its tasks included) takes a brief; a snapshot or a record is read by its title.
BRIEFED = ("feature",)
_RULE = re.compile(r"\b(BR-\d{3})\b")
_NFR = re.compile(r"\b(NFR-[A-Z]{2,5}-\d{3})\b")
_QUESTION = re.compile(r"\b(Q-\d{3,})\b")
_HEADING = re.compile(r"^(#{1,2})\s+(.+?)\s*#*\s*$")
_NONE = re.compile(r"^\s*(none|n/a|-)\b", re.I)


def _short(body: str) -> str:
    return hashing.short(hashing.body_hash(body))


body_short = _short


def _section(secs: dict, name: str) -> str:
    sec = secs.get(name)
    return sec.text if sec is not None else ""


def _items(text: str) -> int:
    if _NONE.match(text.strip() or "none"):
        return 0
    bullets = [line for line in text.splitlines() if line.strip().startswith(("-", "*"))]
    return len(bullets) or (1 if text.strip() else 0)


# ---------------------------------------------------------------------------------------------
# One file


def kind_of(path: Path, fm: dict | None) -> str | None:
    if paths.is_feature_file(path) and str((fm or {}).get("type") or "feature") == "feature":
        return "feature"
    if (fm or {}).get("type") == "snapshot":
        return "snapshot"
    if str((fm or {}).get("type") or "") in RECORD_TYPES:
        return "record"
    return None


def of_feature(body: str, fm: dict) -> dict[str, Any]:
    secs = markdown.sections(body)
    criteria = markdown.ac_blocks(secs.get("Acceptance criteria"))
    rules = sorted(set(_RULE.findall(_section(secs, "Business rules"))))
    nfrs = sorted(set(_NFR.findall(_section(secs, "Non-functional"))))
    questions = sorted(set(_QUESTION.findall(_section(secs, "Open questions"))))
    out: dict[str, Any] = {
        "criteria": len(criteria),
        "rules": len(rules) or _items(_section(secs, "Business rules")),
        "nfrs": len(nfrs),
        "edge_cases": _items(_section(secs, "Edge cases and error behavior")),
        "questions": questions,
        "depends_on": [str(d) for d in fm.get("depends_on") or []],
        "body": _short(body),
    }
    return out


def of_tasks(body: str) -> dict[str, Any]:
    blocks = markdown.task_blocks(body)
    progress: dict[str, int] = {}
    layers: list[str] = []
    for block in blocks.values():
        state = markdown.task_progress(block)
        progress[state] = progress.get(state, 0) + 1
        layer = markdown.task_layer(block.title)
        if layer and layer not in layers:
            layers.append(layer)
    return {
        "tasks": len(blocks),
        "progress": " · ".join(f"{k} {v}" for k, v in sorted(progress.items())),
        "layers": layers,
        "body": _short(body),
    }


def of_snapshot(body: str) -> dict[str, Any]:
    heads = []
    for line in body.splitlines():
        match = _HEADING.match(line)
        if match and len(heads) < HEADINGS_MAX:
            heads.append(match.group(2).strip())
    return {
        "headings": heads,
        "words": len(re.findall(r"\w+", body)),
        "body": _short(body),
    }


def _brief_body(kind: str | None, parsed) -> str:
    """The body a brief is written for: a feature's without its Tasks section."""
    return featdoc.split_body(parsed.body)[0] if kind == "feature" else parsed.body


def brief_hash(path: Path, text: str) -> str:
    """What a brief of this file is written for, as `brief_for` keeps it."""
    parsed = frontmatter.parse(text)
    return _short(_brief_body(kind_of(path, parsed.fm), parsed))


def _counted(path: Path, kind: str | None, parsed) -> dict[str, Any] | None:
    if kind == "feature":
        above, tasks = featdoc.split_body(parsed.body)
        out = of_feature(above, parsed.fm or {})
        if tasks is not None:
            counted = of_tasks(tasks)
            out.update({k: v for k, v in counted.items() if k != "body"})
        out["body"] = _short(parsed.body)
        return out
    if kind == "snapshot":
        return of_snapshot(parsed.body)
    if kind == "record":
        return {"body": _short(parsed.body)}
    return None


def build(path: Path, text: str | None = None) -> dict[str, Any] | None:
    """The recap of one file from its text; None for a file kind with no recap. A feature's
    brief is carried over from the stored recap, with the body hash it was written for; any
    other kind drops a brief left in its front matter."""
    text = path.read_text(encoding="utf-8") if text is None else text
    parsed = frontmatter.parse(text)
    out = _counted(path, kind_of(path, parsed.fm), parsed)
    if out is None:
        return None
    stored = (parsed.fm or {}).get(KEY)
    briefed = kind_of(path, parsed.fm) in BRIEFED
    if briefed and isinstance(stored, dict) and str(stored.get("brief") or "").strip():
        out = {
            "brief": str(stored["brief"]).strip(),
            "brief_for": str(stored.get("brief_for") or ""),
            **out,
        }
    return out


# ---------------------------------------------------------------------------------------------
# The brief: what the document is for and what it delivers, written by the agent

BRIEF_GUIDE = {
    "feature": "who the feature serves, what they can do once it ships and the outcome it brings",
}
_WORDS = re.compile(r"[^\w]+")


def _norm(text: str) -> str:
    return _WORDS.sub(" ", text.lower()).strip()


def brief_problems(brief: str, body: str) -> list[str]:
    """Why a brief cannot stand: empty, too long, more than two sentences, or copied text."""
    brief = " ".join(brief.split())
    if not brief:
        return ["the brief is empty"]
    problems = []
    if len(brief) > BRIEF_MAX:
        problems.append(f"the brief is {len(brief)} characters; keep it to {BRIEF_MAX}")
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", brief) if s.strip()]
    if len(sentences) > BRIEF_SENTENCES:
        problems.append(f"the brief has {len(sentences)} sentences; keep it to {BRIEF_SENTENCES}")
    flat = _norm(frontmatter.parse(body).body if body.startswith("---") else body)
    copied = [s for s in sentences if len(_norm(s)) >= 24 and _norm(s) in flat]
    if copied:
        problems.append(
            "the brief copies the body; say in your own words what the document is for and "
            "what it delivers"
        )
    return problems


def brief_state(path: Path) -> str | None:
    """missing, stale (written for an older body) or current; None for a file with no recap."""
    if not path.is_file():
        return None
    parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
    kind = kind_of(path, parsed.fm)
    if kind not in BRIEFED:
        return None
    stored = (parsed.fm or {}).get(KEY)
    stored = stored if isinstance(stored, dict) else {}
    if not str(stored.get("brief") or "").strip():
        return "missing"
    return "current" if stored.get("brief_for") == _short(_brief_body(kind, parsed)) else "stale"


def write_brief(path: Path, brief: str | None = None) -> dict[str, Any]:
    """Store the agent's brief (or, with none, confirm the stored one still holds) for the body
    as it is now. Front matter is outside every approval hash: no accept goes stale."""
    if not path.is_file():
        raise ValueError(f"{path}: no such file")
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.fm is None or parsed.error:
        raise ValueError(f"{path}: no readable front matter")
    kind = kind_of(path, parsed.fm)
    if kind is None:
        raise ValueError(f"{path}: not a feature, source snapshot or record")
    if kind not in BRIEFED:
        raise ValueError(f"{path}: only a feature takes a brief; a {kind} is read by its title")
    stored = parsed.fm.get(KEY) if isinstance(parsed.fm.get(KEY), dict) else {}
    brief = " ".join((brief if brief is not None else str(stored.get("brief") or "")).split())
    if not brief:
        raise ValueError("no brief to confirm; write one with --text")
    problems = brief_problems(brief, _brief_body(kind, parsed))
    if problems:
        raise ValueError("; ".join(problems))
    fresh = {
        "brief": brief,
        "brief_for": _short(_brief_body(kind, parsed)),
        **_counted(path, kind, parsed),
    }
    fsio.atomic_write(path, frontmatter.update(text, {KEY: fresh}))
    return {"file": path.name, "kind": kind, "brief": brief}


def briefs_due(base: Path) -> list[dict[str, str]]:
    """Every feature whose brief is missing or stale."""
    out = []
    for group in groups.names(base):
        for feat in groups.features(base, group):
            for path in feature_files(base, feat):
                state = brief_state(path)
                if state in ("missing", "stale"):
                    out.append({"file": path.relative_to(base).as_posix(), "state": state})
    return out


def read(path: Path) -> dict[str, Any] | None:
    """The stored recap when it still describes the body, else one built now."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    stored = (parsed.fm or {}).get(KEY)
    if (
        isinstance(stored, dict)
        and stored.get("body") == _short(parsed.body)
        and ("brief" not in stored or kind_of(path, parsed.fm) in BRIEFED)
    ):
        return stored
    return build(path, text)


def brief_of(path: Path) -> str:
    return str((read(path) or {}).get("brief") or "")


def stamp(path: Path) -> bool:
    """Write the file's recap into its front matter; True when the file changed."""
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.fm is None or parsed.error:
        return False
    fresh = build(path, text)
    if fresh is None or parsed.fm.get(KEY) == fresh:
        return False
    fsio.atomic_write(path, frontmatter.update(text, {KEY: fresh}))
    return True


def feature_files(base: Path, feat: str) -> list[Path]:
    """The file of one feature, which holds its tasks too; empty when it is not written."""
    path = paths.feature_doc(base, feat)
    return [path] if path.is_file() else []


def stamp_feature(base: Path, feat: str) -> list[Path]:
    return [p for p in feature_files(base, feat) if stamp(p)]


def stamp_all(base: Path) -> list[Path]:
    """Every feature file in a project (sources are stamped when imported)."""
    changed = []
    for group in groups.names(base):
        for feat in groups.features(base, group):
            changed += stamp_feature(base, feat)
    return changed


# ---------------------------------------------------------------------------------------------
# What a skill asks


def _question_states(base: Path, refs: list[str]) -> dict[str, str]:
    out = {}
    for ref in refs:
        found = ids.find_record(paths.record_dir(base, ref), ref)
        if found is None:
            out[ref] = "missing"
            continue
        fm = frontmatter.parse(found.read_text(encoding="utf-8")).fm or {}
        out[ref] = str(fm.get("status") or "")
    return out


def feature(base: Path, feat: str) -> dict[str, Any]:
    """One feature at a glance: feature, tasks (one line each), open questions."""
    feature_path = paths.feature_doc(base, feat)
    if not feature_path.is_file():
        return {"feature": feat, "feature_document": None, "group": paths.group_of(base, feat)}
    fm = frontmatter.parse(feature_path.read_text(encoding="utf-8")).fm or {}
    feature_doc = read(feature_path) or {}
    out: dict[str, Any] = {
        "feature": feat,
        "title": str(fm.get("title") or ""),
        "status": str(fm.get("status") or ""),
        "group": paths.group_of(base, feat),
        "feature_document": _without_body(feature_doc),
        "files": [p.relative_to(base).as_posix() for p in feature_files(base, feat)],
    }
    questions = feature_doc.get("questions") or []
    if questions:
        out["questions"] = _question_states(base, questions)
    body = featdoc.tasks_body(feature_path.read_text(encoding="utf-8"))
    if body:
        out["tasks"] = [
            {
                "id": tid,
                "title": block.title,
                "status": markdown.task_progress(block),
                "traces": block.fields.get("Traces to", ""),
            }
            for tid, block in markdown.task_blocks(body).items()
        ]
        out["progress"] = feature_doc.get("progress", "")
    from kitlib import changes  # changes reads the chain; imported here to keep it acyclic

    requests = [
        {k: item[k] for k in ("id", "title", "status", "stage", "features", "next", "path")}
        for item in changes.states(base, feat)
    ]
    if requests:
        out["changes"] = requests
    return out


def _without_body(recap: dict) -> dict:
    return {k: v for k, v in recap.items() if k not in ("body", "brief_for")}


def task(base: Path, tid: str) -> dict[str, Any]:
    """One task: its block in the feature file's Tasks section, nothing else."""
    feat = "FEAT-" + tid.split("-")[1]
    tasks_path = paths.feature_doc(base, feat)
    if not tasks_path.is_file():
        raise ValueError(f"no feature file for {feat}")
    blocks = featdoc.task_blocks(tasks_path.read_text(encoding="utf-8"))
    block = blocks.get(tid)
    if block is None:
        raise ValueError(f"{feat} has no {tid}")
    lines = tasks_path.read_text(encoding="utf-8").splitlines()
    out: dict[str, Any] = {
        "task": tid,
        "feature": feat,
        "title": block.title,
        "status": markdown.task_progress(block),
        "block": "\n".join(lines[block.line - 1 : block.end]).strip(),
        "file": tasks_path.relative_to(base).as_posix(),
    }
    return out


def group(base: Path, name: str) -> list[dict[str, Any]]:
    """One line per feature of a group."""
    rows = []
    for feat in groups.features(base, name):
        feature_doc = paths.feature_doc(base, feat)
        fm = (
            frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm
            if feature_doc.is_file()
            else {}
        )
        tasks = read(feature_doc) or {}
        rows.append(
            {
                "feature": feat,
                "title": str((fm or {}).get("title") or "(not written)"),
                "brief": brief_of(feature_doc),
                "status": str((fm or {}).get("status") or "reserved"),
                "tasks": tasks.get("tasks", 0),
                "progress": tasks.get("progress", ""),
            }
        )
    return rows


BARE = {"feature", "id", "title", "status", "file"}


def text(data: Any, indent: str = "") -> str:
    """Compact plain text for an agent's context: `key: value`, lists on one line when short."""
    lines: list[str] = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                parts = [
                    str(v) if k in BARE else f"{k}: {v}"
                    for k, v in item.items()
                    if v not in ("", [], None)
                ]
                lines.append(f"{indent}- {' · '.join(parts)}")
            else:
                lines.append(f"{indent}- {item}")
        return "\n".join(lines)
    for key, value in data.items():
        if value in (None, "", [], {}):
            continue
        if (
            isinstance(value, dict)
            or isinstance(value, list)
            and value
            and isinstance(value[0], dict)
        ):
            lines.append(f"{indent}{key}:")
            lines.append(text(value, indent + "  "))
        elif isinstance(value, list):
            lines.append(f"{indent}{key}: {', '.join(str(v) for v in value)}")
        elif isinstance(value, str) and "\n" in value:
            lines.append(f"{indent}{key}: |")
            lines += [f"{indent}  {line}" for line in value.splitlines()]
        else:
            lines.append(f"{indent}{key}: {value}")
    return "\n".join(line for line in lines if line.strip())
