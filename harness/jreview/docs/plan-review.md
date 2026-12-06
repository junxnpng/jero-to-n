verdict: fix
open_high: 1
target: jun-harness/jreview/plan.md

# jreview plan 리뷰

대상은 2026-12-05 19:39 판의 `plan.md`다(Step 6이 "Use by path, no install"인 판). 리뷰 도중 plan이 두 번 바뀌었고, 마지막 판을 다시 읽고 썼다. 위치(`jun-harness/jreview/`), 빌드 연결을 하지 않는다는 것, `/jreview` 호출을 이 plan이 보이지 않는다는 것은 사용자 결정으로 보고 지적하지 않았다. spec의 결정도 다시 따지지 않았다.

확인 방법: 아래 파일을 읽었고, 읽기 전용 명령만 돌렸다(빌드는 scratchpad로 출력, 테스트는 임시 복사본에서 돈다). `git worktree` 동작을 scratch 저장소에서 직접 돌려 보는 것은 권한이 거부되어 하지 못했고, 그 항목(M3)은 `git worktree remove -h`의 출력과 git 문서에 근거한다.

요약: High 1건, Medium 9건, Low 7건. High는 spec의 "Settings" 결정(자체 설정 파일)이 plan에 자리가 없다는 것이다. Done-when 2~6을 막는 Medium은 없다.

## High

### H1. spec의 자체 설정 파일이 plan에 없다 (§1 파일 목록, Step 4 stage 1·3, Step 7)

- 근거. `spec.md` L146-151: "The review system has its own settings file." "the path and the mapping from jflow keys to the values the reviewer needs live in our settings file and can be changed freely". plan §1(L13-34)에는 설정 파일이 없고, Step 4 stage 3(L148-150)은 경로 `~/jflow/setup/engines.yaml`과 키 `roles.review`를 `SKILL.md`에 직접 적는다. spec L103-105의 "extra candidate sources that can be switched on and off"도 스위치를 둘 곳이 없다(stage 1의 인자에도 없다).
- 같은 곳의 모순 두 가지.
  - spec L154-155: `effort`가 없으면 엔진 기본값을 쓰고 아무것도 넘기지 않는다. plan stage 3은 "unless all three overrides are given", "Missing file or value: ... stop"이라서 `effort` 없는 설정이나 `--vendor --model`만 준 호출이 멈춘다.
  - 이 세션의 Agent 도구는 `model`을 `sonnet|opus|haiku|fable` 가운데 하나로만, `effort`를 `low|medium|high|xhigh|max`로만 받는다. `engines.yaml`의 `model` 값을 이 이름으로 바꾸는 대응표가 필요한데, spec은 바로 그 대응을 설정 파일에 두라고 했다.
- 검사 쪽 영향. `ls ~/jflow` → "No such file or directory". plan §5는 `engines.yaml` 생성을 사용자 몫으로 뺐다. 그러면 Step 3의 수동 실행과 Step 7의 run A, B, D, E, F는 override로만 돌 수 있는데 plan에 그 말이 없다. "설정 파일에서 읽어 subagent에 넘긴다"는 경로는 어느 검사도 지나지 않는다.
- 바꿀 것.
  1. §1에 `jun-harness/jreview/settings.md`(또는 `.yaml`)를 더한다. 내용: jflow 설정 경로, 읽을 키(`roles.review`의 `engine`/`model`/`effort`), 모델 값 → subagent에 넘길 이름의 대응, 추가 source별 on/off, 등급별 `code-review` 수준(M5).
  2. stage 3을 "설정 파일을 읽고, 거기 적힌 경로에서 값을 읽는다. `engine`과 `model`은 필수, `effort`는 없으면 넘기지 않는다"로 고친다. override도 `--effort`는 선택으로 둔다.
  3. Step 7에 "run A, B, D, E, F는 설정 파일의 경로를 scratch의 `engines.yaml`(format 1, `roles.review` 한 줄)로 돌려서 실행한다"를 적고, 그중 한 run은 `effort` 없는 줄로 돌린다. run C는 지금처럼 파일이 없는 경우다.

## Medium

