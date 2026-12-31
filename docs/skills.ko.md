---
name: skills
description: 어느 단계에서 어떤 스킬을 쓰는지, 무엇을 스킬로 만드는지. 스킬을 고르거나 더하거나 정리할 때 읽는다
status: agreed
covers:
  - skills/
---

# 스킬

[English](skills.md)

문서는 무엇을 지킬지 적고, 스킬은 어떻게 하는지 적는다. 단계는 [workflow](workflow.ko.md)의 단계다.

## 1. 단계마다 쓰는 스킬

| 단계 | 스킬 | 쓰는 때 |
|---|---|---|
| 맡기기 | `spec-interview` | 정할 것이 많아 한 번 묻는 것으로 끝나지 않는다 |
| 진행: 조사 | `web-research` | 원문을 확인하고 근거를 파일로 남겨야 한다 |
| 진행: 글 | `writing-doc` | 영어 기술 문서. `technical-writing`과 `unslop`을 바탕으로 한다 |
| 진행: 발표 자료 | `making-slides` | 나머지 넷(`outlining-talks`, `drawing-diagrams`, `building-decks`, `reviewing-slides`)을 이끈다 |
| 진행: 버그 | `tdd` | 실패하는 테스트를 먼저 쓰기 쉬운 버그 |
| 검증: 작업 에이전트 | `jverify-run` | 커밋한 Go 변경의 코드 검사 |
| 검증: 작업 에이전트 | `jreview` | 위험이 높은 코드 변경. 리뷰를 받기 전에 |
| 배우기 | `correct` | 되풀이된 실수를 고치기로 사용자가 정했다([workflow](workflow.ko.md) 6절) |

- [verification](verification.ko.md)은 모든 작업에 적용한다. `jverify-run`은 그 검사의 일부를 돌릴 뿐이다.
- `jreview`는 [review](review.ko.md)의 리뷰를 대신하지 않는다. 작업 에이전트가 그 전에 돌리고, 출력을 요청 파일의
  `already_run`에 넣는다. 다른 에이전트를 띄우므로 리뷰 에이전트는 돌리지 않는다. 코드를 바깥 서비스로 보내는 단계에는 허락이
  필요하다([guards](guards.ko.md) 2절).
- `jreview-*`와 나머지 `jverify-*`는 위의 둘이 부르는 부품이다. 직접 고를 일은 드물다.
- `spec-interview`, `tdd`, `correct`는 사용자가 불러야만 시작된다. 이름을 대고 제안한다.
- 원본은 [skills/](../skills/README.ko.md)에 있고, 스킬마다 필요한 것도 거기에 있다. 쓰는 도구에 연결되어 있지 않으면 문서대로
  그 단계를 하고 사용자에게 알린다.

## 2. 스킬로 만드는 것

둘 중 하나면 된다.

- 같은 절차를 세 번 이상 되풀이했고, 순서나 빠짐없음이 중요하다.
- 스크립트나 템플릿처럼 글만으로 되지 않는 것이 있다.

모델이 시키지 않아도 잘하는 일은 만들지 않는다. 늘 지킬 규칙은 스킬이 아니라 문서에 적는다.

## 3. 쓰는 법

- 여러 도구가 읽는 `SKILL.md` 형식을 쓴다. 한 도구에만 있는 기능이 필요하면 없을 때의 방법도 적는다.
- 원본은 [skills/](../skills/README.ko.md)에 두고 도구마다 연결한다. 복사본을 두지 않는다.
- 그곳의 표에 더한다. 스킬을 고칠 때마다 `skills/tests/run.sh`를 돌린다.
- 다른 문서의 규칙을 옮겨 적지 않고 가리킨다.
- 새 모델이 나오면 스킬을 끄고도 같은 결과가 나오는지 본다. 아직 쓰는 모든 모델에서 같으면 스킬을 지우자고 제안한다. 새
  모델에서만 같으면 스킬은 두고 [personal/models.md](../personal/models.md)에 적어 둔다.

## 보장하지 않는 것

- 모델이 알맞은 스킬을 스스로 고른다는 보장은 없다. 꼭 써야 하면 이름을 말한다.

## 아직 정하지 않은 것

- `jverify-*`와 `jreview-*`를 더 적은 수로 합칠지. 실제로 잡아낸 것을 보고 정한다.
