verdict: pass
open_high: 0
target: docs/restructure/plan.md (revision 2)

# plan.md 리뷰 2 (revision 2)

리뷰 일자: 2026-12-06 · 대상 커밋: `main` `6f1b77e` · 리뷰어는 plan 과 첫 리뷰를 쓰지 않은 새
세션이다. plan 의 9절(대응표)은 근거로 쓰지 않았고, 바뀐 본문과 저장소를 직접 읽었다.
실행한 것은 읽기 전용 명령뿐이다: `ls`, `readlink`, `grep`, `sed -n`, `diff`, `cmp`, `shasum`,
`git status/log/rev-list`, `python3 tools/distctl.py verify dist`, `python3 -m json.tool`,
`pgrep -lf claude`, `zsh -ic setopt`, `shellcheck`(정적 검사). `setup.sh`, `link.sh`,
`sync-from-vault.sh`, 테스트 스크립트, `claude` 는 실행하지 않았다.

요약: High 0, Medium 11, Low 12. 첫 리뷰의 33개 항목(H 2, M 14, L 10, Q 7) 가운데 28개는
완전히 해결되었다. 나머지 5개(H2, M2, M7, M10, Q3)는 설계는 고쳐졌지만 검사나 세부 규칙에
새 빈 곳이 있다. High 가 없으므로 판정은 pass 이다. 다만 아래 Medium 은 해당 step 을
시작하기 전에 plan 본문에서 고쳐야 한다: N-M1 은 step 1.0 전, N-M10 은 step 1.5 전, N-M6,
N-M7, N-M8, N-M9 는 step 1.8 전, N-M11 은 step 2.5 전, N-M2, N-M3, N-M4, N-M5 는 step 3.5 전.

## 첫 리뷰 항목별 상태

| Id | 상태 | 근거와 남은 것 |
|---|---|---|
| H1 | 해결 | choice 12 의 fallback(`HERE/../jflow` 가 폴더가 아니면 `HERE/../files/jflow`)은 A 의 옛 배치와 B 의 새 배치 모두에서 맞다. choice 29 의 `import jflow_hooklib` 검사는 게이트를 거치지 않고 `LIB`, `JFLOW_BIN`, `MD_FORMAT`, `H.lib()` 를 직접 보므로 옛 파일에서는 실패한다(`isdir(harness/jflow/jflow/lib)` 가 거짓). 작은 주의는 N-L10. |
| H2 | 해결, 검사에 새 문제 | `dist/.claude/CLAUDE.md -> AGENTS.md` 는 import 가 필요 없어 H2 의 원인이 없어진다. probe(1.0)와 전환 뒤 검사(3.9)의 빈 곳은 N-M1, N-M2. |
| M1 | 해결 | step 2.2 가 `make_scratch.sh` 의 설정 원본을 `$JREVIEW_SETTINGS`, 기본 `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/jreview/settings.yaml` 로 바꾸고, 3.9 가 `--settings` 를 넘긴다. |
| M2 | 해결, 새 문제 | 순서(옆에 빌드, 확인, 교체, 링크)와 undo 는 `$B` 가 설정된 셸에서는 네 지점 모두에서 맞다(아래 "확인해서 맞았던 것"). 새 문제: N-M3, N-M4, N-M5, N-L1, N-L2. |
| M3 | 해결 | 0절이 세 파일로 고쳐졌고 3.2 가 `changed:` 전부를 다룬다. `distctl.py verify dist` 는 지금도 같은 세 파일을 낸다. |
| M4 | 해결 | choice 15: 새 설치는 `dist/FEATURES` 표시가 있는 `dist/` 만 자기 것으로 본다. 옛 형식은 1.6 의 멈춤 경우다. |
| M5 | 해결 | choice 9: 공유 링크 소유자 `-`, 계획된 항목 기준 prune, DIR 범위, `LINKS`/`FEATURES` 는 MANIFEST 밖, swap 때 옮김. 1.6 에 jflow 제거 경우가 있다. 남은 작은 것은 N-L4. |
| M6 | 해결 | choice 8: 실제 경로 사이의 `relpath`, `--check` 가 링크를 풀어 본다, 저장소 밖 `--dist` 경우가 1.6 에 있다. |
| M7 | 부분 해결, 새 문제 | "이미 받음" 규칙, `--take`/`--keep`, base 의 뜻, `delete` 규칙, 문서의 `harness/restructure/` 이동은 들어갔다. 새 문제: N-M6(`--clear` 가 BASES 를 되돌림), N-M7(B 쪽 삭제, delete 충돌의 `--keep`), N-M8(`--take` 범위, BASES 와 미커밋 검사). |
| M8 | 해결 | choice 24 에 경로, 링크, 부모 링크, git 무시 경로, 비 ASCII 이름 멈춤이 있고 각각 1.8 의 경우다. |
| M9 | 해결 | choice 21: 복사 전 비밀 검사, 추적 안 된 파일 멈춤, 다시 offer 할 때 본문 유지. 남은 작은 것은 N-L8. |
| M10 | 부분 해결 | 2~6번은 해결. 1번: 1.5 의 `distctl.py diff` 는 `MANIFEST` 를 비교하지 않는다(N-M10). |
| M11 | 해결 | 첫 리뷰의 권고대로다: receive 의 마지막 줄, README 순서, `--check --link` 가 없는 훅 파일을 보고한다. 설계에서 오는 위험 자체는 risk 3 에 남아 있다. |
| M12 | 해결 | 리뷰 step 1.13, 2.6, 3.1, `$B/switch.log`, `py_compile`. 이 Mac 에는 `pyflakes` 가 없어 지금은 `py_compile` 만 돈다. |
| M13 | 해결 | 2.5 가 `docs/research.md` 를 쓰고, PR 3 삭제는 8절에 편차로 적혔다. |
| M14 | 해결 | 엄격한 파서 하나, `test_tools.py` 는 unittest, pytest 필요는 1.12 에 적혔다. |
| L1 | 해결 | choice 18 이 `slots.claude` 를 기계 값으로 둔다. |
| L2 | 해결 | choice 13, step 2.3. |
| L3 | 해결 | choice 22 가 테스트를 이름으로 든다. `shellcheck` glob 은 옛 테스트도 잡지만 지금 0건이다(실행해 확인). |
| L4 | 해결 | `comm -13` → `jreview`. |
| L5 | 해결 | choice 29, choice 12. `test_receive.sh`, `test_offer.sh` 의 비밀 표본도 같은 방식이어야 한다(N-L9). |
| L6 | 해결 | 지금 캐시를 뺀 파일은 195개다. |
| L7 | 해결 | choice 4, 19. |
| L8 | 해결 | 3절, 3.12, 매핑표. 이 리뷰 파일은 매핑표에 없다(N-L12). |
| L9 | 해결 | choice 24 의 digest 줄. |
| L10 | 해결 | 3.11 의 "Moving from an old install". |
| Q1 | 반영 | `dist/` 안 상대 링크, 8절에 편차로 적힘. |
| Q2 | 반영 | PR 3 에서 삭제, 8절에 적힘. |
| Q3 | 반영, 새 문제 | `--clear` 가 BASES 를 갱신한다. 그 규칙이 N-M6 의 거짓 충돌을 만든다. |
| Q4 | 반영 | README 의 worktree 선택지와 receive 의 마지막 줄. |
| Q5 | 반영 | 3.2 가 파일마다 묻는다. 원인은 여전히 모른다. |
| Q6 | 반영 | README 절은 답과 무관하게 쓴다. |
| Q7 | 반영 | `harness/restructure/`(설치 없음). |

