# Hand-off between stations

How one station passes work within the requested role. Under `flow: auto` (the default) the
hand-off is not a question: when a station finishes cleanly, the agent loads and starts the next
skill in the same turn. The run stops at the role boundary, or where a person must decide or
supply something. `governance.md` holds the setting; this file is the procedure every skill
follows.

## Contents

- The rule
- The role boundary
- When the run stops
- Procedure at the end of every station
- Next step menu
- Hand back, do not work around
- Entering at any state
- The user stays in control
- What a hand-off never does
- Example run

## The rule

**Continue within the requested role; stop for a decision, missing input, blocker or role completion.**

A finished station is no reason to pause. Lint, DoR and the task check are the machine gates
between stations and run automatically. The human gates are decisions only a person can make.
Under `flow: auto`, each stop asks one batch of questions, never a bare "continue?"
(`flow: guided` asks its one confirm, `governance.md`).

| Just finished | No blocker → next, automatically | Human gate |
| --- | --- | --- |
| ps-start setup | ps-craft: Discover for a new idea, else the station the board names | The intake questions |
| ps-craft Discover | Shape | The owner agrees the Purpose card |
| ps-craft Shape | — | The owner accepts the split and its milestones (`accept-split`) |
| Split accepted | ps-craft features round: every reserved feature of the group, in parallel | — |
| A feature written | `submit-review` (under `flow: auto` the agent passes the token itself; `guided` asks first), then review | `depth: full`: reviewers debate first; then the owner accepts (or signs off under `required`) |
| Every feature of the group accepted | ps-craft tasks for every ready feature (`tasks` station), the current milestone's first; a build never holds it | The owner confirms each feature's tasks |
| Tasks confirmed | The BA line ends: report the delivery | The person may publish with ps-ship, craft more, or stop |
| Any station, publish | Never automatic | ps-ship dry-run and a fresh yes to it |

`submit-review` moves a draft to review; it is not approval. The transition refuses on its own
while any business question of the feature is open, blocking or not, or the review lint fails,
so under `flow: auto` the agent may pass the token without asking. Only ps-craft records approval, from the owner's answer to
the table it just showed; who may confirm: `governance.md` (Who confirmed).

## The role boundary

ps-craft ends when the tasks of the features to build are confirmed. The team builds from the
accepted features and confirmed tasks, often in another repository or tool; the kit does not
plan or write code. The hand-off is then `done`, never a `continue`: the delivery is
reported, and publishing to a tracker stays a separate request (ps-ship). Task statuses come
back through ps-ship: from the tracker, or as the person states them.

## When the run stops

Stop, say why in one line, and ask (limits: `stop-and-ask.md`) when:

1. **A human decision is due**: split acceptance, feature acceptance or sign-off, a conflict
   between sources, a scope choice that changes boundaries, a reopened slice.
2. **An input is missing**: no source for a needed rule, an unanswered blocking question,
   an ambiguous write scope, sign-off evidence under `required`.
