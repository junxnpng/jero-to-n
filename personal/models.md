---
name: models
description: 어느 모델이 만들고 어느 모델이 리뷰하는지 정하는 등급표. 작업이나 리뷰를 맡길 모델을 고를 때 읽는다
---

# 모델

"리뷰는 작업 에이전트보다 상위 모델로 한다"([review](../docs/review.ko.md) 1절)에서 상위가 무엇인지 정한다.
2026-12-28에 두 회사의 문서로 확인했다. 새 모델이 나오면 이 파일만 고친다.

## 등급

같은 줄은 같은 등급으로 본다. 회사 안의 순서는 각 회사의 설명을 따랐고, **두 회사를 나란히 놓은 것은 역할과 가격으로 정한
것**이지 성능을 비교한 결과가 아니다.

| 등급 | Claude | GPT | 쓰는 곳 |
|---|---|---|---|
| 1 | Fable 5.2 | GPT-6.3 Astra | 리뷰, 가장 어려운 작업 |
| 2 | Opus 5.6 | GPT-6.2 Sol | chief, 대부분의 작업 |
| 3 | Sonnet 5.6 | GPT-6.1 Terra | 범위가 분명한 가벼운 작업 |
| 4 | Haiku 5.5 | GPT-6 Luna | 분류, 추출처럼 단순하고 많은 작업 |

## 리뷰 짝

| 만든 모델 | 리뷰 모델 |
|---|---|
| Opus 5.6 | Fable 5.2 또는 GPT-6.3 Astra |
| GPT-6.2 Sol | GPT-6.3 Astra 또는 Fable 5.2 |
| 3, 4등급 | 한 등급 이상 위 |
| Fable 5.2 | 더 위가 없으므로 GPT-6.3 Astra. 쓸 수 없으면 새 Fable 5.2. 보고에 적는다 |
| GPT-6.3 Astra | 더 위가 없으므로 Fable 5.2. 쓸 수 없으면 새 GPT-6.3 Astra. 보고에 적는다 |

이전 버전은 이름이 같은 새 버전과 같은 등급으로 본다. 예: GPT-6.1 Sol은 2등급이다.

추론 강도는 medium에서 시작하고, 위험이 높은 작업이면 올린다.

## 자세한 값

가격은 API 기준이고 100만 토큰당 입력 / 출력이다. 구독으로 쓰면 다르다.

| 모델 | ID | 가격 | 컨텍스트 | 추론 강도 |
|---|---|---|---|---|
| Fable 5.2 | `claude-fable-5-2` | $8 / $40 | 1M | low~max |
| Opus 5.6 | `claude-opus-5-6` | $4 / $20 | 1M | low~max |
| Sonnet 5.6 | `claude-sonnet-5-6` | $2 / $10 | 1M | low~max |
| Haiku 5.5 | `claude-haiku-5-5` | $0.10 / $0.50부터 | 1M | low~max |
| GPT-6.3 Astra | `gpt-6.3-astra` | $8 / $40 | 1.05M | low~max |
| GPT-6.2 Sol | `gpt-6.2-sol` | $2 / $10 | 1.05M | low~max |
| GPT-6.1 Terra | `gpt-6.1-terra` | $1 / $5 | 1.05M | none~max |
| GPT-6 Luna | `gpt-6-luna` | $0.10 / $0.50 | 1.05M | none~max |

- Fable은 요금제에 따라 사용량 크레딧이 따로 들 수 있다.
- Codex에서 쓰는 컨텍스트는 API보다 작다. 기본값이 Sol은 50만, Astra는 27만 2천 토큰이다.

## 지금 맥미니의 설정

| 도구 | 모델 | 추론 강도 |
|---|---|---|
| Claude Code 2.1.358 | `opus` (Opus 5.6) | xhigh |
| Codex 0.164.0 | `gpt-6.1-sol`. 새 버전은 `gpt-6.2-sol`이고 가격은 같다 | medium |

## 출처

- Claude: <https://platform.claude.com/docs/en/about-claude/models/overview>, <https://code.claude.com/docs/en/model-config>
- GPT: <https://developers.openai.com/api/docs/models>, <https://learn.chatgpt.com/docs/models>
