---
name: ps-start
description: "The door to Plainstory: finds the project folder or creates one (name, folder, key and a few setup questions), reads where the work stands and routes to ps-craft, ps-ship, ps-view or ps-explain. Use when starting, asking for help or what to do next, continuing or resuming (\"continue\", \"resume FEAT-004\"), naming or reordering groups or milestones, labelling features, asking for a picture (\"draw FEAT-004\", routed to ps-craft), or when no ps- skill is named. Stops for decisions and blockers. Do NOT use for writing or changing features, tasks or decisions (use ps-craft), or for Jira, GitHub or GitLab writes and status sync (use ps-ship)."
---

# ps-start

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

The door: read state from files, brief the user, set up what is missing, route to the skill
that owns the next step, and keep the run going until a person must decide.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`;
add `_shared/references/analysis.md` when intake begins. Artifacts follow
`_shared/references/agent-style.md`. Every other file only when a step or a table below names it.

## Writes

Setup only: the person's own identity on this machine (`_shared/scripts/identity.py set`,
never in the spec), seeded history (`_shared/scripts/history.py backfill --apply`), the
workspace and its settings (`scripts/workspace.py`), groups and their work
order (`workspace.py group add|order`), milestones and their delivery order
(`workspace.py milestone add|order`), feature labels (`_shared/scripts/record.py label`),
where the spec history lives (`workspace.py repo set`). Never a feature, task or tracker
issue.

## Steps

1. **Runtime.** `sh _shared/scripts/runtime.sh check` (Windows: `runtime.ps1 check`). No
   Python → show `runtime.sh plan python`; install only after a yes (`_shared/references/runtime.md`).
2. **State.** `scripts/start.py --cwd <project>`. Begin the reply with `Plainstory <kit_version>`.
   Exit 2 → print its reinstall command, stop. Exit 3 → list the choices, ask. A missing,
   stale or older graph is rebuilt (`graph_cmd`); it is generated, so no question. A
   `scopes_state[].agents` row with another `who` is another agent: `active` → leave its item
   alone; quiet → name it and ask before carrying its item on (`_shared/references/kernel.md`,
   People and agents). `identity.confirmed` false → ask the person who they are (options: the
   name `_shared/scripts/identity.py suggest` shows, or their own), then `identity.py set
   --username <u> --name '<Name>'`; never guess. A `history[<scope>].backfill` true (only inside
   Git) → offer `_shared/scripts/history.py backfill` (dry run), `--apply` after a yes.
   First contact, "help" or "what can you do": print `start.py --brief` (≤ 10 lines).
3. **New workspace** (`fresh_setup`). Read `surface`. If the message already names the change,
   that is the idea; never ask for it again. Ask only the `intake` questions the message and the
   surface left open, each with options and a recommendation (`references/intake.md`): the
   material they have (always asked; an empty surface drops the document and live-system
   options), how far (`--until`), how heavy (`--depth`, recommended from the idea, saying what
   you saw), where the spec history lives (`--repo`; asked only inside Git). In the same
   turn, propose the project name, its folder (the slug of the name they choose, e.g. `refund-portal/` for "Refund Portal") and a
   2–5 letter scope. Read back one line ("I will: …"), then `scripts/workspace.py init --name
   '<Name>' [--folder <folder>] [--scope <KEY>]`; it creates the project folder in the current
   folder. Do not ask for groups or milestones here: ps-craft
   proposes them with the first split. A raw idea or mockup goes to ps-craft Discover first.
4. **Existing project** (a feature added or changed, with or without a project folder). Read
   `surface` and offer `context_intake`; the options name what the glance found. Scan only on
   a yes: load ps-craft and run `../ps-craft/scripts/discover_docs.py --cwd <repository>
   --confirm-scan`, then follow `../ps-craft/references/repository-context.md`. Existing work
   is reconciled, never replaced. On resume ask only about new gaps or changed evidence.
5. **Route** by `handoff` (`references/routing.md`). `handoff.mode: continue` → load
   `../<next_skill>/SKILL.md` for `items` now. "continue", "next" or "resume" with no item →
   the whole scope, station by station. A named item → `start.py --item <key> --pack`, read
   the listed files, run its station. `stop` with a `menu` → ask one question with its options
   and load the picked skill with that option's `args`. `stop` → show the board, `ranking` as
   advice, ask. A task-progress request → the board (`_shared/scripts/chain.py status`); task
   fresh statuses come from ps-ship's status sync, only when the person asks. A status the person states ("FEAT-004 is done") → ps-ship, tracker or
   not. A change to a feature → ps-craft
   (`record.py change`). A picture asked for ("draw …", "diagram …", "illustrate …") → ps-craft,
   Draw on request, with the words as the target. Publish or "ship" → ps-ship when `workspace.py tracker get` names a
   tracker; otherwise say Markdown is delivered and offer `workspace.py tracker set --kind
   jira|github|gitlab ...` (`_shared/references/tracker.md`). The console → ps-view.
   A question about an item that asks for no write (what, why, how, what if, what is missing)
   → load `../ps-explain/SKILL.md` and answer there; it changes no state.
6. **Groups, milestones, labels** (`_shared/references/chain.md`). Groups: `workspace.py group
   list|add '<name>' --goal '<one line>'|order <first> <next> …`; moving a feature is
   `record.py regroup`, the owner's decision. Milestones: first ask whether they already exist (on the tracker or in the
   person's plan); use theirs (`--from tracker|plan`), else suggest a set and save it on the
   person's yes (`--from suggested`). `workspace.py milestone
   list|add <name> --goal '<outcome>' [--due YYYY-MM-DD]|order <first> …`; "what is next" is
   the current group's round for features and tasks. Milestones order the delivery, current
   milestone first (tasks may be written for any milestone; the current one is suggested
   first).
   Labels: `record.py label FEAT-NNN --milestone <m> --add <tag> --remove <tag>`;
   `workspace.py label list`. The root `INDEX.md` shows the same; never edit a board.
7. **Spec history** (`spec_repo`; `_shared/references/checkpoint.md`). "Keep the spec local":
   `workspace.py repo set local` (dry run), `--apply` after a yes; `repo set shared` goes back.
   Relay its warning when the surrounding repository already tracks spec files; never run `git rm` or
   `git add` yourself. Publishing works in both modes.

## Stop when

A scope or spec-root choice, setup answers, a runtime install, a workspace refresh (`scripts/workspace.py refresh`, `--apply` after a yes), a
spec-history switch (the dry run is shown, `--apply` waits for a yes), or `handoff.mode` is
`stop`. Question limits: `_shared/references/stop-and-ask.md`.

## Finish

Run `_shared/scripts/finish.py --skill ps-start --subject "<what changed>" --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`). On `done`: report the
resulting state.

## Load only when

| Need | File |
| --- | --- |
| First-run questions, read-back, suggested replies | references/intake.md |
| Route table, edge states | references/routing.md |
| Register or legacy baseline present | references/brownfield.md |
| Adopt an existing repository or add a feature; discovery and reconciliation | ../ps-craft/references/repository-context.md |
| The project folder; folders; boards; manifest fields | references/layouts.md; references/manifest-schema.md |
| Groups, milestones, tags, rounds, waves, changes | _shared/references/chain.md |
| Spec history shared or local only; what git ignores | _shared/references/checkpoint.md |
| Step-back, reset, guarded transitions | _shared/references/lifecycle.md; scripts/transition.py --help |
| Several items in one station | _shared/references/parallel-writers.md |
| Hand-off details, stop rules; role boundary | _shared/references/handoff.md |
| Sign-off and flow settings | _shared/references/governance.md |
| A step above is unclear or a script errors | references/procedure.md |
