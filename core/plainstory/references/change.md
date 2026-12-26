# Change something, or explain it

## Change

"Make it 30 days." Before you edit:

1. `project.py reach BR-001`, or `project.py reach "14 days"` for words. It lists every criterion, rule,
   task, question, decision and picture that names it. Read those places: the same rule can stand there
   in other words.
2. Show what the change touches, old and new side by side, a line each. Name what follows from it, such
   as a table row that is no longer true, and ask about anything the change leaves open.
3. On their yes, make it:

| The feature is | Then |
| --- | --- |
| not accepted yet | Edit it. |
| accepted | First `project.py change FEAT-NNN --title "…" --why "…" --row "BR-001 \| change \| owner" --name NAME`, a row for each place. Then edit, bring its tasks and pictures along, and ask for the yes again (`references/feature.md`, Review). |
| built | It stays as it was built. Say that the change is a request of its own, which the full edition keeps, or a new feature. |

Keep numbers: a criterion that goes away stays as `~~AC-001-3~~` with its reason, and its number is
never used again. An answered question that changes a text works the same way: the answer first, then
the features it names.

## Explain

"What is FEAT-002?" "Why is it not accepted?" "What if we allow 30 days?"

1. `project.py show ITEM` says where it stands, what is missing, the next step and what names it. For a
   word instead of an ID: `project.py reach "word"`. Several fit: ask which one.
2. Read the item itself, and only what the question needs besides.
3. Answer the question first, in one or two lines. Then, only when there is something to say: where it
   stands, what helps (rule, decision, source), what a change would touch, what is missing.

Say where each fact comes from. Say so when you infer. What the project does not hold is an open point,
not an answer. An explanation writes nothing: name the next step and let them choose it.
