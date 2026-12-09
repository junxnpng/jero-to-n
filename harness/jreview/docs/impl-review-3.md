verdict: pass
open_high: 0
target: jun-harness/jreview (implementation)

# jreview 구현 리뷰 (3차)

리뷰한 날: 2026-12-06. 리뷰어: 1차, 2차 리뷰와 구현에 참여하지 않은 새 세션. `claude`와 `codex` 세션은 시작하지 않았다.

직접 한 것:

- 현재 파일 전부(`SKILL.md`, `roles/`, `references/`, `settings.yaml`, `templates/`, `bin/check_findings.py`, `README.md`)와 `spec.md`, `impl-review-2.md`, `impl-review-2-response.md`를 읽었다.
- 단위 테스트: `112 passed`(`-p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1`). `shellcheck -x -S style tests/make_scratch.sh tests/fake-codex/codex`: 출력 없음, exit 0. 복사된 실행 폴더의 `findings.json` 16개 모두 검사기 exit 0.
- 검사기 사본에서 `key_text`를 "키 그대로 돌려주기"로 되돌리고 테스트를 돌렸다: `3 failed, 109 passed`. 실패한 셋이 N10의 새 테스트 셋이다.
- `checkout`에서 실패하는 git 대역을 PATH 앞에 두고 `make_scratch.sh`를 내 scratch 대상으로 돌렸다(N5).
- 실행 H2와 D2의 복사 폴더를 전부 읽고, scratch 저장소의 원본 폴더와 `diff -r`로 견줬다(둘 다 같다). 두 실행의 세션 기록(주 세션의 도구 호출 전부, subagent의 명령)을 읽었다.
- H2 저장소의 merge base와 head에서 `mathlib/`를 내 scratch로 꺼내 명령 재현 하나를 양쪽에서 돌렸다(새 지적 T1).

High와 `Medium blocking`은 없다. 새 지적은 Medium 2건, Low 7건이다. 먼저 볼 것은 T1이다. 9.6의 명령 재현 규칙은 종료 코드만 보기 때문에, `verify.md`의 규칙대로 쓴 재현이 merge base에서 "함수에 그 인자가 없다"는 이유로 같은 코드로 끝나면 변경이 새로 넣은 결함이 `pre-existing`으로 버려진다.

먼저 알아 둘 사실: H2와 D2 세션이 읽은 `SKILL.md`는 252줄짜리이고, 지금 파일(240줄)은 두 실행이 끝난 뒤에 줄인 것이다. 지금 문장으로 돈 실행은 없다(T6).

## 2차 지적의 상태

