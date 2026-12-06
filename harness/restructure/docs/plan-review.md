verdict: fix
open_high: 2
target: docs/restructure/plan.md

# plan.md 리뷰 (revision 1)

리뷰 일자: 2026-12-06 · 대상 커밋: `main` `6f1b77e` · 리뷰어는 plan 을 쓰지 않은 새 세션이다.
읽기 전용 명령만 실행했다 (`ls`, `readlink`, `grep`, `git log/status/ls-files`, `diff`,
`python3 tools/distctl.py verify dist`). `setup.sh`, `link.sh`, `sync-from-vault.sh`, 테스트
스크립트, `claude` 는 실행하지 않았다.

요약: High 2, Medium 14, Low 10. High 두 건은 모두 "복사본이던 `dist/` 가 링크로 바뀌면
`realpath` 기준 상대 경로가 달라진다"는 같은 뿌리에서 나오고, plan 의 검사로는 둘 다 드러나지
않는다. 나머지는 전환 절차(3.4, 3.5), 링크 기록(`dist/LINKS`), 충돌 판정 규칙의 빈 곳이다.

## High

### H1. jflow 훅이 새 배치에서 jflow 라이브러리를 못 찾고, 조용히 꺼진다
- 위치: 1절 매핑표(`jflow_*.py` → `harness/jflow/hooks/`, `jflow/**` → `harness/jflow/files/jflow/**`, "unchanged"), choice 12, choice 29, step 2.1, step 3.6.
- 문제: choice 12 는 "훅은 `realpath(__file__)` 로 `jflow_hooklib.py` 를 찾고, 그 폴더에 라이브러리가 있다"까지만 확인했다. 그런데 `jflow_hooklib.py` 자신이 같은 `realpath` 기준으로 `../jflow/` 를 가리킨다.
- 근거: `jun-harness/claude/hooks/jflow_hooklib.py:19-22`
  ```
  HERE = os.path.dirname(os.path.realpath(__file__))
  LIB = os.path.normpath(os.path.join(HERE, "..", "jflow", "lib"))
  JFLOW_BIN = ... (HERE, "..", "jflow", "bin", "jflow")
  MD_FORMAT = ... (HERE, "..", "jflow", "docs", "md-format.md")
  ```
  지금은 `dist/.claude/hooks/` 와 `dist/.claude/jflow/` 가 복사본으로 나란히 있어서 맞는다. 새 배치에서 `~/.claude/hooks/jflow_hooklib.py` 의 realpath 는 `<repo>/harness/jflow/hooks/jflow_hooklib.py` 이고, `HERE/../jflow/lib` 는 `<repo>/harness/jflow/jflow/lib` 가 된다. 실제 위치는 `<repo>/harness/jflow/files/jflow/lib` 이다.
  `H.lib()` 를 부르는 곳: `jflow_guard.py:435`, `jflow_session.py:125`, `jflow_stop.py:141`, `jflow_stopfail.py:52`, `jflow_prompt.py:31`. 예외는 `jflow_hooklib.py:148-155` 의 `run()` 이 잡아서 exit 0 으로 끝낸다 (fail open).
- 실패 시나리오: jflow 를 켠 기계(`~/.config/jflow/config.json` 있음, 마커 있는 세션)에 새 설치를 하면 guard(쓰기 제한, push/PR 게이트), stop, session, prompt 훅이 전부 `ModuleNotFoundError` → exit 0 으로 끝난다. 막는 것이 하나도 없고 오류도 보이지 않는다 (`run/hook-errors.log` 한 줄뿐). 훅이 출력하는 `JFLOW_BIN`, `MD_FORMAT` 경로도 없는 경로가 된다.
- 검사가 못 잡는 이유: choice 29 와 step 3.6 의 검사는 "설정 없이 `{}` 를 넣고 exit 0" 이다. 이 경로는 게이트(`jflow_hooklib.py:105-119`)에서 끝나 `lib()` 까지 가지 않고, 훅은 무엇이 깨져도 exit 0 이므로 이 검사는 실패할 수 없다. `jflow status`(3.6)는 `bin/jflow` 자신의 `../lib` 만 본다 (`jflow/bin/jflow:25-26`, 이쪽은 새 배치에서도 맞다). done-when 8 의 "jflow 훅이 여전히 동작한다"가 실제로는 보이지 않는다.
- 제안:
  1. step 2.1 에 훅 수정을 넣는다. 가장 작은 변경: `jflow_hooklib.py` 가 `HERE/../jflow` 가 없으면 `HERE/../files/jflow` 를 쓴다 (A 의 옛 배치와 B 의 새 배치 모두에서 맞다). 또는 `${CLAUDE_CONFIG_DIR:-~/.claude}/jflow` 를 쓴다. 매핑표의 "unchanged" 를 고친다.
  2. 이 변경은 A 로 가야 하므로 step 2.4 에 `offer.sh harness/jflow` 를 더한다.
  3. `harness/jflow/tests/run.sh` 에 게이트를 지나는 검사를 넣는다: 임시 설치의 `$H/.claude/hooks` 에서 `import jflow_hooklib as H` 후 `os.path.isdir(H.LIB)`, `os.path.isfile(H.JFLOW_BIN)`, `os.path.isfile(H.MD_FORMAT)`, `H.lib()` 가 성공하는지 본다. 가능하면 테스트용 `JFLOW_CONFIG` 와 마커로 guard 가 실제로 exit 2 를 내는 경우 하나를 더한다. step 3.6 도 같은 검사를 쓴다.

