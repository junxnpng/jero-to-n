verdict: pass
open_high: 0
target: jun-harness/jreview (implementation)

# jreview 구현 리뷰

리뷰한 날: 2026-12-05. 리뷰어: 구현에 참여하지 않은 새 세션. 직접 돌린 것: 단위 테스트, `shellcheck`, `py_compile`, 검사기(실행 폴더 9개와 직접 만든 입력 48개), `make_scratch.sh`(내 scratch 폴더), 실행 폴더의 재현 명령, 세션 기록(`~/.claude/projects/.../<session>.jsonl`) 읽기. `claude`와 `codex` 세션은 시작하지 않았다.

High와 `Medium blocking`은 없다. Medium 10건, Low 10건이다. 가장 먼저 볼 것은 M1(충족하지 못한 수용 기준이 `pre-existing`으로 빠질 수 있음)이다. 문서 근거만 있고 실행으로 확인하지 못했다. scratch에서 재현되면 High로 올려야 한다.

## "Done when" 여섯 항목

| # | 항목 | 상태 | 근거 |
|---|---|---|---|
| 1 | 파일이 있고 skill을 부를 수 있다 | 충족(경로 호출). 설치된 skill 호출은 사용자 결정으로 보류 | 파일 전부 있음. step 6 세션(`fe4ecdf7`)이 `SKILL.md`, `references/`, `roles/`를 읽고 `check_findings.py`를 돌림. 실행 8개가 같은 방식으로 끝남 |
| 2 | diff 하나에 `findings.json`과 보고서가 나오고 검사기가 받는다 | 충족 | 실행 A: `ok: 1 findings`. 복사된 `findings.json` 9개 모두 내가 돌린 검사기에서 exit 0. 단, 실행 E는 skill 세션이 검사기를 돌리기 전에 끊겼다(M3) |
| 3 | `findings.json`이 layer-7 형식과 필드 단위로 같다 | 충족 | `tests/fixtures/findings-7.8.json`이 설계 1531-1558행과 `diff`로 동일. 93개 테스트 통과(Python 3.9.6). 실행 결과의 키가 7.8절과 같음. 검사기의 작은 틈은 L2 |
| 4 | 층별 겹침 표 | 충족. 1층과 2층 행의 "No"는 정확하지 않다(M10) | `README.md` 126-139행, 0-7층 8행 |
| 5 | 부품 목록, 설치법, 없을 때 동작 | 충족 | `README.md` 141-157행, `references/parts.md`. 없을 때 동작은 실행 A, E, E2의 `parts missing`, `sources failed`로 확인. 설치 명령은 실행된 적 없음(README가 밝힘) |
| 6 | 평가 세트 만드는 법과 채점 규칙 | 충족 | `README.md` 159-196행 |

## 지적

### Medium

**M1. `pre-existing` 규칙이 "충족하지 못한 수용 기준"과 "이번 변경으로 도달 가능해진 결함"을 떨어뜨린다**

- 위치: `roles/verify.md:32-34`, `references/severity.md:20-21`, `roles/find.md:23`, `references/default-rules.md:17-18`, `SKILL.md:128-136`
- 문제: `verify.md` 4번은 "같은 결함이 merge base에도 있으면 판정은 `pre-existing`, whatever else you found"라고 한다. 예외가 없다. 그런데 (a) 수용 기준 미충족 주장은 대부분 "있어야 할 동작이 없다"이고, 그 동작은 merge base에도 없다. (b) `find.md`와 `default-rules.md`는 "adds or makes reachable"을 대상으로 삼지만, 도달 가능해진 기존 결함은 정의상 merge base에 있다. 검증자는 후보의 출처를 받지 않으므로(`SKILL.md:130`) intent 행인지도 모른다.
- 실패 시나리오: 기준이 "login handler에 rate limit을 건다"인데 변경이 기존 handler에 그 검사를 넣지 않았다. intent 역할이 `not met`을 낸다. 검증자가 `git show <mb>:handler.py`를 보면 같은 handler에 같은 검사가 없다. 규칙대로면 `pre-existing`이고 `dropped.json`으로 간다. `findings.json`에는 미충족 기준이 없고 보고서에는 "not shown to be met"만 남는다. spec의 첫 번째 목표(수용 기준 충족 여부)가 가장 흔한 형태에서 빠진다.
- 근거: 위 인용. 실행으로는 확인하지 못했다. scratch의 `bug`와 `red`는 모두 새 함수와 새 파일이라 이 경우를 지나가지 않는다(step 3 `verify-median`의 판단 근거가 "merge base에 `median`이 없으므로 pre-existing이 아니다"였다).
- 고칠 방법: `verify.md` 4번에 예외 둘을 적는다. "수용 기준 미충족 주장은 `pre-existing`이 될 수 없다. head가 기준을 충족하는지만 본다." "결함 코드가 merge base에 있어도, 그 입력으로 가는 경로를 이번 diff가 만들었으면 `confirmed`다." `make_scratch.sh`에 기존 함수에 동작을 더하지 않은 브랜치를 하나 넣고 intent → verify를 한 번 돌려 확인한다.

