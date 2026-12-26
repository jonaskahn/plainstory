# The project and its ZIP

The same folders, IDs and file shapes as the full edition, so either edition goes on where the other
stopped.

```
refunds/
├── project.yaml                  name, key, groups in work order
├── INDEX.md                      where everything stands; made again by pack
├── analysis/ideas/IDEA-….md      the one page: purpose, people, problem, slices
├── analysis/BO-001.md            a business objective
├── features/<group>/FEAT-001.md  the feature, then its tasks
├── diagrams/                     FEAT-001.flow.svg, .png and the .json they are drawn from
├── questions/  decisions/  changes/   Q-001, DEC-001, CR-001: one file each
├── inputs/sources/               SRC-0001: what people gave, never edited; raw/ has the originals
└── .metadata/                    which IDs exist, who wrote what; leave it to the scripts
```

- An ID never changes and is never used twice.
- `status:`, `signoffs:`, `confirmed_by:`, `draft_hash:` and every `tasks_…` line are written by the
  scripts. Everything under the `---` lines is yours to edit.
- After `open`, go on where `project.py show` says. Do not redo what is agreed.
- A ZIP from the full edition may hold more: published features, reviews, a tracker's keys. Leave what
  you do not know as it is; it stays in the ZIP.

## By hand

When this chat cannot run Python, the steps and the rules stay the same; only the bookkeeping changes.
Say once: there is no automatic check, pictures come as SVG text at most, and the full edition or a chat
that runs scripts will ask for each yes again.

1. Give the person each file as a Markdown block or a download, with its path from the tree above.
2. Start `project.yaml` with these lines; the key is two to five capital letters:

   ```yaml
   kit: plainstory
   scope: REF
   name: Refunds
   groups:
     - name: refunds
   ```

3. Copy the idea page from `_shared/assets/idea-brief.md` and each feature from
   `_shared/assets/jira-feature.md`. Count IDs yourself: read the highest one in every file, add one.
4. A yes: leave `status: in-review` and write no sign-off line. Add a row to the page's Decisions table
   with the question, the answer, who and the date. A made-up hash is worse than none.
5. A question is `questions/Q-001.md`:

   ```markdown
   ---
   id: Q-001
   type: q
   scope: REF
   title: Which refund window applies
   aliases: []
   status: open
   blocking: true
   stage: spec
   affects: [FEAT-001]
   ---
   ## Question

   Which refund window applies?

   ## Options

   - A) 14 days -> the rule stays as it is
   - B) 30 days -> two criteria change
   ```

6. Check against this list before you show a feature: two criteria or more; Given, When, Then in that
   order, each with a number or a quoted text; every rule has an example or a criterion that names it;
   every exclusion has a reason; no vague word (`_shared/references/agent-style.md`, Word lists); no
   unknown left out.
7. A picture: describe it in words, or write simple SVG yourself. A PNG cannot be made by hand.