## 새 발견: Medium

### N-M1. probe(1.0)가 거짓으로 통과할 수 있고, 실제로 기대는 모양(사용자 수준)을 보지 않는다
- 위치: step 1.0, choice 6, risk 1.
- 문제 1 (실패할 수 없는 경로): `claude -p "Print every TOKEN- word your instructions contain"` 는 도구를 막지 않는다. 지침이 로드되지 않았을 때 모델이 `Read`/`Grep` 으로 `P/CLAUDE.md`, `P/.claude/rules/probe.md`, agent 파일을 직접 읽어 토큰을 답하면 네 토큰이 모두 나온다. 이 경우 "읽혔다"와 "파일을 찾아 읽었다"를 구별하지 못한다.
- 문제 2 (모양이 다르다): probe 는 프로젝트 폴더 `P` 만 본다. 전환이 기대는 것은 사용자 수준이다. 특히 rule 은 모양이 다르다. 실제는 `~/.claude/rules`(폴더 링크) → `dist/.claude/rules/`(실제 폴더) → `scripts.md`(파일 링크) → `harness/core/rules/scripts.md` 이고, probe 는 실제 폴더 `P/.claude/rules/` 안의 파일 링크 두 단계다. 폴더 링크 아래의 파일 링크는 probe 에 없다.
- 근거: `readlink ~/.claude/rules` → `/Users/jun/Documents/jero-to-n/dist/.claude/rules`; plan choice 8, 10 (`hooks`, `rules` 는 최상위 항목 링크 하나, `dist` 안은 항목별 링크). 이 세션에서 rule 은 `dist/.claude/rules/scripts.md` 경로로 로드되었다(지금 모양: 폴더 링크 + 실제 파일).
- 문제 3: Ubuntu probe 는 PR 1 의 끝(1.12)에 돈다. 그때 실패하면 무엇을 하는지 없다.
- 실패 시나리오: 사용자 수준 rule 이 "폴더 링크 아래 파일 링크"에서 읽히지 않는데 probe 는 통과한다. 전환 뒤 `scripts.md` 규칙이 말없이 빠지고, 3.9 에는 rule 을 보는 검사가 없다(N-M2).
- done-when: 직접 막는 줄은 없다. H2 와 spec 의 열린 질문을 닫는 유일한 검사다.
- 제안: (a) 토큰 질문은 도구를 끄고 돌린다(예: `--disallowedTools "Read Grep Glob Bash"`; 스킬과 agent 질문은 그 도구만 허용). (b) probe 의 rule 을 실제 모양으로 만든다: `P/.claude/rules -> $T/rules`, `$T/rules/probe.md -> $T/src/probe.md`. agent 도 `P/.claude/agents/`(실제 폴더) 안의 두 단계 링크로 둔다(지금 설계와 같다). (c) 사용자 수준은 실제 홈을 건드리지 않고 볼 수 있으면 본다(`CLAUDE_CONFIG_DIR=$T/cfg` 에 같은 링크를 만들고 `claude -p`; 인증이 따라오는지는 확인하지 못했다). 안 되면 "사용자 수준은 3.5 뒤 3.9 에서 처음 확인된다"고 적고 3.9 에 rule, agent 검사를 넣는다. (d) Ubuntu probe 실패 시의 규칙을 한 줄 적는다.

### N-M2. 전환 뒤 검사(3.9)의 전역 지침 검사가 실패하지 못할 수 있고, rule 과 agent 검사가 없다
- 위치: step 3.9 첫 항목, 5절 8번.
- 근거: 이 리뷰 세션의 지침 목록에는 같은 본문이 세 번 실려 있다: `~/.claude/CLAUDE.md`(`@AGENTS.md`), import 된 `/Users/jun/Documents/jero-to-n/dist/.claude/AGENTS.md`, 그리고 따로 `/Users/jun/.claude/AGENTS.md`("project instructions" 표시). 즉 `AGENTS.md` 본문이 `CLAUDE.md` 와 무관한 경로로도 들어온다. 새 설계에서도 `~/.claude/AGENTS.md` 링크는 남는다(choice 6).
- 실패 시나리오: `CLAUDE.md` 링크가 읽히지 않아도 `claude -p "Quote the first bullet of your global instructions"` 는 `Reply to the user in Korean` 을 답한다. 일반 `claude -p` 세션에서도 세 번째 경로가 있는지는 확인하지 못했다(`claude` 실행 금지).
- 또 하나: 3.9 는 지침, 스킬, 훅, jreview, making-slides 만 본다. 사용자 수준 rule(`scripts.md`)과 agent 8개(`jflow-*`)가 링크 두 단계 뒤에서 읽히는지 보는 줄이 없다.
- done-when 8 과의 관계: 8번이 이름으로 든 것(`/jreview`, jflow 훅, 스킬)은 막지 않는다. "기계가 계속 동작한다"의 나머지가 보이지 않는다.
- 제안: 지침 검사를 "지침이 실린 파일 경로를 나열하라"로 바꾸고 `.claude/CLAUDE.md` 가 본문과 함께(`@AGENTS.md` 한 줄이 아니라) 나오는지 본다. `claude -p "List your agent types"` 에 `jflow-chief` 가 있는지, `.sh` 파일을 하나 읽게 한 뒤 `scripts.md` 규칙의 한 줄을 인용하게 하는 검사를 더한다.