### H2. `CLAUDE.md` 를 `harness/core/files/` 의 링크로 두면 `@AGENTS.md` 가 풀리지 않을 가능성이 높고, 그것을 보는 검사가 없다
- 위치: choice 6, 1절 매핑표(`harness/core/files/CLAUDE.md`), choice 8, step 3.6.
- 문제: 새 배치에서 `~/.claude/CLAUDE.md → <repo>/dist/.claude/CLAUDE.md → ../../harness/core/files/CLAUDE.md` 이고 내용은 `@AGENTS.md` 한 줄이다. Claude Code 가 import 를 "링크를 다 푼 실제 파일의 폴더" 기준으로 풀면 대상은 `<repo>/harness/core/files/AGENTS.md` 인데, 그 파일은 없다 (생성된 `AGENTS.md` 는 `dist/.claude/` 에, 조각은 `harness/core/AGENTS.md` 에 있다).
- 근거: 이 리뷰 세션에 실린 지침 목록이 `~/.claude/CLAUDE.md`(내용 `@AGENTS.md`) 다음에 import 된 파일을 `/Users/jun/Documents/jero-to-n/dist/.claude/AGENTS.md` 로 표시한다. 즉 import 가 `~/.claude/` 가 아니라 링크 대상의 폴더(`dist/.claude/`) 기준으로 풀렸다. 지금은 `tools/merge.py:238-241` 이 두 파일을 같은 폴더에 만들기 때문에 어느 쪽으로 풀어도 맞는다. 새 배치에서는 한 가지 해석에서만 맞는다. 이 동작을 `claude` 로 직접 확인하지는 못했다 (실행 금지).
- 실패 시나리오: 전환(3.4) 뒤 새 세션에서 전역 지침(`AGENTS.md`: 한국어로 답한다, 개인 설정은 개인 저장소에만 둔다)이 아무 오류 없이 빠진다. 3.6 의 네 검사(스킬, 훅, `/jreview`, making-slides)는 지침 로드를 보지 않으므로 전부 통과한다.
- 또 하나: `CLAUDE.md` 가 core 의 파일이 되면 "AGENTS.md 조각은 있는데 core 가 목록에 없는" 설치에서는 `AGENTS.md` 만 만들어지고 읽히지 않는다. 지금 `merge.py` 는 둘을 항상 함께 만든다.
- 제안:
  1. `dist/.claude/CLAUDE.md` 를 설치 스크립트가 `AGENTS.md` 와 함께 만든다. 가장 단순한 형태는 `dist/.claude/CLAUDE.md -> AGENTS.md` 상대 링크다 (import 가 필요 없다). 생성 파일 셋으로 두는 방법도 있다. 어느 쪽이든 spec 의 "생성 파일은 둘" 문구와 닿으므로 아래 질문 Q1 로 올린다.
  2. step 1.8 probe 에 "AGENTS.md 조각에 넣은 고정 토큰을 `claude -p` 가 답하는가"를 더하고, step 3.6 에도 같은 검사를 넣는다.

## Medium

### M1. `make_scratch.sh` 가 옮겨진 뒤 `settings.yaml` 을 못 찾아 3.6 의 `/jreview` 검사가 쓰인 대로는 돌지 않는다 (done-when 8 을 막는다)
- 위치: 1절 매핑표(`tests/make_scratch.sh` → `skill/jreview/tests/`, `settings.yaml` → `harness/jreview/files/jreview/`), step 2.2, step 3.6.
- 근거: `jun-harness/jreview/tests/make_scratch.sh:66-67, 405-408` 은 `$skill_dir/settings.yaml`(tests 의 부모 폴더)을 읽고, 없으면 "settings copies not written" 만 남기고 exit 0 한다. 분리 뒤 `skill/jreview/settings.yaml` 은 없다. 기본 설정 `settings.yaml:6` 의 `engines_file: ~/jflow/setup/engines.yaml` 은 이 Mac 에 없다 (`ls` → No such file). `SKILL.md:48-55` 는 엔진 파일이 없으면 "무엇이 없는지 말하고 멈춘다".
- 실패 시나리오: 3.6 에서 scratch 저장소를 만들고 `/jreview` 를 부르면 3단계에서 멈춰 run 폴더가 생기지 않는다.
- 제안: step 2.2 에서 `make_scratch.sh` 가 설정 원본 경로를 인자나 환경 변수로 받게 하고 기본값을 `${CLAUDE_CONFIG_DIR:-~/.claude}/jreview/settings.yaml` 로 둔다 (이 변경을 매핑표와 `test_migration.sh` 의 허용 목록에 적는다). step 3.6 은 `--settings <scratch>/settings.yaml` 을 명시한다.

### M2. 전환 절차(3.4)가 실제 설정을 비운 채로 빌드하고, 실패했을 때의 규칙이 없으며, undo(3.5)는 그 경우에 동작하지 않는다
- 위치: step 3.2, 3.4, 3.5, risk 3.
- 문제와 근거:
  1. `mv dist "$B/dist-old"` 직후부터 `install.sh --apply` 가 끝날 때까지 `~/.claude` 의 링크 전부(`settings.json`, `hooks`, `CLAUDE.md`, 스킬 10개, agent 8개)가 끊긴다. 이 사이에 뜨는 Claude Code 프로세스는 deny 목록과 guard 훅 없이 돈다. plan 은 "세션을 모두 닫는다"만 말하고 닫혔는지 보는 명령이 없다 (`~/.claude/sessions/` 에 항목 8개, `crossSessionInbound: accept` 사용 중).
  2. 3.2 에서 승인받는 dry run 은 옛 `dist/` 가 있는 상태의 계획이고 (plan 스스로 "멈추는 계획은 exit 1" 이라고 한다), 3.4 에서 실제로 도는 계획(`dist/` 없음)은 dry run 없이 바로 실행된다.
  3. `install.sh` 가 3.4 에서 멈추면 어떻게 하는지 없다. 3.5 의 `mv <repo>/dist <repo>/dist.new-$S && mv "$B/dist-old" <repo>/dist` 는 `dist/` 가 아직 없으면 첫 `mv` 가 실패해 복구 명령이 실행되지 않는다. undo 가 가장 필요한 경우에 동작하지 않는다.
  4. 옛 링크가 걸린 홈에서 새 설치로 넘어가는 경로와 undo 를 테스트 홈에서 한 번도 돌려 보지 않는다 (`scripts.md:32-33` 의 4번 단계).
