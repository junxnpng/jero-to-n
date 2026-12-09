verdict: pass
open_high: 0
target: jun-harness/jreview/plan.md

# jreview plan 2차 리뷰 (revision 2)

대상은 2026-12-05 19:53 판의 `plan.md`(367줄, "Status: revision 2")다. 1차 리뷰의 기억 없이 `spec.md`, `plan.md`, `plan-review.md`, `jverify/design.md`(3.8절, 4장, 7.2절의 `[layer7]`, 7.4절, 7.8절), `claude/rules/scripts.md`, `AGENTS.md`를 읽고 썼다. 읽기 전용 명령만 돌렸다. 저장소, scratch 저장소, worktree는 만들지 않았다.

요약: High 0건, Medium blocking 0건, Medium 10건, Low 11건. Done-when 1~6을 막는 것은 찾지 못했다. Medium은 대부분 "적힌 대로는 그 검사를 할 수 없다"거나 "revision 2에서 고치면서 절끼리 어긋났다"는 종류이고, 구현을 시작하기 전에 plan에서 고치는 편이 싸다.

사용자 결정으로 보고 지적하지 않은 것: 위치, plan 밖 파일을 바꾸지 않는 것, 설치 스크립트가 나중인 것, 경로로 쓰는 것, Claude만 리뷰어인 것, 빌드 거부, Codex의 모델·로그인 문제.

## 1차 지적의 상태

| 지적 | 상태 | 남은 것 |
|---|---|---|
| H1 자체 설정 파일 | 부분 | `settings.yaml`, stage 3, `effort` 선택은 들어갔다. Step 7의 "copy of the settings passed for the run"(L275-276)을 넘길 인자가 stage 1(L209-211)에 없다. 그래서 "설정 파일에서 읽어 subagent에 넘긴다"는 경로와 run C, C2는 적힌 대로는 돌릴 수 없다. model과 effort가 실제로 넘어갔는지 볼 수단도 없다. → R2-M1 |
| M1 빠진 부품과 incomplete | 부분 | `parts.md`의 "needed when", stage 4, run A의 기대값, `verify.md`의 도구 문장, C11은 들어갔다. 남은 것 둘: "needed when (tier, …)"인데 부품 확인(stage 4)이 등급 판정(stage 6)보다 앞이다(→ R2-M2). `ast-grep`은 여전히 쓰는 곳이 없다(→ R2-L6). |
| M2 검증 앞의 중복 제거와 상한 | 고쳐짐 | stage 9-11이 spec 순서다. 안전 한도 30은 `candidates not verified`와 `incomplete`로 드러난다. 한도를 넘을 때 어느 후보부터 검증하는지는 R2-L5. |
| M3 worktree | 고쳐짐 | C7, stage 2, "no leftover worktree"가 지적한 항목을 모두 덮는다. worktree의 위치가 C1과 어긋나는 것은 새 지적이다(→ R2-M3). finder 쪽은 여전히 작업 트리를 읽는다(→ R2-L1). |
| M4 `codex review`의 sandbox | 고쳐짐 | probe 3과 결과 규칙. `codex review --help`(0.164.0)에 `-c`는 있고 `-s`는 없음을 다시 확인했다. 키 이름이 맞는지는 probe 3이 정한다. |
| M5 내장 skill 기다리기, `security-review` | 고쳐짐 | probe 1, 2와 결과 규칙, `tiers.md`의 수준과 대상, run E. probe를 어느 세션에서 돌리는지는 R2-M4, `security-review`의 인자는 R2-L11. |
| M6 회차 | 고쳐짐 | C9, `round`, run G. 다만 거부 판단이 run 폴더를 만든 뒤(stage 13)에 있어 run G의 "nothing written"과 어긋난다(→ R2-M2). |
| M7 실패한 리뷰의 `findings.json` | 고쳐짐 | stage 12, 14. |
| M8 검사 시점, 떨어뜨리는 경로, scratch | 부분 | Step 0, Step 4의 검사, Step 3의 틀린 주장 검사는 들어갔다. run A의 "one false candidate mixed in by hand"(L278)는 후보를 넣을 자리가 skill에 없어 방법이 정해지지 않았다(→ R2-M8). |
| M9 빌드 거부와 동기화 삭제 | 고쳐짐 | 머리의 알림, 5장, 6장. |
| L1 tests first, 3.9, bool | 부분 | stub 순서, 3.9, `line`의 `true`/`1.0`은 들어갔다. `expect_exit`와 `schema`의 같은 경우가 빠졌다(→ R2-L4). |
| L2 설계 문서 경로 | 고쳐짐 | |
| L3 경로로 쓰기 | 고쳐짐 | C1, stage 0, Step 6의 검사. |
| L4 linked worktree의 exclude | 고쳐짐 | C3. |
| L5 intent 후보의 severity | 부분 | `high` 규칙은 들어갔다. C6를 다시 쓰면서 한도를 넘을 때의 순서가 아예 없어졌다(→ R2-L5). |
| L6 등급 입력, `git log` 금지, criteria 없는 intent | 고쳐짐 | C8, `find.md`, C12. C8의 "뺀 것" 목록에 내용 패턴이 빠진 것은 R2-L3. |
| L7 가짜 codex, 제한 시간, 증거 위치, 3번 근거 | 부분 | (c), (d)는 고쳐졌다. (a) 가짜 `codex`는 이 기계에서 `PATH` 앞에 오지 않는다(→ R2-M6). (b) C10은 값만 있고 재는 방법이 없다(→ R2-M5). |

