# jero-to-n

[English](README.md)

코딩 에이전트와 일하는 방식을 적는다. 모델이나 도구가 바뀌어도 그대로 쓰는 것이 목적이다.

모델과 도구는 자주 바뀌고, 거기에 맞춰 만든 설정, hook, 스킬도 함께 바뀐다. 내가 에이전트에게 바라는 것은 잘 바뀌지 않는다.
그 부분을 `docs/`에 둔다. 새 모델은 이것을 먼저 읽고, 그 내용으로 자기 환경을 꾸린다.

```text
docs/  →  새 모델이 읽는다  →  설정, hook, 스킬을 꾸린다  →  AGENTS.md부터 읽으며 평소의 일을 한다
(유지)                        (모델이나 도구마다 새로 만든다)
```

새 모델이나 도구로 시작할 때는 이렇게 말한다: "`SETUP.md`를 읽고 이 도구를 설정해."

## 구조

```text
jero-to-n/
├── AGENTS.md                     입구. 세션마다 읽힌다
├── README.md                     이 문서
├── SETUP.md                      도구를 이 모든 것에 연결하는 순서
├── docs/                         일하는 방식의 원본. 어느 모델이나 도구에도 맞다
│   ├── workflow.md               여기부터 chief.md까지: 일할 때 읽는다
│   ├── guards.md
│   ├── communication.md
│   ├── verification.md
│   ├── review.md
│   ├── verification-methods.md
│   ├── history.md
│   ├── git.md
│   ├── compartments.md
│   ├── experiment.md
│   ├── secrets.md
│   ├── tokens-example.env        비밀 정보의 이름만 있는 견본. 새 기계에서 복사한다
│   ├── scripts.md
│   ├── chief.md
│   ├── model-onboarding.md       여기부터 README.md까지: 환경을 꾸릴 때 읽는다
│   ├── settings.md
│   ├── skills.md
│   ├── lessons.jsonl             되풀이된 실수와 말. 정해지기 전까지. 첫 줄이 생길 때 만든다
│   ├── pending.jsonl             아직 정하지 않은 것. 한 줄에 JSON 하나
│   ├── README.md
│   └── example.md                새 문서를 쓸 때 복사하는 견본
├── personal/                     참고하는 내용. 나에게만, 지금만 맞는 것
│   ├── models.md
│   ├── environment.md
│   └── people.md
├── skills/                       내 스킬의 원본. 스킬마다 폴더 하나
└── scripts/                      docs/가 바라는 것을 갖춘다
    ├── install-chief.sh
    ├── test-install-chief.sh
    ├── collect-env.sh
    ├── test-collect-env.sh
    ├── with-secret.sh
    ├── test-with-secret.sh
    ├── log.sh
    ├── test-log.sh
    ├── check-json.sh
    ├── test-check-json.sh
    ├── connect.py
    ├── test-connect.py
    ├── hooks/                    금지된 명령을 막는 hook. 여러 도구가 함께 쓴다
    └── test-hooks.py
```

한국어판(`<이름>.ko.md`)은 여기서 뺐다. 요청, 결정, 결과의 기록과 chief의 작업 폴더는 이 저장소가 아니라 기계마다
`~/chief`에 있다. 테스트에 쓰는 기계와 평가용 테스트의 실행에 대한 것도 거기 있다.

| 경로 | 역할 | 바뀌는 때 |
|---|---|---|
| [AGENTS.md](AGENTS.ko.md) | 평소에 일할 때의 입구. 세션마다 읽힌다. 언제나 지킬 것과, 언제 어떤 문서를 읽을지 | 규칙이나 문서를 더하거나 뺄 때 |
| [SETUP.md](SETUP.ko.md) | 코딩 도구를 이 저장소에 연결하는 순서: 지시, 권한, 설정, 스킬 | 도구에서 해 보니 빠지거나 틀린 단계가 있을 때 |
| [docs/](docs/README.ko.md) | 일하는 방식의 원본. 어느 모델이나 도구에도 맞다. 설정, hook, 스킬은 여기서 만들어 낸다 | 내가 일하는 방식이 바뀔 때 |
| [personal/](personal/) | 참고하는 내용이고 규칙은 아니다. 나에게만, 지금만 맞는 것: 모델, 내 컴퓨터, 챙겨 보는 사람과 블로그. 한국어만 둔다 | 기계나 모델이 바뀔 때 |
| [scripts/](scripts/) | `docs/`가 바라는 것을 갖추는 스크립트. `install-chief.sh`는 Claude Code용 `chief` 명령을 `~/.zshrc`나 `~/.bashrc`에 넣는다. `collect-env.sh`는 테스트할 기계의 하드웨어, 소프트웨어, 설정을 뽑는다. `with-secret.sh`는 고른 비밀 정보만 넣어 명령을 돌리고 값을 가린다. `log.sh`는 chief의 기록에 한 줄을 더한다. `check-json.sh`는 에이전트끼리 남기고 주고받는 JSON 파일을 검사한다. `connect.py`는 도구를 이 저장소에 연결하고, 백업하고, 되돌린다. `hooks/`는 [guards](docs/guards.ko.md)가 금지한 것을 막는다 | 도구가 바뀔 때 |
| [skills/](skills/README.ko.md) | 내 스킬의 원본과 그 테스트. 스킬마다 폴더 하나다. 도구에는 링크한다 | 스킬을 더하거나 고치거나 뺄 때 |

