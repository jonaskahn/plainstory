# Critics and the gap review of an idea brief

Goal: the brief the owner agrees has been read by someone who did not write it. A critic
looks for what the conversation missed; it never decides. The owner reads every finding and
chooses what changes.

## What a critic is
A critic is one more independent reviewer of the idea brief, with one viewpoint. It follows
the same independence rules as a feature review (`debate.md`, Independence): best a fresh
subagent given only the brief file, else its own pass that re-reads only those files. It
reads the brief, the research file, the press release if one exists, and the sources they
cite. It never sees the interview.

## Checkpoints
| Checkpoint | When | It asks |
| --- | --- | --- |
| `gap` | After synthesis, before the Purpose card | What is missing: table stakes, people, the bad day, claims with no source? |
| `intent` | After the intent check | Do the job stories and the outcome say what the owner wants, or what was easy to write? |
| `synthesis` | After a research round | Does the research support what the brief now says? |
| `purpose` | Before `discover.py agree` | Would someone new understand and accept the Purpose card as written? |

The gap review is `debate.py --idea IDEA-<slug> --checkpoint gap`, run with the core `gap`
reviewer. It runs at `depth: full`, and at `depth: light` when research found table stakes
the brief lacks. Its findings go into the brief's Gaps found section.

## When to propose critics
Critics are optional. Propose them, in one line with your reason, when:
- the idea is costly to get wrong (money, health, legal, many users, hard to undo);
- sources conflict, or the owner answered "not sure" to several questions;
- research contradicts the intent;
- the owner asks for a second opinion.

They run only on the owner's yes. A no, or no reason to propose, is a row of the brief's
Decisions table (`discover.py decide`) that says why critics were skipped.

## Viewpoints
Write the viewpoint this idea needs; no list decides. Examples: `critic:sceptical-buyer`,
`critic:first-time-user`, `critic:support-desk`, `critic:pre-mortem` ("it is a year later
and this failed: why?"). At most three per checkpoint.

## Commands
1. `scripts/debate.py brief --idea IDEA-<slug> --checkpoint <cp> --lens critic:<view> ...`
   writes `review/IDEA-<slug>/IDEA-<slug>.<cp>.brief.md`, the only file each critic is given.
2. `scripts/debate.py start --idea IDEA-<slug> --checkpoint <cp>` with the same `--lens` flags.
3. Each critic adds its findings; the author answers each (`debate.md`, Author responses).
4. `scripts/debate.py check --idea IDEA-<slug> --checkpoint <cp>`, then `seal`. A brief that
   changed since the review is a note, not an error: briefs keep changing during Discover.

Show the owner every finding with the author's answer. Accepted ones change the brief;
the rest stay in the record with the reason.
