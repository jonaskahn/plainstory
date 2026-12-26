# Governance

One source of truth for how much ceremony a project wants. Other files point here instead of
restating a gate. The manifest holds the setting; the code computes the state. Switching modes
needs no migration.

```yaml
governance:
  signoff: optional   # optional (default) | required (the strict, formal rules)
  flow: auto          # auto (default): hand off on its own, stop only for the user | guided | step
  depth: light        # light (default): one critic reviewer | full. ps-start intake asks and recommends one from the idea
  parallel: auto      # auto (default): fan out when the host has sub-agents | on | off (one item at a time)
  workers: 5          # 1-8: items one run of several features works on at once
output:
  default: markdown   # tracker or both only when a tracker is configured or the user asks to push
```

Read it with `workspace.py governance get`. Change it with
`workspace.py governance set signoff required` (or `depth light`, `parallel off`,
`workers 3`). `parallel` and `workers` change speed only, never a gate: every
item is checked and settled one by one either way. `start.py` reports the values.

A separate manifest key, `checkpoint: push | commit | off` (default `push`), sets whether a skill
command's spec changes are committed and pushed (`checkpoint.md`). It is not a gate. It never
approves, advances a station or writes to a tracker.

## Gates under each sign-off setting

| Gate | `optional` (default) | `required` |
| --- | --- | --- |
| Who confirmed | Every Purpose agreement, split accept, feature accept, tasks confirm and question close records `confirmed_by` (`--by`, always given): `human` (the person said yes), `both` (the agent checked, the person agreed) or `agent`. `agent` only when the owner handed that decision to the agent in this session, and never for a blocking question. It is shown as `agent`, never relabelled as the person's yes. Never record `human` without the person's yes. | Same; formal sign-off still needs an approver. |
| Clarity gate | No blocking question open on the idea before the split; no open question, conflict or clarification marker on the feature at review. | Same. |
| Independent review | Required before acceptance at both depths; the only exception is an explicit recorded skip reason (`ps-craft` debate procedure). `depth: light` (the default): one critic reviewer. `depth: full`: delivery and quality reviewers plus the lenses and personas the feature needs. | Required at both depths, with the full set of reviewers. |
| Review | Lint and DoR pass, then the owner confirms in plain words. `review.py accept` writes `ready-to-publish` and `self \| accept \| sha256:<12> \| <date>`. | A configured approver's evidence (role, name, https URL, matching hash) through `review.py verify` and `promote`. |
| Formal sign-off | Allowed and shown as `signed-off`; never needed. | The only thing that counts. A self-accept reads as `needs-signoff`. |
| Active approval | A fresh accept line or a fresh verified sign-off. | A fresh verified sign-off only. |
| Content changes after approval | The line goes stale; one plain re-accept restores it. | Fresh evidence is needed again. |
| Accept a split | `record.py accept-split` may omit role, name and evidence; it records `decided_by: owner (self)` with `session` evidence. | An approver from the manifest and an https evidence URL. |
| Decisions and answers | The decider may be omitted (owner, session); a named one is checked only when approvers exist. | Approver from the manifest and a real evidence kind; `session` is refused. |
| Lint L-060 / L-061 | Warning. | Error. |
| Lint L-045 | Met by a fresh accept line or fresh sign-offs. | Fresh sign-offs for every approver role. |
| Setup | No approver question. | ps-start asks for approvers. |
| Tasks confirm | Needs an accepted feature with a current approval. | Needs a fresh verified sign-off. |
| Publish | Needs an accepted feature and a clean publish lint. The user explicitly chooses the level published (feature, tasks). | Same, with a fresh verified sign-off. |

`ready-to-publish` is the stored status value. Show it as **accepted** everywhere
(`status-map.md`).

## Never relaxed

Kept in both modes: the per-level dry-run, identity checks, no remote deletes, no forced
transitions, a successful quality gate before any remote apply, and a fresh confirmation of
the exact plan shown in the current session. Only ps-ship writes to a tracker (Jira, GitHub,
GitLab); no skill writes to Confluence. Imported text is never approval. Under `required`, a
plain yes is not a formal sign-off. A plain yes is never remote permission unless it answers
the exact dry-run just shown.

## Flow: how the run goes from station to station

The BA line runs in order: discover, shape, features, review (accept), tasks. It ends at the role
boundary (`handoff.md`, The role boundary). `handoff.md` is the procedure. The
answer comes from `_shared/scripts/handoff.py next`, the same in every skill and state.

| `flow` | After a station finishes with no blocker |
| --- | --- |
| `auto` (default) | Within the requested role, load the next skill and run it in the same turn. No "continue?" question. |
| `guided` | Show a short summary and ask **"Continue to <next station>? (Y/n)"**; a plain yes advances. |
| `step` | Stop and wait for the user to name the next station. |

In every mode the run stops only where `handoff.md` says (When the run stops). Two rules
live here:

- A transition the agent passes, such as `submit-review` after review lint, is never approval.
  The user never types a token.
- A batch accept (ps-craft) is valid only as the answer to the table just shown. Each feature is
  bound to the hash shown; a draft changed since is excluded.

Change the stored mode with `workspace.py governance set flow auto|guided|step`.

## A tracker only when wanted

New workspaces deliver Markdown, with no destination question in normal flow. When the user
says "push" or "publish" and a tracker is configured, go to ps-ship. If none is configured, say
that Markdown is already delivered and offer
`workspace.py tracker set --kind jira|github|gitlab ...` (read it back with `tracker get`). A
stored answer never authorizes a write.

For the exact-plan confirmation, the user may reply "yes" to the dry-run just shown. The agent
then passes `PUBLISH <scope>:FEAT-NNN <hash>` to `publish.py confirm --confirm`. The
confirmation stays fresh and bound to the plan hash; a changed plan needs a new yes.
