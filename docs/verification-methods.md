---
name: verification-methods
description: A catalog of what can be verified and how. Read it when choosing how to check a done criterion
status: agreed
---

# Verification methods

[한국어](verification-methods.ko.md)

This is the single source of truth for ways to verify. Each method says what it shows, how to do it, what evidence it leaves
and **what it does not show**. When and how much to verify is decided in [verification](verification.md).

## How to use it

1. Start from the methods that section 3 of [verification](verification.md) gives for the kind of job.
2. For each done criterion ask "if this were wrong, what would show it?", and see whether one of them would. If not, choose
   the cheapest here that would.
3. If what a method does not show matters for the criterion, add another one.
4. Write the name (such as `before-after`) in plans and reports. Other documents point to the name and do not copy the
   description.
5. If nothing fits, make up a method and use it. If it will be useful again, propose in the report to add it here.

## Does it behave as asked

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `acceptance-example` | The behaviour agreed with the user holds | Turn each criterion into a concrete example, automate it, see it fail, then build | The examples and their results | Cases nobody wrote an example for | [Cucumber](https://cucumber.io/docs/bdd/) |
| `before-after` | The change is what made the difference | Run the same check on the state before and after the job. It should fail, then pass | Both outputs | Side effects elsewhere | Rule of thumb |
| `unit-test` | One piece of logic is right | Small, fast tests without network or sleeps. Most tests should be of this size | Pass or fail for each test | Whether the pieces work together | [SWE book 11](https://abseil.io/resources/swe-book/html/ch11.html) |
| `integration-test` | Parts work together through their real connection | Run the parts with a real database, file system or service in a test setup. Slower and less stable than small tests | Pass or fail, logs | The whole path of a user | [SWE book 14](https://abseil.io/resources/swe-book/html/ch14.html) |
| `end-to-end` | The whole thing works the way it is used | Use the built product as a user would, with good and bad input. Slow, so keep to the important paths | Commands and output, screenshots | Where a fault is | [SWE book 14](https://abseil.io/resources/swe-book/html/ch14.html) |
| `contract-test` | Two services agree on their messages | Record what the consumer expects, then replay it against the provider | The contract file and the provider's result | Behaviour that no consumer uses | [Pact](https://docs.pact.io/) |
| `visual-diff` | A screen still looks as approved | Compare screenshots with an approved baseline in the same environment. Mask what changes every time | Baseline and difference images | Whether the approved look was good | [Playwright](https://playwright.dev/docs/test-snapshots), rule of thumb |
| `accessibility-check` | The accessibility guidelines are met | Run automated tools, then check by hand against the W3C's guidelines (WCAG) | Findings report | Whether people with disabilities can really use it: that needs trying it with them | [W3C WAI](https://www.w3.org/WAI/test-evaluate/) |

## Did anything break, or stay hidden

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `snapshot-test` | Output has not changed | Save today's output and compare later runs. Useful before touching old code. Read a difference before accepting it | The saved file and the difference | Whether the saved output was right | [Jest](https://jestjs.io/docs/snapshot-testing), rule of thumb |
| `regression-test` | What worked still works, and a fixed bug stays fixed | Run the whole existing suite. Keep the test that reproduced each bug | Suite output; failures that were there before, shown on the base branch | What no existing test covers | [SRE book](https://sre.google/sre-book/testing-reliability/), rule of thumb |
| `differential-test` | Two implementations agree | Give the same inputs to the old and new version, or to a reference, and compare | Inputs whose outputs differ | A fault that both share | [Wikipedia](https://en.wikipedia.org/wiki/Differential_testing) |
| `property-test` | A rule holds for many inputs | State the rule (round trip, order, sum) and let a tool generate inputs | The failing input, or the number of inputs tried | Rules that were not stated, or are too weak | [Hypothesis](https://hypothesis.readthedocs.io/en/latest/quickstart.html), rule of thumb |
| `metamorphic-test` | Related inputs give related outputs, when the right answer is unknown | Change the input in a way with a known effect and compare the two outputs | Result for each relation | A fault that keeps the relation | [Hillel Wayne](https://www.hillelwayne.com/post/metamorphic-testing/) |
| `fuzzing` | Strange input does not crash it | Let a tool mutate inputs for a set time. Fits parsers and anything that takes untrusted data | Failing inputs, kept as tests; the time run | Faults it did not reach: finding nothing does not mean there are none | [Go](https://go.dev/doc/security/fuzz/), rule of thumb |
| `build` | It can be built from what is in the repository | Run the repository's own build command on a clean copy | Command, exit code, what was built | Whether it behaves right | [Martin Fowler](https://martinfowler.com/articles/continuousIntegration.html) |
| `static-analysis` | Known kinds of mistakes are absent | Run the type checker, the linters and the check of the formatter that the repository uses. Cheap, so run them first | The list of findings | Wrong logic. There are false alarms and misses | [Wikipedia](https://en.wikipedia.org/wiki/Static_program_analysis), rule of thumb |
| `sanitizer` | No memory errors or data races in what ran | Build with the sanitizer or race detector and run the tests. Slower, and uses more memory | Report with stack traces | Code that did not run | [Go race](https://go.dev/doc/articles/race_detector), [ASan](https://clang.llvm.org/docs/AddressSanitizer.html) |
| `fault-injection` | It stays healthy when parts fail | Define normal, break one thing (a server, the network), compare. Keep the reach small | Metrics before and during the fault | Faults nobody injected | [Principles of Chaos](https://principlesofchaos.org/) |
| `model-checking` | A concurrent or distributed design keeps its rules | Write the design as a formal model and let a checker explore all its states | A pass, or the steps that break the rule | Whether the code follows the design, and faults that only show at sizes larger than the ones explored | [Learn TLA+](https://learntla.com/intro/conceptual-overview.html), rule of thumb |
| `bisect` | Which commit brought in the fault | Search by halves between a good and a bad commit with an automatic check that gives the same result every time | The first bad commit and the log | Why that commit broke it, and other faults the check does not see | [Git](https://git-scm.com/docs/git-bisect), rule of thumb |

## Can the checks be trusted

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `mutation-test` | The tests notice small faults | A tool plants faults in the code and runs the tests on each. Slow, so keep to the code that changed. Some survivors change nothing that matters | Faults caught, and those that survived | Whether the tests expect the right behaviour, and kinds of faults the tool does not plant | [Stryker](https://stryker-mutator.io/docs/), rule of thumb |
| `coverage` | Which code no test runs | Measure while running the tests and read the uncovered lines. Never use it alone as a pass | Percentage and uncovered lines | Whether the run code was checked | [Google](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html), rule of thumb |
| `traceability` | Every requirement has a check | A table of requirement, source, method and result | The table | Whether each check is a good one | [NASA D](https://www.nasa.gov/reference/appendix-d-requirements-verification-matrix/) |

## Is it faster, and why

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `benchmark-compare` | A difference is larger than the noise | At least 10 runs of each version under the same conditions, taken in turns on an idle machine, compared with statistics. For scores of models, runs with different seeds. Settle the number of runs before; do not rerun until a difference shows | Environment, settings, number of runs, median, confidence interval, p-value, where the raw output is | Whether the difference matters | [benchstat](https://pkg.go.dev/golang.org/x/perf/cmd/benchstat), rule of thumb |
| `setup-randomization` | The result does not come from an accident of the setup | Repeat in several setups (machine, link order, environment variables) and look at the spread | Results for each setup | Causes outside the setups tried | [Mytkowicz 2009](https://users.cs.northwestern.edu/~robby/courses/322-2013-spring/mytkowicz-wrong-data.pdf) |
| `profiling` | Where time or memory goes | Profile, change the suspect, then profile and time again | Profiles and times before and after | A profile alone does not prove the cause | [Go pprof](https://go.dev/blog/pprof), rule of thumb |
| `use-method` | Which resource is the bottleneck | For every resource, look at utilization, saturation and errors | A table of resources and the three values | Slowness that is not about a resource | [Brendan Gregg](https://www.brendangregg.com/usemethod.html) |
| `load-test` | It holds under the expected load, and where it stops | Start small (smoke), then average, stress, spike and long runs | Latency, errors and throughput for each load | Load shapes that were not tried | [k6](https://grafana.com/docs/k6/latest/testing-guides/test-types/) |

## Does the measured result support the claim

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `baseline` | The result beats something simple | Compare with a simple method, and with a model that gets no input, over several runs under the same conditions | Scores side by side | Whether the baseline was tuned fairly | [Karpathy](https://karpathy.github.io/2019/04/25/recipe/), rule of thumb |
| `training-sanity` | The training pipeline is not broken | Look at the data, check the first loss, overfit one small batch, then add one thing at a time | First loss, the curve of the small batch | Whether the final model is good | [Karpathy](https://karpathy.github.io/2019/04/25/recipe/) |
| `ablation` | How much each part contributes | Remove one part at a time and measure again | A table with and without each part | Effects of parts acting together | [Wikipedia](https://en.wikipedia.org/wiki/Ablation_(artificial_intelligence)) |
| `held-out-eval` | The score is not inflated by leaked data | Split first; fit every step, preprocessing too, on the training part only. Split by time or group when the data belongs together that way | How it was split, and the score on unseen data | How it does on data of another kind | [scikit-learn](https://scikit-learn.org/stable/common_pitfalls.html), rule of thumb |
| `ab-test` | The change caused the difference among real users | Fix the metric first, assign users at random, compare with a control | Metric, sample size, interval | Small effects in small samples | [Wikipedia](https://en.wikipedia.org/wiki/A/B_testing) |
| `repro-checklist` | Someone else could repeat it | Record claims, limits, code, data, settings, seeds, compute, number of runs, spread, what the error bars mean, and where the raw output is | The filled checklist | Whether the result is right | [NeurIPS](https://neurips.cc/public/guides/PaperChecklist), rule of thumb |

## Is the data right

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `data-validation` | Data has the expected shape and has not drifted | Write a schema, review it, and check new data against it | List of anomalies | Values that fit the schema and are still wrong | [TFDV](https://www.tensorflow.org/tfx/data_validation/get_started) |
| `reconciliation` | Nothing was lost or changed in a move | Compare counts and sums, then row hashes by key | Comparison table and the rows that differ | Whether the source was right | [Data Validator](https://github.com/GoogleCloudPlatform/professional-services-data-validator) |

## Is the output of a model good

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `task-eval` | How often an agent or prompt succeeds | Tasks with known solutions, several tries each, a clean environment, graded on the outcome. Prefer grading by code. A rate of 0% often means a broken task | Success rate over tries, transcripts | Tasks unlike those in the set | [Anthropic](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) |
| `model-judge` | Open-ended output meets a rubric, at scale | Give a rubric and a reference answer, swap the order of two answers, allow "unknown", compare with human grades. It favours position and length, and scores that were not compared with human grades mean little | Scores, reasons, agreement with people | What the rubric does not ask, and mistakes that the judge and the judged model share | [Zheng 2023](https://arxiv.org/html/2306.05685), [Anthropic](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) |

## Is what is written true and usable

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `source-trace` | A claim says what its source says | Find who is behind the source, look for better coverage, trace the claim to the original. Look for evidence against it too | Link, date, version, the passage. Mark what was seen only in a search summary, and what is a guess | Whether the original is right | [SIFT](https://hapgood.us/2019/06/19/sift-the-four-moves/), rule of thumb |
| `lateral-reading` | A source can be trusted | Leave the site and see what others say about it | What others say, with links | Whether one claim in it is true | [Civic Online Reasoning](https://cor.inquirygroup.org/curriculum/collections/teaching-lateral-reading/) |
| `claim-check` | Which facts in a text by a model are made up | Turn each claim into a question, answer it from a source without looking at the draft, then fix the draft. A model that answers from memory can repeat the same mistake | Questions, answers with their sources, what changed | Claims with no source to check against | [CoVe](https://arxiv.org/abs/2309.11495), rule of thumb |
| `evidence-grade` | How sure a conclusion is | Rate each conclusion high, moderate, low or very low by bias, consistency, directness, precision and what went unpublished. GRADE itself is for health care | Rating and reason for each conclusion | Whether the conclusion is true: the grade is a judgment, not a measurement | [GRADE](https://www.gradeworkinggroup.org/), rule of thumb |
| `fact-match` | What a document says agrees with the real thing, or with its version in another language | Compare every path, number, name and option with the code, the system or the source. Compare two languages sentence by sentence | List of what was compared and what differed | What the document, or both versions, leave out | Rule of thumb |
| `doc-examples` | Commands and examples in a document work | Run them exactly as written, by a tool where possible | The run output | Whether the text around them is right | [doctest](https://docs.python.org/3/library/doctest.html) |
| `link-check` | Links lead somewhere | Run a link checker | List of broken links | Whether the page says what is claimed | [lychee](https://github.com/lycheeverse/lychee) |
| `fresh-reader` | Someone new can use it | Give a real task to someone who has not seen it, say nothing, note where they stop. About five people find most problems | Tasks done, places they got stuck | With a model as the reader, only part of what people would hit | [NN/g](https://www.nngroup.com/articles/usability-testing-101/) |

## Is it safe

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `threat-model` | What could go wrong and what is done about it | Ask: what are we building, what can go wrong, what do we do, was it enough | Threats and answers | Threats nobody thought of | [OWASP](https://community.owasp.org/Threat_Modeling) |
| `vulnerability-scan` | No dependency has a known vulnerability | Run the scanner of the language | Findings and versions | Vulnerabilities not yet known, and those in your own code | [govulncheck](https://go.dev/doc/security/vuln/) |
| `secret-scan` | No password or key is in the files or history | Scan the change and the git history | Findings, without the secret itself | Secrets of an unknown shape | [gitleaks](https://github.com/gitleaks/gitleaks) |

## Can it be put into service, and taken back

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `dry-run` | What a change will do before it does it | Print what would change against the live state and read it | The output | Failures while applying. It goes stale | [Terraform](https://developer.hashicorp.com/terraform/cli/commands/plan), [kubectl](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_diff/) |
| `state-readback` | The change really took effect | Read the state with a command other than the one that changed it | State before and after | Whether it stays that way | Rule of thumb |
| `smoke-test` | The most important behaviour works at all | A few quick checks before the costlier tests, and again after a release | Results | Everything outside those few checks | [SRE book](https://sre.google/sre-book/testing-reliability/) |
| `canary` | A change is safe on a small share of real traffic | Send a small share to the new version, compare with the old one, widen in steps | Metrics of both versions and the decision | Problems that show only at full size | [SRE workbook](https://sre.google/workbook/canarying-releases/) |
| `restore-test` | A backup or a way back really works | Restore it somewhere safe and compare. Time it | Restored result and time taken | Failures of a different kind | [SRE book](https://sre.google/sre-book/data-integrity/) |

## What only judgment can settle

| Method | What it shows | How | Evidence | What it does not show | Source |
|---|---|---|---|---|---|
| `fresh-review` | Faults the worker cannot see | A new agent with no context of the job reads every change against the request and reruns the checks | Findings with location and evidence | Faults the reviewer misses too. A clean review proves nothing by itself | [Google](https://google.github.io/eng-practices/review/reviewer/looking-for.html), [NASA IV&V](https://www.nasa.gov/ivv-overview/), rule of thumb |
| `panel-inspection` | Design problems, from several views | Three to five people or agents look alone against the same list, then merge | Merged list, the most harmful first | What all of them miss, above all agents of the same model. It does not replace trying it with users | [NN/g](https://www.nngroup.com/articles/how-to-conduct-a-heuristic-evaluation/), rule of thumb |
| `user-check` | It is what the user wanted | Show the result and ask one clear question | The user's answer | Faults the user cannot see | Rule of thumb |

## Adding a method

- Add one row and fill every column. There is no method without something it does not show: costs and cautions go under "How".
- Link a source you have read. Without one, write `Rule of thumb`; when the row says more than its source, add it after the
  link.
- Do not rename a method. Past plans and reports point to its name.

## Limits

- A source explains the method. It does not promise that the method fits the work at hand.
- "How" is a summary. Read the source when it is not enough to work by. Not every sentence was compared with its source, so
  `Rule of thumb` may be missing somewhere.
- The list is not complete. Replace the Wikipedia links when a better source is found.