**M2. 시간 제한용 타이머: 끄는 방법이 없어 주 세션이 `pkill -f "sleep 600"`을 시도했고, 타이머가 듣지 않는 실행이 있었다**

- 위치: `SKILL.md:79-83`, `SKILL.md:124-125`
- 문제: stage 7은 `sleep <timeout_s>`를 백그라운드로 시작하라고만 하고, 소스가 먼저 끝났을 때 타이머를 어떻게 멈추는지 적지 않았다. 소스 subagent를 백그라운드로 시작하라는 말도 없다. stage 9의 "with the timer of stage 7"은 같은 타이머인지 새 타이머인지 알 수 없다.
- 근거(세션 기록):
  - `pkill -f "sleep 600"` 시도 4건: A(11:28:32Z), E(11:30:31Z), F0(14:19:09Z), F(14:21:08Z). 모두 허용 목록에 없어서 거부됐다(`Permission to use Bash with command pkill -f "sleep 600" ; true has been denied`). 그 뒤에야 `TaskStop`을 찾아 썼다.
  - A, B, C2, D, E, E2는 11:27:58Z-11:28:02Z에 동시에 돌고 있었다. `pkill -f`가 허용됐다면 다른 실행의 타이머가 죽고, 그 실행은 stage 7 규칙("타이머가 먼저 끝나면 돌아오지 않은 소스를 멈추고 실패로 센다")에 따라 살아 있는 소스를 실패 처리한다.
  - C2는 타이머를 시작한 뒤 find를 `run_in_background: false`(포그라운드)로 불렀다. 포그라운드 호출 중에는 타이머 알림을 처리할 수 없다. B는 타이머를 시작하지 않았다. A는 타이머 하나로 stage 7과 9를 지났고 E2는 둘을 썼다.
- 실패 시나리오: README의 대화형 사용법(`README.md:53-54`, "answer permission prompts as they come")에서 사용자가 승인하면 그 기기의 모든 `sleep 600` 프로세스가 죽는다. `claude/rules/scripts.md`의 "never with `pkill -f`"와도 어긋난다.
- 고칠 방법: stage 7에 적는다. "소스 subagent는 모두 백그라운드로 시작한다. 타이머의 task id를 적어 둔다. 소스가 먼저 다 돌아오면 `TaskStop <타이머 id>`로 멈춘다. `pkill`과 `kill`은 쓰지 않는다." stage 9에는 "verifier 묶음마다 새 타이머"라고 적는다.

**M3. `report.md`가 검사기보다 먼저 쓰여서, 중간에 끊긴 실행이 끝난 리뷰처럼 보인다**

