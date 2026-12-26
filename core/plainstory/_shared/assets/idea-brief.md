---
id: IDEA-<slug>
type: idea
scope: <SCOPE>
title: <problem-led title>
aliases: []
status: draft
home: repo
sources: []
---

## Purpose card

<One sentence: actor, situation, result, and why it matters. The owner agrees with it.>

- Direction: <build | configure an existing system | test first | do less> — reason: <why>.
- Appetite: <light | full>; first release roughly <size the owner named, or Unknown — open question>.
- Value: <how it makes or saves money, in the owner's words; Unknown — open question blocks at full depth>.

## People

<Who has the problem, who pays or decides, who operates the other side. Cite sources.>

## Today

<What they do now (tools, workarounds) and what it costs. Existing systems go here.>

## Problem

<The worst pain, how often, and the evidence. Describe needs, not screens or technology.>

## Intent

<2–5 job stories: "When <situation>, I want to <motivation>, so I can <outcome>." Then one
line: "If this works, <who> can <result> instead of <today>." The owner confirmed them
(_shared/references/intent-check.md).>

## Assumptions map

| Assumption | Importance | Evidence | Next step |
| --- | --- | --- | --- |
| <we believe ...> | <high / low> | <strong / weak / none, with SRC or owner> | <keep / research / test / Q-NNN> |

## Research

<What the research found and changed, in a few lines, with a link to
analysis/research/IDEA-<slug>.md. Tracks agreed with the owner; any skipped, with the reason.
Drop the section when no research ran.>

## Gaps found

<From the gap review and any critics: what similar products all have that this lacks, people
not covered, how it could fail. One line each with what was done: added, out of scope with the
reason, or Q-NNN. Drop the section when none.>

## Success

<How the owner will judge it after release. Unknown numbers stay Unknown — open question.>

## Constraints

<Existing systems to live with, rules, data limits, dates, budget. Drop the section if none.>

## Options considered

| Option | Good | Costs or risks | Chosen |
|---|---|---|---|
| <option> | <benefit> | <trade-off> | <yes / no — reason> |

## Riskiest assumptions

- <We believe ...> — how we will know: <signal>. <threshold> — <owner-stated | analyst-recommended, accepted by the owner> (Q-NNN).

## Out of scope

- <Excluded capability> — reason: <why>. (As many as are real; drop the section if none.)

## Open questions

<Q records still open, blocking first. The split waits until no blocking one remains.>

## Decisions

<One row per question the owner answered in the conversation (`project.py decide`). A question
that stays open goes to Open questions as a Q record.>

| Question | Answer | Decided by | Date |
|---|---|---|---|
| <question> | <what was decided> | <human / agent / both> | <YYYY-MM-DD> |

## Proposed slices

| Slice | Actor | Outcome | Ships alone | Depends on | Milestone |
|---|---|---|---|---|---|
| <verb-first title> | <role> | <change for the actor> | <yes / no — why> | <none or slice> | <m1, m2 … — the smallest usable outcome first> |

## Mockup map

<Screens of a mockup, or sections of a pasted spec; both are evidence, not the split.>

<One line per screen: `- <screen> → <pain it removes> → <slice>` or `- <screen> → not needed —
reason`. Drop the section when there are no mockups.>
