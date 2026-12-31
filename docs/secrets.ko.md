---
name: secrets
description: 비밀번호, 키, 토큰을 값을 보지 않고 쓰는 방법. 로그인이나 서비스 호출처럼 그것이 필요한 명령을 실행하기 전에 읽는다
status: agreed
covers:
  - scripts/with-secret.sh
  - docs/tokens-example.env
  - scripts/check-json.sh
---

# 비밀번호, 키, 토큰

[English](secrets.md)

원칙은 하나다. **이름과 넘기는 방법만 알고, 값은 보지 않는다.** 하면 안 되는 것은 [guards](guards.ko.md) 1절에 있고, 여기에는
그러면서도 일을 하는 방법을 적는다.

## 1. 순서

1. `~/chief/secrets.jsonl`에서 할 일에 맞는 줄을 찾는다.
2. 도구가 스스로 로그인해 둔 것이면 목록에 줄이 없어도 그냥 실행한다. 이름이 필요 없다.
3. 아니면 그 이름에 값이 있는지 확인한다: `scripts/with-secret.sh --check HF_TOKEN`. `set`이나 `not set`만 나온다.
4. 그 이름만 넣어 명령을 실행한다: `scripts/with-secret.sh HF_TOKEN -- hf download MODEL`. 스크립트는 적은 이름만 명령에 넣어
   주고, 출력에 값이 나오면 `***`로 가린다.
5. 줄이 없거나 값이 없으면 [guards](guards.ko.md) 3절대로 그 부분을 건너뛰고, 어떤 이름이 무엇에 필요한지 사용자에게 알린다.
   값은 사용자가 파일에 `export 이름='값'` 한 줄로 직접 넣는다. 대화에 적어 달라고 하지 않는다. 그다음 사용자와
   대화하는 에이전트가 목록에 줄을 더한다.

`scripts/`는 세션이 읽은 [AGENTS.md](../AGENTS.ko.md) 옆에 있다. 다른 폴더에서는 전체 경로로 쓴다.

값은 `~/.config/my-secrets/tokens.env`에 있고, 어느 기계에서나 같은 경로다. 이 파일은 사용자의 것이라 사용자만 읽을 수
있게 하고(`chmod 600`), 에이전트는 열지 않는다. 에이전트가 검색하고 백업될 수도 있는 `~/chief`나 저장소에는 두지 않는다. 새
기계에서는 사용자가 이름만 있고 값은 없는 [tokens-example.env](tokens-example.env)를 복사해 만든다.

## 2. 이름 목록

`~/chief/secrets.jsonl`은 저장소에 두지 않는다. 이름만으로도 어떤 서비스를 쓰는지 드러날 수 있기 때문이다. 값은 적지 않는다.
한 줄이 할 일 하나다.

```json
{"task": "Download models and data from Hugging Face", "names": ["HF_TOKEN"], "how": "the program reads it", "limits": "read only"}
```

| 필드 | 적는 것 |
|---|---|
| `task` | 무엇에 쓰는지 |
| `names` | 변수 이름. 도구가 로그인을 스스로 갖고 있으면 비워 둔다 |
| `how` | 3절의 방법. 도구가 로그인을 스스로 갖고 있으면 `logged in` |
| `limits` | 쓰면 안 되는 일 |

- 목록에 있는 이름만, 그 줄의 일에만 쓰고, 그 이름이 속한 서비스에만 보낸다.
- `task`가 비어 있으면 아직 용도를 정하지 않은 이름이다. 쓰지 않는다.
- 목록에 있다고 허락한 것은 아니다. 남에게 보이거나, 돈이 들거나, 다른 기계를 바꾸는 일은 그대로 [guards](guards.ko.md) 2절을
  따른다.

### 들어갈 수 있는 이름

자주 쓰는 것이고, [tokens-example.env](tokens-example.env)와 같다. 고칠 때는 둘을 함께 고친다. 실제로 갖고 있는 이름은
`~/chief/secrets.jsonl`에만 적는다.

| 어디에 | 이름 | 넘기는 방법 |
|---|---|---|
| Hugging Face | `HF_TOKEN` | 프로그램이 읽는다 |
| GitHub | `GH_TOKEN` | `gh`가 읽는다. 로그인해 두었으면 필요 없다 |
| 모델 API | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | 공식 라이브러리가 읽는다 |
| 실험 기록 | `WANDB_API_KEY` | 프로그램이 읽는다 |
| 클라우드 | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | 프로그램이 읽는다 |
| 데이터베이스 | `PGPASSWORD` | `psql`이 읽는다 |
| 패키지 올리기 | `TWINE_USERNAME`, `TWINE_PASSWORD` | `twine`이 읽는다 |
| 이미지 저장소 | `REGISTRY_URL`, `REGISTRY_USERNAME`, `REGISTRY_TOKEN` | 토큰은 표준 입력: `docker login --password-stdin` |
| 이슈 관리 | `JIRA_URL`, `JIRA_USERNAME`, `JIRA_API_TOKEN` | 표준 입력: `curl --config -` |
| 알림 | `SLACK_WEBHOOK_URL` | 표준 입력: `curl --config -`. 주소 자체가 비밀 정보다 |
| 서버 관리(IPMI) | `IPMI_HOST`, `IPMI_USERNAME`, `IPMI_PASSWORD` | 비밀번호는 `ipmitool -E`가 읽는다 |

