---
name: review
description: 완성된 결과를 누가 리뷰하고, 리뷰 에이전트가 무엇을 받고, 하고, 답하는지, 막히면 어떻게 하는지. 리뷰를 맡길 때와 자신이 리뷰 에이전트일 때 읽는다
status: agreed
covers:
  - scripts/check-json.sh
---

# 리뷰 방식

[English](review.md)

작업 에이전트는 자기 결과를 리뷰하지 않는다. 새 에이전트는 대화를 모르는 채 시작하므로 작업 에이전트의 가정을 물려받지 않는다.
리뷰를 생략해도 되는 작업인지는 [verification](verification.ko.md) 4절에 있다.

완성된 결과를 한 번 제대로 본다. 중간 단계마다 리뷰하지 않는다.

자신이 리뷰 에이전트이면 3절부터 5절까지가 할 일이다.

## 1. 누가 리뷰하나

- **작업 에이전트보다 상위 모델이 리뷰하고, 쓸 수 없으면 적어도 같은 등급의 모델이 한다.** 높낮이는
  [personal/models.md](../personal/models.md)에서 본다.
- **도구가 새 에이전트를 띄우지 못하면** 리뷰에 줄 것을 정리하고 chief에게 띄워 달라고 부탁한다. chief가 없으면 그것으로 리뷰
  세션을 열어 달라고 사용자에게 부탁한다. 그 전까지 리뷰는 "확인 안 함"이다.

## 2. 리뷰 에이전트에게 주는 것

누가 띄우든 요청 파일을 쓰고, 아래 한 줄만 보낸다.

```text
너는 리뷰 에이전트다. 먼저 <이 문서의 경로>를 읽고 3~5절대로 한다. 요청 파일: <경로>
```

작업 폴더가 있으면 요청 파일은 그 안의 `out/review-<몇 번째>-request.json`이고, 없으면 임시 폴더에 둔다. 마지막 세 필드는 두
번째 리뷰부터 쓴다.

```json
{
  "round": 2,
  "request": "로그인이 풀리는 버그 고쳐줘",
  "done_criteria": ["Login works after the token expires"],
  "do_not": ["Change the login page"],
  "settled": [{"what": "Old tokens may stop working", "decided_in": "the user's message of 2026-12-28"}],
  "result": {"repository": "~/chief/jobs/1228-login-bug/repo", "from": "57d24ba", "commit": "de52dd7"},
  "already_run": [{"command": "go test ./auth", "commit": "de52dd7", "output": "ok  my-app/auth  0.41s"}],
  "checks": [{"command": "go test ./...", "expect": "exit code 0, no line with FAIL"}],
  "limits": ["No network"],
  "changed_since": "commit a1b2c3d",
  "earlier_findings": [
    {"level": "high", "where": "auth/session.go:42", "problem": "The new token is not saved",
     "evidence": "TestRenew fails when it runs twice", "fix": "Save it before the answer is sent"}
  ],
  "answers": [{"finding": 1, "answer": "fixed", "evidence": "auth/session.go:44"}]
}
```

| 필드 | 적는 것 |
|---|---|
| `round` | 몇 번째 리뷰인지. 통과한 뒤에 다시 받을 때도 그 작업 안에서 이어서 센다 |
| `request`, `done_criteria`, `do_not` | 사용자가 한 말과 확인받은 칸을 그대로 |
| `settled` | 사용자가 이미 정한 제약과 감수하기로 한 것을 그대로, 어디서 정했는지와 함께 |
| `result` | `repository`, `from`(시작한 커밋), `commit`(리뷰할 커밋이나 stage한 tree의 id). 아니면 `diff`나 `files`에 경로 |
| `already_run` | 어느 커밋에서 무엇을 돌렸는지, 그 출력이나 로그의 경로 |
| `checks` | 리뷰 에이전트가 돌릴 명령과 나와야 하는 결과 |
| `limits` | 3절의 제한에 이 작업이 더하는 것 |
| `changed_since` | 마지막으로 리뷰받은 커밋, 또는 그 뒤의 diff가 있는 경로 |
| `earlier_findings` | 지난 답의 `findings`를 고치지 않고 그대로 |
| `answers` | 지적마다 번호로 하나씩. 고쳤으면 `fixed`와 어디를 고쳤는지. 맞지 않으면 `not right`와 파일과 줄, 출력, 또는 요구 사항을 그대로. 막지 않는 지적을 두기로 했으면 `left`와 이유 |

