---
name: verification
description: 작업이 끝났다고 말하기 전에 확인하는 방법과 남길 근거. 완료 기준을 정할 때와 결과를 검증할 때 읽는다
status: agreed
covers:
  - scripts/check-json.sh
---

# 검증 방식

[English](verification.md)

원칙은 하나다. **근거가 없는 기준은 통과가 아니라 "확인 안 함"이다.**

## 1. 순서

1. 만들기 전에 완료 기준마다 확인할 방법을 [verification-methods](verification-methods.ko.md)에서 고른다.
2. 새 검사는 작업 전 상태에서도 돌려 본다. 바뀐 것을 보는 검사는 그때 실패해야 하고, 나머지가 그대로인지 보는 검사는
   그때도 통과해야 한다. 그렇지 않으면 검사부터 고친다.
3. 작업 에이전트가 싼 검사부터 돌리고, 실패하면 고친다.
4. 작업의 맥락이 없는 새 에이전트가 최종 결과를 리뷰한다. 방법은 [review](review.ko.md)에 있다.
5. 고친 것이 있으면 영향받는 검사를 최종 결과에서 다시 돌린다. 앞의 통과는 이어지지 않는다.

바뀐 것을 설명하는 문서나, 바뀐 문서가 설명하는 구현이 있으면 "양쪽이 서로 맞다"도 완료 기준이다. 다른 쪽은
[workflow](workflow.ko.md) 2절대로 찾고 `fact-match`로 확인한다. 이번 작업에서 고칠 수 없었으면 이유와 함께 `fail`로 적는다.
이것만으로는 리뷰에서 막지 않는다.

## 2. 무엇으로 판단하나

| 방식 | 쓰는 때 | 근거 |
|---|---|---|
| 실행 | 명령으로 판단할 수 있다. 되도록 이것을 쓴다 | 명령, 종료 코드, 출력의 핵심 줄 |
| 열어 보기 | 실행으로 알 수 없다. 작업 에이전트가 보고, 리뷰 에이전트가 다시 본다 | 파일과 줄, 화면 캡처, 원문 링크 |
| 사용자 | 취향이나 사용자만 아는 것 | 사용자의 답. 답이 없으면 "확인 안 함"으로 두고 알린다 |

결과는 통과(`pass`), 실패(`fail`), 확인 안 함(`not checked`) 셋뿐이다.

원문, 로그, 다른 에이전트의 보고처럼 글이 근거일 때:

- 직접 열어 원문과 대조한 것만 인용한다. 요약은 다른 에이전트가 쓴 것도 근거가 있는 곳을 가리킬 뿐이다.
- 줄여 쓸 때 조건을 남긴다: 몇 개 중 몇 개인지, 어떤 집단인지, 어떤 구성인지, 어떤 정의인지.
- "유일하다", "반증됐다", "언제나" 같은 강한 결론에는 그것이 맞는 조건을 함께 쓰거나, 결론을 약하게 쓴다.

## 3. 작업의 종류마다 쓸 방법

출발점이지 고정된 목록이 아니다. 방법마다의 설명과 고르는 법은 [verification-methods](verification-methods.ko.md)에
있다. 기본 방법을 빼면 이유를 적는다.

| 종류 | 기본 | 맞으면 더할 것 |
|---|---|---|
| 새 기능 | `end-to-end`, `unit-test`, `before-after` | `property-test`, `integration-test`, `contract-test` |
| 버그 수정 | `before-after`, `regression-test` | `bisect`, `sanitizer` |
| 리팩터링 | `regression-test`, `differential-test`, `static-analysis` | `snapshot-test`, `mutation-test` |
| 성능(평가용 테스트일 때도) | `benchmark-compare`, `profiling` | `setup-randomization`, `use-method`, `load-test` |
| 평가용 테스트: 기대대로 도는가 | `smoke-test`, `end-to-end`, `state-readback` | `load-test`, `repro-checklist` |
| 평가용 테스트: 모델의 점수 비교 | `baseline`, `held-out-eval`, `repro-checklist` | `benchmark-compare`, `ablation`, `training-sanity` |
| 프롬프트, 에이전트 | `task-eval` | `model-judge` |
| 데이터 이전과 처리 | `reconciliation`, `data-validation` | `restore-test` |
| 조사 | `source-trace` | `claim-check`, `lateral-reading`, `evidence-grade` |
| 문서 | `fact-match`, `doc-examples`, `link-check` | `fresh-reader`, `claim-check` |
| 화면, UI | `end-to-end`, `visual-diff` | `accessibility-check`, `fresh-reader`, `user-check` |
| 설정, 시스템, 배포 | `dry-run`, `state-readback` | `smoke-test`, `canary`, `restore-test`, `fault-injection` |
| 보안 | `threat-model`, `static-analysis`, `secret-scan` | `vulnerability-scan`, `fuzzing` |

코드 작업은 여기에 빌드(`build`), 저장소가 쓰는 formatter와 linter(`static-analysis`), 바꾼 부분의 테스트, 전체
테스트(`regression-test`)를 더한다.

