"""Small helpers shared by tests that write item files."""

from pathlib import Path


def put(path: Path, text: str) -> Path:
    """Write a file, creating the item folder it lives in."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def task_block(n: int, title: str = "[backend] Criterion", done: str = "criterion verified") -> str:
    """One task in the current shape: traces, one Do step, Done when."""
    return (
        f"### TASK-001-{n} — {title}\nTraces to: AC-001-{n}\nDo:\n  1. Meet the criterion.\n"
        f"Done when: {done}\n"
    )


def put_tasks(feature: Path, body: str, **fm) -> Path:
    """Write tasks into a feature file's `## Tasks` section (a bare feature when it has none).

    `fm` holds the tasks keys under their own names (`spec_hash`, `status`, ...); the feature
    file stores them with the `tasks_` prefix (`tasks_hash`, `tasks_status`, ...).
    """
    from kitlib import featdoc, frontmatter

    if not feature.is_file() or not feature.read_text().strip():
        put(feature, f"---\nid: {feature.stem}\ntype: feature\n---\n")
    fm = {k: v for k, v in fm.items() if v is not None}
    feature.write_text(featdoc.with_tasks(feature.read_text(), frontmatter.render(fm, body)))
    return feature
