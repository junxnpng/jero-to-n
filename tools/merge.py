#!/usr/bin/env python3
"""Merge the base (jun-*) and an overlay into dist/.claude, dist/.codex and dist/.agents/skills.

Usage: merge.py [--repo DIR] [--out DIR]

Source layout (per side: jun = personal base; <ov> = the overlay, found by tools/layers.py
as the one other <ov>-harness/ or <ov>-skills/ folder at the top; there may be none):
  jun-harness/AGENTS.md | <ov>-harness/AGENTS.<ov>.md shared instructions
  <side>-harness/claude/settings.json                 Claude settings (deep merge)
  <side>-harness/claude/<anything else>               copied into dist/.claude by path
  <side>-harness/codex/config.toml                    Codex config (concatenated)
  <side>-harness/codex/<anything else>                copied into dist/.codex by path
  <side>-harness/docs/<anything>                      copied into dist/.claude/docs and dist/.codex/docs
  <side>-skills/<skill>/                              skills, placed by skills.list, then by
                                                      <ov>-skills/skills.list if it exists
  jun-harness/<name>/ for a name in harness-local.list  this repo's own folder: not read
Any other top-level item in a harness folder (.gitkeep aside), a symlink in a harness
folder, or a harness file whose target is a generated path (.claude/AGENTS.md,
.claude/CLAUDE.md, .claude/settings.json, .claude/skills/, .claude/docs/, .codex/AGENTS.md,
.codex/config.toml, .codex/docs/, .agents/, MANIFEST) stops the build.
Only files git would commit are read (tools/srcfiles.py): ignored files never reach dist.

A file is generated only when it has a source: an empty harness and an empty skills.list
give a dist/ that holds MANIFEST only.

Merge rules:
  AGENTS.md      jun text, then overlay text, in dist/.claude/AGENTS.md;
                 dist/.claude/CLAUDE.md imports it, dist/.codex/AGENTS.md links to it.
  settings.json  deep merge, the overlay wins on scalars, arrays are unioned (order kept);
                 the same key holding different types on the two sides stops the build.
  config.toml    the overlay may only add top-level tables jun does not have; the concatenation must parse.
  other files    merged by relative path; the same path on both sides, or a file on one side
                 where the other has a folder, stops the build.
  skills         skills.list lines "<skill> <targets>", targets = claude,codex; a skill
                 name present in both jun-skills and the overlay's skills folder, or listed
                 twice (in one list or across both lists), stops the build.
                 A nested entry "<parent>/<path>/<sub>" (a sub-skill folder inside a listed
                 skill) becomes <targets dir>/<sub>, a relative link into the parent's copy:
                 the tools only read SKILL.md one level deep, and the link keeps paths
                 relative to the parent (../../scripts) working. The parent must be listed
                 with every target of the sub-skill.

Output: the tree is built in a temporary sibling folder and only replaces --out when the
whole build succeeded (atomic exchange, see distctl.py). An existing --out is replaced only
when it is empty or an untouched generated folder (its MANIFEST verifies); anything else is
refused, so a wrong --out never deletes unrelated files and hand edits in dist/ are never
lost silently. Every file is listed with its hash and source(s) in MANIFEST.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import distctl
import layers
import localdirs
import srcfiles

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        tomllib = None  # needed for codex/config.toml only: see concat_toml

HEADER = distctl.HEADER
SKILL_TARGETS = {"claude": ".claude/skills", "codex": ".agents/skills"}
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HARNESS_DIRS = ("claude", "codex", "docs")
HARNESS_IGNORED = {".gitkeep"}
GENERATED_FILES = {".claude/AGENTS.md", ".claude/CLAUDE.md", ".claude/settings.json",
                   ".codex/AGENTS.md", ".codex/config.toml", "MANIFEST"}
GENERATED_DIRS = (".claude/skills", ".claude/docs", ".codex/docs", ".agents")
MERGED_INPUTS = {"claude/settings.json", "codex/config.toml"}


class MergeError(Exception):
    pass


def deep_merge(base, overlay, path="", names=("the base", "the overlay")):
    """Return base merged with overlay: dicts recurse, lists union, overlay wins on scalars."""
    if isinstance(base, dict) and isinstance(overlay, dict):
        out = dict(base)
        for k, v in overlay.items():
            out[k] = deep_merge(base[k], v, f"{path}.{k}" if path else k, names) if k in base else v
        return out
    if isinstance(base, list) and isinstance(overlay, list):
        out, seen = [], set()
        for item in base + overlay:
            key = json.dumps(item, sort_keys=True)
            if key not in seen:
                seen.add(key)
                out.append(item)
        return out
    if isinstance(base, (dict, list)) or isinstance(overlay, (dict, list)):
        raise MergeError(f"settings.json: '{path}' is {type(base).__name__} in {names[0]} "
                         f"but {type(overlay).__name__} in {names[1]}")
    return overlay


def concat_agents(jun_text, ov_text, sources):
    parts = [f"<!-- {HEADER.format(src=' + '.join(sources))} -->"]
    parts += [t.strip("\n") for t in (jun_text, ov_text) if t and t.strip()]
    return "\n\n".join(parts) + "\n"


def concat_toml(jun_text, ov_text, sources, overlay="the overlay"):
    if tomllib is None:
        raise MergeError("config.toml: no TOML module; use Python 3.11 or later, or 'pip install tomli'")
    jun = tomllib.loads(jun_text or "")
    ov = tomllib.loads(ov_text or "")
    clash = sorted(set(jun) & set(ov))
    if clash:
        raise MergeError(f"config.toml: {overlay} redefines {clash}; the overlay may only add new tables")
    if ov and any(not isinstance(v, dict) for v in ov.values()) and jun:
        # Bare keys after jun's tables would land inside jun's last table.
        bare = sorted(k for k, v in ov.items() if not isinstance(v, dict))
        raise MergeError(f"config.toml: {overlay} has top-level keys {bare}; put them in a table")
    text = f"# {HEADER.format(src=' + '.join(sources))}\n"
    text += "\n".join(t.strip("\n") + "\n" for t in (jun_text, ov_text) if t and t.strip())
    merged = tomllib.loads(text)
    if set(merged) != set(jun) | set(ov):
        raise MergeError("config.toml: concatenation changed the table set")
    return text


def read_skills_list(path, label="skills.list", seen=None):
    """Entries of one list file. seen maps name -> (label, line) over the lists read so far."""
    entries = []
    seen = {} if seen is None else seen
    if not path.exists():
        return entries
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        cols = line.split()
        if len(cols) != 2:
            raise MergeError(f"{label}:{n}: expected '<skill> <targets>'")
        name = cols[0]
        if not all(SKILL_NAME_RE.match(part) for part in name.split("/")):
            raise MergeError(f"{label}:{n}: bad skill name {name!r} (lowercase, digits, '-'; "
                             "'/' only between the parts of a nested sub-skill path)")
        if name in seen:
            other, m = seen[name]
            where = f"line {m}" if other == label else f"{other}:{m}"
            raise MergeError(f"{label}:{n}: {name} already listed on {where}")
        seen[name] = (label, n)
        targets = cols[1].split(",")
        bad = [t for t in targets if t not in SKILL_TARGETS]
        if bad:
            raise MergeError(f"{label}:{n}: unknown target(s) {bad}")
        entries.append((name, targets))
    return entries


def is_generated_path(dest):
    return dest in GENERATED_FILES or any(dest == d or dest.startswith(d + "/") for d in GENERATED_DIRS)


class Builder:
    """Plan every dist entry first, check the whole plan, then write it to a fresh folder."""

    def __init__(self, repo, out):
        self.repo = Path(repo).resolve()
        self.out = Path(out)
        self.plan = {}  # dist path -> ("text", str) | ("copy", Path) | ("link", target)
        self.sources = {}  # dist path -> [source]
        self.harness = {}  # side -> list of side-relative paths
        try:
            # side -> {"harness"|"skills": folder or None}: exactly the folders that are read.
            self.folders = layers.folders(self.repo)
        except layers.LayerError as e:
            raise MergeError(str(e)) from e
        self.sides = list(self.folders)
        try:
            # Folders under jun-harness/ that are this repo's own: never built.
            self.local_dirs = set(localdirs.read(self.repo))
        except localdirs.LocalDirsError as e:
            raise MergeError(str(e)) from e

    # -- planning ---------------------------------------------------------------------------
    def overlay_label(self):
        return f"{self.sides[1]}-harness" if len(self.sides) > 1 else "the overlay"

    def side_texts(self, present, rel_of):
        """[base text, overlay text] of the file rel_of(side); "" for a side without it."""
        texts = [(self.repo / rel_of(s)).read_text(encoding="utf-8") if s in present else ""
                 for s in self.sides]
        return texts + [""] * (2 - len(texts))

    def add(self, dest, action, sources, generated=False):
        if not generated and is_generated_path(dest):
            raise MergeError(f"{sources[0]} would write the generated path {dest}; rename or move it")
        if dest in self.plan:
            raise MergeError(f"name clash: {dest} from both {self.sources[dest][0]} and {sources[0]}")
        self.plan[dest] = action
        self.sources[dest] = sources

    def list_harness(self):
        for side in self.sides:
            root = self.folders[side]["harness"]
            files = []
            if root is None:  # an overlay whose harness folder is a link: not read
                self.harness[side] = files
                continue
            for rel in srcfiles.list_files(self.repo, [root]):
                sub = rel[len(root) + 1:]
                p = self.repo / rel
                top = sub.split("/", 1)[0]
                if sub in HARNESS_IGNORED:
                    continue
                if root == localdirs.BASE and "/" in sub and top in self.local_dirs:
                    continue
                if sub == layers.agents_file(side) or ("/" in sub and top in HARNESS_DIRS):
                    if p.is_symlink():
                        raise MergeError(f"{rel}: symlinks are not supported in harness folders; "
                                         "copy the file instead")
                    files.append(sub)
                    continue
                allowed = [layers.agents_file(side)] + [d + "/" for d in HARNESS_DIRS]
                raise MergeError(f"{rel}: unknown item in {root}/ (allowed: {', '.join(allowed)})")
            self.harness[side] = files

    def plan_agents(self):
        present = [s for s in self.sides if layers.agents_file(s) in self.harness[s]]
        srcs = [f"{s}-harness/{layers.agents_file(s)}" for s in present]
        if not srcs:
            return  # nothing to generate: no AGENTS.md, CLAUDE.md or .codex link without a source
        texts = self.side_texts(present, lambda s: f"{s}-harness/{layers.agents_file(s)}")
        text = concat_agents(*texts, srcs)
        self.add(".claude/AGENTS.md", ("text", text), srcs, generated=True)
        self.add(".claude/CLAUDE.md",
                 ("text", f"<!-- {HEADER.format(src='jun-harness/AGENTS.md')} (generated) -->\n@AGENTS.md\n"),
                 ["(generated)"], generated=True)
        self.add(".codex/AGENTS.md", ("link", "../.claude/AGENTS.md"), ["-> ../.claude/AGENTS.md"],
                 generated=True)

    def plan_settings(self):
        present = [s for s in self.sides if "claude/settings.json" in self.harness[s]]
        if not present:
            return
        merged = {}
        names = (f"{self.sides[0]}-harness", self.overlay_label())
        for s in present:
            p = self.repo / f"{s}-harness/claude/settings.json"
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise MergeError(f"{p.relative_to(self.repo)}: {e}") from e
            merged = deep_merge(merged, data, names=names)
        self.add(".claude/settings.json", ("text", json.dumps(merged, indent=2, ensure_ascii=False) + "\n"),
                 [f"{s}-harness/claude/settings.json" for s in present], generated=True)

    def plan_codex_config(self):
        present = [s for s in self.sides if "codex/config.toml" in self.harness[s]]
        if not present:
            return
        texts = self.side_texts(present, lambda s: f"{s}-harness/codex/config.toml")
        names = [f"{s}-harness/codex/config.toml" for s in present]
        self.add(".codex/config.toml",
                 ("text", concat_toml(*texts, names, overlay=self.overlay_label())), names,
                 generated=True)

    def plan_harness_files(self):
        for side in self.sides:
            for sub in self.harness[side]:
                if sub == layers.agents_file(side) or sub in MERGED_INPUTS:
                    continue
                top, rest = sub.split("/", 1)
                src = self.repo / f"{side}-harness/{sub}"
                label = f"{side}-harness/{sub}"
                if top == "docs":
                    for base in (".claude/docs", ".codex/docs"):
                        self.add(f"{base}/{rest}", ("copy", src), [label], generated=True)
                else:
                    self.add(f".{top}/{rest}", ("copy", src), [label])

    def plan_skills(self):
        entries, seen = [], {}
        for i, rel in enumerate(layers.skills_lists(self.repo)):
            if i:  # the overlay's list is a source like any other (tools/srcfiles.py)
                p = self.repo / rel
                if rel not in srcfiles.list_files(self.repo, [rel]) or p.is_symlink() or not p.is_file():
                    raise MergeError(f"{rel}: ignored by git or not a plain source file; "
                                     "add it to git as a plain file or remove it")
            entries += read_skills_list(self.repo / rel, rel, seen)
        top = {name: targets for name, targets in entries if "/" not in name}
        folders = [k["skills"] for k in self.folders.values() if k["skills"]]
        for name, targets in entries:
            if "/" in name:
                continue
            sides = [s for s in folders if (self.repo / s / name).is_dir()]
            if len(sides) > 1:
                raise MergeError(f"name clash: skill {name} in both {' and '.join(sides)}")
            if not sides:
                raise MergeError(f"skills.list: skill {name} not found in {' or '.join(folders)}")
            root = f"{sides[0]}/{name}"
            files = srcfiles.list_files(self.repo, [root])
            if not files:
                raise MergeError(f"skills.list: skill {name} has no files")
            skill_dir = (self.repo / root).resolve()
            for rel in files:
                sub = rel[len(root) + 1:]
                src = self.repo / rel
                action = ("copy", src)
                if src.is_symlink():
                    target = os.readlink(src)
                    resolved = (src.parent / target).resolve()
                    if os.path.isabs(target) or not resolved.is_relative_to(skill_dir):
                        raise MergeError(f"{rel}: symlink points outside the skill ({target})")
                    action = ("link", target)
                for t in targets:
                    self.add(f"{SKILL_TARGETS[t]}/{name}/{sub}", action, [rel], generated=True)
        for path, targets in entries:
            if "/" in path:
                self.plan_sub_skill(path, targets, top)

    def plan_sub_skill(self, path, targets, top):
        parent, sub = path.split("/", 1)[0], path.rsplit("/", 1)[1]
        missing = [t for t in targets if t not in top.get(parent, [])]
        if missing:
            raise MergeError(f"skills.list: sub-skill {path} needs its parent {parent} listed "
                             f"with target(s) {missing}")
        for t in targets:
            if f"{SKILL_TARGETS[t]}/{path}/SKILL.md" not in self.plan:
                raise MergeError(f"skills.list: sub-skill {path} has no SKILL.md in {parent}")
            side = self.sources[f"{SKILL_TARGETS[t]}/{path}/SKILL.md"][0].split("/", 1)[0]
            self.add(f"{SKILL_TARGETS[t]}/{sub}", ("link", path), [f"{side}/{path}"], generated=True)

    def check_file_folder_clash(self):
        dirs = {}
        for dest in self.plan:
            parts = dest.split("/")
            for i in range(1, len(parts)):
                dirs.setdefault("/".join(parts[:i]), dest)
        for dest in self.plan:
            if dest in dirs:
                raise MergeError(f"file/folder clash: {dest} ({self.sources[dest][0]}) is a file, "
                                 f"but {dirs[dest]} ({self.sources[dirs[dest]][0]}) needs it as a folder")

    # -- writing ----------------------------------------------------------------------------
    def write_tree(self, root):
        for dest in sorted(self.plan):
            kind, val = self.plan[dest]
            p = root / dest
            p.parent.mkdir(parents=True, exist_ok=True)
            if kind == "text":
                p.write_text(val, encoding="utf-8")
            elif kind == "link":
                p.symlink_to(val)
            else:
                shutil.copy2(val, p, follow_symlinks=False)
        distctl.write_manifest(root, self.sources)

    def build(self):
        self.list_harness()
        self.plan_agents()
        self.plan_settings()
        self.plan_codex_config()
        self.plan_harness_files()
        self.plan_skills()
        self.check_file_folder_clash()
        try:
            distctl.check_replaceable(self.out)
        except distctl.DistError as e:
            raise MergeError(str(e)) from e
        self.out.absolute().parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=f".{self.out.name}.build.", dir=self.out.absolute().parent))
        try:
            self.write_tree(tmp)
            distctl.swap(tmp, self.out)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return dict(self.sources)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    repo_default = Path(__file__).resolve().parent.parent
    ap.add_argument("--repo", default=str(repo_default))
    ap.add_argument("--out", default=None, help="default: <repo>/dist")
    a = ap.parse_args(argv)
    out = Path(a.out) if a.out else Path(a.repo) / "dist"
    try:
        manifest = Builder(a.repo, out).build()
    except (MergeError, distctl.DistError, srcfiles.SourceError) as e:
        print(f"merge refused: {e}", file=sys.stderr)
        return 1
    print(f"merge: {len(manifest)} entries -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