- 제안: 순서를 바꾼다. (a) `install.sh --apply --dist <repo>/dist.next` 로 새 `dist` 를 옆에 만들고 `--check --dist dist.next` 로 확인한다 (형제 폴더라 `../../../` 링크가 그대로 맞다). (b) `pgrep -fl claude` 가 비었는지 본다. (c) `mv dist "$B/dist-old" && mv dist.next dist` 로 바꾼다 (끊기는 시간이 한 순간으로 줄어든다). (d) `install.sh --link ~/.claude` 로 새 링크 둘을 만들고 `--check --link ~/.claude` 를 돌린다. undo 는 `[ -e dist ] && mv dist dist.new-$S; mv "$B/dist-old" dist` 로 고치고, "3.4 의 어느 명령이든 실패하면 바로 undo" 를 적는다. 그 전에 임시 저장소 사본과 임시 홈에서 `setup.sh --apply` → 전환 → 검사 → undo → `link.sh --check` 를 한 번 돌리는 리허설 step 을 둔다.

### M3. 0절의 사실이 틀리다: 지금 `dist/` 에서 바뀐 파일은 하나가 아니라 셋이다
- 위치: 0절 셋째 항목, step 3.1, risk 4.
- 근거: `python3 tools/distctl.py verify dist` → `changed: .claude/ccusage-cache.sh`, `changed: .claude/settings.json`, `changed: .claude/statusline-command.sh`. 두 스크립트의 mtime 은 12월 5일 19:40 이고 `dist/.claude/` 폴더 mtime 은 그 전(11:54)이므로 링크를 통해 제자리에서 다시 쓰였다. 내용은 git 의 어느 버전과도 다르다 (`shasum`: 실제 `f1ee0483...`, HEAD `75b28372...`, 첫 커밋 `e93c6b34...`). 실제 파일에는 소스에 있는 jflow limits 함수(소스 102-154행)와 `${CLAUDE_CONFIG_DIR:-...}` 가 없다.
- 실패 시나리오: 3.1 은 `settings.json` 만 비교한다. 전환하면 상태 줄이 말없이 소스 버전으로 바뀐다. 12월 5일의 변경이 의도한 것이었다면 `$B/dist-old` 에만 남는다.
- 제안: 0절을 고치고, 3.1 에서 `distctl.py verify` 가 내는 모든 `changed:` 파일의 diff 를 보여 주고 파일마다 "소스로 옮긴다 / 버린다" 를 받는다. 무엇이 12월 5일에 이 파일들을 다시 썼는지도 확인한다 (질문 Q5). 같은 것이 전환 뒤에도 쓰면 이제는 저장소 작업 트리의 `harness/core/files/` 가 바뀐다.

### M4. choice 15 와 step 3.2 가 어긋난다: 옛 `dist/` 를 새 설치가 자기 것으로 볼 수 있다
- 위치: choice 15("the old prefix is still accepted when reading"), choice 16, step 1.7, step 3.2("not made by install.sh").
- 근거: `tools/distctl.py:88-93, 159-174`. `is_generated()` 는 머리말 접두사만 본다. 옛 접두사를 계속 받으면 옛 `dist/` 는 "생성된 폴더"로 통과하고, MANIFEST 와 맞는 깨끗한 상태라면 `swap()` 이 지운다 (`distctl.py:193-201`). `--dist` 의 기본값은 지금 실제 `~/.claude` 가 가리키는 `<repo>/dist` 다 (choice 19).
- 실패 시나리오: PR 1-2 의 시험 실행(step 1.7 은 `--list scripts/features.list.example` 를 넘기므로 "목록 없음" 방어가 걸리지 않는다)에서 `--dist` 를 한 번 빠뜨리면, `dist/` 가 깨끗한 기계에서는 승인 없이 실제 설정이 core 와 스킬만 있는 새 `dist` 로 바뀐다. 이 Mac 은 지금 `dist/` 가 "edited" 상태라 멈추지만 우연이다.
- 제안: 새 설치는 새 머리말(또는 `dist/FEATURES` 존재)이 있는 `dist/` 만 자기 것으로 본다고 명시하고, 옛 접두사는 `merge.py`/`setup.sh` 경로에서만 받는다. "옛 형식 `dist/` 는 멈춤, 다음 단계는 옮기기" 를 `tests/test_install.sh` 의 경우로 넣는다.

### M5. `dist/LINKS` 설계의 빈 곳: 여러 feature 가 함께 쓰는 링크, MANIFEST 와의 관계, swap 뒤 보존
- 위치: choice 8, 9, 10, 15, 19, step 1.6.
- 문제:
  1. 기록 형식은 `<feature>\t<link>\t<target>` 인데 `~/.claude/hooks`, `rules`, `settings.json`, `AGENTS.md` 는 한 feature 의 것이 아니다 (core 와 jflow 가 모두 `hooks/` 를 채운다). jflow 를 목록에서 빼고 `--prune` 하면 `hooks` 링크는 남아야 하고, 훅을 가진 feature 가 다 빠지면 없어져야 한다. 이 규칙이 없다.
  2. choice 8 은 `dist/LINKS` 를 MANIFEST 항목으로 둔다. `--link` 만 따로 돌리면 (choice 19 가 허용) `LINKS` 가 바뀌어 MANIFEST 와 어긋나고, choice 16 의 "그 밖의 차이는 멈춤" 에 걸린다.
  3. `--apply` 가 `distctl` 의 swap 으로 `dist/` 를 통째로 바꾸면 (choice 15) `LINKS` 를 새 빌드로 옮겨야 한다. 안 옮기면 같은 실행의 `--prune` 이 지울 기록이 없다.
  4. `LINKS` 에 여러 config 폴더의 링크가 섞일 때 `--prune`, `--check` 의 범위가 없다.