### N-M3. undo(3.8)와 3.9 의 스킬 검사가 `$B` 에 기대는데, `$B` 가 비면 undo 는 복구 없이 링크만 지우고 검사는 빈 채로 통과한다
- 위치: step 3.8, step 3.9 둘째 항목, risk 10.
- 근거: `$B` 는 3.7 의 1번 줄에서 그 셸에만 export 된다. 3.8 은 PR 설명에 실리고 risk 10 은 "3.10 뒤에도 `$B/dist-old` 로 undo" 라고 한다. 3.9 는 "새 세션에서" 돈다.
- 실패 시나리오 1: 다른 터미널(또는 며칠 뒤)에서 3.8 을 붙여 넣는다. `[ -d "/dist-old" ]` 는 거짓이라 `dist` 복구를 건너뛰고, `mv dist.next "/dist-next-unused"` 와 `mv ... "/"` 는 권한 오류가 나고, 가운데의 `rm ~/.claude/skills/jreview ~/.claude/jreview` 만 실행된다. 결과는 새 `dist` 가 그대로이고 jreview 링크만 없는 상태다. 교체 도중(`dist` 없음)에 터미널을 닫았다면 기계는 깨진 채로 남는다.
- 실패 시나리오 2: `$B` 가 빈 셸에서 3.9 의 `for s in $(ls "$B/skills" | grep -v '^synced$'); do ...` 는 `ls /skills` 가 실패해 반복이 0번이고 출력이 없다. "출력 없음"이 통과 조건이므로 검사가 통과한다.
- done-when: 8번의 "전에 설치된 모든 스킬" 증거가 비게 된다.
- 제안: 3.8 과 3.9 의 첫 줄에 `: "${B:?set B to ~/claude-switch-backup-<time>}"` 를 넣는다. 3.8 은 `B` 를 찾는 줄(`ls -d ~/claude-switch-backup-*`)을 함께 적는다. 3.9 의 반복은 `"$B/links-before.txt"` 가 있는지 먼저 본다.

### N-M4. "undo 뒤 `./setup.sh --check` → exit 0" 은 실제 기계에서 성립하지 않는다
- 위치: step 3.8 마지막 문단.
- 근거: `setup.sh:77-81` 은 `distctl.py verify` 가 실패하면 `dist_state=edited`, `setup.sh:127-130` 은 그때 `pending=1`, `setup.sh:145-152` 는 `--check` 에서 pending 이면 exit 1 이다. 지금 `dist/` 는 세 파일이 바뀐 상태다(`python3 tools/distctl.py verify dist` → `changed:` 3줄, rc=1). undo 는 바로 그 `dist/` 를 되돌려 놓으므로 `./setup.sh --check` 는 exit 1 이고 `To do it: ./setup.sh --apply --reset-dist` 를 권한다.
- 실패 시나리오: undo 가 제대로 끝났는데 검사는 실패로 보인다. 사용자가 안내를 따라 `--reset-dist` 를 돌리면 손으로 바뀐 세 파일이 든 `dist/` 가 `dist.replaced-<time>/` 로 치워지고 `fable`, 상태 줄 변경이 빠진 빌드가 깔린다. 3.5 의 리허설은 방금 빌드한 깨끗한 `dist` 로 하므로 이 차이를 보지 못한다.
- 제안: undo 뒤 검사를 `bash link.sh --check --claude ~/.claude` → exit 0 (3.5 가 쓰는 것과 같다)과 `python3 tools/distctl.py verify dist` 의 출력이 전환 전과 같음(같은 `changed:` 세 줄)으로 바꾼다. 전환 전 출력은 3.7 의 5번 줄에서 `$B/verify-before.txt` 로 남긴다.

### N-M5. 리허설(3.5)이 도는 지점과 undo(3.8)가 든 지점이 다르다
- 위치: step 3.5, step 3.8.
- 근거: 3.5 는 "3.7 의 4번, 5번, 6번 줄 뒤"에서 undo 한다. 3.8 은 "6번 줄 전, 두 `mv` 사이, 8번 줄 뒤"에서 동작한다고 한다. 4번과 5번 줄 뒤는 같은 상태다(5번 줄은 `$B` 안에만 쓴다).
- 문제: 리허설되지 않는 지점이 둘이다. (1) 8번 줄 뒤: 실제로 undo 가 가장 필요할 경우(3.9 실패)이고, jreview 링크 두 개를 지우는 줄과 `dist-new` 로 옮기는 줄이 여기서만 실행된다. (2) 두 `mv` 사이(`dist` 없음).
- 그 밖에 리허설이 쓰인 대로 돌지 않는 곳: 2번 줄(`script -q`, 대화형 셸을 연다)과 4번 줄(`pgrep`, 리허설 중에는 실제 Claude 프로세스가 항상 나온다)은 임시 홈에서 뜻이 없다. undo 가 `features.list` 를 `$B` 로 옮기고 `$B/dist-new` 를 남기므로 지점마다 새 `B` 와 목록 복원이 필요한데 적혀 있지 않다.
- 제안: 리허설 지점을 "5번 줄 뒤, 6번 줄의 첫 `mv` 뒤(둘째 `mv` 를 하지 않고), 6번 줄 뒤, 8번 줄 뒤" 넷으로 하고 3.8 의 문장과 맞춘다. 지점마다 새 `B`, 목록 복원, `setup.sh --apply` 부터 다시 한다고 적는다. 2번과 4번 줄은 리허설에서 뺀다고 적는다.

