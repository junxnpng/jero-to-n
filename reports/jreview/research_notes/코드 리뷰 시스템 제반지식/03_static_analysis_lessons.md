# Lessons from deploying automated program analysis in code review (pre-LLM and alongside)

Method note: figures below were read from the full text of the PDFs (Sadowski CACM 2018, Sadowski ICSE 2015 Tricorder, Distefano CACM 2019, Wessel CSCW 2021, Amazon "developer-analyzer interactions") unless marked "snippet-only" or "unverified". Not covered because pages were unreachable or yielded no usable text: Johnson et al. 2013 full text, Microsoft, Uber Piranha, SonarQube quality-gate thresholds, clang-tidy, SapFix/Sapienz. See Gaps.

Key URLs used:
- Tricorder ICSE 2015 (PDF): https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf
- Lessons at Google, CACM 2018 (PDF): https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf
- Scaling Static Analyses at Facebook, CACM 2019 (PDF): https://6826.csail.mit.edu/2020/papers/facebook-infer-cacm.pdf
- SWE at Google ch. 20: https://abseil.io/resources/swe-book/html/ch20.html

## 1. Google Tricorder and the Google static analysis lessons

### Takeaway
Google's rules: show findings in code review (and the compiler for near-zero-FP checks), never in a dashboard; measure "effective" false positives from developer behaviour; keep review-time checks under 10% effective FP; give fixes; keep a "Not useful" feedback loop that auto-disables noisy analyzers.

### Cited Findings
**Definitions and thresholds**
- "Effective false positive" = an issue where developers did not take positive action after seeing it. An incorrect report that is fixed anyway for readability/maintainability is NOT an effective FP; a true fault the developer did not understand and ignored IS one. Rationale: developer perception decides, not tool authors. — [CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf)
- Tricorder paper's version: to an analysis writer an FP is an incorrect report; to a developer it is "any report that they did not want to see"; hence "effective false positive". Some analyses have FPs in theory but not in practice. — [Tricorder ICSE 2015](https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)
- Code-review checks may have up to 10% effective FPs ("Developers should feel the check is pointing out an actual issue at least 90% of the time"); expectation is that review feedback is not perfect and authors evaluate it. — [CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf)
- Tricorder footnote: the 10% threshold "matches that used by other analysis platforms such as Coverity". Vetting method: run the analyzer on existing code and manually check a statistically sound sample. — [Tricorder](https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)
- Criteria for new Tricorder analyzers: (1) easy to understand, clear fix (cyclomatic complexity or location-based fault prediction explicitly fail this bar); (2) <10% effective FP; (3) potential for significant impact. — Tricorder, same URL
- Not-useful rate = NOT_USEFUL / (NOT_USEFUL + PLEASE_FIX + APPLY_FIX). Rate >= 10% puts the analyzer "on probation" (author must show progress); above 25% the team "may decide to turn the analyzer off immediately", though in practice they work with the author. Small-audience analyzers are tolerated more. — Tricorder, same URL
- CACM 2018 phrases the policy as: if the "Not useful" vs "Please fix" ratio goes above 10%, the Tricorder team disables the analyzer until authors improve it; this happened several times (sub-checks removed/revised) but rarely permanently. — [CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf)
- Analyzer "contract": Tricorder may disable an analyzer if nobody fixes bugs filed against it, resource use hurts the platform, or results annoy developers. — Tricorder

**Compile-time vs review-time**
- Build-breaking checks (Error Prone, Clang) must have effectively zero effective FP and <5% compile overhead; "Ideally, we only show results that cause builds to fail, as we have found warnings shown when building are often ignored." — Tricorder
- Compiler-check criteria: easy to understand; actionable/easy to fix (ideally with mechanically applicable suggested fix); no effective false positives ("never stop the build for correct code"); correctness only, not style. Process: run the check over the whole codebase (ClangMR, JavacFlume), auto-generate fixes, split via Rosie into per-project changes, then flip the check to a compiler ERROR. The Clang team found developers ignored compiler warnings. — [CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf)
- Developers were twice as likely to say an error was a significant bug when they met it as a compiler error than when sent a changelist fixing it (survey cited as evidence that early display changes perception). — Tricorder
- Survey of developers receiving auto-generated fixes to checked-in code: 57% happy, 41% neutral, 2% negative ("It just created busywork for me"). — CACM 2018
- By January 2018 Google had a compiler-warnings-free default for C++ and Java; all analysis results appear as compiler errors or in code review. — CACM 2018