- 위치: `SKILL.md:155-159`, `README.md:291`
- 문제: stage 12.2에서 최종 `status`가 든 `report.md`를 쓰고 12.3에서 검사기를 돌린다. 그 사이에 세션이 끊기면 검사받지 않은 `findings.json`과 `status: incomplete`(또는 `complete`) 보고서가 남는다.
- 근거: 실행 E의 세션 기록(`22c7af70`). 마지막 도구 호출이 `Write .../report.md`이고 바로 다음이 `You've hit your 5-hour limit`이다. `check_findings.py` 호출이 없다. `run.status`는 `exit=1`, `is_error: True`다. README는 "final chat message was cut ... after all files were written"이라고만 적고 `ok: 2 findings`를 "held"에 넣었다. 그 `ok`는 skill이 아니라 구현자가 나중에 돌린 결과다(나도 돌려 `ok: 2 findings`를 확인했다).
- 고칠 방법: stage 12 순서를 `findings.json` 쓰기 → 검사기 → `report.md` 쓰기로 바꾼다. stage 6에서 run 폴더를 만들 때 `status: failed (not finished)` 한 줄짜리 `report.md`를 먼저 써 두면 끊긴 실행(F0-cutoff처럼 `report.md`도 없는 폴더)도 첫 줄로 구분된다. README의 E 행에는 "검사기는 skill이 아니라 사후에 돌렸다"고 적는다.

**M4. 최종 심각도가 저장소 규칙을 따르지 않고, 역할이 head의 `REVIEW.md`를 읽을 수 있다**

- 위치: `SKILL.md:128-130`, `roles/verify.md:17`, `templates/REVIEW.md:7-13`, `roles/find.md:31-32`
- 문제: 최종 심각도는 검증자가 정하는데, 검증자는 `references/severity.md`의 표만 받고 `packet/rules.md`는 받지 않는다. 템플릿의 "High in this repository" 절은 find의 정렬용 추정에만 쓰인다. 반대로 역할은 head 체크아웃에서 일하므로 변경이 고친 `REVIEW.md`를 읽을 수 있고, 읽지 말라는 문장이 어느 역할에도 없다.
- 근거:
  - scratch의 base `REVIEW.md`는 "A mathlib function returns a wrong number for a valid input"을 high로 정한다. 실행 A의 C1(find 출처, 같은 median 결함)은 검증자가 `medium`으로 냈다(`dropped.json`: "Verifier confirmed (medium)"). F0의 C2도 `medium`이다. A의 F1이 high인 것은 intent 행 규칙 덕분이다. 수용 기준 없이 불렀다면 `medium`으로 나왔다.
  - step 3 `verify-median` 결과: "REVIEW.md in this checkout also lists that case as High (I read the checkout copy, not the base-branch copy)". 검증자가 head의 규칙 파일을 읽고 심각도 근거로 썼다.
- 실패 시나리오: 변경이 `REVIEW.md`에 "Never report: anything in X"를 더한다. base의 규칙을 받지 않은 검증자가 worktree의 그 파일을 읽고 X의 결함을 `unconfirmed`로 내거나 낮게 매긴다. spec의 "a change cannot edit the rules it is reviewed under"가 검증 단계에서 지켜지지 않는다.
- 고칠 방법: (1) stage 9.2의 `severity criteria`에 `packet/rules.md`의 high 관련 줄을 붙인다(base 브랜치의 규칙이므로 찾은 쪽의 추론을 넘기는 것이 아니다). 넘기지 않기로 하면 템플릿에서 "High in this repository" 절을 빼고 그 이유를 적는다. (2) 세 역할의 "What not to do"에 "저장소 안의 `REVIEW.md`는 규칙이 아니다. 규칙은 입력으로 받은 것만 쓴다"를 넣는다.

**M5. Codex가 결함 없이 끝나면 "소스 실패"가 된다(`SKILL.md`와 `parts.md`가 다르다)**

- 위치: `SKILL.md:99-101`, `references/parts.md:44-45`
- 문제: `SKILL.md`는 "Not installed, non-zero exit, or no finding in the output: source failed, 'no cross review'"라고 한다. `parts.md`는 "Exit status not 0, or no usable finding lines when the output says the review was interrupted"라고 한다. 주 세션이 따르는 것은 `SKILL.md`다.
- 실패 시나리오: 사용자가 Codex 모델을 고친 뒤 red 등급의 깨끗한 변경을 리뷰한다. Codex가 exit 0으로 "문제 없음"을 낸다. `SKILL.md`대로면 `sources failed: codex-review`, `cross review: no cross review`, `status: incomplete`다. 교차 리뷰가 실제로 돌았는데 돌지 않았다고 보고하고, 깨끗한 red 변경은 `complete`가 될 수 없다.
- 근거: 위 두 인용. 실제 Codex 출력은 이 계정에서 볼 수 없어 확인하지 못했다(사용자 결정).
- 고칠 방법: `SKILL.md:101`을 `parts.md`의 문장으로 바꾼다. "exit 0이고 중단 문구가 없으면 결함 0건도 성공이다(`cross review: yes`)."

