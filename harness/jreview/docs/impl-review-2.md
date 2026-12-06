verdict: pass
open_high: 0
target: jun-harness/jreview (implementation)

# jreview 구현 리뷰 (2차)

리뷰한 날: 2026-12-06. 리뷰어: 1차 리뷰와 구현에 참여하지 않은 새 세션. `claude`와 `codex` 세션은 시작하지 않았다.

직접 한 것:

- 현재 파일 전부(`SKILL.md`, `roles/`, `references/`, `settings.yaml`, `templates/`, `bin/`, `tests/`, `README.md`)를 읽었다.
- 단위 테스트: `109 passed`(Python 3.9.6, `-p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1`). `shellcheck -x -S style` 출력 없음, exit 0.
- 복사된 실행 폴더의 `findings.json` 14개를 검사기에 넣었다. 모두 exit 0이다.
- 재실행 폴더 A-r, D-r, E-r, F-r, H의 `report.md`, `findings.json`, `candidates.json`, `dropped.json`, `candidates/`, `verifiers/`를 열어 봤다.
- 재실행 세션 기록 6개(A-r, D-r, E-r, F-r, G-r, H)와 그 subagent 기록을 읽었다. 재실행 세션이 읽은 `SKILL.md`는 현재 파일과 같다. `references/output-format.md`만 재실행 뒤(23:57)에 고쳐졌고, 바뀐 것은 예시의 `expect_exit` 한 줄(1 → 3)이다.
- 내 scratch 폴더에서 재현 명령 하나, `make_scratch.sh`(실패하는 git 대역과 함께), 검사기 입력 12개를 돌렸다.

High와 `Medium blocking`은 없다. 새 지적은 Medium 4건, Low 6건이다. 먼저 볼 것은 N1이다. M1을 고친 뒤 반대쪽 구멍이 실행 H에서 한 번 관찰됐다. 종류가 `defect`인 검증자가 merge base에서도 똑같이 실패하는 재현으로 `confirmed`를 냈다.

## 1차 지적의 상태