3. **A check stays red after one repair pass**: lint error, DoR gap, failing task check
   (ps-craft's `completion.md`, Repair). Never weaken a rule to keep moving.
4. **The state is unknown**: conflicting decisions, an incomplete transaction, an unknown
   station. Inspect; never guess.
5. **The next step is outside the local pipeline**: publication, a runtime install, a workspace
   refresh, rewinding published text. These keep their own explicit confirmations.
6. **The user asked to stop**: "only spec FEAT-004", "stop after review", "pause". Pass
   `--until <station>` to `handoff.py` and stop there.
7. **The BA line is finished**: every item is complete (accepted, tasks confirmed). Report the
   delivery; do not publish.

An unknown never authorizes a guessed answer. Save it as open (`stop-and-ask.md`); hold any
work depending on it and continue independent items. A non-blocking question changes no rule.

## Procedure at the end of every station

1. Finish the station's own work.
2. Run one command; it does maintenance, checks, notes "done" for the items under your agent
   name (`kernel.md`, People and agents), checkpoint and the hand-off decision:

   ```sh
   _shared/scripts/finish.py --skill <this skill> --subject "<what changed>" --cwd <project> [--item <key>]... [--until <station>]
   ```

   Pass `--item` when the user named items (only those move). Omit it
   for "continue" or a bare command (the whole scope, station by station). The decision alone,
   without maintenance: `_shared/scripts/handoff.py next --cwd <project> --done <skill>`.
3. Act on `handoff.mode`:
   - `continue`: print `say` as one line (for example `→ ps-craft for REF:FEAT-001, REF:FEAT-002`),
     apply each entry in `transitions` with `../ps-start/scripts/transition.py <action> --item <key>`
     (preview, then `--confirm` with the token it printed), then read `../<next_skill>/SKILL.md`
     and run it for `items` at once. If that skill is not installed, name it and stop.
   - `repair`: the lint gate is blocked. Fix the findings once, rerun finish.py with `--repaired`.
   - `confirm` (`flow: guided`): print the short summary and `ask`; a plain yes continues.
   - `stop`: print the summary, then the `reason` and the questions for every entry in
     `waiting`, in one batch, with 2–3 ready replies.
   - A `done` or `stop` answer with a `menu` ends with its `ask` as one question, the menu
     entries as the options (the recommended one first, `later` last). See "Next step menu".
   - `done`: report the delivery (accepted features and confirmed tasks) and stop.
4. After the next skill finishes, repeat from step 1. The chain ends only at a stop or done.

A transition that refuses (blocking question, lint) turns that item into a stop with the
refusal as the reason; the rest of the batch goes on.

Order inside one run: finish runnable work within the authorized role and gather its
questions at the end. After an answer, re-evaluate the board without crossing that boundary.

Write one short line per hand-off, not a report per station. The full summary (what was made,
open questions, checkpoint lines) comes once, at the stop or at done.

## Next step menu

When the chain ends, the answer offers what can come next:

| After | `ask` | Options (`kind`) |
| --- | --- | --- |
| ps-craft left features still in the BA line | "What next?" | craft the next feature (`next`, ps-craft), `later` |
| A blocker an earlier skill owns | "A problem from an earlier step holds FEAT-002 back. Fix it first, or carry on?" | `handback` to that skill for the item, `answer` open questions, `later` |
| finish.py: lint still blocked | the problem in one line | `handback` (ps-craft for features and tasks), `later` |

`handback` loads the named skill for that item, fixes the problem there, then runs `handoff.py
next` again. `answer` takes the open questions here or in the console. `later` stops; the files
keep the state. Publishing is never on the menu: it stays the person's own request (ps-ship).

## Hand back, do not work around

A skill that finds a problem an earlier step owns stops that item and asks; it never patches
around it. Examples: tasks contradict the feature, a criterion cannot be built as worded, a
rule has no number, or ps-craft finds the Purpose card or the split no longer fits. Ask one question with three options:

1. **Hand it back to <owner> to fix first** (recommended): ps-craft for discovery, the split, a
   feature or its tasks; ps-start for the workspace setup.
2. **Carry on with the other items** and leave this one waiting (it shows on the board).
3. **Stop here.**

Record the problem where its owner will find it (an open question with `record.py q new
--affects <item>`, or the blocker the script printed), so the next run sees it.

## Technical concerns

A technical concern (a cache, a slow query, a race, an outside service) is settled with the
owner in plain words, as ps-craft SKILL.md (Technical concerns) says: an agreed approach becomes
a DEC, a parked or abandoned one an open Q. Neither has a special stop of its own.

## Entering at any state

The board, not the conversation, says where work stands, so a run can start anywhere:

- **A skill invoked by name** (`/ps-craft FEAT-004`) checks its own prerequisites, does its
  work, then hands off by this procedure like any other station.
- **"continue", "go on", "next", "resume"** with no item: run `handoff.py next` (no `--done`)
  and start the skill it names for the whole scope. ps-start does this when it is loaded. Every
  BA station (`shape`, `spec`, `review`, `tasks`) stays runnable whatever happens on the
  tracker: a feature being built never stops the BA. When only delivered rows remain, the
  answer is `done`.
- **A named item mid-pipeline** ("resume FEAT-004"): `handoff.py next --item FEAT-004`; an
  unfinished station resumes without repeating its entry.
- **A new chat**: same as "continue". Nothing from an earlier chat is needed; a remembered yes
  never counts as an approval.
- **Another agent stopped** (out of tokens, closed) and you open a new one: the brief names the
  quiet agent, its item and its last step (`kernel.md`, People and agents). Say so, and carry its item on
  only after the person says yes; the files hold where it stopped.
- **After a stop is answered**: record the answer (records, accept, split), then run
  `handoff.py next` again and keep going.

When the session is near its context or time limit, finish the current station, run its
checkpoint, and stop with "Say continue to pick up at <next skill>". The files carry the state.

## The user stays in control

- Any user message interrupts the chain. Answer it first, then resume from the board.
- At any state offer evidence, correction, scope change or leaving a decision unresolved when
  an answer is needed. Changed source evidence invalidates the related inferred conclusion,
  not unrelated approvals; show the change and ask before using a replacement decision.
- "pause", "stop here", "only <station>" end the chain at that point (`--until`).
- "one at a time" or "step mode" for this run: pass `--flow step`; to keep it, run
  `workspace.py governance set flow step` (or `guided` for one confirm per station).
- Siblings move only when the run covers the whole scope ("continue", a bare command). A named
  item moves alone.

## What a hand-off never does

- Approve, sign off or accept a split. Those come from the user's answer to what was shown.
- Publish, write to a tracker (Jira, GitHub, GitLab) or Confluence, or enter ps-ship. A stored tracker preference is no
  request.
- Install a runtime or refresh a workspace (`workspace.py refresh --apply`) without the exact command confirmed this session.
- Skip lint, DoR or the task check, or retry past the one repair pass.
- Loop: when the same skill would run again on the same items with nothing changed, `handoff.py`
  answers `stop` with "no progress". Inspect and report instead of retrying.

## Example run

User: "spec the refunds group". The split is already accepted with three reserved features.

```text
→ ps-craft for REF:FEAT-001, REF:FEAT-002, REF:FEAT-003      (parallel, one worker each)
  2 open non-blocking questions saved (Q-004, Q-005); FEAT-002 waits on blocking Q-003
→ ps-craft for REF:FEAT-001, REF:FEAT-003                  (submitting drafts first; not approval)

| Feature  | Verdict | Hash         | Blocks |
| FEAT-001 | pass    | sha256:1a2b… |        |
| FEAT-003 | pass    | sha256:9f8e… |        |

Q1 [blocking] Which refund window applies to FEAT-002? Checked SRC-0001, SRC-0002.
   A) 14 days -> the policy source needs amendment.  B) 30 days -> refund tiers change.
   Default if unanswered: Q-003 stays open; FEAT-002 stays in spec.
Accept FEAT-001, FEAT-003 (hashes shown)? Answer yes for all listed, or name a subset.
```

User: "yes, and B". Record Q-003's answer and both hash-bound accepts. Continue the
remaining BA work:

```text
→ ps-craft for REF:FEAT-002     (applying the answer to Q-003)
→ ps-craft for REF:FEAT-002     (submit-review; not approval)
Finalize FEAT-002 (sha256:77c1…)?
```

After the last acceptance, ps-craft writes the tasks of the ready features of the current
milestone and asks the owner to confirm them. Then it reports the accepted features and
confirmed tasks: they are ready to hand over. Publication remains a separate request
with its own dry-run and confirmation (ps-ship).
