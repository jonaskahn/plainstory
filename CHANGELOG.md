# Changelog

## Unreleased

- Two editions with the same rules and the same files:
  - **Core** is new: one small skill, `plainstory`, in a ZIP you upload to Claude, ChatGPT or Gemini.
    It reads what you bring, asks, splits, writes, reviews, lists tasks, handles changes, explains and
    draws. Your project comes back as a ZIP; attach it again to go on in another chat.
  - **Full** is the five `ps-*` skills as before. The installers, `npx skills` and the plugin give full.
    It opens a project made with core as it is, agreements included.
- Pictures: every picture you keep now comes as an SVG and a PNG, not only at publish. Drawing a
  project again in another style makes its PNGs again too. Pillow is enough to make them; nothing is
  ever installed for you, and without a program for it the SVG is kept and you are told.
- PNG copies of the styles Draft, Manifest and Sketch show the words on their lines again when
  cairosvg makes them.
- A picture that names a business rule its own feature states is no longer reported as out of date.
- Releases: a pushed version tag makes the GitHub release with `plainstory-core-<version>.zip` and
  `plainstory-full-<version>.zip`.
- For scripts of your own: the small set of diagram types is called `basic`, so
  `package.py --profile core` and `install.py --profile core` are now `--profile basic`.

## 0.4.0