| 지적 | 상태 | 근거와 남은 것 |
|---|---|---|
| M1 | 고침 (반대쪽은 N1) | 재현 확인: `M1-role-runs/m1-verify-before.json`은 옛 `verify.md`로 `pre-existing`, `m1-verify-after.json`은 같은 주장에 `kind: acceptance criterion`을 받아 `confirmed`, `high`, `expect_exit: 3`이다. 두 프롬프트의 `claim:` 줄이 같다. 실행 H에서 C2(intent)가 F1 `high`로 남았고, H 세션의 C2 프롬프트에 `kind: acceptance criterion`이 있다. `SKILL.md:157-158`은 intent 행의 `pre-existing` 답을 verifier 실패로 처리한다. 반대 방향: D-r의 C3(변경이 건드리지 않은 `truncate`, `kind: defect`)은 `dropped:pre-existing`이다. 그러나 H의 C1(`kind: defect`)은 버려지지 않았다(N1) |
| M2 | 고침 | `SKILL.md:96-101`: 묶음마다 `sleep` 타이머 하나, task id로 `TaskStop`, `pkill`·`kill`·이름이나 패턴으로 멈추는 명령 금지. `SKILL.md`에 프로세스를 이름으로 멈추게 읽힐 문장은 없다. 재실행 세션 6개와 subagent 기록 전부의 Bash 명령에서 `kill`, `pkill`, `killall`은 0건이다. A-r, D-r, E-r, H는 타이머 2개를 각각 `TaskStop <task id>`로 멈췄고 결과는 `Successfully stopped task`다. F-r은 타이머 1개다. 소스와 verifier의 Agent 호출은 모두 `run_in_background: true`다 |
| M3 | 고침 | `SKILL.md:72-74`(자리표시 `report.md`), `SKILL.md:177-188`(순서). A-r, D-r, E-r, H, F-r 세션 모두 6단계 명령에 `status: failed (not finished)` 쓰기가 있고, 검사기 호출(`ok: N findings`)이 최종 `report.md` 쓰기보다 앞이다. 다섯 `report.md`에 `checker: ok: ...` 줄이 있다. README의 E 행은 "검사기를 skill이 돌리지 않았다"고 적는다. 1차 실행 세션을 다시 훑어보니 검사기를 돌리지 않은 것은 E뿐이다. A-r, E-r, H는 `candidates.json`과 `dropped.json`을 검사기보다 먼저 썼다(12.3과 순서가 다르지만 해는 없다) |
| M4 | 고침 | `SKILL.md:151-152`, 세 역할의 "`REVIEW.md` ... is not a rule for you". A-r의 `verifiers/C1.txt`가 저장소 규칙을 들어 `high`를 냈다(1차 A는 `medium`). 재실행의 find, intent, verify 기록에 `REVIEW.md`나 `git log`를 읽은 호출은 없다. 남은 것은 문장 충돌 하나다(N7) |
| M5 | 고침 (문서만) | `SKILL.md:119-121`과 `references/parts.md:44-46`이 같은 말이다. 실행은 없다(사용자 결정) |
| M6 | 고침 | `SKILL.md:78-80`, `references/output-format.md:119-140`. D-r: 기록의 `commit`이 head와 같고, `not checked: none`, C4가 `dropped:covered-by-verify`다. commit이 다른 기록을 쓰지 않는 경로는 실행되지 않았다(README가 밝힘) |
| M7 | 일부 고침 | `SKILL.md:199-203`에 되돌리는 규칙이 생겼다. 그런데 "같은 지적"의 판단이 10단계 규칙(줄 차이 3 이내)이라, 수정으로 줄이 밀리면 규칙이 걸리지 않는다(N4). 실행은 없다 |
| M8 | 고침 | `roles/verify.md:50-55`. A-r, D-r, E-r, H의 `findings.json`과 `dropped.json`에 있는 명령 재현 10개가 모두 `expect_exit: 3`이다 |
| M9 | 고침 | README의 "Not shown by any run" 목록, D 행, D-r 행이 폴더와 맞는다. 목록에 빠진 경로 몇 개는 N9 |
| M10 | 고침 (고친 결과가 N3) | README 135-136행이 "Partly"다. `roles/find.md:27-30`, `references/default-rules.md:19-20`, `references/output-format.md:130-135`가 바뀌었다. 좁힌 결과로 생긴 틈은 N3 |
| L1 | 고침 | `references/output-format.md:161`, `:168-172`, `SKILL.md:170`. 재실행의 `cross review`는 `not called for` 또는 `no cross review`, `sources off: none`, `duplicate-of:`는 후보 id다. `intent check`의 새 값이 형식 문서에 없다(N7) |
| L2 | 고침 | 중복 키, 깊은 중첩, 이상한 경로를 거부한다. 새 테스트 16개는 새 동작을 실제로 본다. `fix/l2-before.log`에 옛 검사기에서 `16 failed, 93 passed`가 있고 지금은 `109 passed`다. 비슷한 새 틈 하나는 N10 |
| L3 | 고침 (너무 넓음, N2) | `SKILL.md:36-37`. 실행은 없다 |
| L4 | 고침 (문서만) | `SKILL.md:46-47`, `:53-54`, `references/severity.md:37` |
| L5 | 고침 | 재실행의 find와 intent 프롬프트는 `repository: .../.jreview/worktrees/<run>/head`이고 묶음이 프롬프트 안에 있다. 역할 파일의 옛 문장이 남았다(N7) |
| L6 | 고침 | 재실행 폴더마다 `verifiers/<id>.txt`가 있다. A-r, D-r, E-r, H의 verifier 답 13개를 subagent 기록의 실제 답과 비교했더니 글자까지 같다 |
| L7 | 일부 고침 | 줄·주장·재현의 출처, 동률 규칙, id 유지, 다시 묻지 않기는 적혔다. 동률이 아닐 때 intent 행이 버려지는 경우는 그대로다(N6) |
| L8 | 일부 고침 | `--dry-run`, `GIT_CONFIG_GLOBAL=/dev/null`은 들어갔다. ERR trap은 함수 안의 실패에는 듣지 않는다(N5, 직접 재현) |
| L9 | 일부 고침 | 자리표시 `report.md`와 자기 실행의 worktree만 지우는 규칙은 들어갔다. 빈 폴더 `.jreview/worktrees/<run>/`는 재실행마다 남는다(`rmdir` 거부, 구현자도 밝힘). worktree 경로를 `.jreview/worktrees/<run name>-<id>`처럼 한 단계로 두면 `rmdir` 없이도 실행별 폴더가 남지 않는다 |
| L10 | 고침 | `SKILL.md:38-41`. G-r 세션은 2.7에서 멈췄고 `rG/before.txt`와 `after.txt`가 같다 |

