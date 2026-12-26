# Maintain Plainstory

## Two editions

| | Core | Full |
| --- | --- | --- |
| Folder | `core/plainstory/`, one skill | `skills/ps-*/`, five skills |
| For | a chat that takes an uploaded ZIP | a coding agent with a project folder |
| Installed by | nothing; a person uploads the ZIP | `install.sh`, `install.ps1`, `npx skills`, the plugin |

Core lives outside `skills/` on purpose: `npx skills add` and the plugin read `skills/`, and two
skills must not answer the same request.

Core has its own guide, its own references and its own scripts, in `SKILL.md`, `references/` and
`scripts/`. Everything under `core/plainstory/_shared/` is made from full and never edited there:

- `workshop/tools/core_edition.py --write` (part of `make format`) takes the Python modules core's
  scripts import, the rule files, the templates and the drawing theme.
- Where a rule file names a script core lacks, the tool holds the words to replace. When full changes
  those words, it stops and names the place: decide what core says there, then change the edit.
- `--check` (part of `make lint` and of every CI run) fails on any difference, on a file core names
  but does not ship, and past 90 files.

So a rule is changed once, in full. A step only core has, such as handing over the ZIP, is written in
core. `workshop/tests/test_core_edition.py` makes a project with core alone and opens it with full:
the format may only change in both.

A module core needs must not lead to git, the graph or a tracker. When `core_edition.py --write`
suddenly adds many files, a shared module began to import one of those: move the part core needs into
a module of its own.

The words a request should and should not reach core with, and what a good answer does, are in
`workshop/evals/plainstory/`. They are read by people and agents; no test runs them.

## Release

A push to `main` and a pull request run the tests, on Linux only and once for each. A tag runs no
tests. Nothing raises a version or makes a tag by itself.

1. In a pull request, set the version in every place `workshop/tools/release.py check` names, run
   `make format`, and give the version its part in `CHANGELOG.md`: that text becomes the release notes.
   The console and its test data carry the version too: `make console`, then the two generators
   `workshop/tools/gen_console_demo.py` and `workshop/tools/gen_console_golden.py`.
2. Upload the core ZIP (`make package release`) once to Claude, ChatGPT and Gemini: is it accepted, does
   it start, can it open a second file, run a script and give back a ZIP and a PNG? No test here can
   answer that.
3. Merge, then tag the commit on `main` and push the tag:

   ```sh
   git tag -a v1.0.0 -m "Plainstory 1.0.0"
   git push origin v1.0.0
   ```

The `release` workflow then checks that the tag is a version on `main` and the same everywhere, waits
until the `tests` workflow passed for that commit, and makes a GitHub release with two files:

- `plainstory-core-<version>.zip` holds one folder, `plainstory/`, ready to upload.
- `plainstory-full-<version>.zip` holds the five `ps-*` folders with all 20 diagram types, for a skills
  folder.

Run it again from the Actions page with the tag's name when a run stopped half way: it keeps the notes
and the ZIPs that are there and adds what is missing. The same commit always gives the same ZIP bytes.