### M1. 빠진 부품의 "incomplete" 표시가 약해졌고, run A/B의 기대값이 spec과 어긋난다 (Step 2 `parts.md`, Step 3 `verify.md`, Step 4 stage 4·14, Step 7 run A·B, §4의 5번)

- 근거. spec L65-66: 빠진 부품은 설치법을 알리고 계속하되 출력을 "incomplete"로 표시한다. plan stage 4(L151)는 "note the missing ones"뿐이고 stage 14(L172-174)의 규칙에도 없다. 이 기계에는 `gopls`, `pyright`, `ast-grep`이 없다(`which gopls pyright ast-grep` → not found; spec L246-247은 플러그인도 전부 없다고 적는다). 그런데 run A와 B는 `complete`를 기대한다(L201-204). skill이 spec대로면 run A가 기대와 어긋나고, plan대로면 spec과 어긋난다.
- spec L57-59, L61은 LSP 플러그인을 verifier가 "is this path actually called" 같은 질문에 쓰고 `ast-grep`은 있으면 쓴다고 했다. plan의 `verify.md`(L127-132)에는 둘 다 없다. 부품을 설치해도 쓰는 곳이 없다. Codex 플러그인(`/codex:review`)도 `parts.md`에만 있고 어느 stage도 쓰지 않는다.
- §4의 5번이 근거로 드는 run E는 "있는데 실패하는" Codex만 보인다. "없는 부품"의 동작은 어느 run도 확인하지 않는다.
- 바꿀 것.
  1. `parts.md`에 부품마다 "필요한 경우"(등급, 언어)를 열로 넣고, stage 4를 "이번 diff에 필요한 부품이 없으면 `incomplete`, 선택 부품(`ast-grep`)은 표시만"으로 적는다. Codex 플러그인은 1판에서 쓰는지 안 쓰는지 한 줄로 정한다.
  2. run A/B의 기대값을 "이 기계의 실제 부품 상태에서 나와야 하는 status"로 고친다(Python scratch라면 `pyright-lsp`가 없어 `incomplete`와 그 부품 이름, 또는 먼저 설치하고 `complete`). 보고서의 빠진 부품 목록이 stage 4의 결과와 같은지도 기대값에 넣는다.
  3. `verify.md`에 "정의·참조를 찾는 도구가 있으면 호출 경로 질문에 쓰고, 없으면 검색으로 한다"를 하네스 이름 없이 넣는다.
  4. Step 2의 검사에 "`parts.md`의 확인 명령을 이 기계에서 한 번씩 돌려 결과를 적는다(기대: Codex CLI와 `clangd`만 있음)"를 더한다.

### M2. 중복 제거와 후보 상한이 검증 앞에 있어 spec의 단계 순서와 다르다 (Step 4 stage 9-10, C6)

- 근거. spec L102: "Stages: find, merge candidates, independent verification with repro, deduplication, cap." spec L109-110: "every finding, whatever its source, passes the same verification". plan은 stage 9에서 중복을 지우고 C6로 15개를 넘는 후보를 자른 뒤 stage 10에서 검증한다. 순서를 바꾼 것은 §2의 선택 목록에 없다. 모델이 다른 결함을 중복으로 잘못 묶거나 C6가 자르면 그 후보는 검증 없이 사라지고, 보고서의 status는 그대로 `complete`다.
- 바꿀 것. 둘 중 하나. (a) spec 순서대로 검증 뒤에 중복을 지운다. (b) 순서를 바꾸는 것을 C8로 적어 사용자가 고르게 하고, C6가 하나라도 자르면 보고서 첫 줄들에 `candidates not verified: N`을 쓰고 status를 `incomplete`로 한다. 어느 쪽이든 intent check의 `not met` 후보는 C6에서 자르지 않는다.

### M3. C7의 worktree가 적힌 대로는 지워지지 않고, head가 아닌 작업 트리를 읽을 수 있다 (C7, Step 3 `verify.md`, Step 4 stage 2·10)

