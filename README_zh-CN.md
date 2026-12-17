<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  为你的编码智能体准备的业务分析技能。<br />
  把零散的笔记整理成清晰的功能、任务、决策和图表，全部以纯 Markdown 保存。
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

> **Plainstory 是 [specwright](https://github.com/jonaskahn/specwright) 的精简版，专注于业务分析。**
> specwright 还包含开发和测试角色，Plainstory 把它们去掉，只保留 BA 的工作：
> 你来梳理功能，和团队达成一致，再交给问题跟踪系统。

## 安装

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

安装脚本不依赖 Python 或 Node。它会询问要为哪些智能体安装，默认安装到所有项目；
如果只想装在当前项目，加上 `--project`（Windows 上是 `-Project`）。再次运行即可升级。
指定版本、分支以及 Claude Code 插件的用法见 [docs/install.md](docs/install.md)。

**运行这些技能**需要 Python 3.10 或更高版本（只用标准库），Git 可选。
控制台需要 Node 24 或更高版本，`ps-start` 会在你批准方案后帮你安装。

## 四个技能

它们按顺序使用，但你随时可以回到前面的步骤。

| 技能 | 它能帮你做什么 |
| --- | --- |
| `ps-start` | 找到项目文件夹，或新建一个；接收你的里程碑，也可以帮你拟一套；并告诉你下一步该做什么。说一声 `continue`，就从项目当前的进度继续。 |
| `ps-craft` | 导入笔记、文档和工单，与你确认项目目的，再拆分成带验收标准的功能。已验收的功能会生成对应的任务。待定的事项记为问题，已做出的选择记为决策，对已完成工作的改动则记为变更请求。 |
| `ps-ship` | 只在你开口时，把已验收的功能和任务发布到 Jira、GitHub 或 GitLab。发布前先做一次试运行，并再次等你确认。需要时也可以把状态同步回来。 |
| `ps-view` | 在 `http://127.0.0.1:4173` 打开本地控制台：首页、带追溯标签页的功能列表、单个功能页以及决策页。你可以在这里回答问题、验收功能、确认任务。 |

技术上的顾虑会用通俗的话讲清楚，并附上建议的做法和理由。由你拍板：同意就记成一条决策，
先搁置就保留为待解决的问题。

## 一次完整的对话

打开你的代码仓库，对编码智能体说：

```text
为退款流程开始写规格说明
```

然后继续用日常的话交流：

```text
导入这些文档
继续
验收 FEAT-001
修改 FEAT-001：允许 30 天内退款
打开控制台
把 FEAT-001 发布到 Jira
从 Jira 同步状态
```

斜杠命令 `/ps-start`、`/ps-craft`、`/ps-ship`、`/ps-view` 和 `/ps-continue` 效果相同。

## 与问题跟踪系统配合

- **发布**前一定先给你看试运行结果，等你确认后才会执行。
- **图表**以 SVG 绘制。发布前每张图都会生成一份 PNG：在 Jira 里作为附件上传，
  其他平台则列出清单，由你自行上传。
- **状态**只在你要求时才会同步回来。遇到无法映射的跟踪系统状态，只会问你一次，
  并保存在 `project.yaml` 的 `tracker.status_map` 下。
- **发布之后的改动**：尚未完成的条目会在下次发布时原地更新；已经完成的条目则会拟一份变更请求，
  只有在你同意后才会创建，并与功能双向关联。

## 项目文件夹

一个项目对应一个普通文件夹。项目名称由你来定，文件夹名取其小写形式，单词之间用 `-` 连接
（名为 “Refund Portal” 的项目对应 `refund-portal/`）：

```text
<your-project>/
├── project.yaml          # 名称、项目代号、设置、分组、里程碑
├── INDEX.md              # 工作看板和后续步骤（自动生成）
├── GUIDE.md              # 如何阅读这个文件夹
├── inputs/               # 你提供的内容：来源、素材、快照
├── analysis/             # 分析所得：材料地图、想法
├── features/<group>/
│   └── FEAT-001.md       # 功能本身，其任务写在 ## Tasks 下
├── diagrams/             # FEAT-001.flow.svg 和 FEAT-001.flow.png
├── review/FEAT-001/      # 评审资料包和简报
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # 登记表、日志、生成的数据
```

你的个人设置保存在 `~/.plainstory`。每个步骤结束时都会提交一次，设置了远程仓库则会同时推送。
想改变这一行为，可以说“只在本地保存规格说明”或“让流程轻量一点”。

## 文档

[安装](docs/install.md) · [术语表](docs/glossary.md) · [约定](docs/conventions.md) ·
[安全](docs/security.md) · [来源](docs/sources.md) · [更新日志](CHANGELOG.md)

## 参与 Plainstory 开发

```sh
make lint      # 格式检查、Ruff、源码与打包检查
make test      # 单元测试和技能库测试
make console   # 控制台的类型检查和测试（Node 24）
```

共享代码位于 `skills/_shared/`，由 `make format` 复制到各个技能中。

## 许可证

MIT。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
