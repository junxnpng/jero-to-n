# 스킬

[English](README.md)

내 스킬의 원본이다. 스킬마다 폴더 하나다. 언제 어떤 스킬을 쓰고 언제 새로 만드는지는 [docs/skills](../docs/skills.ko.md)에 있다.
도구에는 복사하지 않고 폴더를 링크한다. 그래야 여기서 고치면 모든 곳에 반영된다.

## 들어 있는 것

"이름으로"는 `/tdd`처럼 사용자가 불러야만 시작된다는 뜻이다. 나머지는 모델도 시작할 수 있다.

| 스킬 | 하는 일 | 이름으로 |
|---|---|---|
| `spec-interview` | 질문마다 추천 답을 붙여 여러 차례 묻고, 스펙을 `~/chief/specs/`에 쓴다 | 예 |
| `web-research` | 에이전트 하나가 원문을 읽고, 주장마다 출처를 단 파일을 남긴다 | |
| `writing-doc` | 아래 둘을 써서 영어 기술 문서를 쓰고, 고치고, 검토한다 | |
| `technical-writing` | 문장과 구조의 기준 | |
| `unslop` | AI가 쓴 티를 번호 붙은 규칙으로 걷어 낸다 | |
| `making-slides` | 아래 넷을 써서 PowerPoint를 개요부터 검토까지 만든다. 설정은 그 폴더의 [README](making-slides/README.md) | |
| `outlining-talks` | 개요. 슬라이드 하나에 메시지 하나 | |
| `building-decks` | 템플릿이나 받은 파일의 정해진 슬라이드를 채운다 | |
| `drawing-diagrams` | draw.io, Mermaid, SVG 그림과 그 검사 | |
| `reviewing-slides` | 검사하고 그림으로 뽑아 결함 목록을 만든다 | |
| `tdd` | 실패하는 테스트를 먼저 쓰고 버그를 고친다 | 예 |
| `correct` | 되풀이된 실수를 타입, lint 규칙, 테스트로 막는다 | 예 |
| `jreview` | 아래 넷과 `jverify-grade`를 써서 브랜치를 한 번 리뷰한다 | |
| `jreview-find` | 브랜치가 새로 만든 것으로 의심되는 결함 | |
| `jreview-intent` | 완료 기준마다 코드와 대조 | |
| `jreview-sources` | 도구에 든 리뷰 기능과 Codex를 더 쓴다. Codex는 바깥 서비스다 | |
| `jreview-verify` | 의심마다 따로 확인하고 보고서를 쓴다 | |
| `jverify-run` | 커밋한 Go 변경에 필요한 아래 검사를 모두 돌려 판정 하나를 낸다 | |
| `jverify-basics` | "끝났다"의 뜻과, 통과하려고 하면 안 되는 일 | |
| `jverify-grade` | 변경의 위험과, 돌릴 검사 | |
| `jverify-intake` | 지우거나 건너뛰거나 약하게 만든 테스트, 느슨해진 설정, 새 의존성 | |
| `jverify-static` | 빌드, vet, linter, 알려진 취약점, 비밀 정보. 변경이 새로 만든 것만 낸다 | |
| `jverify-tests` | 바뀐 패키지의 테스트를 변경 전과 후에 | |
| `jverify-mutation` | 변경의 테스트가 정말 실패할 수 있는지 | |
| `jverify-review` | `jreview`의 지적마다 재현하는 테스트 | |
| `jverify-acceptance` | 만들지 않는 에이전트가 쓰고 잠근 인수 테스트 | |

- 다른 스킬을 쓰는 스킬은 옆 폴더에서 찾는다. 함께 링크한다.
- `testkit/`(결함을 심은 작은 Go 프로젝트)과 `tests/`는 테스트용이다. 스킬이 아니므로 링크하지 않는다.

## 필요한 것

- `jreview`: Claude Code. 이 도구의 이름으로 스킬과 에이전트를 부르기 때문이다. Codex CLI는 없어도 된다.
- `jverify-*`: git과 Python 3.11 이상. 검사에 따라 Go, staticcheck, govulncheck, gitleaks, gremlins. 도구가 없으면 통과가 아니라
  `unknown`이 나온다. 글에서는 스크립트를 `~/.claude/skills/` 아래의 것으로 부른다. 다른 도구에서는 링크한 폴더의 경로를 쓴다.
- 발표 자료: python-pptx가 있는 Python, LibreOffice, 그림에는 draw.io나 Mermaid. `making-slides/scripts/cfg.py --check`가 빠진
  것을 알려 준다.

## 테스트

```bash
bash skills/tests/run.sh                  # 전부 동시에, 1분쯤
bash skills/tests/run.sh jreview intake   # 이름에 이 말이 든 묶음만
```

모델을 부르지 않는다. `skills/jreview/tests/run.sh find`와 그 밖의 종류는 모델을 부르고 사용 한도를 쓴다. 나머지 스킬은 글뿐이라,
형식 말고는 써 봐야 제대로 되는지 안다.

## 어디서 왔나

| 스킬 | 출처 | 여기서 바꾼 것 |
|---|---|---|
| `tdd`, `correct` | [cursor/plugins](https://github.com/cursor/plugins)의 `4d5593ed`, `harness/pstack/claude-code/skills/`, MIT | 없음 |
| `technical-writing` | 위와 같음 | 뺀 것: Claude Code 어댑터 줄, 탭 들여쓰기, swarm 로그 규칙. 더한 것: 한국어에 대한 한 줄. 설명을 새로 썼고 `writing-doc`이 부를 수 있다 |
| `unslop` | 위와 같음 | 설명을 새로 썼고 `writing-doc`이 부를 수 있다 |
| `spec-interview` | [mattpocock/skills](https://github.com/mattpocock/skills)의 `bbadaa6`, `grilling`, `grill-me`, `to-spec`, MIT | 하나로 합치고 이슈 트래커를 뺐다. 더한 것: 스펙마다 정할 것, 쓰기 전 허락, 덮어쓰지 않기 |
| `web-research` | 같은 곳의 `9d775f4`, `research`, MIT | 더한 것: 반대 근거, 출처의 종류와 날짜, 숫자의 조건, 못 찾은 것, 핵심 주장 다시 보기 |
| 나머지 | 직접 만든 것. `writing-doc`의 규칙 하나는 mattpocock/skills의 `writing-shape`에서 생각을 얻었다 | |

- 가져온 스킬의 라이선스는 그 스킬의 폴더에 있다.
- 새 버전을 가져올 때는 원본의 두 버전을 비교해 바뀐 것만 옮긴다. 여기에 적은 변경은 남기고, 표의 커밋을 바꾼다.
- 만들 때의 계획과 리뷰는 `main-before-concept` 브랜치에 있다.
