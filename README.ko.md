# jero-to-n

[English](README.md)

코딩 에이전트용 개인 하네스의 설계다. 어떤 모델과 도구에서도 통하도록 적는다. 첫 부분은 jflow다.

jflow는 일(코드 변경이나 조사) 하나를 요청에서 리뷰를 마친 결과물까지 끌고 간다. 계획, 작업, 리뷰를 서로
다른 에이전트 세션이 하고, 모든 결과를 ledger 하나에 기록한다.

이 저장소에는 아직 코드 없이 설계만 둔다. 모델이나 에이전트 도구, 그 API가 바뀌어도 설계는 그대로 두는
것이 목적이다.

`docs/specs/`에 부분마다 파일 하나를 두고, 하나씩 더한다. 쓰는 법은
[docs/README.ko.md](docs/README.ko.md)에 있다.

| 스펙 | 내용 |
|---|---|
| [jflow](docs/specs/jflow.ko.md) | 역할, 단계, 검증, 기록, API와 새 도구의 합격 기준. 초안이고 아직 합의하지 않았다 |

앞서 만든 것은 다른 브랜치에 있다.

| 브랜치 | 내용 |
|---|---|
| `main-before-concept` | 다시 시작하기 전의 `main`: 설정, 스킬, 첫 jflow와 jflow3 |
| `from-zero-base` | 빈 상태에서 다시 만든 설정, 훅, jflow |
| `jflow-any-engine` | 위와 같고, 도구마다 다른 명령을 파일로 따로 뺀 것 |
