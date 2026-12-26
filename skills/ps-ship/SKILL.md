---
name: ps-ship
description: "Publishes accepted features, tasks and change requests to Jira, GitHub or GitLab after a dry-run and a fresh yes to that exact plan; groups, milestones and tags travel as labels. Pulls task statuses back from the tracker, or sets the status the person states (\"FEAT-004 is done\"), tracker or not. Use only when explicitly asked to publish, ship or push to a tracker, or to sync, check or set a status. Never starts by itself. Do NOT use for writing, reviewing or changing features (use ps-craft)."
---

# ps-ship

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Publish to the project's tracker (Jira, GitHub or GitLab) behind a scope question, a dry-run
and a fresh yes to that exact plan. Optional: no other skill runs it, and nothing is published
unless the user asks now. How items land and look on each tracker:
`_shared/references/tracker.md`.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`. Artifacts follow `_shared/references/agent-style.md`.
Every other file only when a step or a table below names it.

## Writes

The tracker, through a session tool (`tracker-write`) or, for GitHub and GitLab, the `gh` or
`glab` CLI run by `scripts/tracker_apply.py`; then the registry `Tracker key` and `State`, the
RTM Tracker column and the write log (`references/field-ownership.md`). Locally also the PNG
twins of embedded diagrams (`diagrams/FEAT-NNN.<type>.png`) and `.metadata/diagram-png.json`. A status sync, or a status
the person states, writes only local files: task `Status:` lines, the feature roll-up and
`.metadata/tracker-status.json` (`scripts/status_sync.py`).

## Steps

Recap before you open a file (kernel.md, Data): `_shared/scripts/recap.py feature FEAT-NNN` (or `task TASK-NNN-N`, `group <name>`); details in `_shared/references/capabilities/knowledge.md`.

Status first and last (kernel.md): the first command on each item is `_shared/scripts/agents.py working <ITEM>... --skill ps-ship --doing "<a few words>"`; the last is Finish, with `--item` for each item.

1. **Detect.** `../ps-start/scripts/workspace.py tracker get` names the tracker. Say once which session tool or
   CLI will write (Jira, GitHub or GitLab MCP server; `gh`; `glab`). No tracker set → ask
   whether the team has one; only on their yes set it up (`../ps-start/scripts/workspace.py tracker set --kind ...`),
   otherwise deliver Markdown. A stored preference is never permission.
2. **Scope.** Require an explicit publish request and items accepted or later, up to
   `in-development` (`references/publish-protocol.md`), with a current approval;
   then ask one question: feature only · tasks only · feature + tasks · nothing. No default
   level: wait for the answer; never assume every level.
   Tasks need the feature published first. No parent item sits above a feature: its group,
   milestone and tags travel as labels (`group:<name>`, `milestone:<name>`, `area:billing` for
   a `key:value` tag, `tag:<word>` for a plain one).
   **Published items stay.** An update changes title, body, labels and blocking links only;
   it never moves, re-parents, renames or closes an item. A feature moved to another group or
   milestone gets the new label on the next update; the old label stays. A feature changed in
   place after publish (not done on the tracker; `record.py change`, ps-craft; its CR says
   `publish: pending`) is updated here, same items, on a new publish request.
   **Milestones.** Before work is grouped into milestones, ask whether they already exist on
   the tracker or in the person's plan. Yes: use theirs; on the tracker they are matched by
   name (`../ps-start/scripts/workspace.py milestone add <name> --from tracker`; publish then sets the tracker's
   own milestone, Jira fix version, besides the label). No: suggest a set and save it only on
   the person's yes (`--from suggested`).
   **Change requests.** A feature done on the tracker is never edited; its change request is
   published with `--cr CR-NNN` in place of `--level`: its tasks become new items linked to
   the done item of every feature it changes (Jira "relates to"; GitHub and GitLab a "Changes
   #N" line and one comment on each original). A feature in it that was not done carries the new
   text itself: publish that feature again.
3. **Plan.** `scripts/publish.py plan --root <project> --feat FEAT-NNN --scope <S> --level feature|task` → a
   dry-run table per level: `FEAT-004 → update acme/shop#45 (Feature)`,
   `TASK-004-1 → create (Sub-task of PROJ-123)`; every row adds
   labels and a body hash, and a Jira feature its priority. Exit 2 = blocked. Before showing it, read each listed item that
   has a key with the tracker's read tool. If it changed since the last publish, show the
   change and stop (`references/publish-protocol.md`).
   **Diagrams.** `plan` first makes the PNG twin of every diagram the items embed (missing or
   stale) and lists them per row: `attach (…): diagrams/FEAT-004.flow.png`. Exit 3 = no
   converter on this machine: show its JSON question once: install the one it names (such as
   `brew install librsvg`) and plan again, or plan again with `--skip-png` (the body then says
   the diagram stays in the project docs). Never install anything yourself.
