# Glossary

| Term | Meaning |
|---|---|
| Project folder | One project, one plain folder named after it (`<project>/`, from the name you choose), marked by `project.yaml` with `kit: plainstory`. Every spec path is relative to it. Script help also calls it the spec root or scope root. |
| Project key | `scope` in `project.yaml`: 2–5 capitals (`RP` for "Refund Portal"), the prefix of the project's IDs (`RP:FEAT-001`). An ID with another project's prefix names something outside this folder. |
| Idea brief | `analysis/ideas/IDEA-<slug>.md`: what Discover learned, led by its Purpose card. The owner agrees the Purpose (`discover.py agree`) before anything is split. |
| Business objective | `BO-NNN`. The outcome a feature exists for, named in the feature's `bo:`. |
| Group | What a feature belongs to: the folder `features/<group>/` and a line under `groups:` in `project.yaml`, whose order is the work order. Each group runs two rounds: every feature, then the tasks. |
| Milestone | When a feature is delivered: `milestone: m1` in its front matter; the order and goals in `milestones:` in `project.yaml`. Taken from the tracker or the person's plan when they exist, otherwise suggested and saved on the person's yes. Never a gate. |
| Tag | A free label on a feature, a word (`beta`) or `key:value` (`area:billing`), in its `tags:`. Never changes the order of work; travels to the tracker as a label. |
| Feature | `FEAT-NNN`. One file, `features/<group>/FEAT-NNN.md`: the feature, then its tasks under `## Tasks`. On the tracker: a Jira Story, a GitHub issue of type Feature, a GitLab issue. |
| Acceptance criterion | `AC-<feature number>-<n>` (`AC-001-2`). A Given/When/Then criterion inside a feature. |
| Task | `TASK-<feature number>-<n>` (`TASK-001-3`). One piece of work under `## Tasks`, traced to criteria, with one layer. |
| Layer | A task's delivery area, written as a title prefix: backend, frontend, mobile, devops, data, qa, design or docs. |
| Feature status | `draft`, `in-review`, `ready-to-publish` (shown as **accepted**), `published`, `ready-for-dev`, `in-development`, `done`, `superseded`, `withdrawn`. `in-development` and `done` follow the tasks. |
| Task status | `not-started`, `in-progress`, `blocked`, `done` on the task's `Status:` line, written by ps-ship from the tracker or from the person's word; a withdrawn task stays as a `~~TASK-001-3~~` tombstone. |
| Question | `Q-NNN`, in `questions/`. `stage: spec` is a business question, answered before review; `stage: dev` is parked for the build team and holds nothing. |
| Decision | `DEC-NNN`, in `decisions/`: what was decided, by whom, on what evidence, and which features it affects. A technical concern the owner settles becomes a DEC; one they park stays an open Q. |
| Amendment | `AMD-NNN`. A wording change an answered question implies; it blocks the review gate until applied or rejected. |
| Change request | `CR-NNN`, opened by `record.py change`; the feature keeps its FEAT ID. Not done on the tracker: an in-place CR (`changes/CR-NNN--<slug>.md`), then the feature and tasks are edited, accepted again and republished over the same items. Done on the tracker: a CR proposed first and opened only on the person's yes, one file `changes/CR-NNN.md` with delta criteria (`CR-NNN-AC-n`) and its own `## Tasks`, linked both ways (`affects:` on the CR, `changes:` on each feature) and on the tracker. One CR covers every feature the change reaches; their text follows it (at the accept, or once delivered for a done one). |
| Touched | The scripts' word for a feature done on the tracker at the last status sync (`.metadata/tracker-status.json`), `done` or `shipped` locally. Its changes go through a CR. |
| Status sync | ps-ship's `status_sync.py`, run only when the person asks: reads each published item's status and writes it onto the local tasks. Never writes the tracker. |
| Explain | ps-explain's read-only answer about one item, in six parts: the question, where it stands, what to do, what helps, what a change reaches and what is missing. |
| Status map | `tracker.status_map` in `project.yaml`: the person's answer for each tracker status the seeds do not cover, asked once. |
| Core edition | The one skill `plainstory` for chats that take an uploaded ZIP. Same rules, IDs and files as full; its project is a ZIP you attach again. |
| Full edition | The five `ps-*` skills for a coding agent, with trackers, the console, Git and every diagram type. Opens a project made with core. |
| PNG twin | `diagrams/FEAT-001.flow.png` beside `FEAT-001.flow.svg`: made when the picture is kept (or by `render_diagram.py png`, or before a publish), attached in Jira or listed for the person to upload. The Markdown keeps the SVG. |
| Material profile, map | `.metadata/material/profile.json`: what batch intake learned about the material; `analysis/material/MAP.md`: the picture Discover starts from. Never requirements. |
| Learning, filing | The two modes of batch intake: learning reads every file; filing lets confident rules file what they know and reads only the rest. |
| Source snapshot | `SRC-NNNN`, in `inputs/sources/`: an imported document converted to Markdown, scanned for secrets, never edited. |
| Citation | `SRC-0001:L12-L14#a1b2`: lines of a saved snapshot plus a hash of the quoted text, checked by `cite.py verify`. |
| Candidate | `CAND-NNN`. A claim a worker extracted from a snapshot, with a citation; unverified until `candidates.py check` passes and a person reviews it. |
| Asset | `ASSET-NNN`, in `inputs/assets/`: a mockup, screenshot, Figma link or other file the person gave. |
| Baseline, crosswalk | An existing set of capabilities under the business's own IDs, imported as a legacy register; `.metadata/generated/CROSSWALK.tsv` maps each legacy item to its key. |
| Station | Where an item sits: `shape`, `spec`, `review`, `tasks`, `deliver` (accepted with confirmed tasks: the BA line is done), `publish` (only on request), or `inactive`. |
| Condition | The state inside a station: `not-started`, `in-progress`, `blocked`, `complete` or `unknown`. |
| Round, wave | A group's round is `features`, `tasks` or `done`. Waves order parallel work: the first depends on nothing in the group, the next on the first (`depends_on` on a feature, `Depends on:` on a task). |
| Board | The generated `INDEX.md` of a folder: six header lines (path, Up, Holds, Owner, State, Next) and one row per child. Never edited. |
| Chip | A feature's illustration status: `needs illustration`, `no illustration`, `illustrated` or `check illustration`. |
| Active approval | An accept line or formal sign-off whose hash still matches the current feature. A content change makes it stale. |
| Checkpoint | The git commit, and push when a remote is set up, that ends every skill command that changed the spec. `checkpoint: push` (default), `commit` or `off`. |
| History log | `<file>.history.jsonl` beside every idea brief, feature (its tasks included) and record: one line per change (who, via which agent, what, when, hashes before and after). |
| Identity | Who a person is to the kit: `~/.plainstory/identity.json` on their own machine (username and display name, never an email), set with `identity.py set`. |
| Knowledge graph | The derived, git-ignored map under `.metadata/generated/graph/` that links every item with provenance. |
| Alias | Another name an item goes by: a legacy ID, a remote page ID, a tracker key, a former title. `graph.py show <alias>` finds the record. |
| Lead, worker | In a parallel run the lead guards the writes and saves shared state; a worker is a sub-agent that writes one item's files. |
| TRANSITION token | `TRANSITION <SCOPE>:FEAT-NNN <action> <digest>`. ps-start previews it; the agent passes permitted local transitions under the selected flow. Never approval. |
| PUBLISH token | `PUBLISH <SCOPE>:FEAT-NNN <short-hash>` (or `…:CR-NNN …`), bound to one displayed publish plan. |
