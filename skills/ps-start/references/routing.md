# Routing

Resolve the named item first, then read the fresh graph board for it. Do not apply a
scope-wide priority rule. A skill requested by name keeps that request and checks its
own prerequisites. One role, plus publishing and viewing:

| Station | Skill | What runs |
| --- | --- | --- |
| shape, spec, review, tasks | ps-craft | BA: sources, split, feature, review, then tasks |
| deliver | none | the team builds from the confirmed tasks; task statuses follow the tracker on request |
| publish | ps-ship | optional: the project's tracker (Jira, GitHub, GitLab), only when asked |

| Evidence | Route |
| --- | --- |
| No workspace | Confirm the shape and setup, then the requested step (sources, or an idea brief). |
| A request to list, add or reorder groups | Stay in ps-start: `workspace.py group list|add|order` (`_shared/references/chain.md`). Moving a feature between groups is `record.py regroup`, on the owner's word. |
| A request about milestones or tags ("what is in m1", "move FEAT-004 to m2", "tag it beta") | Stay in ps-start: `workspace.py milestone list|add|order`, `workspace.py label list`, `record.py label FEAT-NNN --milestone m2 --add beta` (`_shared/references/chain.md`, Milestones and tags). |
| Material to add ("import this folder", "here are more documents", "add material") | ps-craft batch intake: `../ps-craft/scripts/intake.py preflight`, then `plan` and the batch loop (`../ps-craft/references/intake-batches.md`). Already-imported material is skipped by hash; changed files become new versions. |
| A picture asked for ("draw FEAT-004", "diagram the refunds group", "sketch the idea", "illustrate how refunds work") | ps-craft, Draw on request (`../ps-craft/references/draw-on-request.md`), with the words as the target. It runs at any station and changes no route. |
| A change to a feature ("change FEAT-004", "the refund window is now 30 days") | ps-craft: `record.py change --of FEAT-NNN` takes the path (`_shared/references/chain.md`, Changes). |
| Missing, older or stale graph | Rebuild it (`graph_cmd`); the graph is generated, so this needs no question. |
| Sources registered or imported, nothing shaped | ps-craft intake and shape (references/brownfield.md); `action` names the step. |
| "continue", "next", "go on", "resume" with no item | Follow `handoff` from `start.py` (`_shared/references/handoff.md`): under `flow: auto` run its `next_skill` for its `items`, station by station, until a human decision or a blocker. |
| No BA work is runnable | `handoff` is `done` (`_shared/references/handoff.md`, The role boundary). Offer view board, publish (only when configured), stop here. |
| Several active candidates at different stations | Under `flow: auto` the whole-scope run takes them station by station (`handoff`). Otherwise, or when `handoff` stops, show the board and the ranked top three with reasons (advice only), then ask which item. |
| Every active item in one station | Same skill for all: `start.py` answers `batch ps-<station>` for a ps-craft station. Offer the batch in parallel (default) or one pick; ps-craft runs them as one `batch.py` run, one worker per FEAT when the host can (`_shared/references/parallel-writers.md`). |
| Reserved features with no feature (a new split, or a reopened slice) | ps-craft features round for the current group. |
| One reserved accepted feature | ps-craft feature, not started. |
| Named draft, including open questions | ps-craft feature. |
| Submitted feature, stale or invalidated approval | ps-craft review; accept in plain words, or formal sign-off when `signoff: required`. |
| Accepted, tasks missing, stale or unconfirmed (`tasks` station) | ps-craft, also from a generic continue and while other features are built. It writes this feature's tasks once every feature of its group is accepted (`chain.py gate tasks --feat FEAT-NNN`; never held by a build) and confirms them (`chain.py confirm FEAT-NNN --tasks --by …`). The feature is then ready to hand over without waiting for its siblings. |
| Accepted, tasks confirmed, no publication request (`deliver` station) | Markdown delivery is complete. Offer publishing when a tracker is configured. |
| Explicit publication request, accepted feature | Tracker configured: ps-ship (asks the level, then a dry-run, then a fresh yes). Otherwise Markdown is delivered; offer `scripts/workspace.py tracker set --kind jira|github|gitlab ...`. |
| Accepted or published feature, wording change | ps-craft: `record.py change` (in place while not done on the tracker; once done, a change request proposed first and opened on the person's yes). |
| Task status requested | The board (`chain.py status`, `graph.py board`). Fresh statuses come from the tracker only when the person asks: ps-ship's status sync (`../ps-ship/references/status-sync.md`). |
| Task or feature status stated ("FEAT-004 is done") | ps-ship, Set by hand (same file). No tracker needed. |
| A question about an item that asks for no write ("explain FEAT-004", "why does BR-002 exist", "what if the window is 30 days", "what is missing before we accept it") | ps-explain (`../ps-explain/SKILL.md`), answered in its six parts. It writes nothing; a write the answer names waits for the person's word. |
| Dashboard, overview, console, a decisions inbox, the trace or missing links in a browser, metrics | ps-view. The agent never advances an item through it; the person may, from the page, through the kit's own scripts. |
| Published-text amendment | `record.py change`; stop when the CR's base hash no longer matches the feature. |
| Withdrawn or superseded item | Excluded from the active board; its trace tombstone stays. |
| Conflicting decisions or an incomplete transaction | Unknown or blocked; inspect the evidence, never guess a route. |

Questions in a draft are specification work, not implicit submission. Several eligible items
need a target selection. Stored destination preferences never authorize writes or force
publication. Ordinary completion asks no destination question. Withdrawn IDs stay tombstones.
Whether to run on (`flow`) and how approval works (`signoff`): _shared/references/governance.md;
the hand-off after each station: _shared/references/handoff.md.