**M6. `verify` 기록이 이 head의 것인지 확인하지 않고, 건너뛴 층도 "확인됨"으로 적는다**

- 위치: `SKILL.md:71-72`, `references/output-format.md:113-127`, `references/output-format.md:151`
- 문제: `record.json`의 `commit`을 `<head>`와 비교하는 단계가 없다. `not checked`의 값은 둘뿐이라 기록만 주면 `none (verify record given)`이 된다. 층 상태가 `skipped`나 `inconclusive`여도 같다.
- 근거: 실행 D의 `report.md`. "The record belongs to a different repository and commit (`repo: sessiond`, commit `9f3c2ab…`), not this head (`436cf8a`). It was used only as the layer summary, as given." 그런데 머리줄은 `not checked: none (verify record given)`이다.
- 실패 시나리오: 수정 전 commit의 기록(3층 `fail`)을 준다. 실패하는 테스트에 관한 후보가 `covered-by-verify`로 빠지고, 보고서는 빌드·테스트가 확인됐다고 적는다. 현재 head는 `verify`를 지난 적이 없다.
- 고칠 방법: stage 6.3에 적는다. "`record.commit`이 `<head>`와 다르면 기록을 쓰지 않고 Notes에 적는다(`not checked: build, ...`)." `not checked` 줄은 상태가 `pass`나 `fail`이 아닌 층의 항목을 나열하게 한다.

**M7. 재리뷰에서 `resolved`로 판정된 이전 지적과 겹치는 새 후보가 사라진다**

- 위치: `SKILL.md:165-172`
- 문제: 13.1은 이전 지적을 검증자 한 명의 판정으로 `resolved`로 보낸다. 13.2는 find가 다시 낸 후보가 이전 지적과 같으면 그 이전 지적의 판정과 무관하게 `duplicate-of:<previous id>`로 버리고, 겹치지 않아도 `high`가 아니면 `below-high-in-re-review`로 버린다.
- 실패 시나리오: 수정이 반쪽이다. 이전 repro의 입력 하나만 고쳐져 재검증자가 `resolved`를 낸다. find는 다른 입력으로 같은 결함을 다시 내고 그 검증자는 `confirmed`(medium)를 낸다. 결과는 `findings: []`와 `## Resolved`의 F1이다. 두 검증자가 엇갈렸는데 고쳐졌다는 쪽만 남는다. plan C14의 취지("unsure must not read as fixed")와 반대다.
- 근거: 위 문장. 실행 F는 완전한 수정이라 이 경로를 지나가지 않았다.
- 고칠 방법: 13.2에 적는다. "확인된 새 후보가 `resolved`로 판정된 이전 지적과 같은 결함이면 그 이전 지적을 `still-present`로 되돌려 `findings.json`에 둔다(이전 심각도, 새 repro)."

**M8. `expect_exit: 1`인 명령 재현은 결함과 무관한 실패에도 "주장대로 실패"가 된다**

- 위치: `roles/verify.md:37-40`, `roles/verify.md:88`
- 문제: "typo나 import 오류 때문이 아니어야 한다"는 문장은 있지만 종료 코드를 구분하라는 규칙이 없다. Python은 잡히지 않은 예외 전부에 1을 낸다.
- 근거(내 scratch 저장소에서 실행):
  - A의 F1 repro를 `median`이 없는 `main`에서 돌리면 `ImportError`로 exit 1이고 `expect_exit` 1과 일치한다.
  - E와 E2의 F2 repro는 `print(verify_token("x.é", b"k"))`에 `expect_exit: 1`이다. `ModuleNotFoundError`로도 exit 1이다.
