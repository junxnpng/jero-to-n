# 도구별 설정

원하는 값은 [docs/settings](../docs/settings.ko.md)에 있다. 여기에는 도구마다 적는 법과 기계별 상태만 둔다.
비밀번호, 키, 토큰은 적지 않는다.

## 도구마다 적는 법

도구가 바뀌면 틀릴 수 있다. 쓰기 전에 그 도구의 문서를 확인한다. 2026-12-28에 확인했다.

| 설정 | Claude Code (`~/.claude/settings.json`) | Codex (`~/.codex/config.toml`) |
|---|---|---|
| 자동 압축 | `env`의 `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`: `"30"`. 압축용 창의 %이고, 1M 모델의 기본 창이 약 40만 토큰이라 약 12만이 된다(계산값). 기본보다 늦출 수는 없다 | `model_auto_compact_token_limit = 120000`. 단위는 토큰 |
| 대화 원본 보관 | `cleanupPeriodDays`: `180` | 확인 안 함 |

## 지금 상태

| 기계 | Claude Code | Codex |
|---|---|---|
| Mac mini | 둘 다 적용됨 | 자동 압축은 설정 없음(모델 기본값) |