| 지적 | 상태 | 근거와 남은 것 |
|---|---|---|
| N1 | 고침 (보고된 경우). 반대 방향의 새 틈은 T1, T3 | 아래 "N1과 9.6" 절 |
| N2 | 사용자 결정대로 바뀜. 실행 없음 | `SKILL.md:36-40`, `references/tiers.md:8-14`, `README.md:80`, `:418-420`. 좁힌 결과는 아래 "N2" 절. 2.6의 설명 문장 하나가 규칙과 어긋난다(T6) |
| N3 | 고침 | `references/output-format.md:137-144`가 `committed secrets`(1층)와 `static security rules`(2층)를 넣었고, `references/default-rules.md:19-22`에서 "값싼 정적 보안 규칙에 걸릴 것은 보고하지 말라"가 빠졌다. H2 머리줄: `not checked: committed secrets, build, lint, types, static security rules, test runs, test strength`. D2(1-4층 `pass`/`fail`): `none`. `skipped`·`inconclusive` 층과 비밀값이 든 diff는 실행이 없다. 고친 결과로 드러난 틈은 T2 |
| N4 | 고침 (문서만) | `SKILL.md:217-218`: "by meaning; lines are not compared". 실행 없음 |
| N5 | 고침 | `tests/make_scratch.sh:5` `set -Eeuo pipefail`. 직접 재현: 실패하는 git 대역으로 exit 1, "half-built folder moved to .../trap-out.failed-87237", 원래 `<dir>`은 남지 않았다 |
| N6 | 고침 (문서만) | `SKILL.md:183-185`, `references/severity.md:23-24`. H2에서는 defect 행이 중복 제거 전에 빠져서 이 규칙을 지나가지 않았다 |
| N7 | 고침 | 세 역할 파일에 "packet folder" 문구가 없다(`find.md:13-16`, `:42-44`, `intent.md:11-13`, `:36-37`, `verify.md:79-81`). `output-format.md:166`에 `skipped: re-review`. `severity.md:7`에 저장소 목록 예외. Codex를 끈 red는 `SKILL.md:123-124`, `:230-231`, `output-format.md:176-178`이 같은 말이다 |
| N8 | 고침 (문서만) | `SKILL.md:136-138`, `roles/verify.md:11-12`. H2의 intent 역할은 기준을 글자 그대로 인용해서 바꿔 넣는 경로는 지나가지 않았다. 여러 줄 기준에서의 틈은 T8 |
| N9 | 고침 | `README.md:321`(H 행의 C1), `:361-386`에 2차가 든 경로가 다 있다. 새 실행에 대한 빠진 것은 T4, T5, T6 |
| N10 | 고침 | `bin/check_findings.py:58-63`, `:85-87`, `:96`. 되돌린 검사기에서 새 테스트 셋만 실패한다(위). `"\ud800"`, 줄바꿈, 탭이 든 키 모두 한 줄, traceback 없음 |
| M7 | 고침 (문서만) | 남은 틈이던 N4가 고쳐졌다. 실행 없음. 줄이면서 "and leaves `## Resolved`"가 빠졌다(T6). 재리뷰에서 intent 출처 지적은 T9 |
| L7 | 고침 (문서만) | N6 |
| L8 | 고침 | N5 |
| L9 | 고침 | `SKILL.md:84-85`, `:151`, `:169`, `:233-235`. rH2와 rD2 저장소를 직접 봤다: `git worktree list`는 주 checkout뿐이고 `.jreview/worktrees/`는 비어 있다. `rmdir` 호출은 두 세션에 없다 |

## N1과 9.6 (merge base 재확인)

고친 내용은 둘이다. `roles/verify.md:41-51`이 판정에 쓴 입력과 merge base의 결과를 적게 하고, `SKILL.md:168-178`(9.6)이 확인된 defect 지적의 재현을 merge base worktree에서 주 세션이 한 번 더 돌린다.

요청받은 점검:

| 점검 | 결과 |
|---|---|
| "같은 방식으로 실패"가 따라 할 만큼 정확한가 | 명령: 종료 코드가 `expect_exit`와 같을 때(`SKILL.md:171`). 테스트: pytest가 1로 끝나고 그 테스트가 `AssertionError`로 실패할 때(`:172-175`). 문장은 분명하다. 평범한 `assert`가 실패해도 pytest 출력에 `test_x.py:3: AssertionError` 줄이 나오므로 확인할 수 있다(직접 돌려 봤다). 설계 7.8절의 "주장대로 실패"(명령은 적어 둔 종료 코드, 테스트는 실행되어 실패)와도 맞는다 |
| 무관한 이유로 merge base에서 못 도는 재현이 진짜 지적을 버리지 않는가 | 테스트: 지켜진다. import·name·attribute error는 "같은 방식이 아님", 수집 단계 오류는 exit 2, pytest 없음은 `AssertionError`가 아님. 명령: `expect_exit`가 3이고 실패가 잡히지 않는 예외(ImportError, 파일 없음)면 exit 1이라 지켜진다(D2). **지켜지지 않는 경우가 있다: 재현이 `verify.md:61-62`대로 결함의 예외를 잡아 3으로 끝내는데, merge base에서 같은 예외 종류가 "그 인자나 메서드가 없다"는 이유로 날 때다(T1).** `expect_exit`가 1인 경우도 같다(T1) |
| worktree 정리 | `SKILL.md:178`(9.3과 같이 제거), `:233-235`(`<run name>-*` 전부). D2: `-C1-base`, `-C2-base`를 만들고 지웠다. 끝난 뒤 `.jreview/worktrees/`가 비었다 |
| 실행 폴더 밖에 쓰지 않는가 | 지금 문장은 "write no file elsewhere"(`:170`)다. D2 세션은 이 문장이 없던 판으로 돌았고 `/tmp/jr_c1.txt`, `/tmp/jr_c2.txt`에 쓴 뒤 `rm -f`로 지웠다. 지금 문장으로 돈 실행은 없다. merge base 출력을 둘 자리가 정해져 있지 않다(T5) |
| M1 규칙(intent 행은 `pre-existing`으로 버리지 않는다) | 1회차 리뷰에서는 그대로다: `SKILL.md:161-162`, `:168-169`("never an intent row"), `:183-185`, `verify.md:37-40`, `severity.md:21-24`. H2: C2(intent)의 재현 `truncate("abcdefghij",5)`는 merge base에서도 exit 3인데 F1 `high`로 남았고 보고서에 "Merge-base check: not run (intent row)"가 있다. H2 세션 기록에 `-base` worktree 명령은 없다. 재리뷰에서는 문장이 비어 있다(T9) |

