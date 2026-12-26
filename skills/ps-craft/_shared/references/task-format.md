# Task format and ownership

A task says what this piece of work must get right that the feature does not already say.
It cites the feature's criteria and rules by ID and never copies their values. It never says
what the code looks like: files, signatures and commands are the build team's call.

Place: the `## Tasks` section at the end of the feature file, `features/<group>/FEAT-NNN.md`,
written once every feature of its group is accepted (`chain.md`). Everything above `## Tasks`
is the feature; the feature gate hashes only that part, so editing tasks never reopens the
feature. The tasks keep their own keys in the feature's front matter: `tasks_hash` (the
feature hash they were written for; a feature edit marks them stale), `tasks_status`,
`tasks_assets`, and, once confirmed, `tasks_confirmed_by`, `tasks_confirmed_hash` and
`tasks_decisions` (`chain.py confirm`). A nested CR (`changes/CR-NNN.md`) holds its own tasks
under its own `## Tasks`; their IDs continue the feature's numbering.

ps-craft owns the breakdown: IDs, titles, layers, traces, steps, dependencies, visuals, stop
conditions. Progress reaches the `Status:` lines through ps-ship: from the tracker, or as the
person states it. It never re-numbers, re-scopes or re-layers a task.

## Shape

    ### TASK-001-1 — [backend] Accept refund request in window
    Traces to: AC-001-1, AC-001-2, BR-001
    Depends on: None
    Do: Count days in the shop's time zone.
    Stop and ask if: the order has two partial payments.
    Status: not-started

The cited criteria are the test.

## Fields

- Heading: one `[layer]` prefix, then a verb-first title with one outcome. Layers: backend,
  frontend, mobile, devops, data, qa, design, docs (`schema.TASK_LAYERS`). Split by layer, not
  one task per criterion.
- `Traces to:` at least one AC, plus the BR or NFR that drives the task. Every active AC needs a
  task; one task may cover several. A technical task traces to the DEC that settled its technical
  concern and needs no AC.
- `Depends on:` task IDs, or `None`. It means **must be complete first**, never "related to".
  It may name a task
  of this feature or of a feature it depends on. It sets the task's wave (`chain.md`).
  Feature-level order is front matter `depends_on: [FEAT-001]`; use it only for a real "cannot
  start before".
- `Do:` only what the cited AC and BR leave open: an order, a convention, a boundary choice.
  One line, or `1.` steps when order matters. `Do: as AC-001-1` is fine. Product words only:
  the task check refuses a code file name.
- `Done when:` optional. Only for a value no cited AC has. Never restate a criterion.
- `Visuals:` ASSET IDs or diagram paths; required for frontend, mobile and design tasks when
  the feature has a visual.
- `Stop and ask if:` when whoever builds it must stop, not guess.
- `Status:` `not-started`, `in-progress`, `done` or `blocked`. New tasks start `not-started`.
- ps-ship writes `Blocked because:` (for `blocked`) and `Status by:`; never type them
  by hand. These progress lines are outside the tasks hash.

The task check refuses `Touches:` and `Stack:` lines: files and technology are the build
team's call. Withdrawn tasks stay `~~TASK-001-3~~` with a reason; never reuse
their numbers. The task check (`chain.py check FEAT-NNN`) checks coverage, layers, traces and
wording before the tasks are confirmed. Task progress differs from the graph's delivery states
(`status-map.md`).
