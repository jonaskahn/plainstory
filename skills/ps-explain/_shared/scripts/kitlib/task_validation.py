"""Read-only task coverage checks shared by board, CLI and publish."""

import re
from pathlib import Path

from kitlib import (
    featdoc,
    frontmatter,
    hashing,
    ids,
    markdown,
    paths,
    rtm,
    schema,
)

APPROVED = ("ready-to-publish", "published", "ready-for-dev", "in-development", "done")
# A task says what must happen in business words; which code changes is the team's call. A
# code file name in a task is a sign the two are mixed up.
CODE_FILE = re.compile(
    r"\b[\w./-]+\.(?:py|ts|tsx|js|jsx|java|kt|go|rs|dart|rb|php|cs|swift|cpp|c|h|vue|svelte"
    r"|css|scss|sql|yaml|yml|json|toml|gradle)\b"
)


def asset_rows(base: Path) -> dict[str, tuple[str, str]]:
    """ASSET id to (kind, refs) from the scope's asset registry; empty when there is none."""
    path = base / paths.ASSET_REGISTRY
    if not path.is_file():
        return {}
    try:
        doc = rtm.read_table(path, list(schema.ASSET_REGISTRY_COLUMNS))
    except (OSError, ValueError):
        return {}
    kind, refs = doc.table.col("Kind"), doc.table.col("Refs")
    return {row[0].split(":")[-1]: (row[kind] or "other", row[refs]) for row in doc.table.rows}


def asset_files(base: Path) -> dict[str, str]:
    """ASSET id to its file, relative to the scope base; empty when there is no registry."""
    path = base / paths.ASSET_REGISTRY
    if not path.is_file():
        return {}
    try:
        doc = rtm.read_table(path, list(schema.ASSET_REGISTRY_COLUMNS))
    except (OSError, ValueError):
        return {}
    col = doc.table.col("File")
    return {row[0].split(":")[-1]: row[col] for row in doc.table.rows}


def asset_kinds(base: Path) -> dict[str, str]:
    """ASSET id to kind."""
    return {key: kind for key, (kind, _) in asset_rows(base).items()}


def _visual_findings(base: Path, tid: str, block, layer: str | None, feature_visuals: set[str]):
    """A task's Visuals must name registered assets or existing diagrams; UI tasks must cite one."""
    text = block.field_line("Visuals")
    cited = [r.id for r in ids.find_refs(text) if r.id.startswith("ASSET-")]
    diagrams = [
        p.rstrip(".,;") for p in text.replace(",", " ").split() if p.startswith("diagrams/")
    ]
    kinds = asset_kinds(base)
    out = [
        f"{tid}: Visuals names {a}, which is not in the asset registry"
        for a in cited
        if a not in kinds
    ]
    out += [
        f"{tid}: Visuals names {p}, which does not exist"
        for p in diagrams
        if not (base / p).is_file()
    ]
    if layer in schema.UI_TASK_LAYERS and feature_visuals and not (cited or diagrams):
        out.append(
            f"{tid}: a {layer} task needs Visuals: cite the mockup or diagram it builds "
            f"({', '.join(sorted(feature_visuals))})"
        )
    return out


def _block_lines(body: str, block) -> list[str]:
    return body.splitlines()[block.line - 1 : block.end]


