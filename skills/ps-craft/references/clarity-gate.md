# Clarity gate: nothing open reaches the tasks

Tasks must never carry an open business question or an unsettled
conflict (a `dev` question is the build team's, `_shared/references/stop-and-ask.md`). A coder who meets one has to guess. This gate runs twice:

1. **Before the split is accepted** (end of Discover/Shape): every blocking question on the
   idea is answered. `record.py accept-split --idea IDEA-<slug>` refuses otherwise.
2. **Before the feature is accepted** (end of Feature, before tasks are final): every business
   question on the feature is closed. Lint L-083 (open business questions) and L-014 (any
   `[NEEDS CLARIFICATION]` marker) refuse review otherwise. The accept refuses while the feature
   still has an Open questions section; lint L-018 checks it again at publish.

## Questions and small choices

| Kind | Example | Rule |
|---|---|---|
| Blocking | Pay in the app or at the counter? Who confirms an order? | The owner must answer. No default, no guess. |
| Small choice | A message text nobody gave, the order of a list | Choose the plain option and list it under `## Check before you accept` (`_shared/references/stop-and-ask.md`). |
| Non-blocking | Button text, the exact reminder hour, a default page size | May be closed as a **labelled assumption** the owner accepts: "Assumed 09:00 — owner accepted, Q-012". |

A non-blocking assumption closes with who confirmed it: `human` or `both` when the owner said
yes, `agent` when the agent decided (for example unattended). An `agent` close is allowed only
for non-blocking items and always shows as `agent`. A blocking question needs `human` or
`both`.

## A feature passes the gate when

- **One clear purpose**: one sentence naming the actor, the situation, the result and why it
  matters. If it needs "and" to describe two results, it is two features or one too big.
- **It ships alone** once its `depends_on` features are done: it can be built, tested and shown
  with nothing else. If not, merge it with its partner or reslice.
- **Zero open business questions** on it, and zero unresolved source conflicts (each has a DEC).
- **Every assumption is in sight**: a bullet under `## Check before you accept`, which the accept
  covers, or a Q record the owner closed.
- **Every acceptance criterion is testable** and traces to a source, a choice to check, an
  answered Q or a DEC.

## Conflicts

When two sources, two people, or the code and a document disagree, keep both claims in a Q
record, show both to the owner and record the choice as a DEC. Recency, seniority or
confidence alone does not settle it.

## Signs a feature is not clear yet (send it back to Discover or Shape)

- It copies a screen title ("Dashboard", "Settings page").
- Its outcome is a feature ("has filters") instead of a change for a person.
- Its criteria need numbers nobody gave.
- Two features cannot be tested without each other.