실행이 보여 준 것:

- D2: 확인된 defect 행 C1, C2(새 함수 `chunk`)에 9.6이 돌았다. merge base에서 `ImportError: cannot import name 'chunk'`, exit 1. `expect_exit` 3과 달라 F1이 남았다. 건드리지 않은 `truncate` 주장 C3은 검증자가 `pre-existing`을 냈다(재현 없음).
- H2: defect 행 C1, C3은 검증자가 `pre-existing`을 냈고(재현 없음), intent 행에는 9.6이 돌지 않았다.

어느 실행도 보여 주지 않은 것:

- 9.6이 "같은 방식으로 실패"를 보고 지적을 버리는 것. 규칙을 H의 C1 재현에 손으로 적용한 기록뿐이다(`N1-and-fix2/n1-repro.log`: 두 commit에서 `'abcde...' 8`, exit 3).
- 새 `verify.md`가 검증자의 틀린 `confirmed`를 막는다는 것. 옛 `verify.md`로 같은 주장을 다시 돌린 역할 실행도 `pre-existing`을 냈다(`n1-verify-before.json`). H2의 결과만으로는 새 문장의 효과를 알 수 없다.
- 종류가 `test`인 재현, 시간 초과, Python이 아닌 재현, 재리뷰(13.2)에서의 9.6.
- 지금 240줄 문장의 9.6("write no file elsewhere" 포함).

남은 한계(README `:413-417`이 일부 밝힘): 재현 없이 cited path로만 확인된 지적은 검증자의 읽기에 달려 있다. 테스트 재현이 `AssertionError`가 아닌 예외로 실패하는 결함(예: `KeyError`)은 merge base에서 똑같이 실패해도 남는다. Go와 C/C++ 테스트 재현은 돌리지 않는다. README는 뒤의 둘 가운데 "`AssertionError`만"이라는 조건을 적지 않았다.

## "Done when" 여섯 항목

| # | 항목 | 상태 | 근거 |
|---|---|---|---|
| 1 | 파일이 있고 skill을 부를 수 있다 | 충족 (경로 호출. 설치는 사용자 결정으로 보류) | 파일 전부 있음. H2, D2 세션이 `SKILL.md`, `references/`, `roles/`를 읽고 단계를 따랐다 |
| 2 | diff 하나에 `findings.json`과 보고서가 나오고 검사기가 받는다 | 충족 | H2, D2: skill이 돌린 `checker: ok: 1 findings`(세션 기록에서 검사기 호출이 최종 `report.md`보다 앞). 내가 돌린 검사기도 16개 모두 exit 0. Go, Python, C/C++ 코드 파일이 없는 diff는 2.6에서 멈춘다(사용자 결정) |
| 3 | `findings.json`이 layer-7 형식과 필드 단위로 같다 | 충족 | `tests/fixtures/findings-7.8.json`이 설계 1531-1558행과 `diff`로 같다. H2, D2 결과의 키가 7.8절과 같다 |
| 4 | 층별 겹침 표 | 충족 | `README.md:132-141`, 0-7층 8행 |
| 5 | 부품 목록, 설치법, 없을 때 동작 | 충족 | `README.md:143-159`, `references/parts.md` |
| 6 | 평가 세트 만드는 법과 채점 규칙 | 충족 | `README.md:161-198` |

## N2: 좁힌 2.6이 하는 일

