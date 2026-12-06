# Gap research: more AI code review systems (as of December 2026)

Scope note: this round excludes Google (prior work), Meta MetaMateCR, Microsoft/GitHub Copilot review (except the instruction-file question), Uber uReview, ByteDance BitsAI-CR, Cursor Bugbot, CodeRabbit, Greptile, Graphite and Qodo PR-Agent, which an earlier round covered. Tags: [vendor claim] = number self-reported by the vendor or company about its own system; [snippet only] = seen only in a search-result summary, primary page not fetched; [unverified] = secondary source only.

## Q1. Sentry Seer AI Code Review (bug prediction using production error context)

### Takeaway
Sentry's reviewer (Dec 2025 engineering post) is a filter, then draft at most 3 hypotheses, then one verifier agent per hypothesis, then aggregate pipeline. Verifiers can query Sentry production issues (by keyword, error type, or file/function stack-trace overlap). Noise control combines a 0-1 confidence/severity score with an embedding filter against past downvoted comments. Its eval harness snapshots Sentry data to each PR's timestamp, which prevents leakage. No precision or recall numbers are published.

### Cited Findings
- Published 2025-12-18 by Giovanni Guidini, Kush Dubey, Suejung Shin and Jerry Feng: "Building a code review system that uses prod data to predict bugs." — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Stage 1, filtering.** PRs with 5 or fewer changed files are sent whole. For larger PRs, an LLM narrows the set to the most error-prone files and drops test and doc changes. — [Sentry blog, 2025-12-18](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Stage 2, predicting.** A drafting agent writes an initial analysis split into **at most 3 bug hypotheses**. One verify agent per hypothesis runs concurrently with access to Sentry tools. A final agent aggregates the results into verified predictions. Sentry credits the one-hypothesis-per-verifier focus for keeping signal-to-noise high. — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Stage 3, packaging.** Suggestions are aggregated, filtered, parsed into comments and posted. — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Context inputs:**
  - The diff, PR description and commit messages.
  - Sentry historical data for the repo.
  - Code search and web search tools.
  - Per-repo "memories" learned across PRs (for example, "tests for this repository use pytest assertions").
  
  — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Sentry tools available to verifiers.** They can fetch issues by keyword, by error type (for example KeyError), or by file and function name based on stack-trace overlap. Results return the issue ID, title, message, location and Seer summary. Agents then "click into" event details (stack traces, variable values, Seer root-cause analysis) only when relevant. Comments link to the Sentry issues they relied on. — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **False-positive controls:**
  - Every suggestion gets a confidence/severity score from 0.000 to 1.000, where 1.000 means a guaranteed production crash. Low scores are discarded.
  - New suggestions are compared by embedding cosine similarity against past suggestions that teams downvoted with 👎, and close matches are filtered out.
  
  — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Evaluation:**
  - Known buggy and safe PRs run periodically to track performance and cost and to catch regressions from prompt, model, context or architecture changes.
  - Sentry data is snapshotted up to each PR's timestamp, sanitized, and indexed into a SQLite file kept in cloud storage. It is served through mocked tools, which prevents post-PR data leakage and nondeterminism.
  - Datasets live in Langfuse: `bug-prediction` (about 70 manually curated items, used for reporting scores) and `bug-prediction-performance-issues`.
  
  — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Results.** Precision, recall and accuracy "consistently improved over time", but **no numbers are given**. Models, cost and latency are not disclosed. — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Operational facts (docs, as of Dec 2026 search):**
  - Runs only on GitHub.
  - Runs once when a PR is marked ready for review; otherwise it runs only when triggered by a comment.
  - Requires the Seer by Sentry app and the Sentry GitHub integration.
  - Only file names, diffs and PR descriptions are sent to the AI provider.
  
  [snippet only] — [Sentry docs](https://docs.sentry.io/product/ai-in-sentry/seer/ai-code-review/)
- **Pricing.** The product page listed $40 per active contributor per month. [snippet only] — [Sentry product page](https://sentry.io/product/ai-code-review)
- **Launch coverage.** Help Net Security covered the AI code review launch on 2025-09-24. — [Help Net Security](https://www.helpnetsecurity.com/2025/09/24/sentry-ai-code-review/)

### Inferences
- Several ideas are novel relative to the common pipeline:
  - The verifier's evidence comes from **runtime and production telemetry**, not only code.
  - Eval context is **time-travel mocked** to prevent leakage, which applies to any harness whose context source changes over time (issue trackers, CI history).
  - The **hard cap of 3 hypotheses** acts as a precision budget at generation time.
- Downvote-embedding suppression works the same way as Ellipsis's similar-comment feedback search (below).

### Gaps
- No precision, recall, addressed-rate, model, cost or latency numbers are published.
- The 70-item eval set is small, and its composition is not disclosed.

## Q2. Devin Review (Cognition)

### Takeaway
Devin Review launched 2026-01-21. It is mainly a **diff-comprehension UI**: it groups logically connected hunks, orders them and explains each, and detects moves and renames. It adds a bug catcher with a severity color code, inline "Ask Devin" chat, and a `REVIEW.md` instruction file. Cognition has disclosed no architecture, false-positive mechanism or evaluation numbers.

### Cited Findings
- **Launch.** "Devin Review: AI to Stop Slop" was published 2026-01-21. Its thesis is that review, not generation, is now the bottleneck. — [Cognition blog](https://cognition.com/blog/devin-review)
- **Diff comprehension.** The post says it "analyzes your code, groups together changes that are logically connected, orders the hunks of code, and explains each hunk." It detects moved or renamed code instead of showing it as a full delete plus write. — [Cognition blog, 2026-01-21](https://cognition.com/blog/devin-review)
- **Entry points:**
  - app.devin.ai/review.
  - A URL swap from github.com to devinreview for public PRs, with no login.
  - `npx devin-review {pr-link}`.
  - Free during early release.
  
  — [Cognition blog](https://cognition.com/blog/devin-review)
- **Bug catcher severity (launch post).** Red means probable bug, yellow means warning, gray means FYI. Flags can be copied, dismissed or discussed. — [Cognition blog](https://cognition.com/blog/devin-review)
- **Severity in current docs (Dec 2026):**
  - Bugs: red (severe) or orange (less severe).
  - Security: "Critical" (high-confidence vulnerabilities to fix before merge) or "Warning".
  - Enterprise "flags": Investigate or Informational.
  - Custom reviewers: Severe, Moderate or Info.
  - No numeric confidence score is documented.
  
  — [Devin docs](https://docs.devin.ai/work-with-devin/devin-review)
- **Instruction files.**
  - Devin reads `**/REVIEW.md`, `**/AGENTS.md`, `**/CLAUDE.md`, `**/CONTRIBUTING.md`, `.cursorrules`, `.coderabbit.yaml` and others as review context.
  - `REVIEW.md` is "a dedicated instruction file for Devin Review" and can sit at any directory level, scoping its rules to that subtree.
  - Context files do not produce their own findings. A "custom reviewer" is needed for named checks with separately attributed findings.
  - Extra context globs are set in Settings > Review > Context. "Managed instructions" are in Beta.
  
  — [Devin docs](https://docs.devin.ai/work-with-devin/devin-review)
- **Triggers and controls:**
  - Auto-review starts on "PR is created" (including drafts) or "PR is ready". Cadence is "Only once" or "Every push", and the latter needs the full usage tier.
  - Review is skipped while merge conflicts exist.
  - Effort is Normal or Ultra.
  - A CI check can pass on completion, on resolved threads, or on no findings.
  - A per-PR spend cap in ACUs or dollars acts as a soft block.
  - Size pills run from XS (≤2.25 ACUs) to XL (>18 ACUs).
  - `linguist-generated` in `.gitattributes` excludes files from the diff-size limit.
  - An Autoapprover is in Beta.
  
  — [Devin docs](https://docs.devin.ai/work-with-devin/devin-review)
- **Autofix loop.** A 2026-02-10 post says Devin autofixes review comments from Devin Review and other bots. [snippet only] — [Cognition blog](https://cognition.ai/blog/closing-the-agent-loop-devin-autofixes-review-comments)

### Inferences
- Devin Review's distinctive idea is **review as a reading-order and explanation problem**: hunk grouping and ordering plus move detection, rather than only comment generation.
- The **per-PR compute budget** (ACU pills, spend caps, Normal/Ultra effort) makes cost an explicit, user-visible review parameter.
- Reading other tools' config files (`.coderabbit.yaml`, `.cursorrules`) is a pragmatic way to reuse existing instructions.

### Gaps
- No architecture, model, false-positive filtering or evaluation numbers are disclosed.
- The diff-size limit value is not documented.

## Q3. Ellipsis and Sourcery

### Takeaway
Ellipsis (Jan 2025 write-up by co-founder Nick Bradford) describes the most detailed vendor pipeline in this round:
- Parallel comment generators, one of which checks customer custom rules.
- A filter chain: per-customer confidence threshold, then dedupe, then an evidence-based hallucination check.
- Feedback handled by embedding search over past rated comments instead of fine-tuning.
- Small benchmarks of about 30 examples per agent, with LLM-as-judge.

Sourcery documents path-scoped natural-language review rules (≤3,000 characters each) that apply only to changed lines. Its internals are undisclosed.

### Cited Findings
- **Ellipsis source.** N. Bradford, "Lessons from 27 months building LLM coding agents", 2025-01-30. — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis infrastructure.**
  - GitHub webhooks go through Hookdeck to FastAPI, then a Hatchet workflow queue.
  - Reviews run on PR open or ready; the workflow clones the repo.
  - "latency is not nearly as big of a concern as accuracy."
  
  — [Substack, 2025-01-30](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis generators.**
  - "dozens of smaller agents that can be independently benchmarked and optimized."
  - Multiple comment generators run in parallel. One checks customer custom-rule violations and another looks for duplicated code.
  - Generators mix GPT-4o and Sonnet-3.6 and attach Evidence (links to code snippets).
  
  — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis filter pipeline.**
  - Confidence above a **per-customer threshold**, then dedupe, then a hallucination ("logical correctness") check that uses the attached Evidence.
  - It also fixes line numbers and suggestion blocks.
  - Filtered comments and their reasoning are kept in the output so users can see what was suppressed.
  - Described as "significantly" reducing false positives, but no number is given. [vendor claim]
  
  — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis feedback.** Thumbs up/down plus text explanations feed an embedding search over similar past comments. The author prefers this to per-customer fine-tuning. — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis code search.**
  - Keyword plus vector search over tree-sitter chunks and per-file LLM summaries, with an LLM binary relevance classifier after retrieval ("the relative ranking is basically irrelevant").
  - Turbopuffer stores vectors, with chunk SHAs as IDs for incremental re-embedding.
  - An LSP container (Lsproxy on Modal) provides go-to-definition and find-references, with fuzzy symbol matching.
  
  — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Ellipsis evaluation.**
  - Mini-benchmarks of about 30 examples, hand-built or LLM-augmented.
  - LLM-as-judge with chain of thought for review and search.
  - An "Agent Trajectory Auditor", where o1 "shines", localizes failures.
  - A DynamoDB cache for LLM and vector calls.
  - Rule of thumb: hallucinations rise "when more than half the context is filled."
  
  — [Substack](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Sourcery review rules (docs, Dec 2026).**
  - Configured in the dashboard (Review Settings > Review rules); previously called "custom rules"; available on all plans.
  - Fields: path glob(s) and free-form rule text of **up to 3,000 characters**.
  - A rule is checked against every changed file matching its globs and "only looks at the lines the pull request changes."
  - A violation posts an inline comment that quotes the rule.
  - Rules add checks but do not suppress normal findings, and they do not affect the security scanners.
  - Sourcery also reviews against conventions in `CLAUDE.md` and `AGENTS.md`.
  - Comment reactions shape later reviews.
  
  — [Sourcery docs](https://docs.sourcery.ai/reviews/review-rules/)
- **Sourcery legacy rules.** The older `.sourcery.yaml` rules (`id`, `description`, `pattern`, optional `replacement`, with rule tests) are AST-pattern refactoring rules for the IDE and CLI, separate from AI review rules. [snippet only] — [Sourcery docs](https://docs.sourcery.ai/Coding-Assistant/Tutorials/Custom-Rules/)

### Inferences
- Ellipsis's **evidence-carrying comments** (generators must cite snippets that a later filter checks) are a concrete verify-step design that is cheaper than re-running a full agent.
- Its **per-customer confidence threshold** is a tunable precision knob.
- Sourcery's restriction of rules to changed lines is a simple, effective guard against rule-driven noise on untouched code.

### Gaps
- Neither Ellipsis nor Sourcery publishes precision, false-positive or addressed-rate numbers.
- Sourcery's "Anatomy of a review" page (internal architecture) was not fetched.

## Q4. Company engineering write-ups with real pipeline details and numbers

### Takeaway
The richest new write-ups:
- **Atlassian RovoDev**: ICSE-SEIP 2026, a year-long online evaluation with a ModernBERT actionability gate.
- **Cloudflare**: April 2026, a coordinator plus up to 7 specialist agents, with full cost, latency and volume numbers.
- **Datadog BewAIre**: Oct 2025, a malicious-PR classifier whose false-positive rate fell from >10% to 0.03%.
- **Kuaishou-affiliated defect-focused CR**: May 2025, code slicing plus multi-role scoring.
- **Ericsson**: ICSME 2025.
- **Mozilla/Ubisoft RevMate**: user study.

No Tencent or Alibaba 2025-2026 deployment paper was found. Faire, Shopify, Linear, Stripe, Airbnb, LinkedIn and Dropbox write-ups were not found in this round.

### Cited Findings

#### Atlassian RovoDev Code Reviewer (arXiv 2601.01129, submitted 2026-01-03, ICSE 2026 SEIP)
- **Pipeline.**
  - Triggered on PR creation. It clones the repo and gathers the diff, PR title and description, and **linked Jira issues**.
  - Claude 3.5 Sonnet, used zero-shot with no fine-tuning, generates comments.
  - Comments then pass two quality checks before being posted to Bitbucket.
  
  — [arXiv 2601.01129](https://arxiv.org/html/2601.01129v2)
- **Quality checks.**
  - (1) Factual correctness: an LLM-as-judge (gpt-4o-mini) gives a binary True/False.
  - (2) Actionability: a **ModernBERT "Comment Quality Gate"** fine-tuned on about 5 months of more than 50,000 RovoDev comments, labeled by whether they led to code resolution.
  
  — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Prompt.** It contains a persona, task definition, chain of thought and Atlassian review guidelines. The paper describes no separate customer custom-rule mechanism. — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Offline eval.**
  - 2,068 code changes with 2,894 human comments across 1,468 PRs.
  - A comment aligns when it has the same file, falls within ±10 lines, and gets a judge similarity of at least 3 out of 4.
  - Judge validated on 47 comments (Spearman 0.69).
  
  — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Online results.** [company self-report in peer-reviewed paper]
  - Deployment: >1,900 repos (also stated as "over 2,000"), >54,000 comments, about 2.1 comments per PR.
  - Code resolution rate: **38.70%** vs **44.45%** for human comments.
  - Median PR cycle time: 14.35h vs 20.73h (**-30.8%**, also stated as 31%).
  - Human comments per PR: 2.87 vs 4.45 (**-35.6%**).
  
  — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Ablations and lessons.**
  - Review guidelines contribute about 5% to location alignment; other prompt parts contribute 1-3%.
  - The actionability gate gives about 15-20 points more location-correct comments. (The paper states both numbers inconsistently.)
  - The LLM factual-correctness check had "minimal impact" and was costly.
  - "augmenting prompts with additional context yields only minimal improvements."
  - Similarity metrics "should not be used as the sole measure."
  
  — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Internal inconsistency.** The data period is given as "Aug 2024 to July 2025", but the same text mentions dogfooding starting "Aug 2025". — [arXiv](https://arxiv.org/html/2601.01129v2)
- **Model attribution.** The Atlassian blog also names Claude 3.5 Sonnet. [snippet only] — [Atlassian blog](https://www.atlassian.com/blog/atlassian-engineering/developer-productivity-improved-with-rovo-dev)

#### Cloudflare "Orchestrating AI Code Review at scale" (2026-04-20, Ryan Skidmore)
- **Architecture.**
  - A CI-native GitLab component built on **OpenCode**.
  - A `review_coordinator` agent spawns sub-reviewers through a `spawn_reviewers` tool.
  - Up to 7 specialists: security, performance, code quality, documentation, release management, Engineering Codex (internal RFC) compliance, and an AGENTS.md reviewer.
  - A plugin interface (`ReviewPlugin`) with bootstrap, configure and postConfigure phases.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Risk tiers.** Trivial (coordinator plus 1 reviewer), lite (coordinator plus 4) and full (all specialists), chosen by diff size and file count. Security-sensitive paths always get a full review. — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Context.**
  - Per-file patch files are written to disk, and each specialist reads only the patches in its domain.
  - A shared MR-context file avoids about 7x token duplication.
  - Specialists can grep and read source.
  - Lock files, minified assets, source maps and generated files are stripped, except database migrations.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Noise control.**
  - Each specialist prompt has "What to Flag" and "What NOT to Flag" sections. The security reviewer flags only issues that are "exploitable or concretely dangerous."
  - Findings use structured XML with severity critical, warning or suggestion.
  - The coordinator acts as a judge: it dedupes, re-categorizes, drops speculative findings and reads source to verify uncertain ones.
  - The system is described as biased toward approval.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Custom rules.**
  - A repo-root AGENTS.md.
  - An org AGENTS.md template URL injected into all prompts.
  - A shared `REVIEWER_SHARED.md` with mandatory rules.
  - The Codex plugin, which checks compliance with internal RFCs.
  - The AGENTS.md reviewer, which flags major changes without an AGENTS.md update.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/); [Cloudflare standards post](https://blog.cloudflare.com/engineering-standards-enforcement/)
- **Verdicts.**
  - Four outcomes: Approved, Approved with comments, Minor issues (revokes the bot's prior approval), and Significant concerns. Only the last blocks the merge.
  - A human "break glass" comment overrides the bot. It was used 288 times, 0.6% of MRs.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Models.**
  - Coordinator: Claude Opus 4.7 or GPT-5.4, downgraded to Sonnet on the trivial tier.
  - Quality, security and performance: Sonnet 4.6 or GPT-5.3 Codex.
  - Docs, release and AGENTS.md: Kimi K2.5.
  - Per-model circuit breakers and fallback chains.
  - Model assignments can be overridden at runtime through a Worker.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Volume (2026-03-10 to 2026-04-09).** [vendor claim]
  - 131,246 runs, 48,095 MRs, 5,169 repos, 2.7 reviews per MR.
  - 159,103 findings (about 1.2 per review), about 120B tokens, 85.7% cache hit rate.
  - Findings by reviewer: Code Quality 74,898; Docs 26,432; Performance 14,615; Security 11,985; Codex 9,654; AGENTS.md 6,878; Release 745.
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Latency and cost.** [vendor claim]
  - Latency: median 3m39s, p90 6m27s, p99 10m21s.
  - Cost per review: average $1.19, median $0.98, p99 $4.45.
  - Cost by tier: trivial $0.20, lite $0.67, full $1.68.
  - **No acceptance or addressed rate is reported.**
  
  — [Cloudflare blog](https://blog.cloudflare.com/ai-code-review/)
- **Merges blocked.** A LinkedIn claim of "16,000 merges blocked in four months" appears only in secondary coverage. [unverified] — [webpronews](https://www.webpronews.com/cloudflares-multi-agent-code-review-machine-scaling-ai-oversight-across-130000-merge-requests/)

#### Datadog BewAIre (malicious-PR review, 2025-10-21)
- **Pipeline.**
  - Ingests PRs to default branches of internal and external repos.
  - Normalizes and extracts the diff, enriched with author and repo type.
  - An LLM classifies the PR as benign or malicious, with an explanation.
  - Large diffs are split recursively: at the next file marker, then the previous newline, then the midpoint. The most severe chunk verdict wins and reasons are concatenated.
  - Verdicts become Datadog security signals.
  
  — [Datadog blog](https://www.datadoghq.com/blog/engineering/malicious-pull-requests.md)
- **Two-stage pipeline (later post).** A later post describes a two-stage pipeline in which a benign first-pass verdict exits early. [snippet only; the 2025-10-21 post describes a single step] — [Datadog scaling post](https://datadoghq.com/blog/engineering/scaling-malicious-code-detection)
- **False-positive control.**
  - Known false positives are documented in the system prompt, and safe patterns are excluded.
  - Monthly test-validate-label curation.
  - Balanced accuracy is used because benign PRs dominate.
  - Months of shadow mode with security triage, plus red teaming.
  
  — [Datadog blog](https://www.datadoghq.com/blog/engineering/malicious-pull-requests.md)
- **Results.** [vendor claim]
  - False-positive rate fell from >10% to **0.03%** over 6 months.
  - ">99.3% accuracy", balanced accuracy ">93.5%" on "hundreds of PRs".
  - 100% detection of commits tied to known npm compromises.
  - About 10,000 PRs per week. [snippet only]
  
  — [Datadog blog](https://www.datadoghq.com/blog/engineering/malicious-pull-requests.md)
- **Productization.** Now offered as Malicious PR Protection (Preview). — [Datadog docs](https://docs.datadoghq.com/security/code_security/static_analysis/malicious_pr_protection)

#### Defect-focused automated CR (arXiv 2505.17928, 2025-05-28; company unnamed, "nearly 400 million DAU", authors affiliated with Kuaishou)
- **Pipeline.**
  - AST-based **code slicing** with four strategies (Original Diff, Parent Function, Left Flow, Full Flow).
  - **Multi-role LLMs**: multiple Reviewers, a Meta-Reviewer that merges comments flagged by several reviewers, a Validator that re-scores, and a Translator.
  
  — [arXiv 2505.17928](https://arxiv.org/html/2505.17928v2)
- **False-alarm control.** Each comment is self-scored 1-7 on three questions: nitpick, fake problem and severity. Comments scoring ≤4 on the nitpick or fake-problem question are discarded, and the top-N by severity are kept. — [arXiv](https://arxiv.org/html/2505.17928v2)
- **Metrics.**
  - Key Bug Inclusion (KBI).
  - False Alarm Rate (FAR1/FAR2).
  - Comprehensive Performance Index (CPI, F1-like).
  - Line-localization success rate.
  
  — [arXiv](https://arxiv.org/html/2505.17928v2)
- **Results.** Best KBI 42.22 (Qwen2-72B, Full Flow). CPI1 17.51 vs 2.32 for CCT5. The abstract claims "10x over prior baselines"; the table shows about 7.5-8.8x. FAR1 is still about 88% in the best-CPI configurations. — [arXiv](https://arxiv.org/html/2505.17928v2)

#### Ericsson (arXiv 2507.19115, July 2025, ICSME 2025)
- **What is public.** A "lightweight tool using LLMs and static program analysis", evaluated through preliminary experiments with experienced developers. The abstract calls the results "encouraging" and gives no numbers. Only the abstract was read. — [arXiv abstract](https://arxiv.org/abs/2507.19115)

#### Mozilla / Ubisoft
- **RevMate.** An LLM- and RAG-based comment suggester, user-studied at Mozilla and Ubisoft. Acceptance figures differ by source:
  - The paper snippet mentions 7.2% accepted, with 14.6%/20.5% marked valuable (per-organization mapping unclear).
  - FOSDEM 2025 slides cite 23% at Mozilla and 28.3% at Ubisoft "appreciated".
  - These likely measure different things. [snippet only]
  
  — [arXiv 2411.07091](https://www.alphaxiv.org/abs/2411.07091.md); [FOSDEM 2025](https://fosdem.org/schedule/event/fosdem-2025-6422-using-llms-to-support-firefox-developers-with-code-review)
- **Firefox AI review.** By about April 2026, AI review could be requested from moz-phab with `submit.ai_review = true`, and findings are posted on the Phabricator revision. [snippet only] — [firefox-dev group](https://groups.google.com/a/mozilla.org/g/firefox-dev/c/N2V25TEhkN4)

#### Other
- **"Grounded AI for Code Review"** (Mandal and Jiang, arXiv 2510.10290, 2025-10-11, submitted to MLSys 2026; company unnamed).
  - Static-analyzer findings ground the LLM comments, with AST-guided context.
  - A single-GPU, quantized open-weight model.
  - p50 first feedback 59.8s on C/C++ safety standards.
  - n=8 survey only.
  
  — [arXiv](https://arxiv.org/abs/2510.10290)

### Inferences
- Atlassian's evidence suggests a **learned actionability classifier trained on your own resolution labels** beats an LLM-judge correctness check per unit of cost. This is the strongest data point in the round for that step.
- Cloudflare is the best public reference for **cost and latency budgeting and risk tiering**. Its "What NOT to Flag" prompt sections and approval-biased verdict ladder are directly reusable.
- The Kuaishou paper's FAR of about 88% even after filtering shows how noisy defect-focused generation remains without online feedback.

### Gaps
- No Tencent or Alibaba 2025-2026 LLM code review deployment paper was found. BitsAI-CR cites earlier Tencent work (Yu et al. 2024) on maintainability, which was not fetched.
- Faire, Shopify, Linear, Stripe, Airbnb, LinkedIn and Dropbox: one generic search found no primary write-ups, and per-company searches were not run within budget. Absence is unconfirmed.
- The Ericsson paper body was not read.

## Q5. Meta (beyond MetaMateCR) and Google 2025-2026 work touching review

### Takeaway
Meta's review-adjacent work is **test generation as a review signal**:
- ACH (mutation-guided hardening tests), FSE 2025.
- Just-in-Time "catching" tests generated for risky diffs, which must *fail* on the diff to expose bugs (arXiv 2601.22832, FSE 2026), then deployed at scale (Oct 2026 post).

For Google, this round found no 2025-2026 research.google agentic code-review publication. The relevant products are the Jules "critic" (Aug 2025) and Gemini Code Assist's GitHub reviewer, configured by `.gemini/config.yaml` and `styleguide.md`.

### Cited Findings
- **Meta ACH (arXiv 2501.12862, FSE Companion 2025; blog 2025-02-05).** [company self-report in paper]
  - Generates few, issue-focused mutants (simulated faults), then LLM tests that kill them.
  - Applied to 10,795 Android Kotlin classes, producing 9,095 mutants and 571 privacy-hardening tests.
  - Engineers accepted 73% of tests in Messenger/WhatsApp test-a-thons; 36% were judged privacy-relevant.
  - An LLM equivalent-mutant detector reaches precision 0.79 and recall 0.47, rising to 0.95/0.96 with preprocessing.
  
  — [arXiv 2501.12862](https://arxiv.org/html/2501.12862v1); [Meta Engineering](https://engineering.fb.com/2025/02/05/security/revolutionizing-software-testing-llm-powered-bug-catchers-meta-ach/)
- **Meta JiT Catching tests (arXiv 2601.22832, Jan 2026, FSE 2026).**
  - Two workflows run on diffs:
    - "Dodgy diff": treats the diff as a mutant of its parent and generates tests that distinguish the two.
    - "Intent-aware": an LLM infers intent from code, title and summary, lists risks, mutates them, and writes tests.
  - Study of 22,126 generated tests; diff-aware methods produced about 4x more candidate catches than hardening approaches.
  - Assessors cut human review load by 70%. [snippet only]
  - 8 confirmed true positives, 4 of them serious. [snippet only]
  
  — [arXiv 2601.22832](https://arxiv.org/abs/2601.22832v1)
- **Meta JiTTesting at full scale (2026-10-29).** [vendor claim]
  - An overnight job targets the previous day's diffs rated "risky" by a mechanism similar to Diff Risk Score.
  - Failing tests become "weak catches". They are ranked by an **ensemble LLM-as-judge** (inputs: test, failure trace, diff, inferred intent) plus **RubFake**, a deterministic rule-based assessor. Only top-ranked catches go to engineers ("human-on-the-loop").
  - 589 engineers engaged (64% of outreach), 60% true-positive rate.
  - **74 serious (SEV) privacy bugs caught at diff stage in H1 2026**, with privacy SEVs down 20%.
  
  — [Meta Engineering](https://engineering.fb.com/2026/10/29/security/catching-bugs-before-they-land-jittestings-human-on-the-loop-approach-at-full-scale/)
- **Meta JiTTesting explainer.** A 2026-02-11 post argues for a revival of JiT testing for agentic development. Not fetched. — [Meta Engineering](https://engineering.fb.com/2026/02/11/developer-tools/the-death-of-traditional-testing-agentic-development-jit-testing-revival/)
- **Google Jules critic (Aug 2025).** It critiques Jules's own code while Jules is still working, i.e. it reviews agent output before a PR. [snippet only] — [Google Developers Blog](https://developers.googleblog.com/en/meet-jules-sharpest-critic-and-most-valuable-ally/)
- **Gemini Code Assist on GitHub.** [snippet only]
  - Configured per repo with `.gemini/config.yaml`: feature toggles, ignore globs, and `code_review.comment_severity_threshold` (for example, at HIGH, LOW and MEDIUM comments are suppressed).
  - `.gemini/styleguide.md` is free-form natural language with no schema.
  - A repo config.yaml overrides group settings, while a repo styleguide is *combined* with the group style guide.
  - Default focus: correctness, efficiency, maintainability, security.
  
  — [Google Cloud docs](https://docs.cloud.google.com/gemini/docs/code-review/customize-repo-review); [style guide docs](https://docs.cloud.google.com/gemini/docs/code-review/style-guide)

### Inferences
- Meta's JiT catching approach is the clearest new verification paradigm here. A review finding becomes an **executable failing test**, which turns "is this a real bug?" into "is this behavior change intended?". A deterministic assessor plus an LLM-judge ensemble rank candidates before any human sees them.
- Gemini's `comment_severity_threshold` is a user-exposed precision knob similar in spirit to Ellipsis's per-customer confidence threshold.

### Gaps
- No research.google 2025-2026 paper on an agentic reviewer in Critique was found.
- The JiT paper's "70% load reduction" and "8 TPs" figures were seen only in snippets.
- The Jules critic post and the Gemini docs pages were not fetched in full.

## Q6. GitHub Copilot code review custom instruction files: names, frontmatter, limits

### Takeaway
Copilot code review reads:
- `.github/copilot-instructions.md` (repo-wide).
- `.github/instructions/*.instructions.md`, path-scoped with `applyTo` globs and optionally hidden from review with `excludeAgent: "code-review"`.
- `AGENTS.md` and agent skills.

All are read from the **head branch**. The old 4,000-character read cutoff was **removed on 2026-06-12**. Docs now advise keeping a file to about 1,000 lines at most.

### Cited Findings
- **File locations.** The docs list `.github/copilot-instructions.md` (repo-wide), `*.instructions.md` under `.github/instructions` (for example `python.instructions.md`) with `applyTo` frontmatter (for example `"**/*.py"` or `"src/components/**/*.{tsx,jsx}"`), and root `AGENTS.md`. — [GitHub Docs: customize code review](https://docs.github.com/en/copilot/tutorials/customize-code-review)
- **Branch.** Copilot "reads repository custom instructions, agent instructions, and agent skills from the head branch," so instruction changes can be tested within the same PR. — [GitHub Docs](https://docs.github.com/en/copilot/tutorials/customize-code-review)
- **`excludeAgent` (2025-11-12 changelog).** `excludeAgent: "code-review"` hides an `.instructions.md` file from code review, and `"coding-agent"` hides it from the coding agent. A file without the property applies to all agents. [snippet only] — [GitHub changelog 2025-11-12](https://github.blog/changelog/2025-11-12-copilot-code-review-and-coding-agent-now-support-agent-specific-instructions/)
- **Length limit.** Code review previously "stopped reading" `copilot-instructions.md` and `*.instructions.md` under `.github` at **4,000 characters**. That limit "has been removed" as of 2026-06-12. — [GitHub changelog 2026-06-12](https://blog.github.com/changelog/2026-06-12-copilot-code-review-new-configurations-and-controls/)
- **Other 2026-06-12 changes.** Code review runs on GitHub Actions runners, with an org-level default and lockable runner type. It now respects repo, org and enterprise content exclusions. — [GitHub changelog 2026-06-12](https://blog.github.com/changelog/2026-06-12-copilot-code-review-new-configurations-and-controls/)
- **Current guidance.**
  - Keep a file to "a maximum of about 1,000 lines"; quality may decline beyond that.
  - Start with 10-20 specific instructions.
  - Unsupported instructions: changing comment formatting or style, changing the PR overview, changing core function (for example blocking merges), following external links, and vague directives such as "be more accurate".
  
  — [GitHub Docs](https://docs.github.com/en/copilot/tutorials/customize-code-review)
- **Older blog advice.** GitHub's instruction-tips blog still advises trimming files over 4,000 characters, which predates the removal. [snippet only] — [GitHub blog](https://github.blog/ai-and-ml/github-copilot/unlocking-the-full-power-of-copilot-code-review-master-your-instructions-files/)

### Inferences
- Any 4,000-character guidance in third-party material written before June 2026 is stale.
- Head-branch reading means a PR can change the reviewer's own instructions. A harness copying this design should consider whether that is a security risk, because a malicious PR could weaken the review rules.

### Gaps
- `excludeAgent` was confirmed from a changelog snippet only. The fetched docs page does not mention it.
- No documented limit on the number of `.instructions.md` files was found.

## Q7. Design ideas new relative to the common pipeline (context → generate → verify → dedup → suppress → post → measure addressed rate)

### Takeaway
New or distinctive ideas in this round's systems fall into four groups:
- **Different evidence sources**: production telemetry (Sentry), linked Jira issues (Atlassian), internal RFCs (Cloudflare).
- **Different verification**: one verifier per hypothesis with a hypothesis cap (Sentry); executable failing tests as verification (Meta JiT); evidence-carrying comments (Ellipsis); a learned actionability gate trained on resolution labels (Atlassian).
- **Explicit cost and risk routing**: risk tiers, model tiers per specialist, per-PR spend caps (Cloudflare, Devin).
- **Process innovations**: time-travel-mocked eval context (Sentry), verdict ladders with a human break-glass (Cloudflare), diff reading-order and explanation (Devin), checks that instructions are fresh (Cloudflare's AGENTS.md reviewer).

### Cited Findings
- **Production-error grounding plus click-into retrieval of Sentry issues** in verifiers; at most 3 hypotheses with one verifier each. — [Sentry blog, 2025-12-18](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Leakage-free eval.** Telemetry is snapshotted up to the PR timestamp and served through mocked tools from SQLite. — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs)
- **Embedding suppression against past downvotes or ratings.** — [Sentry blog](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs); [Ellipsis, 2025-01-30](https://nickbradford.substack.com/p/lessons-from-27-months-building-llm)
- **Learned actionability gate** (ModernBERT trained on about 50k comments labeled by code resolution). It outperformed the LLM-judge correctness check on effect per cost. — [Atlassian arXiv 2601.01129](https://arxiv.org/html/2601.01129v2)
- **Risk-tiered agent fan-out and model tiers.** Trivial, lite and full tiers cost $0.20, $0.67 and $1.68; security paths are forced to full. Includes a coordinator-as-judge, "What NOT to Flag" prompt sections, an approval-biased verdict ladder, and break-glass override at 0.6% of MRs. — [Cloudflare, 2026-04-20](https://blog.cloudflare.com/ai-code-review/)
- **Instruction freshness as a review dimension.** An AGENTS.md reviewer flags major changes that lack AGENTS.md updates. — [Cloudflare](https://blog.cloudflare.com/ai-code-review/)
- **Failing-test verification** ("catching" tests) ranked by LLM-judge ensemble plus deterministic RubFake. Reported 60% true-positive rate and 74 SEV privacy bugs caught in H1 2026. [vendor claim] — [Meta, 2026-10-29](https://engineering.fb.com/2026/10/29/security/catching-bugs-before-they-land-jittestings-human-on-the-loop-approach-at-full-scale/)
- **Self-scored nitpick, fake-problem and severity rubric** (1-7) with threshold and top-N, plus a meta-reviewer merge across multiple reviewers. — [arXiv 2505.17928](https://arxiv.org/html/2505.17928v2)
- **Diff comprehension as a product.** Hunk grouping and ordering, move detection, and per-PR compute budgets (ACU pills, spend cap, Normal/Ultra effort). — [Cognition 2026-01-21](https://cognition.com/blog/devin-review); [Devin docs](https://docs.devin.ai/work-with-devin/devin-review)
- **Hierarchical instruction files.** Directory-scoped `REVIEW.md` (Devin) and changed-lines-only path-scoped rules (Sourcery). — [Devin docs](https://docs.devin.ai/work-with-devin/devin-review); [Sourcery docs](https://docs.sourcery.ai/reviews/review-rules/)
- **Security classification with balanced accuracy, shadow mode and red teaming**, with known false positives documented in the system prompt. — [Datadog, 2025-10-21](https://www.datadoghq.com/blog/engineering/malicious-pull-requests.md)

### Inferences
- For a self-built harness, the most transferable additions are:
  - (a) a cheap trained or embedding-based actionability or suppression layer fed by your own resolution and feedback labels;
  - (b) a hypothesis cap plus one focused verifier per claim;
  - (c) risk-tiered fan-out with per-tier cost tracking;
  - (d) time-snapshotted, mocked context in offline evals;
  - (e) optionally, executable verification (generate a failing test) for high-severity claims.
- Measurement remains weak across vendors. Only Atlassian reports an addressed-rate-style metric (code resolution rate 38.7%). Cloudflare, Sentry, Devin, Ellipsis and Sourcery report none.

### Gaps
- None of the vendor systems publish precision or addressed rates comparable to Atlassian's code resolution rate, so head-to-head comparison is not possible from primary sources.