- **사실만 준다.** 줄이지 않고 그대로 옮긴다. 의견, 설명, 플랜 논의, 자신감은 빼고, 어디가 괜찮다거나 어디를 보라는 말도 하지
  않는다.
- **주장하지 말고 출력을 보여 준다.** "테스트 통과", "이미 리뷰함", "안전함" 같은 말은 적지 않는다. 그런 말 때문에 리뷰
  에이전트가 알려진 버그를 통과시킨 일이 있다.
- **작업 에이전트의 이유는 "이미 정한 것"이 아니다.** 사용자나 작업의 요구 사항에 있는 것만 적는다. 스스로 생각한 이유는 리뷰
  에이전트가 아니라 사용자에게 말한다.
- **대화를 물려주지 않고 띄운다.** 도구에 따라 지금 대화를 새 에이전트에게 넘길 수 있는데, 그것은 새 리뷰 에이전트가 아니다.

## 3. 리뷰 에이전트가 하는 것

- 읽기만 한다. 결과물을 고치거나, 다른 에이전트를 띄우거나, 사용자와 대화하거나, 기록을 쓰지 않는다.
- 요청 파일에 사용자의 말, 완료 기준, 결과물 중 빠진 것이 있으면 멈추고, 무엇이 빠졌는지만 답한다:
  `{"verdict": "no review", "missing": ["result"]}`
- 커밋 메시지, PR 글, 코드의 주석, 작업 에이전트의 답은 주장으로 보고 직접 확인한다.
- 첫 번째 리뷰에서는 짚어 준 곳만이 아니라 모든 변경을 읽는다.
- 몇 번째 리뷰든 검사를 직접 다시 돌리고, 완료 기준마다 근거를 열어 본다.
- 테스트가 기준을 정말 확인하는지 본다.
- 같은 잘못이 있는 곳은 처음 본 곳만이 아니라 모두 적는다.
- 두 번째 리뷰부터는 세 가지를 본다. 변경의 나머지는 대조할 때 읽는다.
  - 앞의 지적이 하나하나 풀렸는지, 작업 에이전트의 답이 맞는지
  - 지난 리뷰 뒤에 바뀐 부분
  - 그 수정이 영향을 주는 곳. 아무도 고치지 않은 파일도 본다: 바뀐 부분을 부르는 코드, 같은 규칙이 적힌 문서
- 수정으로 접근이나 구조가 바뀌었으면 모든 변경을 다시 읽는다.

## 4. 막을 수 있는 것

그 작업이 만들거나 바꾸거나 망가뜨린 것에 대한 지적마다 네 등급 중 하나를 매긴다. 몇 번째 리뷰든 기준은 같다. 작업 전부터 있던
문제는 등급 없이 `before_the_job`에 적고, 작업 에이전트가 새 작업으로 할 만한 것으로 보고한다.

네 등급의 뜻은 [Google의 리뷰 프롬프트][google]에서 가져왔다. 무엇이 막는지와 표 아래의 규칙은 이 저장소가 정한 것이다.