규칙(`SKILL.md:36-38`): 바뀐 파일 가운데 `tiers.md`의 종류가 code이고 확장자가 `.go`, `.py`, `.c`, `.h`, `.cc`, `.cpp`, `.cxx`, `.hh`, `.hpp`, `.hxx`인 파일이 하나라도 있어야 한다. 실행으로 확인된 적은 없다.

리뷰되는 것:

- 위 조건의 파일이 하나라도 있는 diff 전체. 묶음의 `diff.patch`는 `git diff <mb> <head>` 그대로라서, Go 변경 옆의 SQL, JS, YAML, 테스트 변경도 역할이 본다. 등급도 모든 경로로 매긴다(`tiers.md:13-14`). 섞인 diff는 잘리지 않는다.
- 헤더만 바뀐 diff(`.h`, `.hh`, `.hpp`, `.hxx`).
- Python으로 쓴 migration만 바뀐 diff(`migrations/0007_x.py`, `alembic/versions/x.py`). `tiers.md`의 종류로 code이고 `.py`라서 규칙으로는 통과하고 red다. 그런데 `SKILL.md:39-40`의 설명("refuses diffs of only tests, config, migrations, deploy or docs")과 `tiers.md:12`("a migration")는 거절한다고 읽힌다. 규칙과 설명이 어긋난다(T6).

거절되는 것(파일을 남기지 않고 멈춘다):

- 테스트만: `test_*.py`, `*_test.py`, `conftest.py`, `*_test.go`, `*_test.c*`, 그리고 `testdata/`, `fixtures/` 아래의 `.py`·`.go`.
- 생성물만: `*_pb2.py`, `*.pb.go`, `*_gen.go`.
- config, data, build, lock, doc만(사용자 결정에 든 것).
- 다른 언어의 코드만: `.sh`, `.js`, `.ts`, `.rs`, `.java`, `.proto`, `.tf`, 확장자 없는 실행 스크립트(shebang이 python이어도).
- 세 언어에 속하지만 목록에 없는 확장자만: `.pyi`, `.pyx`, `.ipynb`, C++의 `.inl`, `.ipp`, `.tpp`, `.inc`, `.C`, `.c++`, 대문자 확장자.

spec과의 관계: spec은 "Review target: code diffs only"와 "Languages: Go, Python, some C/C++"를 Scope에 나란히 적었다. 언어 줄을 범위 제한으로 읽으면 좁힌 것은 spec과 맞는다. 다만 spec에 "다른 언어는 거절한다"는 문장은 없고, 좁히기 전에는 `.sh`만 바뀐 diff도 리뷰됐다(find 역할은 언어를 가리지 않는다). 사용자가 정할 것:

1. shell만 바뀐 diff. 이 저장소(`sync-from-vault.sh`, `setup.sh`)처럼 스크립트가 많은 곳에서는 jreview가 아무것도 하지 않는다. `claude/rules/scripts.md`는 되돌리기 어려운 스크립트에 새 세션의 리뷰를 요구한다.
2. 세 언어의 빠진 확장자(`.pyi`, `.inl`, `.ipp`, `.tpp` 등)를 목록에 넣을지.
3. Python migration을 리뷰할지. 리뷰한다면 2.6과 `tiers.md:12`의 설명을 고치고, 하지 않는다면 규칙에 예외를 적는다.

`references/parts.md:25`의 `clangd-lsp` 행에는 `.hxx`가 없다. `.hxx`만 바뀐 diff는 2.6을 지나지만 clangd 부품이 "필요"로 잡히지 않는다(T7).

## 새 지적

### Medium

**T1. 9.6의 명령 재현 규칙이 종료 코드만 봐서, 규칙대로 쓴 재현이 변경이 새로 넣은 결함을 `pre-existing`으로 버린다**

