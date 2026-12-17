"""Where everything lives inside one project folder (the scope base).

A project is one plain folder named after it (`refund-portal/` for "Refund Portal"), marked by its
`project.yaml` (`kit: plainstory`; kitlib/workspace.py finds it).

    project.yaml  INDEX.md  GUIDE.md
    inputs/       what was given, never edited     sources/  assets/  snapshots/
    analysis/     what was understood              ideas/  baseline/  candidates/
    features/     what is built                    <group>/FEAT-001.md: the feature and, under
                                                   `## Tasks`, its tasks (kitlib/featdoc.py)
    diagrams/     every picture, named after what it shows (FEAT-001.flow.svg), and its PNG
                  twin for the tracker (FEAT-001.flow.png, kitlib/raster.py)
    review/       FEAT-001/: the review pack, the reviewer brief, the debate
    questions/  decisions/  changes/               records: what was decided, and why. A change
                                                   request is one file, `changes/CR-001.md`,
                                                   with its own `## Tasks` (kitlib/changes.py)
    .metadata/    machine truth, generated/, run/

A feature's group is the folder it lies in; `groups:` in project.yaml keeps the work order.
Every folder above carries a generated `INDEX.md` board (kitlib/boards.py).

Every other module asks this one; no other module spells these folder names.
"""

from __future__ import annotations

import re
from pathlib import Path

INPUTS = "inputs"
SOURCES = f"{INPUTS}/sources"
ASSETS = f"{INPUTS}/assets"
SNAPSHOTS = f"{INPUTS}/snapshots"
ANALYSIS = "analysis"
IDEAS = f"{ANALYSIS}/ideas"
BASELINE = f"{ANALYSIS}/baseline"
CANDIDATES = f"{ANALYSIS}/candidates"
FEATURES = "features"
DIAGRAMS = "diagrams"
REVIEW = "review"
QUESTIONS = "questions"
DECISIONS = "decisions"
CHANGES = "changes"
# The folders that hold records, in board order.
RECORD_DIRS = (QUESTIONS, DECISIONS, CHANGES)
# The top-level folders of a project, in reading order.
STAGES = (INPUTS, ANALYSIS, FEATURES, DIAGRAMS, REVIEW, *RECORD_DIRS)

# The group a feature lands in when none was named.
DEFAULT_GROUP = "general"
GROUP_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_FEAT = "FEAT-[0-9][0-9][0-9]*"
_FEAT_FILE = re.compile(r"FEAT-\d{3,}\.md")
_CR_FILE = "CR-[0-9][0-9][0-9]*.md"

# `.metadata/` holds three kinds of file, and git tracks only the first:
#   truth      flat in `.metadata/`; nothing can rebuild it, so it is committed.
#   generated  `.metadata/generated/`; rebuilt from the spec by `graph.py build`. Git-ignored.
#   run        `.metadata/run/`; scratch and crash-recovery state of a running command. Git-ignored.
META = ".metadata"
GENERATED = f"{META}/generated"
RUN = f"{META}/run"
# Every write the person makes from the console, one JSON line each (kitlib/console_act.py).
CONSOLE_LOG = f"{RUN}/console.log"

# Truth.
READ_FIRST = f"{META}/READ-FIRST.md"
ID_REGISTRY = f"{META}/id-registry.md"
ASSET_REGISTRY = f"{META}/asset-registry.md"
WRITE_LOG = f"{META}/write-log.md"
# The status each published item had on the tracker at the last status sync (kitlib/tracker.py).
TRACKER_STATUS = f"{META}/tracker-status.json"
# The SVG hash each diagram PNG twin was made from, so a stale PNG is found (kitlib/raster.py).
DIAGRAM_PNG = f"{META}/diagram-png.json"
SCAN_DECISIONS = f"{META}/scan-decisions.tsv"
PROVENANCE = f"{META}/provenance"

# Generated.
GRAPH = f"{GENERATED}/graph"
DATA = f"{GENERATED}/data"
MASTER_INDEX = f"{GENERATED}/INDEX.md"
INDEX_TSV = f"{GENERATED}/index.tsv"
READY_TSV = f"{GENERATED}/ready.tsv"
CROSSWALK_TSV = f"{GENERATED}/CROSSWALK.tsv"
RTM = f"{GENERATED}/rtm.md"
STATUS = f"{GENERATED}/status.md"
LINT_REPORT = f"{GENERATED}/lint-report.md"
DRIFT_REPORT = f"{GENERATED}/drift-report.md"
INVENTORY = f"{GENERATED}/inventory.json"

