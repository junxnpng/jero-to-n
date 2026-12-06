# Agent harnesses and instruction-file conventions for building a custom code review system (state as of 2026-12-05)

Research date: 2026-12-05. Unless marked otherwise, every claim was read from the primary doc or repo on that date. Raw copies of the fetched files sit in the session scratchpad and are not kept.

## Q1. Anthropic / Claude Code: how the first-party review features work, and what Anthropic's engineering posts say

### Takeaway
Anthropic offers five ways to get a review: the managed **Code Review** service, the local bundled `/code-review` skill (alias `/review`), cloud **ultrareview** (`/code-review ultra`), `/security-review` and its GitHub Action, and your own CI through `claude-code-action`. All of them use the same pattern: parallel finders, then a separate verification or filter pass, then a high-precision output, with an explicit list of false positives to exclude. The confidence-scoring design (0–100 scale, threshold 80) the question describes is the **2025 version** of the open-source plugin. Since December 2025 the plugin replaces the score with per-issue validation subagents that return a binary validated/not-validated result.

### Cited Findings

**Open-source `code-review` plugin (the prompt is public)**
- Plugins moved out of `anthropics/claude-code`. Its `plugins/README.md` now says "Anthropic's plugins are developed in claude-plugins-official", and the old marketplace installs them from there. The last commit to the old path was on 2026-10-26: "Install code-review from claude-plugins-official too". — [anthropics/claude-code plugins/README.md](https://github.com/anthropics/claude-code/blob/main/plugins/README.md); [current file](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- The plugin is a single **command file**, `commands/code-review.md`, with this frontmatter: `allowed-tools: Bash(gh issue view:*), Bash(gh search:*), Bash(gh issue list:*), Bash(gh pr comment:*), Bash(gh pr diff:*), Bash(gh pr view:*), Bash(gh pr list:*), mcp__github_inline_comment__create_inline_comment`, `description: Code review a pull request`, `disable-model-invocation: false`. — [claude-plugins-official code-review.md](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- **Current pipeline (claude-plugins-official, unchanged in substance since about January 2026):**
  1. A haiku agent checks eligibility: the PR is closed, is a draft, does not need review, or "Claude has already commented". The prompt adds: "Still review Claude generated PR's."
  2. A haiku agent returns the paths of the relevant CLAUDE.md files: the root one plus those in directories of modified files.
  3. A sonnet agent summarizes the PR.
  4. **4 parallel reviewers.** "Agents 1 + 2: CLAUDE.md compliance sonnet agents … only consider CLAUDE.md files that share a file path with the file or parents." Agent 3 is an "Opus bug agent: Scan for obvious bugs. Focus only on the diff itself without reading extra context." Agent 4 is an "Opus bug agent: Look for problems that exist in the introduced code … security issues, incorrect logic". Every subagent also gets the PR title and description.
  5. "For each issue found … launch parallel subagents to validate the issue". These use Opus for bugs and Sonnet for CLAUDE.md violations, and check that the cited "CLAUDE.md rule … is scoped for this file and is actually violated."
  6. Issues that were not validated are filtered out.
  7. The summary goes to the terminal. GitHub comments are posted only with `--comment`.
  8. The agent drafts its comment list privately.
  9. Inline comments go through `mcp__github_inline_comment__create_inline_comment` with `confirmed: true`. A committable suggestion is allowed only for small, self-contained fixes ("6+ lines, structural changes" get no suggestion block), and the prompt says "Only post ONE comment per unique issue."
  
  — [claude-plugins-official code-review.md](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- The high-signal criteria are quoted from the current prompt. Flag only: "code will fail to compile or parse", "will definitely produce wrong results regardless of inputs", and "Clear, unambiguous CLAUDE.md violations where you can quote the exact rule being broken." Do NOT flag "Code style or quality concerns; Potential issues that depend on specific inputs or state; Subjective suggestions". The prompt also says: "If you are not certain an issue is real, do not flag it. False positives erode trust and waste reviewer time." — [same](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- The current false-positive list, verbatim:
  - "Pre-existing issues"
  - "Something that appears to be a bug but is actually correct"
  - "Pedantic nitpicks that a senior engineer would not flag"
  - "Issues that a linter will catch (do not run the linter to verify)"
  - "General code quality concerns (e.g., lack of test coverage, general security issues) unless explicitly required in CLAUDE.md"
  - "Issues mentioned in CLAUDE.md but explicitly silenced in the code (e.g., via a lint ignore comment)"
  
  — [same](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- The prompt also sets "Agent assumptions" to cut wasted calls: "All tools are functional … Do not test tools or make exploratory calls … Only call a tool if it is required". It requires code links to use the full SHA in the form `blob/<sha>/path#L4-L7`, with at least one line of context on each side. — [same](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-review/commands/code-review.md)
- **The earlier version (2025-10-24 to about 2025-12-06) is the one with confidence scoring.** The Nov-2025 revision (commit b85cc4474f) says to launch "5 parallel Sonnet agents":
  - #1 CLAUDE.md audit, noting that "CLAUDE.md is guidance for Claude as it writes code, so not all instructions will be applicable during code review"
  - #2 a shallow scan of the diff for obvious bugs
  - #3 "Read the git blame and history of the code modified"
  - #4 "Read previous pull requests that touched these files, and check for any comments on those pull requests that may also apply"
  - #5 "Read code comments in the modified files, and make sure the changes … comply"
  
  Next, "For each issue … launch a parallel Haiku agent" scores it from 0 to 100 against a verbatim rubric:
  - 0: false positive or pre-existing
  - 25: "Somewhat confident"
  - 50: "Moderately confident … nitpick"
  - 75: "Highly confident … very likely it is a real issue that will be hit in practice … or directly mentioned in the relevant CLAUDE.md"
  - 100: "Absolutely certain"
  
  The prompt then says: "Filter out any issues with a score less than 80". Its false-positive list adds two entries: "Changes in functionality that are likely intentional" and "Real issues, but on lines that the user did not modify". It also says "Do not check build signal … it is safe to assume that they will be run separately as part of CI." The very first commit (546f0b46ac, 2025-10-24) had 4 agents (#1–2 CLAUDE.md, #3 shallow bug scan, "#5" git blame/history), with the same 0–100 scale and threshold 80. — [claude-code commit history for plugins/code-review/commands/code-review.md](https://github.com/anthropics/claude-code/commits/main/plugins/code-review/commands/code-review.md)
- The commit log shows the evolution:
  - 2025-12-06 "Update the code review prompt"
  - 2025-12-15 "Make no-comment the default"
  - 2025-12-17 "Add inline comments with suggestions"
  - 2025-12-18 "Require committable suggestions to be complete"
  - 2026-01-08 "simplify inline comment instructions and clarify issue criteria"
  - 2026-03-12 "pass confirmed=true when posting inline comments"
  
  — [same](https://github.com/anthropics/claude-code/commits/main/plugins/code-review/commands/code-review.md)
- `pr-review-toolkit` (claude-plugins-official) ships 6 subagents: `code-reviewer`, `code-simplifier`, `comment-analyzer`, `pr-test-analyzer`, `silent-failure-hunter`, `type-design-analyzer`. Its `code-reviewer.md` frontmatter is `name: code-reviewer`, a long `description` with trigger scenarios, `model: opus`, `color: green`. The agent rates each issue 0–100 in bands: 0–25 likely false positive, 26–50 nitpick, 51–75 valid but low impact, 76–90 important, 91–100 critical or an explicit CLAUDE.md violation. The prompt says "**Only report issues with confidence ≥ 80**" and groups findings into "Critical: 90-100, Important: 80-89". By default it reviews unstaged `git diff`. — [pr-review-toolkit/agents/code-reviewer.md](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/pr-review-toolkit/agents/code-reviewer.md)

**Bundled `/code-review` in the Claude Code CLI (as of Dec 2026)**
- "`/review` is an alias of `/code-review`." It reviews the current branch: commits ahead of upstream plus uncommitted changes, falling back to `main`. It also accepts a PR number, a branch range (`main...my-feature`), a commit range, or a path. Flags are `--fix`, `--comment` (GitHub inline comments, or a single GitLab note via `glab`), `--post` (ultra only), and `--max-findings <n>|all|default`. Where the review reports through the findings tool, the default limit is 32. — [code.claude.com/docs/en/code-review-local](https://code.claude.com/docs/en/code-review-local)
- **Effort levels trade coverage for confidence**: "At `low`, the review reports the findings it's most confident in, so you see fewer false positives. From `medium` through `max`, the review broadens coverage." The last level you typed is remembered. — [same](https://code.claude.com/docs/en/code-review-local)
- The skill runs as a background **forked subagent** with its own context window. It reads CLAUDE.md but "doesn't read `REVIEW.md`". Desktop hosts receive findings through a `ReportFindings` tool (file location, one-sentence summary, category tag such as `correctness`). It is a **bundled skill with no SKILL.md on disk**. To replace it, "write a project or personal skill named `code-review`". To stop Claude from invoking it on its own, set `"skillOverrides": {"code-review": "user-invocable-only"}`. — [same](https://code.claude.com/docs/en/code-review-local)

**Managed Code Review (Team/Enterprise)**
- The pipeline has four stages: "**Find**: several agents examine the diff and the surrounding code in parallel. **Verify**: a verification step checks the candidate findings against the code and filters out false positives. **Rank**: … deduplicated and ranked by severity. **Post**". It runs on Anthropic infrastructure with read-only repo access, "without building or running your code". It "doesn't approve or block the pull request" except through a Claude Approvals policy. Review levels are **Quick / Standard (default) / Deep**, and admins get no model choice. — [code.claude.com/docs/en/code-review](https://code.claude.com/docs/en/code-review)
- There are three severity levels: "🔴 Important — A bug that should be fixed before merging; 🟡 Nit — A minor issue worth fixing; 🟣 Pre-existing — A bug that was in the codebase before this PR." The check run is named "Claude Code Review". Its last line carries machine-readable counts: `<!-- bughunter-severity: {"nit":1,"normal":2,"pre_existing":0} -->`, which CI can use for merge gating. — [code-review-pull-requests](https://code.claude.com/docs/en/code-review-pull-requests)
- Launch blog (2026-03-09, research preview; the page now carries a GA update note):
  - "Before, 16% of PRs got substantive review comments. Now 54% do."
  - "on large PRs (over 1,000 lines changed), 84% get findings, averaging 7.5 issues. On small PRs under 50 lines … 31%, averaging 0.5 issues"
  - "less than 1% of findings are marked incorrect"
  - "generally average $15–25"
  - "average review takes around 20 minutes"
  - "built for depth, not speed"
  - "It won't approve PRs"
  - review depth scales with PR size, with "more agents" for large PRs
  
  — [claude.com/blog/code-review](https://claude.com/blog/code-review). The <1% metric reflects Anthropic's internal use, and one non-primary blogger disputes it as counting only explicit "incorrect" marks. — [DEV Community critique](https://dev.to/kenimo49/i-asked-3-claude-code-sub-agents-to-review-the-same-pr-they-disagreed-on-41-of-the-comments-2m57) (anecdotal)
- Billing is per token through usage credits, billed to the organization. The admin page shows the average cost per review for each repository. — [code-review-costs](https://code.claude.com/docs/en/code-review-costs)

**Ultrareview**
- It is a research preview. "`/code-review ultra`", with `/ultrareview` as an alias, launches "a fleet of reviewer agents in a cloud sandbox". "every reported finding is independently reproduced and verified". It defaults to the current branch against the default branch, or takes a PR number. It requires a claude.ai login and is unavailable on Bedrock, Vertex, Foundry, ZDR, HIPAA, or CMEK setups. It shows a cost estimate and free-run count before launch, and Claude never starts it on its own. `claude ultrareview` is the non-interactive CI form. — [code.claude.com/docs/en/ultrareview](https://code.claude.com/docs/en/ultrareview)

**`/security-review` and `anthropics/claude-code-security-review`**
- The command frontmatter is `allowed-tools: Bash(git diff:*), Bash(git status:*), Bash(git log:*), Bash(git show:*), Bash(git remote show:*), Read, Glob, Grep, LS, Task`. It injects context with ``!`git status` `` style blocks and opens with the persona "You are a senior security engineer". — [.claude/commands/security-review.md](https://github.com/anthropics/claude-code-security-review/blob/main/.claude/commands/security-review.md)
- Core instruction: "MINIMIZE FALSE POSITIVES: Only flag issues where you're >80% confident of actual exploitability". The prompt walks through categories (input validation, authn/z, crypto, injection …), then three phases (repository context, comparative analysis, vulnerability assessment). The required markdown output gives file, line, severity, category, description, exploit scenario, and recommendation. Severity runs HIGH / MEDIUM / LOW, and anything with confidence "Below 0.7: Don't report". — [same](https://github.com/anthropics/claude-code-security-review/blob/main/.claude/commands/security-review.md)
- The execution recipe: "1. Use a sub-task to identify vulnerabilities … 2. Then for each vulnerability … create a new sub-task to filter out false-positives. Launch these sub-tasks as parallel sub-tasks … 3. Filter out any vulnerabilities where the sub-task reported a confidence less than 8" (on a 1–10 scale). — [same](https://github.com/anthropics/claude-code-security-review/blob/main/.claude/commands/security-review.md)
- The FP filter has **17 HARD EXCLUSIONS**: DoS or resource exhaustion, secrets on disk that are otherwise secured, rate limiting, memory/CPU exhaustion, missing input validation without proven impact, GitHub Actions sanitization unless triggerable from untrusted input, missing hardening, theoretical races, outdated dependencies, memory safety in memory-safe languages, test-only files, log spoofing, path-only SSRF, user content in AI prompts, regex injection, ReDoS, insecure docs, and missing audit logs. It also has **12 PRECEDENTS**, for example "UUIDs can be assumed to be unguessable", "Environment variables and CLI flags are trusted values", "React and Angular are generally secure against XSS … unless … dangerouslySetInnerHTML", and "A lack of permission checking … in client-side JS/TS code is not a vulnerability". The source numbers "16." twice, so the list looks like 16 items but has 17. — [same](https://github.com/anthropics/claude-code-security-review/blob/main/.claude/commands/security-review.md)
- In the Action, `claudecode/findings_filter.py` adds a **deterministic regex pre-filter** (DoS, rate limiting, resource, open redirect, memory safety outside C/C++, regex injection, SSRF patterns) ahead of the LLM filter in `claude_api_client.py`. — [claudecode/findings_filter.py](https://github.com/anthropics/claude-code-security-review/blob/main/claudecode/findings_filter.py)
- Action inputs: `claude-api-key`, `comment-pr`, `upload-results`, `exclude-directories`, `claude-model` (default `claude-opus-4-1-20250805`), `claudecode-timeout` (20), `run-every-commit`, `false-positive-filtering-instructions`, `custom-security-scan-instructions`. The README warns that it is "not hardened against prompt injection" and should only review trusted PRs. — [README](https://github.com/anthropics/claude-code-security-review)
- claude-plugins-official now also has a much larger `claude-security` plugin. It contains about 15 agents (scan-researcher, scan-verifier, patch-generator, patch-verifier …), skills with `jobs/` and `specs/` subfolders, `workflows/scan.js` and `triage.js`, hooks, and a `ci-review` skill. I only listed the tree and did not read its contents. — [claude-plugins-official/plugins/claude-security](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-security)

**claude-code-action in CI**
- The docs' review workflow uses `anthropics/claude-code-action@v1` with `prompt: "/code-review:code-review --comment ${{ github.repository }}/pull/${{ github.event.pull_request.number }}"` and `claude_args: '--allowedTools "mcp__github_inline_comment__create_inline_comment"'`. The docs explain the `claude_args` line is still needed "because the … Action starts the MCP server that posts inline comments only when `--allowedTools` in `claude_args` names it." — [code.claude.com/docs/en/github-actions](https://code.claude.com/docs/en/github-actions)

**Anthropic engineering posts**
- "Harness design for long-running apps" (Prithvi Rajasekaran, 2026-03-24):
  - Agents "reliably skew positive when grading their own work".
  - "tuning a standalone evaluator to be skeptical turns out to be far more tractable" than making a generator self-critical.
  - "Out of the box, Claude is a poor QA agent": it finds real issues and then dismisses them.
  - Calibration came from few-shot examples with score breakdowns and repeated reading of evaluator logs.
  - Before each sprint the generator and evaluator negotiate a "sprint contract" with testable criteria that each have hard thresholds (one sprint had 27). Agents communicate through files.
  - On Opus 4.6 the per-sprint evaluator was dropped for one final QA pass, because "the evaluator is not a fixed yes-or-no decision".
  
  — [anthropic.com/engineering/harness-design-long-running-apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)

### Inferences
- Every Anthropic review artifact uses the same three-stage shape: (a) cheap gating and context gathering (haiku), (b) several independent finders split by concern (rules vs bugs vs history), and (c) **per-finding verification by a fresh agent**, with only verified items posted. In Dec 2025 Anthropic moved from a numeric 0–100 score to binary validation and from Sonnet/Haiku to Opus for bug finding and validation. That suggests a capable validator with a yes/no question works better than a calibrated score from a weak model. This is my inference: there is no published ablation.
- The false-positive exclusion list is the main precision lever and costs little to copy. Pairing it with a deterministic regex pre-filter, as in the security Action, is a cheap extra layer.
- The managed service's machine-readable severity line (`bughunter-severity`) is a good pattern for a custom harness: emit structured counts so CI can gate merges without parsing prose.

### Gaps
- I did not read the managed Code Review's internal prompts, agent counts, or models; they are not public. The docs only say "several agents" and "Code Review chooses the Claude models".
- I did not fetch "Building effective agents", "How we built our multi-agent research system", "Writing effective tools for agents", "Effective context engineering for AI agents", or "How Anthropic teams use Claude Code" in this session, so this file has no quotes from them.
- I could not confirm the GA date of Code Review beyond the update note on the blog page.

## Q2. OpenAI / Codex: code review features, AGENTS.md review rules, training and priorities, and the agents.md standard

### Takeaway
Codex review runs in GitHub (`@codex review`, or automatic) and in the CLI (`/review`). In GitHub it posts **only P0/P1 findings**. Repository-specific review guidance lives in an `AGENTS.md` section, which the docs (as of December 2026) call **`## Code Review Rules`**; earlier docs used "Review guidelines". OpenAI's published design philosophy is "precision is more important for usability than recall", and its reviewer is a dedicated training task with repository access and code execution.

### Cited Findings
- Codex "posts a standard GitHub code review focused on serious issues … In GitHub, Codex flags only P0 and P1 issues". It is triggered by a `@codex review` comment (Codex reacts with 👀) or by the **Automatic review** toggle with a **Review trigger** setting. Security Review is a separate research-preview mode. — [learn.chatgpt.com/docs/third-party/github](https://learn.chatgpt.com/docs/third-party/github) (redirected from developers.openai.com/codex/integrations/github)
- The docs say: "Codex searches your repository for `AGENTS.md` files and follows the applicable code review rules. Add a `## Code Review Rules` section to the file closest to the code the rules govern. Use `###` headings to group related checks". Their example:
  ```md
  ## Code Review Rules
  ### Experiment cohorts
  - Do not filter treatment comparisons on post-exposure behavior, including conversion or retention.
    Safe path: build cohorts from assignment or exposure; report conversion as an outcome.
  ```
  The docs' rule-writing advice: "Start with two or three concise rules"; "Focus on consequential, repository-specific behavior"; "State the safe path or exception"; "Keep rules scoped and durable"; "Leave mechanical checks in CI". — [same](https://learn.chatgpt.com/docs/third-party/github)
- Search snippets of earlier docs show a `## Review guidelines` section with examples like "Flag typos and grammar issues as P0 issues … Flag missing tests as P1 issues". I could not confirm this wording on the live page, which now uses "Code Review Rules". — [search snippet: developers.openai.com/codex/integrations/github](https://developers.openai.com/codex/integrations/github)
- "Custom Code Review rules for Codex" (OpenAI developer blog, about July 2026 per search metadata; the page carries no date):
  - "weekly PR volume has more than doubled since Q4".
  - In OpenAI's eval suite of known rule violations and safe counterexamples, "rule-guided variants recovered 98% of the required custom findings, compared with 58.3% in the baseline control."
  - The four evaluation axes are **Coverage, Restraint** (clean changes and valid exceptions avoid findings), **Retention** (still catches ordinary bugs), and **Actionability**.
  - "broad instructions could easily create noise. Small, scoped sets with an explicit safe path helped".
  - "If removing a rule would not change the review, leave it out."
  - The suggested test protocol: "one change that should trigger the rule, one safe counterexample, and one unrelated change".
  - The Codex repo's own `AGENTS.md` has a Code Review Rules section (lines 85–110 at the linked commit) covering breaking changes such as `rawResponseItem/*`.
  
  — [developers.openai.com/blog/custom-code-review-rules-for-codex](https://developers.openai.com/blog/custom-code-review-rules-for-codex)
- "A Practical Approach to Verifying Code at Scale" (OpenAI Alignment blog, 2025-12-01; Trębacz, Arnesen, Cassirer, Johnson, Lin, Sottiaux):
  - "Precision is more important for usability than recall"; the team aims to "optimize for signal-to-noise first".
  - Stylistic comments can have negative value.
  - Giving a model repo access plus code execution beat diff-only review on both critical catches and false alarms, and dedicated training improved it further.
  - The deployed reviewer is trained as a separate task from training-time graders.
  - Reported numbers: comments on 36% of Codex-cloud-generated PRs; 52.7% of comments addressed with a code change (46% on Codex PRs vs 53% on human PRs); over 80% positive reactions; over 100k external PRs/day as of Oct 2025.
  - The precision/recall tradeoff "can be steered by … AGENTS.md".
  - Over-reliance is flagged as a risk.
  
  — [openai.com/safety-alignment/scaling-code-verification](https://openai.com/safety-alignment/scaling-code-verification/)
- Codex CLI `/review`: "Ask Codex to review your working tree … focusing on behavior changes and missing tests. It uses the current session model unless you set `review_model` in `config.toml`." — [learn.chatgpt.com/docs/cli/slash-commands](https://learn.chatgpt.com/docs/cli/slash-commands)
- Codex AGENTS.md discovery has three steps:
  1. Global: `~/.codex/AGENTS.override.md`, else `AGENTS.md`, using the first non-empty file.
  2. Project: from the git root walking down to the cwd, each directory checks `AGENTS.override.md`, then `AGENTS.md`, then fallback names.
  3. Files are concatenated root-down; "Files closer to your current directory override earlier guidance because they appear later"; concatenation stops at `project_doc_max_bytes` (32 KiB default).
  
  — [Codex AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md)
- agents.md: "A simple, open format for guiding coding agents, used by over 60k open-source projects … Think of AGENTS.md as a README for agents". It is plain markdown with no required fields. The example sections are "Setup commands", "Code style", "Dev environment tips", "Testing instructions", and "PR instructions". Listed adopters include Codex, Jules, Gemini CLI, Cursor, GitHub Copilot coding agent, VS Code, Devin, Windsurf, Amp, Aider, Zed, Warp, goose, opencode, Junie, and Factory. — [agents.md](https://agents.md/)

### Inferences
- OpenAI and Anthropic converge on the same choices: precision over recall, verification against the real repo rather than the diff alone, and repo-scoped rule files placed next to the code. OpenAI's 58.3%→98% result is the strongest public evidence that **short, scoped, invariant-plus-safe-path rules** materially improve review on repo-specific issues. Its "Restraint" axis suggests every rule should ship with a negative test case.
- For a custom harness, a P0/P1-only output contract (or Important-only) is the default both vendors chose for PR-posted reviews.

### Gaps
- I did not find P0–P3 definitions published by OpenAI beyond the "only P0 and P1" statement.
- The exact date of the Custom Code Review rules post is unconfirmed.
- No public data on Codex review false-positive rates appears in the text; the post says such data is only in charts.

## Q3. Instruction-file conventions (CLAUDE.md, AGENTS.md, REVIEW.md, Copilot, Cursor Bugbot, CodeRabbit, Greptile) and evidence on effectiveness

### Takeaway
Every vendor has converged on hierarchical markdown files that are resolved by directory proximity to changed files, with size caps and a split between always-on project context and review-only rules. They differ on **which branch the review rules are read from**: Anthropic reads REVIEW.md from the base branch and never from the PR, and Bugbot reads its YAML from the base branch, while Copilot reads instructions from the **head branch** and Greptile from the source branch. That difference matters for prompt injection. Evidence on whether context files help is mixed: generated or bloated files can hurt, while minimal human-written files and scoped review rules help.

### Cited Findings

**CLAUDE.md**
- Locations include a managed policy file, `~/.claude/CLAUDE.md`, `./CLAUDE.md` or `./.claude/CLAUDE.md`, and `CLAUDE.local.md`, plus `.claude/rules/*.md` with an optional `paths` frontmatter for path-scoped loading. — [code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory)
- "**Size**: target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence." "Imports … don't reduce its context cost." If two instructions contradict each other, "Claude may pick one arbitrarily". `/doctor prompt-audit` audits instruction files. — [same](https://code.claude.com/docs/en/memory)
- Imports use the `@path/to/import` syntax, resolve relative to the importing file, and recurse to a maximum depth of four hops. They are skipped inside code spans and fences. — [same](https://code.claude.com/docs/en/memory)
- "Claude treats CLAUDE.md files and auto memory as context. They aren't enforced configuration. To block an action … use a PreToolUse hook". — [same](https://code.claude.com/docs/en/memory)
- AGENTS.md interplay: Claude Code reads `AGENTS.md` only if there is no CLAUDE.md or CLAUDE.local.md; if a CLAUDE.md exists it reads CLAUDE.md only, unless that file imports `@AGENTS.md`. This is configurable. — [same](https://code.claude.com/docs/en/memory)

**REVIEW.md (Claude Code Review only)**
- REVIEW.md holds "instructions for reviews alone". The finding agents and the verifying agents both receive it, and "the step that writes the final review consults it before settling severity". It is read from the base or default branch, "never from the pull request's own changes". Subdirectory REVIEW.md files work on a protected branch, except under test, fixture, example, generated, or vendor directories. The **local `/code-review` does not read REVIEW.md.** — [code-review-customize](https://code.claude.com/docs/en/code-review-customize)
- The official example uses these headings: `# Review instructions` / `## What Important means here` / `## Cap the nits` ("Report at most five Nits per review.") / `## Do not report` (CI-enforced lint/format/types, `src/gen/`, `*.lock`, test-only code) / `## Always check` (new API routes have an integration test, no PII in logs, tenant-scoped queries). — [same](https://code.claude.com/docs/en/code-review-customize)
- Recommended levers: redefine Important; cap nits; skip paths or categories, or set a higher bar ("in `scripts/`, only report if near-certain and severe"); add team rules; and "require evidence … 'behavior claims need a `file:line` citation in the source, not an inference from naming.'" — [same](https://code.claude.com/docs/en/code-review-customize)
- Include and size limits:
  - `@file.md` on its own line, root-level files only, one level deep.
  - At most 8 included files.
  - REVIEW.md plus includes under 150,000 bytes; subdirectory REVIEW.md files under 150,000 bytes total.
  - At most 64 relative markdown links.
  - Skill include: `@.claude/skills/<folder>/SKILL.md` (at most 30,000 bytes, at most 8, protected branch only).
  
  — [same](https://code.claude.com/docs/en/code-review-customize)

**GitHub Copilot code review**
- File types:
  - `.github/copilot-instructions.md` for the whole repository.
  - `.github/instructions/NAME.instructions.md` for paths, with frontmatter `applyTo: "**/*.ts,**/*.tsx"` and an optional `excludeAgent: "code-review"` or `"cloud-agent"`.
  - `AGENTS.md` files anywhere ("the nearest `AGENTS.md` file in the directory tree will take precedence").
  
  Path-specific instructions are supported on github.com only for cloud agent and code review. — [docs.github.com add-repository-instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions)
- "When reviewing a pull request, Copilot reads repository custom instructions, agent instructions, and agent skills from the **head branch** (the branch with your changes), not the base branch." A per-repo toggle, "Use custom instructions when reviewing pull requests", is on by default. — [same](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions)

**Cursor Bugbot**
- `.cursor/BUGBOT.md`: "Bugbot always includes the root `.cursor/BUGBOT.md` file and any additional files found while traversing upward from changed files". It "doesn't look for `BUGBOT.md` files outside `.cursor/`". `.cursor/rules/*.mdc` project rules do not apply unless BUGBOT.md links to them. Linked `.md` and `.mdc` files each count as a separate rule. — [cursor.com/docs/bugbot](https://cursor.com/docs/bugbot)
- The merge order is "Team Rules → project .cursor/BUGBOT.md (including nested files) → learned rules → manual rules". Each rule is truncated at 30,000 characters, and all rules combined are capped at 100,000. There is an "Automatically Learn Rules" switch. `.cursor/config/bugbot.yaml` is read from the PR's **base** branch. Effort can be Low / Default / High / "Smart". — [same](https://cursor.com/docs/bugbot)
- Unexplained observation: the fetched Bugbot page refers to "Grok Build" and links media on x.ai and grok.com, which suggests a change of ownership or branding at Cursor in 2026. I did not verify this.

**CodeRabbit and Greptile**
- `.coderabbit.yaml` (or `.yml`, or `.coderabbit.config.ts`) lives at the repo root. With no `version` field it uses schema V2: `reviews.profile` (`chill`/`assertive`), `reviews.path_instructions`, and `knowledge_base.code_guidelines`. With `version: 3`, path instructions and custom pre-merge checks move to "Markdown documents in `.coderabbit/`". — [docs.coderabbit.ai configuration file](https://docs.coderabbit.ai/getting-started/yaml-configuration)
- `greptile.json` sits at the repo root and is "read from the source branch of the PR". Fields include `strictness` (1, 2 or 3; default 2), `instructions`, `customContext.rules[{rule, scope}]`, `files[{path, description, scope}]`, `other`, `patternRepositories`, and `statusCheck`. The recommended newer format is a `.greptile/` folder with cascading per-directory config. — [greptile.com/docs greptile.json](https://www.greptile.com/docs/code-review-bot/greptile-json)

**Evidence on effectiveness**
- Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?" (arXiv 2602.11988, Feb 2026; ICLR 2026), as summarized from the abstract and snippets: context files tend to *reduce* task success compared with no context and raise inference cost by more than 20%. LLM-generated files fare worst, and developer-written files "slightly improve" success. Context files encourage broader exploration, and the authors recommend that human-written files "describe only minimal requirements". — [arXiv:2602.11988](https://arxiv.org/abs/2602.11988)
- arXiv 2601.20404 ("On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents"; 10 repos, 124 PRs, Codex, paired with/without) reports that AGENTS.md is associated with a 28.64% lower median runtime and 16.58% fewer output tokens, with comparable completion. This partly contradicts the cost finding above, but the two studies measure different things. — [arXiv:2601.20404](https://arxiv.org/abs/2601.20404)
- "Agent READMEs: An Empirical Study of Context Files for Agentic Coding" (arXiv 2511.12884) characterizes 2,303 context files from 1,925 repos. — [arXiv:2511.12884](https://arxiv.org/abs/2511.12884)
- OpenAI's review-specific eval: scoped AGENTS.md review rules raised recall of custom findings from 58.3% to 98% (see Q2). — [OpenAI blog](https://developers.openai.com/blog/custom-code-review-rules-for-codex)

### Inferences
- Shared recommendations across vendors:
  - keep the files short and scoped by directory
  - put review-only rules in a separate file or section
  - state the invariant and the safe path or exception
  - leave lint, format and type checks to CI
  - cap nits
  - require evidence (`file:line`) for claims
- For a custom harness, read the review rule files from the **base branch** (Anthropic, Bugbot) rather than the head branch (Copilot, Greptile). Otherwise a PR can rewrite the rules it is judged by.
- The negative findings from Gloaguen et al. concern task-solving, not review. For review, the only controlled evidence I found (OpenAI) is positive, as long as the rules are narrow.

### Gaps
- I did not fetch the full text of the arXiv papers. The figures come from abstracts and search snippets.
- I did not confirm Copilot code review's documented character limit for instruction files.
- I found no independent, non-vendor benchmark comparing REVIEW.md, BUGBOT.md, or Copilot instructions for review quality.

## Q4. Claude Code harness building blocks for a review system, and which fits which part

### Takeaway
Skills (SKILL.md) hold the review procedure and its reference material. Subagents (`.claude/agents/*.md`) give isolated, tool-restricted, model- and effort-pinned finders and verifiers. Hooks provide deterministic gates, because CLAUDE.md is "context, not enforced configuration". `claude -p --output-format json --json-schema` and the Agent SDK give structured findings for CI. `claude-code-action` and managed Code Review cover the GitHub side. Plugins package all of it.

### Cited Findings
- **Skills: file and frontmatter.** `.claude/skills/<name>/SKILL.md`; the older `.claude/commands/*.md` still works. Frontmatter fields:
  - `name`
  - `description` (recommended; `description` + `when_to_use` truncated at 1,536 chars in the listing)
  - `when_to_use`, `argument-hint`, `arguments`
  - `disable-model-invocation`, `user-invocable`
  - `allowed-tools`, `disallowed-tools`
  - `model`, `effort` (`low|medium|high|xhigh|max`)
  - `context: fork`, `agent`, `background`
  - `hooks`, `paths` (glob activation), `shell`
  - `metadata`, `license`, `compatibility`
  
  The docs advise: "Keep `SKILL.md` under 500 lines". The skill listing budget is 1% of the context window. After compaction, the first 5,000 tokens of each recently invoked skill are re-attached, within 25,000 total. — [code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills)
- **Skill authoring best practices (platform docs):**
  - `name` is at most 64 characters (lowercase, digits, hyphens; must not contain "anthropic" or "claude"); `description` is at most 1,024 characters.
  - "Always write in third person". Gerund names are recommended.
  - "Default assumption: Claude is already very smart".
  - Progressive disclosure: only metadata is preloaded, SKILL.md loads when relevant, references load on demand. "Keep references one level deep from `SKILL.md`".
  - "Create evaluations BEFORE writing extensive documentation"; build three scenarios.
  
  — [platform.claude.com agent-skills best-practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- **Subagents (`.claude/agents/*.md`) frontmatter:**
  - `name` and `description` (required)
  - `tools`, `disallowedTools`
  - `model` (`sonnet|opus|haiku|fable|<id>|inherit`)
  - `permissionMode`, `maxTurns`, `autoCompactWindow`
  - `skills` (preloads full skill content), `mcpServers`, `hooks`
  - `memory` (`user|project|local`), `background`
  - `omitClaudeMd`, `effort`, `isolation: worktree`
  - `color`, `initialPrompt`, `experimental.cacheTtl`
  
  — [code.claude.com/docs/en/sub-agents](https://code.claude.com/docs/en/sub-agents)
- **Hooks events (current list):** SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, **PreToolUse** (can block), PermissionRequest, PermissionDenied, **PostToolUse**, PostToolUseFailure, PostToolBatch, **SubagentStart/SubagentStop**, TaskCreated/TaskCompleted, **Stop**, StopFailure, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, FileChanged, WorktreeCreate/Remove, PreCompact/PostCompact, Pre/PostModelSwitch, Elicitation, and SessionEnd. Tool matchers look like `Bash`, `Edit|Write`, or `mcp__.*`. — [code.claude.com/docs/en/hooks](https://code.claude.com/docs/en/hooks)
- **Headless and structured output:** "use `--output-format json` with `--json-schema` and a JSON Schema … structured output in the `structured_output` field". JSON output also includes `total_cost_usd`. — [code.claude.com/docs/en/headless](https://code.claude.com/docs/en/headless)
- **Plugins** bundle `.claude-plugin/plugin.json`, `commands/`, `agents/`, `skills/`, `hooks/`, and MCP servers. The `claude-security` plugin also ships `workflows/*.js`. — [anthropics/claude-code plugins/README.md](https://github.com/anthropics/claude-code/blob/main/plugins/README.md); [claude-security tree](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-security)
- The official docs table lists "Your own reviewer, as a subagent or skill" as a supported way to get a review. — [code-review](https://code.claude.com/docs/en/code-review)

### Inferences
Suggested mapping, which is my synthesis:
- **Orchestration and procedure** → a skill (`context: fork`, `effort` pinned, `allowed-tools` limited to `git`/`gh` read commands), or a command file like the official plugin.
- **Finders split by concern** (rules compliance, diff bugs, history/blame, security) → separate subagents with `tools: Read, Grep, Glob, Bash(git …)`, a `model` and `effort` each, and `omitClaudeMd` where rule text is passed explicitly.
- **Per-finding verifiers** → a fresh subagent per finding that gets only the finding and the PR intent, plus an explicit FP exclusion list.
- **Deterministic gates** → hooks: PreToolUse to block posting or pushing, SubagentStop/Stop to validate the findings JSON schema, PostToolUse to run linters so the LLM does not flag lint.
- **CI** → `claude -p` with `--json-schema`, or `claude-code-action@v1` running the skill, then gate on severity counts.
- **Packaging** → a plugin.

### Gaps
- I did not fetch the Agent SDK structured-output docs or the "workflows" feature docs in detail.
- I did not verify how `effort` interacts with each model's available levels beyond "available levels depend on the model".

## Q5. Widely referenced open-source review skills and harnesses, and their structure

### Takeaway
The most-referenced open sources are Anthropic's own plugins (`code-review`, `pr-review-toolkit`, `claude-security`, and the security-review repo) and obra/superpowers' `requesting-code-review` and `receiving-code-review` skills. They use a small set of structures: one orchestration command or skill, specialist subagents, a templated reviewer prompt with explicit placeholders, and a 0–100 or binary validation filter.

### Cited Findings
- superpowers `requesting-code-review/SKILL.md` (frontmatter: `name`, `description: Use when completing tasks, implementing major features, or before merging …`) has this flow:
  1. Get `BASE_SHA`/`HEAD_SHA`.
  2. Dispatch a `general-purpose` subagent with the `code-reviewer.md` template, filling `{DESCRIPTION}`, `{PLAN_OR_REQUIREMENTS}`, `{BASE_SHA}`, `{HEAD_SHA}`.
  3. "Fix Critical issues immediately; Fix Important issues before proceeding; Note Minor issues for later."
  
  Its stated principle: the reviewer "gets precisely crafted context … never your session's history." — [obra/superpowers skills/requesting-code-review/SKILL.md](https://github.com/obra/superpowers/blob/main/skills/requesting-code-review/SKILL.md)
- The superpowers reviewer template has a "The spec is a vision document" section: "a reasonable person's expectation is a requirement, and a spec's silence is not permission". It also has a "Declined to judge" section that requires the reviewer to list behaviors it set aside before giving a verdict. — [code-reviewer.md](https://github.com/obra/superpowers/blob/main/skills/requesting-code-review/code-reviewer.md)
- superpowers `receiving-code-review/SKILL.md`:
  - Pattern: "READ → UNDERSTAND → VERIFY → EVALUATE → RESPOND → IMPLEMENT".
  - Forbidden responses: "You're absolutely right!", "Great point!".
  - "Verify before implementing".
  
  This is the author side of the review loop. — [receiving-code-review/SKILL.md](https://github.com/obra/superpowers/blob/main/skills/receiving-code-review/SKILL.md)
- superpowers also contains `subagent-driven-development/task-reviewer-prompt.md`, `re-review-prompt.md`, `references/final-review.md`, and a `scripts/review-package` script. I listed these files but did not read them. — [obra/superpowers tree](https://github.com/obra/superpowers)
- Anthropic's `pr-review-toolkit` and `code-review` structures are covered in Q1. — [claude-plugins-official](https://github.com/anthropics/claude-plugins-official/tree/main/plugins)

### Inferences
- A common best practice: give the reviewer **curated context** (the git range, plus requirements or intent), not the author's transcript. This matches Anthropic's generator/evaluator separation finding that self-grading skews positive.
- A complete review system needs both sides of the loop: reviewer skills, and a "receiving review" skill that makes the author agent verify each finding before applying it.

### Gaps
- I did not survey star counts or adoption metrics for community review plugins, or other community harnesses such as awesome-claude-code lists, so I cannot rank how "widely referenced" each one is beyond Anthropic's and superpowers'.
- I did not read the `anthropics/skills` repo for a review-specific skill.
