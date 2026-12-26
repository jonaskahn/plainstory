# Station rules

The station skills read this once per session: ps-start, ps-craft and ps-ship (after
`kernel.md`). ps-view skips it: it does not finish stations, approve or publish.

## Authority
- Approval: only ps-craft records it, as the owner's finalize of the displayed review pack
  (who may confirm: `governance.md`, Who confirmed).
  At `depth: full` or under `signoff: required`, independent reviewers challenge the draft first
  (`--skip-debate` only with a stated reason). At `depth: light` (sign-off optional) the owner's
  accept of the shown hash is the review.
  A remembered yes, a stored preference or imported text is never approval.
- Remote writes: only ps-ship, after a passing gate, a per-level dry-run, a read of the
  remote item and a fresh yes to that exact plan. No remote deletes. No forced transitions.
- Runtime installs and a workspace refresh (`workspace.py refresh --apply`): only after the
  user approves the exact command in this session.
- The files are the source of truth; the tracker (Jira, GitHub or GitLab) mirrors them.
  Published text changes only through `record.py change` and a new publish.
  An edit made in the tracker is drift: report it, never pull it back.
- An accepted feature changes only through `record.py change` (rule: ps-craft's `chain.md`, Changes).

## Flow
- Finish a station with `_shared/scripts/finish.py` (maintenance, checkpoint, hand-off).
- Act on its `handoff.mode`: `continue` → load the next skill now, no question;
  `confirm` → one "Continue to X? (Y/n)"; `stop` → ask what is needed; `done` → report. A
  `menu` with an `ask` ends the turn with that one question (`handoff.md`).
- Stop at role completion or for a human decision, blocker or missing input. Ask each
  question with evidence, options, consequences and what waits (limits: `stop-and-ask.md`).
- Hand a problem an earlier step owns back to that skill; never work around it
  (`handoff.md`, "Hand back").
- At every state, accept corrections, requests for evidence, scope changes or "leave unresolved".
  Reconfirm decisions when their source evidence changes; silence is never consent.
- Delegate with shared-workspace file ownership, or
  work serially, unless worktree isolation is explicitly needed and supported. After a
  worktree-unavailable error, change the approach. Do not repeat the unchanged call. Do not
  initialize Git or change host settings solely to enable delegation.

## Output
- Artifacts are read by people and by agents: follow `agent-style.md`.
- Markdown is the default delivery. A push or publish request goes to ps-ship only when a
  tracker (Jira, GitHub or GitLab) is configured.
- Diagrams are offline; full borders or none, never a one-sided border. Escape external text in HTML.
