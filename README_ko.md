<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  코딩 에이전트를 위한 비즈니스 분석 스킬.<br />
  흩어진 메모를 명확한 기능, 작업, 결정, 다이어그램으로 정리하고, 모두 평범한 Markdown으로 보관합니다.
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

> **Plainstory는 비즈니스 분석에 집중한 [specwright](https://github.com/jonaskahn/specwright)의 경량 버전입니다.**
> specwright에는 개발자와 테스터 역할도 들어 있지만, Plainstory는 이를 덜어내고 BA 업무만 남겼습니다.
> 기능을 다듬고, 팀과 합의한 뒤, 트래커로 넘기는 일까지가 여러분의 몫입니다.

## 설치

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

설치 스크립트는 Python이나 Node 없이도 동작합니다. 어떤 에이전트용으로 설치할지 묻고, 기본값은 모든 프로젝트에
설치하는 것입니다. 현재 프로젝트에만 설치하려면 `--project`(Windows에서는 `-Project`)를 붙이세요.
업그레이드하려면 다시 실행하면 됩니다. 특정 버전, 브랜치, Claude Code 플러그인은
[docs/install.md](docs/install.md)를 참고하세요.

**스킬을 실행하려면** Python 3.10 이상(표준 라이브러리만 사용)이 필요합니다. Git은 선택 사항입니다.
콘솔에는 Node 24 이상이 필요하며, 계획을 승인하면 `ps-start`가 설치를 제안합니다.

## 네 가지 스킬

순서대로 진행하지만, 언제든 앞 단계로 돌아갈 수 있습니다.

| 스킬 | 해 주는 일 |
| --- | --- |
| `ps-start` | 프로젝트 폴더를 찾거나 새로 만들고, 마일스톤을 받거나 제안하며, 다음 단계를 알려 줍니다. `continue`라고 하면 프로젝트가 멈춘 곳부터 이어 갑니다. |
| `ps-craft` | 메모, 문서, 티켓을 가져와 목적을 함께 확인한 뒤, 인수 기준이 담긴 기능으로 나눕니다. 승인된 기능에는 작업이 붙습니다. 열린 사항은 질문이 되고, 선택은 결정이 되며, 완료된 작업에 대한 변경은 변경 요청이 됩니다. |
| `ps-ship` | 승인된 기능과 작업을 Jira, GitHub, GitLab에 게시합니다. 요청할 때만 동작하며, 드라이런을 보여 주고 다시 한번 확인을 받습니다. 요청하면 상태도 가져옵니다. |
| `ps-view` | `http://127.0.0.1:4173`에서 로컬 콘솔을 엽니다. 홈, 추적 탭이 있는 기능 목록, 각 기능 페이지, 결정 화면이 있으며, 여기서 질문에 답하고 기능을 승인하고 작업을 확정할 수 있습니다. |

기술적인 우려는 권장 방식과 그 이유를 곁들여 쉬운 말로 설명합니다. 결정은 여러분이 합니다.
진행하기로 하면 결정으로 기록되고, 보류하면 열린 질문으로 남습니다.

## 세션 예시

저장소를 열고 코딩 에이전트에게 이렇게 요청하세요.

```text
환불 흐름에 대한 명세를 시작해 줘
```

그다음은 평소 말투로 계속 이어 가면 됩니다.

```text
이 문서들을 가져와
계속해
FEAT-001 승인해
FEAT-001 변경: 30일 이내 환불 허용
콘솔 열어 줘
FEAT-001을 Jira에 게시해
Jira에서 상태 동기화해
```

슬래시 명령 `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-continue`도 같은 일을 합니다.

## 트래커와 함께 쓰기

- **게시**할 때는 항상 드라이런을 먼저 보여 주고, 여러분의 확인을 기다립니다.
- **다이어그램**은 SVG로 그려집니다. 게시 전에 각각 PNG 사본이 만들어지며, Jira에서는 첨부되고
  다른 곳에서는 목록으로 안내되니 직접 업로드하면 됩니다.
- **상태**는 요청할 때만 가져옵니다. 키트가 매핑하지 못하는 트래커 상태는 한 번만 묻고,
  `project.yaml`의 `tracker.status_map`에 저장합니다.
- **게시 후 변경**: 아직 끝나지 않은 항목은 다음 게시 때 그 자리에서 업데이트됩니다. 이미 끝난 항목은
  변경 요청이 제안되며, 여러분이 동의해야만 열리고 기능과 양방향으로 연결됩니다.

## 프로젝트 폴더

프로젝트 하나는 평범한 폴더 하나입니다. 프로젝트 이름은 여러분이 정하고, 폴더 이름은 이를 소문자로 바꿔
단어를 `-`로 이은 것입니다("Refund Portal"이라는 프로젝트는 `refund-portal/`에 들어갑니다).

```text
<your-project>/
├── project.yaml          # 이름, 키, 설정, 그룹, 마일스톤
├── INDEX.md              # 작업 보드와 다음 단계 (자동 생성)
├── GUIDE.md              # 이 폴더를 읽는 방법
├── inputs/               # 제공받은 것: 자료, 에셋, 스냅샷
├── analysis/             # 파악한 내용: 자료 지도, 아이디어
├── features/<group>/
│   └── FEAT-001.md       # 기능 본문, 작업은 ## Tasks 아래
├── diagrams/             # FEAT-001.flow.svg 와 FEAT-001.flow.png
├── review/FEAT-001/      # 리뷰 자료 묶음과 브리프
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # 레지스트리, 로그, 생성된 데이터
```

개인 설정은 `~/.plainstory`에 있습니다. 각 단계는 커밋으로 끝나고, 원격 저장소가 설정되어 있으면 푸시까지 합니다.
이를 바꾸려면 `명세는 로컬에만 둬` 또는 `프로세스를 가볍게 해 줘`라고 말하세요.

## 문서

[설치](docs/install.md) · [용어집](docs/glossary.md) · [규칙](docs/conventions.md) ·
[보안](docs/security.md) · [출처](docs/sources.md) · [변경 내역](CHANGELOG.md)

## Plainstory 개발에 참여하기

```sh
make lint      # 포맷 검사, Ruff, 소스 및 번들 점검
make test      # 단위 테스트와 스킬 라이브러리 테스트
make console   # 콘솔 타입 검사와 테스트 (Node 24)
```

공용 코드는 `skills/_shared/`에 있으며, `make format`이 각 스킬로 복사합니다.

## 라이선스

MIT. [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 참고하세요.