### N-M6. `offer.sh --clear` 가 더 새 BASES 줄을 옛 값으로 되돌려 거짓 충돌을 만든다
- 위치: choice 21("sets the feature's BASES line to the offered tree"), choice 26.
- 따라가기: B 가 feature f 를 offer 한다(note 의 `tree` = hB1). A 가 그것을 가져가 더 고친 뒤 C 에 둔다(tree hA, base hB1). B 가 receive 한다: B tree = C 의 base → 가져옴, `BASES[f]` = hA. 그 뒤 "A 가 받았다"고 `offer.sh --clear f` 를 돌린다: `BASES[f]` 가 hB1 로 되돌아간다. B 가 집에서 f 를 고친다(hB3). C 에는 hA 가 그대로 있다. 다음 receive: C tree(hA) ≠ B tree, C tree ≠ `BASES`(hB1), B tree ≠ C 의 base(hB1) → "양쪽 변경" 으로 멈춘다. 실제로는 C 가 이미 받은 것이고 B 만 고쳤다(첫 리뷰 M7 1번과 같은 거짓 충돌).
- `--take` 로 충돌을 푼 뒤 `--clear` 를 해도 같다.
- done-when: 6번을 막지 않는다(`--clear` 자체는 보인다). A → B 방향이 불필요하게 멈춘다.
- 제안: `--clear` 는 `BASES[f]` 가 note 의 `base` 와 같을 때(offer 뒤 받은 것이 없을 때)만 offer 한 tree 로 바꾸고, 다르면 그대로 둔다. 1.10 에 "offer → receive 가 BASES 를 바꿈 → `--clear` → BASES 그대로" 경우를 넣고, 1.8 에 위 순서 전체(거짓 충돌 없음)를 넣는다.

### N-M7. 삭제가 낀 경우의 규칙이 비어 있다: B 가 지운 feature 가 되살아나고, delete 충돌의 `--keep` 은 기록할 수 없다
- 위치: choice 26, choice 20, step 1.8.
- 문제 1 (놓치는 충돌): 규칙 순서가 "B 에 폴더 없음 → add" 로 시작한다. B 가 일부러 지운 feature(`BASES` 에 줄이 있음)가 C 에 남아 있으면 receive 때마다 다시 추가된다. A 가 그 feature 를 고쳤고 B 는 지운 경우(양쪽 변경)도 충돌 없이 add 가 된다.
- 문제 2 (끝나지 않는 충돌): `delete` 줄에서 B tree 가 base 와 다르면 충돌이다. 사용자가 `--keep` 을 고르면 choice 20 은 "C 의 tree 를 BASES 에 본 것으로 기록" 하는데 delete 줄에는 tree 가 없다. 기록할 것이 없으니 C 가 그 delete 줄을 들고 있는 동안 receive 는 매번 같은 충돌로 멈추고, 계획 전체가 멈추므로 다른 feature 도 받지 못한다.
- 문제 3: delete 를 받은 뒤 `BASES` 의 그 줄을 지우는지 두는지 없다.
- 제안: `BASES` 에 `deleted` 값을 둔다. 규칙을 다음으로 고친다. feature 줄: B 에 폴더가 없고 `BASES` 에 줄이 없음 → add; 폴더가 없고 `BASES` = C tree → 할 일 없음(B 가 지웠고 C 는 낡았다); 폴더가 없고 `BASES` ≠ C tree → 충돌. delete 줄: `BASES` = `deleted` → 할 일 없음; `--keep` 은 `BASES[f] = deleted` 가 아니라 "delete 를 봤다"는 표시를 남긴다(예: `seen-delete <base>`). 각 경우를 1.8 에 넣는다. B 쪽 삭제를 A 에 알리는 방법은 사용자에게 묻는다(질문 2).

### N-M8. `--take`/`--keep` 의 범위와 `BASES` 의 미커밋 검사가 정해지지 않아, 충돌이 둘 이상이면 풀 수 없을 수 있다
- 위치: choice 20("all checks except the conflict still apply"), choice 26, spec "Failure handling"(전체 계획이 될 때만 쓴다).
- 문제 1: C 에 충돌 feature 가 X, Y 둘이면 `receive.sh --apply --take X` 가 C 전체를 다시 계획하는지, X 만 다루는지 없다. 전체를 계획하면 Y 의 충돌로 멈추고 `--take Y` 는 X 의 충돌로 멈춘다. 명령 형식은 feature 하나만 받는다.
- 문제 2: receive 는 `upstream/BASES` 를 쓰고 아무것도 커밋하지 않는다. `--take X` 뒤 `--keep Y`, 그 뒤 일반 `--apply` 를 이어서 돌리면 둘째 실행부터 `BASES` 가 미커밋 상태다. `BASES` 가 "쓸 경로의 미커밋 변경" 검사에 들어가면 매 실행 사이에 커밋해야 하고, 빠지면 그렇다고 적혀 있어야 한다.
- 제안: `--take <f>`/`--keep <f>` 는 그 feature 한 줄만 다루고(나머지 줄은 읽어서 검증만 한다) `BASES` 는 미커밋 검사에서 뺀다고 적는다. 1.8 에 "충돌 둘 → `--take X` → `--keep Y` → `--apply`" 경우를 넣는다.

