<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Turn scattered notes into features your team can build, agreed with you first.<br />
  Business analysis skills for your coding agent, kept as plain Markdown.
</p>

<p align="center">
  <a href="#use-cases">Use cases</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#the-five-skills">Skills</a> ·
  <a href="#the-project-folder">Project folder</a> ·
  <a href="docs/install.md">Docs</a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README_zh-CN.md">简体中文</a> ·
  <a href="README_es.md">Español</a> ·
  <a href="README_hi.md">हिन्दी</a> ·
  <a href="README_pt-BR.md">Português (BR)</a> ·
  <a href="README_ru.md">Русский</a> ·
  <a href="README_ja.md">日本語</a> ·
  <a href="README_de.md">Deutsch</a> ·
  <a href="README_fr.md">Français</a> ·
  <a href="README_ko.md">한국어</a> ·
  <a href="README_vi.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="docs/diagrams/plainstory-banner.svg" alt="When: an idea needs shaping into features, a change needs writing down and tracing, or a team builds from Jira, GitHub or GitLab. Why: every decision lives in a file, nothing is built on an open question, and you approve the exact words that ship. How: share your notes, Discover, agree the purpose, write and review, approve the words, hand over tasks." width="100%" />
</p>

You talk; Plainstory listens, asks the right questions and writes it all down. You stay the one
who decides: nothing counts until you approve the exact words.

## Use cases

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Four ways in. Shape a new idea: say start a spec for refunds. Make sense of documents: say import this folder. Change what was agreed: say change FEAT-004: refunds up to 30 days. Hand work to the team: say publish FEAT-004 to Jira." width="100%" />
</p>

### Shape a new idea

You have a rough idea and a deadline. Say `start a spec for the refunds flow`. Plainstory asks
about the purpose, the people and what is still unknown, a few questions at a time, each with a
suggested answer. You agree the purpose and the split into milestones; it writes each feature
with acceptance criteria and has it reviewed before it reaches you.

**You get** features a team can build without guessing, and tasks that trace to each criterion.

### Make sense of a pile of documents

Specs, tickets, emails and mockups are scattered across folders. Say `import this folder`.
Plainstory reads them in batches, scans them for secrets, and builds a map of what they say,
where they agree and where they conflict. A conflict becomes a question for you, never a silent
pick.

**You get** one picture of the material, and every claim in a feature cited to its source.

### Change what was agreed

The refund window moves from 14 to 30 days. Say `change FEAT-004: refunds up to 30 days`.
Plainstory checks where the feature stands. Not done yet, it is edited in place; already done, it
proposes a change request and opens it on your yes. One change reaches every feature it touches,
and you approve it once.

**You get** a clear record of what changed, why, and when you approved it.

### Hand work to your team

Your team builds from Jira, GitHub or GitLab. Say `publish FEAT-004 to Jira`. Plainstory shows a
dry run first and writes nothing until your fresh yes. Later, `sync status from Jira` pulls the
statuses back.

**You get** tracker items written from the approved text, linked to their features.

### See it as a picture

A flow is easier to agree when people can see it. Say `draw FEAT-004` or `diagram the refunds
group`. Plainstory draws it from the agreed text, in the style you choose, and asks whether and
where to keep it.

**You get** a clean SVG for the feature, and a PNG copy for the tracker when you publish.

### Review and approve in the browser

Say `open the console`. A local page shows every feature, its trace and the open decisions. You
can answer questions, accept features and confirm tasks there; nothing leaves your machine.

## Get started

macOS and Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

With Node, through the skills CLI:

```sh
npx skills add jonaskahn/plainstory -g
```

The installers need neither Python nor Node, and ask which agents to install for (Claude Code,
Codex, Cursor and the others they find). Run them again to upgrade. The skills need Python 3.10
or newer; the console also needs Node 24, which `ps-start` offers to install once you approve.
Versions, branches and plugins: [docs/install.md](docs/install.md).

Then open your coding agent in the folder where your documents live and say:

```text
start a spec for the refunds flow
```

`continue` always picks up where the project stands. The slash commands `/ps-start`,
`/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` and `/ps-continue` do the same.

## The five skills

| Skill | What it does for you |
| --- | --- |
| `ps-start` | Finds or creates the project folder, takes your milestones or suggests a set, and sends each request to the skill that owns it. |
| `ps-craft` | Imports material, runs Discover, splits the scope, writes and reviews features, writes their tasks, records questions, decisions and changes, and draws pictures. |
| `ps-ship` | Publishes approved features and tasks to Jira, GitHub or GitLab, only when you ask, after a dry run and your yes. |
| `ps-view` | Opens the local console: Home, Features with a Trace tab, each feature, and Decisions. |
| `ps-explain` | Answers what, why or what if about one item: where it stands, what to do next, what a change would touch. It changes nothing. |

A technical concern is explained in plain words with a suggested approach. Go ahead and it becomes
a decision; park it and it stays an open question.

## The project folder

```text
refund-portal/
├── project.yaml          # name, key, settings, groups, milestones
├── INDEX.md              # work board and next steps (generated)
├── inputs/               # what you gave: sources, assets, snapshots
├── analysis/             # what was learned: material map, idea briefs
├── features/<group>/
│   └── FEAT-001.md       # the feature, then its tasks under ## Tasks
├── diagrams/             # FEAT-001.flow.svg, and its PNG copy for the tracker
├── review/FEAT-001/      # review pack and brief
├── questions/  decisions/  changes/
└── .metadata/            # registry, logs, generated data
```

It lives beside your documents, never inside a code repository. With Git, every step is
committed, and pushed when a remote is set.

## Settings

| Setting | Default | Say |
| --- | --- | --- |
| Review depth | `light`: one critic reviewer | `make the process full` |
| Flow | `auto`: runs on until you decide | `ask me before each step` |
| Sign-off | `optional`: your approval is enough | `require formal sign-off` |
| Spec history | `shared`: committed and pushed | `keep the spec local` |
| Diagram style | Field | `show me the drawing styles` |

## Docs

[Install](docs/install.md) · [Glossary](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Security](docs/security.md) · [Sources](docs/sources.md) · [Develop](docs/develop.md) ·
[Changelog](CHANGELOG.md)

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