- 위치: `SKILL.md:171`, `roles/verify.md:47-49`, `:59-62`
- 문제: 테스트 재현에는 "import, name or attribute error는 테스트 대상이 새 코드라는 뜻: 같은 방식이 아님"이 있다(`SKILL.md:174-175`). 명령 재현에는 종료 코드 비교뿐이다. `verify.md:61-62`는 결함이 예외일 때 "그 예외만 잡아 3으로 끝내라"고 한다. Python에서 `TypeError`와 `AttributeError`는 결함의 예외이기도 하고, "merge base에 그 인자나 메서드가 없다"는 예외이기도 하다.
- 실패 시나리오: 변경이 `truncate`에 `ellipsis` 매개변수를 더한다. 주장은 "`ellipsis=None`이면 `TypeError`로 죽는다"다. 검증자는 `verify.md:47-49`대로 merge base가 받을 수 없던 입력(새 매개변수 값)으로 재현을 쓰고, `:61-62`대로 `except TypeError: sys.exit(3)`을 쓴다. head에서 exit 3, `confirmed`. 9.6: merge base에서 `truncate() got an unexpected keyword argument 'ellipsis'`도 `TypeError`라 exit 3. "같은 방식으로 실패"가 되어 `dropped:pre-existing`이다. 새 메서드의 `AttributeError`도 같다(merge base에 메서드가 없어 `AttributeError`).
- 근거: 직접 돌렸다. rH2 저장소의 merge base `2001face`와 head `75b42ab`에서 `mathlib/`를 꺼내 같은 명령을 돌렸다.
  - merge base: `TypeError("truncate() got an unexpected keyword argument 'ellipsis'")`, exit 3
  - head: `TypeError('can only concatenate str (not "NoneType") to str')`, exit 3
- 같은 틈의 다른 모양: `expect_exit`가 1인 재현. `verify.md:61`이 금지하지만 9.6에는 막는 문장이 없고, 1차 리뷰 M8 때는 검증자가 실제로 1을 썼다. merge base의 ImportError도 exit 1이다. Go에서는 `go run`이 프로그램의 종료 코드와 상관없이 1로 끝나므로(이 기기에 Go가 없어 돌려 보지 못했다) 3을 쓰기 어렵다.
- 영향: 검증자가 올바르게 확인한 지적이 `findings.json`에서 빠지고 `dropped.json`에 `pre-existing`으로 남는다. 보고서의 Findings 절에는 나오지 않는다.
- 고칠 방법:
  1. `SKILL.md:171`에 테스트 규칙과 같은 예외를 넣는다. "exit code가 `expect_exit`와 같고, `expect_exit`가 1, 2, 126, 127이 아니고, 출력에 import·name·attribute error나 인자에 대한 `TypeError`(unexpected keyword, positional arguments)가 없을 때만 같은 방식이다. 아니면 남긴다."
  2. `verify.md:59-62`에 한 줄을 더한다. "예외를 잡을 때는 `print(repr(e))`를 한 뒤 3으로 끝낸다. import와 입력 준비는 `try` 밖에 둔다." 그래야 1번의 출력 검사가 볼 것이 생긴다.
  3. `make_scratch.sh`의 `intent-gap`에 위 주장을 후보 파일로 넣은 실행을 하나 돌려 F로 남는지 본다.

**T2. `verify` 기록에서 2층이 `fail`이면 injection과 검증 누락 지적이 이유와 무관하게 버려진다**

- 위치: `references/output-format.md:130-135`, `README.md:136`, `references/default-rules.md:20-22`, `SKILL.md:140-141`
- 문제: N3을 고치면서 역할은 injection과 검증 누락을 항상 찾게 됐다(`default-rules.md:20-22`). 그 지적은 "값싼 정적 보안 규칙에 관한 주장"으로 분류되어 2층이 `fail`이면 `covered-by-verify`로 빠진다. 주 세션이 받는 것은 층별 상태 한 줄뿐이다(`output-format.md:128`: "No check details"). 2층이 왜 실패했는지 알 수 없다.
- 실패 시나리오: `verify` 기록의 2층이 format이나 lint 한 건으로 `fail`이다. 같은 diff가 문자열로 SQL을 만든다. 정적 보안 규칙은 그 줄을 잡지 못했다(또는 저장소 설정에서 꺼져 있다). find가 injection을 내고, 8.3이 `dropped:covered-by-verify`로 버린다. `verify` 쪽에도 그 지적은 없다. 어느 쪽 결과에도 injection이 없고 `not checked`는 `none`이다.
- 근거: 위 문장들. 실행은 없다(README `:381-382`가 "Not shown"에 둔다). 2차 리뷰 N3의 고칠 방법이 이 처리를 제안했고, 그대로 구현됐다.
- 고칠 방법: `output-format.md:130-135`에서 2층으로 버리는 대상을 "주장 자체가 build, lint, type 항목인 것"으로 좁힌다. 동작이나 보안 결함(injection, 검증 누락, 인가 누락)은 2층 상태와 무관하게 검증으로 보낸다. `static security rules`는 `not checked` 줄에만 남긴다. `README.md:136`을 같이 고친다.

