---
name: ps-explain
description: "Explains one feature, criterion, task, rule, question, decision or group from what the project already holds: where it stands, what to do next, what helps, what a change would reach and what is missing. Read-only. Use when asked what, why, how or what if about an item (\"explain FEAT-004\", \"why is it not accepted?\", \"what if we allow 30 days?\"). Do NOT use for writing or changing features (use ps-craft), publishing or statuses (use ps-ship), or the console (use ps-view)."
---

# ps-explain

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Answer a question about one item from what the project already holds. Not a station: it never
advances an item, decides nothing and writes nothing.

Read first, once per session: `_shared/references/kernel.md` only; the agent here writes no
artifact. Every other file only when a step or a table below names it.

## Writes

No feature, record, board or tracker item, and no file for the answer. `scripts/explain.py` may
rebuild the derived graph under `.metadata/generated/` when it is stale.

## Steps

1. `sh _shared/scripts/runtime.sh check`. No project → hand back to ps-start.
2. Find the item. The question names an ID, a group, a tracker key or a title → use it. Only
   plain words → `scripts/explain.py search <words> --cwd <project>`. Several candidates
   (exit 3) → list them with their titles and ask which one; never pick.
3. `scripts/explain.py pack <ref> --cwd <project> --format json`: the item, where it stands,
   the next steps, what helps, what it reaches, what is missing. A tracker key is
   `tracker:<KEY>`.
4. Read more only for what the question needs: `_shared/scripts/graph.py context <ref>
   --with-text --budget 4000` for the feature's own text, `_shared/scripts/recap.py task
   TASK-NNN-N` for one task. Open a file only to quote it.
5. Answer in the six parts of `references/answer.md`, in the person's language.

## Stop when

No project; the name fits several items or none (ask, with the candidates); the question asks
for a write (say what the person can say to start it, then stop: they choose).

## Finish

The answer is the reply. Never start another skill by yourself. When the person asks to go on,
the skill the answer named takes over (or ps-start, for "continue").

## Load only when

| Need | File |
| --- | --- |
| The six parts, what each holds, wording rules | references/answer.md |
| A query the pack does not cover | _shared/references/query-cookbook.md |
| Node and link names in the pack | _shared/references/graph-model.md |
| Stopping for a person | _shared/references/stop-and-ask.md |
| A script errors | scripts/explain.py --help |
