"""Where a project tracks its work: Jira, GitHub or GitLab, chosen per project.

The files are the source of truth for what is asked; the tracker is the source of truth for
delivery status. Content goes out only through a confirmed publish plan; status comes back only
when the person asks for a status sync (ps-ship's status_sync.py), never on its own.

project.yaml carries one `tracker:` block (Jira until `workspace.py tracker set` says otherwise):

    tracker:                         tracker:                      tracker:
      kind: jira                       kind: github                  kind: gitlab
      site: https://x.atlassian.net    repo: acme/shop               site: https://gitlab.com
      project_key: SHOP                project: 7     # optional     project: acme/shop
                                       project_owner: acme
                                                                     status: native | labels
      status_map:                      # answers to "what does this status mean here?"
        - tracker: In QA
          local: in-progress
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitlib import paths

KINDS = ("jira", "github", "gitlab")
LEVELS = ("feature", "task")
KEY_COLUMN = "Tracker key"
RTM_COLUMN = "Tracker"
BASE_LABEL = "plainstory"
MARKER = "<!-- plainstory:{id} -->"
MARKER_RE = re.compile(r"<!--\s*plainstory:([A-Z]{2,5}:[A-Z]+-[\w-]+)\s*-->")

# Status flows from the tracker to the files, and only when the person asks (ps-ship's
# status_sync.py). Each tracker status maps to one local task status; lookups ignore case.
# These seeds cover each tracker's default workflow. Any other status is asked once and saved in
# project.yaml as `tracker.status_map` (a list of `{tracker: <status>, local: <state>}`).
LOCAL_STATES = ("not-started", "in-progress", "blocked", "done")
SEED = {
    "jira": {
        "to do": "not-started",
        "open": "not-started",
        "backlog": "not-started",
        "selected for development": "not-started",
        "in progress": "in-progress",
        "blocked": "blocked",
        "done": "done",
    },
    # The linked Project's Status options (its default template), else open or closed.
    "github": {
        "todo": "not-started",
        "open": "not-started",
        "in progress": "in-progress",
        "done": "done",
        "closed": "done",
        "closed (completed)": "done",
    },
    # GitLab's default statuses (Premium and up) or, on Free, scoped `workflow::` labels.
    "gitlab": {
        "to do": "not-started",
        "open": "not-started",
        "opened": "not-started",
        "workflow::todo": "not-started",
        "in progress": "in-progress",
        "workflow::in-progress": "in-progress",
        "done": "done",
        "workflow::done": "done",
        "closed": "done",
    },
}
# The last status read from the tracker per published item (truth: committed). Written only by
# status_sync.py; it decides whether a published item may still be edited in place.
PULLED = paths.TRACKER_STATUS


class TrackerError(ValueError):
    pass


@dataclass
class Tracker:
    kind: str
    settings: dict[str, Any] = field(default_factory=dict)

    def get(self, name: str, default: Any = None) -> Any:
        value = self.settings.get(name, default)
        return default if value in (None, "", "TBD", "None") else value

    @property
    def configured(self) -> bool:
        need = {"jira": ("site", "project_key"), "github": ("repo",), "gitlab": ("project",)}
        return all(self.get(n) for n in need[self.kind])

    @property
    def place(self) -> str:
        """Where items land, for the dry-run: `SHOP`, `acme/shop`, `acme/shop`."""
        return str(
            self.get("project_key")
            if self.kind == "jira"
            else self.get("repo" if self.kind == "github" else "project", "UNKNOWN")
        )


def of(manifest: dict) -> Tracker:
    """The project's tracker from its manifest's `tracker:` block. With no block it is an
    unconfigured Jira (`configured` False): ps-ship then asks whether the team has a tracker."""
    block = manifest.get("tracker")
    block = block if isinstance(block, dict) else {}
    kind = str(block.get("kind") or "jira").lower()
    if kind not in KINDS:
        raise TrackerError(f"tracker kind {kind} is not one of {', '.join(KINDS)}")
    return Tracker(kind, {k: v for k, v in block.items() if k != "kind"})


def validate(kind: str, settings: dict) -> list[str]:
    problems = []
    if kind not in KINDS:
        return [f"kind must be one of {', '.join(KINDS)}"]
    if kind == "jira" and not all(
        settings.get(n) and settings.get(n) != "TBD" for n in ("site", "project_key")
    ):
        problems.append("jira needs a real --site and --project-key")
    if kind == "github":
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", str(settings.get("repo") or "")):
            problems.append("github needs --repo owner/name")
        if settings.get("project") and not str(settings["project"]).isdigit():
            problems.append("--project is the GitHub Project number")
    if kind == "gitlab":
        if not re.fullmatch(r"[\w.-]+(/[\w.-]+)+", str(settings.get("project") or "")):
            problems.append("gitlab needs --project group/name")
        if settings.get("status") not in (None, "labels", "native"):
            problems.append("--status is labels or native")
    return problems


def key_pattern(kind: str) -> re.Pattern:
    return {
        "jira": re.compile(r"^[A-Z][A-Z0-9]+-\d+$"),
        "github": re.compile(r"^[\w.-]+/[\w.-]+#\d+$"),
        "gitlab": re.compile(r"^[\w.-]+(/[\w.-]+)*[#&]\d+$"),
    }[kind]


def number(key: str) -> int:
    """The issue number of `owner/repo#45` or `group/proj#12` (or `group&5`)."""
    match = re.search(r"[#&](\d+)$", key)
    if not match:
        raise TrackerError(f"not a GitHub or GitLab key: {key}")
    return int(match.group(1))


def marker(item_id: str) -> str:
    """Hidden line in the body that names the item, so it is found again without the
    registry (GitHub and GitLab have no entity property)."""
    return MARKER.format(id=item_id)


def labels(tracker: Tracker, item_id: str, level: str, extra: Iterable[str] = ()) -> list[str]:
    """The kit's own labels plus `extra` (group, milestone, tags), as this tracker takes them:
    Jira refuses a label with a space in it."""
    scope, _, ident = item_id.partition(":")
    feat = ident if ident.startswith("FEAT-") else "FEAT-" + ident.split("-")[1]
    found = [BASE_LABEL, f"proj:{scope}", f"feat:{feat}", *extra]
    if tracker.kind == "jira":
        found = ["-".join(label.split()) for label in found]
    return list(dict.fromkeys(found))


def item_type(tracker: Tracker, level: str, overrides: dict | None = None) -> str:
    """The tracker's own word for each level."""
    defaults = {
        # `change`: a change request's task, a new item of its own linked to the done one.
        "jira": {"feature": "Story", "task": "Sub-task", "change": "Task"},
        # GitHub issue types exist for organizations; a personal repo keeps plain issues.
        "github": {"feature": "Feature", "task": "Task", "change": "Task"},
        "gitlab": {"feature": "Issue", "task": "Task", "change": "Issue"},
    }[tracker.kind]
    return {**defaults, **(overrides or {})}[level]