## 새 지적

### Medium

#### R2-M1. 설정 사본을 넘길 방법이 없고, model과 effort가 넘어갔는지 볼 수단이 없다 (Step 4 stage 1·3, Step 7 L275-276, run C·C2)

- 근거. stage 1의 인자(L209-211)는 base, intent, acceptance, `verify` 기록, `--previous`, `--vendor`, `--model`, `--effort`뿐이다. stage 3(L216)은 skill 폴더의 `settings.yaml`을 읽는다. Step 7은 "point at the scratch `engines.yaml` through a copy of the settings passed for the run"이라고 하지만 사본을 받는 인자가 없다. `ls ~/jflow` → `No such file or directory`이므로 기본 설정으로는 모든 run이 "missing settings"에서 멈춘다. 남는 길은 공개 저장소의 추적 파일 `settings.yaml`을 scratch 경로로 고쳐 쓰거나 `--vendor --model`로 덮는 것인데, 뒤쪽이면 H1이 지적한 "설정 파일 → subagent" 경로를 다시 아무 검사도 지나지 않고 run C, C2는 성립하지 않는다.
- run C2의 "no effort is passed"(L285)와 stage 7의 "with the settings' model and effort"(L228-229)는 관찰할 곳이 없다. `report.md` 첫 줄들(L162-165)에는 "engine and model"만 있다.
- 바꿀 것.
  1. stage 1에 `--settings <file>`(기본값 `<skill folder>/settings.yaml`)을 더하고 stage 3이 그 파일을 읽는다고 적는다.
  2. `report.md` 첫 줄들에 `effort: <값 | none>`을 더한다.
  3. Step 7의 검사에 세션 기록 확인을 넣는다. 이 기계의 `~/.claude/projects/<slug>/<session>.jsonl`에는 Agent 호출의 입력이 그대로 남는다(확인: `"name":"Agent","input":{…,"subagent_type":"general-purpose","model":"sonnet",…`). run A는 모든 Agent 호출의 `model`이 `model_map`의 값과 같을 것, run C2는 `effort` 키가 없을 것.

#### R2-M2. stage 순서가 두 곳에서 어긋난다 (Step 4 stage 4·6, stage 13, run G)

- (a) 부품 확인이 등급 판정보다 앞이다. `parts.md`는 "needed when (tier, language)"(L171-172)이고 stage 4(L221)는 "a missing part that this diff needs"로 `incomplete`를 정한다. Codex CLI와 `security-review`는 red에서만 필요한데 등급은 stage 6에서야 나온다. stage 4 시점에는 판단할 수 없다.
- (b) 재리뷰의 거부가 너무 늦다. stage 13(L244-245)은 "otherwise refuse and write nothing"인데 번호대로 가면 그 앞의 stage 5가 C3의 run 폴더와 `packet/`을 이미 만들었고 stage 7-12도 돌았다. run G의 기대값 "refused, nothing written"(L293)이 깨진다.
- 바꿀 것. (a) Tier를 Parts 앞으로 옮긴다(등급은 preflight의 diff만 있으면 된다). (b) `--previous`의 검사(폴더가 있다, `findings.json`과 `report.md`가 있다, `round`가 1이다)를 stage 2 preflight에 넣고, stage 7 앞에 "`--previous`가 있으면 stage 7-11 대신 재리뷰 절차를 한다"는 분기를 둔다. 이전 run이 `failed`여서 `findings.json`이 없으면 거부한다고 적는다.

