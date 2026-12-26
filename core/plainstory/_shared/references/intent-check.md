# Intent check and assumptions map

The owner of a bare idea knows what they want to happen, but rarely says it in a form a team
can check. Before any research, play their intent back in a short, checkable form and get a
yes or a correction. Then list what the idea rests on.

## Intent check

After the first interview round (the open questions and the common points the owner answered),
write in the brief's Intent section:

- **2–5 job stories**: `When <situation>, I want to <motivation>, so I can <expected outcome>.`
  One per distinct situation. Use the owner's words for the situation and the outcome; never
  a screen or a technology.
- **One outcome line**: `If this works, <who> can <result> instead of <today>.`

Show them and ask: "Is this what you mean?" The yes, or the correction, is a row of the
Decisions table (`project.py decide`). A changed intent sends the interview back to the
changed point only.

Check the stories against the four forces of a switch. A missing force is a question to ask,
not a gap to fill:

| Force | Asks | Missing means |
| --- | --- | --- |
| Push | What about today is bad enough to change? | Maybe no real pain: ask about the last time it hurt |
| Pull | What does the new way promise? | The outcome is vague: ask what "done" looks like |
| Anxiety | What worries people about switching? | A risk nobody named: ask what could go wrong |
| Habit | What keeps them on today's way? | Adoption is assumed: ask what they would give up |

### Press release and FAQ (offered)

For a product sold to customers, offer a one-page press release and FAQ written as if the
product had launched (Working Backwards): the headline, who it is for, the problem, how it
works in two sentences, a customer quote, and the five hardest questions with honest answers.
It is offered, never required. Keep it beside the brief (`analysis/ideas/IDEA-<slug>.prfaq.md`)
and link it from the Intent section; it is not part of what the owner agrees.

## Assumptions map

After the intent check, list what must be true for the idea to work, in the brief's
Assumptions map:

| Assumption | Importance | Evidence | Next step |
| --- | --- | --- | --- |
| Shops answer an order within 5 minutes at lunch | high | none | research |

- **Assumption**: one belief, stated so it could be wrong. Cover the kinds the idea needs:
  people want it (desirable), it can be built and run (feasible), it pays (viable), the rules
  allow it.
- **Importance**: `high` when the idea fails or changes shape if it is wrong; else `low`.
- **Evidence**: `strong` (a source or the owner's own data says so), `weak` (one anecdote, an
  opinion), `none`.
- **Next step**:
  - `keep`: low importance, or strong evidence already;
  - `research`: published facts can say; search the web when this chat can, and cite the page;
  - `test`: only real people can say: offer an interview guide or a cheap test;
  - `Q-NNN`: an open question the owner must answer or find out.

High importance with weak or no evidence is where research, tests and questions go first. The
brief's Riskiest assumptions section keeps the one or two that would kill the idea, each with
how we will know.
