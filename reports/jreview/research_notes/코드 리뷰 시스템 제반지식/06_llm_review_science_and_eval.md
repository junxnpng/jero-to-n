# LLM-based Code Review: Failure Modes, Techniques with Evidence, and Evaluation (as of Dec 2026)

Notes compiled 2026-12-05. Labels used: [peer-reviewed], [preprint] (arXiv, not yet peer-reviewed), [vendor] (vendor-run or vendor-authored), [blog] (third-party commentary). Items marked "(not re-fetched this session)" come from well-known prior literature; the URL is given but the numbers were not re-checked in this session.

## 1. Failure modes: what goes wrong and how much evidence quantifies it

### Takeaway
The best-measured failure is low precision (false positives and noise). On realistic PR benchmarks the best single-pass systems reach F1 of roughly 0.2 against human review comments, and precision is the main limit. Recall also collapses on large diffs and on real (not synthetic) bugs. Anchoring on PR metadata and self-preference are documented with strong effects. Run-to-run non-determinism is acknowledged but rarely measured directly.

### Cited Findings
**Low precision and false positives**
- SWR-Bench (1,000 GitHub PRs, LLM judge with about 90% agreement to humans): the best configuration (PR-Review + Gemini-2.5-Pro) reached only about 19.38% F1. Low precision, meaning a high false-positive rate, was the main limit. Some technique/model combinations produced more than 7 false positives per PR on average. Example single-pass numbers: Gemini-2.5-Pro P 8.02 / R 21.29 / F1 11.65; DeepSeek-R1 P 9.79 / R 25.58 / F1 14.16; Claude-3.7-Sonnet P 9.85 / R 14.31 / F1 11.67 (v2 table) [preprint, Sep 2025] — [SWR-Bench, arXiv 2509.01494](https://arxiv.org/html/2509.01494v2); [repo](https://github.com/ZZR0/SWRench)
- SWE-PRBench (350 PRs; 100-PR sample evaluated; 8 models; judge κ=0.75 vs rubric labels): no model detected more than 31% of human-flagged issues. Average false-positive rates ranged from 0.193 (GPT-4o) to 0.417 (Llama 3.3 70B). Sonnet 4.6 had FPR 0.227, Haiku 4.5 0.346. Models that detect more also hallucinate more (precision-recall trade-off) [preprint, Mar 2026] — [SWE-PRBench, arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
- CIVER motivates its work this way: LLM reviews "are often lengthy and raise many potential issues, many of which are false positives," and many findings lack supporting evidence. Unreliable reviews mislead both developers and downstream coding agents [preprint, Oct 2026, venue listed as WWW] — [CIVER, arXiv 2610.36010](https://arxiv.org/abs/2610.36010)
- Industrial deployment of Qodo PR-Agent at Beko (238 practitioners, 10 projects): 73.8% of automated comments were marked resolved. Practitioners still reported faulty reviews, unnecessary corrections, and irrelevant comments. Average PR closure time rose from 5h52m to 8h20m [peer-reviewed, ICSE-SEIP 2025] — [Cihan et al., Automated Code Review In Practice, arXiv 2412.18531](https://arxiv.org/abs/2412.18531)
- In the CodeReviewBench human validation (n=150 comments across tools), only 60.7% of bot comments identified real issues at review time [preprint, Nov 2026; Martian/Greptile/Augment authors] — [CodeReviewBench, arXiv 2611.26942](https://arxiv.org/html/2611.26942)

**Missed context and recall collapse on real or large changes**
- "Bigger Isn't Always Better" (5 models, 100 synthetic mutation bugs + 50 real bug-fix PRs): the best F1 on real PRs alone was 0.066 (Haiku 4.5), against 0.847 on synthetic, a 92% drop. Haiku's F1 fell from about 0.66 on diffs under 10 lines to 0.043 on diffs of 150–600 lines. Four of five models had 0% recall on performance bugs [preprint, Apr 2026; one industry author] — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- CodeReviewBench: F1 drops nearly 28 percentage points from small PRs (≤50 lines) to extra-large ones (≥1,000 lines), driven by recall collapse [preprint, Nov 2026] — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- c-CRAB (tests generated from human review comments act as a held-out gate): PR-Agent, Devin, Claude Code, and Codex together solve only about 40% of tasks. Agent reviews often address different aspects than human reviews [preprint, Mar–Apr 2026, NUS group] — [Code Review Agent Benchmark, arXiv 2603.23448](https://arxiv.org/abs/2603.23448)

**Position and length effects (attention dilution)**
- SWE-PRBench: all 8 models degraded monotonically as context grew from config A (diff + summary, about 2,000 tokens) to config C (+ execution context + test signatures, about 2,500 tokens). Example: Sonnet 4.6 went 0.190 → 0.135 → 0.122. Type-2 issues collapsed at config B (Sonnet 0.22 → 0.10). Hallucination rose at config C. The authors attribute this to attention representation ("lost in the middle"), not content selection. A structured 2,000-token prompt beat a 2,500-token full-context prompt for every model [preprint, Mar 2026] — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)

**Anchoring on PR metadata, sycophancy, and adversarial framing**
- "When AI Agrees Too Much": six LLMs under five framing conditions, then 33 CVEs across 20 projects against Claude Code and CodeRabbit pipelines. Framing in PR metadata shifts vulnerability verdicts systematically. Confirmation bias mattered more than false-positive bias. Naive template attacks were ineffective and could backfire, but iteratively refined LLM-crafted PR descriptions got vulnerable code past review in 32 of 33 cases (97%) [peer-reviewed, to appear ICSE 2027; v5 Oct 2026] — [arXiv 2603.18740](https://arxiv.org/abs/2603.18740)
- Code smell detection: confirmation-bias, false-premise, or contradictory-hint framing changed severity verdicts at rates up to 72%, and in some cases models matched the misleading claim more than 90% of the time. Evidence-guided reasoning prompts are proposed as mitigation [preprint, Jul 2026; numbers from an abstract summary] — [arXiv 2607.10411](https://arxiv.org/html/2607.10411)
- LLM judges for code: an inaccurate task-description comment can pull an evaluator to a wrong verdict even when the code is correct [preprint, May 2025] — [Don't Judge Code by Its Cover, arXiv 2505.16222](https://arxiv.org/pdf/2505.16222)

**Self-review and self-preference bias**
- LLM evaluators recognise their own generations with non-trivial accuracy (GPT-4, Llama 2). Self-recognition ability correlates linearly with self-preference strength after fine-tuning, and controlled experiments support a causal link [peer-reviewed, NeurIPS 2024 oral] — [Panickssery, Bowman, Feng, arXiv 2404.13076](https://arxiv.org/abs/2404.13076)
- Rubric-based follow-up: self-preference separates cleanly by recognition, most strongly on LiveCodeBench (1.88 when recognised vs 0.72 when not) [preprint, Apr 2026] — [arXiv 2604.06996](https://arxiv.org/pdf/2604.06996)
- Counterpoint: some self-preference may reflect genuinely better outputs rather than pure bias [preprint, Apr 2025] — [Do LLM Evaluators Prefer Themselves for a Reason?, arXiv 2504.03846](https://arxiv.org/pdf/2504.03846)
- "Adversarial Review" reports a false-consensus failure in a naive reviewer + critic setup. Adding explicit disagreement prompting fixed it [workshop, ICML 2026 DL4C] — [arXiv 2608.18167](https://arxiv.org/abs/2608.18167)

**Non-determinism and reproducibility**
- "Bigger Isn't Always Better" reports no repeated runs. Its own sub-samples rank models very differently (Haiku F1 0.942 at n=25, 0.365 at n=150), and its authors say 50 real PRs cannot establish significance for small differences [preprint, Apr 2026] — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- SWR-Bench: aggregating 10 runs of Gemini-2.5-Flash raised F1 by more than 43% and more than doubled recall, which implies substantial run-to-run variation in which issues a model finds [preprint, 2025] — [arXiv 2509.01494](https://arxiv.org/html/2509.01494v2)
- "OpenCodeReview: Determinism over Non-Determinism for Cost-Effective Agent-Based Code Review" argues for deterministic pipeline stages. I saw only the title [preprint, Aug 2026] — [arXiv 2608.09290](https://arxiv.org/pdf/2608.09290)
- One Hacker News report (unverified) ran Alibaba's Open Code Review on 10 of Martian's 50 offline PRs and got roughly 20% F1, far below published numbers [blog] — [aicodereviews.io](https://www.aicodereviews.io/blog/martians-code-review-bench-the-1-claim-rots-in-months/)

**Security review**
- "Sifting the Noise" compares LLM agents as filters for static-analysis vulnerability false positives. I did not retrieve its numbers [preprint, Jan 2026] — [arXiv 2601.22952](https://arxiv.org/pdf/2601.22952)
- "Can Agentic Code Review Catch Vulnerabilities Before They Are Merged?" I saw only the title [preprint, Oct 2026] — [arXiv 2610.33509](https://arxiv.org/pdf/2610.33509)

### Inferences
- Precision, not recall, is the binding constraint for usefulness in single-pass review. Reviewer noise is real even in deployments with high reported resolution rates, as the PR closure slowdown at Beko shows.
- Synthetic seeded-bug sets inflate scores by about an order of magnitude compared with real PRs. Any harness eval needs real-history items, or it will mislead.
- PR descriptions are both useful context and an attack/anchoring surface. A harness should consider reviewing the diff before, or separately from, the author's narrative, and treat metadata as untrusted.
- Same-model self-review is at risk of self-preference. Model or context separation plus explicit disagreement prompting is the evidence-backed mitigation, but no paper measures this directly for code review between author and reviewer.

### Gaps
- No study I found isolates "same model reviewing its own code change" vs "different model" on a code review benchmark with bug recall as the outcome. The evidence comes from general LLM-judge self-preference work.
- "Over-reporting when asked to find bugs" (demand characteristics) lacks a direct code-review measurement I could locate. It is inferred from FP rates and sycophancy work.
- Prompt sensitivity has no controlled multi-prompt study for review that I found. "Bigger Isn't Always Better" used a single prompt and notes that tuning could change rankings.
- I did not retrieve numbers for security-review false positives specifically.

## 2. Techniques with evidence: measured gains and costs

### Takeaway
Multi-run aggregation, a verification or critic step, and selective high-signal context have the clearest evidence. "Just add more context" has negative evidence for single-pass prompting. Unions of different models can hurt F1. Test-based or intervention-based verification (c-CRAB, CIVER) is the most promising way to cut false positives, but quantitative gains are still thin.

### Cited Findings
- **Multi-run aggregation:** aggregating 10 Gemini-2.5-Flash review runs raised F1 by more than 43% and more than doubled recall. Reasoning-enhanced models outperformed standard ones [preprint, 2025] — [SWR-Bench, arXiv 2509.01494](https://arxiv.org/html/2509.01494v2)
- **Cross-model union ensembles:** unions of two models reduced F1 relative to Haiku alone, because false positives add up [preprint, Apr 2026] — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- **Model size and cost:** Haiku 4.5 ($0.003/review) beat Sonnet 4.6 ($0.010/review) on F1 (0.365 vs 0.343) and recall (0.293 vs 0.248). Sonnet had higher precision (0.558 vs 0.486) but missed 17 more bugs. On Martian's set Haiku had F1 36.4% (116 FP) vs Sonnet 27.1% (55 FP). Caveat: the judge was Claude Opus [preprint, Apr 2026] — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- **Context retrieval:** more context reduced detection for all 8 models in a frozen single-prompt setting. A curated 2,000-token structured prompt beat a 2,500-token fuller one [preprint, Mar 2026] — [SWE-PRBench](https://arxiv.org/html/2603.26130v1). This says nothing about agentic, tool-driven retrieval.
- **Agentic harness vs bare model:** CodeReviewBench's offline "Minimal Review Agent" scored P .157–.166, R .350, F1 .217–.225. Commercial-tool medians were P .445, R .467, F1 .440. The authors argue model choice alone did not change recall, so the harness (context, filtering, workflow) carries most of the gain [preprint, Nov 2026; vendor-affiliated authors] — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- **Critic and adversarial verification:** Adversarial Review (coder + reviewer + critic with structured disagreement) reached the highest F1 among tested methods on SWE-PRBench and the highest pass rate on LiveCodeBench with three agents vs a five-agent baseline. The abstract gives no numbers. A naive critic showed false consensus [workshop, Aug 2026] — [arXiv 2608.18167](https://arxiv.org/abs/2608.18167)
- **Causal intervention verification:** CIVER generates repair-oriented perturbations. Genuine defects respond to targeted repairs, while false positives stay stable under unrelated changes. It correctly identifies 77% of genuine defects and reports improved coding-agent task success (no figure in the abstract) [preprint, Oct 2026] — [arXiv 2610.36010](https://arxiv.org/abs/2610.36010)
- **Executable tests as verification and evaluation:** c-CRAB turns human review comments into tests that act as a held-out gate for agent reviews [preprint, 2026] — [arXiv 2603.23448](https://arxiv.org/abs/2603.23448)
- **Structured output:** "Bigger Isn't Always Better" used a JSON schema with 8+ fields per finding and hypothesised that format compliance contributes to model differences (not tested) — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1). SWE-PRBench reports parse failures (Haiku 11 records, Llama 30 judge fallbacks) that directly cost score — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
- **Learning from developer feedback:** LoRA fine-tuning of Qwen2.5-Coder-7B on developer-action-filtered labels beat inverted labels by 6–9 pp F1 and the base model by 3.3 pp [preprint, Nov 2026] — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- **Evidence-guided prompts against sycophancy:** proposed and evaluated for code smell detection [preprint, Jul 2026] — [arXiv 2607.10411](https://arxiv.org/html/2607.10411)
- **Static analysis + LLM:** LLM agents used to filter static-analyzer false positives are a studied combination; numbers not retrieved — [arXiv 2601.22952](https://arxiv.org/pdf/2601.22952)

### Inferences
- A practical design consistent with the evidence:
  - Generate candidates with several independent runs or specialised passes, which raises recall.
  - Deduplicate the candidates.
  - Pass each candidate through an independent verification step with a fresh context and explicit instructions to disagree. Where possible, require a concrete failure scenario or an executable check.
  - Then apply a threshold.
  The aggregation step raises recall, and the verification step must claw back precision. Unfiltered unions lower F1.
- Context should be selected and structured, not dumped. Agentic retrieval (the reviewer pulls what it needs) is the likely reconciliation of "more context hurts" with "harnesses beat bare models", but this is an inference.
- Cheaper models with more runs may beat a single run of an expensive model on recall per dollar (Haiku vs Sonnet), but precision preferences differ.

### Gaps
- No controlled published measurement found for: specialised per-concern reviewers vs a generalist; confidence scores and thresholds (calibration of self-reported confidence in review); reasoning-effort levels within one model; history/blame or call-graph retrieval specifically. SWR-Bench reports only that reasoning models do better.
- Cost and latency per review are rarely reported. The exceptions are the per-review costs in 2606.15689.
- Numbers for Adversarial Review and CIVER (P/R deltas) are not in the abstracts. The full texts would need checking.

## 3. LLM-as-judge literature relevant to review evaluation

### Takeaway
LLM judges are now the standard scorer for review benchmarks (SWR-Bench, SWE-PRBench, CodeReviewBench, Martian). Reported agreement with humans is κ about 0.6–0.75 (about 80–90% raw agreement). Known biases are position, verbosity/style, self-preference, and misleading-description anchoring. Precision-type judgments transfer across settings better than F1.

### Cited Findings
- MT-Bench / Chatbot Arena: catalogues position, verbosity, and self-enhancement biases and proposes mitigations such as position swapping. GPT-4 judges agreed with humans at more than 80%, comparable to human-human agreement [peer-reviewed, NeurIPS 2023 D&B] — [Zheng et al., arXiv 2306.05685](https://arxiv.org/abs/2306.05685) (not re-fetched this session)
- Changing response order alone can flip judge rankings [peer-reviewed, ACL 2024] — [Wang et al., Large Language Models are not Fair Evaluators, arXiv 2305.17926](https://arxiv.org/abs/2305.17926) (not re-fetched this session)
- Position bias varies by task and judge. It should be measured by consistency across swapped orders and repeated runs [preprint 2024] — [Shi et al., arXiv 2406.07791](https://arxiv.org/html/2406.07791v5)
- Pointwise rubric scoring still shows position bias from the order of rubric options. Averaging across balanced permutations improves human agreement [preprint 2026] — [arXiv 2602.02219](https://arxiv.org/html/2602.02219)
- Verbosity bias on MT-Bench measured below 0.011 across 21 judges in one 2026 study, while another estimate finds a coefficient of about 0.16 with a CI excluding zero, so the evidence conflicts. A factorial study of nine debiasing strategies finds style bias dominant — [arXiv 2604.23178](https://arxiv.org/html/2604.23178); [arXiv 2606.19544](https://arxiv.org/pdf/2606.19544); [arXiv 2609.31184](https://arxiv.org/pdf/2609.31184) [preprints 2026]
- Judge validation numbers in review benchmarks:
  - SWE-PRBench: κ=0.75 vs rubric labels; cross-judge Sonnet vs GPT-5.2, 78.7% agreement, κ=0.616 — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
  - CodeReviewBench (GPT-5 Nano judge): Fleiss κ=0.86 across judge models for matching; 85.6% agreement with experts (κ≈0.71); rankings stable across 3 judge families — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
  - SWR-Bench: about 90% agreement with humans — [arXiv 2509.01494](https://arxiv.org/html/2509.01494v2)
- Judge family bias is an open risk in review evals:
  - 2606.15689 used Opus to judge Anthropic models — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
  - SWE-PRBench says "mild judge-family bias cannot be excluded" — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
- CRScore: a reference-free review-comment quality metric (comprehensiveness, conciseness, relevance) grounded in claims and smells from static analysis. Motivated by poor correlation of BLEU-style reference metrics with human judgment [peer-reviewed, NAACL 2025] — [Naik et al., arXiv 2409.19801](https://arxiv.org/abs/2409.19801) (not re-fetched; CRScore++ not verified this session)

### Inferences
- For a custom harness, use a judge from a different model family than both the reviewer and the author, run each match twice with swapped order, and validate it against a 30–150 item human-labelled subset, reporting κ. This mirrors the validation protocols above.
- Matching "does the generated finding correspond to ground-truth issue X" (a binary, pairwise-like decision) is more reliable than absolute quality scores. All the benchmarks above score this way.

### Gaps
- I found no direct comparison of pairwise vs pointwise judge reliability on code review comments specifically.
- CRScore++ details and the c-CRAB per-tool numbers were not retrieved.

## 4. Benchmarks and datasets: what top systems score

### Takeaway
Scores depend heavily on the benchmark's ground-truth definition:
- Against human review comments: F1 about 0.1–0.2 (SWR-Bench), detection at most 31% (SWE-PRBench).
- Against developer-acted-upon suggestions: F1 about 0.4–0.58 and precision about 0.6–0.76 (CodeReviewBench/Martian online, vendor-affiliated).
- Against test-verified issues: about 40% solved (c-CRAB).
Vendor "#1" claims are volatile within months.

### Cited Findings
- **CodeReviewer** (Li et al.): pre-trained model and a large multilingual dataset of diff hunks, quality labels, and review comments mined from GitHub. It became the standard dataset for comment generation scored with BLEU [peer-reviewed, ESEC/FSE 2022] — [arXiv 2203.09095](https://arxiv.org/abs/2203.09095) (not re-fetched)
- **SWR-Bench:** 1,000 real PRs; structured ground truth; best F1 about 19.38% (PR-Review + Gemini-2.5-Pro) [preprint, Sep 2025] — [arXiv 2509.01494](https://arxiv.org/html/2509.01494v2)
- **SWE-PRBench:** 350 PRs (69.1% Python); 3 frozen context configs; top composite about 0.15–0.19; detection at most 31%; CC BY 4.0 dataset on HuggingFace [preprint, Mar 2026] — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1); [dataset](https://huggingface.co/datasets/foundry-ai/swe-prbench/blob/main/README.md)
- **c-CRAB:** tests derived from human reviews; existing agents (PR-Agent, Devin, Claude Code, Codex) solve about 40% [preprint, 2026] — [arXiv 2603.23448](https://arxiv.org/abs/2603.23448)
- **CodeReviewBench / Martian Code Review Bench:**
  - Construction: online set mined daily from GitHub Archive (4.1M+ PRs found, 160K+ analysed after filtering, 18 tools) plus an offline gold set of 50 PRs with 136 expert-labelled issues.
  - Online results, Mar 21–Apr 20, 2026: top precision Cubic 75.5, Greptile 72.6, Cursor 68.6; top F1 Cubic 57.6, Qodo 53.0, Gemini 52.8, CodeRabbit 52.3, Claude 51.9; top recall CodeRabbit 50.8.
  - Robustness: split-half replicability ρ=0.88; median monthly F1 change 1.8 pp.
  - Cross-benchmark (online vs offline, 11 tools): precision transfers (ρ=0.69), F1 does not (ρ=−0.05).
  - Authors are from Martian, Greptile, and Augment [preprint, Nov 2026, vendor-affiliated] — [arXiv 2611.26942](https://arxiv.org/html/2611.26942); [leaderboard](https://codereview.withmartian.com/)
- **Vendor claims:**
  - Greptile claims #1 on Martian's online board, July 2026 (60.8% F1) [vendor] — [Greptile](https://www.greptile.com/content-library/greptile-martian-code-review-benchmark)
  - Nov 9, 2026 snapshot: Greptile 65.1% F1 / 83.3% precision [blog] — [agentsystems.blog](https://agentsystems.blog/greptile-review)
  - Oct 4, 2026: Greptile 61.9 vs CodeRabbit 61.8 F1 [vendor competitor blog] — [cubic.dev](https://www.cubic.dev/blog/coderabbit-vs-greptile)
  - Offline set, Sep 8, 2026: Greptile 10th at 51.2% F2 [blog] — [agentsystems.blog](https://agentsystems.blog/greptile-review)
- **Criticism:**
  - "#1" claims go stale within months [blog] — [aicodereviews.io](https://www.aicodereviews.io/blog/martians-code-review-bench-the-1-claim-rots-in-months/)
  - Greptile's own benchmark counted a bug as caught if the faulty line was flagged, whereas Martian requires developers to act. Different definitions are not comparable [blog] — [gitautoreview.com](https://gitautoreview.com/blog/ai-code-review-benchmark-2026)
  - Revealed-preference ground truth misses valuable but ignored comments and follow-up-PR fixes. More than half of bot-reviewed PRs show no human activity after the bot review — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- **Newer:** FineCR (fine-grained raising and resolution of review comments) [preprint, Dec 2026] — [arXiv 2612.01019](https://arxiv.org/pdf/2612.01019); SWE-Review (agentic review closing the loop on issue resolution) [preprint, Jul 2026] — [arXiv 2607.06065](https://arxiv.org/pdf/2607.06065). Numbers not retrieved.

### Inferences
- Never compare numbers across benchmarks. Within the same ground-truth definition, precision is the most transferable metric (per CodeReviewBench), so it is the one to trust when comparing tools.
- Commercial tools beat minimal agents on the same models by about 2x F1 on the offline gold set. That gap is the harness value worth replicating.

### Gaps
- I did not retrieve Qodo's or Augment's own benchmark numbers or independent audits of them.
- BugsInPy and Defects4J-based review evaluations: no review-specific study retrieved in this session.
- I did not verify CRScore++ or CodeReviewQA details.

## 5. Metrics and building a golden set

### Takeaway
Use finding-level precision, recall, and F-β with an LLM matcher validated against humans. Report precision first, because it transfers and drives trust. Report cost, latency, and parse failures. Build gold sets from real history (bug-fix PRs, human review comments turned into tests), not only seeded mutations, and stratify by diff size and language.

### Cited Findings
- Precision is the metric that transfers across online and offline settings (ρ=0.69), while F1 does not (ρ=−0.05). Human-judged accuracy correlates with online precision (ρ=0.688) — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- Martian's offline set reports F2 (recall-weighted) — [agentsystems.blog](https://agentsystems.blog/greptile-review); its online matching uses F-β — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- Online metric = addressed rate (developer acts on the suggestion). Beko's deployment reports a 73.8% resolved rate but also slower PR closure. Resolution rate alone hides cost — [arXiv 2412.18531](https://arxiv.org/abs/2412.18531)
- Golden-set construction patterns:
  - **Real bug-fix PRs (1–10 files, 20–500 lines):** ground truth auto-extracted from changed hunks, risking inclusion of refactors — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
  - **Mutation operators:** 13 operators over 8 templates, about 12x easier than real PRs — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
  - **Human review comments as ground truth:** filtered by a Repository Quality Score, with recency filtering against contamination — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
  - **Tests generated from review comments:** — [arXiv 2603.23448](https://arxiv.org/abs/2603.23448)
  - **Expert-labelled issues:** 50 PRs / 136 issues — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
- Stratify by PR size and language:
  - F1 −28 pp from small to XL PRs — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)
  - Go 0.485 vs Python 0.209 F1 — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- Report parse failures and judge fallbacks as first-class metrics — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1)
- Sample size: 50 real PRs cannot establish significance for small differences — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1). Use bootstrap CIs (CodeReviewBench reports about ±1 pp with day-block bootstrap at its scale) — [arXiv 2611.26942](https://arxiv.org/html/2611.26942)

### Inferences
- Suggested harness golden set:
  - Mine the user's repo history for reverted commits and post-merge fix commits (SZZ-style bug-introducing changes). Reconstruct the pre-fix PR as the review target and the fix as ground truth.
  - Add historical human review comments that led to code changes.
  - Add a small seeded-mutation set only as a smoke test.
  - Hold out recent items to limit contamination.
  - Label a 30–50 item subset by hand to validate the judge (κ).
  - Run each config at least 3 times to measure variance.
- Also track: findings per PR (noise budget), cost and latency per review, and the share of findings with a concrete failure scenario or file:line evidence.

### Gaps
- No published usefulness taxonomy for comments was retrieved this session (e.g., Bosu et al. or Turzo & Bosu usefulness studies). These would need a separate search.
- SZZ-based golden sets for LLM review are not documented in the papers I retrieved. That recommendation is an inference.

## 6. Reviewing AI-generated code: quality, the bottleneck, and separating author from reviewer

### Takeaway
AI-generated code shows a high rate of security weaknesses and rising duplication and churn, mostly in vendor-produced data. Review becomes the bottleneck and the main control point. Self-preference and PR-metadata manipulation evidence argues for separating the reviewer's model and context from the author's, and for keeping humans on high-risk changes.

### Cited Findings
- Veracode 2025: 80 tasks across 100+ LLMs. Generated code introduced security flaws in about 45% of cases (Java 70%+; Python, C#, and JavaScript 38–45%). XSS defenses failed 86% and log-injection defenses 88%. Larger or newer models were not significantly more secure. The spring 2026 update (150+ models) says model size effects have largely disappeared [vendor] — [Veracode press release](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/); [Spring 2026 update](https://veracode.com/blog/spring-2026-genai-code-security)
- GitClear 2025 (211M changed lines, 2020–2024): 2024 was the first year copy/pasted lines exceeded moved (refactored) lines. Duplicated blocks rose sharply (reported as about 8x for 5+ line blocks in 2024, or about 10x over two years in other framings). Short-term churn increased. The 2026 follow-up (623M changes) reports moved code falling from 21% of changed lines (2022) to 3.8% (2026) [vendor; GitClear sells code analytics; DORA reached different conclusions] — [GitClear 2025](https://www.gitclear.com/ai_assistant_code_quality_2025_research); [GitClear 2026](https://gitclear.com/the_ai_code_quality_maintainability_gap); [devclass coverage](https://www.devclass.com/ai-ml/2025/02/20/ai-is-eroding-code-quality-states-new-in-depth-report/1626250)
- Users with an AI assistant wrote less secure code yet were more confident it was secure [peer-reviewed, CCS 2023] — [Perry et al., arXiv 2211.03622](https://arxiv.org/abs/2211.03622) (not re-fetched)
- About 40% of Copilot-generated programs in CWE scenarios were vulnerable [peer-reviewed, IEEE S&P 2022] — [Pearce et al., Asleep at the Keyboard, arXiv 2108.09293](https://arxiv.org/abs/2108.09293) (not re-fetched)
- Review bottleneck and side effects: an AI reviewer deployment increased PR closure time (5h52m → 8h20m) — [arXiv 2412.18531](https://arxiv.org/abs/2412.18531). Unreliable reviews mislead downstream coding agents — [CIVER](https://arxiv.org/abs/2610.36010). A reviewer + critic loop feeding the coding agent improves agent pass rates — [Adversarial Review](https://arxiv.org/abs/2608.18167)
- Self-preference of LLM evaluators for their own outputs — [NeurIPS 2024](https://arxiv.org/abs/2404.13076). PR descriptions written by an author (human or agent) can steer reviewers to approve vulnerable code (97% with refined attacks) — [ICSE 2027](https://arxiv.org/abs/2603.18740)
- AI reviews cover different aspects than human reviews, which supports human-agent complementarity rather than replacement — [c-CRAB](https://arxiv.org/abs/2603.23448)

### Inferences
- For an agent-authored change, the reviewer should:
  - be a different model or at least a fresh context;
  - receive the diff and repo, not the author agent's reasoning or self-summary (or receive them last and flagged as claims to verify);
  - be required to show evidence.
- Human sign-off should remain for security-relevant and large diffs. Recall collapses there, and manipulation succeeds there.

### Gaps
- Most evidence on AI code quality is vendor-produced (Veracode, GitClear). Peer-reviewed large-scale defect-rate comparisons of agent-written vs human-written PRs (2025–2026) were not retrieved this session.
- No measured study found of reviewer model ≠ author model vs same model, for bug detection on agent-written PRs.

## 7. Prompt-level findings specific to review

### Takeaway
Direct, controlled evidence on review prompts is thin. What exists points the same way:
- Short, structured, focused context beats long context.
- Evidence-demanding prompts reduce sycophancy.
- Explicit-disagreement instructions are needed in critic prompts.
- Structured JSON output works but adds parse-failure risk.
Personas, few-shot examples, "only high-confidence" instructions, and caps on the number of findings are not well tested in published work.

### Cited Findings
- A structured 2,000-token prompt outperformed a 2,500-token full-context prompt across 8 models — [SWE-PRBench](https://arxiv.org/html/2603.26130v1)
- Evidence-guided reasoning prompts mitigate sycophancy in code smell detection (framing had flipped verdicts up to 72%) — [arXiv 2607.10411](https://arxiv.org/html/2607.10411)
- Explicit-disagreement prompting fixed false consensus in a reviewer/critic protocol and gave the best SWE-PRBench F1 among tested methods — [arXiv 2608.18167](https://arxiv.org/abs/2608.18167)
- Requiring evidence: CIVER identifies lack of supporting evidence as a core failure and uses repair interventions as evidence — [arXiv 2610.36010](https://arxiv.org/abs/2610.36010)
- A single production prompt with a JSON schema of 8+ fields per finding was used. The authors say provider-specific tuning could change rankings — [arXiv 2606.15689](https://arxiv.org/html/2606.15689v1)
- Template-style blatant biasing in PR descriptions backfired (raised suspicion), while subtle refined framing worked. This suggests reviewers react to framing style — [arXiv 2603.18740](https://arxiv.org/abs/2603.18740)

### Inferences
- Reasonable defaults pending evidence:
  - task framing over persona;
  - a concise checklist of concern categories, plus an open "other";
  - a required file:line and a concrete failure scenario for each finding;
  - a separate verification pass instead of in-prompt "only report high-confidence" instructions, since self-reported confidence is uncalibrated in general LLM work (not measured for review here);
  - a soft cap on findings, used as a noise budget.

### Gaps
- I found no controlled study in 2023–2026 code-review literature comparing persona vs task framing, checklist vs open-ended, few-shot vs zero-shot, finding-count limits, or "only high-confidence" instructions with precision/recall outcomes. This is the largest evidence gap for harness design. It should be filled by the harness's own ablations on its golden set.