#### R2-M3. C7의 worktree 위치가 C1과 어긋나고, subagent가 거기서 쓰고 실행할 수 있는지 확인하는 단계가 없다 (C1 L65-67, C7 L88-92, Step 0)

- 근거. C7은 "under a temporary folder outside the run folder"라고만 한다. 저장소 밖 임시 폴더라면 C1의 "A subagent is never told to read a path outside the repository under review"와 바로 충돌한다. verifier는 그 경로에서 읽고, `kind: "test"` 파일을 쓰고, 명령을 한 번 돌려야 한다.
- 이 환경에서 그런 호출이 막힌 기록이 있다. `plan-review.md` L9: 1차 리뷰어(subagent)는 scratch 저장소에서 `git worktree`를 돌리려다 "권한이 거부되어 하지 못했"다. 이 세션의 Agent 도구 설명은 "Subagents run in the background"이다. 배경에서 도는 subagent가 권한 요청에 답을 받을 수 있는지는 확인된 적이 없다. 막히면 repro는 한 번도 실행되지 않고 spec L118-120의 "self-checked"는 나오지 않는다. 지금은 Step 3의 수동 검사에서야 처음 드러난다.
- 바꿀 것.
  1. C7에 위치를 정한다. 예: `<repo>/.jreview/worktrees/<run>/<candidate id>/`. C3가 이미 `.jreview/`를 exclude에 넣으므로 작업 폴더 안이고 run 폴더 밖이다. 저장소 밖을 쓸 것이면 C1의 문장을 그에 맞게 고친다.
  2. Step 0에 probe 4를 더한다: main 세션이 `git worktree add --detach`로 만든 경로에서, stage 9와 같은 방식으로 시작한 subagent가 테스트 파일 하나를 쓰고 한 번 실행한 뒤, main 세션이 `git worktree remove --force`로 지운다. 권한 요청이 떴는지, 거부됐는지, 필요한 허용 규칙이 무엇인지 README의 "Checked"에 적는다.
  3. 결과 규칙: subagent가 실행하지 못하면 verifier는 `repro`만 돌려주고 main 세션이 worktree에 써서 한 번 실행한다.

#### R2-M4. probe와 시험 run을 어느 세션에서 어떻게 시작하는지 없다 (Step 0 probe 1·2, Step 3, 5, 6, 7)

- 근거. spec L234-236: 내장 skill의 fork는 부른 쪽의 작업 폴더에서 돌고 저장소 경로를 받지 않으므로 "the review must be started from inside the repository under review". 이 세션의 Agent 도구에는 작업 폴더를 정하는 인자가 없다(`isolation: "worktree"`는 현재 저장소의 worktree다). 구현 세션의 작업 폴더는 `jero-to-n`이다. 따라서 probe 1, 2의 "in the scratch repository, a subagent calls …"(L119)는 구현 세션에서 subagent를 띄워서는 할 수 없다. 그대로 하면 `jero-to-n`의 diff를 리뷰한다. Step 6만 "a new Claude Code session started inside the scratch repository"라고 적고, Step 0, 3, 5, 7은 누가 어떻게 시작하는지 적지 않는다.
- `claude -p`로 시작한다면: `claude --help`의 `--permission-prompts`는 `none`일 때 "anything that would prompt is denied automatically"다. 작업 폴더 밖의 `SKILL.md`·`roles/` 읽기, `git worktree add`, `info/exclude` 쓰기, `codex`, repro 실행이 모두 허용 대상이다. Bash 도구의 foreground 상한은 600초라서 검증이 여러 개인 run은 넘을 수 있다.
- 바꿀 것. Step 0 앞에 한 문단을 둔다: probe와 run은 모두 작업 폴더가 scratch 저장소인 세션에서 한다. 시작 방법을 하나로 정한다(사용자가 대화형으로 시작하거나, 구현 세션이 `cd <scratch> && claude -p … --add-dir <jreview 폴더> --allowedTools …`를 배경으로 돌린다). 그 명령과 허용 목록을 적고, 같은 목록을 README의 "how to call it by path"에 넣는다.

#### R2-M5. C10의 제한 시간을 잴 방법이 없다 (C10 L100-101, stage 7 L233, stage 9)