## "Done when" 여섯 항목

| # | 항목 | 상태 | 근거 |
|---|---|---|---|
| 1 | 파일이 있고 skill을 부를 수 있다 | 충족 (경로 호출. 설치는 사용자 결정으로 보류) | 파일 전부 있음. 재실행 세션 6개가 `SKILL.md`, `references/`, `roles/`를 읽고 단계를 따랐다 |
| 2 | diff 하나에 `findings.json`과 보고서가 나오고 검사기가 받는다 | 충족 | A-r, D-r, E-r, F-r, H: skill이 직접 돌린 `checker: ok: N findings`. 내가 돌린 검사기도 14개 모두 exit 0. 코드 종류 파일이 없는 diff는 2.6에서 멈춘다(N2) |
| 3 | `findings.json`이 layer-7 형식과 필드 단위로 같다 | 충족 | `tests/fixtures/findings-7.8.json`이 설계 1531-1558행과 `diff`로 같다. 재실행 결과의 키가 7.8절과 같다. `repro` 키를 요구하는 점은 `references/output-format.md:62-64`에 적혀 있다 |
| 4 | 층별 겹침 표 | 충족 | `README.md:132-141`, 0-7층 8행. 1층과 2층은 "Partly" |
| 5 | 부품 목록, 설치법, 없을 때 동작 | 충족 | `README.md:143-159`, `references/parts.md`. 재실행 머리줄의 `parts missing: pyright-lsp ... (install: ...)` |
| 6 | 평가 세트 만드는 법과 채점 규칙 | 충족 | `README.md:161-198` |

## 새 지적

### Medium

**N1. 종류가 `defect`인 검증자가 merge base에서도 똑같이 실패하는 재현으로 `confirmed`를 냈다 (M1 수정의 반대쪽 구멍)**

- 위치: `roles/verify.md:40-44`
- 문제: 5번의 둘째 줄("this change makes it reachable (a new caller, a new input, a removed guard): not pre-existing")에는 조건이 없다. 검증자가 고른 입력이 merge base에서 어떤 결과를 내는지 적으라는 요구도 없다. 변경이 그 함수에 매개변수 하나만 더해도 "a new input"으로 읽을 수 있다.
- 근거: 실행 H의 `verifiers/C1.txt`. C1은 find 출처이고 프롬프트에 `kind: defect`가 있다(세션 기록으로 확인). 답은 "`9ee1e73` had the same `text[:limit] + "..."` line, so the over-length result already existed. ... I treated that as not pre-existing and judged it on its own."이고 판정은 `confirmed`, `high`다. 재현은 `truncate("abcdefghij", 5)`이며 기본 ellipsis를 쓴다. 이 재현을 `rH/repo`의 `main:mathlib/textutil.py`와 `intent-gap:mathlib/textutil.py`를 꺼낸 사본에서 돌렸다. 둘 다 `'abcde...'`, exit 3이다. merge base에서 같은 입력이 같은 틀린 결과를 낸다. `verify.md:42`의 "Present and reachable by the same input at the merge base: `pre-existing`"에 해당하는데 반대로 판정됐다.
- 실행 H에서는 C1이 C2(intent 행)와 겹쳐 `duplicate-of:C2`로 빠졌기 때문에 결과에 드러나지 않았다. README의 H 행도 이 사실을 적지 않는다.
- 실패 시나리오: 같은 `intent-gap` 변경을 수용 기준 없이 부르거나, 기준이 다른 내용이다. find나 내장 리뷰가 "잘린 결과가 limit보다 길다"를 낸다. 검증자가 위와 같이 `confirmed`를 내고 F1 `high`가 된다. 변경이 더하지 않은 결함이 `findings.json`에 들어간다(spec: "Not looked for: problems that existed before the change"). 이 파일을 layer 7에 쓰면 그 재현은 "주장대로 실패"해서, 기준 브랜치와 똑같이 동작하는 변경을 막는다.
- 한계: 관찰은 한 번이다. 이 주장에는 find가 넣은 "violates the criterion"이라는 말이 있었다. D-r의 C3처럼 변경이 건드리지 않은 함수에서는 규칙이 지켜졌다.
- 고칠 방법: `verify.md` 5번에 적는다. "판정에 쓴 입력을 `evidence`에 적고, merge base의 코드가 같은 입력에 무엇을 내는지 `git show`로 읽어 함께 적는다. 같은 입력이 merge base에서도 같은 틀린 결과를 내면 `pre-existing`이다. 변경이 다른 입력을 새로 받게 됐어도 같다. `confirmed`는 merge base가 올바르게 처리했거나 받을 수 없던 입력으로만 낸다. 재현도 그런 입력으로 쓴다." `make_scratch.sh`의 `intent-gap`에 수용 기준 없이 "기본 ellipsis로 넘친다"는 후보 파일을 넣은 실행을 하나 돌려 `dropped:pre-existing`을 확인한다. README의 H 행에 C1의 판정을 적는다.

