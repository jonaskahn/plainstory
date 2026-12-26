<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  把零散的笔记变成团队能直接开发的功能，并先与你确认。<br />
  可用于编程助手或 AI 聊天的业务分析，全部以纯 Markdown 保存。
</p>

<p align="center">
  <a href="#使用场景">使用场景</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#五个技能">技能</a> ·
  <a href="#项目文件夹">项目文件夹</a> ·
  <a href="docs/install.md">文档</a>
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="何时：一个想法需要变成功能，一项变更需要写下并可追溯，或者团队在 Jira、GitHub 或 GitLab 上工作。为何：每个决定都保存在文件里，不在未决问题上开发，你批准的就是最终交付的原文。如何：分享笔记，Discover，确认目的，编写并评审，批准原文，交付任务。" width="100%" />
</p>

你来说；Plainstory 倾听、提出该问的问题，并把一切写下来。做决定的始终是你：在你批准确切原文之前，一切都不算数。

## 使用场景

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="四种开始方式。打磨新想法：说为退款开始写规格。理解文档：说导入这个文件夹。修改已确认的内容：说修改 FEAT-004：退款期限延长到 30 天。把工作交给团队：说把 FEAT-004 发布到 Jira。" width="100%" />
</p>

### 打磨一个新想法

你有一个粗略的想法和一个截止日期。说 `为退款流程开始写规格说明`。Plainstory 会询问目的、相关的人以及仍未知的部分，每次几个问题，每个都附带建议答案。你确认目的和里程碑划分；它为每个功能写好验收标准，并在交给你之前先完成评审。

**你会得到** 团队无需猜测就能开发的功能，以及能追溯到每条标准的任务。

### 理清一堆文档

规格、工单、邮件和原型散落在各个文件夹里。说 `导入这个文件夹`。Plainstory 分批读取，扫描其中的敏感信息，并梳理出一张地图：它们说了什么、哪里一致、哪里冲突。冲突会成为问你的问题，绝不会被悄悄取舍。

**你会得到** 一张材料全景图，以及功能里每条陈述都注明出处。

### 修改已确认的内容

退款期限从 14 天改为 30 天。说 `修改 FEAT-004：退款期限延长到 30 天`。Plainstory 先看功能进行到哪一步。尚未完成的，直接原地修改；已经完成的，它会提出变更请求，等你同意后再开启。一次变更会覆盖它涉及的所有功能，你只需批准一次。

**你会得到** 一份清晰的记录：改了什么、为什么改、你何时批准。

### 把工作交给团队

你的团队使用 Jira、GitHub 或 GitLab。说 `把 FEAT-004 发布到 Jira`。Plainstory 先展示一次演练，在你再次同意之前不会写入任何内容。之后说 `从 Jira 同步状态` 即可把状态拉回来。

**你会得到** 根据已批准原文写成、并与功能关联的跟踪系统条目。

### 用图来看

流程看得见，才更容易达成一致。说 `画出 FEAT-004` 或 `给退款分组画个图`。Plainstory 根据已确认的文字、按你选的风格作图，并询问是否保留、保存在哪里。

**你会得到** 你保留的每张图的干净 SVG 和 PNG，可直接用于文档、幻灯片或工单。

### 在浏览器里评审和批准

说 `打开控制台`。本地页面会展示每个功能、它的追溯关系和待定决策。你可以在那里回答问题、验收功能、确认任务；所有内容都不会离开你的电脑。

## 快速开始

Plainstory 有两个版本，遵循同样的规则，写出同样的文件。

|  | Core | Full |
| --- | --- | --- |
| **在哪里用** | 聊天中：Claude、ChatGPT 或 Gemini | 编程助手中：Claude Code、Codex、Cursor 等 |
| **是什么** | 一个小技能，装在你上传的 ZIP 里 | 五个技能，一条命令安装 |
| **能做什么** | 阅读材料、提问、拆分、撰写、评审、列任务、处理变更、解释、画图 | 以上全部，另有 Jira、GitHub 和 GitLab、控制台、Git 历史、大批文档、更深入的评审和 20 种图 |
| **你的项目** | 一个 ZIP，下载后下次再附上 | 一个放在你文档旁边的文件夹 |

