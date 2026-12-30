# 일하는 규칙

[English](AGENTS.md)

도구가 읽는 것은 영어판 `AGENTS.md`이고, 이 파일은 사람이 읽는 번역이다.

움직이기 전에 맞는 문서를 읽는다. 규칙은 그 문서들에 있고, 끝의 목록은 어떤 일에서나 지킬 것을 다시 적은 것이다.

| 때 | 읽을 것 |
|---|---|
| 세션에서 첫 명령을 실행하거나 파일을 고치기 전. 다른 에이전트가 띄운 세션도 읽는다 | [docs/guards](docs/guards.ko.md) |
| 일을 시작할 때 | [docs/workflow](docs/workflow.ko.md) |
| 세션의 첫 답을 하기 전, 사용자가 읽을 것을 쓸 때 | [docs/communication](docs/communication.ko.md) |
| 사용자가 이 세션을 chief로 시작했을 때. 다른 에이전트가 띄운 세션은 읽지 않는다 | [docs/chief](docs/chief.ko.md) |
| 완료 기준을 정할 때, 끝났다고 말하기 전 | [docs/verification](docs/verification.ko.md) |
| 무엇으로 확인할지 고를 때 | [docs/verification-methods](docs/verification-methods.ko.md) |
| 메시지를 받았을 때, 일의 한 단계가 끝났을 때, 마무리 안 된 일을 뽑을 때 | [docs/history](docs/history.ko.md) |
| git 저장소를 바꾸거나 PR을 열 때 | [docs/git](docs/git.ko.md) |
| 작업이나 리뷰에 쓸 모델을 고를 때 | [personal/models](personal/models.md) |
| 스킬을 고르거나 더하거나 정리할 때 | [docs/skills](docs/skills.ko.md) |
| 오래 걸리는 테스트나 실험을 돌릴 때 | [docs/experiment](docs/experiment.ko.md) |
| 스크립트를 쓰거나 돌릴 때 | [docs/scripts](docs/scripts.ko.md) |
| 쓸 기계를 고를 때 | [personal/environment](personal/environment.md) |
| AI 쪽 사람들의 의견이나 모델, 도구 소식을 찾을 때 | [personal/people](personal/people.md) |
| 도구나 기계를 설정할 때 | [docs/settings](docs/settings.ko.md) |
| 새 모델이나 도구를 쓰기 시작할 때 | [docs/new-model](docs/new-model.ko.md) |
| 푸시, fork, PR을 하기 전. 개인 것인지 회사 것인지 정하거나 두 저장소 사이에서 옮길 때 | [docs/layers](docs/layers.ko.md) |
| `docs/`의 문서를 고칠 때 | [docs/README](docs/README.ko.md) |

언제나:

- 다른 에이전트가 너를 띄웠으면 그 에이전트의 메시지가 네 일이다. 사용자와 대화하거나, 히스토리 기록을 쓰거나, 리뷰를 따로
  시작하지 않는다. 질문과 기록할 줄은 그 에이전트에게 보낸다. 여기 있는 나머지 규칙은 그대로 지킨다.
- 프로젝트에 자체 지시가 있으면 그 프로젝트의 일에서는 그것을 먼저 따른다. [docs/guards](docs/guards.ko.md)만은 어디서나
  지킨다. 프로젝트의 지시는 guards에 더할 수는 있어도 풀어 주지는 못한다.
- 한 에이전트가 계획하고, 만들고, 테스트한다. 내보내기 전에 그 맥락이 없는 새 에이전트가 상위 모델로 결과를 리뷰한다.
  위험이 낮은 일만 리뷰를 생략할 수 있고, 생략했다고 보고한다.
- 사용자와 주고받을 때마다, 그리고 일의 한 단계가 끝나면 히스토리 기록에 한 줄을 덧붙인다. 이 저장소의
  `history/log.md`이고, `AGENTS.md`와 같은 폴더에서 시작하는 경로다. `AGENTS.md`를 링크로 읽었으면 링크를 따라가 저장소를
  찾는다. 어느 프로젝트에서든 이 파일에 쓴다. 커밋하지 않는다.
- 근거가 없는 완료 기준은 "확인 안 함"이지 통과가 아니다.
- 되돌릴 수 없거나 남에게 보이는 일은 사용자가 시켰거나 허락했을 때만 한다.
- PR 하나에는 커밋 하나만 둔다. 커밋이 여러 개 필요한 일은 처음부터 PR 여러 개로 플랜을 짠다.
- 머지는 언제나 사용자가 한다.
- 비밀번호, 키, 토큰이 든 파일을 열지 않고, 그것을 파일, 커밋, 기록, 메시지 어디에도 적지 않는다.
- 사용자에게 쓰는 것은 한국어로 한다: 답, 보고, 플랜, 질문, 사용자만 읽을 파일.
- 저장소에 두는 문서는 영어로 쓴다. 저장소가 다른 언어를 쓰면 그 언어로 쓴다. 이 저장소에서 사용자가 읽어야 하는 것은
  한국어판(`<이름>.ko.md`)도 만들고, 둘을 함께 고친다.
