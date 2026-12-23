# Manifest schema

`project.yaml` in the project folder holds every field later skills resolve. Its first line,
`kit: plainstory`, marks the folder as a Plainstory project; scripts find the project by it.

| Field | Meaning |
| --- | --- |
| `kit` | Always `plainstory`: the marker that makes the folder a Plainstory project. |
| `scope` | The project key, 2–5 uppercase letters: the prefix of every ID (`REF:FEAT-001`). |
| `name` | Display name. |
| `groups` | The work groups in work order: `- {name: refunds, goal: "money back without a call"}`. A group is the folder `features/<name>/`. Added by `record.py accept-split --group` and `workspace.py group add`; reordered with `workspace.py group order`. Free text, grows as features come. See `_shared/references/chain.md`. |
| `tracker` | `kind` (`jira`, `github`, `gitlab`) and its settings: Jira `site`, `project_key`; GitHub `repo`, `project`, `project_owner`, `issue_types`; GitLab `site`, `project`, `status`; plus `status_sync`. `TBD` until the user supplies them (`workspace.py tracker set`; `_shared/references/tracker.md`). |
| `status_map` | Under `tracker:`. The saved answers for tracker statuses the seeds do not cover: a list of `{tracker: <status>, local: not-started\|in-progress\|blocked\|done}`, matched case-insensitively. Written by `../ps-ship/scripts/status_sync.py map "In QA=in-progress"` (`_shared/references/tracker.md`). |
| `governance` | `signoff`: `optional` (default) or `required`; `depth`: `light` (default, one critic reviewer) or `full`; `flow`: `auto` (default; stations hand off on their own and stop only for a human decision or a blocker), `guided` (one plain "continue?" per station) or `step`; `parallel`: `auto` (default), `on` or `off`, and `workers`: `1`-`8` (default `5`), how a run of several items fans out (`_shared/references/parallel-writers.md`). Change with `workspace.py governance set`. See `_shared/references/governance.md`. |
| `approvers` | `role`, `name`, `account_id` entries. Needed only when `signoff: required`; only these may then record sign-off or decide. Add with `workspace.py approvers add`; blank or `TBD` values are refused. |
| `milestones` | The milestones in delivery order: `name`, `goal`, an optional `due`, and `source` (`tracker`, `plan` or `suggested`). Added with `workspace.py milestone add`; reordered with `workspace.py milestone order` (`_shared/references/chain.md`). |
| `publish` | `priority_map` and `issue_types`, read by ps-ship when it publishes. Other keys here are not read: a publish never moves an item's status, and diagrams go as PNG copies unless `--skip-png`. |
| `diagrams` | `style`: how pictures look (`field` by default); `ink`: the Ink colour. Set by ps-craft's `drawing_style.py` (ps-craft's `style.md`). |
| `checkpoint` | `push` (default), `commit` or `off`: whether a command's spec changes are committed and pushed (`_shared/references/checkpoint.md`). |
| `output` | `default`: `markdown` (default), `tracker` or `both`; `ask` stays valid but is not the default. A tracker only when configured or the user asks to push. |
| `confluence` | `spaces`: mapped page spaces. |
| `limits` | `child_depth`, `max_pages` for Confluence pulls; `batch_size` (default 50) is the items per sub-batch of a bulk import, which has no total cap. |
| `sources` | Registered import sources: `id`, `system`, `root`, `snapshot_date`, `expected_count` and an optional `legacy_id_pattern` (a regex for the project's old IDs). Add with `workspace.py source add`. |
| `evidence` | `allowed_kinds` a decision may cite: `url`, `ticket`, `document`, `meeting`; add `chat` only when the project accepts it. `url` and `chat` references must be an `https://` permalink (chat outside the current session only). |
| `ignore_folders` | Extra top-level folders the stray-folder report leaves alone. |

Create the manifest once; never overwrite it silently. An unsupplied value stays a
placeholder (`TBD`, empty list) and reads as unknown, never as an authorized default.
