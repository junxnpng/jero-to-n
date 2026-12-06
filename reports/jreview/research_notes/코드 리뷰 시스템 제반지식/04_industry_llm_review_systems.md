# Industry and vendor LLM code review systems (as of December 2026)

Scope note: These notes cover systems from established companies and vendors that published details in papers, engineering blogs, or product docs. Anthropic and OpenAI tooling is out of scope. Every claim is dated. Vendor numbers are flagged **[vendor claim]**, meaning self-reported and not independently audited. Research ran on 2026-12-05 with a limited tool budget, so some systems named in the brief (Sentry Seer, Devin Review, Ellipsis, Sourcery, Tencent/Alibaba/Ericsson/Mozilla/Faire/Datadog/Cloudflare/Shopify) were not verified and appear under Gaps.

## Google: ML-resolved review comments (DIDACT), AutoCommenter, ML-suggested edits in Critique

### Takeaway
Google runs two separate production systems. (1) ML-suggested edits: when a reviewer leaves a comment, a DIDACT model proposes the fix. (2) AutoCommenter: a T5-class model that posts best-practice violations together with a link to the practice. Both are tuned for precision first. Both use calibrated or per-class confidence thresholds plus suppression lists driven by developer feedback, and both report online acceptance in the 40-80% range. Neither showed a significant effect on review speed in A/B testing.

