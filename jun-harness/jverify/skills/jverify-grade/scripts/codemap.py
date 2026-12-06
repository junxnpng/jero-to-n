"""Where the functions of a source file are, and the checker tables of shared config files."""
import ast
import configparser
import fnmatch
import re
import tomllib

GO_FUNC = re.compile(r"^func\s+(?:\([^)]*\)\s*)?(\w+)")


class Unparsable(Exception):
    pass


def _go_end(lines, start):
    """The index of the last line of the function starting at lines[start]: the first later
    line that is exactly "}" outside a raw string or block comment (gofmt puts the closing
    brace of a top-level function there), or the start line for a one-line function."""
    in_raw = in_block = False
    for i in range(start, len(lines)):
        line = lines[i]
        if i > start and line == "}" and not in_raw and not in_block:
            return i
        k, depth = 0, 0
        while k < len(line):
            c, two = line[k], line[k:k + 2]
            if in_block:
                if two == "*/":
                    in_block, k = False, k + 1
            elif in_raw:
                in_raw = c != "`"
            elif two == "//":
                break
            elif two == "/*":
                in_block, k = True, k + 1
            elif c == "`":
                in_raw = True
            elif c in "\"'":
                k += 1
                while k < len(line) and line[k] != c:
                    k += 2 if line[k] == "\\" else 1
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            k += 1
        if i == start and line.rstrip().endswith("}") and depth == 0 and "{" in line:
            return i
    return len(lines) - 1


def functions(text, lang):
    """[(name, first line, last line)], lines from 1. Go: the top-level functions. Python:
    every function and method, from its first decorator to its last line.
    Raises Unparsable for Python that does not parse."""
    if text is None:
        return []
    if lang == "go":
        lines, out = text.splitlines(), []
        for i, line in enumerate(lines):
            m = GO_FUNC.match(line)
            if m:
                out.append((m.group(1), i + 1, _go_end(lines, i) + 1))
        return out
    if lang == "python":
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError) as e:
            raise Unparsable(str(e)) from e
        return [(n.name, min([n.lineno] + [d.lineno for d in n.decorator_list]), n.end_lineno)
                for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return []


def toml_tables(text, names):
    """{name: the tool.<name> subtree} of a pyproject.toml text. Raises Unparsable."""
    try:
        tool = tomllib.loads(text or "").get("tool", {})
    except tomllib.TOMLDecodeError as e:
        raise Unparsable(str(e)) from e
    return {n: tool.get(n) for n in names if isinstance(tool, dict) and n in tool}


def ini_sections(text, patterns):
    """{section: its items} of the sections of an ini text that match patterns.
    Raises Unparsable."""
    parser = configparser.RawConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(text or "")
    except configparser.Error as e:
        raise Unparsable(str(e)) from e
    return {s: dict(parser.items(s)) for s in parser.sections()
            if any(fnmatch.fnmatchcase(s, p) for p in patterns)}
