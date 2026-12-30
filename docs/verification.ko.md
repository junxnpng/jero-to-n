---
name: verification
description: 작업이 끝났다고 말하기 전에 확인하는 방법과 남길 근거. 완료 기준을 정할 때와 결과를 검증할 때 읽는다
status: draft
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
[workflow](workflow.ko.md) 2절대로 찾고 `fact-match`로 확인한다. 이번 작업에서 고칠 수 없었으면 이유와 함께 `실패`로 적는다.
이것만으로는 리뷰에서 막지 않는다.

## 2. 무엇으로 판단하나

| 방식 | 쓰는 때 | 근거 |
|---|---|---|
| 실행 | 명령으로 판단할 수 있다. 되도록 이것을 쓴다 | 명령, 종료 코드, 출력의 핵심 줄 |
| 열어 보기 | 실행으로 알 수 없다. 작업 에이전트가 보고, 리뷰 에이전트가 다시 본다 | 파일과 줄, 화면, 원문 링크 |
| 사용자 | 취향이나 사용자만 아는 것 | 사용자의 답. 답이 없으면 "확인 안 함"으로 두고 알린다 |

결과는 `통과`, `실패`, `확인 안 함` 셋뿐이다.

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
| 평가용 테스트: 모델의 점수 비교 | `baseline`, `held-out-eval`, `repro-checklist` | `ablation`, `training-sanity` |
| 프롬프트, 에이전트 | `task-eval` | `model-judge` |
| 데이터 이전과 처리 | `reconciliation`, `data-validation` | `restore-test` |
| 조사 | `source-trace` | `claim-check`, `lateral-reading`, `evidence-grade` |
| 문서 | `fact-match`, `doc-examples`, `link-check` | `fresh-reader`, `claim-check` |
| 화면, UI | `end-to-end`, `visual-diff` | `accessibility-check`, `fresh-reader`, `user-check` |
| 설정, 시스템, 배포 | `dry-run`, `state-readback` | `smoke-test`, `canary`, `restore-test`, `fault-injection` |
| 보안 | `threat-model`, `static-analysis`, `secret-scan` | `vulnerability-scan`, `fuzzing` |

코드 작업은 여기에 빌드, 저장소가 쓰는 formatter와 linter, 바꾼 부분의 테스트, 전체 테스트(`regression-test`)를 더한다.

## 4. 위험에 맞추기

| 위험 | 예 | 검증 |
|---|---|---|
| 낮음 | 오타, 틀려도 피해가 작은 몇 줄짜리 변경, 짧은 답변 | 관련된 검사. 리뷰는 생략할 수 있고, 생략했다고 적는다 |
| 보통 | 대부분의 작업 | 3절의 방법과 리뷰 한 번 |
| 높음 | 인증, 암호, 동시성, 데이터 이전, 배포, 되돌리기 어려운 작업 | 보통에 더해, 구현을 모르는 에이전트가 완료 기준만 보고 테스트를 먼저 쓴다. 보고의 "직접 봐 주실 것"에 적는다 |

위험은 만들기 어려운 정도가 아니라 틀렸을 때의 피해로 정한다. 시작하기 전에 [workflow](workflow.ko.md)의 "위험" 칸에 적는다.
애매하면 한 단계 높게 본다.

## 5. 하지 않는 것

- 기존 테스트나 검사 설정이 틀렸으면 멈추고 묻는다. 통과하려고 바꾸지 않는다.
- 실패한 검사를 통과할 때까지 그대로 다시 돌리지 않는다. 가끔 실패하면 몇 번 중 몇 번인지 보고한다.
- 테스트 입력만 통과하는 코드를 넣거나 오류를 숨기지 않는다.
- 돌리지 않은 검사의 결과를 짐작해 적지 않는다.

## 6. 보고

리뷰를 받았거나 완료 기준이 둘 이상인 작업에 이 형식을 쓴다. 더 작은 작업이면 무엇으로 확인했고 결과가 어땠는지 한 문장이면
된다. 사용자에게 하는 보고에는 이 한국어 형식을 쓴다.

```markdown
결과: 통과 | 실패 | 일부 확인 안 함
대상: <커밋이나 파일>

| 완료 기준 | 방법 이름 | 결과 | 근거 |
|---|---|---|---|

리뷰: <새 에이전트가 했음, 막는 지적과 처리 | 생략, 이유 | 확인 안 함, 이유>
확인 안 함: <항목과 이유, 없으면 "없음">
직접 봐 주실 것: <항목, 없으면 "없음">
```

기준 하나라도 실패하면 전체 결과는 `실패`다. 실패는 없고 확인하지 않은 기준이 있으면 `일부 확인 안 함`이다.

## 보장하지 않는 것

- 완료 기준을 잘못 정했으면 모두 통과해도 원하던 결과가 아닐 수 있다.