### Cited Findings
**ML-suggested edits / "Resolving code review comments with ML" (Google Research blog, 2023-05-23)**
- Model: a DIDACT sequence model, pre-trained on developer activities (renaming, repairing builds, editing files) and fine-tuned on triples of (reviewed change, reviewer comment, author's responding edit) from the Google monorepo. — [Google Research blog](https://research.google/blog/resolving-code-review-comments-with-ml/)
- Serving pipeline: each new reviewer comment becomes model input in the training format. If the model is confident and extra heuristics pass, the suggested edit goes to Critique (the review UI) and the IDE. Preview and apply actions are logged, and a separate pipeline aggregates them into acceptance metrics. — [Google Research blog](https://research.google/blog/resolving-code-review-comments-with-ml/)
- Precision control: the model is calibrated to a **50% target precision**. Serving-time heuristics filter recurring failure patterns found during the beta. "Was this helpful?" feedback was used to find those failure patterns. — [Google Research blog](https://research.google/blog/resolving-code-review-comments-with-ml/)
- Results:
  - Offline, the model addressed **52% of comments** at 50% target precision.
  - Online, about 50% of relevant comments got a suggestion above the threshold.
  - Authors applied **40-50% of previewed suggestions**.
  - The preview rate went from about 20% to about 40% after a prominent "Show ML-edit" button was added, so discoverability mattered.
  - More than 70% of applies happened in the review tool and fewer than 30% in the IDE. An IDE merge view was added because conflicting local changes blocked suggestions.
  - The share of comments addressed by ML edits doubled from beta to full launch.
  - — [Google Research blog](https://research.google/blog/resolving-code-review-comments-with-ml/)

**AutoCommenter ("AI-Assisted Assessment of Coding Practices in Modern Code Review", arXiv 2405.13565, May 2024; Google + René Just/UW; AIware 2024)**
- Model: a T5-based multi-task model trained with T5X, not Gemini. Input is a task prompt plus **one source file**. Output is (byte-offset location, best-practice URL, confidence 0-1).
  - Languages: C++, Java, Python, Go.
  - The 2022 model had a 2048-token context, about 200 lines of code.
  - Training data: human review comments that contain a best-practice URL, about **800k examples** in a multi-task corpus of more than 3B.
  - — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- False-positive controls:
  - A global threshold of 0.98 was replaced with **per-URL thresholds** computed on validation data. About 80% of sub-threshold predictions were actually correct, so the global threshold dropped too many good comments.
  - Comments on **unchanged lines are dropped**.
  - Outdated or non-actionable URLs are **suppressed by regex without retraining**. Seventeen non-actionable URLs were found in the rater study and 5 more were suppressed later.
  - Comment summaries for high-frequency URLs were hand-edited.
  - — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Decoding: beam search (n=4) in code review and greedy decoding in the IDE, because beam search had a median latency of about 2 s. — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Evaluation:
  - Offline precision and recall are described as "noisy" because ground truth is incomplete, and absolute values are not reported.
  - Rater study: 15 raters scored about 370 comments. The useful ratio was 60% (raters) vs 54% (developers) before suppression and 74% (raters) vs 66% (developers) after.
  - The online useful ratio, (thumbs up + "Please fix") / comments with feedback, reached **>80%**.
  - Feedback coverage was about 10% of review comments and 2% of IDE diagnostics.
  - Estimated resolution was **about 40%**: the comment disappeared in 50% of 6,000 snapshot pairs, and 80% of a 40-pair manual sample were real resolutions.
  - — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Coverage: 330 distinct URLs, covering 68% of historical human comments that carry a best-practice URL. For 33 of the top 50 URLs (66%), detecting the violation is beyond traditional static analysis. — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Rollout:
  - Teamfooding until July 2022.
  - About 3,000 volunteers from July 2022.
  - A/B test with about half of developers in July 2023.
  - General availability in October 2023, used daily by "tens of thousands" of developers.
  - The A/B test showed **no statistically significant change** in review duration, active review time, or comment iterations, with a slight improvement in coding speed.
  - — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Stated lessons: intrinsic (offline) and real-world performance diverged significantly. A simple suppression mechanism substantially raised acceptance. Recall was deliberately secondary to precision. — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)

### Inferences
- Patterns worth borrowing: a calibrated target precision, per-category thresholds instead of a global one, a cheap suppression list that needs no retraining, dropping findings on unchanged lines, and measuring "comment disappeared in a later snapshot" as an automated resolution proxy.
- Google's 2023-2024 systems are pre-agentic, single-file, small-model designs. The process lessons transfer. The architecture is dated by 2026 standards.

### Gaps
- I did not find a Google publication on a Gemini-based or agentic reviewer in Critique in 2025-2026. One may exist, but it was not verified.
- The outcome of the planned 12-week A/B test for ML-suggested edits was not found.

## Meta: MetaMateCR and related work

### Takeaway
The verified Meta paper (July 2025) is about **fixing** review comments (AI patches for reviewer comments), not generating comments. Its main lessons are a safety trial that caught a reviewer-time regression, and fine-tuned Llama models beating GPT-4o on applied-fix rate.

### Cited Findings
- "AI-Assisted Fixes to Code Review Comments at Scale" (arXiv 2507.13499, submitted 2025-07-17):
  - Meta sees "10s of thousands of code review comments each week". MetaMateCR provides AI-generated fixes for reviewer comments in production.
  - It is built on an internal benchmark of about **64k (comment, patch) data points** used to fine-tune Llama models. Models are promoted to production after reasonable offline results.
  - — [arXiv 2507.13499](https://arxiv.org/abs/2507.13499)
- A safety trial found a regression: reviewers took **more than 5% longer** to review when AI patch suggestions were shown, and this led to a UX change. In production, the LargeLSFT model reached an **ActionableToApplied rate of 19.7%**, which is **+9.2 pp over GPT-4o**. — [arXiv 2507.13499](https://arxiv.org/abs/2507.13499)

### Inferences
- Run a safety A/B test on reviewer time, not just acceptance, before rollout. Even "helpful" AI output can slow humans down.
- Meta's metric, ActionableToApplied, is a funnel metric: of the suggestions that could be acted on, how many were applied.

### Gaps
- I found no verified 2025-2026 Meta publication on LLM **comment generation** or agentic review. ACH (mutation-guided test generation) and TestGen were not researched in this pass.
- The details of Meta's UX fix after the reviewer-time regression were not extracted.

## Microsoft and GitHub: CodeReviewer, internal AI PR reviewer, Copilot code review

### Takeaway
Microsoft's internal AI reviewer (July 2025) covers more than 90% of PRs (600K+/month) and reports a 10-20% median PR completion-time gain, but publishes few technical details. GitHub Copilot code review reached general availability in April 2025, moved to an agentic tool-calling architecture (changelog dated 2026-03-05), and reports more than 60M reviews and a stance of "silence is better than noise": it posts no comments in 29% of reviews.

### Cited Findings
**Microsoft internal AI PR reviewer (Engineering@Microsoft blog, 2025-07-14)**
- Joins the PR as an automatic reviewer. Posts inline comments tagged with a **category** such as exception handling, null check, or sensitive data. — [Microsoft devblog](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)
- Suggests fixes but never commits on its own; the author must apply them, and attribution is recorded in commit history. Also offers PR summaries and in-thread "Ask the AI" Q&A. — [Microsoft devblog](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)
- Supports repo-specific guidelines and custom review prompts, for example checking for regressions against historical crash patterns or verifying flight and change gates. — [Microsoft devblog](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)
- Results:
  - More than **90% of PRs** company-wide, **600K+ PRs/month**.
  - Across 5,000 onboarded repositories, a **10-20% median improvement in PR completion time**.
  - The post reports no acceptance or resolution rate and no false-positive mechanism.
  - Lessons from this deployment fed into GitHub Copilot code review.
  - — [Microsoft devblog](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)

**GitHub Copilot code review**
- Reached general availability on 2025-04-04. — [GitHub changelog](https://github.blog/changelog/2025-04-04-copilot-code-review-now-generally-available/)
- 2026-03-05 changelog: it "now runs on an agentic architecture", using tool calls to gather repository context (relevant code, directory structure, references). It runs on GitHub Actions; organizations that opted out of GitHub-hosted runners need self-hosted runners. — [GitHub changelog](https://github.blog/changelog/2026-03-05-copilot-code-review-now-runs-on-an-agentic-architecture/)
- "60 million Copilot code reviews and counting" (GitHub blog, 2026-03-05) — [GitHub blog](https://github.blog/ai-and-ml/github-copilot/60-million-copilot-code-reviews-and-counting/) **[vendor claim]**:
  - Scale: more than 60M reviews, 10x growth since April 2025, more than **1 in 5 code reviews on GitHub**, and more than 12,000 organizations running it automatically on every PR.
  - Output: actionable feedback in **71%** of reviews and **no comments in 29%**, under the principle "Silence is better than noise". About **5.1 comments per review**.
  - Architecture:
    - Agentic retrieval of repository context.
    - Flags issues as it reads.
    - **Memory across reviews**.
    - An **explicit review plan for long PRs**.
    - Reads linked issues and PRs to check the change against requirements.
  - The agentic switch alone gave a **+8.1% increase in positive feedback**. A stronger reasoning model gave **+6% positive feedback but +16% latency**.
  - Quality is measured on three axes, accuracy, signal, and speed, using internal tests on known issues, thumbs up/down, and **whether flagged issues were resolved before merge**.
  - UX changes: comments on multi-line ranges, **clustering of similar comments** into one unit, and batch autofix.
- Third-party summaries of the agentic redesign — [blockchain.news](https://blockchain.news/news/github-copilot-code-review-60-million-agentic-architecture); [mexc](https://www.mexc.com/news/863008)

**CodeReviewer (Microsoft Research, 2022)**
- I did not re-fetch this in this session. It is commonly cited as arXiv 2203.09095 (Li et al., ESEC/FSE 2022), which pre-trained an encoder-decoder model on diff-aware tasks for quality estimation, comment generation, and code refinement. — [arXiv 2203.09095](https://arxiv.org/abs/2203.09095) (not verified this session)

### Inferences
- GitHub's figures show a direct trade-off: a stronger model raised positive feedback 6% but cost 16% more latency. Abstaining (no comments) is treated as a feature, not a failure.
- Microsoft reports throughput (completion time) rather than comment quality, so its outcome claim cannot be compared with Uber's or Cursor's resolution rates.

### Gaps
- Copilot's custom instructions files (e.g., `.github/copilot-instructions.md`, path-scoped `*.instructions.md`) were not verified in docs this session.
- Microsoft's internal reviewer has no published precision or acceptance figures.

## Uber uReview and ByteDance BitsAI-CR (enterprise in-house systems)

### Takeaway
These two systems publish the most detailed and most borrowable production pipelines. Both use a **generate → grade/filter → dedup → category suppression** chain, both target precision of about 75%, and both use an automated "was it addressed" metric. Uber re-runs the reviewer on the final commit; ByteDance uses an "outdated rate".

### Cited Findings
**Uber uReview (Uber engineering blog, 2025-08-12)**
- Pipeline:
  1. Ingestion: drop config, generated, and experimental files, and add context (nearby functions, class definitions, imports).
  2. Generation: a pluggable set of assistants: **Standard** (bugs, exceptions, logic), **Best Practices** (Uber style rules), and **AppSec**.
  3. Post-processing: a **second prompt scores confidence**, a **semantic-similarity filter merges duplicates**, and a **category classifier suppresses categories with historically low value**.
  4. Delivery: inline comments with Useful / Not Useful buttons. Metadata streams through Kafka to Hive.
  - — [Uber blog](https://www.uber.com/blog/ureview/)
- Confidence thresholds are set **per assistant × language × category** and tuned from feedback. — [Uber blog](https://www.uber.com/blog/ureview/)
- Model selection: **Claude 4 Sonnet as generator + o4-mini-high as grader** gave the best F1. GPT-4.1 as grader came second, 4.5 F1 points lower. — [Uber blog](https://www.uber.com/blog/ureview/)
- Results:
  - Usefulness rate **above 75%**.
  - **About 65% of comments addressed** in the same changeset, measured by re-running uReview 5x on the final commit. Only **51% of human comments** are addressed by the same measure.
  - Analyzes more than 90% of about 65k weekly diffs, with a median of 4 minutes per commit in CI, across 6 monorepos.
  - Estimated savings of about 1,500 hours per week.
  - Costs are "an order of magnitude" lower than third-party tools.
  - — [Uber blog](https://www.uber.com/blog/ureview/)
- Note: the blog gives the diff volume as "weekly" in one place and "per month" in another, so treat 65k as approximate. — [Uber blog](https://www.uber.com/blog/ureview/)
- Lessons:
  - Precision beats volume.
  - Feedback must be attached to every comment and joined with metadata.
  - Guardrails and post-processing matter as much as prompts.
  - Developers dislike readability and style comments; correctness bugs and best-practice violations score well.
  - The system is weak on system design because it sees only code.
  - Phased rollout with precision/recall dashboards built trust.
  - — [Uber blog](https://www.uber.com/blog/ureview/)

**ByteDance BitsAI-CR (arXiv 2501.15134, 2025-01-25)**
- Two stages: **RuleChecker** detects issues against a "comprehensive taxonomy of review rules", then **ReviewFilter** verifies precision. A data flywheel drives continuous improvement. — [arXiv 2501.15134](https://arxiv.org/abs/2501.15134)
- **Outdated Rate**: the share of flagged lines that developers later changed, used as an automated adoption metric. It was **26.7% for Go**. Precision was **75.0%**. The system serves **more than 12,000 weekly active users**. — [arXiv 2501.15134](https://arxiv.org/abs/2501.15134)

### Inferences
- The recurring two-model pattern (strong generator + cheap grader/verifier) has published ablation evidence at Uber: the choice of grader moved F1 by 4.5 points.
- Uber's human baseline (51% of human comments addressed) is useful context for interpreting AI addressed rates around 65%.

### Gaps
- BitsAI-CR's taxonomy size, ReviewFilter design (fine-tuned vs prompted), and flywheel mechanics were not extracted beyond the abstract. The full paper should be read.
- Tencent, Alibaba, Ericsson, Mozilla, Atlassian, Faire, Datadog, Cloudflare, and Shopify systems were not researched in this pass.

## Vendors: Cursor Bugbot, CodeRabbit, Greptile, Graphite, Qodo/PR-Agent (others as gaps)

### Takeaway
Through 2025-2026, vendors converged on **agentic** reviewers that explore the repository with tools, replacing fixed multi-pass pipelines. They optimize a **resolution/addressed rate** measured automatically at merge time. Cursor's write-up is the most detailed and data-driven. Most other vendor numbers are self-reported marketing.

### Cited Findings
**Cursor Bugbot (Cursor blog, "Building Bugbot", early 2026)** **[vendor claim]**
- V1 pipeline (launched July 2025):
  - **8 parallel bug-finding passes over randomly reordered diffs**.
  - Results clustered, then filtered by **majority vote**.
  - Merged, screened by a **validator model**, and **deduplicated against earlier runs**.
  - — [Cursor blog](https://cursor.com/blog/building-bugbot)
- Agentic redesign (fall 2025):
  - The agent reasons over the diff, calls tools, and chooses where to investigate. This gave the largest gains of any change.
  - Prompts had to change from restrictive to aggressive, because the agent had become too cautious.
  - Tool design strongly shaped behavior.
  - Configurable **Bugbot rules** support codebase-specific checks.
  - — [Cursor blog](https://cursor.com/blog/building-bugbot)
- Metric: **resolution rate**. At merge time, an AI judge decides whether the author actually fixed each flagged bug, and spot-checks with authors found the judge right in nearly all cases. Offline evaluation uses **BugBench**, real diffs with human-annotated bugs. — [Cursor blog](https://cursor.com/blog/building-bugbot)
- Results from V1 (July 2025) to V11 (January 2026), across about 40 major experiments:
  - Resolution rate went from **52% to more than 70%**.
  - Bugs flagged per run went from 0.4 to 0.7.
  - Resolved bugs per PR went from about 0.2 to about 0.5.
  - More than 2M PRs per month.
  - Many experiments regressed the metrics.
  - Next steps: Autofix via cloud agents, executing code to verify findings, and an always-on scanning mode.
  - — [Cursor blog](https://cursor.com/blog/building-bugbot)

**CodeRabbit** **[vendor claim, except the arXiv study]**
- A "non-linear review pipeline" gathers context from dozens of sources and then runs **verification agents** over the candidate comments (blog, July 2025). — [CodeRabbit blog](https://www.coderabbit.ai/blog/the-art-and-science-of-context-engineering)
- Builds a **code dependency graph on every review** and pulls symbol and type definitions from it to enrich comments, for example to catch breaking dependencies. — [CodeRabbit blog](https://coderabbit.ai/blog/context-engineering-ai-code-reviews)
- Context inputs: the cloned repo, code graph, indexed issues, linters and SAST results (whose outputs are validated by a verification agent to reduce noise), and "learnings" from chat. "Up to 10 processes" filter comments based on config and codebase. — [Turing Post guest post](https://www.turingpost.com/p/coderabbit1)
- A June 2026 guide argues that generation and verification need separately built context, and that a separate review agent should start "from the original intent and finished code". — [CodeRabbit guide](https://coderabbit.ai/guides/agentic-context-engineering)
- **Independent study** (arXiv 2607.03316, July 2026):
  - Data: **31,073** pairs of CodeRabbit reviews and developer feedback, from 10,191 PRs in 239 repos.
  - Reception: **36.4% accepted, 7.3% triggered discussion, 56.3% rejected**.
  - Rejection reasons: invalid suggestions (false positives, redundant, out of scope) and misalignment with developer intent or practices.
  - **Agentic reviews were more likely to be invalid**.
  - Lightweight classifiers predicted rejection at **up to 76% F1**.
  - — [arXiv 2607.03316](https://arxiv.org/abs/2607.03316)

**Greptile** **[vendor claim]**
- 2024: prompt engineering and LLM severity rating failed to cut nits. Instead, Greptile **embedded comments and filtered new ones by similarity to comments that users had previously upvoted or downvoted**. The addressed rate went from **19% to 55%+** within two weeks. — [ZenML summary of Greptile write-up](https://www.zenml.io/llmops-database/improving-ai-code-review-bot-comment-quality-through-vector-embeddings)
- v5 announcement: addressed comments went from 52% to 66%, with faster median review time and fewer false positives. The v4 announcement claimed 74% more addressed comments and a 43% acceptance rate. — [Greptile v5 blog](https://www.greptile.com/blog/greptile-v5)
- Third-party comparisons describe Greptile as higher-recall and noisier, but the false-positive tallies circulating do not trace to Greptile's primary pages and are unverified. — [levelop comparison](https://levelop.dev/blog/best-ai-code-review-tools-2026-coderabbit-greptile-qodo-compared)

**Graphite (Diamond / Graphite Reviewer / Agent)** **[vendor claim]**
- Graphite treats **acceptance rate as its most important metric**, with upvotes and downvotes as secondary signals. Evaluation runs in Braintrust. — [Braintrust case study](https://www.braintrust.dev/customers/graphite)
- Co-founder Tomas Reimers reported a **downvote rate below 4%** (AI Engineer World's Fair 2025, "lessons from millions of AI code reviews"), without stating the denominator. — [AI Engineer talk](https://www.ai.engineer/talks/TswQeKftnaw-ai-powered-entomology-lessons-from-millions-ai)
- Graphite's guide claims a false-positive rate of about 5-8%, without supporting data. — [Graphite guide](https://graphite.com/guides/ai-code-review-false-positives)
- Graphite's January 2024 post describes early experiments as plagued by false positives. — [Graphite blog](https://graphite.com/blog/problems-with-ai-code-review)
- A third-party comparison found Diamond the quietest tool, at about 0.62 comments per PR, with high precision and low recall. — [SoftwareSeni](https://www.softwareseni.com/how-ai-code-review-tools-compare-on-real-bug-detection-and-noise)

**Qodo PR-Agent (open source, MIT)**
- Tools: `/describe`, `/review`, `/ask`, and `/similar_issue`. `/improve` was folded into `/review` after v0.50.0, with committable fixes.
- Configuration: JSON/TOML prompts and settings (`pr_agent/settings/configuration.toml`), a "PR compression strategy" for large PRs, and roughly one LLM call per simple tool.
- Integrations: models through LiteLLM; GitHub, GitLab, Bitbucket, Azure DevOps, and Gitea; runs as CLI, Action, Docker, or webhook.
- — [qodo-ai/pr-agent](https://github.com/qodo-ai/pr-agent)
- Status: Qodo **donated PR-Agent to the community**. The repo calls it a "community-maintained legacy project", in the process of moving to an open-source foundation, with docs at docs.pr-agent.ai. Qodo Merge became Qodo 2.0. — [qodo-ai/pr-agent](https://github.com/qodo-ai/pr-agent)

### Inferences
- Cursor reports that the agentic switch was its biggest gain. GitHub reports +8.1% positive feedback from the same switch. The independent CodeRabbit study, however, finds **agentic comments more often invalid**. The agentic move raises recall and depth but needs a verification layer.
- Learning from feedback appears in three forms: Greptile's embedding filter, Uber's per-category thresholds, and Google's URL suppression. The 76% F1 rejection predictor in arXiv 2607.03316 suggests a cheap learned post-filter is feasible.

### Gaps
- Sentry Seer, Devin Review, Ellipsis, and Sourcery architectures were not verified in this pass.
- Bugbot's "Bugbot rules" file format and the CodeRabbit `.coderabbit.yaml` / path instructions were not checked in docs.
- I could not confirm whether PR-Agent's self-reflection scoring of suggestions (scoring each suggestion and dropping low scores) still exists after v0.50.0.

## Cross-cutting: recurring pipeline patterns, production metrics, reported failures

### Takeaway
Most published designs follow this canonical pipeline:

1. Scope filter and context gathering (static or agentic tool use).
2. Candidate generation, often by specialized assistants or several parallel passes.
3. Verification and grading: a second model, majority vote, or confidence threshold.
4. Deduplication: semantic similarity, clustering, or diffing against earlier runs.
5. Category and feedback-based suppression.
6. Posting with in-line feedback buttons.
7. Automated measurement at merge time of whether each comment was addressed.

### Cited Findings
- Generate → grade → filter → consolidate chains at Uber. — [Uber blog](https://www.uber.com/blog/ureview/)
- Detect → filter (RuleChecker → ReviewFilter) at ByteDance. — [arXiv 2501.15134](https://arxiv.org/abs/2501.15134)
- 8 passes → vote → validator → dedup at Cursor V1, later replaced by an agent. — [Cursor blog](https://cursor.com/blog/building-bugbot)
- Review agent → verification agents at CodeRabbit. — [CodeRabbit blog](https://www.coderabbit.ai/blog/the-art-and-science-of-context-engineering)
- Production metrics in use:

  | Metric | System and value | Source |
  |---|---|---|
  | Useful ratio (thumbs) | Google >80% | [AutoCommenter](https://arxiv.org/html/2405.13565v1) |
  | Usefulness | Uber >75% | [Uber](https://www.uber.com/blog/ureview/) |
  | Addressed or resolved in changeset | Uber 65%, Google ~40%, Cursor >70% (AI judge), Greptile 66% [vendor] | [Uber](https://www.uber.com/blog/ureview/); [AutoCommenter](https://arxiv.org/html/2405.13565v1); [Cursor](https://cursor.com/blog/building-bugbot); [Greptile](https://www.greptile.com/blog/greptile-v5) |
  | Outdated rate | ByteDance 26.7% (Go) | [BitsAI-CR](https://arxiv.org/abs/2501.15134) |
  | Resolved before merge plus thumbs | GitHub | [GitHub blog](https://github.blog/ai-and-ml/github-copilot/60-million-copilot-code-reviews-and-counting/) |
  | ActionableToApplied | Meta 19.7% | [MetaMateCR](https://arxiv.org/abs/2507.13499) |
  | Acceptance rate | Graphite (primary metric) | [Braintrust](https://www.braintrust.dev/customers/graphite) |

- Reported failures:
  - Noise, style, and readability comments are disliked. — [Uber](https://www.uber.com/blog/ureview/)
  - Non-actionable or outdated rule references. — [AutoCommenter](https://arxiv.org/html/2405.13565v1)
  - Over-caution after the agentic switch. — [Cursor](https://cursor.com/blog/building-bugbot)
  - Slower human reviews when AI patches were shown. — [MetaMateCR](https://arxiv.org/abs/2507.13499)
  - Offline/online divergence. — [AutoCommenter](https://arxiv.org/html/2405.13565v1)
  - Missing system-design context. — [Uber](https://www.uber.com/blog/ureview/)
  - False positives, redundancy, and misalignment with intent. — [arXiv 2607.03316](https://arxiv.org/abs/2607.03316)

### Inferences
- An automated "addressed/resolved" metric is the de facto production KPI in 2025-2026, measured by AI judge, snapshot diff, or reviewer re-run. Explicit thumbs feedback covers only about 10% of comments (Google), so it is too sparse to serve alone.
- Precision targets cluster at about 75% (Uber, ByteDance). Google calibrated suggested edits at 50% precision, because a fix suggestion is cheaper to ignore than a comment.

### Gaps
- No published system reports recall against an independent ground truth in production. BugBench (Cursor) and AutoCommenter's noisy offline set are internal.

## Independent evidence on real impact

### Takeaway
Independent 2025-2026 academic studies show wide variance in effectiveness. Acceptance of AI comments is below 50% in the wild for at least one major tool (CodeRabbit). Speed gains are not matched by quality gains, and adopted AI suggestions increase code size and complexity. There is no rigorous independent evidence that AI review reduces production bugs.

### Cited Findings
- arXiv 2508.18771 (v1 August 2025, v2 April 2026) studied 16 AI review GitHub Actions, more than 22,000 comments, and 178 repos.
  - Effectiveness "varies widely".
  - Comments are more likely to lead to changes when they are **concise, contain code snippets, are manually triggered, or come from hunk-level tools**.
  - A few tools dominate adoption.
  - — [arXiv 2508.18771](https://arxiv.org/abs/2508.18771)
- CodeRabbit in the wild (arXiv 2607.03316, July 2026): 36.4% accepted and 56.3% rejected across 31k reviews, with agentic reviews more likely invalid. — [arXiv 2607.03316](https://arxiv.org/abs/2607.03316)
- arXiv 2607.13196 studied 1.02M PRs from 207 OSS projects. Gradual AI adoption and rapid AI-agent adoption correlate with faster reviews but **no improvement in review smells**. Rapid LLM adoption increased smells without an efficiency gain. — [arXiv 2607.13196](https://arxiv.org/pdf/2607.13196v1) (search snippet only)
- arXiv 2603.15911 analyzed 278,790 review conversations across 300 OSS projects. Adopted AI-agent suggestions produce **significantly larger increases in code complexity and size** than human suggestions. — [arXiv 2603.15911](https://arxiv.org/pdf/2603.15911) (search snippet only)
- arXiv 2608.21311 found that 8.8% (248,641) of agent-authored PRs received at least one AI review (AI reviewing AI). — [arXiv 2608.21311](https://arxiv.org/html/2608.21311v1) (search snippet only)
- In-company A/B evidence: AutoCommenter showed no significant change in review duration. — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- Microsoft reports a 10-20% median PR completion-time gain, which is self-reported and not a controlled study. — [Microsoft devblog](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)

### Inferences
- Comment-level adoption is well measured. Downstream defect reduction is not. Builders should instrument escaped defects and reverts themselves rather than rely on vendor claims.

### Gaps
- No controlled study found showing that AI review reduces post-merge bugs or incidents.
- Developer surveys (e.g., Stack Overflow or JetBrains 2025-2026 trust figures) were not gathered in this pass.
- Three of the studies above (2607.13196, 2603.15911, 2608.21311) were read from search snippets only, and their numbers should be checked against the full text.