- 근거. main 세션은 subagent의 완료 알림이 올 때만 다시 움직인다. Agent 도구에는 제한 시간 인자가 없다. 돌아오지 않는 subagent(probe 1이 시험하는 "알림을 기다리는 subagent"가 바로 그 후보다)가 하나라도 있으면 stage 7이나 9가 끝나지 않고 "counts as failed"를 판단할 주체가 없다. 반대쪽 문제도 있다. Bash 도구의 기본 제한 시간은 120000ms, 상한은 600000ms다. `codex review`나 대체 경로인 `claude -p`를 Bash로 부르면서 값을 주지 않으면 120초에 끊기고, 느리지만 정상인 source가 실패로 처리된다.
- 바꿀 것. `SKILL.md`에 방법을 적는다. (1) source 묶음과 verifier 묶음을 시작할 때마다 배경 타이머(`run_in_background`의 `sleep <한도>`)를 하나 걸고, 타이머 알림이 먼저 오면 아직 돌아오지 않은 subagent를 멈추고 실패(`verifier-failed`)로 적는다. (2) Bash로 부르는 source는 제한 시간을 C10의 값으로 명시한다. probe 1에 "걸린 시간"과 "기다리는 subagent를 main 세션이 멈출 수 있는가"를 기록하게 한다. 멈출 방법이 없으면 README의 known limits에 적는다.

#### R2-M6. run E의 가짜 `codex`는 이 기계에서 `PATH` 맨 앞에 오지 않는다 (Step 7 run E L288-290, 1장의 `tests/fake-codex/codex`)

- 근거. `~/.zshrc` L1: `export PATH="$HOME/.local/bin:$HOME/Library/Python/3.9/bin:$PATH"`. `which -a codex` → `/Users/jun/.local/bin/codex`가 두 번 나온다(프로필이 한 번 더 앞에 붙였다는 뜻). Bash 도구 설명: "the shell is initialized from the user's profile". 세션을 `PATH=<fake>:$PATH`로 시작해도 Bash 호출 때 진짜 `codex`가 앞에 온다. 오늘은 진짜 Codex가 HTTP 400으로 실패하므로 run E가 통과하지만 가짜 때문이 아니다. 사용자가 Codex를 고치면 run E는 cross review가 되는 run이 된다. 1차 L7(a)가 막으려던 그 경우다.
- 같은 run의 문제 둘. 가짜가 무엇에든 exit 1이면 stage 4의 확인 명령(`codex --version`류)에서 "없는 부품"으로 잡혀 "실패한 source" 경로는 지나지 않는다. probe 3이 실패했다면 Codex source가 꺼져 있어(L126-127) 가짜는 불리지도 않는다.
- 바꿀 것. `settings.yaml`에 `codex_command`(기본값 `codex`)를 둔다. run E의 설정 사본은 이것을 `tests/fake-codex/codex`의 절대 경로로 돌리고 `codex-review` source를 켠다(probe 3의 결과와 무관하게). 가짜는 `--version`에 0으로 답하고 `review`에서 exit 1로 끝난다. 기대값에 "`sources failed`에 `codex-review`가 있다"를 더한다. "없는 Codex"는 run E2(`codex_command`가 없는 경로)로 따로 본다: `parts missing`에 Codex CLI와 설치 방법, "no cross review", `incomplete`.

#### R2-M7. 재리뷰의 규칙이 비어 있고, 실패가 "해결됨"으로 읽힌다 (Step 4 stage 13 L244-247, `verify.md` L197, stage 14, run F)

- 근거.
  - `verify.md`의 기본값은 "Default when unsure: `unconfirmed`"이고 stage 14는 verifier 실패를 `verifier-failed`로 떨어뜨린다. 첫 리뷰에서는 안전한 방향이다. 재리뷰의 "still present?"에 같은 규칙을 쓰면 verifier가 실패하거나 시간을 넘기거나 확신하지 못한 이전 지적이 `findings.json`에서 빠지고 "resolved"로 보인다. spec L161-162의 "checks only whether the findings … are resolved"가 반대로 뒤집힌다.
  - "run `find.md` once and accept only `high`"인데 stage 8과 10은 건너뛴다. severity는 verifier가 정하므로(C5) 새 후보도 검증을 거쳐야 `high`인지 알 수 있는데 그 말이 없다. 아직 남아 있는 이전 지적과 같은 새 후보는 중복으로 걸러지지 않는다. `high`가 아니어서 버리는 새 후보에 맞는 `reason` 값이 `output-format.md`의 목록(L161-162)에 없다.
  - 2회차의 `findings.json`에 무엇이 들어가는지(남아 있는 이전 지적과 새 `high`), "resolved"를 어디에 적는지가 `report.md`의 구성(L162-167)에 없다.