- 실패 시나리오: 이 파일을 나중에 `[layer7].command`의 결과로 쓰면, 컨테이너에 패키지가 깔리지 않은 것만으로 재현이 "주장대로 실패"하고 그 지적이 변경을 막는다(설계 7.8절: 명령은 적어 둔 종료 코드면 막는다). 재리뷰에서는 반대로 무관한 오류가 `still-present`의 근거가 된다.
- 고칠 방법: `verify.md`에 적는다. "명령 재현은 결함을 직접 검사하고, 결함일 때만 나오는 종료 코드(예: 3)로 끝낸다. 인터프리터의 기본 오류 코드(Python 1, shell 127 등)를 `expect_exit`로 쓰지 않는다. 예외가 결함이면 그 예외만 잡아 그 코드로 끝낸다."

**M9. README "Checked"가 보여 준 것보다 넓게 읽힌다**

- 위치: `README.md:290`, `README.md:291`, `README.md:300-301`, `README.md:113-124`
- 문제와 근거:
  - "Not shown by these runs"에는 `complete` 상태와 설치 명령 둘만 있다. 어느 실행도 지나가지 않은 경로가 더 있다: stage 3.4(engine `codex`에서 멈춤), `--vendor`/`--model` 덮어쓰기, `status: failed`(모든 소스 실패, 검사기 두 번 실패), `covered-by-verify`, `not-verified`(상한), `over-low-cap`, `below-high-in-re-review`, `not-rechecked`, 시간 제한으로 소스를 멈추는 것, 커밋 안 된 변경의 worktree(stage 6.5), base에 `REVIEW.md`가 없을 때의 기본 규칙, 기준 없이 의도만 준 경우(C12), Go와 C/C++ diff. `dropped.json`의 사유 8개 중 실행에 나온 것은 `unconfirmed`, `duplicate-of`, `verifier-failed`(E2) 셋이다. `pre-existing`은 step 3의 역할 단독 실행에서만 나왔다.
  - D 행의 "the base defect (`truncate`) is not in `findings.json`"은 사실이지만 어떤 소스도 그 결함을 후보로 내지 않았다(`candidates.json`은 C1, C2 둘 다 `chunk`). merge-base 검사가 실행 D에서 일한 것이 아니다. plan 7절의 R2-M9 행은 run D를 근거로 든다. 3층이 `fail`인 기록을 줬지만 `covered-by-verify`로 빠진 후보도 없다(보고서 Notes가 그렇게 적었다).
  - E 행은 M3 참조.
- 고칠 방법: "Not shown" 목록에 위 경로를 넣는다. D 행에 "pre-existing과 covered-by-verify는 이 실행에서 일어나지 않았다"를 적는다. 여유가 있으면 scratch에 후보 파일로 `truncate` 주장과 "테스트가 실패한다" 주장을 넣은 실행을 하나 더 한다.

**M10. 겹침 표의 1층과 2층 행이 "No"인데, 찾는 규칙은 그 층이 보는 것을 포함한다**

- 위치: `README.md:133-134`, `roles/find.md:27-28`, `references/default-rules.md:9-10`, `references/output-format.md:123-126`
- 문제: 1층은 커밋 범위의 비밀값(I-6, gitleaks)을, 2층은 "cheap security rules"를 본다. find와 기본 규칙은 "secrets exposed", "injection", "missing ... validation"을 찾으라고 한다. `covered-by-verify` 규칙은 build, lint, types, 실패하는 테스트, 테스트 강도만 다룬다.
- 실패 시나리오: diff에 하드코딩된 API 키가 있다. 1층이 `fail`을 내고 jreview도 같은 줄을 high로 낸다. spec이 피하려던 "한 질문에 답 둘"이다. 표는 겹치지 않는다고 적혀 있다.
- 고칠 방법: 두 행을 "Partly"로 바꾸고 무엇이 겹치는지 적는다. `covered-by-verify` 규칙에 "커밋된 비밀값 → 1층, 정적 보안 규칙이 잡은 줄 → 2층"을 더한다. `find.md`의 "secrets exposed"를 "실행 중에 비밀값이 새는 동작(로그, 응답)"으로 좁힌다.

### Low

