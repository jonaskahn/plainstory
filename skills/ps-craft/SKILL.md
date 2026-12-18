---
name: ps-craft
description: "Turns raw material (notes, docs, tickets, mockups, existing behaviour) into features with acceptance criteria and their tasks, plus questions, decisions, change requests and diagrams. Works through conversation: discover the need, split it into groups and milestones, write each feature, review it for the owner's accept, then write and confirm its tasks. Explains technical concerns in plain words with a suggested approach and records the owner's choice. Use when importing material, analysing existing behaviour, shaping an idea, writing, reviewing or changing a feature (FEAT-001), splitting tasks, or drawing a diagram. Runs through confirmed tasks unless a step is named. Do NOT use for publishing to Jira, GitHub or GitLab or syncing status (use ps-ship), opening the console (use ps-view), or writing code."
---

# ps-craft

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

The BA role. Phases: intake → as-is → **discover** → shape → features → review → tasks.
Most effort goes into Discover: understand the problem, offer perspectives, push back, and
settle every open question before anything is split. Quality first: nothing is split with a
blocking question open, nothing is accepted with an open question, no feature gets tasks
before it is accepted. The role ends when the tasks of the features to build are confirmed:
the team builds from them, and task statuses come back from the tracker only when the person
asks (ps-ship status sync).

Depth (`../ps-start/scripts/workspace.py governance get`): `light` (the default; sign-off optional) =
discover, clear features, one critic reviewer, the owner's accept; `full`, or any depth with
`signoff: required`, = the full independent review (a delivery and a quality reviewer, plus the
lenses and personas each feature calls for). At either depth a review is skipped only with a
recorded reason.

Work model (`_shared/references/chain.md`): feature → tasks. Write features one
**group** at a time (the folder `features/<group>/`). Deliver them by **milestone** (when it ships:
`m1`, the smallest usable outcome, first). Free **tags** label anything else. Order inside a
round comes from `depends_on` (features) and `Depends on:` (tasks), never from who finished
first. `_shared/scripts/chain.py status` shows every group, round and feature.
**The BA line never waits for the build** (`_shared/references/kernel.md`, Gates).

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`, `_shared/references/analysis.md`. Artifacts follow `_shared/references/agent-style.md`.
Every other file only when a step or a table below names it.

## Writes

`inputs/sources/` snapshots and raw copies, `inputs/assets/`, the material profile
(`.metadata/material/`) and its map (`analysis/material/MAP.md`) through `scripts/intake.py`,
`analysis/` (ideas, as-is), `features/<group>/FEAT-NNN.md`
(the feature and its `## Tasks`), `diagrams/`, `review/FEAT-NNN/`, feature front matter labels (milestone, tags),
`questions/`, `decisions/`, `changes/` and reservations only via `_shared/scripts/record.py` (`--dry-run` first), registry
rows and RTM columns via scripts. Never an `INDEX.md`: `finish.py` generates every board.

## Steps

Recap before you open a file (kernel.md, Data): `_shared/scripts/recap.py feature FEAT-NNN` (or `task TASK-NNN-N`, `group <name>`); details in `_shared/references/capabilities/knowledge.md`. After you write or change a feature, write its brief in your own words: `_shared/scripts/recap.py brief <file> --text "…"`. Tasks, records and snapshots take none.

Status first and last (kernel.md): the first command on each item is `_shared/scripts/agents.py working <ITEM>... --skill ps-craft --doing "<a few words>"`; the last is Finish, with `--item` for each item.

0. **Existing project.** Before a new feature, changed scope or new source, follow
   `references/repository-context.md`: offer scan / selected material / describe; ask before
   the first scan; reconcile with current items before reserving IDs. When a phase needs
   code, run `scripts/analyze.py roots`; list detected unregistered roots, ask once, then
   `roots --add <path> ...`. No code anywhere is fine.