- done-when 3 과의 관계: 1.6 의 prune 경우가 스킬 하나를 빼는 쉬운 경우라면 통과하지만, "그 feature 의 링크만" 이 공유 링크에서 성립하는지는 보이지 않는다.
- 제안: 공유 링크는 소유자 `-` 로 기록하고 "dist 에 해당 항목이 없어졌을 때만 prune" 으로 정한다. `LINKS`, `FEATURES` 는 MANIFEST 밖에 두거나 `--link` 가 MANIFEST 를 다시 쓴다. swap 때 `LINKS` 를 옮긴다고 적는다. 테스트: core+jflow 설치 → jflow 제거 → `--apply --prune` → `hooks` 링크 유지, `jflow` 와 agent 링크 8개 제거, `settings.json` 에 jflow 훅 없음.

### M6. `--dist DIR` 가 저장소 밖이면 `dist/` 안의 고정 상대 링크가 끊긴다
- 위치: choice 8(`../../../skill/<name>`), choice 19(`--dist DIR`), step 1.7 의 시험 실행.
- 근거: step 1.7 은 실제 저장소에서 `--dist "$T/dist"` 로 돌린다. `$T/dist/.claude/skills/tdd -> ../../../skill/tdd` 는 `$T/skill/tdd` 를 가리키고 그 폴더는 없다. `--check` 가 링크 문자열만 비교하면 끊긴 링크로 exit 0 이 된다.
- 제안: 상대 경로를 `dist` 와 저장소의 실제 경로(`pwd -P`; macOS 의 `/var` → `/private/var`)에서 계산하거나, `--dist` 가 저장소 밖이면 절대 링크를 쓴다고 정한다. `--check` 는 모든 링크가 실제로 풀리는지도 본다. 테스트에 "저장소 밖 `--dist`" 경우를 넣는다.

### M7. 충돌 판정 규칙(choice 26)이 정상 흐름에서 거짓 충돌을 내고, 결정을 기록할 방법이 없다
- 위치: choice 24, 26, 27, step 1.9, 1.11.
- 문제:
  1. 이미 받은 항목이 C 에 남아 있는 경우. A 가 v2 를 C 에 둠 → B 가 받음(`BASES`=h2) → B 가 집에서 그 feature 를 고침(hB). C 는 A 의 outbox 라 B 가 비우지 않는다. 다음 `receive.sh` 실행: B≠C, B≠C 의 base, B≠`BASES` → "양쪽 변경" 으로 멈춘다. 실제로는 C 가 낡았을 뿐이다. 계획 전체가 멈추므로 다른 feature 도 못 받는다. 규칙에 "C 의 tree = `BASES` 항목 → 이미 받음, 할 일 없음" 이 빠졌다.
  2. 충돌에서 사용자가 결정한 뒤 그것을 스크립트에 알릴 명령이 없다 ("next-step line" 의 내용이 없다). B 쪽을 손으로 고쳐도 B≠C 이면 계속 충돌이다. 남는 방법은 C 에서 손으로 복사(해시, 비밀 검사를 건너뜀)하거나 `BASES` 를 손으로 고치는 것뿐이다.
  3. `BASES` 는 "가져온" 경우에만 쓴다. B tree = C tree(A 가 B 의 제안을 그대로 받음)일 때와 `offer.sh --clear`("A 가 받았다") 때는 갱신되지 않아, 다음 `offer.sh` 가 낡은 base 를 적는다.
  4. `outbox.list` 의 `base` 가 A 에게 무엇을 뜻하는지 정의가 없다. `delete` 줄의 판정 규칙도 없다.
  5. feature 폴더에는 `docs/` 가 들어간다. step 1.1 이 이 작업의 문서를 `harness/core/docs/restructure/` 에 넣으므로 core 는 처음부터 "B 에서 바뀐" feature 이고, A 가 core 를 바꿀 때마다 충돌이 된다.
- done-when 과의 관계: done-when 5 는 막지 않는다 (멈춤 자체는 보인다). A → B 방향이 첫 충돌 뒤 쓸 수 없게 되는 문제다.
- 제안: 규칙에 (1)을 더한다. `receive.sh --apply --take <feature>`(C 를 받는다)와 `--keep <feature>`(B 를 둔다; `BASES` 에 C 의 tree 를 "본 것"으로 기록)를 두거나, 손으로 하는 절차를 next-step 줄에 정확히 적는다. `base` 의 뜻("A 가 B 에서 마지막으로 가져온, 또는 B 가 마지막으로 받은 그 feature 의 tree hash")을 `upstream/README.md` 에 고정한다. (3)은 spec 의 "`--clear` 는 그 항목만 지운다" 와 닿으므로 질문 Q3 로 올린다. 1.9 에 "이미 받은 C 항목 + B 의 로컬 변경" 과 `delete` 경우를 더한다.

### M8. C 에서 오는 경로에 대한 안전 규칙이 없다
- 위치: choice 24, step 1.9. 기준: `scripts.md:22-24`.
- 문제: `outbox.list` 의 경로에 `..` 나 절대 경로가 있을 때, C 안의 항목이 심볼릭 링크일 때(choice 23 은 "링크는 대상 문자열로 센다" 이고, 옮겨 올 비밀 검사는 링크를 건너뛴다: `sync-from-vault.sh:246-247`), B 의 feature 폴더나 그 하위가 링크일 때, 나열된 파일을 B 의 `.gitignore` 가 무시할 때(받은 뒤 B tree ≠ C tree 가 계속된다), 파일 이름이 NFC/NFD 로 갈릴 때의 규칙이 없다.
- 실패 시나리오: C 에 `harness/core/hooks/x.py -> /어떤/경로` 링크가 있으면 비밀 검사 없이 B(공개)에 링크가 들어가고, 링크라서 곧바로 `~/.claude/hooks` 에서 보인다.
- 제안: 받기 전 검사에 추가한다: 경로는 `^(harness|skill)/<name>/` 아래의 일반 상대 경로만, 링크는 거부(또는 feature 안을 가리키는 상대 링크만), 쓸 위치의 부모가 링크면 거부, B 의 git 이 무시하는 경로면 거부, ASCII 가 아닌 이름은 거부. 각각 1.9 의 멈춤 경우로 넣는다.