def check(base: Path, feat: str):
    """Keep the CLI's (path, findings, parsed) contract without writing files."""
    findings = []
    feature_doc = paths.feature_doc(base, feat)
    tasks_path = feature_doc
    if not feature_doc.is_file():
        return None, [f"{feat}: feature draft not found"], None
    text = feature_doc.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error or not parsed.fm:
        return None, [f"{feat}: invalid feature front matter"], None
    status = str(parsed.fm.get("status", "unknown"))
    if status not in APPROVED:
        findings.append(f"{feat}: status is {status}; the review step in ps-craft finalizes it")
    # Imports are local to avoid a dependency cycle with the board evaluator.
    from kitlib.lifecycle import approval_state

    if approval_state(base, feat, text) != "fresh":
        findings.append(f"{feat}: active approval is absent, stale or invalidated")
    tasks_text = featdoc.tasks_doc(text)
    if tasks_text is None:
        missing = f"{feat}: no tasks yet: add a `## Tasks` section to {feature_doc.name}"
        return tasks_path, [*findings, missing], None
    tp = frontmatter.parse(tasks_text)
    if tp.fm.get("feat") not in (feat, f"{parsed.fm.get('scope')}:{feat}"):
        findings.append("the tasks belong to another feature")
    if tp.fm.get("spec_hash") != hashing.draft_hash(text):
        findings.append("tasks are stale: tasks_hash differs from the current feature")
    section = markdown.sections(parsed.body).get("Acceptance criteria")
    acs = set(markdown.ac_blocks(section))
    blocks = markdown.task_blocks(tp.body)
    removed = set(markdown.task_tombstones(tp.body))
    if not acs:
        findings.append("feature has no active acceptance criteria")
    if not blocks:
        findings.append("the Tasks section has no active tasks")
    from kitlib import changes

    covered = changes.proven_elsewhere(base, feat)
    kinds = asset_kinds(base)
    listed = {str(a) for a in parsed.fm.get("assets") or []}
    feature_visuals = {a for a in listed if kinds.get(a) in schema.VISUAL_ASSET_KINDS}
    for tid, block in blocks.items():
        layer = markdown.task_layer(block.title)
        if layer is None:
            findings.append(
                f"{tid}: title needs a layer prefix, one of [{'], ['.join(schema.TASK_LAYERS)}]"
            )
        elif layer not in schema.TASK_LAYERS:
            findings.append(
                f"{tid}: unknown layer [{layer}]; use one of {', '.join(schema.TASK_LAYERS)}"
            )
        findings += _visual_findings(base, tid, block, layer, feature_visuals)
        refs = ids.find_refs(block.field_line("Traces to"))
        if not refs:
            findings.append(f"{tid}: Traces to is empty")
        for ref in refs:
            if ref.id.startswith("AC-"):
                covered.add(ref.id)
                if ref.id not in acs or (ref.scope and ref.scope != parsed.fm.get("scope")):
                    findings.append(f"{tid}: traces to {ref}, which is not an active criterion")
        if not block.field_line("Do"):
            findings.append(f"{tid}: Do is empty; list the steps that complete this piece")
        for line in _block_lines(tp.body, block):
            retired = markdown.RETIRED_TASK_FIELDS.match(line)
            if retired:
                findings.append(
                    f"{tid}: {retired.group(1)} is no part of a task (files and technology "
                    "are the team's call); remove it"
                )
        for name in ("Do", "Done when"):
            hit = CODE_FILE.search(block.field_line(name))
            if hit:
                findings.append(
                    f"{tid}: {name} names the code file {hit.group(0)}; say what must happen "
                    "and leave files to the team"
                )
        said = block.field_line("Status") or ""
        if said.strip() and markdown.status_word(said) not in markdown.TASK_PROGRESS:
            findings.append(
                f"{tid}: Status {said.split()[0]!r} is not a status, so it reads as not-started; "
                "use one of not-started, in-progress, done, blocked"
            )
    for ac in sorted(acs - covered):
        findings.append(f"{ac}: no task covers this criterion")
    number = ids.feat_number(feat)
    for tid in [*blocks, *removed]:
        parsed_id = ids.parse_task(tid)
        if parsed_id is None or parsed_id[0] != number:
            findings.append(f"{tid}: task number does not belong to {feat}")
    return tasks_path, findings, tp


def label(base: Path, feat: str) -> str:
    """`FEAT-001 — Request a refund (LEG-100)`: the ID with the names a reader knows it by."""
    feature_doc = paths.feature_doc(base, feat)
    fm = (
        (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {})
        if feature_doc.is_file()
        else {}
    )
    name = str(fm.get("title") or fm.get("jira_summary") or "")
    aliases = [str(a) for a in fm.get("aliases") or []]
    text = f"{feat} — {name}" if name else feat
    return text + (f" ({', '.join(aliases)})" if aliases else "")