### N-M9. receive 가 지우거나 덮어쓸 때 추적되지 않은 파일과 git 이 무시하는 파일을 어떻게 다루는지 없다
- 위치: choice 24, 26, step 1.8 의 "uncommitted change in a written path".
- 근거: 옛 스크립트는 둘 다 정해 두었다. `sync-from-vault.sh:342` 는 미러 폴더 전체에 `git status --porcelain` 을 써서 추적 안 된 파일도 멈춤으로 보고, `sync-from-vault.sh:30-31` 은 git 이 무시하는 파일(`.venv`, 캐시)은 "소스가 아니고 git 이 되살릴 수 없으므로" 그대로 둔다. 새 배치에서는 스킬과 훅이 작업 트리에서 직접 돌므로 feature 폴더 안에 무시되는 파일이 더 생긴다(지금도 `jun-skills/making-slides/slidekit/__pycache__/` 가 있다).
- 실패 시나리오: `delete` 줄이나 `--take` 를 "폴더를 C 와 같게 만든다"로 구현하면 feature 폴더 안의 추적 안 된 메모나 무시되는 로컬 파일이 함께 지워지고 git 으로 되돌릴 수 없다. "쓸 경로"를 C 의 목록에 있는 파일로만 읽으면 미커밋 검사가 이것을 잡지 못한다.
- done-when: 5번을 막지 않는다. 구현에 따라 데이터가 없어질 수 있는 빈 곳이다.
- 제안: 미커밋 검사는 쓰거나 지울 feature 마다 `git status --porcelain -- <kind>/<name>` (추적 안 된 파일 포함)이 비어야 한다고 적는다. 지우는 것은 git 이 추적하는 파일만이고 무시되는 파일은 둔다고 적는다(delete 뒤 폴더가 남으면 그렇다고 출력한다). 1.8 에 "feature 폴더에 추적 안 된 파일 → 멈춤", "무시되는 파일은 delete 뒤에도 남음" 을 넣는다.

### N-M10. step 1.5 의 "옛 빌드가 바이트 단위로 같다" 검사는 `MANIFEST` 를 보지 않고, 옛 경로의 회귀 테스트는 돌지 않는다
- 위치: step 1.5, choice 15, choice 22.
- 근거: `tools/distctl.py:65-66` (`scan` 은 `MANIFEST` 를 건너뛴다), `:134-140` (`diff` 는 `scan` 결과만 비교한다). 첫 리뷰 M10 1번이 든 위험은 머리말이 `AGENTS.md`, `CLAUDE.md`, **MANIFEST**(`distctl.py:81`)에 쓰인다는 것이었다. `python3 tools/distctl.py diff "$T/before" "$T/after"` 는 MANIFEST 의 머리말이나 digest 가 바뀌어도 출력이 없다. 게다가 비교 도구가 바로 그 PR 에서 고치는 파일이다.
- 또 하나: choice 15 는 `scan`, `write_manifest` 의 인자를 바꾼다. `setup.sh --apply` 가 쓰는 `verify`, `check_replaceable`, `swap` 경로는 빌드 비교로 보이지 않고, 그것을 보던 `tests/test_build_link.sh`, `tests/test_setup.sh` 는 새 `scripts/test.sh` 에서 빠졌다(choice 22). "PR 1-2 동안 기계가 옛 스크립트로 돈다"의 증거가 빌드 비교 하나뿐이다.
- done-when: 막는 줄은 없다. PR 1-2 동안의 안전에 관한 것이다.
- 제안: 비교를 `diff -r "$T/before" "$T/after"` (출력 없음)로 바꾼다. 가장 단순한 길은 PR 1-2 에서 `tools/distctl.py` 를 한 글자도 바꾸지 않고 새 함수는 새 모듈(`installer.py` 등)에 두는 것이다. 그러면 `git diff --stat main -- tools/distctl.py tools/merge.py tools/layers.py tools/localdirs.py tools/srcfiles.py setup.sh link.sh sync-from-vault.sh` 가 비어 있음이 증거가 된다. `distctl.py` 를 고친다면 1.5 에서 옛 테스트 둘을 한 번 돌린다(이 Mac 의 `openrsync` 에서 통과하는지는 확인하지 못했다).

## 새 발견: Low

