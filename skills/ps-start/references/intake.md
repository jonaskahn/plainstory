# Intake, read-back and suggested replies

## First run (no workspace)
`start.py` returns `surface` and `intake`. Read the surface before asking. When the current
user message names the work, it is the change; do not ask them to type it again. Ask only the
questions the message and the surface left open, in one message, with options and a default.
Defaults are recommendations only.

1. No question about how the work is broken down: there is one model. Features are worked in
   groups, each group in two rounds (every feature, then the tasks of every feature). Each feature is
   ready to hand over once its own tasks are confirmed (`_shared/references/chain.md`). Talk in features
   and groups. ps-craft Shape names a group when it proposes the first split; never ask for one
   before the idea is understood.
   A source's structure never decides the groups: a Jira export, a document with chapters or a
   code folder tree is material to cite, not the shape of the spec.
   "How far" reads: features written / accepted features / confirmed tasks.
   An empty surface (no code, no docs, no README) offers the conversation, documents to import,
   or a register. It does not offer discover-docs or an existing system. A surface with files
   names them (README, `docs/`, a code marker) and may offer a scan. `context_intake` uses the
   same glance. No document-body scan without consent.
2. Material (always ask, even when the message names the idea): "What material do you have
   for this?" with several picks allowed: mockups or designs, documents, tickets or a backlog,
   an app or code that already runs, links, or nothing yet. For each pick, ask the user to
   attach the files or give the path or link, in the same message. "Nothing yet" is a fine
   answer; never push. ps-craft Intake imports everything collected before Discover starts, as
   material, not as the structure of the analysis. More than a few files (a folder, an export,
   a drive): say they are imported in batches under a token budget (default 40,000 tokens; the
   owner may change it) and that the owner is asked only when a new kind of document appears
   (`../ps-craft/references/intake-batches.md`).
3. How far: spec / review / tasks → pass as `--until spec|review|tasks` to every `finish.py`
   call of this run. Skip when the message already says how far. Recommend review for BA
   delivery.
4. How heavy (`--depth`): light = discover, clear features, one critic reviewer, the owner's
   accept; full = delivery and quality reviewers before the accept, plus lenses and personas
   picked per feature from what it is about and who will use it
   (`../ps-craft/references/debate.md`). Recommend from the idea, never from a list of project
   kinds: full when a wrong feature would be costly here, naming the reason in the user's own
   terms (other people's money, a legal or contract duty, personal data, safety, data that
   cannot be restored, several teams building from one feature); otherwise light. A small tool
   can need full; a large product's small change can be light.
5. Where the spec history lives (`--repo`): with the code (`shared`, the default: committed
   and pushed with the repository, so a team sees it) or local only (`local`: its own git
   inside the project folder, hidden from the code repository, nothing pushed). Recommend shared
   unless the user says the spec must not go to the remote with the code. Publishing to a
   tracker works in both. Switchable later (`workspace.py repo set`). Outside Git this is not
   asked.
6. Name, folder and scope: propose them from the message ("Coffee pre-order", folder
   `coffee-pre-order/`, `CPO`); the user may correct them. `workspace.py init` needs `--name`;
   `--folder` defaults to the slug of the name and `--scope` to its initials. One folder is one
   project.
7. Projects, only when `surface.apps` lists two or more app folders (`platform/mobile`,
   `platform/frontend` ...): one project for all, each app a code root (the default), or one
   project per app with the suggested codes, which the user may change. Per app: `init --name
   <Name> --scope <CODE> --code <folder>` once per app, each in its own project folder.
   Recommend from how the apps are owned, never from their number
   (`_shared/references/projects.md`). "How far" is not an init flag: pass it as `--until` to
   each `finish.py` call.

With an ask-user tool, use tappable options and consequences. Never a free-text-only question.
Unanswered → leave unresolved; do not initialize from guessed answers or run the scan.
Continue only independent work, including shaping a change the user already described.

## Read-back
Before a run that writes more than one file, print one line:
`I will: shape the refund idea → group `refunds`, ~3 features: features, then tasks → stop at review for your accept.`
It restates explicit choices and never invents missing ones. The user may correct it at any
state.

## Questions at a stop
- Lead with the blocking ones. Each: options, consequence per option, default.
- End with 2–3 ready replies the user can send as-is, e.g.
`I will: shape the refund idea → group `refunds`, ~3 features: features, then tasks → stop at review for your accept.`

## "help" / "what can you do"
Print `start.py --brief`. Then one line: the next step from `handoff.say`.
