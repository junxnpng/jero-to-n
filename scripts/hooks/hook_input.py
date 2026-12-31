"""What the guard hooks need from a tool call, whichever coding tool made it.

The tools send one JSON object on stdin before a call: `cwd`, `tool_name` and `tool_input`. They name
their tools differently, so nothing here looks at `tool_name`:
  - a shell command is the text in `tool_input.command`;
  - a patch may come in the same field and starts with "*** Begin Patch": that is text, not a command.

calls() reads a shell command the way a shell would, as far as that is possible without running it:
quotes, comments, here-documents, `;` `&&` `||` `|` `&` and newlines, ( ) and { }, if/for/while, `!`,
$(...), `sh -c`, eval, wrappers such as env and nice, cd, and variables set in the same command. A
command inside $(...) is read with the folder and the variables of the place where it stands. The text in
((...)) and $((...)) is read as commands too, because dash can run it; what cannot be read there is passed
over, and the rest is still checked.
Not seen:
  - commands inside ${...}, and $(...) in a here-document;
  - the sixth and deeper levels of commands in one another;
  - text that reaches a shell in another way than a here-document: `echo ... | sh`, `bash <<< ...`, and
    `cat <<EOF | (cd x && sh)`;
  - the values that a `for` goes through, also when they are written out;
  - a command name written with a quote or a backslash inside, wrappers that are not in WRAPPERS,
    `env -S`, `env -C` and `coproc NAME`.
"""
import json
import os
import re
import shlex
import sys

PATCH = "*** Begin Patch"
UNREADABLE = (ValueError, RecursionError)  # what reading a call can raise
NOT_WRITTEN = {"old_string", "file_path", "notebook_path"}

# Characters that stand for something in a word (private use area of Unicode).
DOLLAR = "\ue000"   # a "$" that is only text
UNKNOWN = "\ue001"  # a value that cannot be known here

SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
KEYWORDS = {"if", "then", "else", "elif", "while", "until", "do", "{", "!", "fi", "done", "}", "esac", "coproc"}
# Programs that run another command, each with its options that take a value: the short ones as letters.
WRAPPERS = {
    "sudo": ("ughpCDRTUrta", {"--user", "--group", "--host", "--prompt", "--close-from", "--chdir", "--chroot",
                              "--command-timeout", "--other-user", "--role", "--type"}),
    "doas": ("uC", set()),
    "env": ("uCSP", {"--unset", "--chdir", "--split-string"}),
    "nice": ("n", {"--adjustment"}),
    "ionice": ("cnpPu", {"--class", "--classdata", "--pid"}),
    "timeout": ("sk", {"--signal", "--kill-after"}),
    "time": ("fo", {"--format", "--output"}),
    "exec": ("a", set()),
    "stdbuf": ("ioe", {"--input", "--output", "--error"}),
    "caffeinate": ("tw", set()),
    "nohup": ("", set()), "command": ("", set()), "builtin": ("", set()), "setsid": ("", set()),
    "noglob": ("", set()), "nocorrect": ("", set()),
}
SETTERS = {"export", "local", "declare", "typeset", "readonly"}
NAME = r"[A-Za-z_][A-Za-z0-9_]*"
ASSIGNMENT = re.compile(rf"({NAME})\+?=(.*)", re.S)


def load():
    """The JSON on stdin, or {} when it cannot be read."""
    try:
        data = json.load(sys.stdin)
    except UNREADABLE:
        return {}
    return data if isinstance(data, dict) else {}


def tool_input(data):
    value = data.get("tool_input")
    return value if isinstance(value, dict) else {}


def command(data):
    """The shell command of the call, or an empty text."""
    value = tool_input(data).get("command")
    if isinstance(value, list):
        words = [str(w) for w in value]
        # ["bash", "-lc", "the command"]
        if len(words) == 3 and words[1].startswith("-") and words[1].endswith("c"):
            value = words[2]
        else:
            value = " ".join(shlex.quote(w) for w in words)
    if not isinstance(value, str) or value.lstrip().startswith(PATCH):
        return ""
    return value


def folder(data):
    """The folder the call runs in."""
    base, inside = data.get("cwd"), tool_input(data).get("dir_path")
    base = base if isinstance(base, str) and base else os.getcwd()
    return os.path.join(base, inside if isinstance(inside, str) else "")