**Why review time, not dashboards (the FindBugs history)**
- Attempt 1 (2006): nightly FindBugs + dashboard. Found hundreds of bugs, "saw little use" because the dashboard sat outside the usual workflow and separating new from old issues was distracting. — CACM 2018
- Attempt 2: BugBot triaged and filed bugs. 2009 Fixit week: engineers reviewed 3,954 warnings (42% of 9,473), 44% (1,746) of reviewed led to a bug filed, but only 16% (640) were actually fixed. "Manually triaging issues and filing bug reports is not sustainable at a large scale." — CACM 2018
- Attempt 3: FindBugs posted in code review; discontinued in 2011 when the review tool was replaced; reasons: effective FPs caused loss of confidence, and per-developer customization produced inconsistent views of results. — CACM 2018
- "Finding bugs in checked-in code (that may already be deployed and running without user-visible problems) is too late." Tools must be integrated and on by default; Google has no management mandate to use them. — CACM 2018
- Review-time placement also gives peer accountability: the reviewer sees whether the author ignored results. Optional analyzers are enabled per project (not per user) so all team members see the same results. — Tricorder; [SWE at Google ch.20](https://abseil.io/resources/swe-book/html/ch20.html)
- Earlier tools (Coverity, Klocwork, FindBugs, fault prediction) "largely fallen out of use due to problems with workflow integration, scaling, and false positives"; some showed results too late, others too early (in the editor); "when developers have to navigate to a dashboard or run a standalone command line tool, analysis usage drops off." — Tricorder
- Only changed lines shown by default for most analyses, to keep results relevant; reviewers can opt in to unchanged lines (some analyses show on all lines). — Tricorder
- Latency: mean review of more than one line lasts over 1 hour; analyses expected to finish in 5-10 minutes (ideally much less). — Tricorder
- Reviewers can click "Please fix"; reviewers typically withhold approval until all comments, manual and automated, are addressed. — CACM 2018

**Fixes and feedback loop**
- Analyzers are encouraged to ship fixes; fixes can be previewed and applied in the review tool (Preview Fix / Apply Fix); benefits: clarify the result and lower the bar to fixing. — Tricorder
- Scale (Jan 2018): ~50,000 review changes/day; peak 3 analysis runs/s; "Please fix" clicked >5,000 times/day; authors applied automated fixes ~3,000 times/day; "Not useful" clicks ~250/day. — CACM 2018 (note: the abseil SWE-book page summary says "thousands" and 250; the CACM figure of 5,000 is from the PDF text)
- Tricorder (ICSE 2015) reported ~93,000 analysis results per day (snippet-level from search; PDF line 68 confirms "some 93,000 analysis results"). — Tricorder
- Feedback: "Not useful" auto-files a bug to the analyzer owner. For one analyzer 75% of all bugs filed were due to misinterpretation of message wording and fixed by changing text or linking docs. Example: a Guava printf check that accepts only %s got a "Not useful" bug about weekly until the message was reworded. — Tricorder; CACM 2018
- "Do not just find bugs, fix them": analysis teams are accountable for fixes, not issue counts; "analysis tools measure their utility by the number of issues they identify, while integration attempts fail due to the low number of bugs actually fixed". Google tracks fixed issues, surveys sentiment. — CACM 2018
- SWE-book summary: per-analyzer false-positive budget; overall effective FP rate just below 5%; IDE analyses ideally <100 ms (secondary summary of the chapter via fetch tool; verify against chapter before quoting). — [SWE at Google ch.20](https://abseil.io/resources/swe-book/html/ch20.html)

**Johnson et al. 2013**
- ICSE 2013, Johnson, Song, Murphy-Hill, Bowdidge: interviewed 20 developers; found developers see value but are hampered by false positives and how warnings are presented/understood. Only abstract-level info verified through a search snippet. — [Google Research page](https://research.google/pubs/why-dont-software-developers-use-static-analysis-tools-to-find-bugs/); [ICSE page](https://2013.icse-conferences.org/content/why-dont-software-developers-use-static-analysis-tools-find-bugs.html)

### Inferences
- The "effective FP" definition is the most transferable idea for LLM review bots: measure action (resolved/applied) and explicit dismissals, not truth labels.
- Google uses two distinct bars: ~0% FP for blocking, <10% for advisory; plus a separate "Not useful" ratio (10% probation / 25% off) as the operational trigger.

### Gaps
- Tricorder's exact Fig. 2 click statistics and the pilot survey figures were not extracted.
- Johnson 2013 findings and quotes beyond the abstract.

## 2. Meta/Facebook: Infer, Zoncolan, diff time vs batch

### Takeaway
Same analysis, same FP rate (<20% estimated): batch deployment gave near-zero fix rate; diff-time bot comments gave >70%. Zoncolan's action rate is >80%. Timeliness and context-switch cost, not accuracy alone, drive action.

### Cited Findings
- Batch first: Infer ran nightly over the Android codebase; the team hand-assigned 20-30 issues to developers; "almost none of them were acted on", fix rate "near zero", despite working the FP rate down to what they thought was "less than 20%". Switched to diff time: fix rate "rocketed to over 70%"; "same program analysis, with same false positive rate". — [CACM 2019](https://6826.csail.mit.edu/2020/papers/facebook-infer-cacm.pdf)
- Explanation: at diff time the bot is in the tool where developers already discuss code, so the context-switch problem is largely solved; timeliness matters ("if a bot were to run for an hour..." too slow). — CACM 2019
- Definition: fix rate = proportion of reported issues developers resolved. Caveat: the 70% is for one striking case (Infer's general diff analysis), not all analyzers; concurrency (RacerD) analysis fix rate was roughly 50% as of March 2018, lower but accepted because concurrency bugs are hard to debug (tradeoff between action rate and severity). — CACM 2019
- Speed: Infer diff analysis ~15 minutes on average; Zoncolan processes >100M lines of Hack in <30 minutes (whole-program analysis; incremental diff-time versions). An hour-long analysis is "too slow for diff-time". — CACM 2019
- Zoncolan: action rate above 80%, about 11 "missed bugs" at press time; 43.3% of severe security bugs (SEV 3-5) detected via Zoncolan; 211 severe issues prevented at diff time vs 122 on master; overall actioned ratio close to 80%. — CACM 2019
- Zoncolan categories are promoted from the security-engineer dashboard to diff analysis only after tuning/filtering (e.g. by trace length). FP alarms are filed to the tool team with an explanation. — CACM 2019
- Authors say they do not claim true/false positive rates; they focus on action rate and observed missed bugs, and note that fewer FPs generally means more false negatives. — CACM 2019; [search summary of abstract](https://research.facebook.com/publications/scaling-static-analyses-at-facebook/)
- Headline impact: Infer has helped fix >100,000 reported issues before production; Zoncolan thousands of security/privacy fixes. — Meta research page above
- Infer paper quote on tradeoff: an engineer states "without Infer, multithreading in News Feed would not have been tenable". — CACM 2019
- Meta's LLM-era "MetaMateCR" accepted rate 10.5% of actionable comments / 21.2% of patches shown (snippet-only, from search result summarizing arXiv 2507.13499; not verified at source). — [arXiv 2507.13499](https://arxiv.org/pdf/2507.13499)

### Inferences
- "Action rate" (not precision) is the metric Meta optimizes; it explicitly depends on deployment placement.
- Whole-program, slow analyses must be demoted to batch, with security experts triaging, and only promoted to diff time after signal improvement.

### Gaps
- SapFix/Sapienz figures and "move fast" quotes not retrieved. Later Meta signal-quality work beyond MetaMateCR not found.

## 3. Other organizations: Amazon, GitHub, Uber, Microsoft, SonarQube, others

### Takeaway
Evidence beyond Google/Meta is thinner and often vendor-reported. Amazon shows developer ratings are too sparse to use (<5%) so replies/code changes are the better signal; GitHub reports speed, not acceptance; Uber's NullAway shows build-time deployment is viable if overhead is ~10%.

### Cited Findings
- Amazon (AWS) CodeGuru analysis at internal code review: developers rate static analyzer comments in <5% of cases (studies cited), so ratings are "too noisy and sparse"; >15% of CodeGuru comments get at least one human reply (30% on average for the top 100 rules); proposes mapping reply conversations to sentiment/intent to suppress or improve rules. — [Cirisci et al., Amazon Science](https://cdn.amazon.science/e7/c5/a2912e944e758962bb1668e6aafe/understanding-developer-analyzer-interactions-in-code-reviews.pdf)
- Google AutoCommenter (ML-based, on top of the Tricorder-style review UI): ~54% useful ratio from developer feedback (60% rater study), target 80%; after suppressing non-actionable URL-linked best practices 66%/74%; only ~10% of review comments and 2% of IDE diagnostics got explicit feedback; est. ~40% comment resolution (80% of 40 manually checked pair-diffs resolved by author); chose "very high precision" over recall; A/B showed no significant change in review duration. — [arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)
- GitHub Copilot Autofix (public beta May-July 2024): median time to commit fix for PR-time CodeQL alerts 28 min vs 1.5 hours manually (~3x); XSS 22 min vs almost 3 hours; SQL injection 18 min vs 3.7 hours. The post reports no acceptance, dismissal or accuracy rates; data cover new PR alerts only. — [GitHub blog](https://github.blog/news-insights/product-news/secure-code-more-than-three-times-faster-with-copilot-autofix/) (fetched via blog.github.com redirect)
- Uber NullAway: reports ~10% build-time overhead in Uber's measurements (2017 blog), allowing it to run on every Android build; paper reports 1.15x overhead vs 2.8-5.1x for comparable tools, and uses targeted unsound assumptions to cut false positives. Note: search summary gave both 10% and 15%/22% production figures; verify. — [NullAway paper](https://arxiv.org/abs/1907.02127v1); [GitHub README](https://github.com/uber/NullAway)
- SonarQube: "Clean as You Code" — quality gates and new-code period focus on code added or modified recently, so teams are not overwhelmed by legacy issues; new-code baseline default is previous version, option "number of days" default 30, max 90. — [SonarQube docs](https://docs.sonarsource.com/sonarqube-server/latest/user-guide/clean-as-you-code/)
- Amazon CodeGuru Reviewer: AWS docs state no new repository associations after November 7, 2025 (service closed to new users); vendor FP claims unmeasured. — [AWS docs, via search snippet](https://docs.aws.amazon.com/codeguru/latest/reviewer-ug/how-codeguru-reviewer-works.html)
- An empirical study of 16 GitHub AI review actions found refactoring comments accepted at 18.2%/18.6% vs 4.8%/5.2% for functional ones (snippet-only, LLM-era; another researcher's scope). — see search summary of [arXiv 2507.13499 related list]; unverified here.

### Inferences
- Across sources, explicit-feedback participation is low (2-10%), so action-based signals (code change after comment, replies) are needed alongside buttons.
- Overhead budgets are explicit: <5% compile (Google), ~10% (Uber).

### Gaps
- Microsoft (CodeFlow, PREfast/Code Analysis, CloudBuild analyzers) action rates: no source retrieved.
- Uber Piranha: no source found. Error Prone and clang-tidy independent action-rate data: only via Google papers above.
- SonarQube default quality-gate numeric thresholds not retrieved. GitHub CodeQL PR alert fix rates not retrieved.

## 4. Alert fatigue, bot noise, trust

### Takeaway
Wessel et al. (CSCW 2021) show bot noise (verbosity, too many actions, unrequested tasks) is the central complaint among maintainers; Google data show trust is lost quickly when effective FPs appear.

### Cited Findings
- Wessel et al. interviewed 21 practitioners (maintainers, contributors, bot developers) and identified 17 general challenges; noise "a recurrent and central problem" disrupting communication and workflow; causes include verbosity, too many actions, and unrequested/undesirable tasks. Configuration difficulty is another recurrent issue (limited configuration (3), burden to set up configuration files (2)). — [CSCW 2021 PDF](https://users.ime.usp.br/~gerosa/papers/CSCW2021Wessel.pdf); [arXiv](https://arxiv.org/abs/2103.13950)
- Interview-mentioned strategies (member-checking): e.g. "re-designing" countermeasures proposed by a participant; full list of mitigations not extracted. — same PDF
- Google: FindBugs review integration failed since effective FPs "caused developers to lose confidence in the tool." "If a tool wastes developer time with false positives and low-priority issues, developers will lose faith and ignore results." — [CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf)
- Facebook: FPs "tend to lead to apathy toward reported alarms"; FP/FN tradeoff. — [CACM 2019](https://6826.csail.mit.edu/2020/papers/facebook-infer-cacm.pdf)
- Tricorder: trust "is quickly lost if they do not understand the tool's output". — Tricorder

### Inferences
- Noise is two things: wrong findings (FP) and right-but-unwanted volume/verbosity; Google's design addresses the first with thresholds and the second with changed-lines-only, severity filtering and per-project config.

### Gaps
- Wessel's recommended mitigations list and other alert-fatigue studies (e.g. security alert dismissal rates) were not retrieved.

## 5. General design rules (synthesis from verified sources)

### Takeaway
Rules with source support:

### Cited Findings
1. Integrate into existing workflow and enable by default; dashboards/CLI fail (Google 2006 dashboard; Facebook batch near-0%). — Google CACM; Facebook CACM
2. Show at review time on changed lines; opt in for other lines (Tricorder; SonarQube new-code focus).
3. Budget effective-FP: ~0% for blocking checks, <10% for advisory review (Google). Meta judged by action rate (>70% diff-time Infer; >80% Zoncolan).
4. Findings must be actionable with a fix where possible; tool teams own fixing, not counting (Google).
5. Feedback loop with owners and automatic disabling (Not useful >=10% probation, >25% off) (Tricorder). Low explicit-feedback participation (2-10%, <5% at Amazon) means also use implicit signals.
6. Teams own enabled analyzers per project, not per user, so everyone sees the same results; per-user customization produced inconsistent views and contributed to the FindBugs integration ending (CACM 2018; Tricorder).
7. Severity/tiering: blocking in compiler only for correctness (not style); review-time for important-but-imperfect; nightly code-search layer for noisy analyses with a cleanup team; tradeoff between action rate and severity (Meta concurrency ~50% accepted). — Tricorder; CACM 2019
8. Latency: Google review analyses 5-10 minutes max; Infer ~15 min; IDE sub-100 ms (summary). 
9. Style and formatting: fix automatically; Tricorder says style issues should be fixed automatically and review tool already posted style/formatting results before FindBugs (CACM 2018; abseil summary). Roll out new blocking checks by mass-fixing the codebase first (ClangMR/Rosie), then flipping to error.

### Inferences (division of labour; mostly my synthesis)
- Deterministic tools (formatter, linter, type checker, compiler errors, tests, CI) should own anything decidable with ~0% FP; the review layer (human or LLM) should be reserved for judgment, with advisory automation held to the <10% effective-FP budget. AutoCommenter's finding that 66% of top-50 comment categories involve violations traditional static analysis cannot easily detect (arXiv 2405.13565) is the one verified datapoint on what remains for ML/judgment-based review.
- The sources do not give a "never leave to humans" list explicitly; this is inferred from the compiler-check criteria (understandable, mechanically fixable, correctness-only, ~0% FP).

### Gaps
- No source gave empirical evidence on when blocking merges is optimal beyond Google's compile/presubmit split (e.g. "DO NOT SUBMIT" presubmit blocking, per abseil summary).
- No head-to-head LLM vs static analyzer comparison was retrieved beyond AutoCommenter's complementary claim.
