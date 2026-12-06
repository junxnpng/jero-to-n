# Risk tier: green, yellow, red

The tier comes from the diff alone, using the green / yellow / red rules of the verification
design (sections 4.2-4.4). That design also uses a task id, the number of users of a changed
symbol, the time-of-day level and bundle re-grading; jreview has none of those inputs and
leaves them out. When unsure between two tiers, take the higher one.

These rules apply only to a diff that passed the preflight (SKILL.md stage 2.6): at least one
changed file is Go, Python or C/C++ code (kind code below, extension `.go`, `.py`, `.c`, `.h`,
`.cc`, `.cpp`, `.cxx`, `.hh`, `.hpp`, `.hxx`). A diff that changes only other files (tests,
config, data, build, lock, generated, doc, or a code file in another language) is not
reviewed at all, even when its paths match rule 1 below (for example a migration, a `*.sql`
file, a `Dockerfile` or a CI workflow alone). In a reviewed diff those same paths still make
the tier red.

## Inputs (run in the repository, `<mb>` = merge base SHA, `<head>` = fixed head SHA)

```
git diff --numstat <mb> <head>        # added and removed lines per file
git diff --name-only <mb> <head>      # changed files
git diff -U0 <mb> <head>              # added lines ("+" lines) for the content patterns
```

If any of these fails, or the merge base cannot be found, the tier is `red`
(reason `analysis failed`).

## File kinds (by path and extension)

- test: `**/*_test.go`, `**/test_*.py`, `**/*_test.py`, `**/conftest.py`, `**/*_test.c*`,
  `**/test_*.c*`; test data: `**/testdata/**`, `**/fixtures/**`, `**/__snapshots__/**`,
  `**/*.golden`, `**/*.snap`
- config: `*.yaml`, `*.yml`, `*.toml`, `*.json`, `*.ini`, `*.conf`
- data: `*.sql`, `*.csv`
- build: `go.mod`, `pyproject.toml`, `CMakeLists.txt`, `Makefile`, `Dockerfile`
- lock: `go.sum`, `uv.lock`, `poetry.lock`, `package-lock.json`, `Cargo.lock`
- generated: `**/*_gen.go`, `**/*.pb.go`, `**/*_pb2.py`
- doc: `*.md`, `*.rst`, `*.txt`
- code: everything else

## Rule 1, damage: red

Red when any changed path (lock files excluded) matches a pattern below, or any added line of
a file in that language matches a content pattern (lines that are only a comment do not
count).

| Class | Path patterns | Content patterns on added lines |
|---|---|---|
| auth | `**/auth/**`, `**/auth_*`, `**/*_auth.*`, `**/authn*`, `**/authz*`, `**/*oauth*`, `**/login*`, `**/session*`, `**/jwt*`, `**/*token*`, `**/permission*`, `**/rbac*`, `**/acl*` | none |
| crypto | `**/crypto/**`, `**/*crypt*`, `**/tls*`, `**/cert*`, `**/*secret*`, `**/signing/**`, `**/signature*`, `**/*_sign.*` | none |
| concurrency | `**/raft/**`, `**/paxos/**`, `**/consensus/**`, `**/replicat*`, `**/lock/**`, `**/*mutex*`, `**/*_lock.*`, `**/sched*` | `.go`: a `go` statement, `sync.`, `atomic.`, `chan`. `.py`: `threading`, `asyncio`, `multiprocessing`. C/C++: `std::thread`, `std::mutex`, `std::atomic`, `pthread_` |
| schema | `**/migrations/**`, `**/migrate/**`, `**/alembic/**`, `**/*.sql`, `**/schema*`, `**/*.proto` | none |
| deploy | `Dockerfile*`, `**/*.tf`, `**/k8s/**`, `**/helm/**`, `**/deploy/**`, `.github/workflows/**`, `.gitlab-ci.yml` | none |
| C/C++ memory | `**/alloc*`, `**/mem*`, `**/buffer*` | C/C++: `malloc`, `calloc`, `realloc`, `free(`, a `new` or `delete` expression, `memcpy`, `memmove`, `strcpy`, `sprintf`, `reinterpret_cast`. `.go`: `unsafe`, `import "C"` |
| check settings | `staticcheck.conf`, `.golangci.*`, `ruff.toml`, `.ruff.toml`, `pyrightconfig.json`, `mypy.ini`, `.mypy.ini`, `pytest.ini`, `.coveragerc`, `.clang-tidy`, `.clang-format`, `.semgrepignore`, `.gitleaks.toml`, `.gitleaksignore`, `.gremlins.yaml`, `mull.yml`, `.semgrep/**`, `.jverify/**` (except `.jverify/acceptance/**`) | added lines inside `[tool.ruff]`, `[tool.pyright]`, `[tool.mypy]`, `[tool.pytest]`, `[tool.coverage]` of `pyproject.toml`, or `[flake8]`, `[mypy]`, `[tool:pytest]`, `[pytest]`, `[coverage:*]` of `setup.cfg` / `tox.ini` |

`**/` also matches the repository root (`**/auth/**` matches `auth/x.py`).

## Rule 2, size: green only when small and narrow

Green when all of these hold, else go to rule 3:

- changed lines (added + removed, from `--numstat`) <= 10, not counting test files, lock files
  and generated files;
- changed files <= 3 and packages (directories holding changed code files) <= 1, counting
  test files but not lock or generated files;
- no file of kind config, data or build;
- no test file or test data added or changed.

## Rule 3, spread

"Wide" means more than 20 changed files or more than 3 packages. Wide raises the tier by one
step from rule 2's result: a small but wide change is yellow; a change that is not small and
is wide is red.

## Rule 4, default: yellow

## Reason

Keep the reason for the report, for example `red (auth: mathlib/auth/token.py)`,
`yellow (14 changed lines > 10; test file tests/test_x.py)`, `green (7 lines, 1 file)`.

## Run amounts per tier

| Tier | Sources (stage 7) |
|---|---|
| green | find role once; intent check when acceptance criteria exist |
| yellow | green, plus the built-in `code-review` (level and target from `settings.yaml` `code_review`) |
| red | yellow, plus the Codex cross review (`codex review`, read-only) and the built-in `security-review` |

Every source can be switched off in `settings.yaml` `sources`; the `candidates-file` source
runs in every tier when it is switched on. Verification is always done by the configured
reviewer (vendor A). The level and target of `code-review` live only in `settings.yaml`.
