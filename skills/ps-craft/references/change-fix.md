# Changing features: in place or nested CR

What decides is the feature's status **on the tracker**, as of the last status sync, not
whether a task started (`_shared/references/chain.md`, Changes). Before you edit a published
feature:

1. `record.py route --of FEAT-NNN` says the path, why, the tracker status and the last sync.
2. Its `ask_first`: offer to pull the status fresh (ps-ship `status_sync.py sync --feat
   FEAT-NNN`, after reading the item). On yes, run it, then `route` again.
3. Follow `say`. Then one command starts the change:

    record.py change --of FEAT-NNN --title "<the change>" --why "<why>"

| The feature is | Path |
| --- | --- |
| `draft`, `in-review` | Edit the feature. No record. |
| accepted, published or in development, **not done on the tracker** | **In place**, below. |
| several features, or words that change (`--was`, `--now`) | **One nested CR**, below. |
| **done on the tracker** (its item, or every task, so the feature is `done`), `shipped` | **Nested CR**, below: proposed first, opened only on the person's yes. |

A change keeps the FEAT ID. It never reserves a new feature, never sets the group's round back,
and never holds a sibling or a later group.

## In place (not done on the tracker)

The CR (`changes/CR-NNN--*.md`, `subtype: in-place`) holds Why, Delta, Must not change
and the proposed wording. Fill those first. `cr.py check --cr CR-NNN` keeps the Delta valid and
the base hash current. Then, top down, in one run:

1. `record.py backup features/<group>/FEAT-NNN.md`, then edit the feature by the
   Delta. Its approval goes stale (the hash moved). A picture to show in the feature is part of
   the change: `scripts/embed_diagram.py FEAT-NNN diagrams/FEAT-NNN.<type>.svg --change CR-NNN
   --scope-root <project> --alt "…"`.
2. Update the tasks the change reaches. Confirm again: `chain.py confirm FEAT-NNN --tasks --by …`.
   Unchanged tasks keep their status. A task done on the tracker (`route` lists it in
   `done_tasks`) stays as written: new work is a new task.
3. The owner accepts the feature again. A published feature is marked `publish: pending` on
   its CR; the next publish (ps-ship) updates the same tracker items, never new ones.

## Nested CR (done on the tracker, or several features)

**One change, one CR**, however many features it reaches, done or not. Never open one per feature.
When a feature in it is done on the tracker, never open it unasked: say which one is done (its key
and status, from `route`), propose the change request in one line, and run `record.py change` only
on the person's yes.

The same words change in many places (a status name, a label, a limit):

    record.py change --was "Pending approval" --now "Waiting for finance" --title "…" --why "…"

It finds every feature that says them and writes the whole Delta. Show the owner the table and ask
for the accept. Add `--of FEAT-NNN` for only some features.

Anything else: `record.py change --of FEAT-001 --of FEAT-002 … --title "…"`, then fill the Delta.
One row per feature and action:

```markdown
| Feature | Target | Action | Was | Now | Source |
| --- | --- | --- | --- | --- | --- |
| FEAT-001 | AC-001-1, BR-001 | reword | "14 days" | "30 days" | |
| FEAT-002 | AC-002-3 | change | | | DEC-004 |
| FEAT-002 | new | add | | | owner, 2026-12-01 |
| FEAT-001 | AC-001-3 | remove | | | refunds by cheque dropped, DEC-004 |
```

- `reword` swaps words in the criteria, rules and NFRs it names, or in the whole feature (`all`).
  Prefer it: it needs no new criterion text. It is the only way to change a rule.
- `change` and `add` write the full criterion under Delta criteria (`Changes: AC-002-3`,
  `Changes: new FEAT-002`). `remove` gives the reason as Source.
- What the table does not name stays as it is. Write a Must not change section only to name
  criteria this change could easily break.

The CR is one file, `changes/CR-NNN.md` (`subtype: nested`). `affects` lists every feature, `feat:`
names the first done one, its home, and each feature lists the CR (`changes: [CR-NNN]`).

`chain.py check FEAT-NNN --cr CR-NNN` says what is missing, what the change leaves behind (other
features that say the old words, pictures to draw again) and its **size**:

| Size | What | Form |
| --- | --- | --- |
| small | only words change | the table; one task |
| medium | up to 4 criteria written | table and criteria; one task, or one per layer |
| large | up to 12 | tasks by outcome |
| split | more | one CR per outcome |
| new feature | mostly new behaviour | shape a feature instead |

The size is advice. Say it in one line; the owner decides.

**The feature text follows the change.** The accept of the CR is the accept of that text:

| The feature is | It takes the new text | Then |
| --- | --- | --- |
| not done | at the accept | its tasks are updated and confirmed when they say otherwise; published, it is published again over the same item |
| done on the tracker | when the last CR task is done (status sync) | nothing: it stays done, and its item stays as it was delivered |

When no feature in it is done, the CR is applied at the accept and has no tasks. Otherwise
`chain.py draft FEAT-NNN --cr CR-NNN` writes **one task for the whole change** (`Traces to:
CR-NNN`); split it only when layers or outcomes differ. The owner confirms it like any task. A
criterion keeps its ID, an added one gets the feature's next free ID, a removed one leaves a
tombstone. Never edit a done feature by hand. When a feature changed after the CR was opened, the
check says so: read it again, then `chain.py rebase FEAT-NNN --cr CR-NNN`.

Published (ps-ship `--cr CR-NNN`), each CR task is a new tracker item that carries what changes,
linked to the done item of every feature it changes: Jira "relates to"; GitHub and GitLab a
"Changes #N" line and one comment on each original.

Status from the tracker, on request: `../ps-ship/references/status-sync.md`.