def _pairs(raw: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    for entry in raw if isinstance(raw, list) else []:
        if isinstance(entry, dict):
            name, local = entry.get("tracker"), entry.get("local")
        else:
            name, _, local = str(entry).rpartition("=")
        if str(name or "").strip() and local in LOCAL_STATES:
            out[" ".join(str(name).split()).lower()] = str(local)
    return out


def saved_map(manifest: dict) -> dict[str, str]:
    """The project's own answers: tracker status (lower case) → local task status."""
    block = manifest.get("tracker")
    return _pairs(block.get("status_map") if isinstance(block, dict) else None)


def status_map(tracker: Tracker, manifest: dict) -> dict[str, str]:
    """Tracker status (lower case) → local task status: the seeds, then the saved answers."""
    return {**SEED[tracker.kind], **saved_map(manifest)}


def local_status(tracker: Tracker, manifest: dict, remote: str | None) -> str | None:
    """The local task status a tracker status means; None when nobody has said yet."""
    if not str(remote or "").strip():
        return None
    return status_map(tracker, manifest).get(" ".join(str(remote).split()).lower())


def save_map(manifest: dict, pairs: dict[str, str]) -> dict:
    """Add or replace answers in `tracker.status_map`; returns the updated manifest."""
    for name, local in pairs.items():
        if local not in LOCAL_STATES:
            raise TrackerError(f"{name}: local status must be one of {', '.join(LOCAL_STATES)}")
        if not str(name).strip():
            raise TrackerError("a tracker status needs a name")
    block = dict(manifest.get("tracker") or {})
    keep = [
        e
        for e in block.get("status_map") or []
        if isinstance(e, dict)
        and " ".join(str(e.get("tracker", "")).split()).lower()
        not in {" ".join(n.split()).lower() for n in pairs}
    ]
    keep += [{"tracker": " ".join(n.split()), "local": v} for n, v in pairs.items()]
    block["status_map"] = keep
    manifest["tracker"] = block
    return manifest


def remote_word(state: dict | None) -> str | None:
    """One status word for what `gh` / `glab` read: closed wins, then the Project status,
    the `workflow::` label or the native status, else open."""
    if state is None:
        return None
    closed = state.get("closed")
    if closed:
        return (
            "closed"
            if closed in ("closed", "completed")
            else f"closed ({closed.replace('_', ' ')})"
        )
    for name in ("project_status", "label", "status"):
        if state.get(name):
            return str(state[name])
    return "open"


def read_pulled(base) -> dict[str, Any]:
    """`{"synced": date, "items": {qualified id: {key, tracker, local}}}`; empty when never."""
    import json

    path = Path(base) / PULLED
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def write_pulled(base, data: dict[str, Any]) -> None:
    import json

    from kitlib import fsio

    fsio.atomic_write(
        Path(base) / PULLED, json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    )


def pulled_of(base, feat: str) -> dict[str, dict[str, Any]]:
    """The last pulled status of one feature's own items: the feature and its tasks
    (bare ID → {key, tracker, local}); a change request's tasks are left out."""
    from kitlib import featdoc

    items = read_pulled(base).get("items") or {}
    doc = paths.feature_doc(Path(base), feat)
    own = set(featdoc.task_blocks(doc.read_text(encoding="utf-8"))) if doc.is_file() else set()
    out = {}
    for item_id, entry in items.items():
        ident = str(item_id).split(":")[-1]
        if isinstance(entry, dict) and (ident == feat or ident in own):
            out[ident] = entry
    return out
