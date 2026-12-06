# Code Review: History, Foundational Concepts, and Empirical Findings (for designing LLM-assisted review)

Notes compiled December 2026. Primary sources were read directly where marked "(read in full text)". Items without a URL are listed under Gaps or Inferences as unverified.

## 1. Fagan inspection (IBM, 1976): roles, phases, criteria, data, and what followed

### Takeaway
Fagan's 1976 paper defined a heavyweight, meeting-centred, measured process (moderator, 4-person team, 5 operations, entry/exit criteria, ~2 hr sessions) and reported large savings. Later work (Votta, Porter/Siy) questioned whether the synchronous meeting adds value, which led to lightweight review.

### Cited Findings
- Source: M. E. Fagan, "Design and code inspections to reduce errors in program development", IBM Systems Journal 15(3), pp. 182-211, 1976. Full text read: [Fagan 1976 PDF](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf); [IEEE Xplore record](https://ieeexplore.ieee.org/document/5388086).
- Two inspection points: I1 (design inspection, after design) and I2 (code inspection, after coding). Fagan frames inspections around planning, measurement and control, with explicit exit criteria, and argues rework cost rises the later an error is reworked (rework at early levels is "10 to 100" times cheaper than later; the paper's text gives "10 to 100 times" cost framing for early vs. late rework) — [Fagan 1976](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Roles (four): Moderator (key person, trained, "coach", ideally from an unrelated project, reports results within one day and follows up on rework), Designer, Coder/Implementor, Tester. "Four people constitute a good-sized inspection team"; do not artificially exceed four — [Fagan 1976](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Five operations: 1 Overview (communication/education), 2 Preparation (individual, education), 3 Inspection (find errors), 4 Rework, 5 Follow-up (moderator verifies all errors fixed). Published rates of progress (loc/hr): overview 500 (design); preparation 100 (I1) / 125 (I2); inspection meeting 130 (I1) / 150 (I2); rework 20 / 16 hrs per K NCSS — [Fagan 1976, Table 3](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Cost and session length: about 90-100 people-hours for an I1 or I2 inspection run with four people in systems programming (per K NCSS); detection efficiency "tends to dwindle after two hours", so sessions are capped at two hours, at most two per day — [Fagan 1976](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Data (Table 1, systems programming example): of 46 errors/K NCSS found over the lifecycle, 38 (82%) were found by I1+I2 inspections and 8 (18%) in preparation for acceptance test/unit test; 0 in acceptance test and 0 in six months of use. Most design errors were logic errors, "missing rather than incorrect" — [Fagan 1976](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Data (Aetna COBOL application, June 1975, 4,439 NCSS, 3-5 inspection participants): estimated 62 programmer-days, actual 46.5 incl. inspection time, a 25% saving of programmer resources — [Fagan 1976](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf)
- Entry/exit criteria concept: work product must meet entry criteria (e.g. defined completeness) before inspection; exit criteria (all known errors reworked, checked by moderator) gate progress. Wikipedia lists phases as Planning, Overview, Preparation, Meeting, Rework, Follow-up and defines defect classes major/minor — [Wikipedia: Fagan inspection](https://en.wikipedia.org/wiki/Fagan_inspection) (orientation only; Wikipedia's "80-90% of defects" claim is flagged there as needing citation and was NOT verified).
- Votta, "Does Every Inspection Need a Meeting?", ACM SIGSOFT FSE 1993, pp. 107-114: metadata at [researchr](https://researchr.org/publication/Votta93/bibtex), DOI 10.1145/256428.167070. A 1994 AT&T report summarises Votta's study of 50 design inspections as finding meeting "gain" of about 5% versus the ~25% figure attributed to Humphrey — [NASA NTRS Toman & Votta](https://ntrs.nasa.gov/api/citations/19950024821/downloads/19950024821.pdf). A CACM summary mentions an earlier 1991 study with about 8% — [CACM](https://cacm.acm.org/?p=6498). (I could not confirm a "4%" figure.)
- Porter, Votta & Basili, "Comparing detection methods for software requirements inspections: a replicated experiment", IEEE TSE 1995: 48 grad students, 16 three-person teams; scenario-based reading found more faults than ad hoc or checklist; an independent replication (Fusaro et al., ESE 1997) did not confirm scenario superiority but did confirm that collection meetings do not improve detection rate — [DRUM/UMD](https://drum.lib.umd.edu/items/96204769-6905-4196-b903-709ad81148ee/full), [DBLP TSE 1995](https://dblp.uni-trier.de/rec/journals/tse/PorterVB95.html); Porter & Votta 1998 ESE replication with 18 Lucent professionals — [DBLP](https://dblp.uni-trier.de/rec/journals/ese/PorterV98.html)
- Porter/Siy/Votta meeting-cost experiment exists at Lucent ("An Experiment to Assess Cost-Benefits of Inspection Meetings and their Alternatives") — [UMD DRUM](https://drum.lib.umd.edu/handle/1903/757) (title only checked; results not read).
- Rigby & Bird report that Lucent inspection reviews had median interval of 10 days (Porter 1998), change size median 263 non-comment lines, median of 3 true defects per inspection plus 4 false positives and 13 "soft maintenance" issues — [Rigby & Bird FSE 2013 (read in full text)](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)

### Inferences
- Fagan's cost-benefit argument (earlier defect = cheaper) and his measured-process mindset persist in modern tooling; what was dropped was the synchronous meeting, formal roles and recorded defect counts.
- Fagan's "~2 hr session limit", "100-150 loc/hr" and SmartBear's "60 min, <500 loc/hr, 200-400 LOC" are the same family of cognitive-fatigue constraints, relevant to how much diff an LLM or human can be asked to cover in one pass.

### Gaps
- Not verified from a primary source: Gilb's "Software Inspection" (1993) / Gilb & Graham optimum checking rates; Weinberg's "The Psychology of Computer Programming" (1971) "egoless programming"; Yourdon's structured walkthroughs. Only known from background knowledge; no fetched citation.
- Votta 1993 full text and Porter/Siy exact numbers not read.
- Fagan's "23% productivity / 38% error reduction" figures from other summaries were not found in my searches; do not cite.

## 2. Emergence of lightweight / modern code review and the tooling lineage

### Takeaway
Open-source mailing-list patch review (review-then-commit / commit-then-review) and tool-based asynchronous review (Mondrian 2006, Rietveld 2008, Gerrit, CodeFlow, Critique, GitHub PRs) replaced formal inspection. Rigby & Bird (2013) found converged parameters across very different organisations.

### Cited Findings
- Rigby, German & Storey, "Open source software peer review practices: a case study of the apache server", ICSE 2008, pp. 541-550: studied Apache's review-then-commit and commit-then-review; measured frequency, participation, artifact size, calendar time, defect-finding reviews — [researchr](https://researchr.org/publication/RigbyGS08). Review-then-commit requires consensus approval before commit; commit-then-review allows commits subject to retroactive veto — [Rigby TOSEM 2014 PDF](https://chisel.cs.uvic.ca/pubs/rigby-TOESM2014.pdf) (found in search summary).
- Rigby & Bird, "Convergent contemporary software peer review practices", ESEC/FSE 2013, pp. 202-212, DOI 10.1145/2491411.2491444. Projects: Google-led Android and Chromium OS, Microsoft Bing, Office, SQL, AMD, compared with a Lucent inspection project and six OSS projects (Apache, Linux, KDE etc.) — [paper PDF](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf), [MSR page](https://www.microsoft.com/research/publication/convergent-software-peer-review-practices/)
- The five convergent practices (from the paper text): (1) lightweight, flexible process (author submits change; discussion; reviewers approve/reject); (2) reviews happen early (pre-commit), quickly and frequently; (3) change sizes are small; (4) two reviewers find an optimal number of defects; (5) review has changed from a defect-finding to a group problem-solving activity — [Rigby & Bird 2013](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Numbers from that paper: median review completion times AMD 17.5 h, Bing 14.7 h, Office 18.9 h, SQL 19.8 h, Chrome 15.7 h, Android 20.8 h (vs 10 days Lucent). Median change size: Android and AMD 44 lines, Apache 25, Linux 32, Chrome 78 lines/5 files, Lucent 263; OSS medians 11-32 lines. Median reviewers participating: 2 (Microsoft invites 3-4). Median comments per review 3-4. At AMD, 87% of reviews have no recorded defects and only 7% have two or more; CodeFlow and Gerrit have no field to record defects — [Rigby & Bird 2013](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Mondrian: Guido van Rossum demoed Google's internal code review tool in a video recorded November 2006; tied to Perforce and Google-internal services, not open source — [Google Developers Blog](https://developers.googleblog.com/guido-van-rossum-releases-mondrian-clone-rietveld/), [Python-Dev May 2008](https://www.python.org/pipermail/python-dev/2008-May/079139.html)
- Rietveld: open-source Mondrian-like tool (Django, App Engine, Subversion) announced May 2008 — [Rietveld (Wikipedia)](https://en.wikipedia.org/wiki/Rietveld_(software)), [Google Developers Blog](https://developers.googleblog.com/guido-van-rossum-releases-mondrian-clone-rietveld/)
- Gerrit: began as patches to Rietveld for AOSP, forked when access control was added, renamed for Gerrit Rietveld — [Gerrit Origin Story](https://gerrit.googlesource.com/homepage/+/md-pages/about.md)
- Google's current tool is Critique; Gerrit is used mainly for open-source Git projects at Google; presubmit automation runs checks (e.g. formatting) before reviewer involvement — [Software Engineering at Google, ch. 9](https://abseil.io/resources/swe-book/html/ch09.html)
- Microsoft's CodeFlow was the tool studied by Bacchelli & Bird and Bosu et al. (threads can be marked open/ignored/resolved/closed) — [Bacchelli & Bird 2013](https://sback.it/publications/icse2013.pdf), [Rigby & Bird 2013](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)

### Inferences
- Rigby & Bird's "no recorded defects" observation means defect-find counts cannot be used as a ground-truth metric in real corpora; evaluation of an LLM reviewer needs proxies (resolved threads, subsequent code change).

### Gaps
- Not verified with fetched sources: Review Board (2006?), Phabricator at Facebook (Evan Priestley, ~2010-11), GitHub pull requests (launched Feb 2008, PRs ~2008), Linux patch mailing-list conventions, stacked diffs history (Phabricator/Gerrit/Graphite/Sapling). Dates are from background knowledge only.
- Gerrit's exact start date not found.

## 3. Key empirical findings

### Takeaway
Modern review's expected benefit (finding defects) exceeds the observed outcome: most comments concern code improvement, understanding, and maintainability; defect-related comments are a minority. Review coverage/participation still correlate with fewer post-release defects; small, fast, two-reviewer reviews are the norm.

### Cited Findings
- Bacchelli & Bird, "Expectations, outcomes, and challenges of modern code review", ICSE 2013 (Microsoft; full text read): observation of 17 developers, interviews, card sorting of 570 comments (CodeFlow, 200 threads sampled) and surveys (165 managers answers, 28% response; 873 programmers answers, 44% response). Finding defects is the top-ranked motivation, but defect-related comments were the 4th most frequent category of nine: 78 (14%), of which 65 logic issues, 6 high-level, 5 security, 3 exception handling. Most frequent category: code improvements, 165 (29%) (58 better practices, 55 removing unused code, 52 readability). Knowledge transfer: 12 comments directly. "Code and change understanding is the key of any review" — [Bacchelli & Bird 2013](https://sback.it/publications/icse2013.pdf)
- SmartBear/Cisco "Best Kept Secrets of Peer Code Review": review no more than 200-400 LOC at a time (defect-finding diminishes beyond 400); inspection rate under 500 LOC/hour; review sessions no longer than 60 minutes; author annotation of code before review; checklists recommended; lightweight review takes under 20% of the time of formal review and finds as many bugs (the study I checked is summarised on SmartBear's page, but the "2,500 reviews / 3.2 million LOC" Cisco figures were not on the fetched page) — [SmartBear](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/)
- Czerwonka, Greiler & Tilford, "Code Reviews Do Not Find Bugs: How the Current Code Review Best Practice Slows Us Down", ICSE SEIP 2015 (Vol. 2, pp. 27-28), DOI 10.1109/ICSE.2015.131: argues reviews often do not find blocking functionality issues and that review should be an engineering workflow with more precision; only a small share of comments concerned bugs (secondary commentary claims ~15%; unverified against the paper) — [MSR PDF](https://microsoft.com/en-us/research/wp-content/uploads/2015/05/PID3556473.pdf), [DBLP](https://dblp.uni-trier.de/rec/bibtex/conf/icse/CzerwonkaGT15), [ACM Queue/CACM CodeFlow piece](https://cacmb4.acm.org/magazines/2019/2/234350-codeflow)
- McIntosh, Kamei, Adams & Hassan, "The impact of code review coverage and code review participation on software quality: a case study of the Qt, VTK, and ITK projects", MSR 2014, pp. 192-201 (distinguished paper): regression models; low review coverage and low participation are each associated with additional post-release defects (reported as up to two and five additional defects per component respectively) — [Waterloo REBELS page](https://rebels.cs.uwaterloo.ca/confpaper/2014/05/30/the-impact-of-code-review-coverage-and-code-review-participation-on-software-quality.html), [PDF](https://rebels.cs.uwaterloo.ca/papers/msr2014_mcintosh.pdf). Correlational design.
- Bosu, Greiler & Bird, "Characteristics of Useful Code Reviews: An Empirical Study at Microsoft", MSR 2015, pp. 146-156: classifier applied to ~1.5 million review comments from five Microsoft projects; reviewer's share of useful comments rises sharply in first year at Microsoft then levels off; larger changes (more files) have a lower proportion of useful comments. A later paper cites 34.5% of comments as non-useful (not verified against the original) — [Microsoft Research](https://www.microsoft.com/en-us/research/?p=168510), [CORE copy](https://core.ac.uk/download/357402458.pdf)
- Sadowski et al., "Modern Code Review: A Case Study at Google", ICSE-SEIP 2018: 12 interviews, survey of 44, logs of ~9 million reviewed changes — [Google Research](https://research.google/pubs/modern-code-review-a-case-study-at-google/), DOI 10.1145/3183519.3183525. Secondary summaries (unverified against paper): median change ~24 lines, median time to approval under ~4 hours, median one approver, ~90% of changes touch <10 files — [UWaterloo slide summary](https://plg.uwaterloo.ca/~migod/846/current/summaries/10-Youssef-GoogleCodeReview-slides.pdf)
- Software Engineering at Google, ch. 9: small changes around 200 lines; ~35% of changes touch a single file; nearly all reviews have one reviewer and one LGTM is required by default; reviewers should respond within 24 working hours — [SWE at Google ch. 9](https://abseil.io/resources/swe-book/html/ch09.html)
- Rigby & Bird 2013 (see section 2): reviewers added beyond two give little extra (minimal increase in comments; no more review rounds) — [paper](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)

### Inferences
- Defect-finding by human reviewers has a ~14% share of comments at Microsoft (2013); an LLM reviewer targeting defects/security addresses the part of review humans do least, whereas understanding and design discussion remain human-dominated.
- Change size and latency are the dominant controllable levers: small diffs, quick first response.

### Gaps
- Exact Sadowski numbers and the Czerwonka 15% figure need checking in the original papers.
- Not found/verified: dedicated studies on review latency vs. change size beyond the above (e.g. Microsoft "nudge" studies, Meta/Facebook "time in review" work), Cisco 2,500-review dataset specifics, Beller et al. "Modern code reviews in open-source projects: which problems do they fix?" (MSR 2014), Spadini et al. test-code review studies, Kononenko et al. Mozilla.

## 4. Purposes of review and which are achieved according to evidence

### Takeaway
Stated primary purpose is defect finding, but evidence shows realised benefits are code improvement, knowledge sharing/understanding, team awareness, and consistency; Google lists correctness, comprehensibility, consistency, ownership, knowledge sharing, and historical record.

### Cited Findings
- Bacchelli & Bird motivations (ranked by programmers, top reason): finding defects most often top; code improvement primary for 337 (39%) programmers in the 873 survey sample (by the text: "primary motivation for 337 (39%)"); knowledge transfer, team awareness/transparency, finding alternative solutions, sharing code ownership also appear. Managers named defects top, team awareness as other top motivation — [Bacchelli & Bird 2013](https://sback.it/publications/icse2013.pdf)
- Google purposes: precommit approval by non-author ("LGTM"); correctness, comprehension, consistency, team ownership, knowledge sharing, historical record; readability certification separate from LGTM; OWNERS approval for directories — [SWE at Google ch. 9](https://abseil.io/resources/swe-book/html/ch09.html)
- Rigby & Bird: "defects are not explicitly recorded"; review has become group problem solving and "soft maintenance" (coding conventions, comments) — [Rigby & Bird 2013](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Knowledge transfer evidence: Bacchelli & Bird found it spontaneously raised in interviews but with only 12 explicit comments; the paper says research gave it little attention — [Bacchelli & Bird 2013](https://sback.it/publications/icse2013.pdf)
- Quality impact: coverage/participation correlate with fewer post-release defects — [McIntosh MSR 2014](https://rebels.cs.uwaterloo.ca/confpaper/2014/05/30/the-impact-of-code-review-coverage-and-code-review-participation-on-software-quality.html)

### Inferences
- Defect-finding: weakly achieved per comment share, yet statistically associated with quality at the project level (coverage). Maintainability/readability and understanding: achieved. Knowledge transfer/ownership/norms: claimed and plausible, thinly measured.
- A system design should separate (a) gate (correctness/safety), (b) style/norms (automatable), (c) human-only goals (knowledge, design, ownership).

### Gaps
- Quantified evidence for knowledge-transfer outcomes (e.g. Sadowski's learning findings, Bosu & Carver "Impact of peer code review on peer impression formation") not retrieved.

## 5. Concepts and vocabulary

### Takeaway
Vocabulary from the sources: pre-commit vs. post-commit, author/reviewer/owner, readability, LGTM, nit, checklist/scenario/perspective-based reading.

### Cited Findings
- Pre-commit review: change reviewed before merging; Google defines code review as a precommit check; Rigby/Bird convergent practice 2 "before commit" — [SWE at Google](https://abseil.io/resources/swe-book/html/ch09.html), [Rigby & Bird](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Post-commit (commit-then-review, CTR) vs. review-then-commit (RTC) at Apache — [Rigby TOSEM 2014](https://chisel.cs.uvic.ca/pubs/rigby-TOESM2014.pdf)
- LGTM = "looks good to me", the approval mark; one LGTM default at Google — [SWE at Google](https://abseil.io/resources/swe-book/html/ch09.html)
- Readability: per-language certification separate from LGTM; owners: OWNERS files, union of ancestors — [SWE at Google](https://abseil.io/resources/swe-book/html/ch09.html)
- Reading techniques: ad hoc vs. checklist vs. scenario-based (Porter/Votta/Basili 1995); perspective-based reading (Basili et al.) — [DRUM](https://drum.lib.umd.edu/items/96204769-6905-4196-b903-709ad81148ee/full), [Basili tech report](https://www.cs.umd.edu/users/basili/publications/technical/T136.pdf)
- Fagan roles: moderator, designer, coder, tester; reader/recorder in later variants — [Fagan](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf), [Wikipedia](https://en.wikipedia.org/wiki/Fagan_inspection)
- Walkthrough, inspection, and "peer review" families: Rigby & Bird describe traditional inspection vs. contemporary (lightweight, tool-based, asynchronous) — [Rigby & Bird](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Pair programming as review, trunk-based development, stacked diffs, "nit:" convention: no fetched sources.

### Inferences
- "Presubmit automation" (Google) is the home for mechanical checks; an LLM reviewer sits between presubmit linters and human LGTM.

### Gaps
- No sources fetched for: "nit" convention (Google eng-practices doc not retrieved), pair programming vs. review evidence (Williams/Cockburn), trunk-based development, stacked diffs, ownership models (CODEOWNERS), bikeshedding (Parkinson's law of triviality).

## 6. Documented failure modes of human review

### Takeaway
Documented in my sources: large changes degrade review quality, low participation/coverage correlates with defects, latency, and shallow "micro-level" comments. Rubber stamping, bikeshedding and reviewer overload are not backed by primary sources I fetched.

### Cited Findings
- Large change penalty: more than 400 LOC reduces defect-finding; faster than 500 LOC/h lowers defect density; fatigue after 60 min — [SmartBear](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/); Fagan: efficiency dwindles after two hours — [Fagan](https://www.ida.liu.se/~TDDC90/labs/lab-papers/fagan76.pdf); Bosu: larger changes have a lower share of useful comments — [Microsoft Research](https://www.microsoft.com/en-us/research/?p=168510)
- Low coverage/participation correlates with more post-release defects — [McIntosh 2014](https://rebels.cs.uwaterloo.ca/confpaper/2014/05/30/the-impact-of-code-review-coverage-and-code-review-participation-on-software-quality.html)
- Superficial review: comments mostly "micro level and superficial"; reviewers sometimes miss security issues while commenting on formatting (an interviewee example) — [Bacchelli & Bird](https://sback.it/publications/icse2013.pdf)
- Latency: formal inspection intervals measured in days or weeks (Lucent median 10 days) vs. hours in modern review — [Rigby & Bird](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf); Google sets 24-working-hour first-response expectations — [SWE at Google](https://abseil.io/resources/swe-book/html/ch09.html)
- Extra reviewers have diminishing returns — [Rigby & Bird](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)
- Meeting cost: Votta found meeting gains small (~5% / ~8%) relative to meeting overhead — [NASA NTRS](https://ntrs.nasa.gov/api/citations/19950024821/downloads/19950024821.pdf), [CACM](https://cacm.acm.org/?p=6498)
- Reviews dropped in value for defect tracking: 87% no recorded defects at AMD — [Rigby & Bird](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)

### Inferences
- LLM design: enforce size limits/splitting, surface understanding aids (change summary, rationale), automate nits, prioritise blocking vs. non-blocking comments, keep latency to hours.
- Rubber-stamp risk is plausible where review coverage is mandated (a "participation" metric can be gamed), but evidence not collected here.

### Gaps
- No primary source gathered on rubber stamping, bikeshedding, reviewer overload/review-load distribution, or review fatigue; recommended follow-up queries: "review workload distribution", "Google reviewer recommendation", "Meta nudge overdue diffs", "Beller 2014 problems fixed by review".
