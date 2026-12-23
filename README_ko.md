<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  코딩 에이전트를 위한 비즈니스 분석 스킬.<br />
  흩어진 메모를 팀이 만들 수 있는 기능으로 정리합니다. 먼저 여러분과 합의하고, 평범한 Markdown으로 보관합니다.
</p>

<p align="center">
  <a href="#왜-필요한가">왜</a> ·
  <a href="#언제-쓰면-좋은가">언제</a> ·
  <a href="#어디서-동작하나">어디서</a> ·
  <a href="#사용법">어떻게</a> ·
  <a href="#네-가지-스킬">스킬</a> ·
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="기존 방식: 아이디어, 회의와 채팅, 티켓, 만드는 사람의 추측, 리뷰에서 발견되는 빈틈, 재작업, 그리고 반복. Plainstory와 함께: 메모, Discover, 합의된 목적, 기준이 있는 기능, 여러분의 승인, 작업, 트래커 또는 Markdown." width="100%" />
</p>

## 데모

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

데모는 [Specwright](https://github.com/jonaskahn/specwright)로 녹화했습니다. Specwright는 Plainstory가 덜어 낸
원래의 더 큰 키트입니다. Plainstory는 그중 비즈니스 분석 부분을 남기고 개발자와 테스터 역할을 뺐습니다.

## 왜 필요한가

- **합의한 내용이 사라집니다.** 합의는 회의와 채팅 속에 있고, 티켓에는 요약만 남습니다.
  Plainstory는 모든 답변, 결정, 열린 질문을 파일에 기록합니다.
- **만드는 사람이 빈틈을 추측으로 채웁니다.** 여기서 기능은 누군가 만들기 전에 인수 기준, 예시가 붙은 규칙을
  갖추고, 열린 업무 질문이 하나도 없습니다.
- **무엇이 승인됐는지 아무도 모릅니다.** 여러분은 정확한 본문 그대로를 승인합니다. 이후의 수정은 변경으로
  표시되고, 모든 작업은 인수 기준까지 추적됩니다.

## 언제 쓰면 좋은가

- 아이디어, 메모, 문서, 티켓, 목업이 있고, 팀이 만들 수 있는 기능이 필요할 때.
- 제품에 변경이 필요하고, 스레드에 묻히지 않게 문서로 쓰고 리뷰하고 추적하고 싶을 때.
- 팀이 Jira, GitHub, GitLab으로 일하고, 거기에 올릴 항목을 작성해 주길 원할 때.
- 합의한 내용을 바탕으로 흐름, 기능 그룹, 계획을 그림으로 보고 싶을 때.

한 줄짜리 수정이나 코드 작성용은 아닙니다. Plainstory는 확정된 작업에서 멈춥니다.

## 어디서 동작하나

- **코딩 에이전트 안에서** (Claude Code, Codex, Cursor 그리고 설치 스크립트가 찾아내는 다른 에이전트),
  평소 말로 대화하는 네 가지 스킬로 동작합니다.
- **프로젝트 폴더 안에서.** 평범한 Markdown 폴더로, 문서 옆에 두며 코드 저장소 안에는 절대 두지 않습니다.
  Git이 있으면 모든 단계가 커밋됩니다.
- **여러분의 컴퓨터에서.** 콘솔은 `http://127.0.0.1:4173`에서 열리며, 트래커에 게시하지 않는 한 어디로도
  아무것도 보내지 않습니다.

## 사용법

### 설치

macOS 및 Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Node가 있다면 skills CLI로도 설치할 수 있습니다.

```sh
npx skills add jonaskahn/plainstory -g
```

설치 스크립트는 Python이나 Node 없이도 동작하며, 어떤 에이전트용으로 설치할지 묻습니다. 업그레이드하려면 다시
실행하면 됩니다. 스킬에는 Python 3.10 이상이 필요하고, 콘솔에는 Node 24도 필요합니다. 여러분이 승인하면
`ps-start`가 Node 설치를 제안합니다. 버전, 브랜치, 플러그인은 [docs/install.md](docs/install.md)를 참고하세요.

### 첫 세션

```text
환불 흐름에 대한 명세를 시작해 줘
```

`ps-start`가 프로젝트 폴더를 만들고 어떤 자료가 있는지 묻습니다. 이어서 `ps-craft`가 여러분과 아이디어를
함께 짚어 갑니다. 목적, 관련된 사람, 열린 질문을 몇 개씩 다루며, 각각에 제안 답변을 붙입니다. 여러분은 먼저
목적에 합의하고, 다음으로 기능과 마일스톤으로 나누는 방식에 합의합니다. 각 기능은 작성되고, 독립된 리뷰어가
점검하고, 여러분이 승인합니다. 그다음에 작업이 이어집니다.

### 자주 쓰는 말

| 이렇게 말하면 | 일어나는 일 |
| --- | --- |
| `계속해` | 프로젝트가 멈춘 곳부터 이어 가며, 여러분의 결정이 필요할 때까지 진행합니다. |
| `이 문서들을 가져와` | 자료를 묶음 단위로 읽고 자료 지도를 만듭니다. |
| `FEAT-001 승인해` | 여러분이 리뷰한 본문 그대로를 승인합니다. 다음으로 작업을 확정합니다. |
| `FEAT-001 변경: 30일 이내 환불 허용` | 그 자리에서 수정하거나, 이미 완료된 경우 변경 요청을 제안합니다. |
| `FEAT-001 그려 줘`, `환불 그룹 다이어그램 그려 줘` | 그림을 그립니다. 보관할지, 어디에 둘지는 여러분이 정합니다. |
| `m1에 뭐가 있어` | 마일스톤의 기능과 각 기능의 진행 상황을 보여 줍니다. |
| `콘솔 열어 줘` | 로컬 콘솔을 엽니다. 질문에 답하고, 승인하고, 작업을 확정할 수 있습니다. |
| `FEAT-001을 Jira에 게시해` | 드라이런을 보여 주고, 여러분이 다시 확인하면 게시합니다. |
| `Jira에서 상태 동기화해` | 요청할 때만 상태를 가져옵니다. |

슬래시 명령 `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-continue`도 같은 일을 합니다.
기술적인 우려는 권장 방식을 곁들여 쉬운 말로 설명합니다. 진행하기로 하면 결정이 되고, 보류하면 열린 질문으로
남습니다.

## 네 가지 스킬

| 스킬 | 해 주는 일 |
| --- | --- |
| `ps-start` | 프로젝트 폴더를 찾거나 새로 만들고, 마일스톤을 받거나 제안하며, 모든 요청을 담당 스킬로 넘깁니다. |
| `ps-craft` | 자료를 가져오고, Discover를 진행하고, 범위를 나누고, 기능을 작성하고 리뷰하며, 작업을 작성하고, 질문, 결정, 변경을 기록하고, 그림을 그립니다. |
| `ps-ship` | 승인된 기능과 작업을 Jira, GitHub, GitLab에 게시합니다. 요청할 때만, 드라이런과 여러분의 확인을 거친 뒤에 동작합니다. 요청하면 상태도 가져옵니다. |
| `ps-view` | 로컬 콘솔을 엽니다. 홈, 추적 탭이 있는 기능 목록, 각 기능 페이지, 결정 화면이 있습니다. |

## 프로젝트 폴더

```text
refund-portal/
├── project.yaml          # 이름, 키, 설정, 그룹, 마일스톤
├── INDEX.md              # 작업 보드와 다음 단계 (자동 생성)
├── inputs/               # 제공받은 것: 자료, 에셋, 스냅샷
├── analysis/             # 파악한 내용: 자료 지도, 아이디어 요약
├── features/<group>/
│   └── FEAT-001.md       # 기능 본문, 작업은 ## Tasks 아래
├── diagrams/             # FEAT-001.flow.svg 와 트래커용 PNG 사본
├── review/FEAT-001/      # 리뷰 자료 묶음과 브리프
├── questions/  decisions/  changes/
└── .metadata/            # 레지스트리, 로그, 생성된 데이터
```

각 단계는 커밋으로 끝나고, 원격 저장소가 설정되어 있으면 푸시까지 합니다.

## 설정

| 설정 | 기본값 | 이렇게 말하기 |
| --- | --- | --- |
| 리뷰 깊이 | `light`: 비평 리뷰어 한 명 | `프로세스를 전체로 해 줘` |
| 진행 방식 | `auto`: 여러분이 결정할 때까지 계속 진행 | `단계마다 먼저 물어봐 줘` |
| 공식 승인 | `optional`: 여러분의 승인으로 충분 | `공식 승인을 필수로 해 줘` |
| 명세 이력 | `shared`: 커밋하고 푸시 | `명세는 로컬에만 둬` |
| 다이어그램 스타일 | Field | `그림 스타일 보여 줘` |

## 문서

[설치](docs/install.md) · [용어집](docs/glossary.md) · [규칙](docs/conventions.md) ·
[보안](docs/security.md) · [출처](docs/sources.md) · [개발](docs/develop.md) ·
[변경 내역](CHANGELOG.md)

## 라이선스

MIT. [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 참고하세요.
