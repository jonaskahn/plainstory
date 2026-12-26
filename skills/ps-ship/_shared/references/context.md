# Shared context

Plainstory turns raw material into features, tasks, decisions and diagrams through five
skills for the BA: ps-craft does the work, with ps-start routing, ps-ship publishing, ps-view
showing the state and ps-explain answering questions about one item. Accepted features and confirmed tasks are the delivery.
Each work item is a feature, written FEAT-NNN; never create a FEATURE identifier.

## Skills and owners

| Skill | Role | Owns |
| --- | --- | --- |
| ps-start | — | Detection, routing, workspace setup, guarded transitions. |
| ps-craft | BA | Source snapshots, assets, candidate facts and conflicts; the idea brief, split and the product features' FEAT reservation; feature drafts, diagrams, RTM draft columns and the task breakdown; the only recorder of approval (the owner's accept, or a formal sign-off). |
| ps-ship | — | The only writer to the tracker (Jira, GitHub or GitLab), at the level the user chooses, and the task statuses, pulled from the tracker or stated by the person, on request. |
| ps-view | — | The local web console over the workspace data. The agent never advances an item there; the person can, through the kit's own scripts. |
| ps-explain | — | Nothing. Read-only answers about one item, from the graph, the recaps and the records. |

Knowledge, trace, lint, status, assets, visuals, data, citations and records are shared
capabilities, not stations.

Governance (light or full depth; optional or required sign-off; auto, guided or step flow) is
set in the manifest; `governance.md` is the one table of what each setting allows. Stations hand
off to each other by `handoff.md`.

## Read order

Each SKILL.md names its own "Read first" files. Finish with `finish.py` and `handoff.md`.

## Terms

Keep IDs stable. Withdrawn IDs remain tombstones; their numbers are never reused. Store
external key mappings in the ID registry. An ID with another project's prefix (`API:FEAT-001`) names something outside this folder.

| Term | Meaning |
| --- | --- |
| Station | Where an item sits: `shape`, `spec`, `review`, `tasks`, `deliver`, `publish`, or `inactive` (withdrawn or superseded). |
| Condition | The state inside a station: `not-started`, `in-progress`, `blocked`, `complete` or `unknown`. |
| Chip | A feature's illustration status: `needs illustration`, `no illustration`, `illustrated` or `check illustration`. ps-craft's illustration_check script prints it. |
| Spec root | The project folder: a plain folder named after the project the person names (`<project>/`, the name in lower case with words joined by `-`) whose `project.yaml` carries `kit: plainstory`. One folder is one project. |
| Scope | The project key, for example `REF`: the prefix of its IDs (`REF:FEAT-001`), kept in `project.yaml`. |
| Scope root | The project folder itself. Its folders are `inputs/`, `analysis/`, `features/`, `diagrams/`, `review/`, `questions/`, `decisions/`, `changes/`, each with an `INDEX.md` board, and `.metadata/`, which has no board (`ps-start/references/layouts.md`). |
| Active approval | An accept line or formal sign-off whose hash still matches the current feature. A content change makes it stale. |
| Accepted | Stored status `ready-to-publish`, always shown as accepted. The approval then reads `accepted`, `signed-off` or `needs-signoff`. |
| Lead, worker | In a parallel batch the lead is the session agent that guards the writes and saves shared state; a worker is a sub-agent that writes one item's files. |
| Lint gate | `ps_lint.py --root <project> --gate draft\|review\|publish` (in `_shared/scripts` of the skills that lint). Exit 0 clean; 10, 20 or 30 means blocking findings at that gate. |
| DoR | The definition of ready for review: `dor.md`. |
| Business objective | `BO-NNN`. The outcome a feature exists for. A BO has many features; a feature serves one or more BOs, named in its own `bo:`. |
| Visual reference | A mockup, Figma link, screenshot or diagram (asset kinds figma, mockup, image, diagram, or a drawing in `diagrams/`) that shows what to build. The feature lists it in `assets:` and UI/UX; UI tasks cite it in `Visuals:`. |
| Layer | The delivery area of a task, written as a title prefix: backend, frontend, mobile, devops, data, qa, design or docs. One layer per task. |
| TRANSITION token | `TRANSITION <SCOPE>:FEAT-NNN <action> <digest>`, printed by ps-start's transition script preview. The agent passes it for permitted local transitions under the selected flow; the user never types it. A transition is not approval (`lifecycle.md`). |
| PUBLISH token | `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`, printed by ps-ship's `publish.py plan`. |
