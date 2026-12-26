# Status sync: from the tracker to the files

The tracker (Jira, GitHub or GitLab) is where delivery status lives. The files take it from
there, and only when the person asks: "sync status", "what's the status", "update status".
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