1. **Intake** (idea text, files, tracker issues, email). Before Discover, import everything the
   user gave or pointed to. When ps-start did not ask, ask once "What material do you have
   for this?" (several picks, "nothing yet" is fine).
   - **More than a few files, or material arriving later: batch intake**
     (`references/intake-batches.md`). `scripts/intake.py preflight <paths>` (whole corpus,
     nothing read), `plan <paths> [--budget N]` (token budget per batch, default 40000), then
     per batch `import`, `template`, read every listed file, `record`. Each batch teaches the
     material profile (categories, tags, topics, glossary, named things, source trust,
     conflict hints, gaps) and rebuilds the rich map (`analysis/material/MAP.md`). **Stop when
     `record` proposes a new category or a merge: the owner decides** (`intake.py category
     confirm|rename|merge|reject`). Repeat until `intake.py next` names no batch, then show
     the map.
   - **A few files:** `scripts/to_md.py <file> --out <project>/inputs/sources/`, and
     `_shared/scripts/store.py` for images.
   - **Every snapshot is scanned** (`scripts/secrets_scan.py`; exit 1 → redact a copy with
     `--redact --out`, ingest it with `--redacted-from <sha256>`).
   - **The map is a picture, never requirements.** Capture cited claims in the same read
     (`claims` in the batch JSON); `record` files them as raw candidates. Run
     `scripts/candidates.py assign` only for snapshots no batch covered. A conflict becomes a Q record
     quoting both sources (`record.py q new --raised-from SRC-…`), never a winner. Changed
     logic in an accepted feature → `scripts/impact.py` saves a proposed impact; the change
     itself goes through Changes, below.
2. **As-is** (code exists, or the request changes, fixes or completes existing behaviour).
   No `inventory.md`, or the user wants an overview → `scripts/analyze.py inventory`; show the
   top candidates and let the user pick. Then `scripts/analyze.py area <keywords>`, read only the
   listed files (docs first, then code and tests, `references/method.md`), and
   `scripts/analyze.py new <FEAT-NNN|slug>`. One Criteria row per observable behaviour; cite
   code with `scripts/analyze.py cite <root>/<path> --lines A-B`. Code-only behaviour:
   Intended = `observed`. Sources disagree → `divergent` plus a Q. Show every row; `confirm
   <target> --confirmed-by-owner` only after the owner confirmed what was shown.