- `ps-explain`, a fifth skill: ask what, why, how or what if about a feature, criterion, task, rule,
  question, decision, change request, group or tracker key ("explain FEAT-004", "why is it not
  accepted?", "what if the window is 30 days?").
  - The answer has six parts: the question, where the item stands, what to do next and the words that
    start it, what helps (goal, rules, decisions, questions, sources), what a change would reach, and
    what is missing.
  - It reads the graph, the recaps and the records the project already has, and changes nothing. A
    name that fits several items lists them and asks.
  - `ps-start` sends such questions to it. Installed alone, it works too.

## 0.3.0

- Before you update a project:
  - A dry-run made by 0.2.1 has to be made again: labels, priority and the call log are part of
    the plan the confirmation names.
  - A draft that still says `unanswered (Q-NNN)` now counts those words as open markers: more than
    three hold the draft, any holds its review.
  - Tracker keys and statuses an older version wrote and never committed go in once, after you
    looked at `git diff`: `checkpoint.py commit --skill ps-ship --subject "tracker keys" --all`.
  - A script or habit that ran `accept`, `agree` or `decide` without a name now needs `--by`.
- Status, from the tracker or from you:
  - "FEAT-002 is done", "TASK-001-1 is blocked, waiting for legal": `status_sync.py set` writes
    what you say, with or without a tracker. A task moves its feature, and a feature or change
    request moves its tasks. A status set by mistake can be taken back the same way.
  - The tracker is not told. An item that is published takes the tracker's status again at the
    next sync, and the answer names those items.
- Publishing:
  - A feature whose status changed on the tracker can be published again. Only a feature that is
    done asks for a change request.
  - Publishing the tasks alone no longer drops the feature's tracker key.
  - The keys a publish records, the picture copies and the statuses a sync writes are committed
    with the spec, so they reach git and every other reader of the project.
  - Jira items get their labels and priority. A space in a label becomes `-`, as Jira allows none.
  - Jira tasks wait until their feature has a key, so no task is made without its parent.
  - Items made through a session tool are logged before and after, like the others, so a run that
    stops half way is seen. `tracker_apply.py close` ends a call that never went out, or one that
    did but was never recorded.
- Accepting:
  - `--by` is required wherever a person confirms: accepting a split, a change, a feature, a
    Purpose or a decision. The agent names itself only when the owner told it to decide.
  - Lint asks for two criteria, the same number the accept asks for (L-006).
  - An in-place change of an accepted feature no longer sends its group back to writing, and holds
    no other feature and no later group.
- Writing:
  - An unknown in a feature is written one way, `[NEEDS CLARIFICATION: Q-NNN]`, and lint names any
    other spelling (L-014).
  - "All", "never", "at most 3" and other exact limits are no longer flagged as vague (L-009).
  - The words the style check reads live in one list, so the rules and the check agree.
- Commands: `/ps-start`, `/ps-craft`, `/ps-ship` and `/ps-view` had two owners, a skill and a
  command file, and claude.ai cut the long descriptions. The files are gone: each skill is its own
  command. `/ps-continue` stays. An update with the installer removes the old files. The marketplace
  file no longer has a `skills` key that Claude Code does not know.
- The console runs its actions when `ps-start` is not installed, and an action that is off names
  the skill to install.
- Every check runs on every supported Python: the skill-library tests, the bundle map and the
  hygiene scan of all files.
- Drawing on request: say "draw FEAT-004", "diagram the refunds group" or "sketch the idea", in
  `ps-start` or `ps-craft`, at any step. A feature, some of its criteria, a group, a milestone, an
  idea brief or the project. `draw_request.py target` says what the picture is of; it is drawn
  into `.metadata/run/draw/` and `draw_request.py save` keeps it: a draft feature shows it at
  once; anything else is kept where you say, or not at all.
  - An accepted feature takes a picture through its in-place change
    (`embed_diagram.py --change CR-NNN`), then is accepted again.
  - A picture that cites two features or more is no feature's own: it sets no chip and is never
    embedded.
  - Only `ps-craft` draws; Discover, Shape, Tasks and `ps-ship` read pictures and never draw.
- Diagrams:
  - New look, Field: white pieces on flat areas of colour. The colour names the owner and stays the
    same in every picture; stripes mean refused and nothing else. Dark theme has its own colours.
  - A finished drawing is checked: text that runs out of its box, lines through a box, labels on
    top of each other. `render_diagram.py` exits 4 and names each fault.
  - Ten styles: Field stays the default; Ticket, Manifest, Draft, Ink, Sketch, Overprint, Rail,
    Bento and Objects are new. `drawing_style.py` recommends three with reasons, shows one drawing
    in all ten, saves the choice in `project.yaml` and redraws every picture. The choice is never
    locked, and no feature text changes.
  - The PNG copy for a tracker keeps the colours of every style, and arrow heads point the right
    way in every converter.
- One change, one request, for several features:
  - `record.py change` takes `--of` more than once, or `--was "<words>" --now "<words>"`, which
    finds every feature that says the words and writes the whole Delta.
  - The owner accepts once. A feature that is not done takes the new text then and is published
    again over its own item. A done one takes it when the status sync shows the change delivered;
    it stays done, and its tracker item stays as it was.
  - One task is drafted for the whole change, no longer one per criterion. Its tracker item says
    what changes and links to every done item it changes.
  - `chain.py check --cr` says how big a change is and which other features still use the old words;
    `chain.py rebase` binds an open request to a feature that changed meanwhile.
  - The console shows a request under every feature it changes and asks for it once.
- Rules and criteria:
  - Lint warns when the same rule is worded in two ways (L-088) or repeated (L-090), and names both
    places.
  - A rule stated in a feature counts as defined; a rule list elsewhere is not needed.
  - Criteria that share their steps can be written as one table, in features, change requests and
    the console.
  - A criterion or table row that names a rule counts as its example.
- "Check before you accept" lists the small choices the agent made, first in the review. It never
  goes to the tracker.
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
  - `ps-ship` and the tracker notes run ps-start's `workspace.py`, the one that exists.
  - "Workspace upgrade" is `workspace.py refresh`, the command that exists.
  - The accept is held by open business questions only; a `dev` question is the build team's.
  - Clarification markers and questions per turn point at `stop-and-ask.md` instead of
    restating its limits.
  - Spec history is "the surrounding repository", never "the code"; the last code mentions in
    the analysis notes are gone.
  - The manifest notes list the keys the scripts read (`milestones`, `diagrams`, `checkpoint`,
    `publish.priority_map`, `publish.issue_types`), and the layout shows `console/`.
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