def new_text(data):
    """Everything the call would write or run, without what it removes."""
    parts = []

    def walk(value):
        if isinstance(value, str):
            if value.lstrip().startswith(PATCH):
                value = "\n".join(line for line in value.splitlines() if not line.startswith("-"))
            parts.append(value)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                if key not in NOT_WRITTEN:
                    walk(item)

    walk(tool_input(data))
    return "\n".join(parts)


class Inner:
    """The text of a command inside another one: in $(...), backticks, <(...) or a here-document.

    maybe: the text is arithmetic for bash and zsh, but dash runs ((...)) as commands.
    """

    def __init__(self, text="", maybe=False):
        self.text, self.maybe = text, maybe


class Reader:
    """Splits a shell command into simple commands. ValueError when a quote or bracket is not closed."""

    def __init__(self, text):
        self.text, self.i = text, 0
        self.out = []      # lists of words, "(" and ")" for a subshell, and Inner before its holder
        self.words, self.word = [], None
        self.skip = False  # the next word is the target of a redirection
        self.here = []     # (end mark, strip tabs, pipeline, Inner) of here-documents not read yet
        self.pipe = 0      # number of the pipeline
        self.to_shell = set()  # the pipelines with a shell in them

    def add(self, text):
        self.word = (self.word or "") + text

    def end_word(self):
        if self.word is not None:
            if not self.skip:
                self.words.append(self.word)
            self.skip = False
        self.word = None

    def end_command(self, mark=None):
        self.end_word()
        self.skip = False
        if self.words:
            if any(os.path.basename(w) in SHELLS or w == "ssh" for w in self.words):
                self.to_shell.add(self.pipe)
            self.out.append(self.words)
        self.words = []
        if mark:
            self.out.append(mark)

    def nested(self):
        """The commands up to the closing bracket of $( or <(, whose first character is next."""
        inner = Reader(self.text)
        start = inner.i = self.i
        inner.read(nested=True)
        self.i = inner.i
        self.out.append(Inner(self.text[start:self.i - 1]))

    def ansi_quoted(self):
        """At $'...', in which a backslash escapes."""
        start = self.i = self.i + 2
        while self.text[self.i:self.i + 1] != "'":
            if self.i >= len(self.text):
                raise ValueError("quote")
            self.i += 2 if self.text[self.i] == "\\" else 1
        body = self.text[start:self.i]
        self.i += 1
        try:
            return body.encode("latin-1", "backslashreplace").decode("unicode_escape")
        except ValueError:
            return body

    def until(self, end, quoted=False):
        """The text up to an end character that is neither quoted nor inside inner brackets."""
        start, depth, opening = self.i, 0, {")": "(", "}": "{"}[end]
        while self.i < len(self.text):
            c = self.text[self.i]
            if c == "\\":
                self.i += 1
            elif self.text.startswith("$'", self.i) and not quoted:
                self.ansi_quoted()
                continue
            elif c == "'" and not quoted:
                self.i = self.text.index("'", self.i + 1)
            elif c == '"':
                self.i += 1
                while self.text[self.i:self.i + 1] != '"':
                    if self.i >= len(self.text):
                        raise ValueError("quote")
                    self.i += 2 if self.text[self.i] == "\\" else 1
            elif c == opening:
                depth += 1
            elif c == end:
                if depth == 0:
                    self.i += 1
                    return self.text[start:self.i - 1]
                depth -= 1
            self.i += 1
        raise ValueError("bracket")

    def arithmetic(self):
        """At "((": go past it when it is arithmetic, and say so. Two subshells do not end in "))"."""
        start = self.i
        self.i += 2
        try:
            self.until(")")
        except ValueError:
            self.i = start
            return False
        if self.text[self.i:self.i + 1] != ")":
            self.i = start
            return False
        self.out.append(Inner(self.text[start + 2:self.i - 1], maybe=True))
        self.i += 1
        return True

    def expansion(self, quoted=False):
        """At a "$" or a backtick."""
        text, i = self.text, self.i
        if text[i] == "`":
            end = i + 1
            while text[end:end + 1] != "`":
                if end >= len(text):
                    raise ValueError("backtick")
                end += 2 if text[end] == "\\" else 1
            self.out.append(Inner(text[i + 1:end]))
            self.i = end + 1
            self.add(UNKNOWN)
        elif text.startswith("$(", i):
            self.i += 1
            if not (text.startswith("$((", i) and self.arithmetic()):
                self.i += 1
                self.nested()
            self.add(UNKNOWN)
        elif text.startswith("${", i):
            self.i += 2
            self.add("${" + self.until("}", quoted) + "}")
        else:
            self.add("$")
            self.i += 1

    def double_quoted(self):
        self.add("")
        self.i += 1
        while True:
            c = self.text[self.i:self.i + 1]
            if not c:
                raise ValueError("quote")
            if c == '"':
                self.i += 1
                return
            if c == "\\" and self.text[self.i + 1:self.i + 2] in ("$", "`", '"', "\\", "\n"):
                self.add(self.text[self.i + 1].replace("$", DOLLAR).replace("\n", ""))
                self.i += 2
            elif c in "$`":
                self.expansion(quoted=True)
            else:
                self.add(c)
                self.i += 1

    def single_quoted(self):
        end = self.text.index("'", self.i + 1)
        self.add(self.text[self.i + 1:end].replace("$", DOLLAR))
        self.i = end + 1

    def redirection(self):
        text = self.text
        if self.word is not None and self.word.isdigit():
            self.word = None
        self.end_word()
        if text.startswith("<<", self.i) and not text.startswith("<<<", self.i):
            m = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([^\s;&|<>()]+))").match(text, self.i)
            if not m:
                raise ValueError("here-document")
            inner = Inner()
            self.out.append(inner)
            self.here.append((m.group(2) or m.group(3) or m.group(4) or "", bool(m.group(1)), self.pipe, inner))
            self.i = m.end()
            return
        if text[self.i:self.i + 2] in ("<(", ">("):
            self.i += 2
            self.nested()
            self.add(UNKNOWN)
            return
        while text[self.i:self.i + 1] in tuple("<>&|"):
            self.i += 1
        self.skip = True

    def here_documents(self):
        """After a newline: take the bodies out."""
        for mark, strip, pipe, inner in self.here:
            body = []
            while True:
                if self.i >= len(self.text):
                    break
                end = self.text.find("\n", self.i)
                end = len(self.text) if end < 0 else end
                line = self.text[self.i:end]
                self.i = end + 1
                if (line.lstrip("\t") if strip else line) == mark:
                    break
                body.append(line)
            if pipe in self.to_shell:
                inner.text = "\n".join(body)
        self.here = []

    def read(self, nested=False):
        """Read to the end of the text, or, when nested, past the bracket that closes it."""
        text, depth = self.text, 0
        while self.i < len(text):
            c = text[self.i]
            if c == "\\":
                following = text[self.i + 1:self.i + 2]
                if following != "\n":
                    self.add(following.replace("$", DOLLAR))
                self.i += 2
            elif c == "'":
                self.single_quoted()
            elif c == '"':
                self.double_quoted()
            elif text.startswith("$'", self.i):
                self.add(self.ansi_quoted().replace("$", DOLLAR))
            elif text.startswith('$"', self.i):
                self.i += 1
            elif c in "$`":
                self.expansion()
            elif c == "#" and self.word is None:
                end = text.find("\n", self.i)
                self.i = len(text) if end < 0 else end
            elif c in " \t\r":
                self.end_word()
                self.i += 1
            elif c in "<>" or text.startswith("&>", self.i):
                self.redirection()
            elif text.startswith("((", self.i) and self.word is None and self.arithmetic():
                pass
            elif c in "()":
                self.end_command(c)
                self.i += 1
                depth += 1 if c == "(" else -1
                if nested and depth < 0:
                    return self
            elif c in ";&|\n":
                self.end_command()
                pipe = c == "|" and text[self.i + 1:self.i + 2] != "|"
                self.i += 2 if text[self.i:self.i + 2] in ("||", "&&", "|&") else 1
                self.pipe += 0 if pipe else 1
                if c == "\n":
                    self.here_documents()
            else:
                self.add(c)
                self.i += 1
        self.end_command()
        if nested:
            raise ValueError("bracket")
        return self