# Run.
SCRATCH = f"{RUN}/work"
HISTORY = f"{RUN}/history"
LIFECYCLE_LOCK = f"{RUN}/lifecycle.lock"
LIFECYCLE_PENDING = f"{RUN}/lifecycle-pending.json"
PUBLISH_PLAN = f"{RUN}/publish-plan.md"

# One generated `INDEX.md` board per spec folder: what the folder holds, its state, the next
# action and one row per child (kitlib/boards.py). A board is never an input: every scanner
# skips it with `is_view`, or the graph would read its own output.
VIEW_NAME = "INDEX.md"
GUIDE_NAME = "GUIDE.md"

# Files a script writes again on demand, so git does not track them: every board and the
# review pack and reviewer brief. The debate record stays tracked.
REGENERATED: tuple[str, ...] = ()
REGENERATED_FILES = (
    f"**/{VIEW_NAME}",
    f"{REVIEW}/*/*.pack.md",
    f"{REVIEW}/*/*.brief.md",
)

MANIFEST = "project.yaml"


def group_slug(name: str) -> str:
    """A group name as its folder name: lower case, words joined by `-`."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).strip().lower()).strip("-")[:40].strip("-")
    return slug or DEFAULT_GROUP


def features_dir(base: Path) -> Path:
    return base / FEATURES


def group_dir(base: Path, group: str) -> Path:
    return base / FEATURES / group_slug(group)


def groups_on_disk(base: Path) -> list[str]:
    root = base / FEATURES
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))


def feature_doc(base: Path, feat: str, group: str | None = None) -> Path:
    """The file of one feature (and its tasks): where it lies, else under `group` (a new one)."""
    found = sorted((base / FEATURES).glob(f"*/{feat}.md"))
    if found:
        return found[0]
    return group_dir(base, group or DEFAULT_GROUP) / f"{feat}.md"


def written(path: Path) -> bool:
    """True for a feature file with content; a split reserves a feature with an empty file."""
    return path.is_file() and path.stat().st_size > 0


def group_of(base: Path, feat: str) -> str | None:
    """The group a feature lies in, or None when it has no file yet."""
    found = sorted((base / FEATURES).glob(f"*/{feat}.md"))
    return found[0].parent.name if found else None


def base_of(path: Path) -> Path:
    """The project folder a spec file belongs to: the nearest folder above it with a manifest."""
    path = path.resolve()
    for parent in path.parents:
        if (parent / MANIFEST).is_file():
            return parent
    for parent in path.parents:
        if parent.name == FEATURES:
            return parent.parent
    return path.parents[2] if len(path.parents) > 2 else path.parent


def is_feature_file(path: Path, base: Path | None = None) -> bool:
    """True for `features/<group>/FEAT-NNN.md`."""
    if not _FEAT_FILE.fullmatch(path.name) or path.parent.parent.name != FEATURES:
        return False
    return base is None or path.parent.parent == base / FEATURES


def coverage_file(base: Path, feat: str) -> Path:
    """The legacy coverage map of one feature, beside its file (kitlib/compile.py)."""
    return feature_doc(base, feat).with_name(f"{feat}.coverage.json")


def review_dir(base: Path, feat: str) -> Path:
    return base / REVIEW / feat


def diagrams_dir(base: Path) -> Path:
    return base / DIAGRAMS


# ---- change requests: changes/CR-NNN.md -----------------------------------------------------
# A change to a feature done on the tracker (kitlib/changes.py) is one file in `changes/`: its
# front matter names the feature (`feat:`), its body holds the delta criteria, Must not change
# and, under `## Tasks`, its own tasks. The feature and its tasks stay as they were built.


def cr_file(base: Path, cr: str) -> Path:
    """The change request file: front matter, delta criteria, Must not change, its tasks."""
    return base / CHANGES / f"{str(cr).split(':')[-1]}.md"


def _cr_feature(path: Path) -> str | None:
    """The feature a change request file is nested under (`subtype: nested`), else None."""
    from kitlib import frontmatter  # imported here: paths is imported by nearly everything

    try:
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    except (OSError, UnicodeError):
        return None
    if fm.get("subtype") != "nested":
        return None
    feat = fm.get("feat")
    if not feat:
        affects = fm.get("affects") or []
        feat = affects[0] if isinstance(affects, list) and affects else affects
    return str(feat).split(":")[-1].strip() if feat else None


def nested_cr_files(base: Path) -> list[Path]:
    """Every change request of the project that changes a built feature, in ID order."""
    folder = base / CHANGES
    found = sorted(folder.glob(_CR_FILE)) if folder.is_dir() else []
    return [p for p in found if _cr_feature(p)]


def crs_of(base: Path, feat: str) -> list[str]:
    """The IDs of the change requests of one feature, in order."""
    return [p.stem for p in nested_cr_files(base) if _cr_feature(p) == feat]


def find_cr(base: Path, cr: str) -> tuple[str, Path] | None:
    """(feature, change request file) of a change request by its ID; None when it is none."""
    path = cr_file(base, cr)
    feat = _cr_feature(path) if path.is_file() else None
    return (feat, path) if feat else None


def feature_docs(base: Path) -> list[Path]:
    """Every feature file, in feature order."""
    root = base / FEATURES
    found = root.glob(f"*/{_FEAT}.md") if root.is_dir() else []
    return sorted(
        (p for p in found if _FEAT_FILE.fullmatch(p.name) and written(p)),
        key=lambda p: (p.stem, p.as_posix()),
    )


def feature_ids(base: Path) -> list[str]:
    return [p.stem for p in feature_docs(base)]


def meta(base: Path, rel: str) -> Path:
    """A `.metadata` path constant from this module, resolved under one project base."""
    return base / rel


def view(base: Path, folder: str = "") -> Path:
    return (base / folder / VIEW_NAME) if folder else (base / VIEW_NAME)


def is_view(path: Path, base: Path | None = None) -> bool:
    """True for a generated board (`INDEX.md`), which no scanner may read."""
    if path.name != VIEW_NAME:
        return False
    if base is None:
        return True
    try:
        rel = path.relative_to(base).parts
    except ValueError:
        return False
    return not rel[0].startswith(".")


# ---- records and diagrams ------------------------------------------------------------------

_RECORD_HOME = {
    "Q": QUESTIONS,
    "DEC": DECISIONS,
    "CR": CHANGES,
    "AMD": CHANGES,
}


def record_dir(base: Path, ident: str) -> Path:
    """The folder a record lives in, by its ID prefix: questions, decisions or changes."""
    prefix = str(ident).split(":")[-1].split("-")[0].upper()
    return base / _RECORD_HOME.get(prefix, DECISIONS)


def record_files(base: Path, prefix: str) -> list[Path]:
    """Every record of one kind (`Q`, `DEC`, `CR`, `AMD`), in ID order."""
    return sorted(record_dir(base, prefix).glob(f"{prefix}-*.md"))


def record_file(base: Path, ident: str) -> Path | None:
    """The file of one record by its ID (`<ID>.md` or `<ID>--<slug>.md`); None when there is
    none."""
    ident = str(ident).split(":")[-1]
    folder = record_dir(base, ident)
    exact = folder / f"{ident}.md"
    if exact.is_file():
        return exact
    named = sorted(folder.glob(f"{ident}--*.md")) if folder.is_dir() else []
    return named[0] if named else None


def all_records(base: Path) -> list[Path]:
    found: list[Path] = []
    for folder in RECORD_DIRS:
        root = base / folder
        if root.is_dir():
            found += [p for p in root.glob("*.md") if p.name != VIEW_NAME]
    return sorted(found, key=lambda p: p.name)


def diagrams_home(base: Path, name: str = "") -> Path:
    """Where a diagram file lives: the project's one `diagrams/` folder."""
    return base / DIAGRAMS


def diagram_files(base: Path, pattern: str = "*") -> list[Path]:
    """Every diagram file of the project."""
    found = list((base / DIAGRAMS).glob(pattern))
    return sorted(p for p in found if p.is_file() and p.name != VIEW_NAME)
