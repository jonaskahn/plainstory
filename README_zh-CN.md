<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  为你的编码智能体准备的业务分析技能。<br />
  从原始笔记到团队可以动手构建的功能，先与你确认，再以纯 Markdown 保存。
</p>

<p align="center">
  <a href="#为什么">为什么</a> ·
  <a href="#何时使用">何时</a> ·
  <a href="#在哪里运行">在哪里</a> ·
  <a href="#如何使用">如何使用</a> ·
  <a href="#四个技能">技能</a> ·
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="传统做法：一个想法，会议和聊天，一张工单，开发者靠猜，评审发现缺口，返工，然后再来一遍。使用 Plainstory：笔记，Discover，确认目的，带验收标准的功能，你来验收，任务，问题跟踪系统或 Markdown。" width="100%" />
</p>

## 演示

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

演示视频是用 [Specwright](https://github.com/jonaskahn/specwright) 录制的，Plainstory 正是从这个更大的工具包精简而来。
Plainstory 保留了其中的业务分析部分，去掉了开发和测试角色。

## 为什么

- **达成的共识会丢失。** 它们散落在会议和聊天里，工单上只留下一段摘要。
  Plainstory 把每个回答、决策和待解决的问题都写进文件。
- **开发者只能去猜缺口。** 在这里，一个功能在开工之前就有验收标准、带示例的规则，
  并且没有悬而未决的业务问题。
- **没人说得清到底验收了什么。** 你验收的是确切的文本。之后的修改会显示为变更，
  每个任务都能追溯到一条验收标准。

## 何时使用

- 你有一个想法、笔记、文档、工单或原型图，需要整理成团队可以构建的功能。
- 产品需要改动，你希望它被写下来、经过评审并可追溯，而不是淹没在某个讨论串里。
- 你的团队使用 Jira、GitHub 或 GitLab，希望条目按它们的要求写好。
- 你想根据已达成的共识，画出一个流程、一组功能或一份计划的图。

不适合一行代码就能解决的修复，也不负责写代码：Plainstory 止步于已确认的任务。

## 在哪里运行

- **在你的编码智能体里**（Claude Code、Codex、Cursor，以及安装程序能找到的其他智能体），
  以四个技能的形式出现，你用日常的话和它们交流。
- **在一个项目文件夹里**，全是纯 Markdown，放在你的文档旁边，绝不放进代码仓库。
  使用 Git 时，每一步都会提交。
- **在你自己的电脑上。** 控制台在 `http://127.0.0.1:4173` 打开，除非你发布到问题跟踪系统，
  否则不会向任何地方发送数据。

## 如何使用

### 安装

macOS 和 Linux：

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

已安装 Node 的话，也可以通过 skills CLI 安装：

```sh
npx skills add jonaskahn/plainstory -g
```

安装脚本不依赖 Python 或 Node，会询问要为哪些智能体安装。再次运行即可升级。
技能需要 Python 3.10 或更高版本；控制台还需要 Node 24，`ps-start` 会在你同意后帮你安装。
版本、分支和插件见 [docs/install.md](docs/install.md)。

### 第一次对话

```text
为退款流程开始写规格说明
```

`ps-start` 会创建项目文件夹，并询问你手上有哪些材料。接着 `ps-craft` 和你一起把想法梳理清楚：
目的、相关的人和待解决的问题，每次几个，每个都附带一个建议答案。你先确认目的，再确认如何拆分成功能和里程碑。
每个功能都会被写出来，由一位独立的评审者检查，再由你验收；随后生成它的任务。

### 常用说法

| 你说 | 会发生什么 |
| --- | --- |
| `继续` | 从项目当前的进度接着做，一直做到需要你拍板为止。 |
| `导入这些文档` | 分批读取材料，并为它们建立一张地图。 |
| `验收 FEAT-001` | 验收你评审过的确切文本；接下来确认它的任务。 |
| `修改 FEAT-001：允许 30 天内退款` | 直接原地修改；如果它已经完成，则提出一份变更请求。 |
| `画出 FEAT-001`、`给退款分组画个图` | 为它画一张图；是否保留、放在哪里由你决定。 |
| `m1 里有什么` | 列出该里程碑的功能以及每个功能的进度。 |
| `打开控制台` | 打开本地控制台：回答问题、验收、确认任务。 |
| `把 FEAT-001 发布到 Jira` | 先展示试运行结果，等你再次同意后才发布。 |
| `从 Jira 同步状态` | 把状态拉回来，只在你要求时进行。 |

斜杠命令 `/ps-start`、`/ps-craft`、`/ps-ship`、`/ps-view` 和 `/ps-continue` 效果相同。
技术上的顾虑会用通俗的话讲清楚，并附上建议的做法：同意就记成一条决策，先搁置就保留为待解决的问题。

## 四个技能

| 技能 | 它能帮你做什么 |
| --- | --- |
| `ps-start` | 找到或新建项目文件夹，接收你的里程碑或帮你拟一套，并把每个请求交给负责它的技能。 |
| `ps-craft` | 导入材料，执行 Discover，拆分范围，编写并评审功能，编写它们的任务，记录问题、决策和变更，并绘制图表。 |
| `ps-ship` | 只在你开口时，把已验收的功能和任务发布到 Jira、GitHub 或 GitLab，发布前先试运行并等你同意。需要时把状态同步回来。 |
| `ps-view` | 打开本地控制台：首页、带追溯标签页的功能列表、单个功能页以及决策页。 |

## 项目文件夹

```text
refund-portal/
├── project.yaml          # 名称、项目代号、设置、分组、里程碑
├── INDEX.md              # 工作看板和后续步骤（自动生成）
├── inputs/               # 你提供的内容：来源、素材、快照
├── analysis/             # 分析所得：材料地图、想法简报
├── features/<group>/
│   └── FEAT-001.md       # 功能本身，其任务写在 ## Tasks 下
├── diagrams/             # FEAT-001.flow.svg，以及给问题跟踪系统用的 PNG 副本
├── review/FEAT-001/      # 评审资料包和简报
├── questions/  decisions/  changes/
└── .metadata/            # 登记表、日志、生成的数据
```

每个步骤结束时都会提交一次，设置了远程仓库则会同时推送。

## 设置

| 设置 | 默认值 | 这样说 |
| --- | --- | --- |
| 评审深度 | `light`：一位挑错的评审者 | `让流程完整一点` |
| 流程 | `auto`：一直运行到需要你做决定 | `每一步之前先问我` |
| 签批 | `optional`：你验收即可 | `要求正式签批` |
| 规格说明历史 | `shared`：提交并推送 | `只在本地保存规格说明` |
| 图表风格 | Field | `给我看看有哪些绘图风格` |

## 文档

[安装](docs/install.md) · [术语表](docs/glossary.md) · [约定](docs/conventions.md) ·
[安全](docs/security.md) · [来源](docs/sources.md) · [开发](docs/develop.md) ·
[更新日志](CHANGELOG.md)

## 许可证

MIT。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