拿不准？先用 core。full 可以直接打开 core 的 ZIP，换过去什么都不会丢。

### Core：在聊天中

1. 从[最新发布](https://github.com/jonaskahn/plainstory/releases/latest)下载 `plainstory-core-<version>.zip`，不要解压。
2. 在应用的技能设置里添加它。
3. 附上笔记或描述你的想法，然后说 `使用 plainstory：开始写退款流程的规格`。

你会得到一个装着项目的 ZIP，每张图都有 SVG 和 PNG。在新的聊天里附上这个 ZIP，说 `继续` 即可。

### Full：配合编程助手

macOS 和 Linux：

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

使用 Node，通过 skills CLI：

```sh
npx skills add jonaskahn/plainstory -g
```

安装程序既不需要 Python 也不需要 Node，会询问要为哪些助手安装（Claude Code、Codex、Cursor 以及它找到的其他助手）。再次运行即可升级。技能需要 Python 3.10 或更高版本；控制台还需要 Node 24，`ps-start` 会在你同意后帮你安装。版本、分支和插件：[docs/install.md](docs/install.md)。

然后在存放文档的文件夹里打开你的编程助手，说：

```text
为退款流程开始写规格说明
```

`继续` 总会从项目当前的进度接着做。斜杠命令 `/ps-start`、`/ps-craft`、`/ps-ship`、`/ps-view`、`/ps-explain` 和 `/ps-continue` 作用相同。

## 五个技能

| 技能 | 它为你做什么 |
| --- | --- |
| `ps-start` | 查找或创建项目文件夹，采用你的里程碑或建议一套，并把每个请求交给负责的技能。 |
| `ps-craft` | 导入材料、进行 Discover、拆分范围、编写并评审功能、编写任务、记录问题、决策和变更，并绘制图示。 |
| `ps-ship` | 把已批准的功能和任务发布到 Jira、GitHub 或 GitLab，只在你要求时，先演练再等你同意。 |
| `ps-view` | 打开本地控制台：首页、带追溯页签的功能列表、每个功能，以及决策。 |
| `ps-explain` | 回答关于某一项的“是什么”“为什么”或“如果……会怎样”：现在到哪一步、接下来做什么、改动会影响什么。它不修改任何内容。 |

技术问题会用通俗的话讲清楚，并附上建议方案。你采纳，它就成为一项决策；你暂缓，它就保留为未决问题。

## 项目文件夹

```text
refund-portal/
├── project.yaml          # 名称、代号、设置、分组、里程碑
├── INDEX.md              # 工作看板和下一步（自动生成）
├── inputs/               # 你提供的内容：来源、素材、快照
├── analysis/             # 梳理出的理解：材料地图、想法简报
├── features/<group>/
│   └── FEAT-001.md       # 功能本身，任务写在其下的 ## Tasks
├── diagrams/             # FEAT-001.flow.svg 和 .png，以及它们的源数据
├── review/FEAT-001/      # 评审包和简报
├── questions/  decisions/  changes/
└── .metadata/            # 登记表、日志、生成的数据
```

它放在你的文档旁边，绝不放进代码仓库。使用 Git 时，每一步都会提交，设置了远程仓库时还会推送。

## 设置

| 设置 | 默认 | 你可以说 |
| --- | --- | --- |
| 评审深度 | `light`：一位批评型评审者 | `使用完整流程` |
| 流程 | `auto`：一直推进，直到需要你决定 | `每一步之前先问我` |
| 签核 | `optional`：你批准即可 | `要求正式签核` |
| 规格历史 | `shared`：提交并推送 | `规格只保存在本地` |
| 图示风格 | Field | `给我看看绘图风格` |

## 文档

[安装](docs/install.md) · [术语表](docs/glossary.md) · [约定](docs/conventions.md) ·
[安全](docs/security.md) · [来源](docs/sources.md) · [开发](docs/develop.md) ·
[维护](docs/maintaining.md) · [更新日志](CHANGELOG.md)

## 许可证

MIT。参见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
