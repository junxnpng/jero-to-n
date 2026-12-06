# Restructure pull request 3: implementation notes

Date: 2026-12-06 · Branch `restructure-p3` on `restructure-p2` (pull request #22, not merged
yet) · Plan: `plan.md` section "Pull request 3", with the user's decisions below, which
override it · macOS only (Darwin, bash 3.2.57, Python 3.9.6, shellcheck 0.11.0, no
pyflakes). Nothing real was changed: the real `~/.claude`, `~/.config` and the main checkout
were only read. Scratch output in `/private/tmp/claude-501/s/949965431059/scratchpad/p3work/`
(may be cleared by a reboot; the switch text is copied at the end of this file).

**This branch is merged only after the real switch (section "Switch" below) has passed.**

## User decisions that change the plan

- 3.1 (fresh review session), 3.12 (Ubuntu run): not done; the user reviews.
- 3.2: the hand changes in the live `dist/` are dropped, nothing moves into `harness/core`.
  Diffs in `p3work/dist-hand-changes.txt`. What is dropped: `settings.json`
  `"agentPushNotifEnabled": true` (the only difference; `model` is `opus` on both sides
  now). `statusline-command.sh` and `ccusage-cache.sh` in the live `dist/` are an older form
  of the source (no shellcheck line, `$HOME/.claude` in place of
  `${CLAUDE_CONFIG_DIR:-$HOME/.claude}`, no jflow `limits.json` writer); the switch brings
  the source back. Old and new sources are byte-identical; the merged core + jflow settings
  equal `jun-harness/claude/settings.json`.
- jverify stays in `jun-harness/jverify/`: 3.10 deletes everything else of the old layout.
  The real `~/.claude/skills/jverify-*` are real folders made by jverify's own install
  (`.jverify-install`, `SKILL.md`/`scripts` links into another checkout). `install.sh`
  plans no entry with those names, `plan_link_changes` only looks at planned paths and
  `unrecorded` only at links into its own `dist`, so they are left alone (rehearsed).
