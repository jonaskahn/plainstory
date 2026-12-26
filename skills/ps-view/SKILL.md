---
name: ps-view
description: "Opens the local web console for a Plainstory project: Home (what needs a decision first), Features with a Trace tab from requirement to tasks and tracker items, a page per feature, and Decisions. The person can answer questions, agree a purpose, accept features and change requests, confirm tasks and move a feature along its stages there, each checked by the kit's own scripts. Use when asked to open the console, dashboard or board, browse features, or check progress in a browser. The agent never advances an item through ps-view. Do NOT use for writing or changing features (use ps-craft), or publishing and status sync (use ps-ship)."
---

# ps-view

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Open a local web console over `.metadata/generated/data/`. Not a station: the agent never
advances an item here. The person can, from the page, through the same scripts the agent uses.

Read first, once per session: `_shared/references/kernel.md` only; the agent here writes no artifact and
decides nothing (the console's scripts enforce every rule). Every other file only when a step or a table below names it.

## Writes

`<spec root>/console/` (git-ignored), and `.metadata/generated/` rebuilt from the specs by the
kit's refresh (never by hand). The agent writes no spec and no tracker through ps-view.

## What the person can do in the page

Served by `view.py serve` (not with `--read-only`), the page offers actions where an item lives:
a decision card, the feature page and the details drawer of a question or decision. Each runs one kit
script, the same call the agent would make, so every gate holds (`kitlib/console_act.py`):

| Item | Actions | Script |
|---|---|---|
| Idea brief | agree the purpose: the Purpose card shown, bound to the brief's hash | `discover.py agree` |
| Question | answer (with the effect on each feature), move between spec and dev, withdraw | `record.py q …` |
| Feature | accept the feature, confirm tasks | `review.py accept`, `chain.py confirm` |
| Accepted or done feature | request a change: in place while not done on the tracker, else a change request on the person's yes | `record.py change` |
| Change request | accept it, confirm its tasks | `record.py accept-change`, `chain.py confirm --cr` |
| Untouched feature | submit for review, return to spec or review, reopen or accept the slice (never a content change: that is `record.py change`) | `transition.py` |
| Decision | record that a feature layer reflects it (the console lists the features that have not yet) | `chain.py apply` |

The actions run scripts of other skills: ps-craft (everything on a question, a feature's accept,
its tasks, a change or a decision) and ps-start (submit, return, reopen or accept a slice). An
action whose skill is not installed next to ps-view is shown off and names the skill to install.

Each action runs first on a throwaway copy of the workspace (the dialog shows the change or
the script's refusal), then on the person's confirm. It is refused while a parallel run is
open or when the item changed since the page showed it. Writes need the page's session token
and its own origin. Nothing is committed: the next `finish.py` or checkpoint commits. The next
`start.py --brief` (and the session hook) lists what was done in the console. Layout of the
actions and forms: `references/console.md`.

## Live

The open page updates itself (it polls `/live` every 2 s; `references/console.md`). Nothing
to export or rerun: `prepare` and `serve` build missing or stale data. Every kit script that
writes specs refreshes it when it ends. A poll rebuilds a project whose spec files changed by
hand (a project with an open run waits for `batch.py`).

## Steps

0. `sh _shared/scripts/runtime.sh check`.
1. `scripts/view.py doctor --cwd <project>` (exit 1 Node missing or console damaged; 4 data stale).
2. Node missing → show `runtime.sh plan node`; install only after a yes in this session.
3. Stale or missing data needs nothing: the next step rebuilds it.
4. `scripts/view.py prepare --cwd <project>`. Local changes in console/ → ask keep or `--force`.
5. Start `view.py serve --cwd <project>` in the background; give the printed address and how to stop.

## Stop when

Node not approved; console/ has local changes; packed console fails its checksum.

## Finish

Report the address and what each screen reads. Then return to the run (`start.py` `handoff`).

## Load only when

| Need | File |
| --- | --- |
| Screens and their data | references/console.md |
| Data format and owners | _shared/references/data-format.md |
| Runtime consent | _shared/references/runtime.md |
| A step above is unclear or a script errors | references/procedure.md |