- N-L1 (3.7 명령 블록). 2번, 4번 줄 끝에 `# ...` 주석이 있다. 이 Mac 의 셸은 zsh 이고 대화형 zsh 는 기본으로 `#` 를 주석으로 보지 않는다(`zsh -ic setopt` 출력에 `interactivecomments` 없음). 그대로 붙여 넣으면 `(keeps S, B, cwd)` 와 `else` 에서 parse error 가 난다. 조용히 틀리지는 않지만 "어느 줄이든 실패하면 undo" 규칙과 부딪친다. 주석을 블록 밖 설명으로 옮긴다.
- N-L2 (3.7 4번 줄). `pgrep -lf claude` 는 항상 무언가를 낸다. 2번 줄의 `script -q /Users/jun/claude-switch-backup-.../switch.log` 프로세스 자신이 `claude` 를 포함하고, 지금도 `Claude.app` helper 셋과 `claude`, `claude --resume ...`, 스냅샷 셸 등 10개가 나온다. "CLI 프로세스가 없어야 한다"는 눈으로 고르는 검사이고 닫는 방법(pid 확인 뒤 종료, `scripts.md:25`)이 없다. 무엇을 Claude Code 로 볼지(예: 명령이 `claude` 로 시작하는 줄, 데스크톱 앱의 로컬 세션 포함 여부)를 적고 `grep -v claude-switch-backup` 을 붙인다. Linux 에서는 `-lf` 가 명령 줄 전체를 보여 주지 않으므로 README 의 다른 기계용 순서에는 `pgrep -af` 를 쓴다. 교체 뒤에는 옛 링크가 모두 새 `dist` 에서 풀리므로 이 줄은 두 `mv` 사이의 순간만 막는다는 것도 적어 두면 판단이 쉽다.
- N-L3 (3.2 → 3.7). 3.2 의 결정과 6번 줄의 교체 사이에 도구가 `dist/.claude/settings.json` 을 다시 쓰면(지금까지 두 번 있었다) 그 변경은 승인 없이 빠진다. `$B/dist-old` 에는 남는다. 5번 줄에 `python3 tools/distctl.py verify dist` 를 다시 돌려 3.2 때와 같은 세 줄인지, 세 파일의 `dist` 대 `dist.next` 차이가 3.2 에서 버리기로 한 것뿐인지 보는 줄을 넣는다.
- N-L4 (choice 9, 19; done-when 2, 3 의 문구). done-when 3 의 명령은 `install.sh --apply --prune`, 2 의 명령은 `install.sh --check` 인데 plan 의 검사는 둘 다 `--link DIR` 를 붙인다. `--prune` 을 `--link` 없이 주면 어느 DIR 을 다루는지 없고, `--check` 는 `--link` 가 없으면 `dist` 만 본다(spec: "`dist/` 와 링크가 목록과 맞는지"). 전환 뒤 `scripts/install.sh --check` 가 링크가 끊겨도 exit 0 이 된다. `--link` 없는 `--check`, `--prune` 은 기본 DIR 을 본다고 하거나 usage 오류(2)로 정하고, 테스트는 늘 임시 DIR 을 넘긴다.
- N-L5 (3.4 의 검사). `grep -c 'in the way'` → 1, `grep -c '^add'` → 2 는 정해지지 않은 출력 문구에 기댄다. choice 15 는 옛 `dist` 를 "not made by install.sh" 라고 부르고 3.4 는 "in the way" 라고 부른다. `dist` 계획 쪽 줄이 `add` 로 시작하면 수가 달라진다. 출력 줄의 형식(`stop:`, `link add:`, `link adopt:` 등)을 choice 19 에 정하고 그것으로 센다. 7번 줄의 "3.4 의 링크 부분과 같아야 한다"도 `diff` 명령으로 적는다.
- N-L6 (8절, 편차 목록). 적힌 네 항목은 정확하다. 적히지 않은 것: (1) jreview 의 이력 문서는 새 경로로 고치지 않고 머리 주석만 단다(spec PR 2: "jreview's own documents are updated to the new paths"). (2) 이 스크립트가 만들지 않은 링크도 대상이 같으면 adopt 하고 `--prune` 대상이 된다(spec: "만든 링크만 지운다"). 전환에 필요한 동작이지만 편차다. (3) `upstream/` 에 `BASES` 와 `README.md` 가 늘 남고 `receive.sh` 가 그 안에 쓴다(spec: `upstream/` 은 B 의 outbox, 손으로 비운다). (4) `--check` 는 `--link` 없이는 링크를 보지 않는다(N-L4). (5) `dist/` 에 `FEATURES`, `MANIFEST` 가 더 있다. (6) PR 1 은 내용을 옮기지 않고 복사한다(spec: "Content moved"; 옛 스크립트를 살리려면 복사가 맞다). (7) 설치와 receive 의 멈춤 조건이 spec 목록보다 많다(feature 안의 모르는 최상위 이름, 옛 형식 `dist`, 링크, 비 ASCII 이름, git 무시 경로).
- N-L7 (choice 9, 10). config 폴더 링크의 대상 형식이 적혀 있지 않다. 3.4 의 "모든 현재 링크는 adopt" 는 대상 문자열이 `link.sh` 가 만든 것(`env pwd -P` 로 얻은 저장소 절대 경로 + `/dist/.claude/<entry>`)과 글자 단위로 같아야 성립한다. 형식을 적고, `--dist` 를 상대 경로나 링크 경로로 줘도 같은 문자열이 되는지 1.6 에 넣는다.
- N-L8 (choice 21, 16). `--note FILE` 의 내용은 비밀 검사를 거치지 않고 `upstream/` 에 들어간다(`scripts/test.sh` 를 돌려야 잡힌다). offer 가 note 도 검사한다고 적는다. `~/.config/jero-to-n/replaced/` 는 인자로 바꿀 수 없는 경로다(spec: 대상 폴더는 인자로). 1.7 의 시험 실행은 실제 `HOME` 에서 돌므로 3절의 "3.6 전에는 실제 `~/.config` 를 건드리지 않는다"와 닿는다. `--list` 파일의 폴더 옆이나 `--replaced DIR` 로 정한다.
- N-L9 (3절, 1.6, 1.8, 1.10). `tests/lib.sh` 의 복사 목록에 `.gitignore` 가 없다(무시 규칙에 기대는 tree hash, offer 의 추적 안 된 파일 검사가 사본에서 달라진다). 1.6 의 "옛 형식 `dist/` (made by `merge.py`)" 는 3.10 에서 `merge.py` 가 지워지면 만들 수 없다. 처음부터 손으로 만든 fixture(옛 머리말의 MANIFEST)로 둔다. `test_receive.sh`, `test_offer.sh` 의 비밀 표본도 실행 시 이어 붙인다고 적는다(L5 는 core 테스트만 말한다).
- N-L10 (choice 29, 3.9). guard 의 "한도 밖 쓰기 → exit 2" 경우는 라이브러리를 쓰지 않는다(`jflow_guard.py:209-225` 의 `check_file` 은 `H.lib()` 를 부르지 않는다. 부르는 곳은 `:435` 의 push/PR 검사뿐이다). 훅 연결의 증거로는 좋지만 라이브러리 경로의 증거는 import 검사 쪽이라는 것을 적어 둔다. 또 `tests/run.sh` 가 임시 설치로 도는 방식과 `HOOKS=~/.claude/hooks` 로 도는 방식 둘을 가진다는 것이 3.9 에만 나온다. choice 29 에 적는다.
- N-L11 (2.4, 2.6, choice 25). offer 뒤에 2.6 의 리뷰 수정이 feature 를 바꾸면 `upstream/` 의 사본이 낡는다. 2.6 과 3.10 의 검사에 `scripts/offer.sh --check` → exit 0 을 넣는다. 첫 offer 여섯 개는 `BASES` 가 비어 `base: none` 이 된다(spec: "어느 버전에 기반했는지 기록한다"). note 본문에 기반이 된 마지막 sync 커밋(`e6cb533`)을 적는다고 정한다. choice 24 에서 C 에 있지만 `outbox.list` 에 없는 feature 폴더는 말없이 지나간다. 경고 한 줄을 낸다.
- N-L12 (1절 매핑표, 0절). 이 파일(`plan-review-2.md`)이 매핑표에 없다. `docs/restructure/*` 로 적는다. 3.6 의 `cp "$T/features.list"` 는 3.3 과 같은 셸의 `$T` 를 가정한다. 목록은 `$B` 처럼 이름 있는 곳에 둔다.