### Low

**T3. `verify.md` 5번의 두 줄이 "새 호출자"를 양쪽에 다 넣었다** (`roles/verify.md:44-49`, `references/default-rules.md:17-18`, `roles/find.md:23`)

- 첫 줄: "pre-existing ... even when the change added a parameter, a caller or another input". 둘째 줄: "`confirmed` only with an input that the merge base ... could not accept at all (a new caller, a new parameter value, a removed guard)". 변경이 옛 함수에 나쁜 값을 넘기는 호출을 새로 더한 경우, "입력"을 옛 함수의 인자로 읽으면 첫 줄(`pre-existing`), 프로그램에 들어오는 입력으로 읽으면 둘째 줄(`confirmed`)이다.
- 검증자는 같은 프롬프트에서 `default-rules.md:17-18`("A defect counts only if the change adds it or makes it reachable")도 받는다. find는 "adds or makes reachable"을 찾는다.
- 재현을 옛 함수에 직접 쓰면 9.6이 merge base에서 같은 코드로 끝나는 것을 보고 버린다. 새 호출 경로를 거쳐 쓰면 남는다. 어느 쪽으로 쓸지가 위 두 줄의 읽기에 달렸다.
- H2의 `verifiers/C1.txt`에 엄격한 쪽 읽기가 한 번 보인다: "an input such as `ellipsis=\"…\"` could not be passed at the merge base. I still rate the claim pre-existing". H2에서는 기본값 입력이 같은 결함을 보여서 옳은 판정이다.
- 고칠 방법: 첫 줄에서 "a caller"를 빼고 한 문장을 더한다. "입력은 변경 전에도 있던 진입점(공개 함수, 명령, 요청)에 들어오는 값이다. 변경이 옛 코드에 나쁜 값을 넘기는 호출을 새로 더했으면 `pre-existing`이 아니다. 재현은 그 새 경로를 거쳐 쓴다." `README.md:433-435`의 문장도 맞춘다.

**T4. D2 세션이 1200초 wake-up을 걸어서, 3분에 끝난 리뷰의 프로세스가 21분 동안 남았다** (`SKILL.md:98-103`, `README.md:356-359`)

- D2 세션 기록: 15:19:57 UTC에 `ScheduleWakeup {"delaySeconds": 1200, ...}`(이유: "fallback in case source subagents never notify"). 최종 `report.md`는 15:22에 썼다. 15:40:00에 깨어나 "이미 끝났다"고 답하고 끝났다. `rD2/run.status`: `exit=0 seconds=1255`. H2는 `seconds=175`다. 깨어난 뒤 실행 폴더는 바뀌지 않았다(복사본과 `diff -r` 같음).
- `SKILL.md`에는 `sleep` 타이머 말고 다른 타이머를 금지하는 문장이 없다. README는 이 일을 적었지만 skill은 고치지 않았다. (README의 이 문단은 내가 리뷰하는 동안 00:40에 실제 결과로 고쳐졌다. 지금 문장은 `run.status`와 맞는다.)
- 영향: `claude -p`로 부르면 리뷰가 끝난 뒤에도 프로세스가 최대 wake-up 시간만큼 남는다. 바깥의 시간 제한이 더 짧으면 끝난 실행이 실패한 종료 코드로 죽는다(설계의 `[layer7] timeout_s`는 600이다).
- 고칠 방법: `SKILL.md:98-103`에 "타이머는 이 `sleep` 하나뿐이다. wake-up이나 다른 예약을 걸지 않는다"를 넣는다.

**T5. 9.6의 출력과 종료 코드를 둘 자리가 없다** (`SKILL.md:170`, `:178`, `references/output-format.md:6-15`, `:186-188`, `README.md:350`)

