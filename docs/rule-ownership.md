# Rule ownership

This ledger maps the preserved rule families and their consumers.

Canonical rules are edited in `skills/_shared/` or the owning skill, never in generated
`skills/ps-*/_shared/` copies. Bundle derivation and vendor manifests keep installations complete.
Short warnings at an action boundary are deliberate; full procedures have one owner.

| Rule family | Authoritative owner | Consumers and preservation check |
| --- | --- | --- |
| Runtime root, untrusted input, stable identity | shared kernel; untrusted-content; citation capability | Every SKILL reads kernel first (V140); runtime-root, source and citation validation stay intact |
| Authority, station flow, artifact output | shared station | Station skills (start, craft, ship) read it first; view neither ships nor reads it |
| Analysis first, stated intent, discovery offer | shared analysis | craft reads it first; start reads it when intake begins; analysis reads documents, never code; doc discovery is `discover_docs.py` |
| Sign-off modes, review depth and reviewers, current approval | shared governance | craft review/debate and ship preconditions; imported or remembered approval never counts |
| Independent review | craft debate; review scripts | Entry point and checklist point to current pack/hash; explicit recorded skip only |
| BA-only gates: what may hold a feature, an accept or tasks | shared kernel (Gates); chain | Craft gates read BA state only; builds, task statuses, `dev` questions and pending DECs never hold a feature, an accept or tasks |
| Role boundary and automatic flow | shared handoff (The role boundary) | start routing, craft and governance point to it; confirmed tasks end the BA line and are what the build team receives |
| Lifecycle and status | shared lifecycle/status-map; schema constants | Transition scripts, board and task progress; eligibility is not authorization; an incomplete transaction blocks its target only |
| Questions and unanswered decisions | shared stop-and-ask | Question limits live only here; other files write "(limits: `stop-and-ask.md`)". Craft methods supply examples, not alternate defaults; a business question holds its feature; a `dev` question is left for the build team |
| Changing a feature (in place, nested CR) | shared chain (Changes); craft change-fix | `record.py change` is the only path for content; lifecycle `return-*` serves untouched features and never edits content; a touched feature keeps its FEAT ID and takes a nested CR; one change is one CR for every feature it reaches, and it alone writes their new text; a change never sets a group's round back |
| Technical concerns | craft SKILL (Technical concerns) | Explained to the owner in plain words; settled as a DEC, or parked as an open Q |
| Tasks, field ownership and evidence | shared task-format | craft references are pointers; the task check (`chain.py check`) enforces the contract |
| Completion, bounded repair, checkpoint | shared completion/checkpoint | finish.py owns orchestration; no per-worker checkpoint or silently waived gate; a checkpoint stages only what its command wrote and fails safely (nothing committed) when a shared file's owner is unclear |
| Trace/registry/data ownership | shared RTM/data contracts; runtime owner tables | Script-enforced columns remain separate from input writers; console never writes data |
| Source-backed ACs, rules and thresholds | craft ac-writing/business-rules/nfr-defaults | Feature template and compiler coverage preserve unknowns, examples and stable IDs |
| Parallel writers | shared parallel-writers; craft parallel-spec/extraction contracts | Named substeps, exact allowed files, lead-owned records and guarded writes; the guard is progress-aware (the status sync's progress writes are not strays); a crash invalidates its target only |
| Illustrations | craft illustration-need/style and selected type schema; craft draw-on-request | Only craft draws: on the chip in the features round and review, or on the person's request at any step (routed from start). Advisory chip never becomes approval permission or a new blocking gate; a picture across features is no feature's own; an accepted feature takes a picture only through its in-place change |
| Core edition | full, for every rule both editions follow; core `SKILL.md` and `references/` for what only a chat needs (one ZIP, working by hand) | `core_edition.py` copies modules, rule files and templates and holds the few reworded lines; it fails when either side moves alone; a project made with core passes full's lint and chain |
| Diagram distribution | bundle map and roster | 10 basic, 20 full, 25 parked; package inventories tested, parked content preserved |
| Remote operations | ship publish-protocol/status-sync; shared remote capability | Explicit request, selected levels, current state, exact-plan confirmation, no deletes/forced transitions; the status sync runs only on request and never writes the tracker |
| Console | view procedure | Metadata plus selected local document previews; person-run actions (answer a question, agree a Purpose, accept a feature or CR, confirm tasks, start a change, apply a decision, move a feature), each checked by the kit's scripts; the agent never advances a stage through it |
| Pointers to shared references | each bundle | Shipped text names only references its skill ships, or names the sibling skill that does ("ps-craft's `chain.md`"); V141 |
| Authoring and verification | conventions; Makefile | Compact entry points, conditional specialist loads, format/lint then both suites in Docker |

## Reading path

Load the requested SKILL (or start for routing), then the files its "Read first" line names:
`kernel.md` always, `station.md` for station skills, `analysis.md` for craft (and start at
intake). Load specialist references at the named need, never just in case. Station skills
(start, craft, ship) finish with finish.py; ps-view finishes with a report and ps-explain with its answer. Consult completion for repair details and handoff for flow.
Craft acceptance delivers features/tasks. Ship always requires a
publication request and its own fresh confirmation. View remains outside lifecycle advancement.