def tilde(word, home):
    return re.sub(rf"^~({NAME}[\w.-]*)?(?=/|$)", lambda m: "/home/" + m.group(1) if m.group(1) else home, word)


def expand(word, env):
    """The word with ~ and variables replaced; UNKNOWN for what cannot be known."""
    word = tilde(word, env["HOME"])

    def value(name):
        return env.get(name, UNKNOWN)

    out, i = "", 0
    while i < len(word):
        if word[i] != "$":
            out += word[i]
            i += 1
            continue
        m = re.compile(rf"\$(?:({NAME})|([0-9@*#?$!-]))").match(word, i)
        if m:
            out += value(m.group(1)) if m.group(1) else UNKNOWN
            i = m.end()
            continue
        if not word.startswith("${", i):
            out += "$"
            i += 1
            continue
        depth, end = 1, i + 2
        while end < len(word) and depth:
            depth += {"{": 1, "}": -1}.get(word[end], 0)
            end += 1
        body = word[i + 2:end - 1]
        i = end
        m = re.fullmatch(rf"({NAME})(?::?([-=?])(.*))?", body, re.S)
        if not m:
            out += UNKNOWN
            continue
        known = value(m.group(1))
        if m.group(2) and known in ("", UNKNOWN):
            # ${X:?} stops the command when X is empty; ${X:-text} takes the text.
            known = UNKNOWN if m.group(2) == "?" else expand(m.group(3), env)
        out += known
    return out


