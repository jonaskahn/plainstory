# Changelog

## Unreleased

- Rule conflicts and repeats:
  - `settled` is defined in the kernel for run items and for features.
  - Drafts are written as you go; nothing is relied on until the owner confirms it.
  - `flow: guided` asks its one confirm; the "no bare continue?" rule is for `flow: auto`.
  - A draft or in-review feature is edited directly; an answered question's amendment is
    closed with `record.py amend apply`.
  - Question limits, the role boundary and review depth each have one owner; other files point
    to it.
  - Shared references point only at files the skill ships, or name the sibling that ships
    them; `validate.py` checks it (V141).
  - Procedures drop steps their SKILL.md already states.
- Plainstory reads documents, never code:
  - `ps-craft` loses its As-is step: `analyze.py`, the analysis method and template, and
    `merge.py v1` are gone, and a feature no longer becomes version 1 from code.
  - Code roots, the code inventory, the `code:` field in `project.yaml` and
    `workspace.py init --code` are gone; `ps-start` no longer looks for code or app folders.
  - Doc discovery moves to `discover_docs.py --cwd <folder> --confirm-scan`, unchanged otherwise.

## 0.2.1 — Udon

- `ps-craft` Discover: questions adapt to the matter instead of a fixed list. A coverage scan
  marks each area Clear, Partial or Missing, and the interview works at three levels: Common
  (any idea), Regular (the kind of product) and Explorer (offered once, for creative angles).
  The question bank is now examples per level, with bad and good wording.
- `ps-craft` Discover: an intent check (2–5 job stories and a one-line outcome, with the four
  forces) and an assumptions map (importance, evidence, next step) in the idea brief. A press
  release and FAQ is offered, never required, and is not part of the Purpose agreement.
- `ps-craft` Discover: research rounds on tracks the owner agrees (alternatives, table stakes,
  user voice, constraints, feasibility), with every page saved as a source snapshot.
  `research.py new|check|checklist` writes and checks `analysis/research/IDEA-<slug>.md`, where
  each finding is labelled evidence, reading or guess. Research can also run on its own.
- `ps-craft` Discover: `debate.py --idea IDEA-<slug> --checkpoint gap|intent|synthesis|purpose`
  reviews an idea brief: a gap reviewer and, only on the owner's yes, up to three
  `critic:<viewpoint>` reviewers. A brief that changed since its review is a note, not an error.
- `discover.py check` warns when the brief has research or an assumptions map but no intent,
  or a high-importance assumption with weak evidence and no next step, and fails when it cites a
  source that is not saved. Older briefs check as before.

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