- jreview moved in pull request 2 to `skill/jreview*` and `harness/jreview`: the plan's
  `~/.claude/jreview` and single `skills/jreview` are void. The switch makes the five
  `skills/jreview*` links. Four of them exist today as hand links into the main checkout's
  `jun-harness/jreview/skills/...` (dangling once #22 is pulled); install stops on them as
  "in the way", so the switch moves them into `$B/skills-hand` first and the undo puts them
  back.

## Done

| Step | Result |
|---|---|
| 3.3 list | `p3work/features.list` = the example list (core, jflow, jreview, ten skills, five jreview skills; core first). It covers every entry the real `~/.claude` has through the old `dist/` plus jreview. `scripts/install.sh --dry-run --list p3work/features.list --dist p3work/d --apply` → exit 0 |
| 3.4 real dry run | **not run**: it must run from the main checkout after #22 is merged (section B of the switch text). Expected from the rehearsal: 27 `link adopt`, 1 `link add` (`skills/jreview-sources`), 5 stops (the old `dist/`, the four jreview hand links), rc=1 |
| 3.5 rehearsal | `p3work/rehearsal.txt`; results below |
| 3.7/3.8 text | `p3work/switch-commands.md`, copied below |
| 3.10 | `git rm -r` of the plan's list minus `jun-harness/jverify`; `scripts/test.sh` drops the three removed tests; `.gitignore` comment. `tools/distctl.py`, `tools/srcfiles.py` stay (used by `installer.py`, `features.py`, `tests/lib.sh`) |
| 3.11 | README rewritten; the plan's grep check: no missing word; `setup.sh`/`jun-harness`/`mac-harness` only in "Moving from an old install" and in the jverify note (user decision) |

Top level after 3.10: `README.md harness jun-harness reports scripts skill tests tools upstream`
(`jun-harness` holds only `jverify`; `dist`, `research` are not in the work tree here).

`bash scripts/test.sh` → exit 0: `11 passed, 0 failed, 1 skipped, 1 known failure(s)`
(skipped: pyflakes; known: `test_frontmatter[making-slides]`). `tools/secretscan.py` over the
changed files → exit 0.

## Rehearsal (3.5)

Temp home `H`, `R` = `git archive restructure-p2`, `HOME=$H`, old install with
`setup.sh --apply --claude $H/.claude`, then the real extras mirrored (four dangling jreview
hand links, two jverify folders laid out as jverify installs them, `skills/synced`,
`.trash`, runtime files). Then the commands of the switch text up to the stop point and the
undo.

| Stop point | Switch lines | Undo | `link.sh --check` after undo | `$H/.claude` before vs after |
|---|---|---|---|---|
| after line 4 | ok | ok | rc=0 | identical |
| after line 5 | ok | ok | rc=0 | identical |
| after line 6 | ok | ok | rc=0 | identical |
| after line 8 | ok, `rc=0` | ok | rc=0 | identical |
| full (1-8, 3.9 checks, undo) | ok, `rc=0` | ok | rc=0 | identical |

- Line 8: `check: ok (18 feature(s) ...)`; `comm -13 $B/skills ~/.claude/skills` →
  `jreview-sources`. jverify folders and runtime entries untouched.
- 3.9 without Claude Code: the five jreview `SKILL.md` resolve; `CLAUDE.md` holds the Korean
  rule; core and jflow hook tests against `~/.claude/hooks` pass; `cfg.py --check python`
  passes (with the real HOME, read only); `check_findings.py` on the jreview fixture → `ok`;
  installed `settings.json` == merged fragments.
- Found and fixed in the text: plan line 3's `install.sh --check --dist dist.next` also
  checks `~/.claude` and exits 1 before the links exist; it needs `--no-link`.
- Not rehearsed: `script -q` (needs a terminal), `pgrep` (this rehearsal ran inside Claude
  Code), the `claude -p` and `/jreview` checks.

## Departures from the plan

- Line 3 of the switch: `--check --no-link`. Line 5 also moves the `skills/jreview*` hand
  links into `$B/skills-hand`. The undo removes only `skills/jreview*` links whose target is
  exactly `<repo>/dist/.claude/skills/<name>` and puts the hand links back (the plan removed
  any link named `skills/jreview` and `~/.claude/jreview`).
- The undo criterion is `bash link.sh --check --claude ~/.claude` (user's choice), not
  `./setup.sh --check`: on the real machine the live old `dist/` holds the hand changes, so
  `setup.sh --check` would report them.
- 3.9's `skill/jreview/tests/make_scratch.sh` is `harness/jreview/tests/make_scratch.sh`;
  `check_findings.py` is in `skills/jreview-verify/bin/`.
- Step A of the switch merges `origin/main` into the local `main` first. Local `main` has 4
  commits that are not ancestors of `origin/main`, but `git merge-tree` of the two gives
  exactly `origin/main`'s tree (checked against `2d28e30`), so the merge adds no content.
  `origin/main` has moved on to `f04197e` (jverify commits) since.

## Waits for the user

1. Merge #22; then section A (update the main checkout) and B (list, dry run on the real
   targets, `$T/dryrun.txt`).
2. Approve `$T/dryrun.txt` (the shape above) and `p3work/rehearsal.txt`; copy the list to
   `~/.config/jero-to-n/features.list`.
3. Run C (switch) from a plain terminal; on any failure D (undo).
4. Run E (checks) in a new session; record results and `$B/switch.log` in this pull request.
5. Merge this pull request; `scripts/install.sh --check --link ~/.claude` → 0; remove by hand
   what F lists.

## Notes

- `git fetch --dry-run` was run once in the main checkout to see whether `origin/main` moved;
  it changes no ref but may have stored fetched objects in the shared `.git`.
- A `rm -r` of a scratch rehearsal folder was refused by the permission system; the folder
  was renamed instead (`p3work/reh-full-2`, an earlier run of the full rehearsal).
- The real machine has no `~/.config/jflow/config.json`, so jflow is off before and after.

## Switch text (copy of `p3work/switch-commands.md`)

## Switch of the real `~/.claude` to `scripts/install.sh` (restructure PR 3, steps 3.4-3.9)

Repository: `~/Documents/jero-to-n` (written `<repo>` below only in prose; the
commands use the full path). Rehearsed in temp homes: `rehearsal.txt` next to this file.

Run nothing here before pull request #22 (`restructure-p2`) is merged on GitHub. Pull
request 3 (`restructure-p3`) is merged only after step E passes.

What changes on this Mac: `<repo>/dist` (old build, self-contained copies) is replaced by an
install-made `dist` (links into `harness/` and `skill/`); in `~/.claude` the 27 links into
`<repo>/dist/.claude/...` keep their exact target text and are adopted; the four hand links
`~/.claude/skills/jreview{,-find,-intent,-verify}` are moved into the backup folder and
replaced by install-made links; `~/.claude/skills/jreview-sources` is new. Not touched: the
`jverify-*` folders in `~/.claude/skills` (real folders made by jverify's own install; install
plans no entry with those names and only reports links that point into its own `dist`),
`skills/synced`, `skills/.trash`, and all runtime state.

Dropped by the switch (user decision, details in `dist-hand-changes.txt`):
`"agentPushNotifEnabled": true` from `settings.json`, and the older live copies of
`statusline-command.sh` and `ccusage-cache.sh` (the source versions return).

### A. Update the main checkout (after #22 is merged)

```
cd ~/Documents/jero-to-n
git status --short                 # expect only: ?? docs/  ?? verification/
git switch main
git fetch origin
git merge origin/main              # local main's 4 commits are already in origin's content: a merge commit, no conflict
git diff --stat origin/main        # expect no output (same tree as origin/main)
ls scripts/install.sh skill/jreview-sources harness/jreview setup.sh link.sh   # all present
bash link.sh --check --claude ~/.claude; echo "rc=$?"                          # expect rc=0 (27 links)
```

After this the four hand links `~/.claude/skills/jreview*` point into
`jun-harness/jreview/skills/...`, which #22 removed: `/jreview` does not work until the switch.
Everything else still runs from the old `dist`.

### B. List and dry run on the real targets (3.3, 3.4; changes nothing)

```
T=~/claude-switch-prep; mkdir -p "$T"
cat > "$T/features.list" <<'EOF'
# Features for this Mac. jverify-* skills are installed by jverify's own install.
harness/core
harness/jflow
harness/jreview
skill/making-slides
skill/outlining-talks
skill/drawing-diagrams
skill/building-decks
skill/reviewing-slides
skill/unslop
skill/tdd
skill/correct
skill/technical-writing
skill/spec-interview
skill/jreview
skill/jreview-find
skill/jreview-intent
skill/jreview-sources
skill/jreview-verify
EOF
cd ~/Documents/jero-to-n
scripts/install.sh --dry-run --list "$T/features.list" --dist "$T/d" --apply; echo "rc=$?"     # rc=0
scripts/install.sh --dry-run --apply --link ~/.claude --list "$T/features.list" > "$T/dryrun.txt" 2>&1; echo "rc=$?"
grep -c '^link adopt' "$T/dryrun.txt"   # 27
grep -c '^link add' "$T/dryrun.txt"     # 1   (skills/jreview-sources)
grep -c '^stop:' "$T/dryrun.txt"        # 5
grep '^stop:' "$T/dryrun.txt"
```

Expected `rc=1` with exactly these five stops (the rehearsal shows the same shape):
`.../dist is not made by scripts/install.sh (no FEATURES marker)` (the swap in C handles it)
and `in the way: ~/.claude/skills/jreview{,-find,-intent,-verify} -> ... (not made by this
script)` (line 5 in C moves them). No `link gone`, `stale`, `update`, no other `in the way`.
Anything else: stop and ask.

**Approval:** the user reads `$T/dryrun.txt` and `rehearsal.txt`, then (3.6):

```
mkdir -p ~/.config/jero-to-n && cp "$T/features.list" ~/.config/jero-to-n/features.list
```

### C. Switch (3.7) — plain terminal, no Claude Code running

```
1  cd ~/Documents/jero-to-n; export S=$(date +%Y%m%d-%H%M%S); export B=~/claude-switch-backup-$S; mkdir "$B"
2  script -q "$B/switch.log"        # a child shell (keeps S, B, cwd) recording until "exit"
3  scripts/install.sh --apply --dist "$PWD/dist.next" && scripts/install.sh --check --no-link --dist "$PWD/dist.next"
4  pgrep -lf claude                  # must list no Claude Code process; else stop and close them
5  ls -la ~/.claude ~/.claude/skills ~/.claude/agents > "$B/links-before.txt"; cp -RP ~/.claude/skills ~/.claude/agents "$B/"; mkdir "$B/skills-hand"; for n in jreview jreview-find jreview-intent jreview-sources jreview-verify; do if [ -L ~/.claude/skills/$n ]; then mv ~/.claude/skills/$n "$B/skills-hand/"; fi; done; ls -la "$B/skills-hand"
6  mv dist "$B/dist-old" && mv dist.next dist
7  scripts/install.sh --dry-run --link ~/.claude     # 27 adopt + 5 add (skills/jreview*), no stop
8  scripts/install.sh --link ~/.claude && scripts/install.sh --check --link ~/.claude; echo "rc=$?"
9  exit
```

Check: `rc=0`; `comm -13 <(ls "$B/skills") <(ls ~/.claude/skills)` → `jreview-sources`.

Notes: line 3 needs `--no-link` (without it `--check` also checks `~/.claude`, whose links are
not made yet, and exits 1; seen in the rehearsal). Line 5 moves only symlinks named
`skills/jreview*` (the four hand links); `cp -RP` keeps a copy of all of `skills/` and
`agents/` as they were (links copied as links). `dist.next` is a sibling, so its relative
links stay right after the rename. The `~/.claude` links break only between the two `mv` of
line 6; hooks run from `~/.claude/hooks`, hence line 4. **If any line fails, stop and run D
at once.**

### D. Undo (3.8) — from any point of C

```
cd ~/Documents/jero-to-n
if [ -d "$B/dist-old" ]; then
  if [ -e dist ] || [ -L dist ]; then mv dist "$B/dist-new"; fi
  mv "$B/dist-old" dist
fi
if [ -d dist.next ]; then mv dist.next "$B/dist-next-unused"; fi
D="$(env pwd -P)/dist/.claude/skills"
for n in jreview jreview-find jreview-intent jreview-sources jreview-verify; do
  l=~/.claude/skills/$n
  if [ -L "$l" ] && [ "$(readlink "$l")" = "$D/$n" ]; then rm "$l"; fi
  if [ -L "$B/skills-hand/$n" ] && [ ! -e "$l" ] && [ ! -L "$l" ]; then mv "$B/skills-hand/$n" "$l"; fi
done
mv ~/.config/jero-to-n/features.list "$B/"
bash link.sh --check --claude ~/.claude; echo "rc=$?"    # expect rc=0
```

The undo removes only the `skills/jreview*` links that install made (exact target
`<repo>/dist/.claude/skills/<name>`) and puts the four hand links back from
`$B/skills-hand`, exactly as they were before line 5 (after A they dangle into
`jun-harness/jreview/skills/...`, so `/jreview` stays broken after an undo; to use it while
undone, relink each by hand to `~/Documents/jero-to-n/skill/<name>`).
`jreview-sources` did not exist before, so nothing is put back for it. The old `dist` is
self-contained and the 27 old links point at the same `<repo>/dist/.claude/...` paths, so
nothing else is needed. Rehearsed from after line 4, 5, 6 and 8: `link.sh --check` rc=0 and
`~/.claude` identical to before each time.

`./setup.sh --check` is not the undo criterion on this Mac: it rebuilds from the current
source and the live old `dist` holds the hand changes above, so it reports them. `link.sh
--check` checks the links only. After PR 3 is merged, `link.sh` is gone; get it back with
`git checkout <merge commit of #22> -- setup.sh link.sh tools/merge.py tools/layers.py tools/localdirs.py`.

### E. Checks after the switch (3.9), in a new Claude Code session

```
cd ~/Documents/jero-to-n
B=$(ls -d ~/claude-switch-backup-* | tail -1); T=~/claude-switch-prep    # a new shell has neither
claude -p "Quote the first bullet of your global instructions"            # contains: Reply to the user in Korean
for s in $(ls "$B/skills" | grep -v '^synced$'); do test -f ~/.claude/skills/$s/SKILL.md || echo "$s"; done   # no output
claude -p "List the names of your user skills, one per line"              # the earlier ones plus jreview-sources
HOOKS=~/.claude/hooks bash harness/core/tests/run.sh; echo "rc=$?"         # 0
HOOKS=~/.claude/hooks bash harness/jflow/tests/run.sh; echo "rc=$?"        # 0
bash harness/jreview/tests/make_scratch.sh "$T/scratch"                    # then in $T/scratch/repo on branch bug: /jreview --settings $T/scratch/settings.yaml
python3 ~/.claude/skills/jreview-verify/bin/check_findings.py <run folder>/findings.json   # ok
python3 ~/.claude/skills/making-slides/scripts/cfg.py --check python; echo "rc=$?"         # 0
```

(`skill/jreview/tests/make_scratch.sh` of the plan is `harness/jreview/tests/make_scratch.sh`
after PR 2; check its usage line before running. `check_findings.py` lives in
`jreview-verify`, not `jreview`.) Record the commands, results and `$B/switch.log` in PR 3.

### F. After E passes

1. Merge PR 3 (`restructure-p3`) on GitHub; in the main checkout `git merge origin/main`.
2. `scripts/install.sh --check --link ~/.claude; echo "rc=$?"` → 0 (PR 3 deletes nothing
   that `dist` links to; `jun-harness/jverify` stays).
3. Shown to the user, removed by the user if wanted: `dist.replaced-20261130-084240/`,
   `nonexistent/`, `jun-mods/` (empty), `jun-skills/` (only an ignored `__pycache__` left),
   `$B/dist-new`, `$B/dist-old` once no undo is needed, `~/claude-switch-prep`.