- 근거. `git worktree remove -h`(git 2.54.0): "-f, --[no-]force  force removal even if worktree is dirty or locked". git 문서상 추적되지 않은 파일이 있는 worktree는 `--force` 없이 지워지지 않는다. `kind: "test"` repro는 worktree에 새 테스트 파일을 쓰므로 C7의 `git worktree remove`는 그때마다 거부된다(직접 실행은 권한 거부로 못 했다).
- 그 밖에 plan에 없는 것.
  - verifier가 실패하면(stage 14의 `verifier-failed`) worktree와 `.git/worktrees/` 항목이 남는다. 치우는 주체가 없다.
  - stage 10은 verifier를 병렬로 돌리는데 worktree 경로를 후보별로 나눈다는 말이 없다.
  - `verify.md`는 "repository at head"를 읽는다고 하지만 subagent의 작업 폴더는 사용자의 작업 트리다. 커밋하지 않은 수정이 있으면 diff(merge base~head)와 읽는 코드가 다르다. preflight(L146-147)는 작업 트리 상태를 보지 않는다. 전부 미커밋인 흔한 경우에는 "non-empty diff"에서 이유 없이 멈춘다.
  - worktree가 run 폴더 안에 있어 verifier 바로 옆에 `candidates/`와 `packet/`이 있다. "not the finder's evidence"가 경로상으로도 지켜지지 않는다.
- 바꿀 것. worktree는 main 세션이 만든다. preflight에서 head SHA를 고정하고, 후보마다 run 폴더 밖 임시 경로에 `git worktree add --detach <path> <sha>`로 만들어 verifier에게 그 경로만 저장소로 준다. 끝나면 main 세션이 `git worktree remove --force`와 `git worktree prune`을 돌린다. preflight에 "작업 트리에 미커밋 변경이 있으면 리뷰 범위가 head까지임을 알리고 보고서 첫 줄들에 적는다. diff가 비었는데 미커밋 변경이 있으면 그 사실을 말하고 멈춘다"를 더한다. Step 7에 "run 뒤 `git worktree list`에 남은 것이 없다"를 기대값으로 넣는다.

### M4. `codex review`에는 sandbox 옵션이 없다 (Step 4 stage 7, `parts.md`, run E)

- 근거. `codex review --help`(codex-cli 0.164.0)의 옵션은 `-c`, `--strict-config`, `--enable`, `--disable`, `--uncommitted`, `--base`, `--commit`, `--title`이 전부다. `-s, --sandbox`는 `codex`와 `codex exec`에만 있다. stage 7의 "with a read-only sandbox"는 쓸 명령이 정해지지 않았다. spec L222-224는 같은 실행이 `sandbox: danger-full-access`로 돌았다고 적는다. 검사도 없다. run E는 Codex가 실패하기만 하면 통과한다.
- 바꿀 것. `parts.md`에 정확한 명령을 적는다(후보: `codex review --base <base> -c sandbox_mode="read-only"`. 키 이름은 이 리뷰에서 실행으로 확인하지 못했다). Step 2의 검사에 "그 명령의 시작 출력에 `sandbox: read-only`가 보인다"를 넣는다. 모델 오류(HTTP 400)로 실패하는 지금도 시작 출력은 볼 수 있다. 확인되지 않으면 red의 Codex source를 켜지 않고 "no cross review"로 간다고 적는다.

### M5. subagent에서 내장 `code-review`를 기다리는 방법이 확인되지 않았고, `security-review`는 어느 검사에도 없다 (Step 4 stage 7, Step 7 run D·E)

