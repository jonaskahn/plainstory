# Trackers: Jira, GitHub, GitLab

Each project tracks its work in one tracker, set in its `project.yaml` (`kitlib/tracker.py`):

    ../ps-start/scripts/workspace.py tracker set --kind jira   --site https://acme.atlassian.net --project-key SHOP
    ../ps-start/scripts/workspace.py tracker set --kind github --repo acme/shop [--project 7] [--project-owner acme]
    ../ps-start/scripts/workspace.py tracker set --kind gitlab --project acme/shop [--status native]

Each project folder uses its own tracker. Setting a tracker configures ps-ship;
it never permits a write.

## The rules do not change with the tracker

- The files are the source of truth for what is asked; the tracker is the source of truth for
  delivery status.
- Content goes out only through a publish plan: a dry-run, the `PUBLISH …` line and a fresh
  yes to that exact plan. A stored yes never counts.
- Status comes back only when the person asks ("sync status", "what's the status"): ps-ship's
  `status_sync.py` reads it and writes it onto the local tasks. Never on a schedule, never by
  itself, and a sync never writes the tracker.
- Never delete, never set a status on the tracker, never retry a create whose result is
  unknown.

## How items land

| Ours | Jira | GitHub | GitLab |
| --- | --- | --- | --- |
| Feature | Story | Issue of type Feature | Issue |
| Task | Sub-task | Issue of type Task, sub-issue of the feature | Task work item, child of the issue |
| Body | Markdown converted by the Jira tool | Markdown as written | Markdown as written |
| Key | `SHOP-123` | `acme/shop#45` | `acme/shop#12` |

Labels on every item: `plainstory`, `proj:<SCOPE>`, `feat:FEAT-NNN`, `group:<name>`,
`milestone:<name>` and one label per feature tag: a plain tag as `tag:<word>`, a `key:value`
tag as itself (`area:billing`). No item sits above a feature: the group and the milestone
are labels. Labels are only added, never removed. GitHub and GitLab have no entity property,
so the body ends with a hidden marker, `<!-- plainstory:REF:FEAT-001 -->`. It finds the item
again when the registry has no key. A plan creates nothing whose marker already exists: it
stops and asks to record the existing key. Tasks need their feature's key first: publish the
feature level before the task level.

## Diagrams go as PNG

The feature embeds `diagrams/FEAT-001.flow.svg`; a tracker gets its PNG twin
`diagrams/FEAT-001.flow.png`, which sits beside the SVG since the picture was kept and is
committed with it. `publish.py plan` makes every missing or stale PNG the published items embed
(first converter found: cairosvg, rsvg-convert, inkscape, Pillow, ImageMagick, headless Chrome or
Edge). No converter →
exit 3 and a JSON question: install the one it names (`brew install librsvg`,
`sudo apt install librsvg2-bin`, `winget install ImageMagick.ImageMagick`) and plan again, or
plan with `--skip-png`. Never install it for the person.

In the item's body the image line becomes `Diagram: <alt> (see attached FEAT-001.flow.png)`
(`(kept in the project docs as …)` when the PNG was skipped). Each plan row lists its
`attachments`; the PNG files are bound by the plan hash, so a redrawn diagram needs a new yes.

| Tracker | How the PNG gets there |
| --- | --- |
| Jira, session tool | The MCP tool cannot upload a file. `ops` lists the PNGs per issue (`upload_by_hand`). With the REST client set, `record ... --jira` uploads them after the keys are saved; otherwise ask the person to attach each PNG by hand, or to skip them. |
| Jira, REST client | `apply --cr --jira` uploads each PNG to the new item (`POST /rest/api/3/issue/{key}/attachments`). A file already there with the same name and size is not sent again; nothing is deleted. |
| GitHub, GitLab | No upload path here: the plan and `apply`'s output list the PNGs; ask the person to drag each one into a comment on the issue (a comment survives the next body update), or to skip them. |

## Levels

`publish.py levels` (ps-ship) lists the levels one feature can publish now: the feature, then
its tasks (under the feature, once the feature has a key).

An update of a published item writes its title, body, labels and blocking links; it leaves the
parent alone. No issue is moved, re-parented, closed or deleted. A feature moved to another
group or milestone gets the new `group:` or `milestone:` label on its next update. The old
label stays, because labels are only added.

## Dependencies are blocking links

`depends_on` / `Depends on` means "must be complete first". It is published as a blocking
link, never a "relates to" link. Each plan row lists `blocked by:` keys.