### M9. `offer.sh` 에 비밀 검사가 없고, 다시 offer 할 때의 동작이 없다
- 위치: choice 21, 27, step 1.11, risk 9.
- 근거: choice 27 은 `srcfiles.py` 가 나열하는 파일을 복사한다. `tools/srcfiles.py:76-78` 은 추적되지 않았지만 무시되지 않는 파일도 포함한다. `upstream/` 은 커밋되어 공개 저장소로 나간다.
- 실패 시나리오: feature 폴더에 둔 추적 안 된 로컬 파일(시험용 설정, 메모)이 `upstream/` 에 복사되고, `git add upstream` 으로 함께 나간다. 또 이미 offer 한 feature 를 `--note` 없이 다시 offer 하면 손으로 쓴 note 가 `TODO` 로 덮이는지 알 수 없다.
- 제안: `offer.sh` 가 복사 전에 `secretscan.py` 를 돌리고, 추적 안 된 파일이 있으면 이름을 보여 주고 멈춘다. 다시 offer 하면 note 본문은 두고 `tree`, `source`, `date` 만 갱신한다고 정한다. 둘 다 1.11 의 경우로 넣는다. `scripts/test.sh` 에 `harness/ skill/ upstream/` 전체 비밀 검사를 넣는 것도 값이 싸다.

### M10. 실패할 수 없거나 동작을 보지 않는 검사들
- 위치와 근거:
  1. step 1.1, 1.5 의 "`./setup.sh --check` 출력이 이전과 같다". 지금 `dist/` 는 edited 상태이고, 그 상태에서 `setup.sh` 는 빌드 차이를 출력하지 않는다 (`setup.sh:125-137`: `build_diff` 는 `clean` 일 때만 찍는다). choice 15 의 머리말 변경은 `merge.py` 가 만드는 `AGENTS.md`, `CLAUDE.md`, MANIFEST 를 바꾸는데 (`merge.py:71, 108, 240`; `distctl.py:81`) 이 검사는 그것을 못 본다. "PR 1-2 동안 옛 스크립트가 같은 결과를 낸다" 는 주장의 유일한 증거가 이 검사다. → `python3 tools/merge.py --out "$T/before"` 와 `"$T/after"` 를 `distctl.py diff` 로 비교한다. 또는 `merge.py` 가 쓰는 머리말은 그대로 두고 새 설치용 상수를 따로 둔다.
  2. step 1.6 의 "`ls -lR` 이 전후 같다" (done-when 4 의 증거). `ls -lR` 은 분 단위 시각과 크기만 보여서 같은 분 안에 같은 크기로 다시 쓴 것, swap 으로 바뀐 것을 못 본다. → Python 으로 (경로, inode, `mtime_ns`, sha256 또는 링크 대상) 목록을 찍어 비교한다. 범위는 `dist`, `$H` 전체(`$H/.config/jero-to-n/replaced` 포함), 저장소 사본이다.
  3. step 1.6 의 "`--os` override". plan 어디에도 OS 에 따라 달라지는 설치 동작이 없어서 (대소문자 접기는 양쪽 공통) 이 경우가 볼 것이 없다. → `--os` 가 바꾸는 것을 적거나 "기록과 테스트 skip 용" 이라고 적는다.
  4. step 1.6 의 subset 경우는 링크만 본다. 생성된 `settings.json` 에 목록 밖 feature 의 조각이 없는지(예: jflow 를 빼면 jflow 훅 명령이 없음), `AGENTS.md` 도 같은지 보는 줄이 없다 (done-when 2 의 "only those").
  5. step 2.2 의 `grep ... | grep -v '<jr>/'` 는 줄 단위로 거른다. 한 줄에 바꾼 경로와 안 바꾼 경로가 같이 있으면 통과한다. → `sed 's#<jr>/[A-Za-z0-9_./-]*##g'` 로 지운 뒤 grep 한다.
  6. step 3.4 의 `scripts/install.sh --check` 는 `--link` 가 없다. choice 19 는 이때 링크를 보는지 정하지 않았다.

### M11. "편집 즉시 반영" 과 "생성되는 `settings.json`" 사이가 어긋나는 순간에 대한 대비가 없다
- 위치: choice 8, 12, 16, step 3.8. spec 의 결정(`dist/` 는 복사본을 두지 않는다)에서 나오는 결과이므로 설계 자체는 문제 삼지 않는다.
- 실패 시나리오: `git pull`, `git checkout`, `receive.sh --apply` 가 훅 파일을 지우거나 이름을 바꾸면 훅 파일은 그 순간 `~/.claude/hooks` 에서 사라지지만 `dist/.claude/settings.json` 은 `install.sh --apply` 전까지 옛 이름을 부른다. `python3 <없는 파일>` 은 exit 2 이고 PreToolUse 는 이를 차단으로 읽으므로 (plan 3.4 의 설명과 같다), 열려 있는 모든 세션에서 Edit/Write/Bash 가 막힌다. 세션 안에서는 Bash 도 막혀 고칠 수 없다. 지금은 소스와 `dist/` 가 떨어져 있어 `git pull` 만으로는 이런 일이 없다. 목록에서 뺀 feature 의 링크가 `--prune` 전까지 끊긴 채 남는 것도 같은 종류다.
- 제안: `receive.sh --apply` 의 마지막 줄과 README(3.8)의 "기계 갱신" 절차에 "곧바로 `scripts/install.sh --apply`" 를 넣고, `install.sh --check` 가 "`settings.json` 이 부르는 훅 파일이 실제로 있는가" 를 보게 한다. 받은 내용이 리뷰와 커밋 전에 훅으로 살아나는 점은 질문 Q4 로 올린다.