- 근거. spec L233-236은 subagent가 `code-review`를 부를 수 있고 결과가 "arrives later as a notification"이라고만 확인했다. subagent가 그 알림을 받은 뒤 결과를 돌려주는지는 확인된 적이 없다. stage 7은 "result awaited" 한마디다. 이 가정은 Step 7 run D에서야 처음 시험된다. 틀리면 Step 4를 다시 써야 한다.
- `code-review`의 설명: 수준(`low|medium|high|...`)을 안 주면 "reuses the level you typed last"이고, `max`/`ultra`는 사용자가 명시할 때만 쓴다. plan은 수준도 대상(`<base>...HEAD`)도 정하지 않아 run마다 달라진다. fork는 부른 쪽의 모델을 그대로 쓰므로(Agent 도구 설명: fork는 `model` override를 무시) 설정의 model/effort가 이 source에 어떻게 적용되는지도 적어야 한다.
- `security-review`는 spec L225가 "has not been run in this check"라고 적은 부품이다. run E의 기대값(L209-210)에 `candidates/security-review.txt`가 없다. red 등급의 이 source는 한 번도 실행이 확인되지 않는다.
- 바꿀 것.
  1. Step 4 앞에 시험 단계를 둔다: scratch 저장소에서 "subagent → Skill `code-review <수준> <base>...HEAD` → 결과 문자열이 main 세션에 돌아온다"와 `security-review`의 같은 경로를 한 번씩 돌린다. 안 되면 spec L231-232가 확인한 `claude -p "/code-review <수준> <base>...HEAD"`를 Bash로 부르는 것으로 바꾼다.
  2. 등급별 `code-review` 수준과 대상 인자를 `tiers.md`(또는 H1의 설정 파일)에 고정한다.
  3. run E의 기대값에 "`candidates/security-review.txt`가 있고 그 후보가 검증을 거쳤다"를 더한다.

### M6. 재리뷰 횟수를 셀 곳이 없다 (Step 4 stage 13, Step 7 run F)

- 근거. stage 13은 "refuse a third round"라고 하지만 입력은 `--previous <findings.json>`뿐이다. `findings.json`은 7.8 형식 그대로이고 Step 1의 checker는 모르는 키를 오류로 본다. 회차를 적을 필드가 없다. 그래서 spec L161-162의 "At most 2 rounds"는 적힌 대로는 지켜질 수 없다. run F도 거부를 시험하지 않는다. 처음 리뷰가 1회차인지도 정해지지 않았다.
- 바꿀 것. `report.md` 첫 줄들에 `round: N`과 `previous: <run 폴더>`를 넣는다(`output-format.md`에 추가). `--previous`는 run 폴더를 받고 skill이 그 `report.md`의 `round`를 읽는다. "2 rounds"가 무엇을 세는지 한 줄로 정한다. Step 7에 run G(run F의 결과로 한 번 더 호출 → 거부, `findings.json` 없음)를 더한다.

### M7. checker가 두 번 실패한 `failed` 리뷰에 `findings.json`이 남는다 (Step 4 stage 12·14)

- 근거. spec L169-172: 실패한 리뷰는 "no findings"처럼 보이면 안 되고, 실패는 보고서 첫 줄과 "whether `findings.json` exists"로 드러난다. stage 12는 두 번째 오류에서 status만 `failed`로 한다. 형식이 틀린 `findings.json`은 그대로 남아, 파일 존재로 판단하는 쪽은 성공으로 읽는다.
- 바꿀 것. stage 12에 "두 번째 오류면 파일을 `findings.invalid.json`으로 바꾸고 `findings.json`을 남기지 않는다"를 더한다. stage 2-3에서 멈출 때도 같은 규칙임을 stage 14에 적는다.

### M8. 일부 검사가 그 시점에 할 수 없거나, 떨어뜨리는 경로를 한 번도 지나지 않는다 (Step 2·3·4의 Check, Step 7)

- 근거.
  - Step 2의 검사(L112-114) "every `reason` value is used by a rule in step 4"는 Step 4가 쓰이기 전이라 할 수 없다.
  - Step 4의 검사(L177-178)는 "stage → spec bullet" 방향만 본다. 빠진 결정을 잡는 것은 반대 방향인데, 그 read-through는 Step 2에 있고 `SKILL.md`가 없는 시점이다. H1, M1, M2가 그 틈으로 빠졌다.
  - Step 3은 `verify`가 진짜 결함을 `confirmed`하는 것만 본다. 틀린 주장을 `unconfirmed`로 돌리는 것(spec L114-117의 핵심)은 검사하지 않는다. Step 7의 run A~F에도 후보가 떨어지는 경우가 없어 `dropped.json`은 한 번도 쓰이지 않는다.
  - "the scratch change with the planted median bug"는 Step 3, 5, 6, 7이 쓰지만 만드는 단계가 없다. yellow와 red가 되는 변경도 정해져 있지 않다.
