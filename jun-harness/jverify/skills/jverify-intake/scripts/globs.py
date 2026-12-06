"""Path patterns shared by the jverify skills (each skill keeps an identical copy).

`**` crosses folders, `*` and `?` do not; a pattern without a slash matches in any folder."""
import functools
import re


@functools.lru_cache(maxsize=None)
def glob_rx(pattern):
    if "/" not in pattern:
        pattern = "**/" + pattern
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:[^/]+/)*")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] in "*?":
            out.append("[^/]*" if pattern[i] == "*" else "[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def matches(path, patterns):
    return any(glob_rx(p).match(path) for p in patterns)
