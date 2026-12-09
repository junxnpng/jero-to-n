# upstream/: this repository's outbox towards A

A (the company repository) reads this folder with git and takes what is offered here. Nothing
goes through the vault folder C in this direction. How A applies an offer is A's work; this
file fixes only the folder shape and the form of the change note.

## Layout

```
upstream/README.md              this file
upstream/BASES                  the last agreed tree of each feature (see "Base")
upstream/<kind>/<name>/         a copy of an offered feature (kind: harness or skill)
upstream/<kind>/<name>.md       its change note
```

`scripts/offer.sh <kind>/<name>` writes the copy and the note; `scripts/offer.sh --clear
<kind>/<name>` removes both once A has taken the feature; `scripts/offer.sh --check` fails
while a note still says `TODO` or a copy no longer equals its source.

## Change note

The same form is used for each feature section of `C/CHANGES.md` (A to B).

```
# <kind>/<name>
from: B | A
date: YYYY-MM-DD
source: <short commit of the source repository>[-dirty]
base: <tree hash> | none
tree: <tree hash of the copy>
## Change
<what changed and why>
## Check
<how to see it works>
```

## Tree hash

`python3 tools/treehash.py tree <folder>`: sha256 over the lines
`<sha256 of file>  <path in the feature>` (one per file, newline-terminated, the lines sorted
bytewise). Only files count: `.DS_Store`, `__pycache__/`, `*.pyc` and, in this repository,
what git ignores are skipped. The exec bit is not hashed.

## Base

`base` is the tree of a feature that both repositories last agreed on: the tree B last
received from A, or the tree A last took from B. `upstream/BASES` keeps it per feature, one
line each:

```
<kind>/<name>  <tree hash | deleted | seen-delete:<base>>  <YYYY-MM-DD>
```

- `scripts/receive.sh --apply` writes it when it takes C's version, finds C's version equal to
  B's, or is told `--take` or `--keep`; `deleted` after it applied a delete from C;
  `seen-delete:<base>` after `--keep` of a delete it was asked to apply.
- `scripts/offer.sh --clear` sets it to the offered tree, but only when the line still holds
  the note's `base` (nothing was received from A since the offer); otherwise the line stays.
- `receive.sh` does not count an uncommitted `BASES` as a change in the way.

Known gap: when B deletes a feature, nothing tells A. There is no delete note in `upstream/`.
