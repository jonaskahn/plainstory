# Status: from the tracker, or by the person's word

With a tracker (Jira, GitHub or GitLab), that is where delivery status lives. The files take it
from there, and only when the person asks: "sync status", "what's the status", "update status".
Never on a schedule, never by itself, never as a side effect of another step. Nothing is
written to the tracker by a sync.

## Run

1. **Read.** For each published item (`status_sync.py plan` lists any not read yet, exit 2),
   read its current status:
   - Jira: the session's Jira tool, then `--remote KEY=Status` per item; or `--jira` through
     the REST client (`PLAINSTORY_JIRA_SITE`, `_EMAIL`, `_TOKEN`).
   - GitHub / GitLab: `--read` through `gh` / `glab` (closed wins, then the Project status,
     the `workflow::` label, else open); or the session tool and `--remote`.
2. **Plan (dry run).** `scripts/status_sync.py plan --remote SHOP-12=In QA ...` maps each
   status to a local task status (`not-started`, `in-progress`, `blocked`, `done`) and shows a
   table: item, tracker key, tracker status, local before → after. A task takes its own
   item's status; a task without an item of its own takes its feature's. The feature (and a
   change request) rolls up from its tasks (`_shared/references/status-map.md`).
3. **Unmapped status → ask once (exit 3).** The JSON names each unknown status, the items
   that have it and the four choices. Ask the person what each means here, then save:
   `status_sync.py map "In QA=in-progress" "Resolved=done"`. It goes to `project.yaml`
   `tracker.status_map` and is never asked again. Run step 2 again.
4. **Write.** `status_sync.py sync` with the same options writes the task statuses and the
   roll-up. When every task of a change request is done, the sync also writes its text into the
   done features it changes (`written` says so); one that cannot take it is named with what to do.
   Writing local files on the person's request needs no extra confirm: show the
   table it prints (`table`) and what changed (`written`).

5. **Save.** Finish as in SKILL.md, with `--subject "status sync"` and each synced feature as
   `--item`. The write is logged, so the checkpoint commits the changed statuses and
   `.metadata/tracker-status.json`. A feature that someone edited since the last commit is left
   for them: the checkpoint names it.

## Set by hand

The person says where the work stands: "TASK-001-1 is in progress", "FEAT-001 is done". It works
with no tracker and before anything is published.

`scripts/status_sync.py set FEAT-001=done TASK-002-1=in-progress [--reason "..."]`

- **Only the person's words set a status.** Never set one because the work looks finished. Words
  that fit two items or two statuses: ask which.
- A task takes the status. A feature or a change request (`CR-001=done`) sets its tasks, then
  follows them as after a sync; `in-progress` and `blocked` leave its finished tasks alone,
  unless all of them are finished.
- `blocked` needs `--reason`: what is missing.
- A mistake is taken back the same way: `FEAT-001=not-started` makes the feature accepted again,
  `FEAT-001=in-progress` reopens it. Refused when the tracker itself says done (reopen it there,
  then sync) or when a change request already builds on the done feature.
- The feature must be accepted and have tasks. Without tasks, say so and offer to write them.
- `waits` names a task that still depended on an open one. Tell the person; the status stands.
- `not_done_because` says why a feature is not `done` yet, such as a criterion no task covers.
- `on_tracker` names the items that are published. The tracker is not told, and the next sync
  takes its status again, so say that once.

Then save as in step 5.

## The map

Seeds per tracker kind (`kitlib/tracker.py` `SEED`) cover each default workflow (Jira
To Do / In Progress / Done; GitHub Todo / In Progress / Done, open, closed; GitLab
`workflow::` labels and native statuses). Anything else is asked, never guessed. Lookups ignore
case and extra spaces. `status_sync.py map` with no values prints the map in use. No code is
generated per tracker: the saved answers are the whole customisation.

## What the sync decides next

`sync` saves what it read in `.metadata/tracker-status.json`. That record decides how a later
change to a published feature lands (`_shared/references/tracker.md`, Changes after publish):
not done on the tracker → edited in place and updated on the next publish; done → a change
request, proposed first. The output's `done_on_tracker` and `note` say which features are done.