- 바꿀 것. 재리뷰의 판정을 셋으로 적는다. `still-present`(확인됨, `findings.json`에 남는다), `resolved`(근거가 있을 때만: 이전 `repro`가 새 head의 worktree에서 더는 실패하지 않거나, 코드 경로를 들어 그 동작이 없어졌음을 보인다), `not-rechecked`(verifier 실패나 판단 불가: 지적을 `findings.json`에 남기고 status는 `incomplete`). 새 후보는 stage 9로 검증하고, 이전 지적과의 중복을 stage 10의 규칙으로 지우고, `high`가 아니면 `below-high-in-re-review`로 `dropped.json`에 적는다. `report.md`에 `resolved` 목록을 둔다. Step 7에 run F0(고치지 않은 채 `--previous <run A>`: 지적이 그대로 남는다)을 더한다.

#### R2-M8. 확인된 지적에 source가 남지 않고, 틀린 후보를 섞을 자리가 없다 (Step 2 `output-format.md` L160-167, Step 7 run A·D·E, Step 8)

- 근거. `source`는 `dropped.json`에만 있다(L160). `findings.json`은 형식이 고정이고 `report.md`의 지적 항목(L166-167)에도 source가 없다. spec L186은 평가 세트가 "chooses the source mix and run counts"라고 한다. 어느 source가 확인된 지적을 냈는지 모르면 고를 수 없다. run D와 E의 "its candidates went through verification"(L287, L289)도 확인된 후보 쪽은 볼 곳이 없고, 그 source가 아무것도 내지 않으면 검사가 빈 채로 통과한다.
- run A의 "one false candidate mixed in by hand"(L278): 후보를 받는 stage가 없고 run 폴더 이름(C3의 timestamp)은 미리 알 수 없다. 세션을 중간에 멈추고 끼워 넣는 것 말고는 방법이 없다.
- 바꿀 것.
  1. run 폴더에 `candidates.json`을 둔다. stage 8에서 합친 후보마다 후보 id, source, path, line, claim을 적고, stage 11 뒤에 처리 결과(지적 id 또는 `dropped`의 reason)를 채운다. `output-format.md`에 적는다.
  2. `settings.yaml`의 `sources`에 `candidates-file: <path>`(기본 off)를 둔다. stage 7이 다른 source와 똑같이 읽는다. run A의 틀린 후보는 이것으로 넣는다. 평가 세트에서도 쓸 수 있다.
  3. `yellow`와 `red` branch에 결함을 하나씩 심고(red는 보안 결함), run D와 E의 기대값을 "`candidates.json`에 그 source의 행이 하나 이상 있고 모든 행에 처리 결과가 있다"로 바꾼다.

#### R2-M9. "변경 전부터 있던 문제는 보지 않는다"가 우리 find prompt 밖의 source에는 걸리지 않는다 (C5 L78-81, Step 3 `verify.md` L191-197, stage 8)

- 근거. spec L83-84: "Not looked for: … problems that existed before the change". plan에서 이 규칙을 지는 곳은 `find.md`의 금지 목록(L183-185)과 `code-review`의 `pre_existing` 표시(C5)뿐이다. `security-review`, `codex review`, 그리고 `code-review`가 `important`로 낸 지적은 기존 코드의 결함일 수 있다. verifier는 claim과 head의 코드만 받는다(L191-192). diff도 merge base도 모른다. 진짜 기존 결함이면 확인해서 `findings.json`에 넣는다. scratch 저장소에 기존 결함이 없어 어느 run도 이것을 보지 않는다.
- 바꿀 것. verifier의 입력에 merge base SHA를 더하고 질문 하나를 넣는다: "같은 결함이 `<merge base>`에도 있는가(`git show <sha>:<path>`)". 있으면 `pre-existing`으로 `dropped.json`에 간다(reason 값은 이미 있다). `make_scratch.sh`가 base branch에, `yellow` 변경이 건드리는 파일 안에 기존 결함 하나를 넣고, run D의 기대값에 "그 결함은 `findings.json`에 없다"를 더한다.

