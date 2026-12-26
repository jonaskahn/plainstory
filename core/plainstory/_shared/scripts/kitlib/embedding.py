"""Where a picture goes in a feature: a line in the Visuals list and an image line under it.

Text only: which feature may still change, and whether the picture is sound, is for the caller."""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import featdoc, schema

PLACE = "UI/UX"

_HEADING = re.compile(r"^## ")
_BULLET = re.compile(r"^\s*[-*]\s")


def alt_text(text: str) -> str:
    alt = " ".join(text.replace("[", "(").replace("]", ")").split())
    if not alt:
        raise ValueError("--alt is required: say what the picture shows and cite its criteria")
    return alt


def _section(lines: list[str]) -> tuple[int, int]:
    start = next((i for i, line in enumerate(lines) if line.strip() == f"## {PLACE}"), None)
    if start is None:
        raise ValueError("the feature has no ## UI/UX section")
    end = next((i for i in range(start + 1, len(lines)) if _HEADING.match(lines[i])), len(lines))
    return start, end


def with_place(text: str) -> str:
    """The feature with a `## UI/UX` section in its place, empty when it had none."""
    lines = text.split("\n")
    if any(line.strip() == f"## {PLACE}" for line in lines):
        return text
    later = [f"## {n}" for n in schema.FEATURE_SECTIONS[schema.FEATURE_SECTIONS.index(PLACE) + 1 :]]
    later += [f"## {n}" for n in (*schema.FEATURE_OPTIONAL_TAIL, featdoc.HEADING)]
    at = next((i for i, line in enumerate(lines) if line.strip() in later), len(lines))
    while at and not lines[at - 1].strip():
        at -= 1
    return "\n".join([*lines[:at], "", f"## {PLACE}", *lines[at:]]).rstrip("\n") + "\n"


def embed(text: str, name: str, alt: str, link: str | None = None) -> str:
    """The feature with the picture listed and embedded once, wherever it was before."""
    lines = text.split("\n")
    start, end = _section(lines)
    file = Path(name).name
    link = link or f"diagrams/{file}"
    body = [
        line
        for line in lines[start + 1 : end]
        if not (name in line or (line.lstrip().startswith("![") and f"diagrams/{file}" in line))
    ]
    first = next((i for i, line in enumerate(body) if line.startswith("Visuals:")), None)
    gap = 0
    if first is None:
        while body and not body[-1].strip():
            body.pop()
            gap += 1
        body += ["", "Visuals:"]
        first = len(body) - 1
    elif re.match(r"Visuals:\s*None\b", body[first]):
        body[first] = "Visuals:"
    last = first
    while last + 1 < len(body) and (
        _BULLET.match(body[last + 1]) or body[last + 1].lstrip().startswith("![")
    ):
        last += 1
    bullets = [i for i in range(first + 1, last + 1) if _BULLET.match(body[i])]
    at = bullets[-1] + 1 if bullets else first + 1
    body.insert(at, f"- diagram — {alt} — {name}")
    after = at + 1
    while after < len(body) and body[after].lstrip().startswith("!["):
        after += 1
    body.insert(after, f"![{alt}]({link})")
    body += [""] * gap
    return "\n".join([*lines[: start + 1], *body, *lines[end:]])