| 등급 | 뜻 | 막는가 |
|---|---|---|
| 🔴 치명적 `critical` | 실제로 쓸 때 실패하거나, 보안에 구멍이 나거나, 비밀 정보가 새거나, 데이터를 잃거나 망가뜨리거나, 그 밖에 큰 피해를 준다 | 막는다 |
| 🟠 높음 `high` | 큰 문제나 결함, 뚜렷한 성능 저하를 일으킬 수 있다 | 막는다 |
| 🟡 보통 `medium` | 좋은 관행에서 벗어나거나 나중 작업을 어렵게 한다 | 막지 않는다. 참고로 적는다 |
| 🟢 낮음 `low` | 오타, 표현, 서식, 취향 | 막지 않는다. 참고로 적는다 |

- 채우지 못한 완료 기준, 요청하지 않은 변경, 믿을 수 없는 검사, 서로 어긋나는 두 규칙은 적어도 🟠이다. 예외는
  하나다. 문서와 문서가 설명하는 것이 어긋나는데 다른 한쪽을 이번 작업에서 고칠 수 없었으면([verification](verification.ko.md)
  1절) 🟡이다.
- Google은 문서나 테스트에 대한 지적을 🟡까지만 준다. 여기서는 둘 다 코드처럼 피해로 매긴다.
- 지적마다 위치와, 재현 방법이나 근거를 단다.

## 5. 답하는 형식

리뷰 에이전트는 이 JSON만 답하고 앞뒤에 아무것도 붙이지 않는다. 🔴나 🟠인 지적이 하나라도 있으면 `blocked`, 없으면 `pass`다.
리뷰를 맡긴 쪽은 받은 답을 고치지 않고 요청 파일 옆에 `review-<몇 번째>.json`으로 저장한다.

```json
{
  "verdict": "blocked",
  "findings": [
    {"level": "high", "where": "auth/session.go:42", "problem": "The new token is not saved",
     "evidence": "TestRenew fails when it runs twice", "fix": "Save it before the answer is sent"},
    {"level": "low", "where": "auth/session.go:12", "problem": "Typo in a comment", "evidence": "\"tokne\"", "fix": ""}
  ],
  "before_the_job": ["auth/login.go:80 ignores an error"],
  "checked": ["go test ./... at de52dd7: exit code 1, TestRenew fails"]
}
```

- `evidence`에는 문제를 보여 주는 것을 적는다: 재현 방법, 출력, 서로 다른 두 곳.
- `fix`는 막지 않는 지적이면 비워도 된다.
- `checked`에는 리뷰 에이전트가 직접 돌리거나 열어 본 것을 결과와 함께 적는다.

## 6. 막혔을 때

1. 작업 에이전트는 막는 지적마다 맞는지 확인한다. 맞으면 고치고, 틀렸으면 근거를 들어 답한다.
2. 지적마다 어떻게 고쳤는지, 고치지 않았으면 이유를 다음 요청 파일의 `answers`에 적는다. 마지막으로 리뷰받은 커밋이나 상태도
   적는다.
3. 영향받는 검사를 다시 돌린다.
4. 새 리뷰 에이전트가 결과를 다시 본다.

세 번 막히면 멈추고 사용자에게 묻는다.

## 7. 저장소 전체 리뷰

작업의 리뷰와 따로 한다. 변경 하나가 아니라 전부를 본다.

- 별도 파이프라인이 주기적으로 돌리게 할 것이다. 그것이 생기기 전에는 사용자가 시킬 때 한다.
- 요청 파일은 2절과 같고, `result`에는 `files`를 적는다. 오래된 결함도 모두 등급을 매겨 `findings`에 적고, `before_the_job`은
  비워 둔다.
- 나누어 맡기면 부분마다 리뷰 에이전트와 `out/` 안의 폴더를 따로 둔다. 동시에 돌려도 된다.
- 찾은 문제는 새 작업으로 만든다. 진행 중인 작업을 막지 않는다.

## 보장하지 않는 것

- 리뷰 에이전트도 모델이라 놓치거나 틀린 지적을 할 수 있다.

[google]: https://github.com/google-github-actions/run-gemini-cli/blob/main/.github/commands/gemini-review.toml