## 4. 위험에 맞추기

| 위험 | 예 | 검증 |
|---|---|---|
| 낮음 | 오타, 틀려도 피해가 작은 몇 줄짜리 변경, 짧은 답변 | 관련된 검사. 리뷰는 생략할 수 있고, 생략했다고 적는다 |
| 보통 | 대부분의 작업 | 3절의 방법과 리뷰 한 번 |
| 높음 | 인증, 암호, 동시성, 데이터 이전, 배포, 되돌리기 어려운 작업 | 보통에 더해, 구현을 모르는 에이전트가 완료 기준만 보고 테스트를 먼저 쓴다. 사용자가 볼 수 있게 보고의 `look_at`에 그 테스트를 적는다 |

위험은 만들기 어려운 정도가 아니라 틀렸을 때의 피해로 정한다. 시작하기 전에 [workflow](workflow.ko.md)의 "위험" 칸에 적는다.
애매하면 한 단계 높게 본다.

## 5. 하지 않는 것

- 기존 테스트나 검사 설정이 틀렸어도 통과하려고 바꾸지 않는다. [guards](guards.ko.md) 3절대로 묻는다.
- 실패한 검사를 통과할 때까지 그대로 다시 돌리지 않는다. 가끔 실패하면 몇 번 중 몇 번인지 보고한다.
- 테스트 입력만 통과하는 코드를 넣거나 오류를 숨기지 않는다.
- 돌리지 않은 검사의 결과를 짐작해 적지 않는다.

## 6. 보고

리뷰를 받았거나 완료 기준이 둘 이상인 작업에 쓴다. 더 작은 작업이면 무엇으로 확인했고 결과가 어땠는지 한 문장이면 된다.

**다른 에이전트에게: 작업 폴더의 `out/report.json`.** chief가 없는 세션은 파일 없이 사용자에게 아래 목록만 보여 준다.

```json
{
  "job": "1228-login-bug",
  "target": "https://github.com/example/my-app/pull/12, commit a1b2c3d",
  "criteria": [
    {"criterion": "Login works after the token expires", "method": "before-after", "result": "pass",
     "evidence": "go test ./auth: exit 0; the new test fails on the commit before"},
    {"criterion": "It works on Linux too", "method": "end-to-end", "result": "not checked",
     "evidence": "no Linux machine here"}
  ],
  "review": {"result": "pass", "rounds": 2, "note": "1 blocking finding, fixed"},
  "not_checked": ["Logging in from two devices at once: not part of the request"],
  "look_at": ["auth/session.go:42, how long a token holds"]
}
```

- `criteria`에는 `job.json`의 완료 기준을 모두 같은 말로 적는다. 더 넣어도 된다.
- 기준의 `result`는 `pass`, `fail`, `not checked` 중 하나다. `evidence`에는 2절의 근거를, 확인하지 않았으면 이유를 적는다. 긴
  출력은 파일에 두고 경로를 적는다.
- 리뷰의 `result`는 `pass`, `blocked`, `skipped`, `not checked` 중 하나다. `note`에는 막는 지적과 처리를, 생략했거나 받지
  못했으면 이유를 적는다.
- `not_checked`에는 그 밖에 확인하지 않았고 문제가 될 수 있는 것을 이유와 함께, `look_at`에는 사용자가 직접 볼 것을 적는다.
  리뷰에서 찾은, 작업 전부터 있던 문제도 `look_at`에 적는다.
- 전체 결과는 적지 않는다. `scripts/check-json.sh out/report.json`이 계산한다. 실패한 기준이 있거나 리뷰에서 막혔으면 `fail`,
  그렇지 않고 확인하지 않은 기준이나 리뷰가 있으면 `partly not checked`, 나머지는 `pass`다. 근거가 없는 결과와, 한 폴더 위
  `job.json`의 완료 기준이 빠진 보고는 거부한다. 근거가 맞는지는 리뷰에서 본다.

**사용자에게: 한국어 목록.** 표는 긴 명령이나 경로가 들어가면 좁은 화면에서 깨지므로 쓰지 않는다. 결과를 맨 앞에 쓰고 실패, 확인
안 함, 통과 순서로 적는다. 해당하는 것이 없는 묶음은 뺀다.

```markdown
**결과: 일부 확인 안 함** (통과 1, 실패 0, 확인 안 함 1)
대상: PR #12, 커밋 a1b2c3d

**확인 안 함**
- 리눅스에서도 동작한다
  - 이유: 리눅스 기계가 없음
- 그 밖에: 두 기기에서 동시에 로그인하는 경우. 요청에 없었음

**통과**
- 토큰이 만료돼도 로그인된다
  - 근거: `go test ./auth` 통과, 새 테스트가 고치기 전에는 실패

**리뷰:** 2번째에 통과. 막는 지적 1개는 고침
**직접 봐 주실 것:** `auth/session.go:42`의 토큰 유효 시간
```

## 보장하지 않는 것

- 완료 기준을 잘못 정했으면 모두 통과해도 원하던 결과가 아닐 수 있다.
