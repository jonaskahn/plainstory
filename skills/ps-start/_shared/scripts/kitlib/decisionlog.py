"""The Decisions table of an idea brief: one row per question the owner answered on the spot.

A row takes the place of a Q record and its DEC file for a choice made in the conversation.
A question that stays open, or waits on someone, still gets a Q record.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from kitlib import fsio, purpose, tables

SECTION = "Decisions"
COLUMNS = ("Question", "Answer", "Decided by", "Date")
DECIDERS = ("human", "agent", "both")
# Where a missing section goes: before the first of these, else at the end.
BEFORE = ("Proposed slices", "Proposed FEAT split", "Mockup map")
_SEPARATOR = re.compile(r"^[\s|:-]+$")


@dataclass(frozen=True)
class Row:
    number: int
    question: str
    answer: str
    by: str
    date: str
    line: int


def _is_row(line: str) -> bool:
    return line.lstrip().startswith("|")


def _placeholder(cells: list[str]) -> bool:
    return not cells or not cells[0].strip() or cells[0].strip().startswith("<")


def _span(lines: list[str]) -> tuple[int, int] | None:
    """Index of the Decisions heading and the index where its section ends."""
    start = next((i for i, line in enumerate(lines) if line.strip() == f"## {SECTION}"), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, end


def rows(text: str) -> list[Row]:
    """The decided rows, numbered from 1, with their line in the file; placeholders skipped."""
    lines = text.splitlines()
    span = _span(lines)
    if span is None:
        return []
    out: list[Row] = []
    header: list[str] | None = None
    for index in range(span[0] + 1, span[1]):
        line = lines[index]
        if not _is_row(line) or _SEPARATOR.match(line):
            continue
        cells = tables.split_row(line)
        if header is None:
            header = cells
            continue
        if _placeholder(cells):
            continue
        cell = dict(zip(header, cells, strict=False))
        out.append(
            Row(
                number=len(out) + 1,
                question=cell.get("Question", ""),
                answer=cell.get("Answer", ""),
                by=cell.get("Decided by", ""),
                date=cell.get("Date", ""),
                line=index + 1,
            )
        )
    return out


def _cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "\\|")


def append(path: Path, question: str, answer: str, by: str, today: date | None = None) -> Row:
    """Add one decided row to the brief at `path` and return it."""
    question, answer = " ".join(question.split()), " ".join(answer.split())
    if not question or not answer:
        raise ValueError("a decision needs the question and the answer")
    if purpose.VAGUE.match(answer):
        raise ValueError("the answer must say what was decided; keep an open question as a Q")
    if by not in DECIDERS:
        raise ValueError(f"--by must be one of {', '.join(DECIDERS)}")
    stamp = (today or date.today()).isoformat()
    row = "| " + " | ".join(_cell(v) for v in (question, answer, by, stamp)) + " |"
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    span = _span(lines)
    if span is None:
        at = next(
            (
                i
                for i, line in enumerate(lines)
                if line.startswith("## ") and line[3:].strip() in BEFORE
            ),
            len(lines),
        )
        block = [
            f"## {SECTION}",
            "",
            "| " + " | ".join(COLUMNS) + " |",
            "|---|---|---|---|",
            row,
            "",
        ]
        if at == len(lines) and lines and lines[-1].strip():
            block.insert(0, "")
        lines[at:at] = block
    else:
        start, end = span
        table = [i for i in range(start + 1, end) if _is_row(lines[i])]
        # Drop the template's placeholder rows; keep the header and its separator.
        drop = [
            i
            for i in table[1:]
            if not _SEPARATOR.match(lines[i]) and _placeholder(tables.split_row(lines[i]))
        ]
        for i in reversed(drop):
            del lines[i]
            end -= 1
        table = [i for i in range(start + 1, end) if _is_row(lines[i])]
        if table:
            lines.insert(table[-1] + 1, row)
        else:
            header = ["| " + " | ".join(COLUMNS) + " |", "|---|---|---|---|", row]
            while end > start + 1 and not lines[end - 1].strip():
                end -= 1
            lines[end:end] = ["", *header]
    fsio.atomic_write(path, "\n".join(lines) + "\n")
    return rows("\n".join(lines))[-1]
