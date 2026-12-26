"""Constants shared by more than one skill: statuses, feature sections, RTM and registry columns."""

from __future__ import annotations

import re

SKILL_PREFIX = "ps-"
KIT_NAME = "plainstory"
# Mirrors pyproject.toml (tools/validate.py checks it) so a running skill can name its version.
KIT_VERSION = "0.4.0"

# Choices the agent made for the owner, one bullet each: the first thing the owner reads. The
# accept settles them, so this section never goes to a tracker (kitlib/featdoc.py `for_tracker`).
CHECK_SECTION = "Check before you accept"
# The one spelling of an unknown in a feature or a business rule (lint L-014 counts it).
UNKNOWN_MARKER = re.compile(r"\[NEEDS CLARIFICATION: Q-\d{3}\]")
# Other spellings that do not belong in a feature: L-014 names them.
FOREIGN_UNKNOWN = re.compile(r"\bunanswered \(Q-\d{3}\)|\b(?:UNKNOWN|Unknown) —")


def unknown(qid: str) -> str:
    """The marker for a fact a feature cannot state until question `qid` is answered."""
    return f"[NEEDS CLARIFICATION: {qid}]"


FEATURE_SECTIONS = [
    "Goal",
    CHECK_SECTION,
    "Context",
    "Acceptance criteria",
    "Business rules",
    "Edge cases and error behavior",
    "Non-functional",
    "UI/UX",
    "Out of scope",
    "Dependencies and relations",
    "Open questions",
]
# Every feature has these; any other section is written only when it has real content.
FEATURE_REQUIRED = ["Goal", "Acceptance criteria"]
# An imported Jira snapshot may carry these after the content sections.
FEATURE_OPTIONAL_TAIL = ["DoR checklist", "Identity"]


def feature_section_names(names: list[str]) -> bool:
    """True when headings are content sections in their order, the required ones included, plus
    an optional DoR and Identity tail."""
    cut = next((i for i, name in enumerate(names) if name in FEATURE_OPTIONAL_TAIL), len(names))
    head, tail = names[:cut], names[cut:]
    if not all(name in FEATURE_OPTIONAL_TAIL for name in tail):
        return False
    if any(name not in FEATURE_SECTIONS for name in head) or len(set(head)) != len(head):
        return False
    order = [FEATURE_SECTIONS.index(name) for name in head]
    return order == sorted(order) and all(name in head for name in FEATURE_REQUIRED)


# Stored copies of fields publish derives, or a second name for a value that already has a home.
DROPPED_FEATURE_KEYS = (
    "jira_summary",
    "jira_issuetype",
    "jira_parent",
    "jira_labels",
    "jira_priority",
    "original_priority",
    "source_fid",
)

_CARD_STATUSES = ["draft", "in-review", "approved", "superseded", "withdrawn"]

STATUSES = {
    "feature": [
        "draft",
        "in-review",
        "ready-to-publish",
        "published",
        "ready-for-dev",
        "in-development",
        "done",
        "superseded",
        "withdrawn",
    ],
    "snapshot": ["raw"],
    "asset": ["captured", "superseded", "withdrawn"],
    "src": ["raw"],
    "q": ["proposed", "candidate", "open", "assumed", "answered", "withdrawn"],
    "cr": ["proposed", "in-review", "approved", "applied", "withdrawn"],
    "amendment": ["proposed", "applied", "rejected", "withdrawn"],
    "candidates": ["raw", "verified", "withdrawn"],
    "dec": ["accepted", "superseded"],
    "idea": ["draft", "accepted", "withdrawn"],
    # Early feature states are set by people; in-development and done follow the tasks
    # (kitlib/progress.py). One task: its `Status:` line (markdown.TASK_PROGRESS), set by the
    # tracker status sync.
    "task": ["not-started", "in-progress", "done", "blocked", "withdrawn"],
    "bo": _CARD_STATUSES,
    "br": _CARD_STATUSES,
    "fr": _CARD_STATUSES,
    "nfr": _CARD_STATUSES,
    "stk": _CARD_STATUSES,
    "risk": [*_CARD_STATUSES, "open", "mitigated"],
}

# Evidence kinds a decision may cite. Chat is opt-in per project because it is the weakest.
DEFAULT_EVIDENCE_KINDS = ("url", "ticket", "document", "meeting")
# `session` is the owner deciding in this session; it needs no URL and is allowed only when
# sign-off is optional.
SESSION_EVIDENCE = "session"
EVIDENCE_KINDS = (*DEFAULT_EVIDENCE_KINDS, "chat", SESSION_EVIDENCE)

# Question states that still wait for an answer; every board and report counts the same set.
# An `assumed` question is not waiting: its default was applied, and it can still be answered.
OPEN_Q = frozenset({"proposed", "candidate", "open"})
ANSWERABLE_Q = OPEN_Q | {"assumed"}