**N2. 2.6이 red 등급 경로만 바뀐 diff와 테스트만 바뀐 diff를 리뷰하지 않고 멈춘다 (L3 수정이 너무 넓다)**

- 위치: `SKILL.md:36-37`, `references/tiers.md:21-30`, `references/tiers.md:43-46`
- 문제: 2.6은 "kind code인 파일이 하나도 없으면" 멈춘다. `tiers.md`에서 code는 "everything else"다. `*.sql`은 data, `Dockerfile`은 build, `*.yaml`·`*.yml`·`*.toml`·`*.json`은 config, `test_*.py`·`conftest.py`는 test다. 같은 파일의 Rule 1은 `**/migrations/**`, `**/*.sql`, `Dockerfile*`, `**/k8s/**`, `.github/workflows/**`를 red로 정한다. 가장 위험하다고 정한 경로만 바뀐 diff가 preflight에서 거절된다. 1차 지적 L3이 말한 것은 `.md`만 바뀐 브랜치였다.
- 실패 시나리오: 브랜치가 `migrations/0007_drop_column.sql` 하나만 바꾼다. 고치기 전에는 red로 find, `code-review`, `security-review`가 돌았다. 지금은 "only code diffs are reviewed"라고 말하고 파일 없이 멈춘다. `conftest.py`만 고친 Python 변경, CI workflow만 고친 변경도 같다.
- 근거: 위 문장들. 실행은 없다(README도 2.6을 "Not shown"에 둔다). 설계 4.2절과 4.4절은 이런 변경에 등급을 매긴다.
- 이 경우를 spec의 "code diffs only" 밖으로 볼지는 사용자가 정할 일이다. 그래서 "Done when" 2의 실패로 세지 않았다. 밖으로 본다면 `tiers.md`의 schema와 deploy 행이 혼자서는 쓰이지 않는다는 점을 README에 적어야 한다.
- 고칠 방법: 2.6을 "바뀐 파일이 모두 doc, lock, generated 종류일 때만 멈춘다"로 바꾼다.

**N3. `verify` 기록 없이 부르면 커밋된 비밀값은 보고되지도 않고 "not checked"에도 없다 (M10 수정의 결과)**