- 9.6은 "Note the result for the report"라고만 한다. D2 세션은 출력을 `/tmp/jr_c1.txt`, `/tmp/jr_c2.txt`에 쓰고 `rm -f`로 지웠다(14단계의 "nothing else is deleted"와도 어긋난다). 지금 문장 "write no file elsewhere"는 어디에 쓰라는 말이 없다.
- D2 세션은 C1의 확인을 두 번 돌렸다("once"가 아니다). 첫 명령은 `... | tail -1; echo "exit ${PIPESTATUS[0]}"`였고 zsh에서 값이 비어 `exit `만 나왔다. 종료 코드가 9.6의 유일한 판정 기준인데 잡는 방법이 정해져 있지 않다.
- README의 D2 행은 "the merge-base check ran for C1 and C2"라고 한다. 복사된 실행 폴더로 확인되는 것은 C1뿐이다(`report.md`의 한 줄). C2의 확인은 세션 기록에만 있다.
- `output-format.md:188`의 값 `did not fail`은 D2처럼 ImportError로 exit 1이 난 경우에도 쓰였다. 실패했지만 같은 방식이 아닌 경우다.
- 고칠 방법: 9.6에 명령 꼴을 적는다. `(cd <worktree> && <cmd>) > <run>/verifiers/<id>-base.txt 2>&1; echo "exit=$?" >> <run>/verifiers/<id>-base.txt`. `output-format.md`의 폴더 목록에 `verifiers/<id>-base.txt`를 넣고, 보고서 값을 `failed differently (exit N)` / `passed` / `not run`으로 나눈다.

**T6. 지금 `SKILL.md`(240줄)로 돈 실행이 없고, 줄이면서 틀리거나 흐려진 문장이 있다** (`SKILL.md:39-40`, `:170`, `:216-219`, `README.md:276`, `:335-359`)

- H2와 D2 세션의 첫 명령이 읽은 `SKILL.md`는 252줄이다. 지금 파일과 견주면 12곳이 다르다(2.6, 3.2, 6.2, 6.5, 8.1, 8.4, 9.6의 두 곳, 13.2, 14). 파일의 수정 시각은 00:31이고 두 실행은 00:19-00:22에 돌았다. README는 "240 after the second"와 9.6의 한 문장만 적고, 실행이 다른 판으로 돌았다는 것은 적지 않았다.
- `SKILL.md:39-40`: "This also refuses diffs of only tests, config, migrations, deploy or docs, which tiers.md rates red." `tiers.md`는 tests, config, docs를 red로 정하지 않는다. "migrations"는 `.py` migration을 통과시키는 바로 앞 규칙과 어긋난다(위 N2 절). 252줄 판은 "even where `references/tiers.md` would rate such paths red"였다.
- `SKILL.md:217-219`: `resolved`가 still-present로 돌아갈 때 "and leaves `## Resolved`"가 빠졌다. 같은 지적이 `findings.json`과 `## Resolved`에 함께 남을 수 있다.
- `SKILL.md:170`: "write no file elsewhere"는 T5.
- plan(`plan.md:320`)의 조건은 "under 240 lines"다. 파일은 정확히 240줄이다.
- 고칠 방법: 위 두 문장을 바로잡는다. README "Checked"에 "H2와 D2는 252줄 판으로 돌았고, 그 뒤 줄였다. 뜻이 바뀐 곳은 9.6의 한 문장"을 적는다. 줄 수가 모자라면 9.6의 세부(명령 꼴, 판정 표)를 `references/`의 새 절로 옮긴다.

**T7. 문서 사이의 어긋남** 

- `README.md:122`: `pre-existing` 행의 단계가 "8.2, 9.4"다. 9.6이 빠졌다(`output-format.md:100`에는 있다). plan의 검사 "every `reason` value ... is produced by a named stage"가 이 표를 가리킨다.
- `README.md:433-435`: "a defect whose code existed at the merge base but that the change makes reachable is not `pre-existing`". 지금 `verify.md:44-46`과 다르게 읽힌다(T3과 같이 고친다).
- `references/parts.md:25`: `clangd-lsp`의 "Needed when"에 `.hxx`가 없다(`SKILL.md:37`과 `tiers.md:10`에는 있다).