#### R2-M10. intent check의 기준별 결과가 출력 어디에도 없다 (Step 3 `intent.md` L188-190, Step 2 `output-format.md` L162-167, C5)

- 근거. `intent.md`는 기준마다 `met` / `not met` / `cannot tell from the code`를 낸다. 후보가 되는 것은 `not met`뿐이고, `report.md`에는 `intent check`(돌았다 / 건너뛰었다) 한 줄만 있다. `cannot tell`은 사라진다. `not met` 후보도 verifier가 "cited code path or a repro"(L193-194)로 확인하지 못하면(구현이 통째로 없는 경우는 댈 경로가 없다) `dropped.json`으로 간다. 그러면 기준이 충족되지 않았거나 판단하지 못했는데 보고서는 "none"이다. spec L81-82에서 이것은 리뷰어가 보는 두 가지 가운데 첫째다.
- 바꿀 것. `report.md`에 "acceptance criteria" 절을 둔다: 기준마다 한 행(판정, 코드 위치, verifier가 확인했는지). `cannot tell`과 확인되지 않은 `not met`은 "충족이 확인되지 않음"으로 남긴다. `verify.md`에 없는 동작에 대한 확인 방법(그 동작이 있어야 할 자리를 대고 없음을 보이거나, repro)을 한 줄 더한다. run A의 기대값에 그 행을 넣는다.

### Low

