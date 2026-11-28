"""The source layers of this repo: the personal base and at most one overlay (a module).

The base is BASE: its folders are BASE-harness/ and BASE-skills/. An overlay is any other
name <name> that has a real folder <name>-harness/ or <name>-skills/ at the top of the repo
(lowercase letters and digits). A link is never an overlay folder: alone it finds no
overlay, and beside a real partner it is not read either. So the build never names an
overlay: it finds it here, and builds the base alone when there is none. Two or more
overlays stop the build (the merge rules are for two layers).
The overlay's AGENTS file is AGENTS.<name>.md; its own skill entries live in
<name>-skills/skills.list, read after the top-level skills.list.
"""
import os
import re
from pathlib import Path

BASE = "jun"
KINDS = ("harness", "skills")
LAYER_DIR_RE = re.compile(r"^([a-z0-9]+)-(harness|skills)$")
SKILLS_LIST = "skills.list"


class LayerError(Exception):
    pass


def _real_dir(p):
    return p.is_dir() and not p.is_symlink()


def overlays(repo):
    """Sorted overlay names found at the top of repo (real folders only)."""
    names = set()
    for p in Path(repo).iterdir():
        m = LAYER_DIR_RE.match(p.name)
        if m and m.group(1) != BASE and _real_dir(p):
            names.add(m.group(1))
    if len(names) > 1:
        raise LayerError(f"more than one overlay ({', '.join(sorted(names))}); at most one is supported")
    return sorted(names)


def sides(repo):
    """[BASE] plus the overlay, in merge order."""
    return [BASE, *overlays(repo)]


def folders(repo):
    """{side: {kind: repo-relative folder or None}}: the folders the build reads.

    The base's folders are taken by name, as they always were; an overlay's only when they
    are real folders, so a linked partner of a real overlay folder is None (not read)."""
    repo = Path(repo)
    out = {BASE: {k: f"{BASE}-{k}" for k in KINDS}}
    for s in overlays(repo):
        out[s] = {k: (f"{s}-{k}" if _real_dir(repo / f"{s}-{k}") else None) for k in KINDS}
    return out


def agents_file(side):
    return "AGENTS.md" if side == BASE else f"AGENTS.{side}.md"


def skills_lists(repo):
    """Repo-relative skills.list files, in reading order: the top one, then the overlay's
    (when its skills folder is read and the list is there, whatever kind of entry it is)."""
    repo = Path(repo)
    out = [SKILLS_LIST]
    for s, kinds in folders(repo).items():
        if s != BASE and kinds["skills"] and os.path.lexists(repo / kinds["skills"] / SKILLS_LIST):
            out.append(f"{kinds['skills']}/{SKILLS_LIST}")
    return out