3. **Discover** (`references/discover.md`). Start the brief from `assets/idea-brief.md` at once.
   Run the Discover loop: interview at the level the matter needs (`references/coverage.md`:
   Common, Regular, Explorer), open questions first, then one or two per turn with options and
   a recommended answer; intent check and assumptions map; research where evidence is missing
   (or on its own); gap review; critics only on the owner's yes. Cover **the whole
   scope wanted now**. Mockups and spec sections are a hypothesis: map each to the
   pain it removes; they never set the split. Offer 2–3 directions (build / configure / test
   first / do less); push back once where you see a risk. An answered question becomes a
   row of the brief's Decisions table (`discover.py decide IDEA-<slug> --question … --answer …
   --by <who>`; create the brief file first), with no Q or DEC file. A question left open is a
   Q record (`record.py q new --affects IDEA-<slug>` with `--option`, `--default`,
   `--default-why`); its answer goes through `record.py q answer`. Never invent a number, user
   group or non-goal: unknown stays `Unknown — open question` (the real Q ID only after
   `record.py q new` returns it). Run `scripts/discover.py check` until no errors; talk
   through each `discuss` point.
   **Stop: the owner agrees the brief, led by its Purpose card** (`discover.py show
   IDEA-<slug>`, then `discover.py agree IDEA-<slug> --hash <shown> --by <who>`; also from the
   console's "Agree the purpose").
4. **Shape: plan everything, cut milestones.** Split the whole scope into the fewest slices that
   each ship alone, one thin end-to-end slice first (`references/invest.md`). Then milestones:
   **first ask whether they already exist** (on the tracker or in the person's plan). Yes: use
   theirs, by their names. No: suggest a set (`m1` is the smallest outcome a person can use;
   each next one adds to it) and save it only after the person confirms. Write each
   milestone's goal in one line. Name the group the slices are worked under (an existing
   one from `../ps-start/scripts/workspace.py group list`, or a new name with a one-line goal).
   No FEAT IDs yet. Fill the brief's Proposed slices table, Milestone column included. The
   console then shows the idea as waiting. **Stop: the owner accepts the split and the
   milestones.** On yes: `record.py accept-split --idea IDEA-<slug> --group '<name>' --goal
   '<one line>' --item '<Title|aliases>' --dry-run`, then run (it needs a fresh Purpose
   agreement; `--bo` only when evidence names one; decider flags only under `signoff:
   required`). Then `../ps-start/scripts/workspace.py milestone add <m> --goal '<outcome>'
   --from tracker|plan|suggested` per milestone, in order. Several projects: each slice belongs to
   one project; run `accept-split` in each project folder (`--cwd <folder>`) under the same group
   name; another project's feature in `depends_on` keeps its prefix
   (`_shared/references/projects.md`). A feature in the wrong group: `record.py regroup FEAT-NNN
   --group '<name>'`; in the wrong milestone: `record.py label FEAT-NNN --milestone <m>`.
5. **Features round (parallel).** `_shared/scripts/chain.py gate features` (exit 1 while an
   earlier group's features are not all accepted). Write every feature of the group in one
   `_shared/scripts/batch.py` run, one worker per feature, `workers` at a time. Each starts
   once what it `depends_on` is settled (`references/parallel-spec.md`). Write one feature
   alone directly.
   - **Start.** From `assets/jira-feature.md`: `scripts/new_feature.py --scope-root <project>
     --scope <S> --reserved FEAT-NNN --milestone <m from the slices table> [--tag <tag>]…`.
     Resume a draft by editing it, never by reallocating.
   - **Catalogue feature: compiled, not transcribed.** `scripts/compile_feature.py split`,
     `record.py accept-split --proposal`, then `compile_feature.py compile`; never add a
     criterion, rule or NFR without a row in `FEAT-NNN.coverage.json`.
   - **Content.** Goal and Acceptance criteria always; any other section only when it has real
     content, in canonical order. Open with the
     one-sentence purpose. Derive each Given, When and Then from the agreed Purpose and your
     analysis. Every fact in it cites a source (`cite.py stamp`), an answered Q or a DEC. A
     source's proposed solution or NFR is not a requirement until the owner confirms it. A
     rule has one worked example or a Q.
   - **Visuals and links.** `graph.py neighbors FEAT-NNN --dir in --rel supports`; list each
     ASSET in `assets:` and in UI/UX Visuals with the AC it shows. Link dependency lines with
     `_shared/scripts/ps_links.py fix`. Run `scripts/illustration_check.py FEAT-NNN`.
   - **Unknowns** → Q records, back to the owner now; `[NEEDS CLARIFICATION: Q-NNN]` only
     while drafting.
   - **Seal.** `scripts/spec_hash.py --scope-root <project> --stamp FEAT-NNN`.
   - **Clarity gate** (`references/clarity-gate.md`): one clear purpose, ships alone, zero
     open questions or unresolved conflicts, every assumption labelled and owner-accepted.
     Not clear → ask now, or back to Discover.
6. **Review.** No feature named → every row of `graph.py board --station review --format
   json`. Machine gates first: `_shared/scripts/ps_lint.py --gate review` and DoR; a failing
   gate sends the item back to step 5. Then the independent review (`references/debate.md`);
   `debate.py` reads the depth and briefs the core reviewers: delivery and quality at `depth:
   full` or `signoff: required`, one critic at `depth: light`. Pick up to three lenses and up to
   two personas (`persona:<role>`, someone from the idea brief's People, walking the criteria in
   their real usage context), and say why in a line each (`scripts/debate.py lenses` is a hint
   and lists the People); at light depth add them only when the feature plainly needs them.
   `debate.py brief` and `start --lens <name>`…; run each reviewer as a separate subagent given
   only the brief; answer each row as the author (`accepted` → fix, `rebutted` → evidence,
   `open` → Q); give each reviewer its rebutted blockers and majors once (`debate.py
   rebuttals`) to reply `withdrawn` or `holds`; then `seal` and `check`. Show `scripts/debate.py pack`, then ask
   once for the batch: "Finalize FEAT-001 (hash …)? — yes / send back with notes / answer
   Q-…". On the yes: `scripts/review.py accept --draft <file> --scope-id <S> --manifest <m>
   --hash <hash shown> --by human|agent|both` (it refuses without a passing debate, at light
   depth too, unless `--skip-debate "<reason>"`). Its `tasks` answer: tasks written for this
   hash are confirmed in the same accept once the group is accepted and `chain.py check`
   passes; otherwise it says what is left. `signoff: required`: `verify`, then `promote`. A
   changed draft after the accept opens a fresh round; the old hash never carries over.
7. **Tasks.** Gate: `_shared/scripts/chain.py gate tasks --feat FEAT-NNN`. Current milestone
   first. Write all ready features in one `batch.py --round tasks` run. Format:
   `references/task-format.md` (lean: Traces to, Depends on, one-line Do; no file names; the
   feature's `draft_hash` as `tasks_hash`). Output: the `## Tasks` section at the end of
   `features/<group>/FEAT-NNN.md`.
   Check: `_shared/scripts/chain.py check FEAT-NNN` (every criterion covered, no file names);
   fix its findings once. Show the tasks. Confirm: `_shared/scripts/chain.py confirm FEAT-NNN --tasks --by
   human|agent|both`. Confirmed tasks are the delivery. Its siblings
   need not be ready.

