# Independent review (debate)

Goal: the owner finalizes with understanding, after the draft survived people who did not
write it. Reviewers find problems; the author defends or fixes; disputes reach the owner.

## Independence
- Best: one subagent per reviewer (Claude Code Task/agents, or any host that starts a fresh
  context), each given only `review/FEAT-NNN.brief.md`. Record `independence: subagent`.
- No subagents (chat): run each role as its own pass, re-reading only the brief's files and
  ignoring your authoring reasoning. Record `independence: same-session`; the pack shows it.

## Roles
At `depth: full`, or under `signoff: required`, two roles review every feature:

| Role | Asks |
| --- | --- |
| delivery | Where would the team have to guess to deliver it (data, states, errors, limits, today's system)? |
| quality | Can anyone tell from the text alone what passes and what fails for each AC, edge cases included? |

At `depth: light` (the default) with sign-off optional, one `critic` reviews instead: a lighter
review, never none. `debate.py` reads the depth and briefs the critic on its own; lenses and personas are
still allowed when the feature plainly needs them. The record keeps who the core reviewers
were (`core:`), so a later change of depth does not change how an old record reads.

## Lenses: reviewers picked for this feature
A lens is one more reviewer with a viewpoint this feature needs. Lenses come from what the
idea and the feature are about. No kind of project has a fixed list: a hobby tool that stores
passwords gets `security`; a billing product's "rename a label" feature gets none.

1. Read the idea and the feature. Pick the lenses this feature needs. No trigger list decides.
2. `scripts/debate.py lenses --feat FEAT-NNN` is a hint only. It prints up to three lenses the
   words suggest, each with its lines. Drop one that does not matter here. Add one the words
   missed: `critic` for a feature built from mixed or thin sources, text in another language,
   or `domain:<field>` (`domain:clinical`, `domain:logistics`). At most three.
   Say each choice and its reason in one line; the owner may change it.
3. `scripts/debate.py brief --feat FEAT-NNN --lens <name> ...` and `start` with the same
   `--lens` flags. Each lens is one more independent reviewer, briefed like the roles.
   Findings carry the lens name in the Role column. More than three lenses is refused.

The table gives examples, not a list: write the lens this matter needs.

| Lens | Asks |
| --- | --- |
| critic | Is anything ambiguous, contradictory, unsupported by sources, or out of scope? |
| security | Who may do each action, and what stops everyone else? |
| privacy | What personal data, seen by whom, kept how long, removed how? |
| money | Is every amount, rounding, tax and limit right, and never applied twice? |
| compliance | Which rule or contract applies, and where is the proof kept? |
| data | What happens to existing records, duplicates and a half-finished run? |
| experience | What does a first-time user see at each step, and how do they recover? |
| operations | How is it turned on, watched, rolled back and repaired? |
| performance | Is every speed or size claim measurable, with a load and a method? |
| integration | What is sent and received, and what if the other side is slow or down? |
| `domain:<field>` | Does the feature match how that field really works? |

No need means no lens: the core reviewers are the review.

## Personas: the people who will use it
A persona is a reviewer who walks every AC as one of the People named in the agreed idea
brief, in their real usage context: the device and place, how often, under what pressure, and
what they do today instead (the brief's Today). The roles and lenses read the text; a persona
asks whether the feature fits a real day. "Gloves on at shift handover" finds a missing
tap-only path no reader of the text would.

1. `debate.py lenses` lists the brief's People, one entry per line that names someone, with a
   suggested name (`persona:ward-nurse`) and the line it came from.
2. Pick the one or two whose day this feature changes most, and say why in one line: the
   person who does the main step, and the one who pays when it goes wrong. A feature nobody
   touches by hand (a nightly export) may need none.
3. Pass each as `--lens persona:<role>` to `brief` and `start`. The role must match someone in
   People (every word of it starts a word on that line); a persona the brief does not name
   is refused, so no reviewer is invented. The brief adds the idea brief to the files to read.

At most two personas. They do not use up the three lenses: a lens asks about a viewpoint
(money, privacy), a persona about a person. Findings carry `persona:<role>` in the Role column.

A finding that needs a technical decision rather than a feature edit (a cache, a timeout, a
migration path, a load the design cannot carry) is not fixed in the feature: explain it to the
owner in plain words with the approach you suggest, then record their choice as a DEC, or as an
open Q when they park it (ps-craft SKILL.md, Technical concerns).

For a nested CR, all roles also read the feature and any as-is analysis: regression
guards, delta correctness, migration of existing data.

## Severity
blocker: build or test would go wrong or stall · major: likely rework or a wrong edge case ·
minor: clarity only. At most 8 findings per role, most severe first, each with evidence.

## Author responses
| Response | Resolution must hold |
| --- | --- |
| accepted | the fix made in the draft (one line) |
| rebutted | evidence: AC/BR/NFR ID, SRC or CODE cite, or quoted line |
| open | Q-NNN (saved with record.py) or `owner` |

## Reviewer reply: a short debate, only where it matters
Review stays the default: findings, answers, the pack. A debate opens only on a rebutted
blocker or major, and it is one exchange. `debate.py rebuttals --feat FEAT-NNN` lists, per
reviewer, the rebuttals waiting for a reply. Give each reviewer only its own rows, in the same
independence as its first pass (the same subagent, or a fresh one with the brief and those
rows; in chat, a separate pass). It writes one line in the Reply column:

| Reply | Means |
| --- | --- |
| `withdrawn — <why>` | the author's evidence settles it; nothing goes to the owner |
| `holds — <why, with evidence>` | it still stands; the owner gets both sides in the pack |

No new findings in a reply and no second reply. A rebutted minor needs none. `check` fails
while a rebutted blocker or major has no reply, or a reply that holds has no evidence. Records
started before the Reply column existed still read: their rebuttals go to the owner as before.

## Round
One round, in this order:
1. Reviewers raise findings.
2. The author answers each one. Fixes edit the draft.
3. Each reviewer replies once to its rebutted blockers and majors (`debate.py rebuttals`).
4. Run `debate.py seal`.

No second reviewer pass. Every rebuttal that holds goes to the owner in the pack, with the
author's evidence and the reviewer's reply side by side; the owner decides.

## Finalizable
`debate.py check` passes when every row is valid, every rebutted blocker or major has its
reviewer's reply, accepted fixes are sealed to the current hash, the draft did not change after
review, and no blocker is open. Held majors and open items do
not fail the check: the owner sees them and decides. Questions of open items still close before
accept.

## Reviewing an idea brief
The same tool reviews an idea brief during Discover: `--idea IDEA-<slug> --checkpoint
gap|intent|synthesis|purpose` in place of `--feat`. The core reviewer is `gap`; extra
reviewers are `critic:<viewpoint>`, at most three. Files go to `review/IDEA-<slug>/`, one set
per checkpoint. `pack` is for features only. When and why to run it: `critics.md`.