### M12. `scripts.md` 의 리뷰와 기록 규칙에 해당하는 step 이 없다
- 위치: 3절 전체. 기준: `scripts.md:45-49`("되돌리기 어려운 스크립트는 쓰지 않은 새 세션의 리뷰를 첫 실제 실행 전에 받는다", "무엇을 돌렸는지 기록한다"), `scripts.md:28`("Python 은 린터를 통과한다").
- 문제: `install.sh`(실제 설정을 바꾼다)와 `receive.sh`(작업 트리를 지우고 덮어쓴다)에 대해 diff 와 테스트 출력을 가진 새 세션 리뷰 step 이 3.4 전에 없다. 3.4 에서 돌린 명령, 대상, 결과, 로그 위치를 남기는 step 도 없다. 새 Python 모듈 9개에 대한 정적 검사가 없다 (이 기계에는 Python 린터가 없다).
- 제안: PR 1 끝과 step 3.3 앞에 리뷰 step 을 넣고, 3.4 의 출력을 `$B/switch.log` 로 남긴다. Python 은 최소한 `python3 -m py_compile` 을, 있으면 `pyflakes` 를 `scripts/test.sh` 에 넣는다.

### M13. spec 결정 가운데 step 이 없는 것
- 위치: 1절, step 2.5, 3.7. done-when 줄을 막지는 않는다.
- 문제:
  1. spec "Research material": feature 는 요약과 참고 링크를 `docs/research.md` 에 둔다. plan 은 `verification/` 을 git 이 무시하는 `research/jverify/` 로 옮기기만 하고 `harness/jverify/docs/research.md` 를 만드는 step 이 없다. 옮긴 뒤에는 그 자료가 있다는 사실이 git 어디에도 남지 않는다.
  2. spec 의 PR 2 는 "`mac-harness/` 와 kept files 가 없어진다" 인데 plan 은 둘을 PR 3 의 3.7 에서 지운다 (PR 2 에 지우는 step 이 없다). plan 쪽이 안전하다: PR 2 에서 `.relay-kept.sha256` 을 지우면 아직 쓰는 `sync-from-vault.sh` 가 kept file 둘을 덮어쓰고, `tests/test_build_link.sh:145-210` 은 `config.mac.json` 을 본다. 다만 spec 과 다르다는 것을 plan 이 적지 않았다 (질문 Q2).
- 제안: 2.5 에 `docs/research.md` 작성을 넣고, 2번은 7절에 편차로 적는다.

### M14. 기계에 따라 결과가 달라지는 두 곳: `feature.toml` 파서와 pytest
- 위치: choice 1, choice 22, risk 8, step 1.12.
- 문제: choice 1 은 `tomllib` 가 있으면 그것을, 없으면 엄격한 자체 파서를 쓴다. Python 3.11 이상인 Ubuntu 에서는 통과하는 `feature.toml`(작은따옴표 문자열, 여러 줄 배열, 주석)이 Python 3.9 인 Mac 에서는 멈춘다. risk 8 의 "Python 3.9 코드 경로 하나" 와도 맞지 않는다. 또 `tests/test_tools.py` 는 pytest 로만 돈다. 서버의 시스템 `python3` 에 pytest 가 없으면 `scripts/test.sh` 가 실패하거나, skip 으로 처리하면 done-when 7 의 Ubuntu 쪽이 비게 된다 (0절: 서버 버전은 확인하지 않음).
- 제안: 엄격한 파서 하나만 쓴다 (`tomllib` 는 테스트에서 교차 확인용으로만). `test_tools.py` 는 표준 라이브러리 `unittest` 로 쓰거나, pytest 가 없으면 실패로 하고 Ubuntu 준비 사항에 적는다.

## Low

