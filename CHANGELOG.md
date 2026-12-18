# Changelog

## Unreleased (0.2.1)

## 0.2.0 — Pho

- `ps-craft` review: personas (`persona:<role>`, at most two) walk every criterion as one of the
  People of the agreed idea brief, in their real usage context (device, place, how often, what
  they do today instead). `debate.py lenses` lists the People as hints; a persona the brief does
  not name is refused. Personas do not use up the three lenses, which are now enforced.
- `ps-craft` review: a rebutted blocker or major gets its reviewer's one reply, `withdrawn` or
  `holds`, in a new Reply column; `debate.py rebuttals` lists what waits for a reply, and the pack
  shows the author's and the reviewer's side of every rebuttal that holds. Older records still
  read as before.
- `ps-craft` review at `depth: light`: one critic reviewer instead of none, so no feature reaches
  the owner's accept unread; `review.py accept` refuses without it unless a skip reason is
  recorded.
- `ps-craft` accept: `review.py accept` confirms the feature's tasks in the same step when they
  were written for the accepted draft, its group is accepted and the task check passes; its
  `tasks` answer says what is left otherwise. A change in place needs one yes, not two.
- Features: only Goal and Acceptance criteria are required. Any other section is written only
  when it has real content, with no `None — reason` filler; the lints and the readiness
  checklist skip a section that is absent.
- `ps-craft` Discover: an answer the owner gives in the conversation is one row of the idea
  brief's new Decisions table (`discover.py decide`), not a Q record and a DEC file. Open
  questions are still Q records.
- `ps-view`: the console reads each row of an idea brief's Decisions table as an accepted
  decision on the idea and the features shaped from it, so the Decisions page and the feature
  mind map show them beside the DEC files.
- Governance: `depth` defaults to `light` when unset, so a feature gets one critic reviewer by
  default. Delivery, quality, lenses and personas run at `depth: full` or under
  `signoff: required`. At light depth an Unknown Value is a point to discuss, not a blocker.
- Recaps: only a feature takes a brief. Tasks, records and source snapshots are read by their
  title; `recap.py brief` refuses them, L-087 no longer checks them, and a recap drops a
  brief left on one.
- Features and idea briefs never write a section as None: a section with nothing to say is
  left out (L-078). The last closed question removes the Open questions section, the compiler
  leaves empty sections out, and L-018 and the readiness checklist want that section gone.

## 0.1.0 — Ramen

- `ps-start` finds or creates the project folder and routes to the next step; milestones are
  taken from your plan when you have one, otherwise suggested and confirmed.
- `ps-craft` turns notes, docs and tickets into features with acceptance criteria, their tasks,
  questions, decisions, change requests and diagrams; technical concerns are explained in plain
  words and settled as a decision or parked as an open question.
- `ps-ship` publishes accepted work to Jira, GitHub or GitLab after a dry run and a fresh yes,
  with PNG twins of the diagrams, and pulls task statuses back only when asked, saving each new
  status mapping in `project.yaml`.
- `ps-view` opens a local console: Home, Features with a Trace tab, each Feature and Decisions,
  with person-run actions checked by the kit's scripts.
- Changes after publish: edited in place while the tracker item is not done; a proposed change
  request, linked both ways, once it is.
- Everything is plain Markdown in one folder per project; slash-command wrappers including
  `/ps-continue`; script installers for macOS, Linux and Windows.