**Everything stays connected** (`_shared/references/chain.md`). Run `chain.py status` whenever
a decision is made or anything is edited. Every layer keeps the hash of the one above: an
edited feature makes its tasks stale. A DEC applies to
the features it affects and everything below; update each layer top down and confirm it
again until `chain.py status` shows nothing stale or pending.

## Changes

`record.py change --of FEAT-NNN --title "<the change>" --why "<why>"` reads the state and
picks the path. Rule: `_shared/references/chain.md`, Changes. How: `references/change-fix.md`.

First `record.py route --of FEAT-NNN`: it reads the status on the tracker as of the last
sync; offer to pull it fresh (ps-ship status sync) before you edit.

- `draft`, `in-review`: refused with "edit it directly"; edit the feature.
- Accepted or in development, **not done on the tracker**: in place, top down (the feature,
  then its tasks); the owner accepts again, which confirms the updated tasks too; the next
  publish updates the same items.
- **Done on the tracker**, shipped, or an as-is version 1: never edited. Propose a change
  request and open it (`changes/CR-NNN.md`, linked both ways) only on the person's yes.

Content never changes through `return-spec`/`return-review`.

Labels are not changes: `record.py label FEAT-NNN --milestone <m> --add <tag>` in any state.

## Technical concerns

When a technical concern comes up (a cache, a slow query, a race, a migration, a timeout, a
dependency, an outside service), the BA may not be technical. Explain it in the simplest words:
what could go wrong, for whom, and when. Then give the approach you suggest and why, in a
sentence or two, and let the person confirm it. If they go on with it, record it as a DEC
(`_shared/scripts/record.py dec new`) that names the features it affects. If they give it up or
want to park it, record it as an open Q (`record.py q new`, `--stage dev` when only the
build team can settle it). Never keep a technical concern only in the chat.

## Stop when