- 프로그램이 스스로 읽는 이름이 있으면 그 이름을 그대로 쓴다. 없으면 `<서비스>_<종류>`로 짓는다. 종류는 `URL`, `HOST`,
  `USERNAME`, `PASSWORD`, `TOKEN`, `API_KEY`, `API_TOKEN`, `WEBHOOK_URL` 중 하나다.
- `URL`, `HOST`, `USERNAME`은 비밀 정보가 아니다. 한 서비스에 쓰는 것을 모아 두려고 같은 파일에 넣은 것이라 인자로 넘겨도 된다:
  `docker login "$REGISTRY_URL" -u "$REGISTRY_USERNAME" --password-stdin`. 4절의 나머지는 이것에도 지킨다.
- 같은 서비스에 여러 개면 가운데에 구분을 넣는다: `IPMI_LAB1_PASSWORD`. 프로그램이 정해진 이름만 읽으면 명령 안에서 넘겨 준다:
  `with-secret.sh IPMI_LAB1_PASSWORD -- bash -c 'IPMI_PASSWORD="$IPMI_LAB1_PASSWORD" ipmitool -E …'`.
- 넣지 않는 것: SSH 개인 키, 브라우저나 앱의 로그인 세션, 복구 코드. 할 수 있는 일이 너무 많고 기한도 없다.

## 3. 넘기는 방법

명령에 적은 이름은 실행할 때 진짜 값으로 바뀐다. 인자로 넘기면 같은 기계의 다른 사람이 프로세스 목록에서 볼 수 있다.
프로그램이 되는 것 중 위에 있는 방법을 쓴다.

| 방법 | 예 |
|---|---|
| 도구 자체의 로그인 | `gh`, 에이전트를 쓰는 `ssh` |
| 프로그램이 변수를 스스로 읽는다 | `with-secret.sh HF_TOKEN -- hf download MODEL` |
| 표준 입력 | 아래 명령 |

```bash
with-secret.sh API_TOKEN -- bash -c 'printf "header = \"Authorization: Bearer %s\"\n" "$API_TOKEN" |
  curl -sS --config - https://api.example.com/items'
```

`$이름`이 든 부분은 위처럼 작은따옴표로 감싼다. 큰따옴표로 감싸면 지금 셸이 먼저 바꾸는데, 거기에는 값이 없어서 빈 채로
넘어간다.

## 4. 하지 않는 것

- 비밀 정보를 인자로 넘긴다: `-p "$PASSWORD"`, `-H "... $API_TOKEN"`.
- 보이게 만든다: `echo`, 변수 목록 출력, `set -x`, `curl -v`, 일부만 출력하기, 인코딩해서 출력하기.
- 어디든 적는다: 파일, 커밋, 기록, `run.json`, `env.txt`, 다른 에이전트에게 주는 지시. 이름만 적는다.

## 5. 값이 보였을 때

사용자가 대화에 직접 적었을 때도 같다. 다시 적지 않고, 쓰지 않고, 이름과 어디에서 보이는지, 새것으로 바꿔야 한다는 것을
사용자에게 알린다. 대화는 보관되므로 줄을 지우는 것으로는 되지 않는다.

## 보장하지 않는 것

- 값을 쓸 수 있는 에이전트는 볼 수도 있다. 스크립트는 실수를 막을 뿐 일부러 하는 것은 막지 못한다. 파일 읽기와 변수 목록
  출력은 도구로도 막아야 한다([guards](guards.ko.md) 4절).
- 스크립트는 값이 그대로 나올 때만 가린다. 인코딩하거나, 자르거나, 두 줄로 나뉜 것은 가리지 못하고, 두 값이 겹치면
  일부가 남는다. 아주 짧은 값은 우연히 같은 보통 글자까지 가린다.
- 명령이 도는 동안 값은 그 명령의 환경 변수에 있고, 같은 사용자의 다른 프로그램이 거기서 읽을 수 있다.
- 할 수 있는 일이 적고 기한이 짧은 토큰일수록 피해가 작다. 그런 토큰을 고르는 것은 사용자의 몫이다.