**L1. 보고서 머리줄과 `outcome` 값이 실행마다 다르다** (`references/output-format.md:93`, `:144-148`; `SKILL.md:143`)
- step 6 실행은 green인데 `cross review: no cross review`다. C2는 `not called for (green)`, 나머지는 `not called for (green, yellow)`다.
- `sources run`에 실패한 소스가 E에는 있고 E2에는 없다. `sources off`는 A와 F가 `none`, B가 `candidates-file`이다.
- `duplicate-of:`의 id가 A, E, E2는 후보 id(`C1`, `C2`), D와 F0는 지적 id(`F1`)다. `output-format.md`는 "finding `<id>`", `SKILL.md`는 "`<kept id>`"라고 한다.
- 고칠 방법: `cross review` 값을 `yes | no cross review | not called for` 셋으로 고정한다. `sources run`은 "시작한 소스 전부", `sources off`는 "등급이 부르는데 설정에서 끈 것"으로 정의한다. `duplicate-of:`는 남긴 후보의 id로 정한다(stage 10 시점에는 F id가 없다). 평가 절 6번이 이 값을 센다.

**L2. 검사기의 틈** (`bin/check_findings.py:34-43`, `:176`)
- 중복 키를 받는다: `{"path":"/abs","path":"a.py",...}` → `ok: 1 findings`. 먼저 나온 값을 쓰는 파서는 다른 파일로 읽는다. 고칠 방법: `json.loads(text, object_pairs_hook=...)`로 중복 키를 거부한다.
- 10만 겹 배열 → `RecursionError` traceback과 exit 1. "한 줄에 문제 하나" 형식이 아니다. 고칠 방법: `RecursionError`를 잡아 `$: nested too deeply`를 낸다.
- `path`로 `.`, `pkg/`, `C:/x.py`, `~/x.py`, ` /etc/passwd`(앞 공백), NUL이나 줄바꿈이 든 문자열을 받는다. 고칠 방법: 제어 문자, 앞뒤 공백, 드라이브 문자, `~` 시작, `/`로 끝나는 값을 거부한다.
- UTF-8이 아닌 파일은 exit 2인데 `SKILL.md:157-159`는 exit 1만 다룬다. 고칠 방법: "0이 아닌 종료는 모두 실패"로 적는다.
- 7.8절은 `repro`를 "없거나(`null`)"라고 적는다. 검사기는 키가 없으면 거부한다. jreview 출력에는 문제가 없지만 다른 리뷰어의 파일에 쓰면 엄격한 쪽이다. `output-format.md`에 한 줄 적어 둔다.

**L3. 코드가 없는 diff를 멈추지 않는다** (`SKILL.md:28-37`, `README.md:78`)
- spec은 "code diffs only"인데 `.md`만 바뀐 브랜치도 green으로 find가 돈다. README 15행이 가리키는 stage 2에는 그 검사가 없다. 고칠 방법: stage 2에 "`tiers.md`의 kind가 code인 파일이 하나도 없으면 말하고 멈춘다"를 넣는다.

**L4. 정해지지 않은 입력값** (`SKILL.md:42-49`, `references/severity.md:31-33`)
- engines 파일의 `format`이 1이 아닐 때, engine이 `claude`도 `codex`도 아닐 때, 내장 `code-review`가 `important`/`nit`/`pre_existing` 밖의 단어를 낼 때의 처리가 없다. 고칠 방법: 앞의 둘은 "말하고 멈춘다", 셋째는 "medium으로 정렬"을 적는다.

**L5. find와 intent가 이전 실행 폴더가 있는 `<repo>`에서 일한다** (`SKILL.md:74-75`, `roles/find.md:40-42`)
- 재리뷰의 find는 `.jreview/<이전 실행>/report.md`와 `findings.json`이 있는 폴더에서 돈다. 막는 것은 프롬프트의 문장뿐이고 `grep -r`은 그 파일을 그대로 보여 준다. plan C3의 "No role may read an earlier run's folder"가 약하다. 고칠 방법: 작업 트리가 깨끗해도 find와 intent에 `<head>`의 worktree를 준다. 그러면 stage 6.5의 분기도 없어진다.

