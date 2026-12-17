<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  コーディングエージェントのためのビジネス分析スキル。<br />
  バラバラのメモを、わかりやすい機能・タスク・決定事項・図にまとめ、すべてプレーンな Markdown で残します。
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

> **Plainstory は、ビジネス分析に絞った [specwright](https://github.com/jonaskahn/specwright) の軽量版です。**
> specwright には開発者とテスターの役割も含まれますが、Plainstory はそれらを外し、BA の仕事だけを残しています。
> 機能を練り上げ、チームと合意し、トラッカーへ引き渡すところまでがあなたの役目です。

## インストール

macOS と Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Node をお使いなら、skills CLI でも入れられます。

```sh
npx skills add jonaskahn/plainstory -g
```

インストーラーに Python も Node も必要ありません。どのエージェント向けに入れるかを尋ね、標準ではすべてのプロジェクト向けに
インストールします。今のプロジェクトだけに入れたいときは `--project`（Windows では `-Project`）を付けてください。
もう一度実行すればアップグレードできます。バージョン固定、ブランチ指定、Claude Code プラグインについては
[docs/install.md](docs/install.md) をご覧ください。

**スキルの実行には** Python 3.10 以降（標準ライブラリのみ）が必要です。Git は任意です。
コンソールには Node 24 以降が必要で、計画を承認すると `ps-start` がインストールを提案します。

## 4 つのスキル

順番に使いますが、いつでも前の手順に戻れます。

| スキル | できること |
| --- | --- |
| `ps-start` | プロジェクトフォルダーを見つける、または新しく作り、マイルストーンを受け取る（案の提示も可）、そして次の一歩を伝えます。`continue` と言えば、プロジェクトの続きから再開します。 |
| `ps-craft` | メモ、ドキュメント、チケットを取り込み、目的をあなたと確認したうえで、受け入れ基準つきの機能に分けます。承認された機能にはタスクが付きます。未解決の点は質問に、選択は決定事項に、完了済みの作業への変更は変更依頼になります。 |
| `ps-ship` | 承認済みの機能とタスクを Jira、GitHub、GitLab に公開します。実行するのはあなたが頼んだときだけで、事前にドライランを見せ、改めて確認を取ります。頼まれればステータスも取り込みます。 |
| `ps-view` | `http://127.0.0.1:4173` でローカルコンソールを開きます。ホーム、トレースタブ付きの機能一覧、各機能のページ、決定事項が見られ、質問への回答、機能の承認、タスクの確定もここでできます。 |

技術的な懸念は、おすすめの進め方とその理由を添えて、やさしい言葉で説明します。決めるのはあなたです。
進めると決定事項になり、保留にすると未解決の質問のまま残ります。

## セッションの例

リポジトリを開いて、コーディングエージェントにこう頼みます。

```text
返金フローの仕様を作り始めて
```

あとは普段の言葉で話し続けるだけです。

```text
これらのドキュメントを取り込んで
続けて
FEAT-001 を承認して
FEAT-001 を変更: 30 日以内の返金を認める
コンソールを開いて
FEAT-001 を Jira に公開して
Jira からステータスを同期して
```

スラッシュコマンドの `/ps-start`、`/ps-craft`、`/ps-ship`、`/ps-view`、`/ps-continue` でも同じことができます。

## トラッカーとの連携

- **公開**の前には必ずドライランを表示し、あなたの承認を待ちます。
- **図**は SVG で描かれます。公開前に、それぞれの PNG コピーが作られ、Jira では添付され、
  それ以外では一覧が示されるので、ご自身でアップロードしてください。
- **ステータス**は、あなたが求めたときだけ取り込まれます。対応づけられないトラッカーのステータスは一度だけ尋ね、
  `project.yaml` の `tracker.status_map` に保存します。
- **公開後の変更**：完了していない項目は、次回の公開時にその場で更新されます。完了済みの項目には変更依頼が
  提案され、あなたが了承したときだけ作成されて、機能と相互にリンクされます。

## プロジェクトフォルダー

1 つのプロジェクトは 1 つの普通のフォルダーです。プロジェクト名はあなたが決め、フォルダー名はそれを小文字にして
単語を `-` でつないだものになります（「Refund Portal」というプロジェクトは `refund-portal/` に入ります）。

```text
<your-project>/
├── project.yaml          # 名前、キー、設定、グループ、マイルストーン
├── INDEX.md              # 作業ボードと次のステップ（自動生成）
├── GUIDE.md              # このフォルダーの読み方
├── inputs/               # 渡されたもの：資料、アセット、スナップショット
├── analysis/             # わかったこと：資料マップ、アイデア
├── features/<group>/
│   └── FEAT-001.md       # 機能本体。タスクは ## Tasks の下
├── diagrams/             # FEAT-001.flow.svg と FEAT-001.flow.png
├── review/FEAT-001/      # レビュー用パックとブリーフ
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # レジストリ、ログ、生成データ
```

個人の設定は `~/.plainstory` にあります。各ステップはコミットで終わり、リモートが設定されていればプッシュも行います。
変えたいときは「仕様はローカルだけに置いて」「進め方を軽くして」と伝えてください。

## ドキュメント

[インストール](docs/install.md) · [用語集](docs/glossary.md) · [規約](docs/conventions.md) ·
[セキュリティ](docs/security.md) · [情報源](docs/sources.md) · [変更履歴](CHANGELOG.md)

## Plainstory の開発

```sh
make lint      # フォーマット確認、Ruff、ソースとバンドルのチェック
make test      # ユニットテストとスキルライブラリのテスト
make console   # コンソールの型チェックとテスト (Node 24)
```

共有コードは `skills/_shared/` にあり、`make format` で各スキルにコピーされます。

## ライセンス

MIT。[LICENSE](LICENSE) と [NOTICE](NOTICE) をご覧ください。