`<이름>.ko.md`는 내가 읽는 한국어판이다. 에이전트는 영어판 `<이름>.md`를 읽고, 나에게 하는 보고의
형식만 한국어판에서 본다.

## 문서

### 일할 때 읽는 것

| 문서 | 정하는 것 |
|---|---|
| [workflow](docs/workflow.ko.md) | 작업을 맡기고, 진행하고, 검증하고, 내보내는 방식 |
| [guards](docs/guards.ko.md) | 절대 하지 않는 것과 허락이 필요한 것 |
| [communication](docs/communication.ko.md) | 나에게 답, 보고, 질문을 쓰는 방법 |
| [verification](docs/verification.ko.md) | 언제 얼마나 확인하는지, 보고 |
| [review](docs/review.ko.md) | 누가 결과를 리뷰하는지, 무엇이 막을 수 있는지, 막히면 어떻게 하는지 |
| [verification-methods](docs/verification-methods.ko.md) | 검증 방법 목록과 출처 |
| [history](docs/history.ko.md) | chief가 기록에 언제 무엇을 덧붙이는지 |
| [git](docs/git.ko.md) | 브랜치, 커밋, PR. 머지까지 |
| [compartments](docs/compartments.ko.md) | 회사 것과 개인 것의 분리, 각각 푸시해도 되는 곳 |
| [experiment](docs/experiment.ko.md) | 검증용 테스트와 평가용 테스트를 돌리는 방법과 남길 것 |
| [secrets](docs/secrets.ko.md) | 비밀번호, 키, 토큰을 값을 보지 않고 쓰는 방법 |
| [scripts](docs/scripts.ko.md) | 무언가를 바꾸는 스크립트를 쓰고, 시험하고, 처음 돌리는 방법과 사용자에게 명령을 주는 방법 |
| [chief](docs/chief.ko.md) | 세션 하나가 여러 작업을 맡기고 보고하는 방식 |

### 환경을 꾸릴 때 읽는 것

| 문서 | 정하는 것 |
|---|---|
| [SETUP](SETUP.ko.md) | 도구를 연결하는 순서. 여기서 시작한다 |
| [model-onboarding](docs/model-onboarding.ko.md) | 새 모델을 시험하고 무엇에 쓸지 정하는 법 |
| [settings](docs/settings.ko.md) | 모든 도구에 공통으로 두고 싶은 설정 |
| [skills](docs/skills.ko.md) | 언제 어떤 스킬을 쓰고, 무엇을 스킬로 만드는지 |
| [pending.jsonl](docs/pending.jsonl) | 아직 정하지 않은 것과 더 낫게 만들 아이디어(영어). 이 문서들을 고치거나 도구를 설정할 때 읽는다. 쓰는 법은 [workflow](docs/workflow.ko.md) 6절 |
| [docs/README](docs/README.ko.md) | 이 문서들의 목적과 쓰는 법 |

### 참고하는 내용

| 파일 | 내용 |
|---|---|
| [models](personal/models.md) | 어느 모델이 만들고 어느 모델이 리뷰하는지 |
| [environment](personal/environment.md) | 내 컴퓨터의 사양 |
| [people](personal/people.md) | 챙겨 보는 사람과 블로그 |

`docs/`의 문서 맨 위에 있는 `status`가 내가 확정한 것(`agreed`)인지 초안(`draft`)인지 알려 준다.

앞서 만든 것은 다른 브랜치에 있다: `main-before-clean`(jflow 설계)과 `main-before-concept`(설정, 스킬의 옛 메모, 첫
jflow와 jflow3).
