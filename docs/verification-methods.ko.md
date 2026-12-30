---
name: verification-methods
description: 무엇을 어떤 방법으로 검증할 수 있는지 모은 목록. 완료 기준을 확인할 방법을 고를 때 읽는다
status: draft
---

# 검증 방법 목록

[English](verification-methods.md)

검증 방법의 단일 출처(SSOT)다. 방법마다 무엇을 알 수 있고, 어떻게 하고, 무엇을 근거로 남기고, **무엇은 알 수 없는지** 적는다.
언제 얼마나 검증할지는 [verification](verification.ko.md)이 정한다.

## 쓰는 법

1. 완료 기준마다 "이것이 틀렸다면 무엇이 드러나야 하나"를 묻고, 그것을 드러낼 방법을 고른다.
2. 가장 싼 방법부터 고른다. "알 수 없는 것"이 그 기준에 중요하면 다른 방법을 하나 더한다.
3. 플랜과 보고에는 이름(예: `before-after`)을 적는다. 다른 문서도 설명을 옮기지 않고 이름으로 가리킨다.
4. 맞는 방법이 없으면 새로 정해서 쓴다. 다시 쓸 만하면 여기에 더하자고 보고에서 제안한다.

## 요청대로 동작하나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `acceptance-example` | 사용자와 합의한 동작이 맞다 | 기준마다 구체적인 예를 만들고 자동화한다. 실패하는 것을 본 뒤 만든다 | 예와 그 결과 | 예로 적지 않은 경우 | [Cucumber](https://cucumber.io/docs/bdd/) |
| `before-after` | 달라진 것이 그 변경 때문이다 | 작업 전과 후에 같은 검사를 돌린다. 전에는 실패하고 뒤에는 통과해야 한다 | 앞뒤의 출력 | 다른 곳에 생긴 부작용 | 경험 규칙 |
| `unit-test` | 논리 한 조각이 맞다 | 네트워크와 대기가 없는 작고 빠른 테스트. 대부분의 테스트는 이 크기로 한다 | 테스트마다 통과나 실패 | 조각들이 함께 동작하는지 | [SWE book 11](https://abseil.io/resources/swe-book/html/ch11.html) |
| `integration-test` | 부분들이 실제로 연결되어 동작한다 | 실제 데이터베이스, 파일 시스템, 서비스를 붙인 시험 환경에서 돌린다 | 통과나 실패, 로그 | 사용자가 지나는 전체 길. 작은 테스트보다 느리고 불안정하다 | [SWE book 14](https://abseil.io/resources/swe-book/html/ch14.html) |
| `end-to-end` | 전체가 쓰는 방식대로 동작한다 | 만들어진 것을 사용자처럼 쓴다. 올바른 입력과 잘못된 입력을 모두 넣는다 | 명령과 출력, 화면 | 어디가 잘못됐는지. 느리므로 중요한 길에만 쓴다 | [SWE book 14](https://abseil.io/resources/swe-book/html/ch14.html) |
| `contract-test` | 두 서비스가 주고받는 메시지에 합의한다 | 쓰는 쪽의 기대를 기록하고 제공하는 쪽에 그대로 돌려 본다 | 계약 파일과 제공하는 쪽의 결과 | 아무도 쓰지 않는 동작 | [Pact](https://docs.pact.io/) |
| `visual-diff` | 화면이 승인한 모습 그대로다 | 같은 환경에서 찍은 화면을 승인한 기준 화면과 비교한다 | 기준 화면과 차이 화면 | 승인한 모습이 좋은지. 바뀌는 내용은 가려야 한다 | [Playwright](https://playwright.dev/docs/test-snapshots) |
| `accessibility-check` | 장애가 있는 사람도 쓸 수 있다 | 자동 도구를 돌린 뒤 W3C의 지침(WCAG)에 맞춰 손으로 확인한다 | 발견한 것의 보고서 | 도구만으로는 판단할 수 없다 | [W3C WAI](https://www.w3.org/WAI/test-evaluate/) |

## 깨진 것이나 숨은 결함이 있나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `snapshot-test` | 출력이 바뀌지 않았다 | 지금 출력을 저장하고 다음 실행과 비교한다. 오래된 코드를 고치기 전에 좋다 | 저장한 파일과 차이 | 저장한 출력이 맞았는지. 차이를 읽고 나서 받아들인다 | [Jest](https://jestjs.io/docs/snapshot-testing) |
| `regression-test` | 되던 것이 계속 되고, 고친 버그가 다시 나오지 않는다 | 기존 테스트 전체를 돌린다. 버그를 재현한 테스트는 남겨 둔다 | 전체 테스트의 출력. 원래 있던 실패는 base 브랜치에서 보인 결과 | 기존 테스트가 다루지 않는 것 | [SRE book](https://sre.google/sre-book/testing-reliability/) |
| `differential-test` | 두 구현의 결과가 같다 | 옛 판과 새 판, 또는 기준 구현에 같은 입력을 주고 비교한다 | 출력이 다른 입력 목록 | 둘이 함께 가진 결함 | [Wikipedia](https://en.wikipedia.org/wiki/Differential_testing) |
| `property-test` | 규칙이 많은 입력에서 성립한다 | 규칙(되돌리면 같다, 순서, 합)을 적고 도구가 입력을 만들게 한다 | 실패한 입력, 또는 시도한 입력 수 | 적지 않았거나 너무 느슨한 규칙 | [Hypothesis](https://hypothesis.readthedocs.io/en/latest/quickstart.html) |
| `metamorphic-test` | 정답을 모를 때, 관련된 입력이 관련된 출력을 낸다 | 결과를 예상할 수 있게 입력을 바꾸고 두 출력을 비교한다 | 관계마다의 결과 | 관계를 깨지 않는 결함 | [Hillel Wayne](https://www.hillelwayne.com/post/metamorphic-testing/) |
| `fuzzing` | 이상한 입력에도 죽지 않는다 | 도구가 정한 시간 동안 입력을 바꿔 가며 넣는다. 파서나 믿을 수 없는 입력을 받는 곳에 맞다 | 실패한 입력(테스트로 남긴다)과 돌린 시간 | 아무것도 못 찾았다고 결함이 없는 것은 아니다 | [Go](https://go.dev/doc/security/fuzz/) |
| `static-analysis` | 알려진 종류의 실수가 없다 | 타입 검사기와 linter를 돌린다. 싸므로 먼저 한다 | 지적 목록 | 틀린 논리. 헛경보와 놓치는 것이 있다 | [Wikipedia](https://en.wikipedia.org/wiki/Static_program_analysis) |
| `sanitizer` | 실행된 부분에 메모리 오류나 경쟁 상태가 없다 | sanitizer나 race detector를 켜고 빌드해서 테스트를 돌린다 | 호출 경로가 담긴 보고서 | 실행되지 않은 코드. 느려지고 메모리를 더 쓴다 | [Go race](https://go.dev/doc/articles/race_detector), [ASan](https://clang.llvm.org/docs/AddressSanitizer.html) |
| `fault-injection` | 일부가 고장 나도 버틴다 | 정상 상태를 정하고 하나(서버, 네트워크)를 고장 내 비교한다. 미치는 범위를 작게 한다 | 고장 전과 고장 중의 지표 | 넣어 보지 않은 고장 | [Principles of Chaos](https://principlesofchaos.org/) |
| `model-checking` | 동시성, 분산 설계가 규칙을 지킨다 | 설계를 형식 모델로 쓰고 검사기가 상태를 모두 따라가게 한다 | 통과, 또는 규칙이 깨지는 순서 | 코드가 설계를 따르는지 | [Learn TLA+](https://learntla.com) |
| `bisect` | 어느 커밋이 결함을 들여왔는지 | 좋은 커밋과 나쁜 커밋 사이를 자동 검사로 반씩 좁힌다 | 처음 나빠진 커밋과 로그 | 검사가 불안정하면 믿을 수 없다 | [Git](https://git-scm.com/docs/git-bisect) |

## 검사를 믿을 수 있나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `mutation-test` | 테스트가 작은 결함을 알아챈다 | 도구가 코드에 결함을 심고 그때마다 테스트를 돌린다 | 잡은 결함과 살아남은 결함 | 느리다. 살아남은 것 중에는 의미 없는 변경도 있다 | [Stryker](https://stryker-mutator.io/docs/) |
| `coverage` | 어떤 테스트도 실행하지 않는 코드 | 테스트를 돌리며 재고 빠진 줄을 읽는다 | 비율과 빠진 줄 | 실행된 코드를 정말 확인했는지. 이것만으로 통과로 치지 않는다 | [Google](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html) |
| `traceability` | 모든 요구에 확인이 붙어 있다 | 요구, 출처, 방법, 결과를 표로 만든다 | 그 표 | 확인 하나하나가 좋은지 | [NASA D](https://www.nasa.gov/reference/appendix-d-requirements-verification-matrix/) |

## 빨라졌나, 왜 그런가

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `benchmark-compare` | 차이가 측정 잡음보다 크다 | 쉬고 있는 기계에서 같은 조건으로 두 판을 번갈아 10번 이상씩 돌리고 통계로 비교한다 | 환경, 설정, 반복 수, 중앙값, 신뢰구간, p값, 전체 출력의 위치 | 그 차이가 중요한지. 차이가 나올 때까지 다시 돌리면 안 된다 | [benchstat](https://pkg.go.dev/golang.org/x/perf/cmd/benchstat) |
| `setup-randomization` | 결과가 테스트 환경의 우연 때문이 아니다 | 여러 환경(기계, 링크 순서, 환경 변수)에서 되풀이하고 흩어진 정도를 본다 | 환경마다의 결과 | 시도하지 않은 환경의 원인 | [Mytkowicz 2009](https://users.cs.northwestern.edu/~robby/courses/322-2013-spring/mytkowicz-wrong-data.pdf) |
| `profiling` | 시간이나 메모리를 어디에 쓰는지 | 프로파일하고, 의심 가는 곳을 바꾸고, 다시 프로파일하고 시간을 잰다 | 앞뒤의 프로파일과 시간 | 프로파일만으로는 원인이 증명되지 않는다 | [Go pprof](https://go.dev/blog/pprof) |
| `use-method` | 어느 자원이 병목인지 | 자원마다 사용률, 포화, 오류를 본다 | 자원과 세 값의 표 | 자원 때문이 아닌 느림 | [Brendan Gregg](https://www.brendangregg.com/usemethod.html) |
| `load-test` | 예상한 부하를 견디는지, 어디서 무너지는지 | 작게(smoke) 시작해 평균, 과부하, 급증, 장시간 순으로 돌린다 | 부하마다의 지연, 오류, 처리량 | 시도하지 않은 모양의 부하 | [k6](https://grafana.com/docs/k6/latest/testing-guides/test-types/) |

## 잰 결과가 주장을 뒷받침하나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `baseline` | 단순한 방법보다 낫다 | 단순한 방법과, 입력을 주지 않은 모델과 같은 조건에서 여러 번 돌려 비교한다 | 나란히 놓은 점수 | 기준선도 공정하게 맞췄는지 | [Karpathy](https://karpathy.github.io/2019/04/25/recipe/) |
| `training-sanity` | 학습 과정이 고장 나지 않았다 | 데이터를 직접 보고, 첫 loss를 확인하고, 작은 배치 하나를 외우게 한 뒤, 하나씩 더한다 | 첫 loss, 작은 배치의 곡선 | 마지막 모델이 좋은지 | [Karpathy](https://karpathy.github.io/2019/04/25/recipe/) |
| `ablation` | 부분마다 얼마나 기여하는지 | 한 번에 하나씩 빼고 다시 잰다 | 있을 때와 없을 때의 표 | 부분들이 함께 내는 효과 | [Wikipedia](https://en.wikipedia.org/wiki/Ablation_(artificial_intelligence)) |
| `held-out-eval` | 데이터가 새어 점수가 부풀지 않았다 | 먼저 나누고, 전처리까지 모두 학습용에서만 맞춘다 | 나눈 방법과 처음 보는 데이터의 점수 | 시간이나 묶음으로 새는 것은 따로 나눠야 한다 | [scikit-learn](https://scikit-learn.org/stable/common_pitfalls.html) |
| `ab-test` | 실제 사용자에게서 그 변경이 차이를 만들었다 | 지표를 먼저 정하고 사용자를 무작위로 나눠 대조군과 비교한다 | 지표, 표본 수, 구간 | 표본이 작을 때의 작은 효과 | [Wikipedia](https://en.wikipedia.org/wiki/A/B_testing) |
| `repro-checklist` | 다른 사람이 다시 할 수 있다 | 주장, 한계, 코드, 데이터, 설정, seed, 자원, 반복 수, 흩어진 정도, 오차 막대의 뜻, 전체 출력의 위치를 적는다 | 채운 체크리스트 | 결과가 맞는지 | [NeurIPS](https://neurips.cc/public/guides/PaperChecklist) |

## 데이터가 맞나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `data-validation` | 데이터의 모양이 맞고 분포가 달라지지 않았다 | 스키마를 쓰고 검토한 뒤 새 데이터를 맞춰 본다 | 어긋난 것의 목록 | 스키마에는 맞지만 틀린 값 | [TFDV](https://www.tensorflow.org/tfx/data_validation/get_started) |
| `reconciliation` | 옮기는 동안 잃거나 바뀐 것이 없다 | 개수와 합을 비교하고, 키마다 행의 해시를 비교한다 | 비교표와 다른 행 | 원본이 맞았는지 | [Data Validator](https://github.com/GoogleCloudPlatform/professional-services-data-validator) |

## 모델의 출력이 좋은가

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `task-eval` | 에이전트나 프롬프트가 얼마나 자주 성공하는지 | 답이 있는 과제를 깨끗한 환경에서 여러 번씩 돌리고 결과로 채점한다. 되도록 코드로 채점한다 | 시도별 성공률, 실행 로그 | 과제에 없는 종류의 일. 0%면 과제가 고장 났을 때가 많다 | [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) |
| `model-judge` | 정답이 없는 출력이 채점표에 맞는지 대량으로 평가한다 | 채점표와 참고 답을 주고, 두 답의 순서를 바꿔 보고, "모름"을 허용하고, 사람의 채점과 비교한다 | 점수, 이유, 사람과 맞는 정도 | 순서와 길이에 치우친다. 사람과 맞춰 보지 않은 점수는 믿기 어렵다 | [Zheng 2023](https://arxiv.org/html/2306.05685), [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) |

## 쓴 것이 사실이고 쓸 만한가

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `source-trace` | 주장이 출처의 말과 같다 | 누가 쓴 것인지 보고, 더 나은 자료를 찾고, 처음 나온 곳까지 거슬러 올라간다. 반대 근거도 찾는다 | 링크, 날짜, 버전, 해당 구절. 검색 요약만 본 것과 추측은 그렇게 표시한다 | 처음 나온 곳이 맞는지 | [SIFT](https://hapgood.us/2019/06/19/sift-the-four-moves/) |
| `lateral-reading` | 출처를 믿을 만하다 | 그 사이트를 떠나 다른 곳에서 뭐라고 하는지 본다 | 다른 곳의 평가와 링크 | 그 안의 주장 하나가 사실인지 | [Civic Online Reasoning](https://cor.inquirygroup.org/curriculum/collections/teaching-lateral-reading/) |
| `claim-check` | 모델이 쓴 글에서 지어낸 사실이 어느 것인지 | 주장마다 질문을 만들고, 초안을 보지 않고 답한 뒤, 초안을 고친다 | 질문, 답, 바뀐 것 | 따로 확인할 출처가 없는 주장 | [CoVe](https://arxiv.org/abs/2309.11495) |
| `evidence-grade` | 결론을 얼마나 믿을 수 있는지 | 결론마다 치우침, 일관성, 직접성, 정밀도, 발표되지 않은 결과를 보고 높음, 보통, 낮음, 매우 낮음으로 매긴다 | 결론마다의 등급과 이유 | 측정이 아니라 판단이다. GRADE 자체는 의료용이다 | [GRADE](https://www.gradeworkinggroup.org/) |
| `fact-match` | 문서에 적은 것이 실제와 같다 | 경로, 숫자, 이름, 옵션을 하나씩 코드, 시스템, 출처와 맞춰 본다 | 맞춰 본 것과 달랐던 것의 목록 | 문서가 빠뜨린 것 | 경험 규칙 |
| `doc-examples` | 문서의 명령과 예제가 동작한다 | 적힌 그대로 돌린다. 되면 도구로 한다 | 실행 출력 | 둘레의 설명글 | [doctest](https://docs.python.org/3/library/doctest.html) |
| `link-check` | 링크가 살아 있다 | 링크 검사기를 돌린다 | 깨진 링크 목록 | 그 페이지에 그 내용이 있는지 | [lychee](https://github.com/lycheeverse/lychee) |
| `fresh-reader` | 처음 보는 사람이 쓸 수 있다 | 본 적 없는 사람에게 실제 과제를 주고, 말하지 않고, 막히는 곳을 적는다. 다섯 명쯤이면 대부분의 문제가 나온다 | 해낸 과제, 막힌 곳 | 모델이 읽으면 사람이 겪을 문제의 일부만 나온다 | [NN/g](https://www.nngroup.com/articles/usability-testing-101/) |

## 안전한가

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `threat-model` | 무엇이 잘못될 수 있고 어떻게 막는지 | 묻는다: 무엇을 만드나, 무엇이 잘못될 수 있나, 어떻게 할 것인가, 충분했나 | 위협과 대책 | 아무도 떠올리지 못한 위협 | [OWASP](https://community.owasp.org/Threat_Modeling) |
| `vulnerability-scan` | 의존성에 알려진 취약점이 없다 | 그 언어의 검사 도구를 돌린다 | 발견한 것과 버전 | 아직 알려지지 않은 취약점과 직접 쓴 코드의 취약점 | [govulncheck](https://go.dev/doc/security/vuln/) |
| `secret-scan` | 파일과 지난 커밋에 비밀번호나 키가 없다 | 변경과 지난 커밋을 훑는다 | 발견한 것(비밀 값은 빼고) | 모양이 알려지지 않은 비밀 | [gitleaks](https://github.com/gitleaks/gitleaks) |

## 실제로 적용하고 되돌릴 수 있나

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `dry-run` | 적용하기 전에 무엇이 바뀔지 | 실제 상태와의 차이나 바뀔 것의 목록을 출력해서 읽는다 | 그 출력 | 적용 도중의 실패. 시간이 지나면 낡는다 | [Terraform](https://developer.hashicorp.com/terraform/cli/commands/plan), [kubectl](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_diff/) |
| `state-readback` | 변경이 정말 적용됐다 | 바꾼 명령이 아닌 다른 명령으로 상태를 읽는다. 되돌리는 방법이 있는지 본다 | 앞뒤의 상태와 되돌리는 방법 | 계속 그 상태로 있을지 | 경험 규칙 |
| `smoke-test` | 가장 중요한 동작이 되기는 한다 | 비싼 테스트를 하기 전에 몇 가지를 빠르게 확인하고, 내보낸 뒤에 다시 한다 | 결과 | 그 몇 가지 밖의 모든 것 | [SRE book](https://sre.google/sre-book/testing-reliability/) |
| `canary` | 실제 트래픽의 일부에서 안전하다 | 일부만 새 판으로 보내 옛 판과 비교하고 단계마다 넓힌다 | 두 판의 지표와 결정 | 전체 규모에서만 드러나는 문제 | [SRE workbook](https://sre.google/workbook/canarying-releases/) |
| `restore-test` | 백업이나 되돌리는 방법이 정말 된다 | 안전한 곳에 복구해서 비교하고 시간을 잰다 | 복구한 결과와 걸린 시간 | 다른 종류의 장애 | [SRE book](https://sre.google/sre-book/data-integrity/) |

## 판단으로만 알 수 있는 것

| 방법 | 알 수 있는 것 | 하는 법 | 근거 | 알 수 없는 것 | 출처 |
|---|---|---|---|---|---|
| `fresh-review` | 작업 에이전트가 보지 못하는 결함 | 작업의 맥락이 없는 새 에이전트가 요청에 비추어 모든 변경을 읽고 검사를 다시 돌린다 | 위치와 근거가 있는 지적 | 리뷰 에이전트도 놓친 결함. 지적이 없다는 것만으로는 증명이 되지 않는다 | [Google](https://google.github.io/eng-practices/review/reviewer/looking-for.html), [NASA IV&V](https://www.nasa.gov/ivv-overview/) |
| `panel-inspection` | 여러 눈으로 본 설계의 문제 | 사람이나 에이전트 셋에서 다섯이 같은 목록으로 따로 보고 합친다 | 심각한 순서로 합친 목록 | 사용자에게 써 보게 하는 것을 대신하지 못한다 | [NN/g](https://www.nngroup.com/articles/how-to-conduct-a-heuristic-evaluation/) |
| `user-check` | 사용자가 원하던 것이다 | 결과를 보여 주고 분명한 질문 하나를 한다 | 사용자의 답 | 사용자 눈에 보이지 않는 결함 | 경험 규칙 |

## 더하는 법

- 한 줄로 쓰고 모든 칸을 채운다. "알 수 없는 것"이 없는 방법은 없다.
- 직접 읽은 출처를 단다. 없으면 `경험 규칙`이라고 적는다.
- 이름은 바꾸지 않는다. 지난 플랜과 보고가 그 이름을 가리킨다.

## 보장하지 않는 것

- 출처는 방법을 설명할 뿐, 하려는 일에 맞는다고 보장하지 않는다.
- 하는 법은 요약이다. 그것만으로 부족하면 출처를 읽는다.
- 모든 방법을 담지는 않았다. Wikipedia를 단 것은 더 나은 출처를 찾으면 바꾼다.
