<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Business analysis skills for your coding agent.<br />
  From raw notes to features your team can build, agreed with you first, kept as plain Markdown.
</p>

<p align="center">
  <a href="#why">Why</a> ·
  <a href="#when-to-use-it">When</a> ·
  <a href="#where-it-runs">Where</a> ·
  <a href="#how-to-use-it">How</a> ·
  <a href="#the-four-skills">Skills</a> ·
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="The usual way: an idea, meetings and chat, a ticket, the builder guesses, review finds the gap, rework, and again. With Plainstory: notes, Discover, the purpose agreed, features with criteria, you accept, tasks, the tracker or Markdown." width="100%" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

The demo is recorded with [Specwright](https://github.com/jonaskahn/specwright), the larger kit
Plainstory is cut down from. Plainstory keeps its business analysis part and drops the developer
and tester roles.

## Why

- **What was agreed gets lost.** It lives in meetings and chat, and the ticket holds a summary.
  Plainstory writes every answer, decision and open question into a file.
- **Builders guess the gaps.** A feature here has acceptance criteria, rules with examples and no
  open business question before anyone builds it.
- **Nobody can tell what was accepted.** You accept the exact text. A later edit shows as a
  change, and every task traces back to a criterion.

## When to use it

- You have an idea, notes, docs, tickets or mockups, and need features a team can build.
- A product needs a change, and you want it written, reviewed and traced, not lost in a thread.
- Your team works from Jira, GitHub or GitLab and wants the items written for it.
- You want a picture of a flow, a group of features or a plan, drawn from what was agreed.

Not for a one-line fix, and not for writing code: Plainstory stops at confirmed tasks.

## Where it runs

- **In your coding agent** (Claude Code, Codex, Cursor and the others the installer finds), as
  four skills you talk to in plain words.
- **In a project folder** of plain Markdown, beside your documents, never inside a code
  repository. With Git, every step is committed.
- **On your machine.** The console opens at `http://127.0.0.1:4173`, and nothing is sent anywhere
  unless you publish to a tracker.

## How to use it

### Install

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

The installers need neither Python nor Node, and ask which agents to install for. Run them again
to upgrade. The skills need Python 3.10 or newer; the console also needs Node 24, which
`ps-start` offers to install once you approve. Versions, branches and plugins:
[docs/install.md](docs/install.md).

### A first session

```text
start a spec for the refunds flow
```

`ps-start` makes the project folder and asks what material you have. `ps-craft` then talks the
idea through with you: the purpose, the people and the open questions, a few at a time, each with
a suggested answer. You agree the purpose, then the split into features and milestones. Each
feature is written, checked by an independent reviewer and accepted by you; its tasks follow.

### Everyday phrases

| You say | What happens |
| --- | --- |
| `continue` | Picks up where the project stands and runs until you need to decide. |
| `import these docs` | Reads the material in batches and builds a map of it. |
| `accept FEAT-001` | Accepts the exact text you reviewed; its tasks are confirmed next. |
| `change FEAT-001: allow refunds up to 30 days` | Edits it in place, or proposes a change request when it is done. |
| `draw FEAT-001`, `diagram the refunds group` | Draws a picture of it; you choose whether and where to keep it. |
| `what is in m1` | Shows the milestone's features and where each stands. |
| `open the console` | Opens the local console: answer questions, accept, confirm tasks. |
| `publish FEAT-001 to Jira` | Shows a dry run, then publishes on your fresh yes. |
| `sync status from Jira` | Pulls the statuses back, only when you ask. |

The slash commands `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` and `/ps-continue` do the same.
A technical concern is explained in plain words with a suggested approach: go ahead and it becomes
a decision, park it and it stays an open question.

## The four skills

| Skill | What it does for you |
| --- | --- |
| `ps-start` | Finds or creates the project folder, takes your milestones or suggests a set, and routes every request to the skill that owns it. |
| `ps-craft` | Imports material, runs Discover, splits the scope, writes and reviews features, writes their tasks, records questions, decisions and changes, and draws pictures. |
| `ps-ship` | Publishes accepted features and tasks to Jira, GitHub or GitLab, only when you ask, after a dry run and your yes. Pulls statuses back on request. |
| `ps-view` | Opens the local console: Home, Features with a Trace tab, each feature, and Decisions. |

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

Each step ends with a commit, and a push when a remote is set.

## Settings

| Setting | Default | Say |
| --- | --- | --- |
| Review depth | `light`: one critic reviewer | `make the process full` |
| Flow | `auto`: runs on until you decide | `ask me before each step` |
| Sign-off | `optional`: your accept is enough | `require formal sign-off` |
| Spec history | `shared`: committed and pushed | `keep the spec local` |
| Diagram style | Field | `show me the drawing styles` |

## Docs

[Install](docs/install.md) · [Glossary](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Security](docs/security.md) · [Sources](docs/sources.md) · [Develop](docs/develop.md) ·
[Changelog](CHANGELOG.md)

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