- 바꿀 것.
  1. `reason` 대조와 "spec Decisions의 bullet마다 `SKILL.md`·role·reference의 위치를 적은 표"를 Step 4의 검사로 옮긴다. 표는 README에 둔다.
  2. Step 3의 검사에 "깨끗한 코드에 대한 틀린 주장 하나 → `unconfirmed`"를 더한다. Step 7 run A의 입력에 틀린 후보 하나를 섞어 `dropped.json`에 `unconfirmed`로 남는 것을 기대값에 넣는다.
  3. Step 1 앞에 scratch 저장소를 만드는 단계(명령 목록 또는 `tests/` 아래 스크립트: 결함 branch, 깨끗한 branch, yellow가 되는 변경, 민감 경로를 건드려 red가 되는 변경)를 둔다. run A, D, E의 기대값에 "보고서의 tier가 green/yellow/red"를 더한다.

### M9. 이 폴더가 있는 동안 기존 빌드가 거부되고, 동기화가 폴더를 지운다는 위험이 plan에 없다 (§1 L36-39, §5, §6)

위치와 "빌드 연결은 나중"은 사용자 결정이라 그 자체는 지적하지 않는다. plan이 "changes no file outside that folder"라고만 적어 아래 결과가 드러나지 않는다는 점만 적는다.

- 근거 1. `tools/merge.py` L201-219의 `list_harness`는 `jun-harness/` 아래에 `AGENTS.md`, `claude/`, `codex/`, `docs/` 말고 다른 것이 있으면 빌드를 멈춘다. `tools/srcfiles.py`는 커밋 전의 파일도 센다. `python3 tools/merge.py --repo . --out <scratchpad>/dist` → `merge refused: jun-harness/jreview/plan.md: unknown item in jun-harness/ (allowed: AGENTS.md, claude/, codex/, docs/)`, rc=1. `bash tests/test_build_link.sh`도 첫 항목부터 같은 메시지로 실패한다. 즉 지금 이미 `./setup.sh`가 "the build failed"로 끝나고, 다른 설정의 변경도 `dist/`에 못 들어간다. `jun-harness/jverify/`도 같은 이유로 걸린다.
- 근거 2. `sync-from-vault.sh` L63, L271: `jun-harness/`는 relay에서 `rsync --delete`로 미러된다(`README.md` L71: "deletions included ... Do not edit them here"). L315-318: 미러 경로에 미커밋 변경이 있으면 `--apply`가 거부된다. 커밋한 뒤에는 relay에 `jreview/`가 없는 한 다음 `--apply`가 폴더 전체를 지운다. `--keep`은 relay에도 있는 파일에만 쓸 수 있다(L186-189).
- 바꿀 것. §6에 두 위험을 적고, §5의 "install script" 항목에 그 작업이 풀어야 할 것을 적는다: (a) `merge.py`의 `list_harness`가 `jun-harness/jreview/`(와 `jverify/`)를 허용할 것, (b) skill로 놓을 때 `spec.md`, `plan.md`, 리뷰 파일, `tests/`를 빼는 규칙(현재 `plan_skills`에는 제외 기능이 없다), (c) 동기화가 이 폴더를 지우지 않게 원본 저장소에 같은 폴더를 두거나 `sync-from-vault.sh`에 제외를 둘 것. `link.sh`는 `skills/`를 항목별로 연결하므로(L143 `PER_ENTRY`) 고칠 것이 없다. 그때까지 `./setup.sh`가 막힌다는 것을 사용자에게 알리는 한 줄을 plan 머리에 둔다.

## Low

