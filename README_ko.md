<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  흩어진 메모를 팀이 만들 수 있는 기능으로 바꿉니다. 먼저 당신과 합의한 뒤에.<br />
  코딩 에이전트나 AI 채팅에서 쓰는 비즈니스 분석, 모두 일반 Markdown으로 남습니다.
</p>

<p align="center">
  <a href="#사용-사례">사용 사례</a> ·
  <a href="#시작하기">시작하기</a> ·
  <a href="#다섯-가지-스킬">스킬</a> ·
  <a href="#프로젝트-폴더">프로젝트 폴더</a> ·
  <a href="docs/install.md">문서</a>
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="언제: 아이디어를 기능으로 다듬어야 할 때, 변경을 기록하고 추적해야 할 때, 팀이 Jira, GitHub, GitLab으로 일할 때. 왜: 모든 결정이 파일에 남고, 열린 질문 위에서는 아무것도 만들지 않으며, 출시될 문구 그대로를 당신이 승인합니다. 어떻게: 메모 공유, Discover, 목적 합의, 작성과 리뷰, 문구 승인, 작업 전달." width="100%" />
</p>

당신은 말하기만 하면 됩니다. Plainstory가 듣고, 필요한 질문을 하고, 모두 기록합니다. 결정은 여전히 당신의 몫입니다. 당신이 정확한 문구를 승인하기 전에는 아무것도 확정되지 않습니다.

## 사용 사례

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="네 가지 시작 방법. 새 아이디어 다듬기: 환불 스펙 작성을 시작해 줘라고 말하기. 문서 이해하기: 이 폴더를 가져와 줘라고 말하기. 합의한 내용 바꾸기: FEAT-004 변경, 환불은 30일까지라고 말하기. 팀에 일 넘기기: FEAT-004를 Jira에 게시해 줘라고 말하기." width="100%" />
</p>

### 새 아이디어 다듬기

대략적인 아이디어와 마감일이 있을 때. `환불 흐름 스펙 작성을 시작해 줘`라고 말하세요. Plainstory가 목적, 관련된 사람, 아직 모르는 것을 몇 가지씩 묻고, 질문마다 제안 답변을 붙입니다. 목적과 마일스톤 구분에 합의하면, 각 기능을 인수 기준과 함께 쓰고 당신에게 오기 전에 리뷰를 거칩니다.

**얻는 것:** 팀이 추측 없이 만들 수 있는 기능과, 각 기준으로 거슬러 올라가는 작업.

### 문서 더미 이해하기

스펙, 티켓, 이메일, 목업이 여러 폴더에 흩어져 있을 때. `이 폴더를 가져와 줘`라고 말하세요. Plainstory가 묶음 단위로 읽고, 민감 정보를 검사하고, 무엇을 말하는지, 어디서 일치하고 어디서 충돌하는지 지도를 만듭니다. 충돌은 당신에게 묻는 질문이 되며, 몰래 한쪽을 고르지 않습니다.

**얻는 것:** 자료 전체를 보여 주는 그림과, 기능 속 모든 주장에 달린 출처.

### 합의한 내용 바꾸기

환불 기간이 14일에서 30일로 바뀌었을 때. `FEAT-004 변경: 환불은 30일까지`라고 말하세요. Plainstory가 기능이 어디까지 왔는지 확인합니다. 아직 끝나지 않았다면 그 자리에서 고치고, 이미 끝났다면 변경 요청을 제안해 당신이 동의할 때 엽니다. 하나의 변경이 관련된 모든 기능에 닿고, 승인은 한 번이면 됩니다.

**얻는 것:** 무엇이, 왜 바뀌었고, 언제 승인했는지에 대한 분명한 기록.

### 팀에 일 넘기기

팀이 Jira, GitHub, GitLab으로 일할 때. `FEAT-004를 Jira에 게시해 줘`라고 말하세요. Plainstory가 먼저 시험 실행을 보여 주고, 당신이 다시 동의하기 전에는 아무것도 쓰지 않습니다. 나중에 `Jira에서 상태 동기화해 줘`라고 하면 상태를 가져옵니다.

**얻는 것:** 승인된 문구로 작성되고 기능과 연결된 트래커 항목.

### 그림으로 보기

흐름은 눈에 보일 때 합의하기 쉽습니다. `FEAT-004를 그려 줘` 또는 `환불 그룹 다이어그램을 그려 줘`라고 말하세요. Plainstory가 합의된 문구로, 당신이 고른 스타일로 그리고, 저장할지와 어디에 둘지 묻습니다.

**얻는 것:** 남기기로 한 그림마다 깔끔한 SVG와 PNG. 문서, 슬라이드, 티켓에 바로 쓸 수 있습니다.

### 브라우저에서 리뷰하고 승인하기

`콘솔 열어 줘`라고 말하세요. 로컬 페이지에서 모든 기능, 추적 정보, 미결 결정을 볼 수 있습니다. 그곳에서 질문에 답하고, 기능을 수락하고, 작업을 확정할 수 있습니다. 어떤 것도 당신의 컴퓨터를 벗어나지 않습니다.

## 시작하기

Plainstory에는 두 가지 에디션이 있습니다. 규칙도, 만들어 내는 파일도 같습니다.