- 위치: `roles/find.md:27-30`, `references/default-rules.md:8-10`, `references/default-rules.md:19-20`, `references/output-format.md:130-140`
- 문제:
  - `find.md`는 조건 없이 "Secrets committed as literals in the diff ... do not report them"이라고 한다. `default-rules.md` 4번은 "hits of cheap static security rules"도 보고하지 말라고 한다.
  - `output-format.md`의 `covered-by-verify`는 그 층이 `fail`일 때만 버리고, "Without a usable `verify` record nothing is dropped for this reason"이라고 한다. 두 문서가 다르다.
  - `not checked` 줄의 항목은 `build, lint, types, test runs, test strength`뿐이고, 기록이 있을 때도 2, 3, 4층만 본다. 비밀값(1층)과 정적 보안 규칙은 어느 경우에도 그 줄에 나오지 않는다.
  - `default-rules.md` 안에서도 2번은 "injection, missing authorization or validation"을 찾으라 하고 4번은 값싼 정적 보안 규칙이 잡을 것을 보고하지 말라고 한다. 설계 3.3절에서 Python의 값싼 보안 규칙은 ruff의 `S` 규칙이고, shell injection과 문자열로 만든 SQL이 여기에 든다. 역할은 어느 줄이 그 규칙에 걸릴지 알 수 없다. M4 수정으로 이 문서는 검증자에게도 간다.
- 실패 시나리오: 지금 있는 유일한 호출 방식(`verify` 없이 로컬 호출)에서 diff가 `API_KEY = "sk-live-..."`를 더한다. find는 규칙대로 보고하지 않는다. 보고서는 `not checked: build, lint, types, test runs, test strength`만 적는다. 읽는 사람은 비밀값을 아무도 보지 않았다는 것을 알 수 없다. spec은 `verify`가 맡는 것을 기록이 없을 때 "not checked"로 나열하라고 한다.
- 근거: 위 인용. 실행은 없다(scratch에 비밀값이 든 브랜치가 없다).
- 고칠 방법: `not checked` 항목에 `committed secrets`(1층)와 `static security rules`(2층)를 넣는다. 기록이 없으면 항상 나열하고, 기록이 있으면 1층과 2층의 상태를 본다. `default-rules.md` 4번은 "커밋된 비밀값 literal"만 남기고 "hits of cheap static security rules"를 뺀다. injection과 검증 누락은 계속 찾고, 겹침은 2층이 `fail`일 때 `covered-by-verify`가 처리한다.

**N4. M7의 되돌리는 규칙은 수정으로 줄이 3줄 넘게 밀리면 걸리지 않는다**

- 위치: `SKILL.md:199-203`, `SKILL.md:167-168`
- 문제: 13.2는 "duplicates a previous finding (stage 10 rule)"일 때만 `resolved`를 되돌린다. 10단계 규칙은 "lines within 3 of each other"다. 이전 지적의 `line`은 이전 head의 줄이고 새 후보의 줄은 수정 뒤 head의 줄이다. 수정은 대개 줄을 더한다.
- 실패 시나리오: M7과 같다. 반쪽 수정이 결함 줄 위에 5줄을 더한다. 재검증자는 이전 재현이 통과하므로 `resolved`를 낸다. find가 같은 결함을 새 줄 번호로 내고 검증자가 `confirmed`(medium)를 낸다. 줄 차이가 5라 중복이 아니고, `high`가 아니라 `below-high-in-re-review`로 빠진다. 결과는 `findings: []`와 `## Resolved`의 F1이다.
- 근거: 위 문장. 실행 F-r은 완전한 수정이고 find가 후보를 내지 않아 이 경로를 지나가지 않았다. F-r에서 재검증자가 낸 `line`은 19이고 이전 지적은 16이다. 한 줄을 네 줄로 바꾼 수정에도 3줄이 밀렸다.
- 고칠 방법: 13.2에 적는다. "이전 지적과의 비교는 path와 주장의 뜻으로만 한다. 줄 거리는 보지 않는다(두 줄 번호는 서로 다른 commit의 것이다)."

### Low

**N5. `make_scratch.sh`의 ERR trap이 함수 안에서 난 실패에는 듣지 않는다** (`tests/make_scratch.sh:3`, `:75-80`, `:88-93`)