# What a feature shows in its tracker, derived from the files by `progress.delivery_state`. Each
# tracker kind maps these to its own words (kitlib/tracker.py); spec and review are never synced.
DELIVERY_STATES = ("accepted", "in-development", "done", "shipped", "withdrawn")

# RTM columns as (name, owning skill). The trace skill owns rows; every other skill
# writes only the one column assigned to it.
RTM_ID_COLUMN = "Spec ID"
RTM_COLUMNS = [
    ("BO", "ps-craft"),
    ("BR/NFR", "ps-craft"),
    ("Feature draft", "ps-craft"),
    ("Tracker", "ps-ship"),
    ("Tracker status", "ps-ship"),
    ("Sign-off", "ps-craft"),
    ("Drift", "ps-ship"),
]

# Delivery layers a task may carry as a title prefix: `### TASK-001-1 — [backend] Title`.
# One layer per task; work that spans layers is split into one task per layer.
TASK_LAYERS = ("backend", "frontend", "mobile", "devops", "data", "qa", "design", "docs")
# Layers that build what a user sees; they cite the visual reference they implement.
UI_TASK_LAYERS = ("frontend", "mobile", "design")
# Asset kinds (asset-kind.md) that show a design: a feature or task links them, never fetches them.
VISUAL_ASSET_KINDS = ("figma", "mockup", "image", "diagram")

ASSET_REGISTRY_COLUMNS = [
    "Asset ID",
    "File",
    "Kind",
    "sha256",
    "Captured",
    "Source",
    "Refs",
    "State",
]

REGISTRY_COLUMNS = [
    "Spec ID",
    "Kind",
    "Tracker key",
    "Confluence id",
    "Label",
    "Entity property",
    "Last published draft hash",
    "Last snapshot",
    "State",
    "Title",
    "Aliases",
    "Source ref",
]

SCOPE_DIRS = [
    "inputs/sources/raw",
    "inputs/sources/imports",
    "inputs/assets",
    "inputs/snapshots/jira",
    "inputs/snapshots/confluence",
    "analysis/ideas",
    "analysis/candidates",
    "analysis/baseline",
    "features",
    "diagrams",
    "review",
    "questions",
    "decisions",
    "changes",
    ".metadata",
]

OUTPUT_CHOICES = ("ask", "markdown", "tracker", "both")
DEFAULT_OUTPUT = "markdown"

# Governance: how much ceremony a workspace wants. `optional` sign-off lets the owner accept a
# feature in plain words; `required` keeps the formal sign-off from a configured approver.
# `auto` flow hands off from station to station on its own and stops only for a human decision,
# a missing input or a blocker; `guided` asks one plain "continue?" per station; `step` stops at
# each station and waits for the user to name the next one.
SIGNOFF_MODES = ("optional", "required")
FLOW_MODES = ("auto", "guided", "step")
# depth: light runs one critic reviewer before the accept; full runs the whole review.
DEPTH_MODES = ("full", "light")
# Who confirmed an agreement or an accept: the person, the agent when handed it, or both.
CONFIRMERS = ("human", "agent", "both")
# parallel: auto fans out when the host can run sub-agents, on requires it, off stays serial.
# Either way one item is settled at a time (batch.py), so status reaches the console per item.
PARALLEL_MODES = ("auto", "on", "off")
# workers: the most items a batch runs at once (batch.py next); off always means one.
WORKER_COUNTS = ("1", "2", "3", "4", "5", "6", "7", "8")
DEFAULT_GOVERNANCE = {
    "signoff": "optional",
    "flow": "auto",
    "depth": "light",
    "parallel": "auto",
    "workers": "5",
}
GOVERNANCE_CHOICES = {
    "signoff": SIGNOFF_MODES,
    "flow": FLOW_MODES,
    "depth": DEPTH_MODES,
    "parallel": PARALLEL_MODES,
    "workers": WORKER_COUNTS,
}

# The stored status keeps its name so no data migrates; readers see the plain word.
STATE_LABELS = {"ready-to-publish": "accepted"}
GRAPH_DIR = ".metadata/generated/graph"
# Derived, git-ignored views of the spec for the console and any other reader (dataformat.py).
DATA_DIR = ".metadata/generated/data"
GRAPH_SCHEMA_VERSION = 4

# The closed set of graph relations; a link outside this set is never recorded.
RELATIONS = (
    "member_of",
    "realizes",
    "governed_by",
    "sourced_from",
    "shaped_from",
    "source_parent",
    "has_ac",
    "has_task",
    "implements",
    "affects",
    "supersedes",
    "illustrates",
    "derives_from",
    "published_as",
    "last_snapshot",
    "external_parent",
    "depends_on",
    "mentions",
    "supports",
    "uses_asset",
)