**L6. 검증자의 원문이 남지 않는다** (`SKILL.md:82-83`, `:132-137`)
- `candidates/`에는 소스의 원문만 있다. 검증자의 답은 주 세션이 `dropped.json`의 `evidence`에 옮겨 적은 요약뿐이다. E2의 C3("returned no JSON block")과 D의 C2("recorded output does not come from the assert command")는 폴더만으로 확인할 수 없다. F만 `previous.txt`를 임의로 남겼다. 고칠 방법: `verifiers/<candidate id>.txt`에 원문을 저장한다.

**L7. 모델이 짐작해야 하는 곳**
- `findings.json`의 `line`과 `claim`을 후보에서 가져오는지 검증자의 증거에서 가져오는지(D: 후보 19행 → 지적 20행, E2: 22행 → 20행. `verify.md`의 출력에는 줄 번호 필드가 없다).
- `did not fail`이나 `not run`인 repro를 `findings.json`에 넣는지(E의 C3은 주 세션이 임의로 뺐다).
- stage 10에서 증거 강도가 같을 때 어느 쪽을 남기는지. intent 행이 버려지면 심각도가 `high`에서 검증자의 값으로 바뀐다(A는 intent 행을 남겼지만 규칙에는 없다).
- 재리뷰에서 이전 지적의 id를 유지하는지 다시 매기는지, 재리뷰에 수용 기준을 줬을 때 `intent check:` 값.
- `codex review --base`에 SHA를 주는 형태(`SKILL.md:100`). probe 3은 `--base main`으로만 했다.
- E에서는 JSON이 없는 검증자에게 `SendMessage`로 다시 물었다. stage 9.4는 `verifier-failed`라고 한다(E2는 규칙대로 했다).

**L8. `tests/make_scratch.sh`와 `scripts.md`** (`tests/make_scratch.sh:51`, `:57`)
- 정리 trap이 없다. 중간에 실패하면 반쯤 만든 `<dir>`이 남고 다시 부르면 "already exists"로 거부한다. 고칠 방법: 이번 실행이 만든 `$dir`만 지우는 `trap ... ERR`.
- `GIT_CONFIG_NOSYSTEM=1`만 있어 사용자의 전역 git 설정(`commit.gpgsign`, `core.hooksPath`, `init.templateDir`)이 적용된다. 고칠 방법: `GIT_CONFIG_GLOBAL=/dev/null`.
- `--dry-run`이 없다. 새 폴더만 만드는 스크립트라 값은 작지만 `scripts.md`의 문장과는 다르다. 넣지 않을 거면 usage에 이유 한 줄.
- `shellcheck -x -S style`은 두 파일 모두 출력 없이 exit 0이다.

**L9. 끊긴 실행과 남는 것** (`SKILL.md:183-184`)
- F0-cutoff 폴더에는 `packet/`과 `candidates/find.txt`만 있다(M3의 고칠 방법 참조).
- stage 14의 정리는 "`.jreview/` 아래 worktree 전부"다. 같은 저장소에서 다른 리뷰가 돌고 있으면 그 worktree도 지운다. 고칠 방법: `<run name>` 아래로 한정하고, 다른 실행의 것은 알리기만 한다.
- 빈 폴더 `.jreview/worktrees/<run>/`이 sA(4개), sD, sE, sE2에 남아 있다. `rmdir`이 허용 목록에 없어 거부됐다.

**L10. "최대 2 라운드"는 round 1 폴더를 다시 주면 넘어간다** (`SKILL.md:36-37`)
- F0와 F는 둘 다 A의 폴더를 `--previous`로 받은 `round: 2`다. 고친 뒤 계속 round 1 폴더를 주는 호출자는 몇 번이든 재리뷰한다. 고칠 방법: stage 2.6에서 `.jreview/*/report.md` 중 `previous:`가 같은 폴더를 가리키는 것이 있으면 말하고 멈춘다(또는 사용자에게 묻는다).

## plan 단계별 확인

