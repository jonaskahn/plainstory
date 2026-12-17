# Several projects

One folder is one project (`ps-start/references/layouts.md`): `<project>/project.yaml` marks it
and holds its key (`scope`, the ID prefix such as `RP`). Apps that are built, released or
tracked apart each get their own project folder, side by side: `platform/mobile-spec/`,
`platform/backend-spec/`, each with its own groups, features, tasks and tracker.

## Setting it up

- **Several apps in one folder.** `start.py` lists them in `surface.apps` from folder names and
  build files alone (nothing is opened), and intake asks once: one project for all (each app a
  code root), or one project per app. One project stays the default. For one project per app,
  run `workspace.py init --name Mobile --scope MOB --code mobile` once per app, each in its own
  project folder, with the codes the person confirmed.
- **Finding the project.** Scripts walk up from the current folder to the nearest
  `project.yaml` with `kit: plainstory`; if none, they look in the folders just below. When
  several project folders sit side by side there, the script asks which one (`--cwd <folder>`).
- A feature never moves between projects; withdraw it and shape it again in the other one.

## A feature belongs to one project

Shape splits work that touches several apps into one feature per project, under the same
group name: "Login" becomes `API:FEAT-003` in one project folder and `MOB:FEAT-002` in another.
Each has one owner, one code root and one tracker project.

- IDs are per project: `MOB:FEAT-001` and `API:FEAT-001` are different features. Inside its own
  project an ID needs no prefix; an ID with another project's prefix names something that is
  not in this folder, and the kit never reads it as one of its own.

## Waiting for another feature

A feature names what it needs in its front matter: `depends_on: [FEAT-003]` means that feature
must be done or settled first (every task done or blocked, at least one done). Use it when this
feature needs the other one working: data it writes, a flow it finishes.

- **Who waits.** Tasks are written from the feature alone, so a dependency never holds tasks
  back. Inside one run (`batch.py`) it orders the items.
- **Checks.** Lint L-050 reports a dependency on another project's ID (`API:FEAT-003`: not this
  project), on a feature with no feature, and a cycle. Group order is compared too.

## The console

The console shows the project its folder holds: groups in work order, features by wave. A
feature that still waits says so on its card ("waits for FEAT-003"), and the feature page
lists what it depends on and whether each is met.