- L1 (choice 18). `config.mac.json` 은 "`config.json` 에서 GPT 키만 뺀 것" 이 아니다. `slots.claude` 가 6 이다 (`mac-harness/claude/jflow/config.mac.json` 의 `"slots": {"plans": 5, "claude": 6}`; `jun-harness/claude/jflow/config.json` 은 10). README 의 생성 명령을 그대로 쓰면 이 Mac 의 값이 10 이 된다. 명령에 이 값을 넣거나 차이를 `harness/jflow/README.md` 에 적는다.
- L2 (choice 13, step 1.3). 평탄화 뒤 낡는 참조가 plan 이 든 두 곳 말고 더 있다: `making-slides/scripts/build_deck.py:7`, `scripts/make_sample_profile.py:7`, `slidekit/config.py:48`(`skills/building-decks/...`), `jun-skills/spec-interview/SKILL.md:161`(`jun-skills/THIRD_PARTY/mattpocock-LICENSE`). 또 `making-slides/tests/test_portable.py` 는 `BUNDLE.rglob` 으로 훑으므로 평탄화 뒤에는 하위 스킬 넷의 `SKILL.md` 를 더 이상 검사하지 않는다 (금지어, 절대 경로).
- L3 (choice 22, step 1.12). `tests/test_*.sh` glob 은 PR 1-2 동안 옛 `test_build_link.sh`, `test_setup.sh` 도 잡는다. 포함하는지 적는다. 두 테스트는 `rsync` 를 쓰고 (`test_build_link.sh:18`, `test_setup.sh:19, 201-202`) 이 Mac 의 `rsync` 는 `openrsync` 다. 통과 여부는 실행하지 않아 확인하지 못했다.
- L4 (step 3.4). `diff <(ls "$B/skills") <(ls ~/.claude/skills)` 의 출력은 한 줄이 아니라 두 줄이다 (`Na N+1` 줄과 `> jreview`).
- L5 (choice 29, choice 12). `harness/core/tests/run.sh` 의 비밀 표본을 파일에 그대로 쓰면 secret guard 훅이 그 파일 쓰기를 막고, 나중에 A 가 core 를 보낼 때 `receive.sh` 의 비밀 검사가 core 자신의 테스트에서 멈춘다. 표본은 실행 시 문자열을 이어 만든다고 적는다. choice 12 의 lint 문구("모든 command 는 `hooks/<file>` 만")는 core 의 `statusLine.command`(`statusline-command.sh`)에서 걸린다. 대상을 `hooks.*` 아래로 한정한다.
- L6 (0절). `jun-harness/jverify/` 의 파일은 지금 181개다 (plan: 171; 작업 중이라 변한다). `find jun-harness/jverify -name nonexistent` 는 결과가 없다. `nonexistent/` 는 최상위에만 있다.
- L7 (choice 4, 19, 28). 병합이 목록 순서를 따르므로 jflow 를 core 앞에 적으면 `PreToolUse` 순서가 지금과 달라진다. `requires` 가 순서를 정하지 않는다는 것을 예시 목록에 적는다. Ubuntu 가 아닌 Linux 에서는 동작상 이유 없이 "pass --os" 로 멈춘다. 옛 `--backup-existing` 이 없어져, 실제 `settings.json` 이 있는 새 기계에서는 멈춘다 (README.md:24-26 이 지금 다루는 경우). 멈춤의 next-step 줄이 옮기는 명령을 내도록 적는다.
- L8 (step 1.4, 1.9, 3.7, 1절). `tests/lib.sh` 의 저장소 사본에서 `nonexistent/`, `verification/`, `reports/`, `dist.replaced-*`, 추적 안 된 `jun-harness/jverify/` 를 뺀다 (필요한 폴더만 복사한다). `test_receive.sh` 는 사본에 `git init` 과 커밋이 필요하다. 서버에 git 사용자 설정이 없을 수 있으므로 `-c user.name=... -c user.email=...` 를 쓴다. done-when 7 의 Ubuntu 실행은 3.7 과 3.8 뒤의 최종 상태에서도 한 번 필요하다. 이 리뷰 파일(`plan-review.md`)이 매핑표에 없다.
- L9 (choice 24). `outbox.list` 가 중간까지만 동기화된 경우를 잡을 끝 표시가 없다. `distctl` MANIFEST 처럼 마지막에 digest 줄을 둔다.
- L10 (step 3.8). 옛 방식으로 B 를 설치한 다른 기계가 PR 3 를 pull 하면 `setup.sh` 가 사라진다. README 에 "옛 설치에서 넘어오기" 절(이 Mac 의 3.4 와 같은 순서)이 필요한지는 질문 Q6 에 달려 있다.

## 확인해서 맞았던 것

- `git rev-list --left-right --count origin/main...main` = `0 3`. 로컬 커밋 셋은 `e6cb533`, `f895b75`, `6f1b77e` 이고 push 는 fast-forward 다.
- `~/.claude` 의 링크는 0절이 적은 그대로다 (`AGENTS.md`, `CLAUDE.md`, `settings.json`, `hooks`, `rules`, `jflow`, `statusline-command.sh`, `statusline.conf`, `ccusage-cache.sh`, agent 8개, 스킬 10개. 모두 `/Users/jun/Documents/jero-to-n/dist/.claude/<entry>` 절대 경로). jreview 는 설치되어 있지 않다. `~/.config/jflow/` 와 `~/.config/jero-to-n/` 은 없다. `~/.codex` 에는 `dist` 로 가는 링크가 없다. 따라서 새 설치가 계획할 대상과 지금 링크가 같아 adopt 가 성립한다.
- `settings.json` 의 줄 번호: choice 3 의 193-212, 213-222, 224-267, 269-271, 1-190, `model` 179 가 모두 맞다. `dist/.claude/settings.json:156`(`"fable"`), `:256`(`agentPushNotifEnabled`)도 맞다. 소스와의 차이는 이 둘뿐이다.
- 그 밖의 인용: `tools/merge.py:86-104`, `tools/distctl.py:32-33`, `link.sh:80-140`, `link.sh:143`, `setup.sh:25-27`, `setup.sh:206`, `sync-from-vault.sh:224-257`, `jflow_hooklib.py:44-46`, `jflow_guard.py:54`, `tests/test_build_link.sh:23-29`, `README.md:91-123`, `scripts.md:24, 51-54`, `render_figure.py:55`, `text_figure.py:23-26`, `building-decks/SKILL.md:8, 17`, `profile-format.md:46`, `test_skill_meta.py:9`. 모두 맞다.
- choice 14 가 든 `SKILL.md` 줄(16, 25, 36, 48, 63, 67, 79, 80, 93, 105, 108, 126, 133, 136, 152, 155, 204)과 `bin/` 줄(200)은 grep 결과와 같다. `test_check_findings.py:10-11` 은 `../bin/check_findings.py` 를 쓰므로 `skill/jreview/` 안에서 그대로 맞다.
- `outlining-talks/SKILL.md` 에는 bundle 경로가 없다. making-slides 의 스크립트는 `Path(__file__).resolve().parent.parent` 로 `slidekit` 을 찾으므로 스킬 폴더 통째 링크에서 동작한다. `jflow/bin/*` 와 `jflowledger.py:1664` 의 상대 경로도 `files/jflow/` 안에서 닫혀 있어 맞다 (H1 은 훅 쪽만이다). `statusline-command.sh:374-384` 는 `$0` 의 폴더에서 `ccusage-cache.sh` 를 찾으므로 둘 다 `files/` 의 최상위 항목이면 맞다.
- 새 최상위 폴더 `harness/`, `skill/` 은 옛 빌드에 걸리지 않는다. `tools/layers.py` 의 overlay 패턴은 `^([a-z0-9]+)-(harness|skills)$` 이고 `merge.py` 는 `jun-harness`, `mac-harness`, `skills.list` 만 읽는다. 옛 테스트에는 머리말 문구(`update.sh`)에 기대는 줄이 없다.
- `distctl.scan()` 은 링크를 따라가지 않고 `l:<target>` 으로 적으므로 (`distctl.py:44-45, 58-67`) 링크만 든 새 `dist/` 에 MANIFEST 를 그대로 쓸 수 있다.
- 추적 파일 가운데 심볼릭 링크는 없고, 실행 비트와 `#!` 가 어긋나는 파일도 없다 (`jun-harness`, `jun-skills`, `mac-harness`). 그래서 choice 24 의 "`#!` 로 시작하면 실행 가능으로" 규칙이 지금 내용에서는 git 의 모드와 맞는다. feature 가 될 폴더에 ASCII 가 아닌 파일 이름은 없다 (18개 모두 `reports/` 아래). 대소문자만 다른 경로도 없다.
- 링크를 두 번 거치는 스킬은 이미 쓰이고 있다. `~/.claude/skills/building-decks → dist/.claude/skills/building-decks → making-slides/skills/building-decks` 이고 (다른 하위 스킬 셋도 같다) 이 세션의 스킬 목록에 넷이 모두 나온다. spec 의 열린 질문은 이 Mac 의 사용자 수준 스킬에 대해서는 이미 "된다" 쪽 증거가 있다. step 1.8 은 Ubuntu 와 agent, rule, `CLAUDE.md` import(H2) 쪽으로 넓히는 편이 값이 있다.
- 3.2 의 기대("새 링크는 `skills/jreview` 와 `jreview` 둘")는 옛 `dist/.claude` 의 최상위 항목과 새 배치를 맞춰 보면 맞다.