| Tracker | How |
| --- | --- |
| Jira | an "is blocked by" issue link (the operation's `blocked_by`, through the Jira tool) |
| GitHub | an issue dependency: "blocked by" (`POST …/issues/{n}/dependencies/blocked_by`) |
| GitLab | an `is_blocked_by` issue link with `--blocking-links true` (a paid tier); always also a "Blocked by:" line in the body, the only record on Free |

Every GitHub and GitLab body also ends with "Blocked by: …" above the marker, readable on every
tier. A dependency not yet published has no key: the dry-run says so, and a later update adds
the link. Existing links are never removed.

## Status

Each tracker status means one local task status (`not-started`, `in-progress`, `blocked`,
`done`). Seeds per kind (`kitlib/tracker.py`):

| Tracker | Seeded statuses |
| --- | --- |
| Jira | To Do, Open, Backlog, Selected for Development → not-started; In Progress → in-progress; Blocked → blocked; Done → done |
| GitHub | Todo, open → not-started; In Progress → in-progress; Done, closed → done (Project status when linked, else open or closed) |
| GitLab | To do, `workflow::todo`, opened → not-started; In progress, `workflow::in-progress` → in-progress; Done, `workflow::done`, closed → done |

Any other status (a team's own "In QA", "Won't Do", "closed (not planned)") is asked once and
saved in `project.yaml`:

    tracker:
      kind: jira
      status_map:
        - tracker: In QA
          local: in-progress

Lookups ignore case. Setting the same tracker kind again keeps the saved answers.

## Changes after publish

Decided per feature by its status on the tracker as of the last status sync
(`.metadata/tracker-status.json`; `record.py route --of FEAT-NNN` says it, and before an edit
the agent offers to pull the status fresh):

| On the tracker | The change |
| --- | --- |
| Not done | Edited in place (`record.py change`, an in-place CR marked `publish: pending`). The next publish updates the same items: no new issue. A task already done there stays as written; new work is a new task. |
| Done | Never edited. The agent proposes a change request and opens it only on the person's yes: `changes/CR-NNN.md` (`feat: FEAT-NNN`), listed on the feature (`changes: [CR-NNN]`). Published (`--cr CR-NNN`), its tasks become new items linked to the done one. Its text follows when they are done; the item stays as it was delivered. |
| Several features | One change request. Its new items link to every done item it changes; a feature that is not done takes the text at the accept and is published again over its own item. |

| Tracker | How a change request's task is linked to the done item |
| --- | --- |
| Jira | a new Task with an issue link "relates to" the done item |
| GitHub | a new issue whose body says "Changes #N", and one comment on the original |
| GitLab | a new issue whose body says "Changes #N", and one note on the original |

## Milestones

Before grouping work into milestones, ask whether milestones already exist, on the tracker or
in the person's plan. If yes, use theirs: `../ps-start/scripts/workspace.py milestone add <name> --from tracker`
(or `--from plan`). A tracker milestone is matched by name, case ignored: publish sets the
GitHub milestone, the GitLab milestone or the Jira fix version of that name, besides the
`milestone:` label; none of that name on the tracker → the label alone. If none exist, suggest a
set and save it only after the person confirms (`--from suggested`).

## How the agent writes

Two ways, chosen by what the session has. Both run the same confirmed operations.

| Way | Publish | Read status |
| --- | --- | --- |
| A session tool: the Jira, GitHub or GitLab MCP server (`tracker-write`, `tracker-read`) | `tracker_apply.py ops` prints the operations and logs an INTENT for each; run them one by one, then `tracker_apply.py record --key ITEM=KEY` logs each RESULT | read each item, then `status_sync.py … --remote KEY=Status` |
| The official CLI, `gh` or `glab`, installed and logged in (GitHub and GitLab only) | `tracker_apply.py apply` runs and records them | `status_sync.py … --read` |
| The Jira REST client (`PLAINSTORY_JIRA_SITE`, `_EMAIL`, `_TOKEN`) | a change request: `tracker_apply.py apply --cr CR-NNN --jira`; diagram PNGs of a session-tool publish: `record ... --jira` | `status_sync.py … --jira` |

GitHub MCP: create or update the issue (with `type`), add it as a sub-issue of its parent.
GitLab MCP: `save_work_item` with `parent_id` and `labels`. An operation with `links` is a change
request's task: per link, Jira "relates to" the named key; GitHub and GitLab one comment on it.

The CLI path writes the same INTENT and RESULT lines to `.metadata/write-log.md` as Jira does.
It uses the CLI's own login: never read, print or store a token.
