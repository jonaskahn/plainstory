# Status map

Every feature and task has one closed set of states (`kitlib/schema.py`
`STATUSES`). People and skills set the early states. The late states follow the tasks
(`kitlib/progress.py`), so nobody types them into a file and they never disagree with the tasks.
Each board (`<folder>/INDEX.md`) shows every item's state and progress
(`in-progress · 2/5 done`). A group has no status of its own: its **round** (features, tasks,
done) is computed from its features (ps-craft's `chain.md`).

| Kind | States | Stored in |
| --- | --- | --- |
| feature | see below | feature front matter |
| task | `not-started` · `in-progress` · `done` · `blocked` · `withdrawn` | the task's `Status:` line |

## Repository feature statuses

`draft`, `in-review`, `ready-to-publish`, `published`, `ready-for-dev`, `in-development`,
`done`, `superseded`, `withdrawn` (`schema.STATUSES`).

`ready-to-publish` is the stored value; readers see it as **accepted**. The approval reads
`accepted` (the owner's accept), `signed-off` (a formal sign-off) or `needs-signoff` (only an
accept exists while sign-off is required).

## Tracker mapping

Status flows from the tracker to the files, when the person asks (ps-ship's status sync). Each
tracker status maps to one task status: `not-started`, `in-progress`, `blocked` or `done`. The
seeds per tracker are in ps-ship's `tracker.md` (Status); any other status is asked once and saved in
`project.yaml` `tracker.status_map`. Lookups ignore case. Without a tracker the person states the
status. The feature then follows its tasks
(below). Jira snapshots are checked against the same map (lint L-044).

## Task statuses

Every task carries `Status:` in the `## Tasks` section of its feature file (`features/<group>/FEAT-NNN.md`):
`not-started` (the default when the line is absent), `in-progress`, `done` or `blocked` (with
`Blocked because:`). `Status by:` names who set it. A withdrawn task stays as a `~~TASK-001-3~~`
tombstone. Progress reaches these lines through ps-ship, when the person asks: from the tracker
(status sync) or by their own word ("TASK-001-3 is done", `status_sync.py set`). An item that is
on the tracker takes the tracker's status again at the next sync. Nobody edits the lines by hand. A hand-written word still reads right when it plainly means one
state: `In progress`, `building`, `WIP` read as `in-progress`. Any other word reads as
`not-started`.

## What follows the tasks

After a task status changes, the feature is recomputed (`progress.sync`). Only the front matter
`status:` line changes.

- Feature (from an accepted state): any task started → `in-development`; every task `done` and
  every criterion covered by a done task → `done`. A reopened task moves `done` back to
  `in-development`. A feature does not fall back from `in-development` by itself, because the
  accepted state it came from is not stored. Only the person taking a status back by word
  (`FEAT-NNN=not-started`) makes it accepted again, when its accept still holds.

A `draft`, `in-review`, `superseded` or `withdrawn` item never moves by itself.

## Who sets each status

| Status | Set by |
| --- | --- |
| `draft` | ps-craft when it creates the feature; ps-start's `return-spec` transition |
| `in-review` | ps-start's `submit-review` transition, after a passing review lint gate |
| `ready-to-publish` (accepted) | ps-craft only |
| `published` | No skill writes it now. ps-ship records a publish in the registry (`State: published`) and leaves the feature status unchanged |
| `ready-for-dev` | No skill writes it. It is recognised when a feature already carries it (for example mirrored from Jira); it reads like accepted |
| `in-development`, `done` | follow the tasks (`progress.sync`) |
| `superseded`, `withdrawn` | An authorized withdrawal or replacement; the ID stays as a tombstone |

## Ownership

The mapping is the seeds per tracker (`kitlib/tracker.py`) plus the project's answers in
`project.yaml` `tracker.status_map`; ps-ship asks for and saves them. The lint capability
checks status validity. Only ps-craft moves a draft to `ready-to-publish`. A status change
never implies approval; approval is a hash-bound accept or named evidence (ps-craft's `governance.md`).
