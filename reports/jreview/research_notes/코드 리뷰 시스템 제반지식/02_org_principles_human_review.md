# Organizational principles for human code review (Google, Microsoft, Meta, Linux, Chromium, Kubernetes, GitLab, Thoughtbot, Palantir, comment-convention systems)

Note on method: quotes marked "verbatim" were returned by page fetches with quotation marks; paraphrases are labelled. WebFetch passes pages through a small summarizer, so exact wording should be spot-checked before being put in a user-facing rule. Fetched in Dec 2026.

## 1. Google: public eng-practices (reviewer guide and author guide)

### Takeaway
Google's central rule is "approve once the change definitely improves overall code health, even if it is not perfect". Everything else (what to look for, comment labels, speed, small CLs, escalation) hangs off that rule. Facts and style-guide authority beat personal preference.

### Cited Findings
- Standard: reviewers "should favor approving a CL once it is in a state where it definitely improves the overall code health" of the system, even if not perfect. Nothing justifies submitting changes that clearly worsen code health (except emergencies). "there is no such thing as 'perfect' code—there is only _better_ code." Non-essential points should be marked optional with a "Nit:" prefix. — [The Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html)
- Principles: technical facts and data overrule opinions and personal preference; the style guide is the final authority on style (points it does not cover are personal preference; follow existing code, else accept the author's choice); design decisions rest on principles, not opinion, and if several approaches are equally valid the reviewer accepts the author's preference; otherwise a reviewer may ask the author to be consistent with the codebase if that does not worsen code health. — [Standard](https://google.github.io/eng-practices/review/reviewer/standard.html)
- Conflict resolution: try to reach consensus first; then a face-to-face/video chat (record the outcome as a CL comment); then escalate (team discussion, tech lead, maintainer, eng manager). "Don't let a CL sit around because the author and the reviewer can't come to an agreement." — [Standard](https://google.github.io/eng-practices/review/reviewer/standard.html)
- What to look for (verbatim fragments): Design: "The most important thing to cover in a review is the overall design of the CL." Functionality: "Does this CL do what the developer intended?" Complexity: "Is the CL more complex than it should be?" Tests: "Will the tests actually fail when the code is broken?" Naming: "Did the developer pick good names for everything?" Comments: "Usually comments are useful when they explain why some code exists." Style: follow the style guides; Consistency: "the style guide is the absolute authority." Documentation: check the CL "also updates associated documentation" when it changes how users build, test, interact with or release code. Every line: "look at every line of code that you have been assigned to review." Good things: tell the developer when they did something well. — [What to look for](https://google.github.io/eng-practices/review/reviewer/looking-for.html)
- Comment writing: "it is important to be courteous and respectful"; comment on the code, not the developer; explain why ("helps the developer understand why you are making your comment"); "strike an appropriate balance between pointing out problems and providing direct guidance"; "in general it is the developer's responsibility to fix a CL, not the reviewer's." — [How to write code review comments](https://google.github.io/eng-practices/review/reviewer/comments.html)
- Severity labels: reviewers should "label the severity of [their] comments, differentiating required changes from guidelines or suggestions." Nit: "This is a minor thing. Technically you should do it, but it won't hugely impact things." Optional (or Consider): "I think this may be a good idea, but it's not strictly required." FYI: "I don't expect you to do this in this CL, but you may find this interesting to think about for the future." — [Comments](https://google.github.io/eng-practices/review/reviewer/comments.html)
- Speed: "One business day is the maximum time it should take to respond to a code review request." Individual responses being quick matters more than the whole process being quick. LGTM-with-comments is allowed when the author will reliably address the comments, they are optional, or minor; say which applies. Ask authors to split very large CLs; if it cannot be split, comment on the overall design and send it back. Across time zones, respond before the author's day ends. — [Speed of code reviews](https://google.github.io/eng-practices/review/reviewer/speed.html)
- Small CLs: "the right size for a CL is one self-contained change" (one thing, usually part of a feature). "100 lines is usually a reasonable size for a CL, and 1000 lines is usually too large, but it's up to the judgment of your reviewer"; file count also matters. Small CLs are reviewed faster and more thoroughly, less likely to introduce bugs, easier to roll back. "It's usually best to do refactorings in a separate CL from feature changes or bug fixes" (small local cleanups excepted). "CLs should include related test code." — [Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html)
- Pushback/disagreement (author guide): "think collaboratively, not combatively or defensively"; "courtesy and respect should always be a first priority"; first step is consensus with the reviewer; "Never respond in anger to code review comments." If a reviewer is confused, "your first response should be to clarify the code itself", else add a code comment explaining why; replies only in the review tool do not help future readers. — [Handling reviewer comments](https://google.github.io/eng-practices/review/developer/handling-comments.html)
- CL description: first line is a short, standalone, imperative summary ("Delete the FizzBuzz RPC and replace it with the new system."), blank line, then a body explaining the problem, why this approach, shortcomings, background (bug numbers, benchmarks, design doc links, with enough context if links die). Bad examples: "Fix bug", "Fix build", "Add patch", "Phase 1", "kill weird URLs". Re-check the description matches the final change before submit. — [CL descriptions](https://google.github.io/eng-practices/review/developer/cl-descriptions.html)

### Inferences
- An automated reviewer can adopt directly: (a) bias toward approval when net-positive, (b) mandatory severity labelling with a Nit/Optional/FYI equivalent, (c) "explain why" in every comment, (d) skip style points not backed by a style guide/linter, (e) flag oversized or mixed-concern changes, (f) check description-vs-diff consistency.
- Google's "Nit" is explicitly "technically you should do it", i.e. a low-severity must-ish, whereas Optional/FYI are truly non-binding; Conventional Comments' nitpick is "trivial preference-based", so the two are not identical.

### Gaps
- Did not fetch the remaining eng-practices pages (navigating a CL in chunks, emergencies, "CL author's guide: writing good CLs" index). Not verified here.

## 2. Google research: "Modern Code Review: A Case Study at Google" (Sadowski et al., ICSE-SEIP 2018) and SWE at Google

### Takeaway
Google reviews are small, fast, and mostly single-reviewer; comprehension/maintainability and knowledge sharing, not only bug finding, are the stated purposes. Approval is a bundle of three checks: LGTM, ownership, readability.

### Cited Findings
- Data basis: 12 interviews, a survey of 44 respondents, and logs of 9 million reviewed changes. — [Sadowski et al. 2018 (PDF)](https://sback.it/publications/icse2018seip.pdf)
- Frequency: median developer authors about 3 changes/week (80% fewer than 7); median changes reviewed per week is 4 (80% of reviewers fewer than 10). — same paper
- Latency: initial feedback median under an hour for small changes and about 5 hours for very large; overall median latency for the whole review under 4 hours; compared by the paper to 14.7-19.8 hours median time to approval at Microsoft/AMD/Chrome OS in Rigby and Bird, and 24 hours in another Microsoft study. During the week 70% of changes are committed less than 24 hours after being mailed for review. — same paper
- Size: over 35% of changes modify a single file, about 90% fewer than 10 files; over 10% modify a single line; median lines modified is 24 (versus AMD 44, Lucent 263; OSS 11-32). — same paper
- Reviewers: fewer than 25% of changes have more than one reviewer; over 99% have at most five; median reviewer count 1; comments per change grow with size, peaking around 12.5 for changes of about 1250 lines. Unlike Rigby and Bird's "two reviewers is optimal", Google sees more reviewers produce more comments. — same paper
- Finding 4 (paraphrase from text): Google review converged to markedly quicker reviews and smaller changes than other studied projects; one reviewer is often deemed sufficient. "The majority of changes are small, have one reviewer and no comments other than the authorization to commit." — same paper
- Ownership and readability: changes need approval from a directory owner and from someone with "readability" certification in the language (or the author holding them); typically one reviewer can satisfy all requirements. Critique is the review tool; static-analysis results are shown in it via Tricorder. Reviewers are suggested by a tool that finds the smallest set covering ownership/readability. — same paper
- Motivation: the paper says the main focus at Google is on readability/understandability and maintainability, in line with the historical reasons code review was introduced; defect finding is welcomed but not the only focus (paraphrase of paper's finding). — same paper
- SWE at Google ch. 9 "Code Review": almost every change reviewed. Benefits listed: "Checks code correctness", "Ensures the code change is comprehensible to other engineers", "Enforces consistency across the codebase", "Psychologically promotes team ownership", "Enables knowledge sharing", "Provides a historical record". Authors say comprehension is the primary benefit. Three approvals: LGTM ("A correctness and comprehension check from another engineer"), owner approval, readability approval. Best practices: be polite and professional; defer to authors on approach unless deficient; changes "limited to about 200 lines of code"; "Most code reviews at Google are reviewed by precisely one reviewer"; automate (presubmit runs static analysis, linters, formatters); good descriptions; expect feedback "within 24 (working) hours"; about 35% of changes touch a single file. Bug fixes should address only the bug; large-scale automated changes get narrow review. — [SWE at Google, ch. 9](https://abseil.io/resources/swe-book/html/ch09.html)

### Inferences
- Google's numbers (median 24 lines, 1 reviewer, <4h) are the benchmark most org guidance implicitly relies on; a bot that expects large diffs is outside this distribution.
- The "three approvals" model separates correctness/comprehension from ownership (gatekeeping) from language idiom, which maps naturally onto distinct automated check categories.

### Gaps
- SWE book chapter 19 (Critique) was not fetched; Critique details only come from the 2018 paper. Google's review-time static-analysis criteria (<10% false positives etc.) were seen in a locally cached PDF whose URL was not recorded, so they were dropped from the notes.
- The ICSE paper's exact motivation percentages from the survey were not extracted.

## 3. Microsoft: engineering playbook and research

### Takeaway
Microsoft's playbook is a concrete reviewer checklist (business logic, tests, readability, error handling, security/PII, concurrency) plus author rules; Bosu et al. find useful comments are mostly functional/defect comments and usefulness falls as change size rises.

### Cited Findings
- Principle: peer review on every pull request / check-in to a shared branch; goals are improving quality, learning and growing, and shared understanding. Links to Google's practices as external reference. — [Code-With Engineering Playbook: Code Reviews](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/)
- Reviewer focus: "The correctness of the business logic embodied in the code"; "The correctness of any new or changed tests"; "The 'readability' and maintainability of the overall design decisions"; the team's per-language checklist of common errors. Rules: "Read every line changed"; ask the author to clarify; do not necessarily run the PR; read in a logical order; "Don't block the current PR due to issues that are out of scope." — [Reviewer guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/reviewer-guidance/)
- Culture/tone rules (verbatim): "What matters is a bug caught, not who made it, not who found it, not who fixed it."; "Prefix a 'point of polish' with 'Nit:'."; "Avoid language that points fingers like 'you' but rather use 'we' or 'this line'"; "Prefer asking questions above making statements."; "If you make a direct comment, explain why the code needs to be changed, preferably with an example." — [Reviewer guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/reviewer-guidance/)
- Two-pass structure: first design pass (does the description make sense; do all changes logically belong in this PR; docs/README updated; UI changes have GIF/photo; do interactions fit existing architecture and patterns), then code quality pass: complexity (single responsibility; "If a method has greater than 3 arguments, it is potentially overly complex."; unneeded functionality), naming, error handling ("handled gracefully and explicitly"), functionality (race conditions in parallel code, optimization, security flaws, customer-specific info in names, PII/EUII handling and logging), style (extraneous comments, style guide), tests ("Tests should always be committed in the same PR as the code itself."; sensible assumptions; edge cases). — same page
- Author rules: descriptive title ("easily (in one short sentence) understand what a PR is about"); description of "what has been changed and why"; add reviewers with project/language expertise; resolve comments once done; "won't fix" only with reasoning; "If the requested change is within the scope of the task, 'I'll do it later' is not an acceptable reason!"; out-of-scope requests become a new work item; ask clarifications in the review not in private chat; add a checklist of PR objectives; link a work item; annotate large PRs with explanations. — [Author guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/author-guidance/)
- Playbook also has pages for a PR template, FAQ, inclusion in code review, tools, evidence and measures, language recipes (not read). — [Playbook index](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/)
- Bosu, Greiler, Bird, "Characteristics of Useful Code Reviews: An Empirical Study at Microsoft" (MSR 2015): analysis of about 1.5 million review comments from five projects. Interviewees rated almost 69% of sampled comments as useful or somewhat useful; comments identifying functional defects were mostly rated Useful; more than 60% of "somewhat useful" comments were evolvability issues (code documentation, visual representation such as indentation, code organization, solution approach); comments that were questions or praise were generally not rated useful; comments about future work or code unrelated to the change were rated not useful when no immediate action followed. A reviewer's useful-comment share rises sharply in the first year at Microsoft and then levels off; more files in a change means a lower share of useful comments. "Change trigger" (a comment followed by a code change within ~10 lines in a later iteration) was used as a proxy for usefulness in the classifier. — [Bosu et al. PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bosu2015useful.pdf); [abstract page](https://www.microsoft.com/en-us/research/publication/characteristics-of-useful-code-reviews-an-empirical-study-at-microsoft/)

### Inferences
- Useful-comment evidence supports an automated reviewer prioritising defect/correctness findings, suppressing praise, pure questions, and out-of-scope remarks, and being more conservative on large diffs.
- CodeFlow ("Code Reviewing in the Trenches") was not directly sourced; see Gaps.

### Gaps
- No primary source fetched for CodeFlow or "Code Reviewing in the Trenches" (MacLeod et al., IEEE Software 2018). Not covered.
- The Bosu paper's exact feature ranking and classifier accuracy were not extracted.

## 4. Meta/Facebook

### Takeaway
Meta treats review latency as the key health metric (Time In Review, P75), with guardrail "Eyeball Time" against rubber-stamping; interventions are tooling/nudges rather than rules.

### Cited Findings
- Time In Review (TIR): "a measure of how long a diff is waiting on review across all of its individual review cycles", counting only time waiting on reviewer action. P75 TIR is the north star; guardrail "Eyeball Time" (total time reviewers spend looking at a diff). In early 2021 median review time was a few hours but P75 had grown by as much as a day; engineers with longer slowest-25% review times were less satisfied. — [Meta Engineering, Nov 2022](https://engineering.fb.com/2022/11/16/culture/meta-code-review-time-improving/)
- Interventions: Next Reviewable Diff (ML-chosen next diff) gave a 17% increase in review actions per day, users did 44% more review actions than average; Nudgebot cut average TIR by 7% and the share of diffs waiting over three days by 12%; reviewer recommendation rewrite raised top-three accuracy from below 60% to nearly 75%, with 1.5% more diffs reviewed within 24h. — same
- Stacked diffs, Phabricator culture: the Meta article does not mention stacked diffs. — same

### Inferences
- Metric design (measure waiting time, guard with a depth-of-review metric) is relevant if an automated reviewer is evaluated: speed gains must be balanced against shallow review.

### Gaps
- No primary source gathered on Phabricator-era culture or stacked-diff practice at Meta (not found in this pass). Meta's "Don't Rubber Stamp"/test-plan conventions not verified.

## 5. Open-source cultures: Linux kernel, Chromium, Kubernetes, Rust, Mozilla

### Takeaway
Open-source projects formalise review via tags/labels (Reviewed-by, LGTM/approve), ownership files, and explicit separation of "code quality" review from "acceptance" approval.

### Cited Findings
- Linux kernel patch rules: one logical change per patch (even if many files); each patch in a series must build and run (bisectability); describe the underlying problem, user-visible impact, quantified optimizations and trade-offs; write in imperative mood; a long description suggests splitting; each submission carries a full description; respond to every review comment and thank reviewers; include a changelog of differences from previous version; if a set cannot be condensed, post about 15 patches at a time. — [submitting-patches](https://docs.kernel.org/process/submitting-patches.html)
- Tag semantics: Signed-off-by certifies origin (Developer's Certificate of Origin; no anonymous contributions). Acked-by: a responsible party reviewed and accepted, less formal, may be partial. Reviewed-by is governed by the "Reviewer's statement of oversight": "(a) I have carried out a technical review of this patch to evaluate its appropriateness and readiness for inclusion into the mainline kernel"; "(b) Any problems, concerns, or questions relating to the patch have been communicated back to the submitter. I am satisfied with the submitter's response to my comments."; "(c) ...a worthwhile modification to the kernel, and ... free of known issues which would argue against its inclusion."; "(d) ...I do not (unless explicitly stated elsewhere) make any warranties or guarantees that it will achieve its stated purpose or function properly in any given situation." If a patch changes substantially, drop previously received Reviewed-by tags and note it in the changelog. — [submitting-patches](https://docs.kernel.org/process/submitting-patches.html#reviewer-s-statement-of-oversight)
- Chromium: positive review needed from an owner of every directory touched; "Owners files are recursive"; Code-Review +1 is positive, -1 means "the change should not be submitted as-is"; "If you have multiple reviewers, provide a message indicating what you expect from each reviewer."; reviewers aim for actionable feedback three times per work day (two across time zones); "If a reviewer does not respond within 2 works days, add another reviewer onto the CL."; non-committer contributions need two committers' approval. — [Chromium code_reviews.md](https://chromium.googlesource.com/chromium/src/+/main/docs/code_reviews.md)
- Kubernetes: OWNERS files define reviewers and approvers. Reviewers check "general code quality, correctness, sane software engineering, style, etc." and signal with `/lgtm`; approvers check "holistic acceptance criteria" (dependencies, compatibility, API and flag definitions) and use `/approve`, one per relevant OWNERS file. Bot (Tide) merges when labels `lgtm` and `approved` are present, blocking labels like `do-not-merge/hold` are absent and tests pass. The project discourages approver `/lgtm` doubling as `/approve`. — [kubernetes.dev OWNERS](https://www.kubernetes.dev/docs/guide/owners/)
- Kubernetes docs reviewing guide: use "Comment" review type, avoid "Request changes" (use `/hold` with a reason), prefer `/approve` comment over Approve button; comment on what works well, assume good intent. — [Reviewing PRs](https://kubernetes.io/docs/contribute/review/reviewing-prs/) (docs-contribution scope)

### Inferences
- Two-tier model (reviewer for quality, approver for acceptance) recurs at Google (LGTM vs owner), Kubernetes (lgtm vs approve), and Chromium (owner). An automated reviewer fits the first tier, not the gate.
- Reviewed-by's clause (b) maps to a bot rule: no approval while own raised concerns are unaddressed.

### Gaps
- Rust (rustc-dev-guide `r?`, `@bors r+`) and Mozilla review policies not retrieved; the fetched Rust contributing page did not cover review process. Linux "howto"/maintainer-side review docs not read.

## 6. Other organizational guides: GitLab, Thoughtbot, Palantir

### Takeaway
These add concrete author-side hygiene (self-review, small MRs, separate fix-up commits) and tone rules; GitLab adopts Conventional Comments.

### Cited Findings
- GitLab: author is DRI for the solution; "Keep MRs small. Around 200 lines is a good target."; self-review with inline comments on decisions/trade-offs; "Request maintainer reviews only when tests pass."; required diff comments for added lint rules, libraries, benchmark results, potentially insecure code; "Push feedback-based changes as isolated commits."; "Only resolve threads you have fully addressed." Reviewers: "Make suggestions, not demands."; "If you don't understand a piece of code, say so."; "Identify ways to simplify the code while still solving the problem." Use Conventional Comments; mark optional suggestions "non-blocking"; "When only non-blocking suggestions remain, move the MR to the next stage rather than waiting."; comments should "explain why, not only what"; style enforced "through automation rather than review comments". Authors cannot approve their own MR; reviewers first, then maintainers (focus: architecture, organization, separation of concerns, tests, DRYness, consistency, readability). The Review-response SLO value was not stated on the page. — [GitLab code review guidelines](https://docs.gitlab.com/development/code_review/)
- Thoughtbot: phrase feedback as questions not demands; avoid minimizing words ("simply", "just"), absolute language and sarcasm; explain reasoning and tradeoffs; "Don't bundle unrelated requests"; author: push fixes as separate commits, do not squash until ready; include before/after screenshots for visual changes; reviewers "Understand why the change is needed before critiquing it.", "Say which points you feel strongly about", "Approve the pull request when it's ready", "Provide feedback rather than acting as a gatekeeper"; suggestions: "State clearly which lines are being added or removed", "Test the suggestion when possible. If you can't, say so."; PR author has final say on edits. — [thoughtbot guides: code-review](https://github.com/thoughtbot/guides/tree/main/code-review)
- Palantir: submit changes that are "complete", "self-reviewed" (by diff) and "self-tested" and passing checks before assigning reviewers; "narrow, well-defined, self-contained scope"; keep refactoring and behaviour changes in separate reviews; respond to every comment (even "ACK"/"done"); "Squashing commits during the review process makes it hard for the reviewer to follow up on changes."; reviewers: hours not days; "it is your responsibility to enforce coding standards and keep the quality bar up"; understand enough to "explain the change at a reasonable level of detail to another developer"; "Critique the code, not the author."; distinguish suggestions, required changes and discussion points; praise good code. — [Palantir gradle-baseline code review best practices](https://github.com/palantir/gradle-baseline/blob/develop/docs/best-practices/code-reviews/readme.md)

### Inferences
- Shopify and Mozilla were not covered (no source retrieved).
- Fix-up commits versus squash is a point of agreement among GitLab, Thoughtbot, Palantir; relevant for an automated reviewer that re-reviews incrementally.

### Gaps
- Shopify and Mozilla review guidance not retrieved.

## 7. Comment conventions and severity labelling

### Takeaway
All systems separate blocking from non-blocking feedback; they differ in vocabulary (Google Nit/Optional/FYI; Conventional Comments labels plus blocking/non-blocking decorations; Netlify five-rung ladder). Ship/Show/Ask is a process-level (not comment-level) severity model.

### Cited Findings
- Conventional Comments format: `<label> [decorations]: <subject>` plus optional discussion. Labels: praise, nitpick ("trivial preference-based requests"), suggestion, issue ("specific problems"), todo ("small, trivial, but necessary changes"), question ("potential concern but not quite sure if it's relevant"), thought, chore ("must be done before the subject can be officially accepted"), note ("always non-blocking"); optional typo, polish, quibble. Decorations: (non-blocking) "should not prevent the subject under review from being accepted", (blocking) "should prevent ... until it is resolved", (if-minor). Rationale: consistent format improves "reader's expectations and machine readability". — [conventionalcomments.org](https://conventionalcomments.org/)
- Netlify feedback ladder (five rungs, most to least severe): Mountain (blocking, immediate action; never in private DM), Boulder (blocking), Pebble (non-blocking but requires future action), Sand (non-blocking, future consideration; adopt only if at least one other team member concurs), Dust (non-blocking, "take it or leave it"). — [Netlify blog](https://netlify.com/blog/2020/03/05/feedback-ladders-how-we-encode-code-reviews-at-netlify/)
- Ship/Show/Ask (Rouan Wilsenach, on martinfowler.com): Ship = straight to mainline without review (established pattern, unremarkable bug fix, docs); Show = open a PR, wait only for automated checks, merge without waiting for human approval, for feedback; Ask = open a PR and wait for feedback before merging ("Will this work?", new approach, "I need help"). The right mix depends on team trust and novelty. — [Ship / Show / Ask](https://martinfowler.com/articles/ship-show-ask.html)
- Google's Nit/Optional/FYI and Microsoft's "Nit:" prefix and GitLab's "non-blocking" decoration are described in sections 1, 3, 6.

### Inferences
- A minimal common severity scheme across sources: blocking (must fix) / non-blocking-nit (preference, style) / optional-suggestion / FYI-future. Praise exists in Conventional Comments and Google ("tell the developer"), but Bosu et al. found authors did not rate praise comments useful, so praise is a human-team-culture feature rather than a quality one.
- Conventional Comments' stated "machine readability" makes it an easy output format for a bot.

### Gaps
- Conventional Comments' recommendation on label ordering/default blocking behaviour for unlabelled comments is not stated in what was retrieved.

## 8. Agreement and disagreement across sources

### Takeaway
Strong convergence on small changes, fast turnaround, kind tone focused on code, automation of style, explaining why, and approving when net-positive; divergence on exact size, reviewer count, who may approve, whether review is mandatory at all, and whether "later" is acceptable.

### Cited Findings
- Small changes: Google "100 lines reasonable, 1000 too large" ([eng-practices](https://google.github.io/eng-practices/review/developer/small-cls.html)); SWE book ~200 lines ([ch. 9](https://abseil.io/resources/swe-book/html/ch09.html)); GitLab ~200 lines ([GitLab](https://docs.gitlab.com/development/code_review/)); Linux: no fixed limit, one logical change, batches of about 15 patches ([kernel](https://docs.kernel.org/process/submitting-patches.html)).
- Turnaround: Google one business day max; Chromium ~3 touches per work day and add a reviewer after 2 work days of silence; Palantir hours not days; Meta tracks P75 TIR.
- Tone: Google, Microsoft, Palantir ("Critique the code, not the author"), Thoughtbot, GitLab ("Make suggestions, not demands") all concur.
- Automate style: Google (presubmit linters/formatters; style guide is authority), GitLab ("through automation rather than review comments"), Microsoft (style guide adherence listed but nit-labelled).
- Explain why: Google, Microsoft, GitLab, Thoughtbot, Linux.
- Approve when ready/net-positive: Google ("definitely improves overall code health"), Thoughtbot ("Approve the pull request when it's ready"), GitLab (move on when only non-blocking remain), Kernel Reviewed-by clause (c).
- Differences: reviewer count (Google median 1, "precisely one"; Rigby and Bird two per Sadowski paper; Chromium non-committers need two); deferral of fixes (Microsoft: "'I'll do it later' is not an acceptable reason" for in-scope changes; Google/GitLab allow non-blocking items to be left; Netlify Pebble means "future action"); who has final say (Thoughtbot: PR author has the final say on edits; Google: escalate; Kubernetes/Chromium: owners/approvers decide); review depth (Google "every line"; Microsoft "Read every line changed"; Ship/Show/Ask permits no review at all); squash vs separate commits during review (Thoughtbot/Palantir/GitLab: separate; Google's CL model is a single reviewed unit).
- Reviewing the whole change vs. scope: Microsoft "Don't block the current PR due to issues that are out of scope"; Bosu et al.: comments about code unrelated to the change were rated not useful.

### Inferences
- A bot rule set can safely encode the consensus items; for divergent items it should be configurable (size thresholds, whether in-scope nits block, number of required approvals).

### Gaps
- No direct comparison study across organizations was found; the comparison above is my synthesis of the cited pages.

## 9. Reviewer checklists and how they are structured

### Takeaway
Checklists in these sources are layered (design/overview first, then line-level quality, then tests/docs), per-language, and team-maintained; the one extensive concrete list found is Microsoft's. OWASP content was not retrievable in this pass.

### Cited Findings
- Microsoft's structure: first design pass, then code-quality pass covering complexity, naming/readability, error handling, functionality (concurrency/race conditions, optimization, security, PII), style, tests (see section 3); plus a "checklist of common errors that the team maintains for each programming language". — [Reviewer guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/reviewer-guidance/)
- Google's list: design, functionality (including concurrency, UX-visible behaviour per the same page), complexity, tests, naming, comments, style, consistency, documentation; plus "Every Line" and "Good Things". — [What to look for](https://google.github.io/eng-practices/review/reviewer/looking-for.html)
- GitLab maintainers' focus list: architecture, code organization, separation of concerns, tests, DRYness, consistency, readability; plus required author-side comments for insecure code, new libraries, lint rules, benchmarks. — [GitLab](https://docs.gitlab.com/development/code_review/)
- Kubernetes reviewers (quality: correctness, sane engineering, style) vs approvers (dependencies, compatibility, API and flag definitions): this is the only source here that explicitly places API/compat checks at the approver tier. — [kubernetes.dev OWNERS](https://www.kubernetes.dev/docs/guide/owners/)
- OWASP Code Review Guide exists as an OWASP lab project (CC BY-SA 4.0), with `current/` and `draft/` content folders and a 2.0 PDF, version 3.0 in progress; its chapter structure and checklists were not retrievable from the pages fetched. — [OWASP project page](https://owasp.org/www-project-code-review-guide/); [GitHub repo](https://github.com/OWASP/www-project-code-review-guide)

### Inferences
- Common checklist skeleton: (1) intent/description and scope, (2) design and fit, (3) correctness and edge cases, (4) error handling, (5) concurrency, (6) security/privacy, (7) tests that would fail when code breaks, (8) readability/naming/complexity, (9) docs, (10) style (automated).
- API/backward-compatibility and performance checklists are thin in these primary sources (Google: "functionality"; Microsoft: "Could the code be optimized?"; Kubernetes approver tier for API compat).

### Gaps
- OWASP Code Review Guide content (vulnerability-specific checklists, secure code review process) not read; a dedicated fetch of `current/` pages is needed.
- No dedicated concurrency, performance or API-compat review checklist from a named organization was found in this pass.

## 10. Author-side practices: self-review, descriptions, test evidence

### Takeaway
Sources converge: self-review the diff, keep one concern per change, write a standalone why-focused description, include tests with the code, show evidence of testing and keep fix-ups reviewable.

### Cited Findings
- Descriptions: Google (imperative first line, body with problem/approach/shortcomings, avoid "Fix bug"); Linux (imperative mood, user-visible impact, quantified optimizations, full description each resubmission); Microsoft (title in one short sentence, what and why, checklist of objectives, link work item, annotate large PRs). — [Google](https://google.github.io/eng-practices/review/developer/cl-descriptions.html); [kernel](https://docs.kernel.org/process/submitting-patches.html); [Microsoft author guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/author-guidance/)
- Self-review/self-test: Palantir ("complete", "self-reviewed" by diff, "self-tested", passing checks before assigning reviewers); GitLab (inline self-review comments on decisions; request maintainer review only when tests pass). — [Palantir](https://github.com/palantir/gradle-baseline/blob/develop/docs/best-practices/code-reviews/readme.md); [GitLab](https://docs.gitlab.com/development/code_review/)
- Evidence: Microsoft asks for GIF/photo for user-facing changes; Thoughtbot asks for before/after screenshots or screencasts; GitLab requires benchmark results as diff comments; Linux asks for numbers for optimizations. — links above
- Tests with code: Google ("CLs should include related test code"), Microsoft ("Tests should always be committed in the same PR as the code itself.").

### Inferences
- An automated reviewer can verify PR-hygiene items mechanically: description present and non-generic, tests changed alongside logic, size threshold, mixed refactor and behaviour change, evidence for UI/perf claims.

### Gaps
- No primary source on Microsoft's PR template content (the playbook has a page, not read) or on Google's CL "self-review" step beyond the author guide pages fetched.