The Purpose card, the split and its milestones, the finalize, the tasks confirm, a blocking
question, a technical concern's outcome, a scope-changing choice, ambiguous scope, registration of code roots, sensitive
retention, leakage that needs the owner's wording, a change request whose base hash is stale.

## Finish

Run `_shared/scripts/finish.py --skill ps-craft --subject "<what changed>" --item FEAT-NNN... --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`).
On `done`: report accepted features and confirmed tasks, by milestone. Ask `handoff.ask` with its
`menu` (craft the next feature, publish with ps-ship, or later). Hand back a problem an earlier step owns (the Purpose card, the split); never work
around it (`handoff.md`, "Hand back").

## Load only when

| Need | File |
| --- | --- |
| Discover: conversation, perspectives, mockups | references/discover.md; references/question-bank.md; scripts/discover.py --help |
| Discover levels | references/coverage.md |
| Intent, assumptions map | references/intent-check.md |
| Research rounds | references/research-tracks.md; scripts/research.py --help |
| Idea brief critics | references/critics.md; scripts/debate.py --help |
| Clear before tasks: blocking vs non-blocking, assumptions, conflicts | references/clarity-gate.md |
| Slicing; optional INVEST table check | references/invest.md; scripts/invest.py check |
| Groups, milestones, tags, rounds, waves, boards | _shared/references/chain.md |
| Any change to a feature; version 1, CR | references/change-fix.md; scripts/merge.py --help; scripts/cr.py --help |
| Advisory technology-word scan | scripts/leakage.py; references/leakage-words.md |
| Legacy register | scripts/baseline.py --help |
| Batch intake: budget, learning order, understanding JSON, categories, learning and filing | references/intake-batches.md; scripts/intake.py --help |
| Importing: converter routes, limits, exit codes; a wiki tree (`wiki_pull.py`, then `bulk_import.py` on its list) | references/router.md; scripts/wiki_pull.py --help; scripts/bulk_import.py --help |
| Candidates, conflicts, multiple snapshots | references/extraction-checklist.md; references/parallel-work.md; references/candidate-contract.md; scripts/candidates.py --help |
| More than one group or feature; what can run in parallel | references/parallel-spec.md; _shared/references/parallel-writers.md |
| Several projects; a feature that needs another project's feature | _shared/references/projects.md |
| Secrets or personal data | references/pii-policy.md |
| Mockups, links, images in a batch | _shared/references/capabilities/assets.md |
| Remote read tools | _shared/references/capabilities/remote.md |
| Citations: stamp, quote, verify, rebase | _shared/references/capabilities/citations.md |
| Lint gates, exit codes, findings | _shared/references/capabilities/quality.md |
| When a diagram is drawn at each step; SVG and PNG twin | _shared/references/capabilities/visuals.md |
| How to read code for behaviour, statuses, confidence | references/method.md |
| Existing repository docs, new features and reconciliation | references/repository-context.md |
| Writing ACs, rules, NFR thresholds | references/ac-writing.md; references/ears.md; references/business-rules.md; references/nfr-defaults.md |
| Drawing (chip says needs or check) | references/illustration-need.md; references/type-picker.md; the chosen references/type-<kind>.md |
| Source provenance, original bytes | scripts/provenance.py --help |
| Diagram render and embed; PNG twins for the tracker (`render_diagram.py png`, exit 3 = ask) | scripts/render_diagram.py --help; scripts/embed_diagram.py --help; references/illustration-need.md (Embedding) |
| Debate roles, lenses and personas picked per feature, the reviewer's reply, rounds, severity, independence | references/debate.md |
| Formal sign-off evidence | references/approval-evidence.md |
| Gate table by sign-off mode | _shared/references/governance.md |
| A step above is unclear or a script errors | the phase's file: discover/shape references/procedure.md; intake references/ingest-procedure.md; as-is references/analyze-procedure.md; features and tasks references/feature-procedure.md; review references/review-procedure.md |
