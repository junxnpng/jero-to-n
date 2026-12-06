---
name: jverify-static
description: Runs the Go build, go vet, go mod tidy, staticcheck, govulncheck, gofmt and a gitleaks secret scan on a committed change and on its merge-base, and reports only the findings the change adds. Runs none of the repository's tests or programs. Use after jverify-intake when verifying a change.
---

# jverify-static

Layer 2 of jverify. It writes the merge-base and the head out of git into temporary
folders, runs the checkers in both, and keeps only what is new on the head. A finding
that only moved (same file, rule, message and line text) is not new. Needs Python 3.9 or
newer; each checker below is used when it is on `PATH`.

**Settings come from the base.** The head's `staticcheck.conf`, `.gitleaks.toml` and
`.gitleaksignore` are replaced by the base's before anything runs, and a note says so.
A change cannot turn its own checks off. Inline markers (`//lint:ignore`, `//nolint`,
`gitleaks:allow`) are jverify-intake's job; the secret scan ignores `gitleaks:allow`.

## Run

Commit first: only committed changes are checked.

```bash
python3 ~/.claude/skills/jverify-static/scripts/static.py [--base origin/main] [--vulndb DIR]
```

| exit | meaning |
|---|---|
| 0 | pass: nothing new |
| 1 | fail: a check below found something new |
| 2 | unknown: a checker is missing or cannot run, the base does not build either, or the change is empty |
| 3 | usage or git error, or an internal error |

The result is `.git/jverify/<head>/jverify-static/result.json`; every command and its
output is in `static.log` next to it.

## Checks

| id | fails when | needs |
|---|---|---|
| `S-build` | `go build ./...` passes on the base and not on the head (both broken: unknown) | Go |
| `S-tidy` | `go mod tidy -diff` wants a line in `go.mod` or `go.sum` that it did not want on the base | Go 1.23+ |
| `S-vet` | a new `go vet` finding, or a new type error (often a test file that does not compile) | Go |
| `S-staticcheck` | a new staticcheck finding | staticcheck |
| `S-vuln` | a vulnerable function the code now calls; an import or a required module only goes to `needs_person` | govulncheck and the offline database |
| `S-format` | a changed `.go` file that gofmt would change, and the base's copy would not | Go |
| `S-secrets` | a new gitleaks finding in a changed file | gitleaks |

The Go checks run in every module the change touches (looked up on both sides; every
module when `go.work` changed), and only when `S-build` passes. A checker that is not
installed makes its check unknown, with the command that installs it:

```bash
go install honnef.co/go/tools/cmd/staticcheck@v0.8.2
go install golang.org/x/vuln/cmd/govulncheck@v1.10.0
brew install gitleaks
```

Install them only with the user's consent.

## Vulnerability database

govulncheck runs offline: `-db file://DIR`, where DIR is `--vulndb`, else
`$JVERIFY_VULNDB`, else `~/.cache/jverify/vulndb`. Nothing about the repository is sent
anywhere. Fetch or refresh the public database with:

```bash
~/.claude/skills/jverify-static/scripts/update-vulndb.sh            # dry run: shows what it would do
~/.claude/skills/jverify-static/scripts/update-vulndb.sh --apply    # download into DIR (old copy kept as DIR.prev)
~/.claude/skills/jverify-static/scripts/update-vulndb.sh --check    # is there a database, and of what date
```

Without a database `S-vuln` is unknown.

## Report

Name each new finding with its file and line, and every `needs_person` entry. When the
status is unknown, say which checker could not answer and what would settle it (install
it, fetch the database, fix the base). Do not call a change statically clean when this
skill did not pass.

## Limits

- **Languages:** the build and analysis checks are Go only; the secret scan reads every
  changed file.
- **Secrets:** only the changed files at the head are scanned, not the history: a secret
  added and removed again inside the change is not seen.
- **Matching:** a finding whose line text changed counts as new, even if the problem is
  old.
- **Environment:** the caller's `GOFLAGS` and `GOWORK` are not passed on, and
  `GOTOOLCHAIN=local` is set. Modules may be fetched through the usual `GOPROXY`.
- **What is written out:** as in jverify-tests: no submodules; names that differ only in
  case make the result unknown.
