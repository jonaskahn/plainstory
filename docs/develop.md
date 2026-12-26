# Working on Plainstory

The repository holds the five skills, the shared code they copy, the console and the tests.

```text
skills/_shared/    shared references and scripts; the only place to edit them
skills/ps-*/       each skill; its _shared/ is a generated copy, never edited by hand
console/           the Svelte console that ps-view packs
commands/          extra slash commands (each skill is a command by itself)
workshop/          tests, fixtures, evals and the tools behind make
docs/              install, conventions, glossary, security, sources and this page
```

## Everyday commands

```sh
make            # list every group and command
make format     # Ruff fixes and formatting, then regenerate the bundle map and the _shared copies
make lint       # format check, Ruff, source validation, vendor, bundle and hygiene checks
make test       # unit and skill-library tests
make console    # type-check, test and pack the console (Node 24)
make package    # one self-contained ZIP per public skill in dist/
make hooks      # use .githooks, so every commit packs the console into ps-view
```

Run `make format` after changing anything in `skills/_shared/`, so every skill's copy changes in
the same commit. `make test docker` runs the unit suite in Python 3.13 with git installed.

## Before a commit

- `make lint` and `make test` pass.
- A rule has one owner ([rule-ownership.md](rule-ownership.md)); other files point to it.
- A changed behaviour has a line under Unreleased in [CHANGELOG.md](../CHANGELOG.md).
- Writing follows [conventions.md](conventions.md).