**T8. 8.1의 "that numbered line"은 여러 줄에 걸친 기준을 자른다** (`SKILL.md:136-138`)

- intent 역할의 `text`는 기준 전체다(`intent.md:50`). 기준이 파일에서 두 줄에 걸쳐 있으면 `text`는 "그 번호의 줄"과 다르다. 문장대로면 주장 안의 인용이 첫 줄로 바뀐다. 검증자는 잘린 기준으로 판정하고, 확인되면 `high`다.
- 고칠 방법: "that numbered line"을 "그 번호의 항목 전체(이어지는 줄 포함). 공백과 줄바꿈 차이는 다르다고 보지 않는다"로 바꾼다.

**T9. 재리뷰에서 intent 출처의 이전 지적에 9.6과 `kind`가 어떻게 적용되는지 문장이 없다** (`SKILL.md:211-221`, `:168-169`)

- 이전 `findings.json`에는 출처나 종류가 없다. 13.1은 "worktree as in stage 9, verifier with `mode: re-review`"라고만 하고 `kind`를 주라는 말이 없다. 9.6은 "every kept finding of kind `defect` with a repro"다. H2의 F1처럼 intent 출처이고 재현이 merge base에서도 실패하는 지적이 2회차에서 `still-present`로 남았을 때, 주 세션이 9.6을 적용하면 `pre-existing`으로 버려진다. M1이 막으려던 결과다.
- 13.2에서 find가 그 지적을 다시 내면 `kind: defect`로 검증되어 `pre-existing`이 된다. "A confirmed one"이 아니므로 `resolved`를 되돌리는 M7 규칙이 걸리지 않는다.
- 실행은 없다. 문장의 틈이다.
- 고칠 방법: 13에 한 줄을 넣는다. "9.6은 13.2의 새 후보에만 돈다. 이전 지적에는 돌지 않는다. 13.2의 후보가 이전 지적과 같은 path와 결함이면 검증자의 `pre-existing` 답과 9.6의 결과를 쓰지 않고 `duplicate-of:<previous id>`로 처리한다."

## Not checked

- `claude`와 `codex` 세션을 시작하지 않았다. T2, T3, T8, T9는 문서만 보고 낸 지적이다. T1은 내가 돌린 명령 하나와 문서에 근거하고, skill이 실제로 그 지적을 버리는 실행은 없다.
- Go와 C/C++ diff. 이 기기에 Go가 없어 `go run`의 종료 코드는 돌려 보지 못했다.
- 실제 Codex 리뷰 출력, 설치 명령, `complete` 상태, 언어 서버 플러그인(사용자 결정으로 볼 수 없다).
- 설계 문서는 7.8절과 4.2-4.4절만 읽었다. 7.4절은 읽지 않았다. `plan.md`는 320행 근처의 검사 문장만 봤다. `impl-review.md`와 `impl-review-response.md`는 M8의 제목만 봤다.
- 1차와 2차의 실행 폴더(A부터 H까지)는 검사기 통과만 다시 봤다. 2차 리뷰가 "고침"으로 적은 1차 지적(M1-M6, M8-M10, L1-L6, L10)은 다시 확인하지 않았다.
- D2와 H2의 subagent 기록은 Bash 명령만 봤다. D2의 C2 검증자가 `git show 43a523b --stat`을 한 번 불렀다(merge base commit의 메시지가 나온다). 변경의 commit 메시지는 아니어서 지적으로 올리지 않았다.
- `tests/make_scratch.sh`는 5행과 trap, 사용법만 읽고 실패 경로를 한 번 돌렸다. 정상 경로는 돌리지 않았다.
- 내가 남긴 것: 이 파일 하나. `jun-harness/jreview/` 안에 `__pycache__`나 `.pytest_cache`는 없다(실행 뒤 `find`로 확인). 임시 입력은 `/private/tmp/claude-501/s/949965431059/scratchpad/jreview-review-3/`에 있다(세션 기록에서 꺼낸 글, 되돌린 검사기 사본 `old/`, git 대역 `fakebin/`, `trap-out.failed-87237/`, H2의 `mb/`와 `head/` 사본, `pt/`).
