#!/usr/bin/env python3
"""Build the two ZIPs of a release, and say what changed in it.

    release.py zips --out DIR       plainstory-core-<version>.zip and plainstory-full-<version>.zip
    release.py check [TAG]          the version is the same everywhere, and the tag names it
    release.py notes [VERSION]      that version's part of CHANGELOG.md

Core holds one folder, ``plainstory/``: upload it as it is. Full holds the five ``ps-*`` folders the
installers give, with every drawing type: unzip it into a skills folder. The same commit always
gives the same bytes, so a ZIP can be checked against its tag.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_edition  # noqa: E402
import package  # noqa: E402

from kitlib import schema  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EDITIONS = ("core", "full")


def zip_folders(folders: list[Path], target: Path) -> None:
    """The folders side by side at the top of one ZIP, in a fixed order with a fixed clock."""
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for folder in folders:
            for path in sorted(p for p in folder.rglob("*") if p.is_file()):
                name = path.relative_to(folder.parent).as_posix()
                info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes())


def zip_name(edition: str) -> str:
    return f"plainstory-{edition}-{schema.KIT_VERSION}.zip"


def zips(root: Path, out: Path) -> list[Path]:
    problems = core_edition.check(root)
    if problems:
        raise ValueError("core is not ready to ship:\n" + "\n".join(problems))
    out.mkdir(parents=True, exist_ok=True)
    made = [out / zip_name(edition) for edition in EDITIONS]
    with tempfile.TemporaryDirectory(prefix="plainstory-release-") as raw:
        staged = Path(raw) / core_edition.NAME
        for path in core_edition.files(root):
            target = staged / path.relative_to(root / core_edition.CORE)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        zip_folders([staged], made[0])
        zip_folders(package.build(root, Path(raw) / "full", profile="extended"), made[1])
    return made


# ---- the version --------------------------------------------------------------------------------


def versions(root: Path) -> dict[str, str]:
    """Every place that states the version of a release."""
    plugin = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    console = json.loads((root / "console/package.json").read_text(encoding="utf-8"))
    project = (root / "workshop/pyproject.toml").read_text(encoding="utf-8")
    changes = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    found = {
        "kitlib/schema.py": schema.KIT_VERSION,
        ".claude-plugin/plugin.json": plugin["version"],
        "console/package.json": console["version"],
        "workshop/pyproject.toml": re.search(r'^version = "(.+)"', project, re.M).group(1),
        "CHANGELOG.md": re.search(r"^## (\S+)", changes, re.M).group(1),
    }
    for number, one in enumerate(market["plugins"], 1):
        found[f".claude-plugin/marketplace.json, plugin {number}"] = one["version"]
    return found


def check(root: Path, tag: str = "") -> list[str]:
    wanted = tag.removeprefix("v") if tag else schema.KIT_VERSION
    return [
        f"{place} says {found}, not {wanted}"
        for place, found in versions(root).items()
        if found != wanted
    ]


def notes(root: Path, version: str = "") -> str:
    """What CHANGELOG.md says about one version, without its heading."""
    version = version.removeprefix("v") or schema.KIT_VERSION
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    found = re.search(rf"^## {re.escape(version)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not found or not found.group(1).strip():
        raise ValueError(f"CHANGELOG.md says nothing about {version}")
    return found.group(1).strip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("zips").add_argument("--out", type=Path, default=Path("dist"))
    sub.add_parser("check").add_argument("tag", nargs="?", default="")
    sub.add_parser("notes").add_argument("version", nargs="?", default="")
    args = parser.parse_args(argv)
    try:
        if args.command == "zips":
            for path in zips(ROOT, args.out):
                print(path)
            return 0
        if args.command == "notes":
            print(notes(ROOT, args.version), end="")
            return 0
        problems = check(ROOT, args.tag)
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