- `set -E`(errtrace)가 없다. git 호출은 거의 모두 함수 `g`와 `commit_all`을 지나고, 설정 사본은 함수 `write_settings`가 쓴다.
- 직접 재현(bash 3.2.57): `checkout`에서 실패하는 git 대역을 PATH 앞에 두고 원본 스크립트를 내 scratch 대상으로 돌렸다. exit 1이고, `<dir>`이 그대로 남았으며 `.failed-<pid>`로 옮겨지지 않았다. 두 번째 호출은 `refusing: ... already exists`다. 1차 L8의 첫 항목 그대로다.
- 구현자의 확인(`trapt/tests/ms.sh`)은 trap 바로 아래 최상위에 `false`를 넣은 것이라 이 경우를 지나가지 않았다.
- 고칠 방법: 3행을 `set -Eeuo pipefail`로 바꾼다. 같은 조건에서 `-E`를 주면 trap이 실행되는 것을 확인했다.

**N6. 중복 제거에서 동률이 아니면 intent 행이 버려지고 `high`가 사라진다 (L7의 남은 부분)** (`SKILL.md:167-170`, `references/severity.md:20-22`)

- 규칙은 "재현이 실패한 쪽이 cited path를 이긴다, 동률이면 intent 행"이다. 없는 동작에 대한 기준 미충족은 cited path로만 확인되는 일이 흔하다(`verify.md:34-35`).
- 실패 시나리오: intent 행은 cited path로, 같은 결함의 find 행은 재현으로 확인된다. find 행이 남고 검증자의 심각도(`medium`일 수 있다)와 find의 주장 문장이 `findings.json`에 들어간다. 기준 미충족은 "`high` by rule"인데 `medium`이 되고, 주장에서 기준 인용이 빠진다.
- 고칠 방법: 10단계에 적는다. "겹친 것 가운데 intent 행이 있으면 intent 행을 남긴다(`high`, 그 주장). 다른 행의 재현이 주장대로 실패했으면 그 재현을 가져온다."

**N7. 수정 뒤에 서로 어긋나는 문장**

- `roles/find.md:15-16`, `:42-44`와 `roles/intent.md:13`, `:36-37`: "or as the path of a packet folder", "any `.jreview/` folder other than a packet folder named in your input". `SKILL.md:82-87`은 묶음을 항상 프롬프트에 넣고, 역할의 `repository`는 `.jreview/worktrees/<run>/head`다. 역할은 읽지 말라는 `.jreview/` 아래에서 일한다. `roles/verify.md:72-73`도 같다. 재실행의 find 5개는 모두 도구 호출 없이 diff만 보고 답했다(F-r: "didn't open the repository"). 1차 실행의 find도 묶음만 읽었으므로 이 문장 때문이라고 할 근거는 없다. 고칠 방법: "packet folder" 문구를 지우고 "입력으로 받은 `repository` 밖의 `.jreview/` 폴더"로 바꾼다.
- `references/output-format.md:162`: `intent check`의 값 목록에 `skipped: re-review`가 없다(`SKILL.md:204`가 쓰고 F-r에 나온다). 목록에 넣는다.
- `references/severity.md:7`: "Nothing else is high." 같은 파일 23-24행과 `templates/REVIEW.md:9-10`은 저장소 목록이 `high`를 더한다고 한다. 검증자는 둘을 함께 받는다. A-r, D-r, E-r의 검증자는 저장소 규칙을 따랐다. 7행에 "저장소 규칙이 high로 정한 것은 예외"를 적는다.
- red 등급에서 설정으로 `codex-review`를 껐을 때 `cross review` 값과 `status`가 정해져 있지 않다. `references/output-format.md:189-191`의 `complete`는 "tier and settings call for"이고 `:192-194`의 `incomplete`는 "the cross review is absent in red"다. 이 기기에서는 Codex 모델이 거부되므로 꺼 두는 경우가 생긴다. 하나로 정한다(예: `cross review: no cross review`, `incomplete`).

**N8. 검증자가 받는 기준 문장이 intent 역할의 인용뿐이다** (`SKILL.md:133`, `roles/verify.md:12-14`)

