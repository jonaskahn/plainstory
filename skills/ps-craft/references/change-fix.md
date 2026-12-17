# Changing a feature: in place or nested CR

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
| **done on the tracker** (its item, or every task, so the feature is `done`), `shipped`, or version 1 of a feature live before the kit (`origin: as-is`) | **Nested CR**, below: proposed first, opened only on the person's yes. |

A change keeps the FEAT ID. It never reserves a new feature, never sets the group's round back,
and never holds a sibling or a later group.

## In place (not done on the tracker)

The CR (`changes/CR-NNN--*.md`, `subtype: in-place`) holds Why, Delta, Must not change
and the proposed wording. Fill those first. `cr.py check --cr CR-NNN` keeps the Delta valid and
the base hash current. Then, top down, in one run:

1. `record.py backup features/<group>/FEAT-NNN.md`, then edit the feature by the
   Delta. Its approval goes stale (the hash moved).
2. Update the tasks the change reaches. Confirm again: `chain.py confirm FEAT-NNN --tasks --by …`.
   Unchanged tasks keep their status. A task done on the tracker (`route` lists it in
   `done_tasks`) stays as written: new work is a new task.
3. The owner accepts the feature again. A published feature is marked `publish: pending` on
   its CR; the next publish (ps-ship) updates the same tracker items, never new ones.

## Nested CR (done on the tracker, or version 1)

Never open it unasked. Say that the feature is done on the tracker (its key and status, from
`route`), propose the change request in one line, and run `record.py change` only on the
person's yes. The done feature and tasks stay as they are. It is linked both ways: the CR's
`feat: FEAT-NNN`, and the feature's front matter `changes: [CR-NNN]`. The CR is one file, `changes/CR-NNN.md`
(front matter `subtype: nested`, `feat: FEAT-NNN`), and holds:

- **Delta criteria**: a Delta table of added (`new`), changed, withdrawn (Source = reason) or
  kept criteria, plus Must not change (criteria whose tests stay green).
- **Delta tasks**: its own `## Tasks` section, only the work the change needs. IDs continue the
  feature's numbering.

```markdown
| Target | Action | Source |
| --- | --- | --- |
| AC-001-1 | change | refund window is now 30 days — DEC-004 |
| new | add | partial refunds — owner, 2026-12-01 |
| AC-001-3 | remove | refunds by cheque dropped — DEC-004 |
```

The owner accepts the delta like a feature. Its tasks are confirmed like any tasks.
The feature is then the original plus its accepted deltas. Published (ps-ship `--cr CR-NNN`),
each CR task is a new tracker item linked to the done one: Jira "relates to"; GitHub and GitLab
a "Changes #N" line and one comment on the original.

Kinds of delta on version 1 (from an as-is analysis):
- **Completion**: `add` for missing rows, `change` for partial rows.
- **Fix** (code wrong): one `change` row; Source cites the analysis row and CODE cite.
- Spec wrong, code right: correct the wording of version 1, not the code. Before accept, edit
  the draft; after accept, through a nested CR (`record.py change`).

## Version 1 of an existing feature (shape as-is or complete)

1. The owner confirms the asked rows; then run `analyze.py confirm <target> --confirmed-by-owner`.
2. `scripts/merge.py v1 --feat FEAT-NNN --analysis <target>` sets `origin: as-is`,
   `version: 1`, `analysis:`. It refuses an unconfirmed analysis.
3. ACs hold only rows confirmed done. Cite the analysis rows in Context, not code lines.
4. Accepted version 1 needs no new tasks: it is already built. Gaps become a nested CR.

To check a change against the code before calling it shipped, run
`analyze.py new FEAT-NNN --verify` (one row per AC). Status from the tracker, on request:
`../ps-ship/references/status-sync.md`.
