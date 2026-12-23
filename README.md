<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Business analysis skills for your coding agent.<br />
  From raw notes to clear features, tasks, decisions and diagrams, kept as plain Markdown.
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#the-four-skills">Skills</a> ·
  <a href="#a-session">A session</a> ·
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

---

> **Plainstory is the cut-down version of [specwright](https://github.com/jonaskahn/specwright), focused on business analysis.**
> specwright also carries developer and tester roles. Plainstory drops them and keeps only the
> BA work: you shape the features, agree them with your team and hand them to the tracker.

## Install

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

The installers need neither Python nor Node. They ask which agents to install for and install
for all projects by default; add `--project` (or `-Project` on Windows) for the current project
only. Run them again to upgrade. Pinned versions, branches and Claude Code plugins are in
[docs/install.md](docs/install.md).

**To run the skills** you need Python 3.10 or newer (standard library only). Git is optional.
The console needs Node 24 or newer, and `ps-start` offers to install it for you once you approve
the plan.

## The four skills

They run in order, and you can jump back at any time.

| Skill | What it does for you |
| --- | --- |
| `ps-start` | Finds the project folder or creates one, takes your milestones or suggests a set, and tells you the next step. `continue` picks up where the project stands. |
| `ps-craft` | Imports notes, docs and tickets, agrees the purpose with you and splits it into features with acceptance criteria. Accepted features get their tasks. Open points become questions, choices become decisions, and a change to finished work becomes a change request. |
| `ps-ship` | Publishes accepted features and tasks to Jira, GitHub or GitLab, only when you ask, after a dry run and your fresh yes. It pulls statuses back on request. |
| `ps-view` | Opens a local console at `http://127.0.0.1:4173`: Home, Features with a Trace tab, each feature, and Decisions. You can answer questions, accept features and confirm tasks there. |

Technical concerns are explained in plain words, with a suggested approach and the reason for
it. You decide: go ahead and it becomes a decision, park it and it stays an open question.

## A session

Open your repository and ask your coding agent:

```text
start a spec for the refunds flow
```

Then keep talking in plain words:

```text
import these docs
continue
accept FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
sync status from Jira
```

The slash commands `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` and `/ps-continue` do the
same.

## Working with a tracker

- **Publishing** always shows a dry run first and waits for your yes.
- **Diagrams** are drawn as SVG. Before publishing, each gets a PNG copy: attached in Jira, or
  listed for you to upload elsewhere.
- **Statuses** come back only when you ask. A tracker status the kit cannot map is asked once
  and saved in `project.yaml` under `tracker.status_map`.
- **Changes after publishing**: an item that is not done yet is updated in place on the next
  publish. An item already done gets a proposed change request, opened only on your yes and
  linked to the feature both ways. One change is one request, even when it reaches several
  features: you accept once, and the text of each feature follows.

## The project folder

One project, one plain folder. You pick the project's name; the folder takes that name in
lower case, with words joined by `-` (a project called "Refund Portal" lives in
`refund-portal/`):

```text
<your-project>/
├── project.yaml          # name, key, settings, groups, milestones
├── INDEX.md              # work board and next steps (generated)
├── GUIDE.md              # how to read this folder
├── inputs/               # what you gave: sources, assets, snapshots
├── analysis/             # what was learned: material map, ideas
├── features/<group>/
│   └── FEAT-001.md       # the feature, then its tasks under ## Tasks
├── diagrams/             # FEAT-001.flow.svg and FEAT-001.flow.png
├── review/FEAT-001/      # review pack and brief
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # registry, logs, generated data
```

Your personal settings live in `~/.plainstory`. Each step ends with a commit, and a push when a
remote is set. Say `keep the spec local` or `make the process light` to change that.

## Docs

[Install](docs/install.md) · [Glossary](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Security](docs/security.md) · [Sources](docs/sources.md) · [Changelog](CHANGELOG.md)

## Working on Plainstory

```sh
make lint      # format check, Ruff, source and bundle checks
make test      # unit and skill-library tests
make console   # type-check and test the console (Node 24)
```

Shared code lives in `skills/_shared/` and is copied into each skill by `make format`.

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
