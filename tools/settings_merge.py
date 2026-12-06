#!/usr/bin/env python3
"""Deep merge of settings.json fragments (scripts/install.sh).

Fragments merge in features.list order: objects by key; arrays are concatenated with
duplicates (same JSON, sorted keys) dropped and order kept; the same key holding different
JSON types stops; a scalar set to different values by two fragments stops.
A per-machine settings file (install.sh --machine-settings FILE) is merged last, over the
fragments: there its scalars replace the fragments' values; a type clash still stops.
Copied from tools/merge.py deep_merge, with the scalar rule added.
"""
import copy
import json


class MergeError(Exception):
    pass


def _jtype(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    if isinstance(v, dict):
        return "object"
    raise MergeError(f"not a JSON value: {type(v).__name__}")


def merge(base, overlay, path, names, override=False):
    """Return base merged with overlay (inputs are not changed)."""
    tb, to = _jtype(base), _jtype(overlay)
    where = path or "(top level)"
    if tb != to:
        raise MergeError(f"settings.json: '{where}' is {tb} in {names[0]} but {to} in {names[1]}")
    if tb == "object":
        out = copy.deepcopy(base)
        for k, v in overlay.items():
            sub = f"{path}.{k}" if path else k
            out[k] = merge(base[k], v, sub, names, override) if k in base else copy.deepcopy(v)
        return out
    if tb == "array":
        out, seen = [], set()
        for item in base + overlay:
            key = json.dumps(item, sort_keys=True)
            if key not in seen:
                seen.add(key)
                out.append(copy.deepcopy(item))
        return out
    if base != overlay and not override:
        raise MergeError(f"settings.json: '{where}' is {json.dumps(base)} in {names[0]} "
                         f"but {json.dumps(overlay)} in {names[1]}; set it in one fragment only "
                         f"(a per-machine value goes into the --machine-settings file)")
    return copy.deepcopy(overlay)


def merge_fragments(fragments, machine=None):
    """fragments: [(feature name, object)] in list order; machine: (label, object) or None."""
    out, owner = None, None
    for name, obj in fragments:
        if _jtype(obj) != "object":
            raise MergeError(f"{name}/settings.json: not a JSON object")
        if out is None:
            out, owner = copy.deepcopy(obj), name
        else:
            out = merge(out, obj, "", (owner, name))
            owner = f"{owner} + {name}"
    if machine is not None:
        label, obj = machine
        if _jtype(obj) != "object":
            raise MergeError(f"{label}: not a JSON object")
        out = copy.deepcopy(obj) if out is None else merge(out, obj, "", (owner, label), override=True)
    return out
