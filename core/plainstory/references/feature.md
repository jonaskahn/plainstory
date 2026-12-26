# From the page to features and tasks

## Split

1. Cut the idea by `_shared/references/invest.md`: the fewest slices that each give someone something
   on their own. Start with one thin path through the whole flow.
2. Put them in the page's Proposed slices table, with the milestone each belongs to: the smallest
   outcome people can use comes first.
3. Show the table. Say what you left for later and why. Ask for a yes, a merge or a cut.
4. On their yes: `project.py split IDEA-x --group GROUP --feature "Request a refund" --feature "…"
   --name NAME`. A group is one outcome; most ideas have one.

A feature that cannot start before another one says so in its front matter: `depends_on: [FEAT-001]`.

## Write

Write one feature at a time, in the order they depend on each other, and show each when it is done.
The split made `features/GROUP/FEAT-NNN.md` from a template: fill what has content, delete the rest.

- **Goal**: who, what, so that what. Name the objective (`BO-001`) and list it in `bo:`.
- **Acceptance criteria**: `_shared/references/ac-writing.md`. Two at least; every rule branch, edge and
  refusal has one.
- **Business rules**: `_shared/references/business-rules.md`. The rule holds the number; a criterion shows
  one case. `project.py next br` gives the next number; list each in `br:`.
- **Out of scope**: only what someone could expect, each with `reason:`.
- **Check before you accept**: every small choice you made yourself, a bullet each: what you chose and
  what it changes. Never a number, a limit, money or a right.
- **Unknown**: `project.py ask … --affects FEAT-NNN`, then `[NEEDS CLARIFICATION: Q-NNN]` where the fact
  belongs. The feature waits for it.
- **Sources**: put the citation behind a fact that came from one, and list the source in `sources:`.
- Qualities such as speed or access only when someone needs them: `_shared/references/nfr-defaults.md`.

A picture helps when several people hand work over, when rules branch, or when a thing changes state:
`references/pictures.md`.

## Review

One pass, as three readers, before you ask for a yes:

1. `project.py check FEAT-NNN`. Settle every `fix:` line. A `weigh:` line is advice: change the text or
   leave it with a reason.
2. **The owner**: is this what they said? Does each rule match its source, number by number?
3. **The tester**: can each criterion fail? Which case next to a limit is missing?
4. **The team**: what would they have to ask before they start?

Fix what you can prove. Turn the rest into questions, not into text.

Show the whole feature with the choices under Check before you accept on top. Ask for a yes, or for
what to change. On their yes to this text: `project.py show FEAT-NNN` gives the hash, then
`project.py accept FEAT-NNN --hash HASH --name NAME`. It refuses when the text changed since, or while
something is open.

## Tasks

Tasks come after every feature of the group is accepted. Offer them; many teams write their own.

1. Add `## Tasks` at the end of the feature file. Fields and rules: `_shared/references/task-format.md`.
2. `project.py tasks FEAT-NNN` ties them to the feature as it reads now and checks that every criterion
   has a task.
3. Show them. On a yes: `project.py confirm FEAT-NNN --name NAME`.

A task names the criteria it covers and never says what the code looks like.