- L1 (Step 1, tests first). 테스트가 checker를 subprocess로 부르면 "missing file exits 2"는 checker가 없을 때도 통과한다(`python3 /nonexistent_checker.py x.json` → rc=2로 확인). 나머지 테스트도 "파일 없음"이라는 한 가지 이유로만 실패한다. 바꿀 것: 항상 exit 0인 빈 checker를 먼저 두고 거부 테스트가 각자의 이유로 실패하는 것을 본 뒤 구현한다. 이 기계의 `python3`은 3.9.6이므로 3.9 문법으로 쓴다고 적는다. `line`과 `expect_exit`에 `true`나 `1.0`을 넣은 경우를 테스트 목록에 더한다(Python에서 `bool`은 `int`다).
- L2 (Step 1·2, 설계 문서 경로). spec L10의 `verification/design/agent-code-verification-architecture.md`는 이제 없다(`ls verification` → `reports`, `research_notes`, `spec-review`). 같은 문서가 `jun-harness/jverify/design.md`에 있다(7.8절 L1526, 4장 L608). plan에 이 경로를 적고, 7.8 예시는 `tests/` 아래 fixture로 복사해 쓴다고 적는다.
- L3 (C1, Step 6, 경로로 쓰기). 경로로 쓰는 것 자체는 된다. 지켜야 할 것 세 가지를 Step 4에 적는다. (a) subagent에 필요한 글(role 본문, `severity.md`, 출력 형식)은 main 세션이 읽어 prompt에 넣거나 `packet/`에 복사한다. 저장소 밖 절대 경로를 subagent가 직접 읽게 하면 읽기 권한에서 막힐 수 있다. (b) `SKILL.md`는 `$ARGUMENTS` 치환이나 front matter의 `allowed-tools`, `model`, `context` 같은 설치된 skill에서만 동작하는 기능에 기대지 않는다. 인자는 "사용자 말에서 읽는다"로 쓴다. (c) C1의 "the skill's first stage finds that folder"가 stage 목록에 없다. stage 0으로 넣고, "자신이 읽은 `SKILL.md`의 폴더, skill로 불렸으면 알려 준 base directory"로 적는다. Step 6의 검사에는 "`python3 <그 경로>/bin/check_findings.py`가 그 세션에서 실행된다"를 더한다.
- L4 (C3). 리뷰 대상 저장소가 linked worktree이면 `.git`은 파일이라 `.git/info/exclude`가 없다. `git rev-parse --git-path info/exclude`의 경로에 쓴다고 적는다.
- L5 (C5·C6, `severity.md`). C6의 "highest claimed severity first"는 severity가 없는 `important` 후보의 순서를 정하지 않는다. verifier는 claim만 받으므로 "intent나 acceptance criterion을 깬다"로 `high`를 줄 근거가 없다. intent 후보의 claim에 기준 문장을 넣고 severity는 규칙으로 `high`라고 적는다.
- L6 (`tiers.md`, `find.md`, `intent.md`). (a) 설계 4.2절의 green 조건에는 "작업 id가 있다"와 사용처 수가 있다. "reduced to what can be decided from the diff alone"으로 빼는 규칙(작업 id, 사용처 수, 기간 이동, 묶음 재판정)을 §2의 선택으로 적는다. 판정에 쓰는 명령(`git diff --numstat`, `--name-only`)도 적는다. (b) `find.md`의 금지 목록에 "`git log`와 커밋 메시지, 에이전트 보고서 파일을 읽지 않는다"가 없다(spec L94). (c) intent만 있고 acceptance criteria가 없는 호출에서 `intent.md`를 돌리는지 정해지지 않았다(spec L81-82는 "criteria and intent").
- L7 (Step 7·8). (a) run E는 "오늘 Codex가 실패한다"에 기대므로 사용자가 Codex 설정을 고치면 실패 경로를 더는 시험하지 않는다. `PATH` 앞에 exit 1로 끝나는 가짜 `codex`를 두고 돌린다. (b) source와 verifier의 제한 시간이 없어 멈춘 실행을 "failed"로 볼 기준이 없다(설계의 `[layer7] timeout_s = 600`이 참고값). (c) Step 7의 검사가 Step 8에서 쓰는 README에 run 폴더를 적으라고 한다. 증거 폴더를 어디에 두는지(scratch의 `.jreview/`는 사라진다. 이 저장소는 공개 저장소다)를 정하고 그 기록은 Step 8로 옮긴다. (d) §4의 3번은 Step 1 테스트만 든다. run A에서 만들어진 파일이 그 checker를 통과한다는 것도 근거에 넣는다.
