# Field ownership

Convert only fields this skill owns; preserve everything else byte for byte.

## Owned Jira fields

| Field | Source |
| --- | --- |
| `description` | Draft body, converted by `adf.md_to_adf`; an embedded diagram becomes the line `Diagram: <alt> (see attached FEAT-NNN.<type>.png)`. |
| attachments | The PNG twin of each embedded diagram, added only (never deleted or replaced); a file with the same name and size is not sent again. |
| `summary` | Draft front matter `title` (at most 100 characters). |
| `labels` | Merged, never replaced: existing labels plus `plainstory`, `feat:<id>`, `proj:<scope>`, `group:<name>`, `milestone:<name>` and one label per feature tag (`tag:<word>` for a plain tag, a `key:value` tag such as `area:billing` as itself). |
| `parent` | Tasks only: the feature's Tracker key from the registry, planned by `levels_plan`. A feature has no parent. |
| `issuetype` | Derived from the level (`Story`, `Sub-task`), overridable in `publish.issue_types`. |
| `priority` | Derived from feature `priority` (`must` High, `should` Medium, `could` Low), overridable in `publish.priority_map`. |

`summary`, `issuetype` and `priority` are derived at publish and are not stored feature keys. Foreign fields, labels and links stay
untouched. Do not store `jira_summary`, `jira_parent`, `jira_issuetype` or `jira_priority` on the feature.

## Local index writes

After every remote write succeeds, update exactly:

- registry columns `Tracker key`, `Last published draft hash` and `State` (`published`) for each published item;
- RTM column `Tracker [ps-ship]` for the feature.

`tracker_apply.py record` (or `apply`) writes both and logs the write, so Finish commits the
registry: the keys are in the history, not only on this computer. Nothing else changes: the feature's `status`
and the RTM `Drift` column stay as they are. A change request's tasks get registry rows
of their own; the feature's RTM row keeps the done item's key.

A status sync (`status_sync.py sync`, on the person's request) writes only local files: each
task's `Status:` (and `Status by:`, `Blocked because:`) line, the feature or change request
status that rolls up from them, and `.metadata/tracker-status.json`.

Column ownership is enforced in `_shared/scripts/kitlib/rtm.py` (rules:
`_shared/references/rtm-contract.md`). ps-ship may not set the BO, BR/NFR or Feature
draft columns; those belong to ps-craft.