## jverify 에 대해 (Medium, done-when 1 을 막을 수 있다)

### N-M11. jverify 는 지금 다른 작업이 쓰고 있는 추적되지 않은 폴더인데, plan 은 그 문서를 복사해 두 벌로 만들고 3.10 의 끝 조건을 그 작업의 결정에 맡긴다
- 위치: choice 17, step 2.5, step 3.10, 8절 첫 열린 항목.
- 근거: `git status` → `?? jun-harness/jverify/` (전체가 추적 안 됨, 캐시를 빼고 195개, 계속 늘어난다). 안에는 `agents/ rules/ skills/ scripts/ tools/ templates/ probes/ defaults/ tests/` 와 문서가 있다. `git rm -r jun-harness` (3.10)는 추적 파일만 지우므로 이 폴더는 남고, 3.10 의 검사(`ls` 에 `jun-harness` 없음)는 실패한다. 데이터는 없어지지 않는다.
- 문제: (1) 2.5 가 `spec.md`, `design.md`, `plan.md` 등을 `harness/jverify/docs/` 로 복사해 커밋하면, 진행 중인 작업은 계속 `jun-harness/jverify/` 에 쓰므로 두 벌이 갈린다. 어느 쪽이 원본인지 정하는 줄이 없다. (2) 8절의 열린 항목은 "도구 폴더가 어디로 가는지"만 묻는다. 문서 두 벌과 3.10 의 끝 조건은 묻지 않는다. (3) 지금 폴더 이름(`skills/`, `scripts/`, `tools/`, `templates/`, `probes/`, `defaults/`)은 choice 2 에서 설치를 멈추는 이름이고, feature 안의 `skills/` 는 spec 의 "스킬은 `skill/` 에 나란히"와 맞지 않는다.
- 제안: 2.5 에서 문서를 복사하지 말고 `feature.toml`, `README.md`, `docs/research.md` 만 만든다. jverify 폴더 전체의 이동은 한 번에 한다(시점과 담당을 사용자가 정한다: 질문 3). 3.10 의 전제 조건으로 "`jun-harness/` 아래에 추적 안 된 파일이 없다"(`git status --porcelain --ignored jun-harness` 가 비어 있음)를 적는다.

## 확인해서 맞았던 것

- 0절의 사실: `git rev-list --left-right --count origin/main...main` = `0 3`. `~/.claude` 의 링크는 최상위 9개, agent 8개, 스킬 10개이고 모두 `/Users/jun/Documents/jero-to-n/dist/.claude/<entry>` 절대 경로다. `~/.config/jflow/`, `~/.config/jero-to-n/` 은 없다. `distctl.py verify dist` 는 세 파일을 낸다. bash 3.2.57, Python 3.9.6, shellcheck 있음, pytest 8.4.2, pyflakes 없음.
- 손으로 바뀐 세 파일: MANIFEST 에 적힌 빌드 시점 해시(`statusline-command.sh` `75b28372...`, `ccusage-cache.sh` `1dab1650...`)가 지금 소스의 해시와 같다. 그래서 3.2 의 `diff <소스> <dist 파일>` 은 손으로 바뀐 것만 보여 준다(소스 쪽 변경이 섞이지 않는다). `settings.json` 의 차이는 `model`(`opus` → `fable`)과 `agentPushNotifEnabled` 둘뿐이다. `dist` 의 `statusline-command.sh` 는 478줄(소스 534줄)이다.
- H1 의 수정: `jflow_hooklib.py:19-22` 가 `HERE/../jflow` 를 쓰고, 새 배치에서 `HERE` 는 `harness/jflow/hooks` 이므로 fallback 이 필요하다. 훅 다섯 개는 `jflow_hooklib` 만 import 하고 core 의 훅은 다른 모듈을 import 하지 않으므로, `dist/.claude/hooks/` 가 두 feature 의 파일 링크로 채워져도 import 가 깨지지 않는다. `jflow/bin/*`, `jflowledger.py:1664` 의 상대 경로는 `files/jflow/` 안에서 닫힌다. `statusline-command.sh:374` 는 `$0` 의 폴더(`~/.claude`)에서 `ccusage-cache.sh` 를 찾으므로 둘 다 최상위 링크이면 맞다.
- undo(3.8)를 `$B` 가 있는 셸에서 네 지점에 대해 따라가 봤다. 6번 줄 전: `dist.next` 만 치우고 목록을 옮긴다. 두 `mv` 사이: `dist-old` 를 되돌린다. 6번 줄 뒤: 새 `dist` 를 `dist-new` 로, 옛 것을 제자리로. 8번 줄 뒤: 거기에 jreview 링크 둘을 지운다. 옛 링크는 모두 같은 `<repo>/dist/.claude/...` 경로를 가리키고 옛 `dist` 는 복사본이라 그 밖에 되돌릴 것이 없다. 네 지점 모두 맞다.
- 3.7 의 순서: `dist.next` 는 형제 폴더라 안의 상대 링크가 이름을 바꾼 뒤에도 맞다. 교체 뒤 옛 링크 27개가 새 `dist` 의 같은 이름 항목으로 풀린다. `export B=~/...` 의 `~` 는 zsh, bash 모두에서 풀린다. `script -q file` 은 자식 셸에 `S`, `B`, cwd 를 넘긴다.
- M4 의 두 겹: PR 1-2 에서 `--dist` 를 빠뜨려도 옛 형식 `dist/` 에서 멈추고, `--list` 를 빠뜨리면 기본 목록이 없어 멈춘다. `--link DIR` 를 빠뜨리면 실제 `~/.claude` 의 링크가 모두 "다른 대상"이라 멈춘다.
- M1: `make_scratch.sh:66-67, 405-408` 은 인용대로다. `settings.yaml:6` 의 `engines_file` 기본값도 맞다. `SKILL.md` 에는 `templates/` 로 시작하는 경로가 없다(2.2 의 grep 은 그래도 성립한다). 2.2 의 `sed` 뒤 grep 은 정의 문장(지금의 16행)을 `<jr>/roles/` 꼴로 써야 통과하므로 실패할 수 있는 검사다.
- 옛 경로: `sync-from-vault.sh` 는 `jun-harness/`, `jun-skills/`, `skills.list` 만 쓰고 `tools/` 는 미러하지 않는다(`:15-17`). 새 최상위 폴더는 건드리지 않는다. `harness-local.list` 가 `jreview`, `jverify` 를 지킨다. 옛 테스트 둘과 옛 스크립트 셋은 `shellcheck -x -S style` 0건이라 choice 22 의 glob 에 걸리지 않는다.
- choice 3 의 줄 번호(193-212, 213-222, 224-267, 269-271, `model` 179)는 `settings.json` 과 맞다. core, jflow 순서로 합치면 지금의 `PreToolUse` 순서가 나온다.
- receive 따라가기 가운데 맞는 것: 처음 받기(B = C 의 base → 가져옴, 같으면 기록만); 받은 뒤 B 만 고침(C tree = `BASES` → 할 일 없음, 거짓 충돌 없음); 받은 뒤 양쪽이 고침(충돌, 맞다); offer → A 가 그대로 받음 → `--clear` → C 에 같은 tree(같음 → 기록); offer → A 가 더 고침 → `--clear` 뒤 receive(B = C 의 base → 가져옴); `--keep` 뒤 같은 C(할 일 없음); 반쯤 동기화된 vault(목록의 digest, 파일 해시, 목록에 없는 파일, 충돌 사본 이름이 모두 멈춤). 맞지 않는 것은 N-M6, N-M7, N-M8 이다.
- done-when 아홉 줄은 5절의 step 에 모두 대응한다. 4, 5, 6, 9 는 검사가 실패할 수 있는 형태다. 2, 3 은 N-L4, 8 은 N-M2, N-M3, 1 은 N-M11 을 본다. 7 은 사람이 서버에서 돌린 출력에 달려 있다(plan 도 그렇게 적었다).

