"""One file holds a feature and its tasks; a change request file holds its own tasks the same way.

    features/<group>/FEAT-001.md
        front matter   the feature's keys, then the tasks' keys with a `tasks_` prefix:
                       `tasks_hash` (the feature hash the tasks were written for), `tasks_status`,
                       `tasks_confirmed_by`, `tasks_confirmed_hash`, `tasks_decisions`, ...
        body           Goal, Context, Acceptance criteria, Business rules, ...
                       `## Tasks` and its `### TASK-001-1 — ...` blocks, always last

The two parts keep their own gates. The feature hash (`hashing.draft_hash`) leaves the Tasks
section out, and front matter is outside every hash, so writing or moving a task never reopens
the feature. The tasks part records the feature hash it was written for (`tasks_hash`), so an
edit of the feature marks the tasks stale.

`tasks_doc` shows the tasks part in the shape it had when it was a file of its own (front matter
`feat`, `spec_hash`, `status`, ... and the `## Tasks` body), so every reader and every hash of
tasks works on that one shape; `with_tasks` folds such a document back into the file.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, markdown, paths, schema

HEADING = "Tasks"
PREFIX = "tasks_"
# Tasks keys whose name in the host front matter is not just `tasks_<key>`.
_RENAMED = {"spec_hash": "tasks_hash"}
# Keys a tasks document derives from its host; they are never stored with the prefix.
_DERIVED = ("feat", "cr", "id", "type")
_HEADING = re.compile(r"^##\s+Tasks\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


def _host_key(key: str) -> str:
    return _RENAMED.get(key, PREFIX + key)


def _tasks_key(key: str) -> str:
    for plain, hosted in _RENAMED.items():
        if key == hosted:
            return plain
    return key[len(PREFIX) :]


def _start(body: str) -> int | None:
    """Offset in `body` of the `## Tasks` heading line, or None."""
    offset = 0
    fenced = False
    for line in body.splitlines(keepends=True):
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced and _HEADING.match(line.rstrip("\r\n")):
            return offset
        offset += len(line)
    return None


def split_body(body: str) -> tuple[str, str | None]:
    """(the body above `## Tasks`, the Tasks section from its heading on, or None)."""
    at = _start(body)
    if at is None:
        return body, None
    return body[:at], body[at:]


def has_tasks(text: str) -> bool:
    return _start(frontmatter.parse(text).body) is not None


def tasks_fm(fm: dict[str, Any]) -> dict[str, Any]:
    """The tasks keys a host front matter holds, under their own names."""
    return {
        _tasks_key(k): v
        for k, v in fm.items()
        if str(k).startswith(PREFIX) or k in _RENAMED.values()
    }


def feature_text(text: str) -> str:
    """The feature (or change request) alone: no Tasks section, no tasks keys."""
    parsed = frontmatter.parse(text)
    above, _ = split_body(parsed.body)
    if parsed.fm is None:
        return above
    own = {k: v for k, v in parsed.fm.items() if k not in tasks_fm_keys(parsed.fm)}
    return frontmatter.render(own, above.rstrip("\n") + "\n")


def without_tasks(text: str) -> str:
    """The file text cut before its `## Tasks` heading; front matter kept as written."""
    body = frontmatter.parse(text).body
    at = _start(body)
    if at is None:
        return text
    return text[: len(text) - len(body) + at].rstrip("\n") + "\n"


def for_tracker(text: str) -> str:
    """What a tracker item of the feature says: no tasks (they are items of their own) and no
    choices to check, which the owner's accept settled."""
    return markdown.drop_section(without_tasks(text), schema.CHECK_SECTION)


def tasks_fm_keys(fm: dict[str, Any]) -> list[str]:
    return [k for k in fm if str(k).startswith(PREFIX) or k in _RENAMED.values()]


def tasks_doc(text: str) -> str | None:
    """The tasks part as a tasks document (front matter and `## Tasks` body), or None."""
    parsed = frontmatter.parse(text)
    _, section = split_body(parsed.body)
    if section is None:
        return None
    fm = parsed.fm or {}
    head: dict[str, Any] = {}
    if fm.get("type") == "cr":
        head["feat"] = fm.get("feat") or _first(fm.get("affects"))
        head["cr"] = fm.get("id")
    else:
        head["feat"] = fm.get("id")
    head.update(tasks_fm(fm))
    return frontmatter.render({k: v for k, v in head.items() if v is not None}, section)


def _first(value: Any) -> Any:
    if isinstance(value, list):
        return value[0] if value else None
    return value


def with_tasks(text: str, tasks_text: str) -> str:
    """The host file with its tasks part replaced by a tasks document (front matter and body)."""
    parsed = frontmatter.parse(text)
    if parsed.error or parsed.fm is None:
        raise ValueError("the feature file has no readable front matter")
    above, _ = split_body(parsed.body)
    tparsed = frontmatter.parse(tasks_text)
    tfm = tparsed.fm or {}
    section = tparsed.body.lstrip("\n")
    if _start(section) != 0:
        section = f"## {HEADING}\n\n{section}"
    fm = {k: v for k, v in parsed.fm.items() if k not in tasks_fm_keys(parsed.fm)}
    for key, value in tfm.items():
        if key not in _DERIVED:
            fm[_host_key(key)] = value
    return frontmatter.render(fm, above.rstrip("\n") + "\n\n" + section.rstrip("\n") + "\n")


def update_tasks_fm(text: str, changes: dict[str, Any]) -> str:
    """Set tasks keys (by their own names) in the host front matter; the body is untouched."""
    return frontmatter.update(text, {_host_key(k): v for k, v in changes.items()})


def tasks_body(text: str) -> str:
    """The Tasks section of a host file, heading included; empty when it has none."""
    return split_body(frontmatter.parse(text).body)[1] or ""


def task_blocks(text: str) -> dict[str, markdown.TaskBlock]:
    """The task blocks of a host file, with their line numbers in that file."""
    parsed = frontmatter.parse(text)
    above, section = split_body(parsed.body)
    if section is None:
        return {}
    first = parsed.body_line + above.count("\n")
    return markdown.task_blocks(section, first)


# ---- one feature on disk -----------------------------------------------------------------------


def read_tasks(base: Path, feat: str) -> str | None:
    """The tasks of one feature as a tasks document, or None when it has none yet."""
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        return None
    return tasks_doc(path.read_text(encoding="utf-8"))


def has_feature_tasks(base: Path, feat: str) -> bool:
    path = paths.feature_doc(base, feat)
    return path.is_file() and has_tasks(path.read_text(encoding="utf-8"))


def write_tasks(base: Path, feat: str, tasks_text: str) -> Path:
    """Fold a tasks document into the feature file; the feature part is never touched."""
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        raise ValueError(f"{feat}: no feature")
    fsio.atomic_write(path, with_tasks(path.read_text(encoding="utf-8"), tasks_text))
    return path


def tasks_ids(base: Path) -> set[str]:
    """The features that have their tasks written."""
    return {p.stem for p in paths.feature_docs(base) if has_tasks(p.read_text(encoding="utf-8"))}
