# jflow 설계: 세 버전, 원칙, 엔진에 묶이지 않는 모양

어느 회사의 모델과 도구로도 jflow를 돌릴 수 있게 고치기 위한 참고 문서다. 세 부분을 일부러 나눠 적는다.

1. **분석**: jflow 세 버전이 무엇인지. 코드에서 잰 것이다.
2. **원칙**: 사용자가 중요하다고 정한 것과 그 출처. 정해진 것이다.
3. **엔진에 묶이지 않는 모양**: 2026-12-22에 원칙을 따라 만든 것. 사용자가 없는 동안 "물어볼 것은 권고대로"
   라는 말에 따라 정한 제안이다. 사용자가 보기 전까지는 확정이 아니다.

영어판은 `jflow-design.md`다.

## 1. 분석

| | 원래 jflow (`main`, `harness/jflow/`) | jflow3 (`main`, `harness/jflow3/`) | 이번 변경 전 jflow (`from-zero-base`) |
|---|---|---|---|
| 일을 누가 진행하나 | cron이 1분마다 돌리는 전달 스크립트. 규칙 표(`flow.json`)를 따름 | chief 세션. 카드를 따름 | chief 세션. 카드를 따름 |
| 코드 | 약 8,000줄: `deliver.py` 2,363, `jflow` 1,512, `jflowledger.py` 1,705, 훅 6개 1,274, `status.py` 322 | 160줄 (`jflow3-clone`) | 약 970줄: `jflow.py` 500과 도움 파일 3개 |
| 카드와 문서 | 역할 카드 8장(약 440줄), 문서 8개(약 900줄) | 카드 4장 570줄 (chief 398) | 역할 카드 5장, 흐름 카드 2장, 약 1,160줄 (chief 565) |
| ledger | 잠금 아래 쓰는 곳이 하나(`jflowledger.commit`). 줄마다 종류별로 검사. 키로 재시도해도 중복 없음 | 세션이 셸 한 줄로 직접 붙임 | jflow3과 같음. `jflow`는 관문(`submit`, `check-exit`, `export`)만 검사 |
| 다른 회사 모델 | 요청마다 `codex exec`로 GPT 리뷰(`gpt_run.py`), Claude 리뷰와 나란히 | Codex 리뷰 세션 (엔진 `codex`, 리뷰만) | 일 단위 `engine: codex`. chief는 Claude |
| 엔진이 적힌 곳 | `deliver.py` 곳곳: `claude --bg`, `claude agents`, `codex exec` | chief 카드 | chief 카드: Claude 세션 약 80줄, Codex 세션 65줄. `jflow.py`가 `.claude/settings.json`을 씀. `build_codex_agents.py`가 카드를 Codex 프로필로 바꿈 |

각각에서 배운 것:

- **원래 jflow**: 모든 단계를 정하는 스크립트는 정확하지만 8,000줄로 커졌고, 새 경우마다 규칙, 상태, 훅이
  하나씩 늘었다. 빨리 고칠 수 없었고 Claude Code의 세션 명령에 여러 곳이 묶였다. ledger를 쓰는 곳이 하나이고
  줄마다 검사하는 것이 가장 좋은 부분이었다.
- **jflow3**: ledger를 읽고 판단하는 chief 세션은 작고 고치기 쉽다. 약점은 구현 세션이 자기 테스트를 쓰고
  통과시킨 것, ledger 줄을 검사하지 않은 것, Claude에서만 돈 것이다.
- **이번 변경 전 jflow**: jflow3 모양에 스크립트 관문(제출, 출구), 다른 세션이 쓰는 테스트 단계, 한도, research
  흐름, nodes, 두 번째 엔진 Codex, vault 출구를 더했다. 단계와 관문은 어떤 엔진에서도 그대로다. 그렇지 않은
  것: chief 카드에 두 도구의 명령이 들어 있고, 정책에 Claude 모델 이름이 있고, 스크립트가 Claude 설정 파일을
  쓰고, 변환기가 Codex 프로필을 만든다. 세 번째 도구가 오면 각각 세 번째 사본이 필요하다.

## 2. 원칙 (사용자가 정한 것)