## 확인하지 못한 것

- Claude Code 의 실제 동작 전부(`claude` 실행 금지): 사용자 수준 `CLAUDE.md` 가 링크 두 단계 뒤에서 읽히는지, 폴더 링크 아래 파일 링크인 rule 이 읽히는지, 일반 `claude -p` 세션에서도 `~/.claude/AGENTS.md` 가 `CLAUDE.md` 와 따로 실리는지(N-M2 의 근거는 이 세션의 지침 목록이다), `-p` 에서 모델이 파일을 읽어 토큰을 답하는지(N-M1 은 가능성이다), `CLAUDE_CONFIG_DIR` 를 임시 폴더로 줬을 때 인증이 따라오는지.
- 테스트와 옛 스크립트는 돌리지 않았다. 옛 테스트가 이 Mac 의 `openrsync` 에서 통과하는지 모른다.
- Ubuntu 쪽 전부: Python 버전(3.9 이상인지), pytest, shellcheck, `claude` 로그인 여부.
- 실제 C 와 A 쪽: A 가 `outbox.list` 의 `base`, `delete` 줄을 어떻게 쓸지. `JERO_RELAY` 는 설정되어 있지 않다.
- 12월 5일 19:40 에 `dist` 의 두 스크립트를 다시 쓴 것이 무엇인지. 같은 것이 전환 뒤에 쓰면 `harness/core/files/` 가 바뀐다.
- `~/Documents` 가 iCloud 동기화 폴더인지(교체의 `mv` 는 같은 볼륨이라 이름 바꾸기지만, 동기화가 끼면 다를 수 있다).
- `worktree.bgIsolation` 이 jflow 용인지(plan 도 확인하지 않았다고 적었다).

## 사용자에게 묻는 것

1. 기계마다 다른 `settings.json` 값(지금은 `model`: 이 Mac 은 `fable`, 소스는 `opus`)을 둘 곳이 plan 에 없다. `harness/core/settings.json` 에 넣으면 모든 기계와 A 로 가고, 넣지 않으면 `install.sh --apply` 때마다 되돌아간다(사본은 `replaced/` 에 남는다). spec 은 "기계마다 다른 값은 저장소 밖의 설정 파일에서 읽는다"고 했다. `~/.config/jero-to-n/settings.json` 같은 기계별 조각을 마지막에 합치는 것을 원하는지.
2. B 에서 feature 를 지웠을 때 A 에 알리는 방법이 spec 과 plan 에 없다(`offer.sh` 는 폴더가 있어야 한다). 필요하다면 `upstream/` 에 삭제 note 만 두는 형태를 정해야 한다(N-M7).
3. jverify 폴더 전체를 `harness/jverify/` 와 `skill/` 로 옮기는 시점과 담당(이 작업의 PR 2, PR 3, 또는 jverify 작업). 그때까지 2.5 는 문서를 복사하지 않는 쪽을 권한다(N-M11).
4. 3.2 에서 `statusline-command.sh` 를 `dist` 쪽 버전(478줄)으로 고르면 jflow 한도 파일을 쓰는 함수(소스 103-154행)와 `${CLAUDE_CONFIG_DIR:-...}` 처리가 core 에서 빠진다. 이 Mac 에서는 jflow 가 꺼져 있어 차이가 없지만, core 는 서버와 A 로도 간다. 어느 쪽을 원하는지.
5. `--link` 없는 `install.sh --check` 가 기본 config 폴더의 링크도 보게 할지(N-L4). spec 의 done-when 2 문구는 `install.sh --check` 이다.
6. 전환 때 닫아야 하는 범위: 터미널의 `claude` 만인지, 데스크톱 앱(`Claude.app`)과 그 로컬 세션도인지(N-L2).