## 확인하지 못한 것

- 테스트와 스크립트는 실행 금지라 돌리지 않았다. 옛 테스트가 이 Mac(`openrsync`)에서 통과하는지, `shellcheck` 결과가 0건인지 모른다.
- Claude Code 의 실제 동작: `CLAUDE.md` import 를 실제 경로 기준으로 푸는지(H2 는 이 세션의 지침 목록에서 추론했다), 링크를 두 번 거친 agent 와 rule 을 읽는지, `settings.json` 을 링크 너머로 쓸 때의 방식(지금까지는 링크가 유지되었다는 것만 확인했다).
- Ubuntu 쪽 전부: Python 과 bash 버전, pytest 와 shellcheck 유무, 서버에 B 가 설치되어 있는지.
- 실제 C(`1_jero_to_n`)의 내용과 A 쪽 스크립트. `JERO_RELAY` 는 이 셸에 설정되어 있지 않다.
- 12월 5일 19:40 에 `dist/.claude/statusline-command.sh` 와 `ccusage-cache.sh` 를 다시 쓴 것이 무엇인지.
- `worktree.bgIsolation` 이 jflow 용인지 (plan 도 확인하지 않았다고 적었다).
- step 2.3 의 스크립트 넷이 `--help` 에 답하는지.

## 사용자에게 묻는 것

- Q1 (H2, choice 6). spec 은 `dist/.claude/` 의 생성 파일을 `settings.json` 과 `AGENTS.md` 둘로 적었다. `CLAUDE.md` 를 `AGENTS.md` 로 가는 `dist` 안 상대 링크로 둘지, 세 번째 생성 파일로 둘지, 지금 plan 대로 `harness/core/files/` 에 두고 내용을 `@~/.claude/AGENTS.md` 로 바꿀지(`CLAUDE_CONFIG_DIR` 를 무시하게 된다).
- Q2 (M13). spec 은 `mac-harness/` 와 kept files 가 PR 2 에서 없어진다고 했고 plan 은 PR 3 에서 지운다. 옛 스크립트가 PR 3 까지 돌아야 하므로 plan 쪽이 안전해 보인다. 이 편차를 받아들이는지.
- Q3 (M7). `offer.sh --clear <feature>`("A 가 받았다")가 `upstream/BASES` 의 그 줄을 offer 한 tree 로 갱신해도 되는지. spec 문구는 "그 항목만 지우고 다른 것은 건드리지 않는다" 이다. 충돌에서 결정을 기록하는 명령(`--take`, `--keep`)을 `receive.sh` 에 둘지도 같이 정해야 한다.
- Q4 (M11). 지금은 sync → `git diff` 검토 → 커밋 → `setup.sh --apply` 순서라 받은 내용이 검토 뒤에 살아난다. 새 배치에서는 `receive.sh --apply` 순간 훅, agent, 스킬이 살아난다 (`settings.json` 만 다음 `--apply` 에). spec 의 "편집 즉시 반영" 이 C 에서 받은 내용에도 그대로 적용되는 것이 의도인지, 아니면 받기는 별도 worktree 나 브랜치에서 하도록 README 에 적을지.
- Q5 (M3). `dist/` 의 `statusline-command.sh` 와 `ccusage-cache.sh` 를 12월 5일에 바꾼 것이 의도한 변경인지. 그렇다면 `harness/core/files/` 에 어느 버전을 둘지.
- Q6 (L10). B 를 옛 방식(`setup.sh`)으로 설치한 다른 기계가 있는지. 있다면 그 기계의 전환 순서를 README 에 넣어야 한다.
- Q7 (M7). 이 작업의 문서를 `harness/core/docs/restructure/` 에 두면 core 가 A 와 영구히 달라져 A 의 core 변경이 매번 충돌이 된다. 문서를 A 도 받는 것으로 볼지(첫 offer 에 포함), 다른 feature 폴더(예: 문서만 든 `harness/restructure/`)에 둘지.
- plan 7절의 네 항목(scalar 충돌을 멈춤으로 둘지, jverify 도구 폴더의 자리, `model` 과 `agentPushNotifEnabled`, PR 1 전 push)은 그대로 유효하다. 이 리뷰에서 반대 근거는 찾지 못했다.
