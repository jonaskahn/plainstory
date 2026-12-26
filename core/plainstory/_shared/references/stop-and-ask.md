# Resolve gaps without guessing

Read relevant artifacts before asking, and cite what you checked. Ask only about a real gap,
conflict or preference the artifacts cannot settle. The current user message and a filename
glance count as checked context. Never ask a question whose only answer is free text: give
options grounded in that context. If the user already described the change, do not ask them to
type it again. Record answers in question and decision records so the next session does not
ask again.

**A choice you made yourself.** Some details are too small to stop for: the owner did not state
them, any sensible answer works and changing it later costs nothing. Choose, and write one bullet
under the feature's `## Check before you accept`, in plain words: what you chose and what it
changes. The owner reads it first and their accept settles it. It is never a number, a limit,
money, a date rule, who may do something, or a conflict between sources: those are questions.

Question limits (the one rule; other files point here): at most five at once; in Discover one
or two per turn; at routing at most two. Rank by blocking impact, then uncertainty, then rework
cost.
Keep at most three clarification markers per document; move the rest into question records.
Use this shape:

> Q1 [blocking] Which refund window applies? Checked SRC-0001 and SRC-0002.
> A) 14 days -> the policy source needs amendment.
> B) 30 days -> the refund tiers need revision.
> Default if unanswered: leave Q-001 open; FEAT-001 stays in spec.

Never apply a suggested answer without the user's choice. Save an unanswered question as
open. If any work depends on its answer, keep it blocking for those items; continue only
independent work. A non-blocking question (`--minor`) changes no requirement while open.
It also closes before review: answered, or closed as a labelled assumption
(`project.py answer Q-NNN "Assumed <value>"`), decided by the owner. A blocking question needs the owner. Never create `status: assumed`.
Offer "show evidence", "correct this", "change scope" and "leave unresolved" throughout the
workflow. Reuse an explicit answer only while its scope and evidence stay current. Changed
sources or contradictory instructions need another confirmation. A recommendation may be
marked recommended, never preselected as authorization.