- R2-L1 (stage 2 L212-215, stage 7 L228-231). `find.md`, `intent.md`, 내장 source는 고정한 SHA가 아니라 사용자의 작업 트리를 읽는다. 미커밋 변경이 있으면 stage 2는 보고서에 적기만 하므로 finder는 diff와 다른 코드를 본다. `code-review`의 대상도 `<base>...HEAD`다. 바꿀 것: 내장 source의 대상을 `<base>...<고정 SHA>`로 적는다. 미커밋 변경이 있을 때는 find와 intent에도 그 SHA의 worktree를 하나 만들어 준다(C7과 같은 방법).
- R2-L2 (stage 1 L210-211, stage 5 L225, stage 8 L234-235). `verify` 기록을 넘기는 run이 없고 "not checked" 목록을 기대값으로 가진 run도 없다. "drop what the `verify` summary already failed"는 요약에 층별 판정만 있는데 후보를 어느 층에 대는지 규칙이 없다. 바꿀 것: 설계 7.4절의 `record.json` 예시(L1189-1396, `layers[].n/name/status`)를 fixture로 복사하고 한 층을 `fail`로 바꾼 사본을 둔다. `verify-summary.md`의 꼴(층마다 한 줄)과 대는 규칙(build, lint, type, 테스트 실패, 테스트 강도에 관한 claim이고 그 층이 `fail`)을 적는다. run A의 기대값에 "not checked 목록이 있다"를, run D에 사본을 넘겨 "`packet/verify-summary.md`에 층별 줄만 있다"를 더한다.
- R2-L3 (C8 L93-96). 설계 4.4절의 표(L679-687)에는 경로 패턴 말고 변경 줄 내용 패턴(`.py`의 `threading`·`asyncio`, C/C++의 `malloc`·`memcpy`, `.go`의 `go` 문 등)이 있고 걸리면 red다. `--numstat`과 `--name-only`로는 볼 수 없는데 C8의 "뺀 것" 목록에 없다. 바꿀 것: 뺀 것으로 적거나 `git diff -U0`의 추가 줄에 적용한다.
- R2-L4 (Step 1 L138-143). `schema`와 `expect_exit`에도 `true`와 `1.0`을 거부한다고 적는다(Python에서 `True == 1`, `1.0 == 1`). `cmd`는 비어 있지 않은 문자열로 적는다(설계 L1516의 꼴). 설계의 `[layer7] max_findings = 20`(L1111)과 jreview의 최대치(검증 30개)가 다르다. README의 known limits에 적거나 20으로 맞춘다.
- R2-L5 (C5, C6, stage 9). 한도 30을 넘을 때 어느 후보부터 검증하는지 없다(예: intent 후보, finder가 적은 severity 순, source 순). `find.md`의 출력에 `severity`가 있는데(L186) C5는 verifier가 정한다고 한다. finder의 값은 순서에만 쓴다고 적는다. `nit` → `low`를 verifier가 바꿀 수 있는지도 정한다. verifier를 한 번에 몇 개까지 띄우는지(worktree 30개와 subagent 30개 동시)를 `settings.yaml`에 값으로 둔다.
- R2-L6 (Step 2 `parts.md`, Step 7). 이 기계에서는 Python diff가 모두 `incomplete`이므로 어느 run도 `complete`를 보이지 않는다. 항상 `incomplete`를 쓰는 skill도 모든 run을 통과한다. `parts.md`의 설치 명령은 한 번도 실행되지 않는다(Step 2의 검사는 확인 명령만 돌린다). 바꿀 것: `pyright`와 `pyright-lsp`를 설치한 뒤의 run 하나(`complete`)를 더하거나, `complete`를 본 적이 없다고 README에 적는다. `ast-grep`과 LSP는 stage 4의 결과를 "쓸 수 있는 도구" 한 줄로 find와 verify의 prompt에 넘긴다. 그러지 않으면 CLI 도구는 subagent가 있는 줄 모른다.
- R2-L7 (Step 0, Step 1, `scripts.md` L17-28). `make_scratch.sh`와 `fake-codex/codex`에 `set -euo pipefail`, 사용법, `shellcheck -x -S style` 0건을 검사로 넣는다(`shellcheck`는 `/opt/homebrew/bin`에 있다). Python은 어느 linter로 통과를 볼지 적는다(`ruff`는 이 기계에 없다).
- R2-L8 (Step 2 L155, L170, stage 7 L230). `code-review` 수준이 `settings.yaml`과 `tiers.md` 두 곳에 있다. 값은 한 곳에만 두고 다른 쪽은 가리키게 한다.
- R2-L9 (Step 0 `make_scratch.sh`, Step 5, run B·F). 빠진 재료: run F의 "고친 commit", Step 5의 "feature branch에서 `REVIEW.md`를 고친 commit". run B를 intent와 acceptance 없이 부르고 "`intent check`: skipped"를 기대값에 넣는다(spec L95-96을 지나는 run이 지금은 없다).
- R2-L10 (Step 8 L302-304). 평가 세트 절에 spec의 두 용도가 빠졌다: 설치된 skill의 버전이 바뀔 때의 회귀 검사(L186-187), 같은 변경을 여러 번 돌려 중복 제거·cap·등급의 흔들림을 보는 것(L42-44). 심은 결함을 "찾았다"고 세는 기준(path, 줄 범위, 뜻)도 적는다.
- R2-L11 (Step 0 probe 2, Step 3). `security-review`의 설명은 "pending changes on the current branch"이고 수준·대상 인자를 받는지 모른다. probe 2에서 인자와 리뷰 범위를 기록하고, 대체 경로(`claude -p`)도 실패하면 source를 끈다는 결과 규칙을 더한다. "No prompt names a model, vendor or effort"는 `grep -inE 'claude|codex|subagent|skill tool' roles/*.md`가 비는 것으로 검사한다. `git log`·커밋 메시지·에이전트 보고서 금지를 `intent.md`와 `verify.md`에도 넣고, 이전 run의 `.jreview/`도 읽지 않는다고 적는다.

## Not checked

- 실행이 필요한 것은 돌리지 않았다(읽기 전용 조건): probe 1~3의 결과, `-c sandbox_mode="read-only"`가 실제로 먹는지, 배경 subagent가 권한 요청에 답을 받는지(R2-M3은 `plan-review.md` L9의 기록과 도구 설명에 근거한다), 동시에 띄울 수 있는 subagent 수, main 세션이 기다리는 subagent를 멈출 수 있는지.
- LSP 플러그인을 설치했을 때 general-purpose subagent가 그 도구를 쓸 수 있는지, 작업 폴더 밖의 worktree 파일에 대해 LSP가 답하는지. 플러그인이 하나도 설치돼 있지 않아 볼 수 없었다.
- `security-review` skill이 받는 인자와 출력 형식, `codex review`의 출력 형식. 둘 다 후보 목록으로 옮기는 규칙이 plan에 따로 없고 "읽을 수 없으면 실패한 source"(6장)에 기댄다.
- `~/jflow/setup/engines.yaml`의 실제 형식과 값. 파일이 없다.
- 설계 문서는 3.8절, 4장, 7.2절의 `[layer7]`, 7.4절, 7.8절만 읽었다.
- `tools/merge.py`, `sync-from-vault.sh`, 빌드와 테스트는 사용자 지시에 따라 보지 않았다.