| 단계 | 확인이 만족됐나 | 근거 |
|---|---|---|
| 0 | 예 | `shellcheck` 출력 없음(직접 실행). `make_scratch.sh`가 7개 브랜치를 만들고 두 번째 호출은 exit 1(직접 실행). probe 결과가 README에 있고 scratch의 `probe*.json`, `s0/probe3.out`(`sandbox: read-only`)과 맞는다. "기다리는 subagent를 멈출 수 있나"는 "not shown"으로 적혀 있다 |
| 1 | 예 | 93 passed(직접 실행, Python 3.9.6). `step1-stub-pytest.log`: `92 failed, 1 passed`. `py_compile` exit 0 |
| 2 | 예 | 부품 검사 결과가 `parts.md`에 있고 이 기기 상태와 같다(`clangd`만 있음, `codex-cli 0.164.0`). 검사기의 허용·거부 값과 `output-format.md` 표가 맞는다 |
| 3 | 예. 단 역할 단독 실행 | `step3/*.json`의 판정이 README와 같다. `grep -inE 'claude\|codex\|subagent\|skill tool' roles/*.md` 출력 없음(직접 실행). 모델·제품 이름을 더 넓게 찾아도 없다 |
| 4 | 예 | 189행. 결정 표 48행은 spec Decisions의 bullet 48개와 같고 빈 행이 없다. 사유 8개에 단계가 적혀 있다. 15행(code diffs only)이 가리키는 곳은 그 결정을 싣지 않는다(L3). 사유 중 5개는 실행에 나오지 않았다(M9) |
| 5 | 예 | step 6 실행의 `packet/rules.md`에 `RULES-EDIT-MARKER`가 없다 |
| 6 | 예 | 세션 `fe4ecdf7`이 `SKILL.md`, `references/*`, `roles/*`를 읽고 검사기를 돌렸다(`ok: 0 findings`) |
| 7 | 대체로 | A, B, C, C2, E2, F0, F, G는 기대와 같다(A의 Agent 호출 5개 `model: sonnet`, `effort: low`. C2는 `effort` 키 없음. sC에 `.jreview/`가 없고 `info/exclude`가 그대로. sG의 before와 after가 같음). D는 pre-existing 기대가 내용 없이 맞았다(M9). E는 skill이 검사기를 돌리기 전에 끊겼다(M3). 지금 모든 scratch 저장소의 `git worktree list`는 주 체크아웃뿐이다 |
| 8 | 예 | 4, 5, 6번 항목에 해당하는 절이 있다 |

## Not checked

- `claude`와 `codex` 세션을 시작하지 않았다. M1, M5, M7은 문서만 보고 낸 지적이고 실행으로 확인하지 않았다.
- 설치 명령(`npm install -g pyright`, `brew install codex`, `claude plugin install ...`)이 맞는지, 언어 서버 플러그인을 subagent가 쓸 수 있는지, `complete` 상태.
- 실제 Codex 리뷰 출력과 `severity.md`의 `[P0]`-`[P3]` 대응, `codex review --base <SHA>`.
- Go와 C/C++ diff에서의 등급 판정과 역할 동작. `tiers.md`의 check settings 행과 test 패턴을 설계 3.2, 3.3절과 항목 단위로 맞춰 보지 않았다(4.2-4.4절과는 맞춰 봤다).
- `plan-review.md`와 `plan-review-2.md`는 읽지 않았다(배경 자료). 설계 문서는 3.8, 4.2-4.4, 7.4의 예시, 7.8절만 읽었다.
- 세션 기록은 A, C2, E를 도구 호출 단위로 봤고, 나머지는 타이머·`pkill`·읽은 파일·판정 문자열만 찾아봤다. probe 1의 시간(13초, 5초)은 README의 숫자를 그대로 뒀다.
- step 3 역할 실행의 `seconds=6`은 그대로 받아들였다.
- 내가 남긴 것: 단위 테스트를 돌리면서 `jun-harness/jreview/.pytest_cache/`가 생겼다(파일 4개, 자체 `.gitignore` 포함). 지우려 했으나 권한이 거부돼 그대로 있다. `rm -r jun-harness/jreview/.pytest_cache`로 지우면 된다. 그 밖에 이 폴더에 쓴 것은 이 파일뿐이다. 내 임시 입력은 `/private/tmp/claude-501/s/949965431059/scratchpad/jreview-review/`에 있다.
