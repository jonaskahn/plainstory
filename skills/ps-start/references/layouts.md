# Layouts

One folder is one project, and the person chooses its name. The spec lives in a plain folder
named after it: the slug of the name, so "Refund Portal" becomes `refund-portal/` (the person
may pick another folder name), next to
whatever else is in the working folder. Every project has the same folders, and they follow
the work: what came in, what was understood, what is being built, what was decided. There is
one work model, feature → tasks, worked one group at a time (`_shared/references/chain.md`).

`<project>/project.yaml` marks the folder (`kit: plainstory`) and holds the project's name, its
key (`scope`, the ID prefix such as `RP`), governance and groups. All spec paths are relative
to the project folder. A project may name its code folder (`code: ../app`); code roots are
read-only evidence.

## Finding the project

Every script walks up from the current folder to the nearest `project.yaml` with the marker.
When none is found, it looks in the folders just below the current one: one project folder
there is used; several are an ask (exit 3) that lists them, answered with `--cwd <folder>`.

## The folders

    <project>/
    ├─ project.yaml      the marker, name, key, governance, groups in work order
    ├─ INDEX.md          root board: the stages in order, the groups, what to do next
    ├─ GUIDE.md          how to read this folder
    ├─ inputs/           what came in (never edited)
    │  ├─ sources/       SRC-NNNN--slug.md snapshots, raw/ original bytes, imports/<batch>/
    │  ├─ assets/        mockups, images, links the user gave
    │  └─ snapshots/     remote snapshots (jira/, confluence/)
    ├─ analysis/         what we understood
    │  ├─ ideas/         IDEA-<slug>.md briefs
    │  ├─ material/      MAP.md, the picture of the imported material
    │  ├─ as-is/         <target>.analysis.md, how existing behaviour works
    │  ├─ baseline/      the legacy register
    │  └─ candidates/    worker files, assignment.tsv
    ├─ features/         what we build
    │  └─ <group>/
    │     └─ FEAT-001.md   the feature, then `## Tasks`: its tasks
    ├─ diagrams/         every picture, named after what it shows (FEAT-001.flow.svg), and its PNG twin
    ├─ review/
    │  └─ FEAT-001/      review pack, reviewer brief, debate, dor.md
    ├─ questions/        Q-NNN--<slug>.md
    ├─ decisions/        DEC-NNN--<slug>.md
    ├─ changes/          CR-NNN--<slug>.md (in place); CR-NNN.md with its own `## Tasks` for a feature done on the tracker
    └─ .metadata/        machine truth; no board

Other record kinds (amendments, risks) follow the same flat pattern. Nothing outside these
folders is read as evidence; `graph build` and the quality gate report any other top-level
folder (list extras in the manifest `ignore_folders`).

| Folder | Owner |
| --- | --- |
| `inputs/` | ps-craft intake; the assets capability writes `assets/` |
| `analysis/` | ps-craft |
| `features/<group>/FEAT-NNN.md` the feature and its tasks | ps-craft |
| `diagrams/`, `review/` | ps-craft |
| `questions/`, `decisions/`, `changes/` | `record.py`, ps-craft |
| `.metadata/` | shared scripts. Tracked: registry, asset registry, write log, scan decisions, provenance, `READ-FIRST.md`. `generated/` and `run/` are git-ignored (`_shared/references/graph-model.md`) |

A feature is one file. Everything above `## Tasks` is the feature: the feature gate hashes only
that part. The tasks under `## Tasks` carry their own front matter keys in the same file
(`tasks_hash`, the feature hash they were written for; `tasks_status`; `tasks_confirmed_*`), so
editing tasks never reopens the feature, and editing the feature marks the tasks stale.

A group is a folder under `features/` and a line under `groups:` in `project.yaml`; the list is
the work order. A feature file is found by its ID in any group: ask `graph.py show <item>` for
its path instead of building it by hand. `record.py regroup` moves the file; nothing inside it
changes.

## Boards (INDEX.md)

Every folder above `.metadata/` has an `INDEX.md`. It is generated on every `finish.py`, never
edited, git-ignored, and always the same shape: six header lines, then one table row per child.

    # features/refunds
    Up: ../INDEX.md
    Holds: the features of group refunds
    Owner: ps-craft (features, tasks)
    State: tasks round · 1/2 confirmed
    Next: update tasks of FEAT-002

| Board | Columns |
| --- | --- |
| root | the stages, then each group: round, features done |
| `inputs/*` | kind, hash, used by |
| `analysis/*` | status, became |
| `features/` | round, features, tasks, built |
| `features/<group>/` | wave, feature, tasks, built, next |
| `review/` | result, hash reviewed |
| `questions/`, `decisions/`, `changes/` | status, affects, blocks |

Tracing. Down: follow the links and `Next:` from the root board. Up: `Up:` on every board.
Across: `used by` (source → idea, feature), `became` (idea → features), `affects` and `blocks`
(record → features). Fix a wrong board by fixing the files it reads and running
`graph.py build`, never by editing the board.

## What git tracks

Authored files and the truth flat in `.metadata/` are tracked. Generated files, run-time
files, boards (`INDEX.md`), and the review pack and brief are git-ignored (the project folder's
own `.gitignore`, written by `workspace.py init`) and rebuilt on demand
(`_shared/references/checkpoint.md`). The project folder is either part of the code repository
(`shared`) or its own local repository that the code repository does not see (`local`);
`scripts/workspace.py repo get|set` shows and switches it. With no repository around it, init
makes the project folder its own.

## Rules

- Git is optional. `workspace.py init` works in a plain folder and skips every Git step (no
  `.gitignore` or `.gitattributes` lines, no history backfill); inside a repository it adds
  them. A folder that later joins a repository gets them from `workspace.py refresh --apply`.
  The checkpoint reports `no-repo`. Never initialize Git only to enable workers or a
  checkpoint.
- An ID with another project's prefix (`API:FEAT-001`) names something outside this folder.
- Never write outside the project folder unless asked. `workspace.py init` and `refresh --apply`
  never create or change a repository `AGENTS.md`; that file belongs to the code repository. The document
  map is the project's `GUIDE.md`.
- `inputs/assets/` holds user-provided references; only the assets capability writes there.