4. **Confirm.** Show the full plan and `PUBLISH <S>:FEAT-NNN <hash>`. On the user's fresh yes to
   that exact plan: `scripts/publish.py confirm --root <project> --feat FEAT-NNN --scope <S>
   --level <same level> --confirm <token>`; false → stop. A remembered yes is never approval.
5. **Apply.** One operation at a time, bound to the plan hash. No deletes, no forced
   transitions. Never retry an ambiguous create; check the remote state first.
   - Session tool: `scripts/tracker_apply.py ops ... --confirm <token>` lists the operations
     (title, Markdown body with its marker, labels, priority, parent) and logs that each is
     about to be sent. Send every field it names. Jira labels on an update (`labels_how`): add
     them to those the issue has. Jira bodies go through the Jira tool's own conversion. A session tool cannot upload files: `upload_by_hand` lists the PNGs
     per issue. Jira with the REST client set (`PLAINSTORY_JIRA_*`): step 6 with `--jira`
     uploads them. Otherwise ask the person once to attach them by hand (Jira: to the issue;
     GitHub, GitLab: drag each into a comment on the issue) or to skip them.
   - `gh` / `glab`: `scripts/tracker_apply.py apply ... --confirm <token>` runs them, logs each
     call and records the keys.
6. **Record locally.** After a session tool: `scripts/tracker_apply.py record ... --confirm
   <token> --key ITEM=KEY ... [--jira]` (registry `Tracker key`, `Last published draft hash`,
   `State`, RTM Tracker column; `--jira` then uploads the plan's PNGs through the REST client,
   skipping a file already there; exit 3 lists any that did not upload). It also closes the log
   line of each item with a key; an item without one stays open in the log
   until you look on the tracker: `tracker_apply.py close --run <run> --landed|--not-sent ITEM`.

Status sync, only when the person asks: `references/status-sync.md`. It reads each published
item's status on the tracker and writes it onto the local tasks; it never writes the tracker.

A status the person states ("FEAT-004 is done", "TASK-004-1 is blocked by the bank") needs no
tracker, no published item and none of the steps above: `scripts/status_sync.py set
FEAT-004=done`, then Finish (`references/status-sync.md`, Set by hand). Only on their words;
never from what you conclude yourself.

## Stop when

Failed precondition, remote drift since the last publish (read before the write), identity ambiguity (a marker or label names another item),
ambiguous create, no write tool or CLI, no fresh yes, a task level before its feature is published.

## Finish

Run `_shared/scripts/finish.py --skill ps-ship --subject "<FEAT-NNN> publish record" --item FEAT-NNN --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`).
On `done`: report what was created or updated per level and what stayed local.

## Load only when

| Need | File |
| --- | --- |
| Dry-run sections, levels, exit codes | references/dry-run-format.md |
| Owned fields, local updates, issue types | references/field-ownership.md |
| Publish protocol, the remote read before a write | references/publish-protocol.md |
| Tool capabilities | references/capabilities.md |
| The publish lint gate, its exit codes and findings | _shared/references/capabilities/quality.md |
| Trackers: how items land, keys, labels, status, ways to write, diagram PNGs | _shared/references/tracker.md |
| Status from the tracker to the files, a status set by hand, the ask-once status map | references/status-sync.md; scripts/status_sync.py --help |
| A step above is unclear or a script errors | references/procedure.md |