- 종류가 `acceptance criterion`인 주장은 이제 `pre-existing`이 될 수 없고 확인되면 규칙으로 `high`다. 검증자는 수용 기준 파일을 받지 않는다. 기준 문장은 주장 안의 인용으로만 안다. `m1-verify-before.json`의 검증자도 "I took the criterion's wording from the claim and did not check it against a source"라고 적었다.
- 실패 시나리오: intent 역할이 기준을 줄이거나 더 엄격하게 옮겨 적는다. 검증자는 옮겨 적은 문장에 맞춰 `confirmed`를 내고 `high`가 된다.
- 고칠 방법: 8.1에 적는다. "intent 행의 `text`가 `packet/acceptance.md`의 그 번호 줄과 같지 않으면 주장 안의 인용을 파일의 문장으로 바꾼다."

**N9. README "Checked"에 빠진 것** (`README.md:319`, `README.md:330-343`)

- H 행: C1(`kind: defect`)의 검증자가 `confirmed`를 냈고 그 재현이 merge base에서도 실패한다는 것(N1).
- "Not shown by any run"에 없는 경로: 내장 소스의 `pre_existing` 표시(8.2), intent 행에 `pre-existing`이 돌아왔을 때의 verifier 실패 처리(9.4), 종류가 `test`인 재현, `skipped`나 `inconclusive` 층이 있을 때의 `not checked` 줄, 1층과 2층에 대한 `covered-by-verify`, `sources off`에 값이 있는 경우.

**N10. 검사기가 키 이름을 그대로 출력한다** (`bin/check_findings.py:77`, `:88`, `:227-228`)

- 모르는 키가 `"\ud800"`이면 `UnicodeEncodeError` traceback이 나온다(exit 1). 키에 줄바꿈이 있으면 문제 한 건이 두 줄로 나온다(`$.a` / `b: unknown key`). 둘 다 직접 돌려 확인했다. 종료 코드는 0이 아니라 skill의 처리에는 영향이 없다. 1차 L2의 "한 줄에 문제 하나"와 같은 종류다.
- 고칠 방법: 문제 줄에 키를 넣을 때 `%r`로 넣거나, 출력 전에 `sys.stdout.reconfigure(errors="backslashreplace")`를 하고 제어 문자를 바꿔 쓴다. 테스트 둘을 더한다.

## Not checked

- `claude`와 `codex` 세션을 시작하지 않았다. N1은 실행 H의 기록 하나와 내가 돌린 재현에 근거한다. N2, N3, N4, N6, N8은 문서만 보고 낸 지적이고 실행으로 확인하지 않았다.
- 실제 Codex 리뷰 출력, 설치 명령, `complete` 상태, 언어 서버 플러그인(사용자 결정으로 볼 수 없다).
- Go와 C/C++ diff. `tiers.md`의 check settings 행은 설계 3.3절 목록과 눈으로만 견줬다(`tiers.md` 쪽이 `.jverify/**`로 더 넓다).
- `plan.md`, `plan-review.md`, `plan-review-2.md`는 읽지 않았다. plan과의 차이는 README의 "Differences from the plan"만 봤다. 설계 문서는 3.2, 3.3, 3.8, 4.1-4.4, 7.8절과 7.4절의 앞부분(`commit` 필드)만 읽었다.
- 1차 실행 폴더(A, B, C2, D, E, E2, F0, F, step6)는 검사기 통과와 "세션이 검사기를 돌렸는가"만 다시 봤다.
- 세션 기록: A-r은 호출 단위로 읽었다. D-r, E-r, H, F-r, G-r은 타이머, `TaskStop`, 파일 쓰기 순서, 검사기 호출, Agent 입력만 봤다. subagent 기록은 도구 호출과 최종 답만 봤다.
- "TaskStop이 기다리는 subagent를 멈춘다"는 어느 실행에서도 일어나지 않았다(README가 밝힘).
- 내가 남긴 것: 이 파일 하나. `jun-harness/jreview/` 안에 `__pycache__`나 `.pytest_cache`는 생기지 않았다(실행 뒤 `find`로 확인). 임시 입력은 `/private/tmp/claude-501/s/949965431059/scratchpad/jreview-review-2/`에 있다. 그 안의 `trap-demo/`는 N5를 재현하면서 `make_scratch.sh`가 남긴 반쯤 만든 폴더다.