| # | 원칙 | 출처 |
|---|---|---|
| P1 | 한 회사에 묶이지 않고 도구를 바꿀 자유를 남긴다 | Claude Code 워크플로를 거절할 때 "너무 클로드 디펜던트하고 자유로움이적어". 2026-12-22 "한회사에 맡기지 않고, 전체 concept만 정해놓고, 각회사모델에게 그걸보고 구성하라고" |
| P2 | ledger와 역할, 그 사이의 API를 정의하고 모델은 그 API로 주고받는다 | 2026-12-22 |
| P3 | 무엇을 금지할지와 검사 스크립트는 공통이고, 도구마다 어디에 붙일지만 다르며 그건 모델이 정한다 | 2026-12-22, 훅에 대해 |
| P4 | 코드를 작게 유지한다 | 2026-12-22 "기존 jflow처럼 너무 코드가 많아질거아냐". `jflow.py` 500줄 한도 |
| P5 | 스크립트는 관문만 확인하고 다음 단계는 chief 세션이 정한다 | `plan1.md` 3절 |
| P6 | 모든 흐름이 하나의 뼈대: 플랜, 플랜 리뷰, 작업, 작업 리뷰, 출구. 유형은 꼬리표이고 프로그램은 보지 않는다 | `plan1.md` 3절 |
| P7 | 출구에는 영수증이 필요하다: 바로 그 커밋이나 파일의 플랜 승인, 검증, 작업 리뷰 승인 | `plan1.md` 3절 |
| P8 | 묻는 창을 띄우지 않는다. 막을 것은 건너뛰고 기록해 끝에 보여 준다. 밤새 돌 수 있게 기본값과 한도를 둔다 | 설정 결정, 밤샘 기본값 |
| P9 | 테스트와 작업은 다른 세션이 쓴다 | 테스트 단계 결정 |
| P10 | 한도는 숫자: 단계당 재시작·수정 요청 3번, 제출 실패 3번, 리뷰 최대 4번, 흔들리는 CI는 한 번 더 돌리고 그다음 원인 분석 | 한도 논의 |
| P11 | 일마다 따로 클론. origin은 fork. worktree는 쓰지 않는다 | `plan1.md` 3절 |
| P12 | 측정은 리뷰 수와 라운드 위주 | "대부분은 머지하니까 리뷰수랑 몇라운드걸렸는지" |
| P13 | 확인 못 한 것은 `to-check.md`, 문제는 `bugs.md`, 끝나면 지운다. 단계마다 테스트하고 PR, 머지는 사용자 | 늘 하시는 지시 |
| P14 | 다른 회사 모델의 교차 리뷰는 두지 않는다 | "교차 리뷰는 필요없을듯해" |

P1, P2 때문에 뒤집히는 예전 결정. 사용자가 확인할 수 있게 적어 둔다.

- "chief는 Claude로 고정". P1에 따라 chief는 어느 도구의 대화 세션이든 될 수 있다.
- "역할 카드는 원본 하나에서 Codex 프로필을 만든다". P2에 따라 세션이 카드를 경로로 읽으므로 변환기가 필요 없다.
- "Codex 리뷰는 읽기 전용으로 돌고, 리뷰 파일과 `review.done`은 chief가 쓴다"(X4, 2026-12-21 정함).
  엔진 선택 사항으로 남기고, chief 대신 `jflow session`이 쓴다.

## 3. 엔진에 묶이지 않는 모양 (제안, 2026-12-22)

세 겹이다. 세 번째만 도구마다 다르다.

| 겹 | 무엇 | 어디 |
|---|---|---|
| 계약 | 단계, 역할, 역할마다 읽고 쓰는 것, ledger 종류와 각 종류를 쓸 수 있는 주체, 안전 규칙, 합격 확인 | `harness/jflow/SPEC.md`, `harness/jflow/ledger-kinds.json` |
| 공통 바닥 | `jflow` 명령: ledger 쓰기(`say`), ledger 검사(`check`), 세션 제어(`session`), 관문(`submit`, `check-exit`, `export`), clone, nodes, status | `harness/jflow/*.py` |
| 엔진 파일 | 한 도구가 세션을 시작하고, 이어 가고, 세션 id를 읽고, 읽기 전용 리뷰를 돌리는 법. 기본 모델 | `harness/jflow/engines/<엔진>.json` |

정한 제안과 이유:

| # | 제안 | 이유 |
|---|---|---|
| D1 | ledger 쓰기는 모두 `jflow say <종류> key=value ...`를 거치고 `ledger-kinds.json`(필드, 쓸 수 있는 주체)으로 검사한다. `jflow check`는 ledger 전체를 검사한다 | P2. 원래 jflow의 가장 좋은 부분을 크기 없이 가져온다. 카드에서 JSON 한 줄 명령이 빠진다 |
| D2 | 쓰는 주체는 `jflow session`이 세션마다 넣는 `JFLOW_ROLE`에서 정하고, `--by`가 그와 다르면 거부한다 | 역할 세션이 실수로 chief 줄을 쓰는 일(리뷰에서 찾은 `by` 문제)을 막는다. 보안 경계는 아니다. 세션이 변수를 지울 수 있다 |
| D3 | 모든 엔진은 턴마다 프로세스 하나로 돌고 세션 id로 이어 간다(`claude -p --resume`, `codex exec resume`). 이어 가기가 없는 엔진은 `out/`의 상태를 읽는 새 세션을 띄운다 | 모든 도구에 같은 모델. `claude --bg`, `claude agents`, `pgrep`이 빠진다. 25~45초 걸리던 깨우기(B4)와 신뢰 창 문제도 없어진다 |
| D4 | `jflow session start|wait|wake|stop|list|last`가 엔진 파일을 보고 시작, 대기, 깨우기, 멈춤을 한다. chief는 이것만 부르고 도구의 명령은 부르지 않는다 | P1, P4. 도구에 묶인 부분이 도구당 JSON 파일 하나로 줄어든다 |
| D5 | 역할 카드는 도구의 에이전트로 설치하지 않고 첫 메시지에 경로로 준다("<카드>를 읽어라") | 프롬프트를 받는 도구라면 어느 것이든 역할을 맡을 수 있다 |
| D6 | 쓸 수 없는 리뷰(읽기 전용 모드가 있는 엔진)는 리뷰 전체와 마지막 줄 `jflow-review: {...}`로 답하고, `jflow session wait`이 파일과 `review.done` 줄을 쓴다. 어떤 리뷰든 `repo/`에 변경이 있거나 HEAD가 다르면 `jflow say review.done`이 거부한다 | X4를 그 기능이 있는 엔진에서 지키고, "리뷰는 고치지 않는다"를 모든 엔진에서 확인한다 |
| D7 | 훅에 일반 입구를 둔다: `guard_*.py --command <명령> [--cwd <폴더>]`, 종료 2와 사유. 도구에 붙이는 법은 `SPEC.md`에 적는다 | P3 |
| D8 | `build_codex_agents.py`, chief 카드의 Codex·Claude 세션 절, `jflow clone`이 쓰던 `.claude/settings.json`을 없앤다 | P4 |
| D9 | 가짜 엔진(역할을 흉내 내는 스크립트)으로 일 하나를 `jflow session`을 거쳐 끝까지 돌리는 합격 테스트를 둔다. 그 ledger가 `jflow check`를 통과한다. 새 엔진은 같은 연습 일이 그 엔진으로 `jflow check`를 통과하면 합격이다 | 도구의 구성을 글이 아니라 실행으로 확인한다 |

## 4. 만든 것과 확인한 것 (2026-12-22)

| 부분 | 크기 | 확인한 방법 |
|---|---|---|
| `jflow_ledger.py`(`say`, `check`), 필드 타입이 든 `ledger-kinds.json` | 188줄 | `tests/jflow/test_ledger.py` |
| `jflow_session.py`(start, wait, wake, stop, list, last, chief 홈마다 잠금, 읽기 전용 리뷰 수거) | 450줄 | `tests/jflow/test_session.py`, 가짜 도구로 |
| `engines/claude.json`, `engines/codex.json` | 파일 2개 | 테스트에서 dry-run 명령줄만. `jflow session`으로 실제로 돌린 적은 없다 |
| `SPEC.md`(계약) | 파일 1개 | `tests/jflow/test_acceptance.py`: 계약만 아는 가짜 도구가 code 일 하나를 끝까지 돌림(plan, plan 리뷰, test와 work 동시, work 리뷰). 영수증이 다 있고 `jflow check`가 문제를 찾지 못함 |
| 훅의 일반 입구 `--command` | `hook_common.py` 안 | `tests/hooks/test_plain_entry.py` |
| 카드: ledger 쓰기는 모두 `jflow say`, chief는 `jflow session`으로만 세션을 다룸 | 역할 카드 5장, 흐름 카드 1장 | `tests/jflow/test_cards.py` |

`jflow.py`는 499줄로 그대로이고, 새 코드는 도움 파일에 있다. `build_codex_agents.py`와 그 테스트는 지웠다.

새 세션 리뷰(Fable)를 두 번 돌렸고, High는 테스트를 하나씩 붙여 고쳤다: SIGTERM을 무시하는 도구가 stop 뒤에도
살아 있던 것, 읽기 전용 리뷰를 깨우면 쓰기 모드로 돌던 것, 두 start가 한 이름이나 자리를 두고 겹치던 것,
`wake --dry-run`이 세션을 띄우던 것, 라운드를 1부터 다시 셀 때 새 세션에 "앞 세션에서 이어 하라"고 하고
앞 리뷰 파일을 덮어쓰던 것, 일의 플래그(`skip`, `nodes`, `sudo`, `plan_only`)를 글자로 받던 것.

확인하지 못한 것(`to-check.md`): 두 엔진의 실제 실행(J1, X8~X10), Claude Code가 아닌 도구의 chief(J2), 훅이
없는 도구의 PATH 래퍼(J4). Codex 엔진은 샌드박스 때문에 `file`, `vault` 출구에 쓸 수 없다. engine 파일에 적었다.
