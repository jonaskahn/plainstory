# The delivery chain: feature → tasks, features first

One model: feature → tasks. Write features by **group**. Deliver by **milestone**.
The tasks keep the hash of the feature above them.

## Groups

A group is a free-text label for features worked together: "refunds", "checkout", "admin".
It is three things:

- the folder `features/<group>/` that holds its feature files,
- a line under `groups:` in `project.yaml` (`- {name: refunds, goal: "…"}`); the list is the
  **work order**,
- a `group:<name>` label when published.

Groups are not fixed. When a split is accepted,
`record.py accept-split --group '<name>' [--goal '…']` adds a new group at the end.
`workspace.py group add|order|list` manages the list. `record.py regroup FEAT-NNN --group '<name>'` moves a feature. A feature that needs a feature of another group names it in an explicit
`depends_on`, which stays binding for its tasks (Order, below).

## Milestones and tags

A group says **what** a feature belongs to; a milestone says **when** it is delivered.

- `milestones:` in `project.yaml` is the delivery order, each with a goal and an optional due
  date: `workspace.py milestone add m1 --goal "a customer can request a refund" [--due
  2027-03-31] [--from tracker|plan|suggested]`, `milestone order m1 m2`, `milestone list`
  (progress and the current one).
- Before grouping work into milestones, ask whether milestones already exist, on the tracker
  or in the person's plan. Yes: use theirs (`--from tracker` matches the tracker's milestone by
  name when publishing; `--from plan`). No: suggest a set; save it only after the person
  confirms (`--from suggested`).
- A feature names at most one: `milestone: m1` in its front matter. Set it when the feature is
  written (`new_feature.py … --milestone m1`) or later (`record.py label FEAT-NNN --milestone
  m1`). A new name is added to the end of the order.
- Tags are free and need no declaration: `beta`, `area:billing`, `priority:high`, `release:2.1`
  (`record.py label FEAT-NNN --add area:billing --remove beta`; `workspace.py label list`). The
  keys `group` and `milestone` are not tags.
- Labels live in front matter, outside every hash. Labelling never makes a feature or its tasks
  stale and needs no fresh accept, even on a done feature. Published labels
  travel as tracker labels (`group:<name>`, `milestone:<name>`, the tag itself).

### Shape the whole scope, deliver by milestone

Quality first, small outcomes early:

1. **Shape everything wanted now.** The owner names the whole scope. ps-craft splits all of it,
   asks whether milestones already exist (theirs are used as they are), and otherwise proposes
   milestones in the brief's Proposed slices table: `m1` is the smallest outcome a
   person can use; each next one adds to it. The owner accepts the split and the milestones
   together.
2. **Write and accept every feature** of the group (the features round below). No feature gets
   tasks before it is accepted.
3. **Deliver milestone by milestone.** Tasks follow the earliest milestone that still has a
   feature not done (`labels.current`): its features are suggested first, then by wave. A later
   milestone's feature may still be picked: this is a recommendation, never a gate. A feature
   with no milestone comes after every milestone.

A milestone not yet done can be cut again: move a feature (`record.py label --milestone`),
change one not done on the tracker in place (Changes, below), or add a feature to it.

## Features first, then feature by feature

**Every feature of a group is written and accepted before any feature of that group gets
tasks.** After that, each feature moves on its own: its tasks are written and confirmed, and
the team builds from them. It never waits for a sibling's tasks.

| Step | Who | May start when | Gate |
| --- | --- | --- | --- |
| features of a group | ps-craft, one worker per feature, in parallel | every feature of every earlier group is accepted | `chain.py gate features` |
| tasks of ONE feature | ps-craft | every feature of its group is accepted, and each feature it depends on already has tasks | `chain.py gate tasks --feat FEAT-NNN` |
A feature is ready to hand over once its own tasks are confirmed (`chain.py confirm
FEAT-NNN --tasks --by …`), even while other features of the group have no tasks yet. Every
ready feature may get its tasks in one parallel run, the current milestone's first. The next
group's features may be written once this group's features are accepted. This group's tasks
do not hold them back.

