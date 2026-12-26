# Read, then discover

From raw material, or a few sentences, to one page the person agrees with. No feature is written yet.

## Read

1. Open every file the person attached. Save the text of each as a Markdown file, unchanged, and keep it:
   `project.py source notes.md --title "Meeting 3 March"`. For a PDF, a Word file or a picture, save the
   text you read and add `--original FILE`. Text pasted into the chat is a source too, when it is more
   than a few lines.
2. The import stops at a password or at personal data. Ask the person: mask it (`--redact`), or leave the
   file out. Never repeat the value.
3. List the claims that matter, a line each, with where it stands: `project.py cite SRC-0001 "14 days"`
   prints the lines that say it, each with the citation to put behind the fact. Sort them: a fact, someone's proposal, a limit, an unknown.
4. Look for what no source says: the other side of the flow, errors, money, a bad day.
5. Conflicts first. Two sources that disagree become one question that quotes both.

Show the list in short form. Its order is yours: a document's chapters, a mockup's screens or a
backlog's epics are never the split.

## Talk

- How many questions at once, and their shape: `_shared/references/stop-and-ask.md`. Open a new idea
  with two or three open questions; after that give each question its answers, a suggested one and what
  each changes, so "ok" is enough of a reply.
- What to ask next: `_shared/references/coverage.md`. Ask about the open point that changes the page
  most, not about the next item of a list. Good wording: `_shared/references/question-bank.md`.
- Ask about the last time it happened, not what they would like.
- Say once, plainly, when you see a risk, or a cheaper way: configure something they have, try it by
  hand first, do less. Then let them decide.

## Keep it on one page

`project.py idea "TITLE"` makes `analysis/ideas/IDEA-….md`. Fill it as you talk and drop every section
that has nothing in it. Play the intent back early (`_shared/references/intent-check.md`).

- A choice they make in the talk: `project.py decide IDEA-x "question" "answer"`, one row in the page.
- A question that stays open, or waits for someone else: `project.py ask "…" --affects IDEA-x
  --option "… -> …" --option "… -> …" --suggest A --why "…"`. A later answer:
  `project.py answer Q-001 "…" --name NAME`.
- A business objective the features will point to: `project.py objective "TITLE" --why "…"`.

### Not sure

"Not sure" is an answer. Write your suggestion as `analyst-recommended`, say what happens when it is
wrong, and offer a small way to find out. Do not count it as theirs.

## Agree on the purpose

1. Ask once more: is there a person, a document, a system or a rule that could change this?
2. `project.py check IDEA-x`. Fix or ask about every `fix:` line; tell them about each `weigh:` line.
3. Show the purpose card, what is out and the riskiest assumption. Ask whether this is what they mean.
4. On their yes: `project.py show IDEA-x` gives the hash, then
   `project.py agree IDEA-x --hash HASH --name "THEIR NAME"`. Ask for their name the first time.

An edit after that makes the agreement old: show the changed part and ask again.
