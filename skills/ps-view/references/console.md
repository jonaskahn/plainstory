# The console

A Svelte project, packed in `assets/console.zip`, built on the user's machine with Node 24
and served by `scripts/view.py`. It reads generated metadata from `data/*.json`, which the server takes from
`.metadata/generated/data/`, and selected documents through the same server’s read-only `/doc/` route.
It makes no external network request. Its page policy allows scripts, styles, images, fonts and
fetches from its own address only.

## Actions

When the server lets the page write (`/api/session` says `edit`), each item offers what the
person may do to it, as the server lists it (`/api/options`): the feature page's **Next step**
box (the next step first as the main button, then other moves, "Go back" moves last, and
**Not yet** with each reason), the main button of a decision card, and the details drawer of a
question, decision or change request. An action opens a sheet in three steps: the form, **Check** (the
kit's script runs on a throwaway copy; the sheet shows what it would change, or the refusal in
the script's own words), then **Confirm** (the same script on the real workspace).

The form suggests only what the data holds. Answering a question offers the options ps-craft
wrote when it asked, with the suggested one marked and its reason (`record.py q new --option
… --default B --default-why …`). It never applies a suggestion for the person. It asks for the
change in each affected feature (no wording change, or the current and new wording) and folds
sign-off details away unless the project needs them. Agreeing a purpose shows the idea's
Purpose card and binds the agreement to the brief's hash as shown (`discover.py agree`); a brief
that changed since is refused. Marking a decision taken in starts on a feature that has not yet.
A step only the agent can record (accepting the split of an agreed idea) offers a ready request
to copy to the agent instead of a button. A feature in delivery or done offers only **Request a
change** (in place while not done on the tracker; once done, a change request on the person's yes). A task's status is never set here: it comes from
the tracker or from the person's word (ps-ship). Started with `--read-only`, from a static copy or in dev
mode, the page shows no action buttons.

## Layout

The top bar is the main menu: what to look at (Home, Decisions, Features), with the count of
decisions waiting on a person. The sidebar is the place: the project
with its groups in their work order (a round mark, NOW on the current one, done over total
features), and the tracker with the date its status was last pulled. Picking a group narrows
every list to it and shows as a chip that clears it. Shortcuts count what needs a person and
blocked features for the place picked. On a small screen the sidebar is a drawer and the menu a
tab bar at the bottom.

An ID of this project needs no prefix; an ID from another project keeps its prefix. Every ID
opens the details drawer.

## Screens

| Screen | Shows |
| --- | --- |
| Home | What needs you now: the first decisions to take (blocking first), with their buttons. A tally that opens the list behind each count: open questions, features and tasks waiting for your yes, change requests waiting for your yes, tasks out of date after a feature edit, features that need a tracker update (published, and the feature text changed since), blocked features, criteria without a task. The features by stage (Shape, Write, Review, Tasks, Handed over, In delivery, Done). The tracker: the project's tracker and the date its status was last pulled (`.metadata/tracker-status.json`), how many tasks are on it, and the tasks by tracker status. Agents working now, and the recent activity: who did what to which item (`activity.json`). The console only reports agents; it never locks, starts or hands over work. |
| Decisions | **Waiting on you**: everything that waits on a person, blocking first, the earliest stops of the rail leading: purposes to agree, agreed ideas whose split waits, questions to answer, features to accept, tasks to confirm, slices to accept, change requests to say yes to and their tasks to confirm, decisions a feature has not taken in. Each says how many features it holds back, since when, and what must happen first. **On file**: idea briefs, questions, decisions and change requests, with the features each affects. A row of an idea brief's Decisions table shows as a decision (`IDEA-<slug>.D1`) that reaches the idea and the features shaped from it, beside the DEC files. |
| Features | **List**: every feature as a card by group and milestone: stage track, tracker key and status, tasks done, what it waits for, criteria without a task, tasks out of date, a tracker update needed, open questions. **Trace**: one row per feature, from the requirement it serves to the feature, its tasks and their tracker items, with a filter for missing links. |
| Feature page | Its stages and tracker item (key and status at the last pull), what blocks it, then each criterion with the tasks that cover it, the tasks with their status, tracker key and tracker status, its diagrams (pictures from `view.py serve`), its change requests and its **history**: every change to its feature and tasks, newest first, filterable by file: who (the person), via which agent, what (created, the script's verb, edited outside the kit, moved, from git), when, and the content hash before and after (`activity.json` `history`). Beside it: the next step, its questions and decisions, the features it depends on (met or not) and the requirements it serves. |

Every item's details drawer and its preview carry the same **History** (a feature, task,
criterion, question, decision, change or idea brief): a task shows the lines about it (its status,
who set it) and who wrote the tasks; a record, its own file. There is no history page:
history lives on its item.

Every list (decisions, records, features) has the same toolkit: a search,
filters, toggles, a sort, chips that name what narrows the list, and pages of 12 to 96 cards.

Status is shown by a shape and a word, never by colour alone. `Ctrl/Cmd+K` (or `/`) opens a
search over pages, groups, features, records, tasks and criteria. Theme, accent and
density are kept in the browser (`plainstory-*` keys).

## Document preview

**Read** in the details drawer, or **Read the feature** on a feature page, opens the item's
Markdown file beside the page, with its own line marked: a feature's acceptance criteria as cards
or a table, an outline, its connections and details. Documents come
from the server's read-only `/doc/` route, so file contents need `view.py serve`. A small reader
draws Markdown and never produces HTML. It follows only `http`, `https` and `mailto` links.

## Live updates

The page polls the server's `/live` every two seconds while its tab is visible. The answer
holds the project's open run (the batch ps-craft is working through) and one heartbeat per item, plus a
stamp that moves when either one or the data index changes. Nothing is fetched again while the
stamp stands still.

- **Top bar:** one line for the open run: the round, its group, how many items are working, done
  and failed. It links to Features.
- **Beside a feature** (its card on Features, and its page): Working (a diamond,
  with the worker's note on hover; not checked yet), Check failed (a triangle, with the reason)
  or Just updated (a check: settled, and the data on the page already shows it). These sit
  beside the state pill and never replace it. They go when the run finishes.
- **The data** reloads without a loading screen when the index digest differs from
  the one on the page: after a run settles an item, or a script records a change. A load that comes back incomplete keeps the page as it was; the next poll
  tries again.

A plain static server (`view.py prepare` prints the command) or the dev server has no `/live`:
the page then polls `data/index.json` alone, so data still updates but no heartbeat shows.

## Adapting it

The console in `<spec root>/console/` is ordinary source. `view.py dev` runs its dev server
with hot reload against the real data. Local edits are kept: `prepare` refuses to overwrite
them without `--force`. The data contract in `console/contract/` is generated from the
Python format and replaced on every upgrade.
