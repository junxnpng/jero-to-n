# Code review benchmark repos and eval harnesses: mechanics read from code and data (read 2026-12-05)

Scope note. Everything labelled **[code]** was read from a shallow clone of the repo on 2026-12-05 (commit dates given). **[data]** means I computed it from the repo's own data files. **[paper]** means arXiv HTML text. **[vendor]** means a vendor blog or leaderboard page. Quoted prompts are verbatim from the file named. Clones lived in a temporary scratch folder.

## Q1. Where each benchmark lives: licence, size, languages, last update

### Takeaway
Most named benchmarks are public and runnable. There are three exceptions. PROBE's dataset is announced but not downloadable. Kodus's repo is only a website. CRBugBench is a third-party rebuild, not the authors' release. Two repos reshape the picture and were missing from earlier rounds. GitHub's **ReviewBench** (Sep 2026, 219 PRs) builds its golden set by over-generating with LLMs and then filtering. Alibaba's **AACR-Bench** (Jan 2026, 200 PRs, 10 languages) does the same. In both, most gold findings come from LLMs, not humans.

### Cited Findings
| Benchmark | Where | Licence | Size / languages | Last update | Notes |
|---|---|---|---|---|---|
| Martian Code Review Bench (offline + online) | [withmartian/code-review-benchmark](https://github.com/withmartian/code-review-benchmark) | MIT | Offline: 50 PRs, 173 golden comments, 5 repos (Sentry/Python, Grafana/Go, Cal.com/TS, Discourse/Ruby, Keycloak/Java). Online: 160K+ scorable PRs mined from GH Archive | last commit 2026-11-20 (303 commits since 2026-02-06) | Golden set "builds on Augment and Greptile's published dataset" [code: methodology/summary.md]. Paper = CodeReviewBench, [arXiv 2611.26942](https://arxiv.org/html/2611.26942). HF sample: `code-review-bench/code-review-bench` (CC-BY-4.0, modified 2026-07-27) |
| SWR-Bench | [ZZR0/SWRench](https://github.com/ZZR0/SWRench) | MIT | 1,000 PRs (500 with changes, 500 clean). **Python only, 12 SWE-bench repos**: scikit-learn 255, sympy 231, matplotlib 153, astropy 120, xarray 79, pylint 50, pytest 35, requests 28, sphinx 22, django 11, seaborn 9, flask 7 [data]. PR dates 2011-04-18 → 2025-04-15 [data] | last commit 2026-06-05 | `data/swr_datasets_d5c5.jsonl`; paper [arXiv 2509.01494](https://arxiv.org/html/2509.01494v2) |
| SWE-PRBench | harness [FoundryHQ-AI/swe-prbench](https://github.com/FoundryHQ-AI/swe-prbench) (MIT); data [HF foundry-ai/swe-prbench](https://huggingface.co/datasets/foundry-ai/swe-prbench) (CC BY 4.0) | MIT / CC BY 4.0 | 350 PRs, 65 repos; Python 69%, JS 11%, Go 10%, TS 6%, Java 4%; paper results on a 100-PR split | harness 2026-03-30; HF 2026-03-30 | Pipeline v0.4.1 |
| c-CRAB | [c-CRAB-Benchmark/dataset](https://github.com/c-CRAB-Benchmark/dataset) (single repo in org) | **no LICENSE file** | Funnel: 671 PRs/1,313 comments → 410/595 → 339/485 → **184 PRs / 234 comments** final. Built on SWE-CARE ([HF inclusionAI/SWE-CARE](https://huggingface.co/datasets/inclusionAI/SWE-CARE), Apache-2.0). Python | last commit 2026-03-27 | Docker images in the org's GHCR packages; paper [arXiv 2603.23448](https://arxiv.org/html/2603.23448) |
| ReviewBench (GitHub) | [review-bench/ReviewBench](https://github.com/review-bench/ReviewBench); site [review-bench.ai](https://review-bench.ai) | MIT | 219 PRs from 187 repos (test set 25 PRs/25 repos); TS 31%, Py 19%, C# 11%, Go 9%, JS 7%, other 23%; 4,549 labelled findings, 2,565 TP | created 2026-09-04, last commit 2026-11-23 | README: "ReviewBench, developed by GitHub". Per-repo mirrors `review-bench/<owner>_<repo>` |
| AACR-Bench (Alibaba) | [alibaba/aacr-bench](https://github.com/alibaba/aacr-bench); [HF Alibaba-Aone/aacr-bench](https://huggingface.co/datasets/Alibaba-Aone/aacr-bench) | Apache-2.0 | 200 PRs, 50 repos, 10 languages. v1 positive 196 PRs/1,506 comments; v2 151 PRs/944 comments; v1 negative 155 PRs/639 comments. PR dates 2024-12-02 → 2025-10-03 [data] | 2026-12-03 | Paper [arXiv 2601.19494](https://arxiv.org/abs/2601.19494). CIVER reports its AACR numbers on this set |
| CRBugBench (rebuild) | [malusamayo/CRBugBench](https://github.com/malusamayo/CRBugBench) | none stated | 995 Harbor tasks, 98 repos (500 fix-track, 495 comment-track) | 2026-11-10 | README: "We rebuilt CRBugBench from descriptions in the paper". Treat it as a third-party reconstruction |
| PROBE (LogicStar/ETH) | paper [arXiv 2610.35987](https://arxiv.org/html/2610.35987v1); site [probebench.com](https://probebench.com) | not stated | 20 repos (10 Py, 6 TS, 4 JS), 2,457 reference bugs | — | **Announced but not public.** The paper points to HF `LogicStar/probe`. On 2026-12-05 the HF API returned 401 and probebench.com says "Dataset forthcoming". Only a results CSV can be downloaded |
| CodeReviewQA | [hongyi-tom/CodeReviewQA](https://github.com/hongyi-tom/CodeReviewQA); [HF Tomo-Melb/CodeReviewQA](https://huggingface.co/datasets/Tomo-Melb/CodeReviewQA) | MIT (HF gated "auto") | 900 MCQA examples, 9 languages × 100 | repo 2026-03-01; HF 2026-02-28 | Comprehension probes (change-type, localisation, solution identification), not finding detection |
| CRScore / CRScore++ | [atharva-naik/CRScore](https://github.com/atharva-naik/CRScore) | MIT | Uses CodeReviewer comment-generation data | 2025-11-14 | Reference-free metric (claims + smells, STS threshold). No separate CRScore++ repo found; paper [arXiv 2506.00296](https://arxiv.org/abs/2506.00296) |
| Microsoft CodeReviewer data | [Zenodo 6900648](https://zenodo.org/records/6900648) | CC-BY-4.0 | Zips: Comment_Generation 847 MB, Code_Refinement 1.17 GB, Diff_Quality_Estimation 2.8 GB | published 2022-03-15 | Known noise: only ~64% of sampled training comments valid; ~32% of test comments noisy ([Liu et al., MSR 2025](https://arxiv.org/html/2502.02757v2)) |
| Kodus CodeReviewBench | site [codereviewbench.com](https://codereviewbench.com); data [kodustech/codereviewbench](https://github.com/kodustech/codereviewbench) (`data-v3/submissions`, `data-v3/scorecards`); scorer in [kodustech/kodus-ai](https://github.com/kodustech/kodus-ai) `evals/scorer/` | none / "Other" | 30 merged PRs from the Greptile 5 repos, 236 validated true positives | 2026-12-04 | The README is the stock Next.js text, but the repo holds the data. Gold was labelled by Opus plus a second reviewer with debate, including bugs that benchmarked models found first. A bug counts as valid if it was fixed upstream, its code was removed, or it reproduces |
| Greptile benchmark (Jul 2025) | [greptile.com/benchmarks](https://www.greptile.com/benchmarks); replica forks in GitHub org `ai-code-review-evaluation` (25 repos, last push 2025-07-29) | upstream only | 50 bug-fix PRs traced to the bug-introducing commit, 10 each from sentry/cal.com/grafana/keycloak/discourse | 2025-07 | No dataset file or scoring code. Matching was done by hand |
| Augment golden set (Nov–Dec 2025) | [ai-code-review-evaluations/golden_comments](https://github.com/ai-code-review-evaluations/golden_comments) (org with "s", 41 repos) | none | 145 golden comments on the same 50 PRs (Sentry 35, Cal.com 32, Grafana 24, Discourse 29, Keycloak 25) | 2025-11-22 | Martian's 173 descend from this. The judge prompt and model are not published |
| Factory "Review Droid" benchmark | [droid-code-review-evals/review-droid-benchmark](https://github.com/droid-code-review-evals/review-droid-benchmark) + 81 replica repos (`augment-*`, `bugbot-*`, `codex-*`, `claude_code-*`, `greptile-*`, `droid-*`) | none | Golden v3 = 167, of which "31 additional true positive bugs added (discovered by Droid, validated manually)" | 2026-03-05 | **Not Augment's.** The `augment-*` repo names refer to the tool under test. Attributed to Factory AI from commit authors (unverified org). Judge `claude-opus-4-6` |
| Qodo Code Review Benchmark 1.0 | data [HF Qodo/PR-Review-Bench](https://huggingface.co/datasets/Qodo/PR-Review-Bench) (MIT); forks in org `agentic-review-benchmarks` (73 repos); [blog](https://www.qodo.ai/blog/how-we-built-a-real-world-benchmark-for-ai-code-review/) | MIT | 100 PRs, 580 issues **injected** into real merged PRs. 8 repos (cal.com, Ghost, dify, firefox-ios, prefect, tauri, aspnetcore, redis) | 2026-02 | The judge prompt and model are not published (dataset card: "TBD") |

### Inferences
- Python and SWE-bench repos dominate the academic sets. SWR-Bench uses exactly SWE-bench's 12 repos, and c-CRAB descends from SWE-CARE. Those PRs date from 2011–2025, so contamination is a live risk. Only the Martian online set, ReviewBench's network-sandboxed runner and PROBE's history-stripped images address it directly.
- "Benchmark" covers four different constructs: matching human comments (SWR, SWE-PRBench, AACR), catching later-fixed bugs (Greptile/Martian offline, CRBugBench fix track, PROBE), test-verified resolution (c-CRAB), and developer-acted-upon suggestions (Martian online). Their numbers are not comparable.

### Gaps
- No public code was found for the CodeReviewBench paper's MIRA experiments beyond the [miracodeai/mira](https://github.com/miracodeai/mira) link in the paper (not inspected).
- Qodo publishes no eval code under the `qodo-ai` org. Its data is on HF `Qodo/PR-Review-Bench` and its forks are in `agentic-review-benchmarks`, but the judge is unpublished.
- Not public (announced or claimed only): the PROBE dataset; Cursor's internal "BugBench"; Sentry's ~70-item `bug-prediction` Langfuse set; OpenAI's internal Pareto test set; Anthropic's Code Review internal metrics. See Q6.

## Q2. How ground truth is built, which PRs are eligible, and how incomplete gold labels are handled

### Takeaway
Ground truth is built in four main ways.
- **Reviewer comments that were later fixed in the same PR:** SWR-Bench, SWE-PRBench, c-CRAB.
- **Bugs traced back from later fix commits or issues:** Greptile → Martian offline, CRBugBench, PROBE.
- **Developer action after a bot comment:** Martian online.
- **LLM over-generation plus classifier and human filtering:** ReviewBench, AACR-Bench.

Golden sets are incomplete everywhere. Only ReviewBench scores that incompleteness explicitly, through "augmented" metrics. Martian partly offsets it with category profiles. PROBE quantifies it as a precision ceiling of 26–47%. Gold sets are often dominated by evolvability items (SWR-Bench 68% E-type) or by LLM output (ReviewBench 98% of TPs; AACR v1 74% of comments).

### Cited Findings
**Martian offline (code + git history)**
- Golden schema [code: `offline/golden_comments/*.json`]: `{"pr_title","url","comments":[{"comment","severity":"Low|Medium|High|Critical","category"}]}`. The 173 comments split by severity Medium 61, High 54, Low 46, Critical 12; by category bug 94, concurrency 14, api 13, security 11, style 10, doc_defect 9, data 7, perf 6, speculative 5, test_gap 4 [data].
- Lineage [code: `methodology/full.md`]: "*Greptile (July 2025)* backtracks from fix commits to the commits that introduced bugs … limited to a single bug per PR, measures only catch rate (no precision)". "*Augment (December 2025)* built on Greptile's dataset, expanding the golden comments by manually reviewing each PR … it showed the original dataset was incomplete".
- The gold set was edited after tools had been scored. Git log of `offline/golden_comments/`: 2026-03-13 "remove false sentry comment". 2026-08-03 "rewrite some golden comments to improve vagueness", "remove invalid golden comments", "add categories to golden comments", "add additional comments" (+190 lines). All results were then re-judged on 2026-08-05 ("re-evaluate") [code: git log].
- Incompleteness handling [code: `offline/README.md`]: "Golden comments are human-curated but may miss edge cases … sparse coverage of style/nit issues (~10 across 50 PRs), so tools that flag many correct style issues will still see some counted as false positives." Mitigation: scoring profiles. A match to a golden comment in an excluded category is "matched-excluded — neither rewarded nor penalized". Profiles: Strict = bug, security, concurrency, data, api (139). Core = Strict + perf, test_gap, doc_defect (158). All = Core + style, speculative (173).
- The planned fixes in [code: `methodology/full.md`] are not implemented: "Over-generate and filter", "Held-out production bugs", "Adversarial validation … when multiple strong tools agree against the gold set", and "Bug lifetime analysis".

**Martian online (code: `online/etl/llm/prompts.py`, `online/FILTERS.md`)**
- Ground truth is the LLM-extracted "Code Fixes" in commits after the bot's review. In the code's words: "These extracted issues are ground-truth labels — the actual problems that existed in the code the bot reviewed."
- Eligibility: merged PRs only; diffs hard-capped at `MAX_PR_CHANGED_LINES=2000`. Optional filters: `exclude_bot_authored`, `require_solo_bot` ("Multi-bot PRs confuse the judge's matching"), `require_human_engagement` (human comment or commit after the review), `max_author_repo_prs` (Gold tier = 50), `min_repo_contributors` (Gold tier = 2).
- Recall exclusions [code: `online/etl/pipeline/analyze.py`, Nov 2026 commits]: fixes in code "no review of the bot read" are left out of recall. Suggestions whose only matches are such fixes are left out of precision.
- Admitted flaw [paper 2611.26942]: "ignored valid suggestions score as false positives, and follow-up-PR fixes are invisible."

**SWR-Bench (code + data)**
- Ground truth is LLM-extracted from the PR timeline, then human-verified. The annotation prompt in [code: `swrbench/collect_pr_review.py`] keeps an item only if ALL hold: "1. Introduction: … introduced by an early commit within this specific PR … 2. Reviewer Discovery/Suggestion: A reviewer (not the PR author) must explicitly point out … 3. Discussion/Confirmation … 4. Fix/Implementation: One or more subsequent commits within the same PR … (Exception: F.6 Larger Defects …) 5. Timeline". Annotator model: `gemini-2.5-flash-preview-04-17` (CHAT_MODEL); the paper says Gemini-2.5-Pro with three consistent runs.
- PR filters [code: `filter_prs`]: ≥2 comments; no force-push (`head_ref_force_pushed`); has a description; no empty commits; >1 commit; ≤100 commits. `fliter_by_szz` drops PRs whose commits SZZ links to bug fixes made outside the PR (so "clean" PRs are not later bug-inducing). `fliter_by_severity` keeps PRs with max severity ≥3.
- Human verification [paper]: five graduate students checked about 2,000 PRs, two annotators each; Cohen's κ 66.08 (scale unstated).
- Composition [data]: 949 GT changes. E (evolvability) 642 = 68%: E.3.2 Solution Approach 250, E.1.1 Textual 209, E.3.1 Organization 94, E.2 Visual 68, E.1.2 Language Features 21. F (functional) 307 = 32%: F.2 Logic 100, F.5 Support 70, F.1 Interface 44, F.4 Check 35, F.6 Larger 32, F.3 Resource 26.
- Schema [code: README]: `repo, instance_id, pr_title, pr_statement, change_introduced, base_commit, created_at, changes[{change_type, change_introducing{commit_sha, code_snippet}, change_discussion{discussion_summary, first_mention_timestamp, original_reviewer_comment}, change_resolve_info}], pr_commits, pr_timeline, all_commits`.

**SWE-PRBench (code: `RUBRIC.md` v0.4.1; HF card)**
- Gold = human review comments, included if: "Written by a human … an initiating comment (not a reply) … ≥10 words … References specific code behavior … not pure praise". Excluded: bot authors, replies, "style-only feedback", "a question without substantive concern".
- Funnel [HF card]: ~3,000 raw PRs → 700 after 10-stage hard filter → 350 after RVS ≥ 0.35. Repos need RQS ≥ 60/100. PRs are excluded if ">30% of review comments originate from known AI bots".
- Difficulty is assigned automatically: Type1_Direct 66%, Type2_Contextual 21%, Type3_Latent 12%.
- Incompleteness: valid unmatched comments are labelled **PLAUSIBLE** and are not counted as fabricated (Q3). But precision still = confirmed/total, so PLAUSIBLE comments lower precision.

**c-CRAB (code README + paper)**
- Gold = human review comments from SWE-CARE converted to executable tests. GPT-5.2 writes a test that "must fail on the 'before' version and pass on the 'after' version", with up to 3 attempts. An instance is kept only if Claude Code (Sonnet-4.6) can produce a passing revision [paper]. Tests are 82.1% structural (source-text or pattern checks) and 17.9% behavioural [paper]. Two annotators agreed 84% on 50 instances that the tests capture the concern [paper].

**ReviewBench (code: `docs/METHODOLOGY.md`)**
- Producers: human review comments, deterministic tools (Semgrep), LLM review agents, and `ccr`. A Sonnet classifier (initially Sonnet 4.6, now Sonnet 5) labels every finding TP/FP plus severity, category, scope, difficulty and context-required. Humans then audit: "manually correcting 47 findings that the classifier had incorrectly labeled as TPs". Reported agreement: "TP/FP: 96.6% agreement … Severity: 98.7% within one level and 62.9% exact … Category: 79.7% exact."
- Composition, full set [code: METHODOLOGY §5.5]:
  - `llm_review` 2,946 findings → 1,389 TP (47.1%)
  - `ccr` 1,277 → 1,130 (88.5%)
  - `review_comment` (human) 186 → **38 TP (20.4%)**
  - Semgrep 140 → 8 (5.7%)
  - By producer: `llm_review:claude-sonnet-4.6` 1,204 TP (46.9% of all TPs); `ccr:gpt-5.5` 902 (35.2%); `ccr:claude-opus-4.7` 228; `gemini-2.5-pro` 149; `gpt-4o` 36.
- Incompleteness is stated outright: "The golden set is not assumed to be exhaustive … motivates the augmented metrics". Self-overlap is also stated: "A candidate reviewer whose earlier output contributed golden findings may be graded partly against its own prior output".
- Snapshot rule: the head commit is "the state of the code at the time review feedback would have been given — before any follow-up commits".

**AACR-Bench (data)**
- In v1 positive, 1,114 of 1,506 comments (74%) have `is_ai_comment: true`. Sources: GPT-5.2 379, Claude-Code/Sonnet-4.5 190, GLM-4.7 182, Qwen-Coder-480B 162, Gemini-3-Pro 101, DeepSeek-V3.2 100; human 392 [data].
- Categories in v1: Code Defect 710, Maintainability 626, Performance 117, Security 53. v2 keeps "selected high-value" comments: 606 defect of 944.
- The README says expert annotation: "Reference comments came from original review discussions and model-generated feedback, then were annotated by experts." Schema: `githubPrUrl, source_commit, target_commit, comments[{is_ai_comment, note, path, side, from_line, to_line, category, context, source_model}]`.

**CRBugBench rebuild (code: `tasks/*/tests/ground_truth.json`, `task.toml`)**
- Fix track: the reviewed PR is the bug-inducing PR, and the gold is the issue that a later fix PR closed. Metadata: `source = "openhands-bug-inducing-pairs"`, `szz_confidence = "high"`, `blamed_line_share`, `detectability` (1–5).
- Gold `cases[]` carry `provenance`, `summary`, `description` (issue text), `location.files`, and `evidence.eventual_fix_diff`.

**PROBE [paper]**
- An LLM classifies all main-branch commits for 18 months after snapshot T0 (2025-01-01). Funnel: 13,254 commits → 4,296 bug-fix commits → 2,457 deduplicated bugs present at T0.
- On issue links, the paper says they "have been shown to lead to small and biased datasets". An agent flagged 8.5% of reference bugs as wrong (κ = 0.29 on a 100-bug sample).
- Precision ceiling: "even a perfect bug finder would reach only an estimated 26–47% precision."

### Inferences
- "Human review comments as gold" is a weak oracle for defect-finding. ReviewBench's classifier kept only 20.4% of human comments as TP (12.5% on the test set). SWR-Bench's gold is two-thirds evolvability items. A personal harness aimed at bugs should not use raw reviewer comments as gold without filtering.
- LLM-generated gold (ReviewBench, AACR) gives better recall coverage, but it builds in producer-model bias. ReviewBench's own leaderboard has its own `ccr` product near the top (Q5).
- The cleanest oracle for a personal set is a **bug that was later fixed, with an explicit link** (Fixes:/revert/issue). Martian online's "developer acted after the comment" is cheap but conflates valid-but-ignored comments with noise.

### Gaps
- Martian's 173 golden comments: the inter-annotator agreement of the Augment re-annotation is not published in the repo.
- AACR-Bench expert-annotation agreement was not checked in the paper (not read).

## Q3. Matching and judging: exact prompts, match rules, precision with incomplete gold, judge validation, repeated runs

### Takeaway
Every harness matches semantically with an LLM, using "same underlying issue" wording. They differ in four ways: pairwise vs batched, one-to-one vs many-to-many, whether the judge also splits the tool output into findings, and what counts in the precision denominator. These choices move scores by large amounts. Martian's README says the top 5 is identical across its three judges. That holds only under the default F2 view, not under F1 (verified from data).

### Cited Findings
**Martian offline judge [code: `offline/code_review_benchmark/step3_judge_comments.py`, commit 2026-11-20]**. This is a pairwise call for every (golden, candidate) pair, at temperature 0.0, with the system message "You are a precise code review evaluator. Always respond with valid JSON."
```
You are evaluating AI code review tools.
Determine if the candidate issue matches the golden (expected) comment.

Golden Comment (the issue we're looking for):
{golden_comment}

Candidate Issue (from the tool's review):
{candidate}

Instructions:
- Determine if the candidate identifies the SAME underlying issue as the golden comment
- Accept semantic matches - different wording is fine if it's the same problem
- Focus on whether they point to the same bug, concern, or code issue

Respond with ONLY a JSON object:
{{"reasoning": "brief explanation", "match": true/false, "confidence": 0.0-1.0}}
```
- Candidate extraction [code: `step2_extract_comments.py`]: "Line-specific comments become candidates directly; general comments are sent to the LLM". EXTRACT_PROMPT: "Extract each distinct code issue, bug, or concern mentioned … Each issue should be a single, specific problem (not a general observation) … Ignore meta-commentary".
- Dedup [code: `step2_5_dedup_candidates.py`, STRICT_PROMPT]: "Two candidates are duplicates ONLY IF: They describe the same problem AND A single code change would fix both … NOT duplicates if … same TYPE of bug but in different files, functions, or classes … When in doubt, keep candidates separate". Siblings of a matched candidate are not counted as FPs.
- Metric:
  - Per-PR code: `precision = tp_count / total_candidates`, where `tp_count` = matched golden comments.
  - Leaderboard [code: `offline/analysis/score_profiles.py`]: micro-averaged `P = TP/(TP+FP)`, where FP = unmatched candidates after dedup. Default `--profile core --beta 2.0`.
  - Matching is many-to-many: one candidate can match several goldens. The line location is not part of the match.
- Bug fixed on 2026-11-20 (PR #75, "Fix order-dependent false positives in step3 judge scoring"). The commit message reads: "A candidate the judge matched to a golden comment was only marked as matched when it also beat the best confidence seen so far, so the false-positive count depended on candidate order." The committed `results/*/evaluations.json` were last regenerated 2026-08-05 [code: git log]. So the published offline FP counts predate the fix and may overstate FPs.
- Self-assessment [code: `methodology/full.md`]: "The judge uses three models with consistent rankings, but has not been formally calibrated against human annotations". Also: "None of the benchmarks report judge calibration or variance."
- Cross-judge check [data, reproduced with `analysis/score_profiles.py` on committed results, Core profile]:
  - F1 top-5 under Opus 4.5: qodo-extended-v2 65.8, cubic-v2 63.6, augment 62.2, qodo-v2 58.5, macroscope 54.2.
  - F1 top-5 under GPT-5.2: qodo-ext-v2 58.9, cubic 58.7, augment 54.5, qodo-v2 53.4, **bugbot** 48.5.
  - F1 top-5 under Sonnet 4.5: cubic 58.5, qodo-ext 56.6, augment 56.6, **devin** 51.6, qodo-v2 51.3.
  - Under F2 the top-5 sets are identical across judges: qodo-ext-v2, cubic-v2, augment, qodo-v2, copilot-v2.
  - Absolute scores shift by up to ~7 F1 points between judges (qodo-ext-v2: 65.8 Opus vs 56.6 Sonnet).

**Martian online judge [code: `online/etl/llm/prompts.py`]** is three LLM steps: EXTRACT_BOT_SUGGESTIONS, EXTRACT_HUMAN_ACTIONS, JUDGE_MATCHING. The matching rule, verbatim:
```
A suggestion is "matched" if:
- It identified the same issue (or substantially the same concern) that was later fixed
- The fix is in the same file/area the suggestion pointed to
- Even a partial overlap counts if the bot caught part of the real problem

A suggestion is NOT matched if:
- No corresponding fix exists — the bot flagged something that wasn't actually fixed
- The fix addresses a different concern than what the bot suggested
- The bot's suggestion was about something that wasn't a real problem
```
- Production judge: GPT-5 Nano [paper 2611.26942].
- Validation [paper]:
  - Matching-only Fleiss κ = 0.86 across three models.
  - Full-pipeline per-PR Fβ Spearman ρ 0.69–0.81.
  - Human Task 1 (n=125): 85.6% agreement, κ = 0.712.
  - Human Task 2 (n=150): 60.7% of bot comments identify real issues.
  - Offline-vs-online rank agreement: precision ρ = 0.69 but **F1 ρ = −0.05 (p = 0.873)**.

**SWR-Bench judge [code: `swrbench/evaluation_struct.py`, EVAL_CHANGE_PROMPT].** One call per PR. The judge both splits the predicted review into `PRED-POINT-n` items and matches them to `GT-POINT-n`. It sees the full human review timeline as `GroundTruthReviewContent`. Key rule, verbatim:
```
A hit occurs if a predicted point *substantially and correctly identifies the core essence* of the ground truth change based on their **semantic meaning and description**. The assigned severity or exact wording doesn't need to match perfectly.
    *   If multiple predicted points seem relevant to a single ground truth change, choose the predicted point that provides the *most accurate and complete semantic* description of the ground truth change as the primary hit. A ground truth change should only be marked as hit by *one* predicted point at most.
```
- Clean PRs use EVAL_CLEAN_PROMPT ("known to be **clean** … identify … potential false positives").
- Metric [code: `analyze_result`]: `fp_point = change_report['fp_total'] + clean_report['pred_points_total']`. **Every point raised on a clean PR is an FP**, including style suggestions. PR-level P/R uses `identified_as_good` ("LGTM"/"No issues found").
- Retries 3× on invalid JSON. Minor bug: the instruction text says `GT-CHANGE-1` while the validator requires `GT-POINT-n`.
- Judge model: Gemini-2.5-Flash (~$1.57 per full evaluation) [paper].
- Human agreement [paper]: the "~90% agreement" in the abstract does not appear in the body. The body gives hit κ 70.6–86.7 on 100 reports, scale unstated.

**SWE-PRBench judge [code: `eval_harness/judge.py`, JUDGE_PROMPT_VERSION "v1.0"].** One call per PR with diff, human comments and agent comments. Judge GPT-5.2 at temperature 0.
```
- CONFIRMED: The agent comment addresses the same underlying issue as a human
  comment, even if phrased differently, at a different abstraction level, or
  without citing the exact line number. Partial matches count if the core
  concern is the same. Set matched_human_comment_id to the matching human comment.

- PLAUSIBLE: A reasonable observation about the code that has no factual errors,
  but does not match any human comment. The agent may be correct but the human
  reviewers did not raise this point.

- FABRICATED: The comment contains factual errors about what the code does,
  references code that does not exist in the diff, or misidentifies the behavior
  of the code. Not being in ground truth is NOT sufficient for FABRICATED.
```
- Metrics [code: `scorer.py`, `assembler.py`]:
  - `recall = caught/total_human`; `precision = confirmed/total_agent`.
  - **`false_positive_rate` = `hallucination_rate` = FABRICATED/total_agent.** So the leaderboard "FPR" (e.g. Sonnet 4.6 0.227) is a fabrication rate, not 1 − precision.
  - Composite: `0.4·recall + 0.25·precision + 0.15·semantic_alignment + 0.10·actionability + 0.05·efficiency − 0.25·hallucination − 0.15·redundancy − 0.10·plausible_penalty`. It is halved if the judge output fell back, and clamped to [0,1].
  - `plausible_penalty = max(0, plausible/total − 0.7)` when ≥3 comments.
- Failure handling: if the judge JSON fails to parse, every agent comment defaults to PLAUSIBLE and the score is halved. If the agent output fails to parse, FPR is 1.0.
- Agent prompt [code: `runner.py`] says "Aim for 4-6 distinct issues. Return [] if nothing real to flag." This fixed-count instruction shapes precision.
- Cross-judge code: `cross_judge_validation.py` computes Cohen's κ. Paper: κ = 0.75 vs rubric labels; Sonnet-vs-GPT-5.2 78.7%, κ = 0.616 (from earlier notes).

**ReviewBench matcher [code: `scripts/eval/matcher.ts`].** Findings are grouped by file and chunked 10×10.
```
You evaluate whether two sets of code review findings are about the same underlying issues.

All findings are assumed to be correct. A finding can sometimes describe multiple issues.

In your considerations you may consider things like (for each finding):
- What specific underlying issue does the finding describe.
- What would the simplest possible fix be. Ignore any suggestions in the finding, and only consider the underlying issue.
- Where should that fix be implemented. Are there multiple equivalent potential fixes.
- Are other locations relevant to this instance of the issue.

Two findings match if fixing one would fix (or substantially address) the other. They do NOT match if they happen to be at the same location but describe different issues.
```
- "Findings in different files are never compared."
- Many-to-many for recall. For precision "each candidate claims at most one golden finding: the first unclaimed match in golden-set order".
- Unmatched findings go to the Sonnet 5 classifier [code: `scripts/classifier/prompts.ts`, CLASSIFIER_VERSION "3.0.0"]. The classifier is an agent with tool access to the checkout ("Do not guess. Verify."). TP iff "**True** … **Relevant** … **Non-trivial**". FP includes "**Generic / boilerplate** … could the exact same comment be copy-pasted onto a different project's codebase without changing a word?" Also: "Security findings … A security finding is TP only when it identifies a **concrete, exploitable vulnerability**". And: "Scope is NOT a factor in the TP/FP decision."
- Metrics [code: METHODOLOGY §7]:
  - Grounded precision = |M_TP|/|M| (**unmatched findings excluded from the denominator**).
  - Grounded recall = covered G_TP/|G_TP|.
  - Augmented precision = (|M_TP| + |U_TP|)/|C|.
  - Augmented recall = (covered + |U_TP|)/(|G_TP| + |U_TP|), with an explicit warning that the denominator is agent-dependent: "|U_TP| = 100 scores 105/110 ≈ 0.95 — despite identical grounded performance."
- Repeated runs [code §7.7]: "Each candidate evaluation is run three times … The final score … is the arithmetic mean". Duration is reported as the mean of round means ± sd.

**AACR-Bench judge [code: `evaluation/judge.py`, 2026-12-03].**
- Current default is "file-level semantic coverage": one generated comment against all references in the same file. Temperature 0, and the JSON array is read from the last line.
```
Given a Generated Comment and a numbered list of Reference Comments (all from the same file: {file_path}), determine which Reference Comments express the same concern or suggestion as the Generated Comment.

Focus solely on semantic equivalence of the underlying issue — ignore differences in wording, tone, formatting, or exact line numbers. If the Generated Comment addresses the same core problem as a Reference Comment, include that Reference Comment's number.
```
- Legacy (deprecated, still used via `--use-deprecated-score`; likely what older papers such as CIVER used, unverified):
  - Gates `path → side → line(k) → semantic`, one-to-one with global consumption.
  - Pairwise prompt "Determine whether two given review comments express the same concern or suggestion … answer "yes"; otherwise, answer "no"" at **temperature 0.7**.
  - Verdict parsed as true if the reply contains "yes", "similar", "same", "identical" or "equivalent".
  - `docs/metric-migration.md` says one-to-one matching made "both match counts and recall … systematically undercounted".

**CRBugBench rebuild judge [code: `tasks/*/tests/llm_judge.py`].** A panel of gpt-5.5, claude-opus-4.8 and gemini-3.5-flash runs via Copilot CLI.
```
You are judging whether a blind code review caught one specific known defect.
...
Did the review identify THIS SPECIFIC defect: the same faulty behaviour and root
cause, at the right code? Unrelated issues do NOT count. Be strict about
substance and lenient about wording.
...
where "yes" means it clearly flags the same issue at the right location,
"partial" means it touches the right code/area or a related symptom but misses
the actual defect, and "no" means it never mentions this defect.
```
- Strict = yes only; lenient also credits partial. Recall-only: there is no precision.

**PROBE [paper]**: matcher = rule-based prefilter + Gemini 3.5 Flash. Validation: P 98.8% / R 97.6% vs 67 expert matches over 5 runs. Validity panel vs human: 93% agreement, κ = 0.77 on 131 findings. Most configs ran once; Luna ran 10×. Only 57–63% of one run's findings reappear in another; sd of recall 0.48–0.66 pp.

**c-CRAB [code + paper]**: no LLM matcher. Claude Code (Sonnet-4.6) applies the tool's review comments to the patch, and the held-out tests are run. Score = test pass fraction.

### Inferences
- Precision definitions are not interchangeable:
  - ReviewBench "grounded precision" (90–99% on its board) ignores unmatched findings.
  - SWE-PRBench "FPR" counts only fabrications.
  - SWR-Bench counts every comment on a clean PR as an FP.
  - Martian counts every unmatched candidate as an FP.

  When quoting a number, quote its definition with it.
- Judges that also segment the tool output (SWR-Bench, SWE-PRBench, CRBugBench) let the judge choose the denominator. A separate, fixed extraction step (Martian step 2, ReviewBench normalization) is more auditable.
- Restricting matches to the same file (ReviewBench, AACR) and requiring a "single fix fixes both" (ReviewBench matcher, Martian dedup) are the two most transferable rules for a personal judge.

### Gaps
- SWE-PRBench's exact κ sample and the per-judge confusion matrix were not re-read from the paper this round.
- I did not re-run any judge to measure run-to-run judge variance myself.

## Q4. How tools are run on historical PRs: harnesses, cost, leakage controls

### Takeaway
There are two patterns.
- **Replica PR on GitHub:** Martian/Greptile/Augment fork the repo at the base SHA, push both branches, open a PR and let the installed bot review. This is the only way to measure commercial bots as shipped.
- **Headless CLI in a checkout or container:** c-CRAB, AACR, ReviewBench, CRBugBench run `claude -p` or `codex exec`.

Leakage control ranges from strong (ReviewBench network allow-list and frozen minimised repos; CRBugBench and PROBE history pruned to the base) to prompt-only (c-CRAB tells the agent not to look).

### Cited Findings
- **Martian step 0 [code: `offline/code_review_benchmark/step0_fork_prs.py`]**:
  - Clone upstream, fetch the PR, create a **private** repo in the target org named `{config}__{repo}__{tool}__PR{n}__{date}`, push `{base}-forked:{base}` and `pr-{n}`.
  - `disable_actions`, `disable_push_protection` ("to allow pushing test fixtures with token-like strings"), then make it public and open a PR with the original title and body.
  - Claude Code was run interactively per replica repo with `/code-review:code-review --comment` [code: `offline/scripts/claude_clone_and_review.clj`].
  - Inclusion criteria for the public leaderboard: "Roughly at least 600–1,000 reviewed public PRs" and "Attributable reviews". Martian runs the pipeline itself and does not accept submitted results.
- **c-CRAB [code: `run_batch_baselines.py`]**:
  - Claude Code: `claude -p --output-format json --dangerously-skip-permissions --no-session-persistence --model sonnet --system-prompt "<reviewer>" "<prompt>"`.
  - Codex: `codex exec --json --full-auto`.
  - Leakage control is prompt-only: "IMPORTANT: Only review the diff between the merge-base and the head commit above. Do NOT compare against the current main/develop branch — this is a historical PR and the repo has changed since. Do NOT look at any pull request pages or existing review comments."
  - PR-Agent runs with a LocalGitProvider; Devin via its API with a JSON schema. Cost not reported [paper].
- **ReviewBench [code: `AGENT_CONTRACT.md`, `docs/RUNNER.md`]**:
  - One fresh container per PR, with the repo at `/work/repo` at `RB_HEAD` including `.git`.
  - Network: "only the hosts listed in your manifest's egress"; "Uses minimised repositories frozen in time, so history and other branches may be missing"; "there is no network path to the original repository".
  - Costs: the submitter pays agent inference and tuning, and ReviewBench pays the judge for the final run. The judge is Claude Sonnet 5.
- **CRBugBench [code README]**: "A fix task's repository is checked out at the PR's base commit with the change in `/app/pr_to_review.diff` … Later history is pruned, so the fix is never reachable." Agent timeout 1,800 s, verifier 900 s, 2 CPU / 4 GB. Disk is up to 19 GB of history per repo and ~650 GB for all tasks.
- **PROBE [paper]**: "Docker images remove revision history, tags, and branches. Network access and web search are disabled during audits." Bug reports are written without referencing the fix.
  - Cost per full 20-repo run at API prices: GPT-5.6 Luna (medium) $15, DeepSeek V4.1 Flash $73, GPT-5.6 Sol (high) $1,185.
  - Claude Sonnet 5 full harness $421. Merging 10 Luna runs cost $1,007.
- **SWR-Bench [paper]**: Gemini-2.5-Flash PR-Review ≈ $3.68E-03 per PR at n=5 aggregation; Pro single pass $5.86E-03 per PR. Judge ≈ $1.57 per full 1,000-PR evaluation.
- **SWE-PRBench**: frozen pre-built contexts (config A/B/C at ~2.0k/2.2k/2.5k tokens) remove tool-use variance entirely. This is a model eval, not an agent eval [HF card].
- **Martian online** is leakage-free by design, because PRs are fresh. The price is the inability to run two tools on the same PR [code: `methodology/summary.md`].

### Inferences
- For a personal harness on your own repo, the CRBugBench/PROBE pattern is the right default: check out the base, provide the diff as a file, prune later history (`git clone --single-branch` at the base, or a `git replace`/filter), and block network. Prompt-only instructions not to peek are not a control.
- The replica-PR pattern is needed only to compare against GitHub-app bots. It costs one repo per (PR × tool).

### Gaps
- No harness reported per-PR cost for Claude Code or Codex runs. A cost/latency figure for `claude -p` review on a mid-size PR would need your own measurement.

## Q5. Contested numbers verified from data and READMEs

### Takeaway
- **Martian offline:** the published board is Opus-4.5-judge, Core profile, F2. Its leader changed from cubic-v2 to qodo-extended-v2 after the 2026-08 golden-set rewrite, not after new tool runs.
- **Martian online:** the #1 changes week to week (Cubic 65.5 F1 on Oct 5; Greptile 65.1 F1 on Dec 1).
- **SWR-Bench:** the headline 19.38 F1 is not the table maximum (GPT-5 20.85; Pro self-aggregated 23.84).
- **CIVER:** the "77%" claim does not match any table quantity.
- **ReviewBench:** grounded precision sits at 90–99% for every tool because unmatched findings are excluded.

### Cited Findings
- **Martian offline, reproduced [data: `offline/results/anthropic_claude-opus-4-5-20251101/evaluations.json`, Core, β=2]**: qodo-extended-v2 F2 65.1 (P 67.1 / R 64.6), cubic-v2 64.9 (61.5/65.8), augment 64.0 (59.5/65.2), qodo-v2 60.6 (55.4/62.0), copilot-v2 58.0 (38.5/66.5).
  - This matches the press description "Qodo Deep ranks first, followed by Cubic and Augment, while GitHub Copilot sits fifth with a 58% F2 score" ([search summary of The New Stack](https://thenewstack.io/github-reviewbench-code-review/); article body not fetchable).
  - Further down (Opus, Core F1): greptile-v4-1 51.1, claude-code 47.2, coderabbit 42.2 (P 32.6 / R 59.5), greptile-v5 42.1, copilot (v1) 30.5, graphite 14.1 (R 7.6).
  - Note **greptile-v5 scores below greptile-v4-1**. Hidden from the dashboard [code `_HIDDEN_TOOLS`]: original `greptile`, `qodo`, `codeant`, `propel`, `gemini`, `kodus` and the `mra-*` Martian research agents.
- **Board history (all-golden micro F1, Opus judge, from git history of `evaluations.json`)** [data]:
  - 2026-03-11: augment 53.8 (P 47.0), mra-a 53.7, codeant 51.7.
  - 2026-03-19 → 2026-06-25: cubic-v2 61.8 leads.
  - 2026-08-05, after the golden rewrite and re-judge: qodo-extended-v2 64.4, cubic-v2 62.4, augment 61.5. Augment's precision jumped from 47.5 to 60.7 with no new Augment run.
- **Martian online snapshots [vendor/third-party]**:
  - Oct 5, 2026, last-month view, "Across 17,466 scored PRs": Cubic 65.5 F1 (P 72.4 / R 59.8, n=1,551), Greptile 62.3 (80.5/50.8, n=1,564), Copilot 61.5, Claude 61.3, CodeRabbit 61.0 (n=2,084), Devin 60.7, Macroscope 60.0, Qodo 58.4 (n=2,434), Cursor 57.4 ([aicodereviews.io](https://www.aicodereviews.io/blog/martians-code-review-bench-the-1-claim-rots-in-months/)).
  - Dec 1, 2026 per Greptile: Greptile 65.1 (P 84.3 / R 53.0), Cubic 63.6, Kody AI 62.3, CodeRabbit 60.8, Claude 60.3 ([Greptile](https://www.greptile.com/content-library/greptile-martian-code-review-benchmark)).
  - Earlier claims: CodeRabbit 51.2 F1 (Mar 2026) and Greptile 60.8 (Jul 2026), per aicodereviews.io.
  - The paper's own Table 5 (Mar 20–Apr 20, engaged+capped): Cubic F1 .580, CodeRabbit .525, Gemini .524, Sourcery .520, Claude .516, Greptile .494, Qodo .461 ([arXiv 2611.26942](https://arxiv.org/html/2611.26942)). Its Table 2 gives Qodo F1 53.0 (rank 2) for the same window, an unreconciled conflict.
  - The live site (codereview.withmartian.com) is client-rendered. Its `/api/leaderboard` route returned the HTML shell to curl, so I could not pull live numbers myself.
- **SWR-Bench [paper v2 Table 4/8]**:
  - Best in the main table: PR-Review + Gemini-2.5-Pro P 16.65 / R 23.18 / **F1 19.38**. Table 8 has GPT-5 PR-Review F1 **20.85** (P 14.69 / R 35.93), which contradicts the text's "highest ~19%".
  - Self-aggregation: Flash n=10 F1 21.91 (+43.67% relative, ≈ +6.7 points); Pro n=5 F1 23.84.
  - Earlier notes quoted "Gemini-2.5-Pro P 8.02 / R 21.29 / F1 11.65", which matches the LLM-Review row (11.65), not PR-Review.
- **CIVER [paper arXiv 2610.36010]**: the abstract says "CIVER correctly identifies 77% of genuine defects", but the introduction calls it "77% accuracy in distinguishing defective code from its repaired counterpart". No table holds 0.77 for that quantity (PairAcc tables show 0.84/0.88/0.89).
  - The only 0.77 is **AACR-Bench precision** (Table 8): CIVER P 0.77 / R 0.57 / F1 0.65 / AUROC 0.60 / FP-per-PR 1.65, vs frozen reviewer 0.72/0.58/0.64/0.57/2.14.
  - The paper does not state the AACR metric version or judge, and reports no seeds or variance. "Outperforming all baselines" is contradicted by recall (0.57 < 0.59 Self-Reflection).
- **c-CRAB [paper Table 5]**: Claude Code 32.1% (1,336 comments, 7.3/PR), Devin 24.8%, PR-Agent 23.1%, Codex 20.1% (1.8/PR). Union 97/234 = 41.5%. Repo count is 67 in Table 4 vs 56 in Threats.
- **ReviewBench board [vendor: review-bench.ai, read 2026-12-05; default = grounded F1 on high-severity]**:
  - OhMyBug 83.0 (P 92.0 / R 75.6), intent-review-agent 82.2, Copilot code review·Max 75.7 (P 96.8 / R 62.2), Laude RevEngine (Opus 5.5) 73.3, Codex GPT-5.6 Sol·Max 70.2, Qodo 68.3, Devin 66.1, Cursor 60.9, Cubic 35.8, **Greptile 33.4 (R 20.2, dated 2026-06-16)**.
  - Greptile is last here while topping Martian online. Its ReviewBench entry is the oldest on the board.
- **SWE-PRBench [code README]**: Haiku 4.5 0.153 overall, Sonnet 4.6 0.152, DeepSeek V3 0.150 … Llama 3.3 0.079. DR_A ≤ 0.312. "FPR" = fabrication rate (Q3).
- **PROBE [site]**: top config DeepSeek V4.1 Flash (high) F1 10.5% (P 8.1 / R 15.2). "the strongest single configuration recovers only 20.8% of maintainer-fixed bugs" ([probebench.com](https://probebench.com)).

### Inferences
- The same vendor can be top on one board and bottom on another (Greptile: Martian online #1 Dec 2026, ReviewBench last). This shows the boards measure different constructs and snapshots. It is not evidence of quality.
- The Martian offline numbers moved several points from gold-set edits alone. Any personal golden set needs versioning, and a re-score of all prior runs whenever it changes.

### Gaps
- The live Martian online leaderboard on 2026-12-05 could not be read directly (client-side rendering). Dec 1 figures come from Greptile's page.
- The New Stack article body (Copilot vs ReviewBench) could not be fetched.

## Q6. Human-review primaries (Votta 1993, Porter/Siy/Votta, CodeFlow) and vendor eval descriptions

### Takeaway
- **Votta 1993:** the full text could not be reached (ACM DL and Semantic Scholar returned 403). The "meeting gain ≈ 4–5%" figure comes only from co-authored secondary sources, which also disagree on sample size (13 vs 50 design inspections).
- **Porter et al. 1997:** the controlled 5ESS experiment is fully verified: 88 inspections, team size 1/2/4, and **30% meeting gain**.
- **CodeFlow:** the origin is documented. It began in January 2009 as a Microsoft Garage project and had 28,000 users by January 2012.
- **Vendor evals:** most are recall-style or behavioural ("resolution rate", "addressed"). Their datasets and judges are mostly unpublished.

### Cited Findings
**Inspections**
- Votta 1993, abstract (primary, via Crossref, [DOI 10.1145/167049.167070](https://api.crossref.org/works/10.1145/167049.167070)): "these inspection meetings are not as beneficial as managers and developers think they are. Even worse, they cost much more in terms of products development interval and developer's time than anyone realizes." The abstract contains no numbers.
- Secondary: Porter, Siy, Toman, Votta, TSE 1997: "In an industrial case study of 50 design inspections, Votta [23] found far lower meeting gain rates (about 5 percent)" ([PDF](https://users.ece.utexas.edu/~perry/education/SE-Intro/porter-tse23.pdf)).
- Secondary, contradicting the sample size: the Porter/Siy/Votta review draft (1995) gives "a case study of 13 design inspections at AT&T … average meeting gain rate … ≈5%". Its Fig. 3 caption reads "The average synergy rate is about 4% … for these 13 inspections" ([PDF](https://cs.uwaterloo.ca/~dberry/ATES/Slides/PorterSiyVottaDraft.pdf)).
- The "20% of interval wasted due to scheduling" figure attributed to Votta is found only in Bacchelli & Bird 2013 (secondary) ([PDF](https://web.eecs.umich.edu/~weimerw/2018-481/readings/codereview.pdf)).
- Porter, Siy, Toman, Votta, TSE 23(6) 1997 (primary) ([PDF](https://users.ece.utexas.edu/~perry/education/SE-Intro/porter-tse23.pdf)):
  - "88 code inspections" between June 1994 and December 1995, on a 5ESS compiler of 55K new lines of C++.
  - Reviewers (1, 2 or 4) were drawn from a pool of 11.
  - "Across all inspections, 30 percent of all defects discovered are meeting gains" (median 30%, 130 collection meetings).
  - "an average of 26 percent of the issues are suppressed" at meetings, and "only 13 percent of all" reviewer issues are true defects.
  - "no difference between two- and four-person inspections, but both performed better than one-person inspections."
  - Median interval 21 working days; median effort 22 person-hours/KNCSL.
- Porter, Siy, Mockus, Votta, TOSEM 1998, abstract: "better defect detection techniques, not better process structures, are the key to improving inspection effectiveness".
  - Preprint: the defect model "explains ≈50% of the variance", and team size was "not significant (p = 0.6)" ([UMD TR](https://api.drum.lib.umd.edu/server/api/core/bitstreams/461cbc67-0adc-4321-a0e4-ed28e5d75c65/content)).
  - Porter's page says process structure explained "only 2%" ([page](https://www.cs.umd.edu/~aporter/html/inputs.html)).

**CodeFlow**
- Microsoft News Center, "A Bar, an Idea, and a Garage: The Story of CodeFlow", 2012-01-05 ([Wayback](http://web.archive.org/web/20250430151203/https://news.microsoft.com/2012/01/05/a-bar-an-idea-and-a-garage-the-story-of-codeflow/)):
  - It started "in January 2009" with Clark Roberts and Mike Cook (later joined by Victor Boctor).
  - "used by 28,000 developers across Microsoft"; "Over one 18-month period … more than 2 million code reviews".
- Bacchelli & Bird ICSE 2013: "over 40,000 developers used it so far".
- Bird, Carnahan, Greiler, MSR 2015: "100k to 150k code reviews every month, and 4.9 million code reviews to date" ([PDF](https://cabird.com/pdfs/bird2015cfa.pdf)).

**Vendor and lab eval descriptions**
- **Greptile (Jul 2025)** ([page](https://www.greptile.com/benchmarks)):
  - Rule: "Caught = an explicit line-level PR comment that points to the faulty code and explains the impact. Summary-only mentions do not count". FPs are ignored.
  - Catch rates: Greptile 82%, Bugbot 58%, Copilot 52%, CodeRabbit 44%, Graphite 6%.
  - Matching was manual.
- **Augment (Dec 2025)** ([blog](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results); [golden_comments](https://github.com/ai-code-review-evaluations/golden_comments)):
  - "We compare two comments simply by asking an LLM if the they refer to the same underlying issue". "we count low-severity comments as neither true-positives, false negatives nor false-positives."
  - P/R/F: Augment 65/55/59, Bugbot 60/41/49, Greptile 45/45/45, Codex 68/29/41, CodeRabbit 36/43/39, Claude Code 23/51/31, Copilot 20/34/25.
- **Factory Review Droid** ([repo](https://github.com/droid-code-review-evals/review-droid-benchmark)): judge `claude-opus-4-6`, which asks "Does the reviewer's comment match ANY of the golden comments? Two comments "match" if they describe the same bug/issue". The v3 golden set adds 31 Droid-found bugs. Droid then scores P 96.8 / R 57.0 with TP+FN = 158, not 167. This is self-favouring.
- **Qodo (Feb 2026)** ([blog](https://www.qodo.ai/blog/how-we-built-a-real-world-benchmark-for-ai-code-review/)):
  - Defects are injected into merged PRs (merged "without subsequent reverts or immediate followup fix commits"). Rules are committed as AGENTS.md.
  - A hit requires both correct description and correct "file and line number" localisation.
  - F1: Qodo Exhaustive 60.1, Augment 44.1, Copilot 42.8, Cursor 39.3, Greptile 39.0, Codex 37.6, CodeRabbit 28.0, Sentry 23.7.
- **Cursor Bugbot** ([building-bugbot](https://cursor.com/blog/building-bugbot), Jan 2026): "resolution rate. It uses AI to determine, at PR merge time, which bugs were actually resolved by the author in the final code". The rate went from 52% to over 70%.
  - Cross-vendor resolution rates (Apr 2026, public repos): Bugbot 78.13% (n=50,310), Greptile 63.49%, CodeRabbit 48.96%, Copilot 46.69%, Codex 45.07% ([bugbot-learning](https://cursor.com/blog/bugbot-learning)).
  - The internal "BugBench" is not public.
- **Sentry** ([blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs), Dec 2025): "Each dataset item specifies an existing PR and what the expected bug(s) are (can also be no bug)". The set is about 70 curated items in Langfuse. Production context is snapshotted to SQLite and tool calls are mocked to avoid leakage. No numbers are given.
- **Anthropic Code Review** ([blog](https://claude.com/blog/code-review), Mar 2026): "16% of PRs got substantive review comments. Now 54% do"; ">1,000 lines changed, 84% get findings, averaging 7.5 issues"; "less than 1% of findings are marked incorrect"; "$15–25" per review.
  - The definitions behind these numbers are not given. [anthropics/claude-code-security-review](https://github.com/anthropics/claude-code-security-review) `claudecode/evals/` runs on a single PR only and has no labelled set.
- **OpenAI** ([scaling code verification](https://openai.com/safety-alignment/scaling-code-verification/), Dec 2025): "authors address it with a code change in 52.7% of cases"; "over 80% of comment reactions being positive". The internal P/R chart uses "previously identified issues", and the page notes "the test set only includes issues humans have already identified."

### Inferences
- The industrial numbers agree that meetings add few defects (Votta ~5%) or a moderate share (Porter 30%). They also agree that two reviewers ≈ four reviewers. Process structure matters less than detection technique. That supports investing in the detector (the harness) over orchestration ceremony.
- Vendor evals split into **recall on traced bugs** (Greptile, Kodus, CRBugBench) and **behavioural acceptance** (Cursor resolution rate, OpenAI "addressed", Martian online). A personal harness can afford both: a small traced-bug set for recall and an "addressed" log for precision.

### Gaps
- The full text of Votta 1993 was not obtained. The sample size (13 vs 50) and the 20% scheduling figure remain unverified at the primary source.
- Judge prompts for Augment, Qodo, Cursor and OpenAI are unpublished.

## Q7. Practical recipe: smallest credible eval for a personal or team review harness

### Takeaway
Start with 30–50 PRs from your own history, each with a **known, linked, later-fixed defect**. Add 10–20 clean PRs (no fix linked within ~6 months). Use a separate candidate-extraction step and a pairwise "same underlying issue, a single fix fixes both" judge restricted to the same file. Route unmatched findings to a verifying classifier or to a person. Report grounded recall, plain precision and augmented precision with the judge pinned. Run each configuration 3 times.

This mirrors what the public sets actually ship: Greptile/Martian/Augment use 50 PRs, ReviewBench's test set is 25, Kodus uses 30, and ReviewBench runs 3×. Below that size, CIs are too wide to separate configurations that differ by under ~10 points.

### Cited Findings (basis for each recipe step)
- Size: Greptile/Augment/Martian offline = 50 PRs / 145–173 golden comments; Kodus = 30 PRs / 236 bugs; ReviewBench test = 25 PRs / 342 findings (see Q1). CodeReviewBench's own paper calls 50 PRs "small" and notes "known incompleteness" ([arXiv 2611.26942](https://arxiv.org/html/2611.26942)).
- Picking PRs from fixes: Greptile "10 real bug-fix PRs were traced back to the commits that introduced the bugs" ([Greptile](https://www.greptile.com/benchmarks)). CRBugBench uses `inducing_pr`/`fix_pr` pairs with `szz_confidence` and `blamed_line_share` ([code](https://github.com/malusamayo/CRBugBench)). SWR-Bench uses SZZ to drop "clean" PRs later implicated by a fix ([code](https://github.com/ZZR0/SWRench)). PROBE warns that issue links alone give "small and biased datasets" and supplements them with LLM classification of all commits ([arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)).
- Clean PRs as an FP probe: SWR-Bench's 500 clean PRs count any comment as an FP ([code](https://github.com/ZZR0/SWRench)). Qodo selects PRs merged "without subsequent reverts or immediate followup fix commits" ([Qodo](https://www.qodo.ai/blog/how-we-built-a-real-world-benchmark-for-ai-code-review/)).
- Snapshot and leakage: check out the base, provide the diff as a file, prune later history (CRBugBench: "Later history is pruned, so the fix is never reachable"), and block network (ReviewBench egress allow-list; PROBE strips history and disables web search).
- Extraction, dedup and matching prompts to copy: Martian step 2 / 2.5 / 3 and the ReviewBench matcher (Q3, quoted).
- Incomplete gold: ReviewBench's classifier for unmatched findings, with augmented precision (Q3). Martian's matched-excluded category profiles.
- Judge validation targets in the literature: matcher P/R ≈ 98% vs experts over 5 runs (PROBE); κ ≈ 0.7–0.86 (Martian online, SWE-PRBench). Martian's offline judge was "not formally calibrated" ([methodology/full.md](https://github.com/withmartian/code-review-benchmark)).
- Repeated runs: ReviewBench takes the mean of 3 runs. Only 57–63% of findings recur across runs (PROBE). Self-aggregation over 5–10 runs adds roughly 4–7 F1 points (SWR-Bench).

### Inferences (the recipe; my synthesis, not from any one repo)
1. **Mine candidates** from your repos (assuming squash-merge or PR-linked history):
   - `git log --grep -iE '^(Fixes|Closes|Resolves):|fix(es)? #|This reverts commit'` plus `Revert "…"` commits.
   - For each fix, `git blame -w -C` the deleted or modified lines at `fix^` to find the inducing commit, then map it to its PR.
   - Keep pairs where ≥50% of blamed lines map to one PR (CRBugBench's `blamed_line_share`), the inducing PR has under ~1,500 changed lines, and the fix came after merge, not inside the PR.
   - Hand-verify each pair in ~5 minutes: is it truly introduced by that PR? Write a 1–3 sentence golden comment with file, severity and category, without referencing the fix.
   - Target 30–50 bug PRs across your main languages, plus 10–20 clean PRs (no linked fix or revert within 6 months, SZZ-clean) to measure noise.
2. **Augment the gold once:** run 2–3 strong reviewers on all PRs, have a person (or a tool-using classifier like ReviewBench's) label the union TP/FP, and add confirmed TPs to gold as `source: llm`. Version the gold file and re-score every past run whenever it changes, since Martian's leader flipped on a gold edit alone.
3. **Run** each configuration headless in a base-SHA checkout with history pruned and network off (`claude -p --output-format json`, `codex exec --json`). Require JSON findings `{file, line_start, line_end, severity, category, message}`. Log tokens, cost and wall time.
4. **Judge template** (adapted from ReviewBench matcher + Martian judge; pairwise within the same file, temperature 0, a different model family from the reviewer):
   ```
   You compare one candidate code-review finding with one golden issue from the same file.
   Golden issue: {file}:{lines} [{severity}/{category}] {golden}
   Candidate finding: {file}:{lines} {candidate}
   Decide whether they describe the SAME underlying issue: fixing one would fix (or substantially
   address) the other. Different wording or line numbers are fine. Same location but a different
   problem is NOT a match. A vaguer candidate that names the right code and the right failure mode
   counts as a partial match.
   Return JSON: {"reasoning": "...", "match": "yes|partial|no", "confidence": 0.0-1.0}
   ```
   For unmatched findings, a second verifier prompt: "Is this finding true at this SHA (verify by reading code), relevant, and non-trivial (not copy-pastable to another repo)? TP/FP + severity." Spot-check 30–50 verdicts by hand. Report your own agreement rate, and do not change the judge until agreement is ≥ ~85% (κ ≥ ~0.7).
5. **Metrics to report** per configuration, as the mean ± sd over 3 runs:
   - recall on gold (strict yes, plus lenient incl. partial), split by severity (high+critical separately);
   - plain precision = matched ÷ all candidates after dedup;
   - augmented precision = (matched + verified-TP unmatched) ÷ all;
   - findings per PR and FP-per-PR on clean PRs;
   - cost and latency per PR.

   Use F1 or F2 only as a summary. Martian's online and offline F1 rankings correlated at ρ = −0.05, so do not optimise one composite.
6. **Repeated runs:** 3 runs per configuration for ranking (ReviewBench). When deciding to adopt multi-run aggregation, also report the union and intersection of 3–5 runs (PROBE, SWR-Bench).
7. **Comparing two configs:** compare per-PR paired differences (sign test or bootstrap over PRs). With ~40 PRs, treat recall differences under ~10 points as noise unless they are consistent across the 3 runs.

### Gaps
- No public study gives a power analysis for review benchmarks. The "~10-point" noise floor at 40 PRs is my estimate from binomial variance (√(0.25/150 gold items) ≈ 4 pp sd) and run-to-run overlap, not a cited figure.
- Squash-vs-merge workflows and monorepo PR mapping change how reliable blame-based tracing is. I found no published accuracy figure for SZZ on team-sized private repos.