def takes_next(option, wrapper):
    """Whether the word after this option of a wrapper is its value."""
    letters, names = WRAPPERS[wrapper]
    if option.startswith("--"):
        return option in names
    first = [i for i, c in enumerate(option) if i and c in letters]
    return bool(first) and first[0] == len(option) - 1


def after_keywords(words):
    while words and (words[0] in KEYWORDS or words[0] == "function"):
        words = words[2 if words[0] == "function" else 1:]
    return words


def strip(words):
    """Drop shell keywords, VAR=value words, and wrappers with their options from the front."""
    while words:
        words = after_keywords(words)
        name = os.path.basename(words[0]) if words else ""
        if name in WRAPPERS:
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[2 if takes_next(words[0], name) else 1:]
            if name == "timeout":
                words = words[1:]
        elif words and ASSIGNMENT.fullmatch(words[0]):
            words = words[1:]
        else:
            break
    return words


def calls(text, cwd, env=None, depth=0):
    """[(words, folder)] of every simple command in the text, with the values put in.

    The folder contains UNKNOWN when a cd leads to a place that cannot be known. ValueError when the
    text cannot be read.
    """
    out = []
    if depth > 5:
        return out
    if env is None:
        # The hook's own folder is not the one of the call.
        env = {**os.environ, "PWD": cwd, "OLDPWD": UNKNOWN}
    env = dict(env)
    env["HOME"] = os.path.normpath(env.get("HOME") or os.path.expanduser("~"))
    reader = Reader(text).read()
    stack, pushed = [], []
    for raw in reader.out:
        if isinstance(raw, Inner):
            try:
                out += calls(raw.text, cwd, env, depth + 1)
            except ValueError:
                if not raw.maybe:
                    raise
            continue
        if raw == "(":
            stack.append((cwd, dict(env), list(pushed)))
            continue
        if raw == ")":
            if stack:
                cwd, env, pushed = stack.pop()
            continue
        rest = after_keywords(raw)
        if len(rest) > 1 and rest[0] == "for":
            env[rest[1]] = UNKNOWN
            continue
        setting = rest[1:] if rest and rest[0] in SETTERS else rest
        if setting is not rest or all(ASSIGNMENT.fullmatch(w) for w in rest):
            for w in setting:
                m = ASSIGNMENT.fullmatch(w)
                if m:
                    env[m.group(1)] = expand(m.group(2), env)
            continue
        words = [expand(w, env).replace(DOLLAR, "$") for w in strip(raw)]
        if not words:
            continue
        name = os.path.basename(words[0])
        if name == "read":
            env.update({w: UNKNOWN for w in words[1:] if re.fullmatch(NAME, w)})
        elif name in ("cd", "pushd", "popd"):
            to = [w for w in words[1:] if not (w.startswith("-") and w != "-")]
            to = to[0] if to else env["HOME"] if name == "cd" else UNKNOWN
            if name == "popd":
                to = pushed.pop() if pushed else UNKNOWN
            elif name == "pushd":
                pushed.append(cwd)
            to = os.path.join(cwd, env["OLDPWD"] if to == "-" else to)
            env["OLDPWD"] = cwd
            env["PWD"] = cwd = UNKNOWN if UNKNOWN in to else os.path.normpath(to)
        elif name == "eval":
            out += calls(" ".join(words[1:]), cwd, env, depth + 1)
        elif name in SHELLS or name == "su":
            for k, w in enumerate(words[1:-1], 1):
                if re.fullmatch(r"-[a-z]*c", w):
                    out += calls(words[k + 1], cwd, env, depth + 1)
                    break
        else:
            out.append((words, cwd))
    return out
