"""Stable content hashes for drafts and original files."""

from __future__ import annotations

import hashlib
import re

from kitlib import frontmatter, markdown

IDENTITY_SECTION = "Identity"
TASKS_SECTION = "Tasks"
_DRAFT_HASH = re.compile(r"Draft hash:\s*\S+")


def bytes_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text_hash(text: str) -> str:
    return "sha256:" + bytes_hash(text.encode("utf-8"))


def body_hash(body: str) -> str:
    """Hash a Markdown body without its Identity section, ignoring whitespace noise.

    The Identity block carries the hash itself, so it is excluded to keep the value stable.
    """
    cleaned = markdown.normalise(markdown.drop_section(body, IDENTITY_SECTION))
    return text_hash(cleaned + "\n")


def draft_hash(text: str) -> str:
    """Hash of a draft file; front matter changes such as status do not affect it.

    A feature (or change request) file holds its tasks under `## Tasks` (kitlib/featdoc.py);
    they are not part of the draft, so writing or moving a task never makes the feature stale.
    """
    return body_hash(markdown.drop_section(frontmatter.parse(text).body, TASKS_SECTION))


def tasks_hash(tasks_text: str) -> str:
    """The hash a tasks document confirms to: its body as written, without the progress lines.

    A status update writes `Status:` lines into the tasks file as work moves, so a started
    feature always carries them. Hashing them in would make every started feature read `tasks
    stale`, and `confirm` refuses a started feature: its confirmation could never hold.
    """
    body = frontmatter.parse(tasks_text).body
    kept = [line for line in body.splitlines() if not markdown.PROGRESS_LINE.match(line)]
    return body_hash("\n".join(kept) + "\n")


def short(value: str, length: int = 12) -> str:
    """First characters of the hex digest, without the 'sha256:' prefix."""
    return value.removeprefix("sha256:")[:length]


def _recorded_line(text: str) -> str:
    match = _DRAFT_HASH.search(text)
    if not match:
        return ""
    return match.group(0).split(":", 1)[1].strip()


def stamp(text: str) -> str:
    """Record the draft hash in front matter, and on a legacy Identity line when one remains.

    Front matter is excluded from the hash, and so is the Identity section, so the result
    hashes to itself. Removing the DoR section does change the hash; stamp again after that.
    """
    digest = draft_hash(text)
    text = _DRAFT_HASH.sub("Draft hash: " + digest, text)
    if frontmatter.parse(text).fm is None:
        return text
    return frontmatter.update(text, {"draft_hash": digest})


def needs_stamp(text: str) -> bool:
    """True when the recorded draft hash differs from the current draft hash."""
    digest = draft_hash(text)
    recorded = str((frontmatter.parse(text).fm or {}).get("draft_hash") or "")
    if recorded:
        return recorded != digest
    line = _recorded_line(text)
    if not line:
        return False
    return line != digest