|  | Core | Full |
| --- | --- | --- |
| **쓰는 곳** | 채팅: Claude, ChatGPT, Gemini | 코딩 에이전트: Claude Code, Codex, Cursor 등 |
| **구성** | 업로드하는 ZIP에 담긴 작은 스킬 하나 | 명령 한 번으로 설치하는 다섯 가지 스킬 |
| **하는 일** | 자료 읽기, 질문, 나누기, 작성, 리뷰, 작업 목록, 변경 처리, 설명, 그림 | 같은 일에 더해 Jira·GitHub·GitLab, 콘솔, Git 이력, 대량의 문서, 더 깊은 리뷰, 20가지 그림 유형 |
| **프로젝트** | 내려받아 다음에 다시 첨부하는 ZIP | 문서 옆에 있는 폴더 |

잘 모르겠다면 core로 시작하세요. full은 core의 ZIP을 그대로 열기 때문에 옮겨 가도 잃는 것이 없습니다.

### Core: 채팅에서

1. [최신 릴리스](https://github.com/jonaskahn/plainstory/releases/latest)에서 `plainstory-core-<version>.zip`을 내려받습니다. 압축은 풀지 마세요.
2. 앱의 스킬 설정에서 추가합니다.
3. 메모를 첨부하거나 아이디어를 설명하고 `plainstory를 사용해서 환불 흐름의 스펙을 시작해 줘`라고 말합니다.

프로젝트는 ZIP으로, 그림은 각각 SVG와 PNG로 받습니다. 새 채팅에서는 그 ZIP을 첨부하고 `계속`이라고 말하세요.

### Full: 코딩 에이전트와 함께

macOS와 Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows(PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Node가 있다면 skills CLI로:

```sh
npx skills add jonaskahn/plainstory -g
```

설치 프로그램은 Python도 Node도 필요 없고, 어떤 에이전트에 설치할지 묻습니다(Claude Code, Codex, Cursor 등 찾은 것들). 업그레이드는 다시 실행하면 됩니다. 스킬에는 Python 3.10 이상이 필요하고, 콘솔에는 Node 24도 필요하며 `ps-start`가 당신의 승인을 받아 설치를 제안합니다. 버전, 브랜치, 플러그인: [docs/install.md](docs/install.md).

그다음 문서가 있는 폴더에서 코딩 에이전트를 열고 이렇게 말하세요:

```text
환불 흐름 스펙 작성을 시작해 줘
```

`계속해`라고 하면 언제든 프로젝트의 현재 지점부터 이어 갑니다. 슬래시 명령 `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain`, `/ps-continue`도 같은 일을 합니다.

## 다섯 가지 스킬

| 스킬 | 당신을 위해 하는 일 |
| --- | --- |
| `ps-start` | 프로젝트 폴더를 찾거나 만들고, 당신의 마일스톤을 쓰거나 제안하며, 각 요청을 담당 스킬로 보냅니다. |
| `ps-craft` | 자료를 가져오고, Discover를 진행하고, 범위를 나누고, 기능을 쓰고 리뷰하고, 작업을 쓰고, 질문·결정·변경을 기록하고, 그림을 그립니다. |
| `ps-ship` | 승인된 기능과 작업을 Jira, GitHub, GitLab에 게시합니다. 요청할 때만, 시험 실행과 당신의 동의 후에. |
| `ps-view` | 로컬 콘솔을 엽니다: 홈, 추적 탭이 있는 기능 목록, 각 기능, 결정. |
| `ps-explain` | 한 항목에 대한 무엇, 왜, 만약에 답합니다: 지금 어디에 있는지, 다음에 할 일, 변경이 닿는 범위. 아무것도 바꾸지 않습니다. |

기술적인 문제는 쉬운 말과 제안하는 방법으로 설명됩니다. 그대로 가면 결정이 되고, 미루면 열린 질문으로 남습니다.

## 프로젝트 폴더

```text
refund-portal/
├── project.yaml          # 이름, 키, 설정, 그룹, 마일스톤
├── INDEX.md              # 작업 보드와 다음 단계(자동 생성)
├── inputs/               # 당신이 준 것: 소스, 에셋, 스냅숏
├── analysis/             # 파악한 것: 자료 지도, 아이디어 브리프
├── features/<group>/
│   └── FEAT-001.md       # 기능, 그 아래 ## Tasks에 작업
├── diagrams/             # FEAT-001.flow.svg와 .png, 그리고 그 원본 데이터
├── review/FEAT-001/      # 리뷰 묶음과 브리프
├── questions/  decisions/  changes/
└── .metadata/            # 레지스트리, 로그, 생성 데이터
```

문서 바로 옆에 두며, 코드 저장소 안에는 절대 두지 않습니다. Git이 있으면 단계마다 커밋되고, 원격이 설정되어 있으면 푸시됩니다.

## 설정

| 설정 | 기본값 | 이렇게 말하기 |
| --- | --- | --- |
| 리뷰 깊이 | `light`: 비평 리뷰어 한 명 | `전체 프로세스로 해 줘` |
| 진행 방식 | `auto`: 당신의 결정이 필요할 때까지 진행 | `단계마다 먼저 물어봐 줘` |
| 승인 | `optional`: 당신의 승인으로 충분 | `공식 승인을 요구해 줘` |
| 스펙 이력 | `shared`: 커밋하고 푸시 | `스펙은 로컬에만 둬 줘` |
| 다이어그램 스타일 | Field | `그리기 스타일 보여 줘` |

## 문서

[설치](docs/install.md) · [용어집](docs/glossary.md) · [규칙](docs/conventions.md) ·
[보안](docs/security.md) · [출처](docs/sources.md) · [개발](docs/develop.md) ·
[유지 관리](docs/maintaining.md) · [변경 기록](CHANGELOG.md)

## 라이선스

MIT. [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 참고하세요.