**The BA line never waits for the build** (rule: `kernel.md`, Gates). A build, a task
status or a question parked for development (`stage: dev`) never holds a feature, an accept or tasks. Task statuses
(`not-started`, `in-progress`, `done`, `blocked`) come from the tracker or from the person's own
word: ps-ship writes them, on request (`ps-ship/references/status-sync.md`).

A group's **round** is a summary, not a gate: `features` (a feature is still open), `tasks` (all
features accepted; some feature has no confirmed tasks yet), `done` (every feature has
confirmed tasks). A change to a feature never sets a group's round back: the round names the
group's first features and tasks, and the change is tracked on the feature (Changes, below).
`chain.py gate tasks [--group G]` reports a whole group.

`chain.py status` prints every group in work order with its round (`empty`, `features`,
`tasks`, `done`), the current group, and each feature with its tasks. The root
`INDEX.md` and `features/INDEX.md` show the same to a person.

`--by` is `human` (the person said yes), `agent` (the agent decided alone, shown as such) or
`both`. Never record `human` without the person's yes.

## Order (waves)

Workers run in parallel, so order is written in the files, never left to who finishes first:

- feature front matter `depends_on: [FEAT-NNN]`: this feature needs that one first (another
  project's feature always carries its prefix; projects.md);
- a task's `Depends on:` line: this task needs that task first. It means **complete first**: a
  task waits for the tasks it names, and a feature for the features it depends on, however the
  groups are ordered.

From these the scripts compute **waves**: the first wave depends on nothing in the group, the
second on the first, and so on. A run (`batch.py`, parallel-writers.md) starts each item once
its dependencies are settled, so a slow item holds back only the items that need it. A
dependency points to the same group or an earlier one. A later group, a cycle or an unknown ID
is reported (`chain.py status`, lint L-050) before any worker starts.

## Links (hashes)

The tasks keep `tasks_hash` (the feature they were written from) and `tasks_confirmed_hash`
(themselves) in the feature's front matter, without their `Status:`, `Status by:` and `Blocked because:` lines, so progress never makes
them stale. Front matter is outside every hash, so stamping never makes anything stale.
Editing the body of a feature makes its tasks **stale**. Tasks updated to the new draft are
confirmed by the feature's next accept (`review.py accept`, its `tasks` answer), so a change in
place needs one yes, not two.

## Decisions flow back

A decision can come at any stage: Discover, writing a feature, writing tasks, or a technical
concern the owner settled (ps-craft SKILL.md, Technical concerns). Each becomes an accepted DEC
record that `affects` one or more features. It applies to those features **and their tasks**.
It never holds a sibling feature or another group (`stop-and-ask.md`):

1. `chain.py status` lists the decision as *to take in* on every layer it reaches.
2. Update from the top down: the feature, then the tasks. Never patch only the tasks.
3. Confirm each updated layer again; confirming records every decision known at that moment in
   its `decisions:` list. A layer the decision does not change is marked with
   `chain.py apply DEC-NNN --to FEAT-NNN --layer feature|tasks`.
4. Repeat until `chain.py status` shows nothing stale and nothing to take in.

A decision that changes nothing in a layer is still taken in there (confirm again, or `apply`),
so the record shows that layer was checked. A decision that changes the content of an accepted
feature goes through Changes, below, and never reopens a group's round. The decision itself
never edits a feature done on the tracker: its change is a nested CR.

## Changes

One rule for every change to a feature's content, whoever asks (the owner, a decision, a
question's answer) and whatever the feature's state. What decides is the feature's status on
the tracker as of the last status sync (`.metadata/tracker-status.json`), not whether a task
started. `record.py route --of FEAT-NNN` says the path before an edit (offer to pull the status
fresh first); `record.py change --of FEAT-NNN --title "<change>" [--why "<why>"]` takes it;
never pick it by hand. The feature keeps its **one FEAT ID** on every path: a change never
reserves a new feature. **One change is one change request**, however many features it reaches:
repeat `--of`, or give `--was "<words>" --now "<words>"` to find every feature that says them.

| The feature is | Path | What happens |
| --- | --- | --- |
| `draft` or `in-review` | edit | Edit the feature directly. No record; an answered question's amendment is closed after the edit with `record.py amend apply AMD-NNN`. |
| accepted, published or `in-development`, **not done on the tracker** | in place | A change request (CR, `subtype: in-place`) records why and the feature's base hash. Then, top down: back up and edit the feature (its approval goes stale), update the tasks and confirm them, and the owner accepts the feature again. A task done on the tracker stays as written; new work is a new task. Published: the CR says `publish: pending`, and the next publish (ps-ship) updates the same items. |
| **done on the tracker** (its item; or every task, so the feature is `done`), `shipped` | nested CR, proposed first | The agent proposes it and opens it only on the person's yes. A **nested CR** is one file, `changes/CR-NNN.md`: the **Delta** (per feature what is reworded, added, changed or withdrawn) and, under `## Tasks`, the **delta tasks**. The owner reviews and accepts the delta like a feature; its tasks are confirmed like any tasks. The feature stays as built until the CR's tasks are done on the tracker, then takes the new text and stays done. Same FEAT ID; no new feature, no `increment_of`. Published, its tasks are new tracker items linked to the done one. |
| several features, done or not | one nested CR | The same CR for all of them, kept under the first done one (`feat:`); `affects` lists every feature and each lists the CR (`changes: [CR-NNN]`). A feature that is not done takes the new text when the owner accepts the CR, a done one when it is delivered. Proposed first when one of them is done. |

Nested CR commands: `record.py change --of FEAT-NNN --title T` opens it (`changes/CR-NNN.md`, its
tasks in its own `## Tasks` section); `chain.py check FEAT-NNN --cr CR-NNN` checks the delta and says its size;
`chain.py rebase FEAT-NNN --cr CR-NNN` binds an open CR to features that changed since; `record.py
accept-change --of FEAT-NNN --cr CR-NNN --by …` accepts it; `chain.py draft FEAT-NNN --cr CR-NNN`
drafts its tasks; `chain.py confirm FEAT-NNN --tasks --cr CR-NNN --by …` and `chain.py gate
tasks --feat FEAT-NNN --cr CR-NNN` work as for any feature. CR task numbers continue after
every task of the feature and its other CRs, so none collides.

- **Never group rounds.** A change, in place or nested, never sets its group's round back and
  never holds a sibling's feature or tasks, or a later group. It makes stale only the
  layers of the features it changes (or its nested CR).
- **Content changes only through `record.py change`.** The lifecycle `return-*` transitions
  (ps-start's `lifecycle.md`) never edit content. A feature done on the tracker is never stepped back;
  its nested CR changes it, and only that CR writes its new text.
- **Not done means in place.** Until the tracker says done, a feature's wording and tasks are
  updated top down and published again over the same items.

Labels (milestone, tags) are not changes: `record.py label` sets them in every state.

## Parallel writing

Features are written in one parallel round per group; tasks may be written in parallel for the
features that are ready (`ps-craft/references/parallel-spec.md`): one `batch.py` run, one worker
per feature, `workers` at a time (5 by default), each item settled and shown in the console as
it returns (parallel-writers.md). Workers never ask the user. They return questions, and the
lead asks them all in one batch.

## Finding things

Every folder has a generated `INDEX.md` board with the same six header lines (`# path`, `Up:`,
`Holds:`, `Owner:`, `State:`, `Next:`) and one row per child
(`ps-start/references/layouts.md`, Boards). Start at the root board and follow `Next:`.
