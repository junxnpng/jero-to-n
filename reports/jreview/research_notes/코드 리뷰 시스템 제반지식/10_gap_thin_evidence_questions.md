# Gap round: thin-evidence questions in LLM code review design (as of Dec 2026)

Scope note: This round follows up on the gaps listed in 04 and 06. Each finding is labelled **[peer-reviewed]**, **[workshop]**, **[preprint]** or **[vendor]**, with a date. **CR** means direct code-review evidence and **ADJ** means adjacent-domain evidence. Numbers were read from the paper body (HTML) where marked "full text". Otherwise they come from the abstract. Many 2026 arXiv preprints are not yet peer-reviewed, and several contain internal inconsistencies, which are noted where found.

## Q1. Prompt design for review: persona, checklist, few-shot, finding caps, "only high-confidence", required evidence

### Takeaway
No controlled code-review study isolates checklist vs open-ended prompts, finding-count caps, or "only report high-confidence issues" instructions. That absence is confirmed again this round. The few ablations that exist point three ways. Persona prompts slightly hurt GPT-3.5 on review-comment generation. Asking the model to explain and fix (a form of "requiring evidence") raises false rejection of correct code. Output-format choice inside a verifier (conclusion-first) moved precision by about 12 points in one industrial system.

### Cited Findings
- **Persona hurts (CR, peer-reviewed, ICSE 2025):** For GPT-3.5, including a persona lowered CodeBLEU by 1.33–19.13% zero-shot and 0.15–0.90% few-shot. The authors recommend few-shot without a persona. Fine-tuning beat both. The metric is similarity to a reference, not bug precision. — [Pornprasit & Tantithamthavorn, arXiv 2402.00905](https://arxiv.org/abs/2402.00905)
- **Persona in general (ADJ):** A 2026 paper summarises prior work as finding persona prompting inconsistent, with random or negative effects across four LLM families. This is secondary and not verified in the original. — [arXiv 2603.22717 (search snippet)](https://arxiv.org/pdf/2603.22717)
- **SecLLMHolmes (ADJ: vulnerability detection, peer-reviewed, IEEE S&P 2024):** 228 code scenarios, eight dimensions including prompt diversity. It describes role prompts ("security expert") as standard, and its conclusion is that no LLM reached satisfactory, robust vulnerability detection. I did not extract an isolated persona ablation number. — [Ullah et al., arXiv 2312.12575](https://arxiv.org/abs/2312.12575)
- **Component ablation (CR/security, preprint, Oct 2025):** In iCodeReviewer, removing the "prompt experts" (mixture of specialised security prompts) left precision almost unchanged (75.48 → 75.26) while recall fell from 62.68 to 43.30. Specialised prompts mainly bought recall. — [iCodeReviewer, arXiv 2510.12186](https://arxiv.org/pdf/2510.12186)
- **Requiring explanation and fix raises false positives (CR-adjacent: conformance judgement):**
  - Original study: prompts that require explanations and proposed corrections raise misjudgement rates, and LLMs often label correct code defective [preprint, Feb 2026] — [Jin & Chen, arXiv 2603.00539](https://arxiv.org/abs/2603.00539)
  - Replication on audited benchmarks (6 models, Python/Java): explain-and-fix raised false rejection by **+5.4 pp** over a verdict alone. With adjudicated labels it was 3.7% vs 5.9%. The original reported 60.7% false rejection, but this replication found 20.3% under the original scoring. When the reviewer correctly rejected buggy code, its fix passed tests 93.1% of the time. The projection per 100 submissions (10 buggy) is +2.0 false rejections and 9.2 passing fixes [preprint, 29 Nov 2026] — [Farrag, arXiv 2611.39209](https://arxiv.org/abs/2611.39209v1)
- **Output-format ablation in a verifier (CR, preprint, Jan 2025; ByteDance BitsAI-CR, full text):** ReviewFilter format. Direct Conclusion scored P 63.27% / R 77.50%. Reasoning-First scored P 65.80% / R 81.80% at 31.0 s per sample. **Conclusion-First** scored **P 77.09% / R 69.00%** at 1.7 s per sample. Adding ReviewFilter after RuleChecker raised precision from 57.03% to 65.59% while recall fell from 45.50% to 39.77% (Table 2; the text gives 54.50% → 67.12%, an inconsistency). — [BitsAI-CR, arXiv 2501.15134](https://arxiv.org/html/2501.15134)
- **Exploration-nudging prompts (CR, preprint, Oct 2026, Microsoft authors):** On CRBugBench, scaling compute "helps most through prompt changes". Exploration-nudging prompts gained up to 5.8% at 10% higher cost. The abstract does not name the metric. — [Yang et al., arXiv 2610.13668](https://arxiv.org/abs/2610.13668)
- **Agent-prompt bias toward recall (CR, preprint, Mar 2026):** CR-Bench's agent prompt removes only obvious false positives with a "when in doubt, keep it" rule. It is not ablated. — [CR-Bench, arXiv 2603.11078](https://arxiv.org/html/2603.11078v1)
- **Few-shot (CR, peer-reviewed, ICSE 2025):** Few-shot without persona was the best non-fine-tuned GPT-3.5 strategy — [arXiv 2402.00905](https://arxiv.org/abs/2402.00905). A separate study tested k = 3 and 5 for comment generation (numbers not retrieved) — [arXiv 2411.10129](https://arxiv.org/pdf/2411.10129)
- **Adversarial Review prompt ablation (CR, workshop, ICML 2026 DL4C, full text):** Adding a "text constraint" to the critic prompt raised SWE-PRBench F1 from **0.457 to 0.533**. This was the largest prompt-level delta found in this round. — [arXiv 2608.18167](https://arxiv.org/html/2608.18167)

### Inferences
- Asking the generator to justify and fix each finding is not a free precision gain. It can increase false accusations of correct code, though the fixes are useful when the code really is buggy. Evidence requirements look better placed in a separate verifier step, whose format matters (BitsAI-CR conclusion-first).
- Specialised prompts and personas appear to move recall more than precision.

### Gaps
- No published ablation in code review, bug finding or vulnerability detection of (a) a cap on the number of findings, (b) an "only report high-confidence issues" instruction, (c) checklist vs open-ended prompts, measured with precision or recall. This is a confirmed absence after targeted searches.
- The persona evidence uses CodeBLEU (similarity to reference), not defect precision.

## Q2. Confidence scores for review findings: calibration, thresholds, verbalized vs logprob, scoring vs binary

### Takeaway
No paper measures calibration of verbalized confidence attached to code-review findings. Adjacent code evidence shows that verbalized confidence is badly miscalibrated (ECE about 0.25–0.48), that token-probability confidence is worse (ECE about 0.8), and that sampling consistency calibrates well but needs multiple generations. Industrial systems (Uber, BitsAI-CR, Bugbot) use confidence scores or voting but publish no threshold sweeps. The closest measured substitute for thresholds is cross-run voting or intersection.

### Cited Findings
- **Security calibration of code LLMs (ADJ: correctness of generated code, preprint, 30 Jun 2026, full text):** On SALLM, ECE was:
  - **verbalized:** GPT-4o-mini 0.456–0.481, Gemini-2.0-Flash 0.247–0.263, Qwen3-Coder-Next 0.408–0.421;
  - **token probability:** about 0.79–0.81;
  - **sampling consistency:** about 0.00–0.01, but with no per-sample discrimination. Self-consistency prompting reached about 0.07.

  At a verbalized-confidence threshold of ≥0.8, "False Trust" (high-confidence and insecure) was about 33.9% for GPT-4o-mini, 17.5% for Gemini, and 38.3% for Qwen3-Coder-Next. It was 83–85% with token probability. The authors recommend confidence only as a relative triage signal. Execution gating cut ECE by 31–39%. — [Siddiq, Rahman, Santos, arXiv 2606.31159](https://arxiv.org/html/2606.31159v1)
- **Code models are not calibrated out of the box; Platt scaling helps (ADJ, peer-reviewed, ICSE 2025):** — [Spiess et al., arXiv 2402.02047](https://arxiv.org/abs/2402.02047) (the abstract gives no numbers)
- **General verbalized-confidence work (ADJ, peer-reviewed, ICLR 2026):** Verbalized confidence is often badly miscalibrated because of suggestibility. DiNCo normalises against self-generated distractors. — [ICLR 2026 paper](https://proceedings.iclr.cc/paper_files/paper/2026/file/c50bf8e50041545841e28c0b052f76d0-Paper-Conference.pdf); [arXiv 2509.25532](https://arxiv.org/html/2509.25532v1)
- **Fine-grained calibration for automated code revision (ADJ/CR, preprint, Apr 2026):** It exists, but I did not retrieve its numbers. — [arXiv 2604.06723](https://arxiv.org/pdf/2604.06723)
- **Uber uReview (CR, vendor/engineering blog, 2025):**
  - A second prompt scores each comment's confidence, and thresholds are set per assistant × language × category from feedback.
  - There is no threshold sweep. The only reported ablation is generator × grader pairing: Claude-4-Sonnet with o4-mini-high as grader was best, and GPT-4.1 as grader was 4.5 points lower in F-score.
  - Usefulness is above 75%, and over 65% of comments are addressed. — [Uber blog](https://www.uber.com/blog/ureview/)
- **BitsAI-CR (CR, preprint, Jan 2025):** It uses a binary LLM verifier (ReviewFilter), not numeric confidence. The paper reports no confidence-score or model-size ablation. Peak online precision was 75.0%. — [arXiv 2501.15134](https://arxiv.org/html/2501.15134)
- **Cursor Bugbot (CR, vendor, 15 Jan 2026):**
  - About 40 experiments raised the resolution rate from 52% to over 70%, while bugs flagged per run rose from 0.4 to 0.7.
  - Parallel passes with majority voting were "one of the most effective early gains". Agreement across passes was treated as a signal that a bug is real. A secondary source says 8 passes with randomised diff order, dropping bugs found by only one pass.
  - The largest gain came from moving to a fully agentic design. A later post reports a resolution rate of about 78–80%. — [Building a better Bugbot](https://cursor.com/blog/building-bugbot); [Bugbot learning](https://cursor.com/blog/bugbot-learning)
- **Voting and intersection as a confidence proxy (CR: repo-level bug finding, preprint, 26 Oct 2026, full text):** Only 57–63% of one run's findings reappear in another run. Intersecting runs raised precision (GPT-5.6 Luna 7.0% → 10.5%), and the union raised recall (Muse Spark 15.9% → 26.7%). — [PROBE, arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)
- **Binary verification vs judge baselines (CR, preprint, Oct 2026, full text):** On AACR-Bench, the frozen reviewer scored P 0.72 / AUROC 0.57. Self-Reflection scored P 0.70 / AUROC 0.56. An LLM Verifier scored P 0.73 / AUROC 0.58. CIVER scored P 0.77 / AUROC 0.60. AUROC values around 0.56–0.60 show that LLM-based validity scoring of findings barely beats chance on that benchmark. — [CIVER, arXiv 2610.36010](https://arxiv.org/html/2610.36010)

### Inferences
- A numeric "confidence 0–1" from the reviewer is unlikely to be calibrated. It can still rank findings, but a fixed threshold copied from elsewhere is unjustified. Agreement across runs and models, plus execution or test evidence, has better support as a filter.
- Thresholds need per-category tuning against local feedback, as Uber does, not global defaults.

### Gaps
- No study reports calibration (ECE or reliability diagram) of verbalized confidence on review findings, or precision-at-threshold curves for review comments. This is confirmed absent.
- No head-to-head of numeric scoring vs binary validation for review findings. There is also no logprob vs verbalized comparison on review findings; the comparison exists only for generated-code security.

## Q3. Specialised per-concern reviewers vs one generalist; multi-agent debate vs single agent

### Takeaway
The only controlled comparison found, at matched backbone, favours the single agent. Specialised per-dimension multi-agent reviewers used 10–30x more tokens and gave less concise, less relevant comments with no refinement benefit. Critic-style multi-agent setups help only when the critic is prompted to disagree in a structured way. A naive critic was worse than a single reviewer.

### Cited Findings
- **"When Single Agent Is Enough" (CR, preprint, 24 Oct 2026, UC Irvine / Wollongong, full text):** GPT-4o-mini at temperature 0, on 328 Java instances from CuRev.
  - Hydra Reviewer (18 dimension-specialist agents) scored conciseness 6.28, relevance 8.27, valid 89.3%.
  - The single-prompt merge of the same 18 prompts (C-ChatGPT) scored 7.42, 8.72, 94.7%.
  - SA-ReAct scored valid 97.8% vs MA-ReAct 79.6%. MA-ReAct had more "accurate" comments (74.9% vs 63.6%).
  - Tokens per instance: Hydra 47,222 vs C-ChatGPT 1,610, and MA-ReAct 35,031 vs SA-ReAct 3,667.
  - Refined patches from Hydra comments had significantly more issues in 15 of 18 dimensions.
  - The study has no security- or performance-specific comparison. Security Compliance scores were low for all systems. — [Li, Dam, Ahmed, arXiv 2611.23283](https://arxiv.org/html/2611.23283)
- **Agent frameworks on SE tasks (ADJ: vulnerability detection, preprint, Nov 2025):** Single-agent systems held a slight advantage over multi-agent systems in vulnerability detection. — [arXiv 2511.00872](https://arxiv.org/pdf/2511.00872)
- **Adversarial Review (CR + code generation, workshop, ICML 2026 DL4C, full text):** All runs used Claude Sonnet 4.5 at medium reasoning, with GPT-5.2 as the judge (κ = 0.75 vs humans).
  - SWE-PRBench F1 (100 PRs): AR + text constraint **0.533**, two reviewers 0.503, MARS (5 agents) 0.501, single reviewer 0.495, **AR with naive critic 0.457**.
  - LiveCodeBench: AR 87% (43/57 hard) vs MARS 82% vs single reviewer 77%.
  - SWE-bench Verified: AR 75.2% vs MARS 72.6% vs zero-shot 71.6%, at about 4.5x the tokens of zero-shot.
  - False consensus is shown only through case studies and is not measured as a rate. The text says MARS scored 85% while Table 1 says 82%. — [arXiv 2608.18167](https://arxiv.org/html/2608.18167)
- **Specialised security prompts within one system (CR/security, preprint):** iCodeReviewer's prompt experts raised recall from 43.30 to 62.68 at flat precision. — [arXiv 2510.12186](https://arxiv.org/pdf/2510.12186)
- **Agentic vs single-turn review (CR, preprint, Jul 2026):** RRR (reported as "resolved", per the search snippet) went from 44.1% for the best single-turn setup to 52.6% for agentic review. This compares agentic vs single-turn, not specialist vs generalist. — [SWE-Review, arXiv 2607.06065](https://arxiv.org/pdf/2607.06065)
- **Vendor claims (vendor):**
  - Qodo argues for multi-agent review — [Qodo blog](https://www.qodo.ai/blog/single-agent-vs-multi-agent-code-review/)
  - Augment says standard review should be single-agent, with multi-agent reserved for domain-specialised parallel review — [Augment guide](https://www.augmentcode.com/guides/single-agent-vs-multi-agent-ai)
  - diffray claims −87% false positives and 3x more bugs, with no methodology — [diffray](https://diffray.ai/blog/single-agent-vs-multi-agent-ai/)

### Inferences
- The default should be one strong generalist reviewer with tools. Add a critic or verifier only with explicit disagreement prompting. Specialist fan-out has no published support at matched model and budget, though it may buy recall for a narrow domain such as security.

### Gaps
- No matched-budget comparison of security, performance, test and style specialists against a generalist on a defect benchmark with a frontier model. The only controlled study used GPT-4o-mini and Java only.
- No multi-agent debate study for bug finding with precision and recall beyond Adversarial Review's F1.

## Q4. Reasoning effort and model size effects on review precision and recall

### Takeaway
There is now direct evidence. Higher reasoning effort and stronger models mostly add findings and recall, while precision stays roughly flat or drops. The best effort level differs by model. Cheaper models at high effort can match expensive models at medium effort.

### Cited Findings
- **PROBE (CR-adjacent: repo-level bug auditing against bugs maintainers later fixed, preprint, 26 Oct 2026, LogicStar/ETH, full text):** 2,457 bugs in 20 repos.
  - All configurations stayed under 21% recall and at most 8.1% precision.
  - GPT-5.6 Luna effort sweep: low 5.3% recall ($8), medium 7.6% (P 7.0%, $15), xhigh 17.3% (P 7.1%, $131).
  - GPT-5.6 Sol: low 11.4%, medium 16.9%, high 20.8% (P 6.7%, $1,185).
  - Number of findings vs recall: Pearson r = 0.94. Precision "barely changes".
  - DeepSeek V4.1 Flash at high effort had the best F1 (10.5) at $73.
  - Because maintainers keep fixing bugs after the window, the authors estimate a perfect finder would reach only 26–47% precision. — [arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)
- **Qodo model benchmark (CR, vendor, 12 Oct 2026):** 125 PRs with 703 real bugs traced back to the PRs that introduced them, with Claude Sonnet 4.6 as the judge.
  - Raising reasoning "usually increases recall and lowers precision". Claude Opus 5.5 scored F1 56.8 / P 60.2 at high effort and F1 54.0 / P 54.4 at xhigh.
  - Gemini 3.8 Flash had the highest precision (71.0%) but 35.1% recall. Claude Haiku 4.5 scored F1 30.4.
  - "The best reasoning level is different for every model… measured, not assumed." Some figures in the text are inconsistent. — [Qodo blog](https://www.qodo.ai/blog/which-llm-should-review-your-code/)
- **CRBugBench (CR, preprint, Oct 2026, Microsoft authors):** 1,000 OSS and 800 proprietary review tasks. The best agent (claude-opus-5 with copilot-cli) catches 71.9% of bugs within its top-5 comments, up from 47.7% for opus-4.6 five months earlier. Performance drops sharply on proprietary repos. — [arXiv 2610.13668](https://arxiv.org/abs/2610.13668)
- **Practitioner study (CR, blog, not peer-reviewed):** High effort showed no gain over medium in 17 of 22 head-to-heads and cost more in 20 of them. — [harnesseval](https://dsifry.github.io/harnesseval/)
- **SWR-Bench (CR, preprint, 2025):** Reasoning models do better (from the earlier round). — [arXiv 2509.01494](https://arxiv.org/html/2509.01494v2)

### Inferences
- Effort is a recall knob. Raise it when a precision filter (voting, verification) follows. Otherwise expect more noise. Tune effort per model on the local golden set.

### Gaps
- PROBE is whole-repo auditing, not diff review. Qodo is a vendor source. No peer-reviewed study of thinking-budget effects on PR-diff review.

## Q5. Same-model vs different-model reviewer for AI-written code

### Takeaway
There is now some direct evidence, all from preprints or workshops. Cross-model review is asymmetric: a stronger reviewer helps a weaker author, but a weaker reviewer can harm a stronger author's code. Mixing contexts and models covers more injected errors than repeating the same model. Errors are correlated across models: agents find bugs that resemble each other's more than the bugs humans fix.

### Cited Findings
- **Cross-Model LLM Code Review (CR-adjacent: review of solutions, workshop, Agentic SE @ KDD'26, 22 Jul 2026):** 116 LiveCodeBench tasks. The reviewer could not run tests.
  - Codex drafts (71.6%): Claude review raised them to **89.7%**, Codex self-review to 84.5%.
  - Claude drafts (91.4%): Codex review **lowered** them to 82.8%, while Claude self-review left them at 91.4%. — [Xiang et al., arXiv 2607.21656](https://arxiv.org/abs/2607.21656)
- **When Does a Second Model Help? (ADJ/CR: 30 artifacts including 10 code modules, 150 injected errors, preprint, single author, Oct 2026, full text):** The generator was Claude Opus 4.6.
  - Best single condition: cross-model GPT-5.4 at F1 32.3 / recall 38.4, vs same-model fresh-context review at 28.6 and same-session self-review at 27.1.
  - Union of one fresh-context and one cross-model review covered 56.7% vs 42.7% for two fresh-context reviews (p = .006). Against two cross-model reviews the gain was not significant.
  - Jaccard overlap: same-model across sessions 52–62%, cross-condition 36.5–46.1%. — [Song, arXiv 2610.01471](https://arxiv.org/html/2610.01471)
- **PROBE correlated-error evidence (preprint, full text):** Within a bug type, Luna runs overlap with each other a median of 6.3x more than with human fixes. Bugs found by all nine Luna runs were found by other models 87% of the time, vs 5% for bugs no Luna run found. Agents over-report wrong arithmetic or comparisons (18.5% vs 9.9% for maintainers) and under-find missing branches (7.7% vs 18.0%). — [arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)
- **Self-preference with legitimate component (ADJ, preprint, Apr 2025):** On verifiable tasks including code generation, stronger models self-prefer more and much of it tracks real quality. Harmful self-preference persists when the evaluator was wrong as the generator. — [Chen et al., arXiv 2504.03846](https://arxiv.org/html/2504.03846v2)
- **Self-recognition causes self-preference (ADJ, peer-reviewed, NeurIPS 2024):** — [Panickssery et al., arXiv 2404.13076](https://arxiv.org/abs/2404.13076)
- **AI-to-AI review in the wild (CR, peer-reviewed, ESEM 2026 emerging results):** 248,641 AI-authored PRs had AI reviews. Cross-product review covered 45,269 PRs and same-product review 208,145. For 3 of 4 dual-role reviewers, the same-product group got 58–65% more comments per PR (small effect sizes). The study has no defect-detection outcome. — [Selvanayagam & Ghaleb, arXiv 2608.21311](https://arxiv.org/abs/2608.21311)

### Inferences
- Use a reviewer at least as strong as the author model. Prefer a different model family or at least a fresh context. A union of different-model reviews raises coverage, but a weaker cross-model reviewer of strong code adds false rejections. Correlated errors mean even cross-model review will share blind spots, such as missing-branch bugs.

### Gaps
- No study on real PR diffs (as opposed to LiveCodeBench solutions or injected errors) measures bug recall for same-model vs cross-model review of AI-authored code. No peer-reviewed full-conference paper exists on this.

## Q6. Does AI review reduce post-merge defects? Effects on human reviewers

### Takeaway
No controlled or quasi-experimental study shows that AI code review reduces post-merge defects or incidents. That absence is confirmed. The best causal evidence on human behaviour is a controlled experiment showing anchoring: reviewers focus where the LLM points, find more low-severity issues but not more high-severity ones, and save no time. The field data point is that no-review rates predict more agentic maintenance burden.

### Cited Findings
- **Controlled experiment, 29 professional developers, more than 50 h of recorded reviews (CR, preprint Nov 2024; listed in later work as peer-reviewed, venue not confirmed here):** With an LLM review, reviewers found more low-severity issues but not more high-severity ones. Their attention concentrated on the locations the LLM indicated. It "did not result in saved time" and did not increase confidence. A snippet cites 89% adoption of LLM findings, not verified in the full text. — [Tufano et al., arXiv 2411.11401](https://arxiv.org/abs/2411.11401)
- **Industrial deployment (CR, peer-reviewed, ICSE-SEIP 2025):** PR closure time rose from 5h52m to 8h20m, and 73.8% of comments were resolved (from the earlier round). — [arXiv 2412.18531](https://arxiv.org/abs/2412.18531)
- **Post-merge fate of agentic code (ADJ, preprint, 10 Jul 2026):** 182 repos. Agentic contributions need significantly more corrective maintenance and introduce more security weaknesses. Each +10 pp in a project's no-review rate is associated with about +6% agentic maintenance burden. This is observational, and it covers review presence, not AI review. — [Xia & Miller, arXiv 2607.09902](https://arxiv.org/abs/2607.09902)
- **Author-side drift scores (CR-adjacent, preprint, Jul 2026):** A quasi-experimental trend study found that showing drift scores reduced misalignment. Its "zero defects" claim has no control group. — [arXiv 2607.29516](https://arxiv.org/pdf/2607.29516)
- **Google AutoCommenter and suggested edits (CR, from the earlier round):** No significant effect on review speed in A/B tests. — see 04 notes.
- **Programmer overconfidence (ADJ, preprint, 2026):** 86 programmers overestimated their ability to judge LLM assertions. — [arXiv 2607.08885 via emergentmind](https://www.emergentmind.com/papers/2607.08885)
- **Uncontrolled vendor/secondary claims (vendor, low quality):** A claimed 23% post-merge defect drop at one 45-developer company, and PanDev claims that AI-only review raised severity-1 incidents. Neither is verified. — [ResearchGate](https://www.researchgate.net/publication/403967630_Large_Language_Models_as_Code_Reviewers_Automated_Software_Quality_Assessment); [exceeds.ai](https://blog.exceeds.ai/github-copilot-review/)

### Inferences
- Expect AI review to shift human attention, not to reduce defects automatically. Keep humans on high-severity, non-local reasoning, and avoid presenting AI findings as a complete list.

### Gaps
- No RCT, difference-in-differences or other quasi-experimental study of AI-review adoption on post-merge defects or incidents. No measured automation-bias rate for code reviewers beyond the Tufano experiment.

## Q7. Details missed earlier: Adversarial Review, CIVER, CRScore++, CodeReviewQA, FineCR, Qodo and Augment numbers

### Takeaway
The headline gains are modest when read in full text. CIVER improves precision by about 0.04–0.05 and cuts false positives per PR by about 23% on AACR-Bench, and its "77%" claim does not match its tables. Adversarial Review gains about 0.04 F1 over a single reviewer. Vendor tool benchmarks put the top systems at about 60–65% precision and 50–55% recall on their own datasets.

### Cited Findings
- **Adversarial Review** (full numbers in Q3): 0.533 vs 0.495 single reviewer on SWE-PRBench F1, a gain of +0.038. LiveCodeBench +10 pp over the single reviewer. [workshop, Aug 2026] — [arXiv 2608.18167](https://arxiv.org/html/2608.18167)
- **CIVER (preprint, Oct 2026, venue listed as WWW, full text):** The reviewer was gpt-5.6, with about 9.04M trainable parameters.
  - AACR-Bench: CIVER P 0.77 / R 0.57 / F1 0.65 vs frozen reviewer 0.72 / 0.58 / 0.64. False positives per PR fell from 2.14 to 1.65 (about −23%), and comments per PR from 7.6 to 6.0.
  - CRScore set: F1 0.43 vs 0.38 for an LLM judge. An always-negative baseline had higher accuracy (0.83 vs 0.76).
  - Coding-agent table: 0.61 with no review, 0.53 with a false review, 0.93 with a true review. That last row uses true reviews, not CIVER output.
  - "77%" appears in the abstract, but the tables give PairAcc 0.84–0.89 and recall 0.73.
  - Baselines are "inspired by", not reproductions. No variance is reported. — [arXiv 2610.36010](https://arxiv.org/html/2610.36010)
- **CRScore++ (preprint, May 2025, CMU, full text):**
  - Setup: SFT, then DPO, with a GPT-4o-mini teacher and Qwen2.5-Coder 3B/7B students, using verifiable static-analysis tool feedback plus AI feedback.
  - Python 3B comprehensiveness went from 0.43 zero-shot to 0.67. Training on CodeReviewer references alone gave 0.10.
  - Trained on Python only, it transferred to Java (0.64) and JavaScript (0.62). Human Likert comprehensiveness went from 2.79 to 3.91 on 100 changes.
  - Tool hints in the prompt alone gave only 0.43 → 0.47.
  - The judge is GPT-4o-mini. The reported annotator agreement is inconsistent (0.65 vs κ 0.7). — [arXiv 2506.00296](https://arxiv.org/html/2506.00296v1)
- **CodeReviewQA (peer-reviewed, ACL Findings 2025, Univ. of Melbourne):** It splits code refinement into three multiple-choice probes: change-type recognition, change localisation, and solution identification. About 900 manually verified examples in 9 languages, 72 LLMs evaluated. Per-model numbers were not retrieved. — [ACL Anthology](https://aclanthology.org/2025.findings-acl.476); [arXiv 2503.16167](https://arxiv.org/html/2503.16167v2)
- **FineCR (preprint, 1 Dec 2026):** 500 actionable comments from 240 PRs in 10 SWE-bench Python repos (349 instances), with 14 fine-grained criteria, each linked to its resolution commit.
  - Raised every reviewer issue: GPT-5.6 Luna 45.8%, Qwen3-Coder-30B-A3B 25.8%, Qwen3.5-9B 26.4%.
  - Correct resolution patch: 86.0%, 57.3%, 46.4%.
  - Models ask for tests but rarely notice when existing tests don't verify the intended behaviour. — [arXiv 2612.01019](https://arxiv.org/abs/2612.01019)
- **CodeFuse-CR-Bench (preprint, Sep 2025):** 601 instances from 70 Python projects. Gemini 2.5 Pro was best. — [arXiv 2509.14856](https://arxiv.org/html/2509.14856v1)
- **Augment (vendor, Dec 2025):** 50 PRs from Sentry, Grafana, Cal.com, Discourse and Keycloak, in precision / recall / F:
  - Augment 65/55/59 (the launch post says recall of about 57)
  - Cursor Bugbot 60/41/49
  - Greptile 45/45/45
  - Codex Code Review 68/29/41
  - CodeRabbit 36/43/39
  - Claude Code about 23/51
  - GitHub Copilot about 20/34

  These are self-run, and the author of the dataset is also a competitor. — [Augment benchmark](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results)
- **Qodo (vendor, Oct 2026):** This publishes model benchmarks (Q4), not a product vs competitor table in that post. On the Martian/CodeReviewBench online leaderboard (from the earlier round), Qodo F1 was 53.0. — [Qodo blog](https://www.qodo.ai/blog/which-llm-should-review-your-code/); [Martian leaderboard](https://codereview.withmartian.com/)
- **GitHub ReviewBench (vendor-run open benchmark, Jan 2026):** Reports grounded and augmented P/R/F1. No Augment or Qodo scores were found on it. — [GitHub blog](https://github.blog/2026-01-14-reviewbench-an-open-benchmark-for-ai-code-review/)

### Inferences
- Treat each vendor's own benchmark as a ranking that favours its author. The independent-ish CodeReviewBench and the Martian leaderboard put the top tools at about 0.5–0.58 F1, consistent with the vendor numbers once self-favouring is allowed for.

### Gaps
- Per-model CodeReviewQA scores, and CIVER's results on CodeReviewBench and Review4Repair, were not extracted.

## Q8. Evaluation-set construction: SZZ, reverts, fix links, seeded defects, judge validation

### Takeaway
Mining bug-introducing PRs from later fixes is now the dominant recipe for review benchmarks (Qodo, CRBugBench, PROBE). SZZ alone is noisy: on Linux it reaches precision about 0.4–0.6 and recall about 0.4–0.6. Developer-provided links such as Linux "Fixes:" tags are the best oracle. LLM-assisted SZZ adds a few points. Recent benchmarks validate LLM judges against humans at κ about 0.75–0.77 or matcher precision and recall about 98%.

### Cited Findings
- **SZZ accuracy on Linux with a developer-informed "Fixes:" oracle (peer-reviewed lineage; arXiv v2 Jun 2024, full text):** 76,046 fix commits.
  - B-SZZ P 0.42 / R 0.58 / F1 0.49; R-SZZ P 0.59 / R 0.45 / F1 0.51; L-SZZ 0.57 / 0.43; MA-SZZ 0.40 / 0.55.
  - 17.47% of fixes are "ghost" commits (deletion-free) that SZZ cannot trace. Removing ghosts raises recall by 22.2%.
  - A manual check found that 81% of "Fixes:" tags clearly point to the cause. — [Lyu et al., arXiv 2308.05060](https://arxiv.org/html/2308.05060v2)
- **Developer-informed oracle (peer-reviewed, ICSE 2021; extended in JSS 2023):** Bug-inducing commits that the fixers explicitly reported, 2,304 instances in the extension. R-SZZ was best of 9 variants. — [Rosa et al., arXiv 2102.03300](https://arxiv.org/abs/2102.03300); [JSS 2023](https://susi.usi.ch/documents/329460/files/Lanza_2023_Elsevier_JSS.pdf)
- **SZZ for pull requests (preprint 2022):** — [arXiv 2209.03311](https://arxiv.org/pdf/2209.03311) (not read)
- **LLM4SZZ (peer-reviewed, ISSTA 2025):** Precision +2.4 to +9.2% and F1 +6.9 to +16.0% over baselines. Recall is still about 0.55 on Linux. AgentSZZ claims up to +27.2% F1 over LLM4SZZ [preprint, unverified]. — [arXiv 2504.01404](https://arxiv.org/abs/2504.01404); [AgentSZZ arXiv 2604.02665](https://arxiv.org/html/2604.02665v1)
- **Benchmarks built from later fixes:**
  - Qodo: 125 PRs and 703 bugs traced back to the introducing PRs [vendor] — [Qodo](https://www.qodo.ai/blog/which-llm-should-review-your-code/)
  - CRBugBench: human-verified bugs paired with introducing PRs, 1,000 OSS + 800 proprietary tasks [preprint] — [arXiv 2610.13668](https://arxiv.org/abs/2610.13668)
  - PROBE: bugs fixed over 18 months, mapped onto a snapshot. An agent flagged 8.5% of the reference bugs as wrong, with κ = 0.29 on manual relabel. The reference set is inherently incomplete, which caps achievable precision at 26–47% [preprint] — [arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)
  - FineCR: comments linked to resolution commits — [arXiv 2612.01019](https://arxiv.org/abs/2612.01019)
- **Seeded defects:** The cross-model study planted 5 errors of typed categories per artifact (150 total) — [arXiv 2610.01471](https://arxiv.org/html/2610.01471). The explain-and-fix replication found the MBPP verification code never called its assertions, so 79 "correct" programs were defective. Seeded and benchmark labels need auditing — [arXiv 2611.39209](https://arxiv.org/abs/2611.39209v1)
- **Judge validation against humans:**
  - SWE-PRBench judge (GPT-5.2): κ = 0.75 — [arXiv 2608.18167](https://arxiv.org/html/2608.18167)
  - PROBE matcher (Gemini 3.5 Flash) vs 67 expert matches: P 98.8% / R 97.6% over 5 runs. The validity panel agreed with manual grading on 131 findings 93% of the time (κ = 0.77) — [arXiv 2610.35987](https://arxiv.org/html/2610.35987v1)
  - CRScore++ judge validated with Likert annotators at about 0.65–0.7 agreement — [arXiv 2506.00296](https://arxiv.org/html/2506.00296v1)
  - An LLM judge of bot-comment usefulness had high recall but lower precision, because developers didn't fix comments that were valid — [arXiv 2604.24525](https://arxiv.org/pdf/2604.24525)

### Inferences
- For a custom harness: prefer explicit fix links (Fixes: tags, issue references, reverts) over raw SZZ, hand-verify a sample, and treat unmatched findings as "unknown" rather than false positives, since the reference set is incomplete. Validate the matcher LLM on 50–100 hand-labelled pairs and report κ.

### Gaps
- No paper found that specifically evaluates reverted commits as a ground-truth source for LLM review benchmarks. Revert-based mining is not documented in the retrieved review benchmarks.
- Exact per-variant precision and recall in Rosa et al. JSS 2023 were not extracted.
