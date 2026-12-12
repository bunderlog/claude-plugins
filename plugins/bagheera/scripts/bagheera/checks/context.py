"""The Check no-secrets-in-context."""

# cspell:ignore netrc fgrep hexdump

from __future__ import annotations

import glob
import json
import os
import re
from fnmatch import fnmatch
from typing import Callable, Dict, List, Optional, Tuple

from bagheera.checks.secrets import ALLOW_SECRET, is_env_file
from bagheera.names import LOCAL_SETTINGS
from bagheera.checks.shell import (
    Program, base, has_flag, parens_end, programs, split, split_git,
)

_KEY_FILE = re.compile(r"(^|/)id_(rsa|dsa|ecdsa|ed25519)[^/]*\Z|\.(pem|key)\Z")
# A name that says the key is public: `id_ed25519.pub`, `cgs.pub.mock.pem`, `server-public.pem`.
_PUBLIC_KEY = re.compile(r"(^|[._-])pub(lic)?([._-]|\Z)")
# A part of a variable's name that says it holds a Secret: API_KEY, GITHUB_TOKEN, DB_PASSWORD…
_SECRET_PART = re.compile(
    r"\w*KEY|\w*TOKEN|\w*SECRET|PASSWORD|PASSWD|PASS|CREDENTIALS?|PAT", re.A
)
# The most characters of a Secret's start that show too little of it to use: `${TOKEN:0:6}`, or
# what a sed keeps after the `=`. A longer one could be a whole short password.
_PREFIX = 6
# A variable whose value the shell puts in: not `${NAME:+word}`, which puts in the word, nor
# `${NAME:0:6}`, which puts in no more than _PREFIX of its first characters.
_VARIABLE = re.compile(
    r"\$(?:\{([A-Za-z_]\w*)(?!\w|:?\+|:0?:[1-%d]\})|([A-Za-z_]\w*))" % _PREFIX, re.A
)
_HOME = re.compile(r"^(~|\$HOME|\$\{HOME\})(/|\Z)")

# Files that hold Secrets, by their path from the home folder or any other.
_SECRET_FILES = [".aws/credentials", ".netrc", ".docker/config.json", ".config/gh/hosts.yml"]

# Programs that show a file's contents.
_READERS = [
    "cat", "bat", "less", "more", "head", "tail", "tac", "nl", "grep", "egrep", "fgrep", "rg",
    "ag", "sed", "awk", "cut", "sort", "uniq", "strings", "xxd", "od", "hexdump", "base64", "jq",
    "yq", "diff", "column", "view", "rev", "paste", "fold", "fmt", "pr", "expand", "unexpand",
    "iconv", "comm", "join",
]
# Readers whose first argument is a pattern or a script, not a file, unless it is given with an
# option.
_PATTERN_FIRST = ["grep", "egrep", "fgrep", "rg", "ag", "sed", "awk", "jq", "yq"]
# jq's options that take a name and a value before its program (`--arg p "$p"`).
_JQ_PAIRS = ["--arg", "--argjson", "--slurpfile", "--rawfile"]
# Interpreters, each with its options whose value is code it runs: a file that code names in
# quotes, `open(".env")`, it most likely reads.
_INLINE_CODE = {
    "python": ["-c"], "python3": ["-c"], "node": ["-e", "--eval", "-p", "--print"],
    "bun": ["-e", "--eval", "-p", "--print"], "deno": ["eval"], "perl": ["-e", "-E"],
    "ruby": ["-e"], "php": ["-r"],
}
_QUOTED = re.compile(r"([\"'`])([^\"'`]+)\1")
# What code puts before a name it compares, not opens: `f.endswith(".env")`, `name == ".env"`.
_COMPARED = re.compile(r"(?:\.(?:ends|starts)_?[Ww]ith\(|[=!]==?)\s*\Z")
# What code puts after a name it opens only to write, `open(".env", "w")` or `"a"`, which shows
# nothing of the file; `a+` and `r+` read it too.
_WRITTEN = re.compile(r"\s*\)?\s*,\s*(?:mode\s*=\s*)?([\"'])(?:[wx][bt+]*|a[bt]*)\1")
# The characters that make a path a pattern the shell expands.
_GLOB = re.compile(r"[*?\[]")

_MARK_ADVICE = (
    f"only the user marks an env file as holding no secrets ({ALLOW_SECRET}). If it really holds "
    "none, ask the user to mark it themselves."
)


def _str(value) -> str:
    return value if isinstance(value, str) else ""


def no_secrets_in_context(call: dict, dir: str) -> str:
    """The Check no-secrets-in-context (PreToolUse on Bash, Read, Grep, Edit, Write and
    MultiEdit): why the tool call `call`, Claude Code's PreToolUse input with its tool_name and
    tool_input, run in the folder `dir`, would Leak a Secret into Claude's context, or mark an Env
    file as holding none, which only the user does; "" when it would do neither. It says so to
    Claude, with what to ask the user instead."""
    tool = _str(call.get("tool_name"))
    given = call.get("tool_input")
    given = given if isinstance(given, dict) else {}
    edits = given.get("edits")
    written = [_str(given.get("content")), _str(given.get("new_string"))] + [
        _str(e.get("new_string")) for e in (edits if isinstance(edits, list) else [])
        if isinstance(e, dict)
    ]
    why = ""
    if tool == "Bash":
        command = _str(given.get("command"))
        if _marks(command):
            return _MARK_ADVICE
        why = _leak(command, dir)
    elif tool == "Read":
        why = _secret_file(_str(given.get("file_path")), dir)
    elif tool == "Grep":
        why = _secret_file(_str(given.get("path")), dir) or _secret_file(
            _str(given.get("glob")), dir
        )
    elif tool in ("Edit", "Write", "MultiEdit"):
        if is_env_file(_str(given.get("file_path"))) and any(ALLOW_SECRET in w for w in written):
            return _MARK_ADVICE
    if not why:
        return ""
    return (
        why + ": showing it would put a secret into this session. If it's really needed, ask the "
        "user to look in their own terminal, not with `!`, whose output enters the session."
    )


def _leak(command: str, dir: str) -> str:
    """Why the shell command `command`, run in `dir`, would show a Secret, or "" when it wouldn't:
    the first of its programs that would, but an env whose pipeline keeps only the names, and a
    command whose output a variable takes, unless an echo or a printf then prints that variable."""
    spelled = _spelled_out(command)
    command, held = _captured(command, dir)
    found = programs(command)
    for i, p in enumerate(found):
        for q in _each_value(p, spelled):
            why = _shows(q, dir) or _prints_held(q, held)
            if why and not (_dumps_env(q) and _keeps_names(found[i:])):
                return why
    return ""


# A for loop's header, `for S in a b`, with its variable and the words it takes.
_FOR = re.compile(r"\bfor\s+([A-Za-z_]\w*)\s+in\s+([^;\n]*)", re.A)
# What makes a word more than the text it spells: an expansion, a pattern or a redirection.
_EXPANDS = re.compile(r"[$`*?\[<>(]")


def _spelled_out(command: str) -> Dict[str, List[str]]:
    """The variables of the shell command `command` whose every value it spells out, each with
    those values: a for loop's over plain words, set nowhere else in it. Printing one shows nothing
    the session hasn't seen; a file it names is still shown."""
    found: Dict[str, List[str]] = {}
    for m in _FOR.finditer(command):
        rest = command[: m.start()] + command[m.end() :]
        named = re.search(r"(?<![\w$])(?<!\$\{)" + m[1] + r"\b", rest, re.A)
        if not _EXPANDS.search(m[2]) and not named:
            found[m[1]] = [w.strip("\"'") for w in m[2].split()]
    return found


def _each_value(p: Program, spelled: Dict[str, List[str]]) -> List[Program]:
    """The program `p` once for each value of each variable `spelled` that its arguments name,
    the others put in as empty: `cat "$f"` in `for f in .env a` shows .env. One variable at a
    time, not every combination, so nested loops cost their sum, not their product."""
    named = [n for n in spelled if any(_puts(a, n) for a in p.args)]
    if not named:
        return [p]
    return [
        Program(p.name, [_put(a, spelled, n, v) for a in p.args], p.env, p.piped, p.stdin)
        for n in named
        for v in spelled[n] or [""]
    ]


def _puts(arg: str, name: str) -> bool:
    return any((m[1] or m[2]) == name for m in _VARIABLE.finditer(arg))


def _put(arg: str, spelled: Dict[str, List[str]], name: str, value: str) -> str:
    """The argument `arg` with the variable `name` put in as `value`, and the other variables
    `spelled` as empty."""
    def sub(m: re.Match) -> str:
        n = m[1] or m[2]
        return value if n == name else "" if n in spelled else m[0]

    return _VARIABLE.sub(sub, arg)


# A variable assigned a command's output, `T=$(…)` or `T="$(…)"`, at the start of a word.
_CAPTURE = re.compile(r"(?:^|(?<=[\s;&|(]))([A-Za-z_]\w*)=\"?\$\(", re.A)


def _captured(command: str, dir: str) -> Tuple[str, Dict[str, str]]:
    """The shell command `command` without the command substitutions whose output a variable
    takes, and why each such variable, run in `dir`, holds a Secret: the output is the variable's,
    not the context's, until something prints it."""
    held: Dict[str, str] = {}
    while True:
        m = _CAPTURE.search(command)
        if not m:
            return command, held
        start = m.end() - 2
        j = parens_end(command, m.end())
        why = _leak(_inside(command, m.end(), j), dir)
        if why:
            held[m[1]] = why
        command = command[:start] + command[j:]


def _inside(s: str, at: int, end: int) -> str:
    """The commands of the `$(…)` in `s` whose text starts at `at` and that parens_end ends at
    `end`: all the rest where no `)` closes it."""
    return s[at : end - 1] if s[end - 1 : end] == ")" else s[at:]


def _prints_held(p: Program, held: Dict[str, str]) -> str:
    """Why the program `p` prints a variable that holds a Secret, `held` by name, or ""."""
    if not held or p.name not in ("echo", "printf", "print") or _to_file(p.args):
        return ""
    names = [m[1] or m[2] for a in p.args for m in _VARIABLE.finditer(a)]
    return next((held[n] for n in names if n in held), "")


def _substituted(arg: str) -> Tuple[str, List[str]]:
    """The argument `arg` without its command substitutions, `$(…)`, and the commands they run:
    what a program is given in their place is their output, not their text."""
    kept: List[str] = []
    inner: List[str] = []
    i = 0
    while i < len(arg):
        if arg.startswith("$(", i):
            j = parens_end(arg, i + 2)
            inner.append(_inside(arg, i + 2, j))
            i = j
        else:
            kept.append(arg[i])
            i += 1
    return "".join(kept), inner


def _marks(command: str) -> bool:
    """Whether the shell command `command` would write ALLOW_SECRET into an Env file: it names
    both."""
    if ALLOW_SECRET not in command:
        return False
    return any(is_env_file(w.lstrip("<>")) for words in split(command) for w in words)


def _secret_file(path: str, dir: str) -> str:
    """Why showing the file at `path`, from the folder `dir`, would Leak a Secret, or "" when it
    wouldn't. An Env file with ALLOW_SECRET on its first line holds none; one that can't be read
    counts as unmarked."""
    if not path:
        return ""
    words = _braces(path)
    if len(words) > 1:
        return next((w for w in (_secret_file(a, dir) for a in words) if w), "")
    p = path
    if _HOME.search(p):
        home = os.path.expanduser("~")
        if home != "~":
            p = _HOME.sub(lambda m: home + m[2], p)
    # A pattern that reads as a Secret's file, *.env or *.pem, is one wherever it matches, as a
    # Grep's glob is; another shows each file the shell expands it to: .e* matches .env, * doesn't.
    why = _secret_path(path, p, dir)
    if why or not _GLOB.search(p):
        return why
    absolute = os.path.isabs(p)
    try:
        matched = glob.glob(p if absolute else os.path.join(glob.escape(dir), p))
    except (re.error, ValueError):
        # A range glob can't read, `[t-\]` in a script's regex, matches no file, as in the shell;
        # so does a path holding a NUL, which the OS refuses; raising would skip the Check for the
        # whole call.
        matched = []
    for m in sorted(matched):
        shown = m if absolute else os.path.relpath(m, dir)
        why = _secret_path(shown, m, dir)
        if why:
            return why
    return ""


# The most words a brace expansion is taken to make: enough for any a person writes, and a bound
# on one written to make the Hook outlast its timeout.
_BRACES_MAX = 64


def _braces(word: str) -> List[str]:
    """The words the shell's brace expansion makes of `word`, as a Grep's glob does too:
    `.env{,.example}` is `.env` and `.env.example`. A group with no comma, as `${HOME}`, and one
    after a `$` stay as they are."""
    for i, c in enumerate(word):
        if c != "{" or word[i - 1 : i] == "$":
            continue
        depth, parts, start = 0, [], i + 1
        for j in range(i, len(word)):
            if word[j] == "{":
                depth += 1
            elif word[j] == "}":
                depth -= 1
                if not depth:
                    break
            elif word[j] == "," and depth == 1:
                parts.append(word[start:j])
                start = j + 1
        else:
            return [word]
        if not parts:
            continue
        parts.append(word[start:j])
        found: List[str] = []
        for part in parts:
            found += _braces(word[:i] + part + word[j + 1 :])
            if len(found) >= _BRACES_MAX:
                return found[:_BRACES_MAX]
        return found
    return [word]


def _secret_path(path: str, p: str, dir: str) -> str:
    """_secret_file's answer for the file `path`, `p` once its home folder is expanded."""
    if is_env_file(p):
        if not os.path.isabs(p):
            p = os.path.join(dir, p)
        first = ""
        # Only a regular file is opened: a FIFO, as a secrets manager mounts, waits for a writer,
        # and the Hook with it.
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    first = f.readline()
            except OSError:
                pass
        return "" if ALLOW_SECRET in first else path + " is an env file"
    if _KEY_FILE.search(p) and not _PUBLIC_KEY.search(base(p)):
        return path + " holds a private key"
    if any(p == f or p.endswith("/" + f) for f in _SECRET_FILES):
        return path + " holds secrets"
    if (p == LOCAL_SETTINGS or p.endswith("/" + LOCAL_SETTINGS)) and _env_holds_secret(
        p if os.path.isabs(p) else os.path.join(dir, p)
    ):
        return path + " holds secrets"
    return ""


def _env_holds_secret(path: str) -> bool:
    """Whether the Claude Code settings file at `path` has a value under a Secret's name in its
    `env`. Only such a file counts as holding Secrets, so Claude still reads and edits the
    permissions of one without; one that isn't JSON can't be told, and counts as holding them."""
    if not os.path.isfile(path):  # a FIFO waits for a writer, as _secret_path says
        return False
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            env = json.load(f).get("env")
    except (OSError, ValueError, AttributeError):
        return True
    return isinstance(env, dict) and any(
        _secret_name(k) and isinstance(v, str) and v for k, v in env.items()
    )


def _shows(p: Program, dir: str) -> str:
    """Why the program `p`, run in `dir`, would show a Secret, or "" when it wouldn't: a file one
    of the readers shows, or redirected into any program (`… < .env`), or a Secret it prints
    itself."""
    why = _searched_env_file(p, dir)
    if why:
        return why
    args = p.args
    pattern = -1
    with_option = has_flag(args, "-e", "-f", "--regexp", "--file", "--expression")
    if p.name in _PATTERN_FIRST and not with_option:
        values = 0
        for i, a in enumerate(args):
            if values:
                values -= 1
            elif p.name in ("jq", "yq") and a in _JQ_PAIRS:
                values = 2
            elif not a.startswith("-"):
                pattern = i
                break
    for i, a in enumerate(args):
        file = ""
        if a.startswith("<"):
            file = a[1:]
            if not file and i + 1 < len(args):
                file = args[i + 1]
        elif p.name in _READERS and i != pattern and not a.startswith("-"):
            file = a
        why = _secret_file(file, dir)
        if why and not _hides_values(p, i, dir):
            return why
    show = _PRINTERS.get(p.name)
    if show is not None:
        return show(p, dir)
    if p.name in _INLINE_CODE:
        return _inline_code(p, dir)
    return ""


def _named(args: List[str]) -> List[str]:
    return [a for a in args if not a.startswith("-")]


def _secret_named(names: List[str]) -> str:
    """The first of the variables' names `names` that says it holds a Secret, or ""."""
    return next((n for n in names if _secret_name(n)), "")


def _env(p: Program, dir: str) -> str:
    if _dumps_env(p):
        return p.name + " prints every environment variable"
    s = _secret_named(_named(p.args))
    return f"printenv {s} prints a secret" if p.name == "printenv" and s else ""


def _export(p: Program, dir: str) -> str:
    named = _named(p.args)
    if not named:
        return p.name + " prints every exported variable"
    s = _secret_named(named)
    return f"{p.name} -p {s} prints a secret" if has_flag(p.args, "-p") and s else ""


def _set(p: Program, dir: str) -> str:
    return "" if p.args else "set prints every shell variable"


def _echo(p: Program, dir: str) -> str:
    if _to_file(p.args):
        return ""
    shown: List[str] = []
    for a in p.args:
        text, inner = _substituted(a)
        why = next((w for w in (_leak(c, dir) for c in inner) if w), "")
        if why:
            return why
        shown.append(text)
    s = _secret_named([m[1] or m[2] for a in shown for m in _VARIABLE.finditer(a)])
    return f"{p.name} ${s} prints a secret" if s else ""


def _gh(p: Program, dir: str) -> str:
    args = p.args
    if len(args) > 1 and args[0] == "auth" and (
        args[1] == "token" or (args[1] == "status" and has_flag(args, "--show-token", "-t"))
    ):
        return "gh auth token prints a secret"
    return ""


def _security(p: Program, dir: str) -> str:
    args = p.args
    if (
        args
        and args[0] in ("find-generic-password", "find-internet-password")
        and has_flag(args, "-w", "-g")
    ):
        return f"security {args[0]} -w prints a password"
    return ""


def _aws(p: Program, dir: str) -> str:
    args = p.args
    if len(args) > 1 and args[0] == "configure" and (
        args[1] == "export-credentials"
        or (args[1] == "get" and len(args) > 2 and _secret_name(args[2]))
    ):
        return f"aws configure {args[1]} prints a secret"
    return ""


def _op(p: Program, dir: str) -> str:
    return "op read prints a secret" if p.args and p.args[0] == "read" else ""


def _git(p: Program, dir: str) -> str:
    _, sub, rest = split_git(p.args)
    if sub == "credential" and rest and rest[0] == "fill":
        return "git credential fill prints a secret"
    return ""


# The programs that print a Secret themselves, each with why it does, or "" when it doesn't.
_PRINTERS: Dict[str, Callable[[Program, str], str]] = {
    "env": _env, "printenv": _env, "export": _export, "declare": _export, "typeset": _export,
    "set": _set, "echo": _echo, "printf": _echo, "print": _echo, "gh": _gh,
    "security": _security, "aws": _aws, "op": _op, "git": _git,
}


def _inline_code(p: Program, dir: str) -> str:
    """Why the code the interpreter `p` is given to run, not a script's file, would show a Secret:
    a file it names in quotes holds one. Quoted text with a space in it is taken for a sentence or
    a command, not a file's name, and a name the code compares, for one it doesn't open."""
    options = _INLINE_CODE[p.name]
    # A here-document's body is code too: `python3 - <<EOF`, `node <<EOF`.
    codes = [p.args[i + 1] for i, a in enumerate(p.args[:-1]) if a in options] + [p.stdin]
    for code in codes:
        for m in _QUOTED.finditer(code):
            # Only the few characters before the name: searching all the code before it, for each
            # name, took a long script past the Hook's timeout.
            if (
                re.search(r"\s", m[2])
                or _COMPARED.search(code, max(0, m.start() - 64), m.start())
                or _WRITTEN.match(code, m.end())
            ):
                continue
            why = _secret_file(m[2], dir)
            if why:
                return why
    return ""


_GREPS = ("grep", "egrep", "fgrep")
# grep's flags that print no line: a count, the files' names, or nothing.
_NO_LINES_SHORT = "clLq"
_NO_LINES_LONG = (
    "--count", "--files-with-matches", "--files-without-match", "--quiet", "--silent",
)
# grep's flags that take a value: in `-el`, `l` is -e's pattern, not -l.
_GREP_VALUED = "efmABCdD"
_GREP_VALUED_LONG = (
    "--regexp", "--file", "--max-count", "--after-context", "--before-context", "--context",
)


def _no_lines(args: List[str]) -> bool:
    """Whether grep's arguments `args` have a flag that prints no line, read as grep reads them:
    a short flag's value, in its word (`-el`) or the next (`-e -c`), is no flag."""
    value = False
    for a in args:
        if value:
            value = False
        elif a == "--":
            return False
        elif a.startswith("--"):
            if a in _NO_LINES_LONG:
                return True
            value = a in _GREP_VALUED_LONG
        elif a.startswith("-") and len(a) > 1:
            for k, f in enumerate(a[1:]):
                if f in _NO_LINES_SHORT:
                    return True
                if f in _GREP_VALUED:
                    value = k == len(a) - 2
                    break
    return False


# rg's flags that take a value; -g's is a glob, `!` before it to leave files out.
_RG_VALUED = "efgmABCtTjMEr"
# Folders a recursive search's walk skips: an Env file is rarely there, and walking them could
# outlast the Hook's timeout. For the same reason the walk stops after this many folders.
_NOT_WALKED = (".git", "node_modules")
_WALK_MAX = 2000


def _searched_env_file(p: Program, dir: str) -> str:
    """Why the program `p`, run in `dir`, would show an Env file's lines among a recursive
    search's matches, or "": a `grep -r` that prints lines, or an `rg` told to search what git
    ignores, as an Env file is taken to be, the hidden files too for a `.env`. An Env file its
    `--exclude`, `--include`, `--exclude-dir` or `-g` leaves out, or marked as holding no Secret,
    doesn't count."""
    args = p.args
    if p.name in _GREPS:
        if not has_flag(args, "-r", "-R", "--recursive", "--dereference-recursive"):
            return ""
        what, valued, hidden = p.name + " -r", _GREP_VALUED, True
    elif p.name == "rg":
        # -u searches what git ignores, -uu the hidden files too.
        us = sum(a.count("u") for a in args if re.fullmatch(r"-[A-Za-z]+", a))
        if not (us or any(a.startswith("--no-ignore") for a in args)):
            return ""
        what, valued, hidden = "rg", _RG_VALUED, us > 1 or "--hidden" in args
    else:
        return ""
    # rg's -L follows links; grep's prints no line.
    if _no_lines([a for a in args if not (p.name == "rg" and a == "-L")]):
        return ""
    globs: Dict[str, List[str]] = {"include": [], "exclude": [], "dir": [], "glob": []}
    named: List[str] = []
    into: Optional[List[str]] = None
    for a in args:
        if into is not None:
            into.append(a)
            into = None
        elif a.startswith("--"):
            name, eq, value = a.partition("=")
            kind = {"--include": "include", "--exclude": "exclude", "--exclude-dir": "dir",
                    "--glob": "glob", "--iglob": "glob"}.get(name)
            # A value of another of grep's long flags is skipped, not taken for a folder.
            target = globs[kind] if kind else ([] if name in _GREP_VALUED_LONG else None)
            if target is not None:
                if eq:
                    target.append(value)
                else:
                    into = target
        elif a.startswith("-") and len(a) > 1:
            for k, f in enumerate(a[1:]):
                if f in valued:
                    target = globs["glob"] if f == "g" else []
                    if a[k + 2 :]:
                        target.append(a[k + 2 :])
                    else:
                        into = target
                    break
        else:
            named.append(a)
    for g in globs["glob"]:
        globs["exclude" if g.startswith("!") else "include"].append(g.lstrip("!"))
    if not has_flag(args, "-e", "-f", "--regexp", "--file"):
        named = named[1:]

    def searched(name: str) -> bool:
        if not hidden and name.startswith("."):
            return False
        if globs["include"] and not any(fnmatch(name, g) for g in globs["include"]):
            return False
        return not any(fnmatch(name, g) for g in globs["exclude"])

    for root in named or ["."]:
        # No folder's path holds a NUL, which os.walk raises on rather than walking nothing.
        if "\0" in root:
            continue
        top = os.path.join(dir, os.path.expanduser(root))
        walked = 0
        for here, folders, files in os.walk(top):
            folders[:] = sorted(
                d for d in folders
                if d not in _NOT_WALKED and (hidden or not d.startswith("."))
                and not any(fnmatch(d, g) for g in globs["dir"])
            )
            for name in sorted(files):
                path = os.path.join(here, name)
                shown = os.path.relpath(path, dir)
                if is_env_file(name) and searched(name) and _secret_path(shown, path, dir):
                    return (
                        f"{what} reads the env file {shown} (leave it out with "
                        "--exclude='*.env*', or search with rg)"
                    )
            walked += 1
            if walked >= _WALK_MAX:
                break
    return ""


def _hides_values(p: Program, at: int, dir: str) -> bool:
    """Whether the program `p`, run in `dir`, shows no value of the file its argument at `at`
    names: a grep that prints only a count or the files' names, or only the names before `=`.
    Another reader, as `cut -d= -f1` or `sed 's/=.*//'`, prints a line with no `=` whole, as the
    next line of a value over several is, so it hides the values only of an Env file whose every
    line is blank, a comment or has an `=`."""
    drop = 2 if p.args[at] == "<" else 1
    rest = Program(p.name, p.args[:at] + p.args[at + drop :])
    if p.name in _GREPS:
        return _no_lines(p.args) or _names_only(rest)
    file = p.args[at + 1] if p.args[at] == "<" else p.args[at].lstrip("<")
    return _names_only(rest) and _one_line_values(file, dir)


def _one_line_values(path: str, dir: str) -> bool:
    """Whether every line of the Env file at `path`, from `dir`, is blank, a comment or has an
    `=`: none is part of a value over several lines. A pattern or a file that can't be read
    doesn't count."""
    if _GLOB.search(path):
        return False
    p = os.path.join(dir, os.path.expanduser(_HOME.sub(lambda m: "~" + m[2], path)))
    if not os.path.isfile(p):  # a FIFO waits for a writer, as _secret_path says
        return False
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return all(
                not s or s.startswith("#") or "=" in s for s in (line.strip() for line in f)
            )
    except OSError:
        return False


# A redirection of the output, `>` or `>>`, with its target when it is in the same word.
_REDIRECT = re.compile(r"1?>>?(.*)", re.S)


def _to_file(args: List[str]) -> bool:
    """Whether the arguments `args` send the program's output into a file: not into a descriptor,
    as `>&2` (whose `&` ends the word), or a device other than /dev/null."""
    for i, a in enumerate(args):
        m = _REDIRECT.fullmatch(a)
        if not m:
            continue
        target = m[1] or (args[i + 1] if i + 1 < len(args) else "")
        if target and (target == "/dev/null" or not target.startswith("/dev/")):
            return True
    return False


def _dumps_env(p: Program) -> bool:
    """Whether the program `p` prints every environment variable: env or printenv without a
    name."""
    return p.name in ("env", "printenv") and all(a.startswith("-") for a in p.args)


def _keeps_names(p: List[Program]) -> bool:
    """Whether a later program of the pipeline that starts at `p[0]` keeps only the variables'
    names of what it is given, as `cut -d= -f1` does, or prints no line of it, as `grep -c`."""
    i = 0
    while i + 1 < len(p) and p[i].piped:
        n = p[i + 1]
        if _names_only(n) or (n.name in _GREPS and _no_lines(n.args)):
            return True
        i += 1
    return False


# A grep -o pattern that can match only the start of a line, and no `=` but one at its end.
_NAME_MATCH = re.compile(r"\^[\w()|\[\]*+?{},-]*=?", re.A)
_CUT_NAMES = re.compile(r"-d ?= -f ?1|-f ?1 -d ?=")
_AWK_NAMES = re.compile(r"-F ?= \{ ?print \$1 ?\}")


def _names_only(p: Program) -> bool:
    """Whether the program `p` prints only what comes before each line's first `=`."""
    args = " ".join(p.args)
    if p.name == "cut":
        return bool(_CUT_NAMES.fullmatch(args))
    if p.name == "awk":
        return bool(_AWK_NAMES.fullmatch(args))
    if p.name == "sed":
        script = args.removeprefix("-E ").removeprefix("-e ").strip()
        # The first command drops what follows each line's `=`; the rest change only what is left.
        first, *rest = [_substitution(c) for c in script.split(";")]
        if first is None or None in rest:
            return False
        find, put = first
        m = _SED_MASK.fullmatch(re.sub(r"\\([(){}])", r"\1", find))
        kept = put.replace("\\1", "") if m and (m[1] or m[2]) else put
        return bool(m) and "&" not in kept and "\\" not in kept
    if p.name in ("grep", "rg"):
        # The pattern is the first word but a flag, where no -e or -f gives it: the rest are files.
        words = [a for a in p.args if not a.startswith("-")]
        return (
            (has_flag(p.args, "-o") or "--only-matching" in p.args)
            and not has_flag(p.args, "-e", "-f", "--regexp", "--file")
            and len(words) >= 1
            and all(_NAME_MATCH.fullmatch(a) for a in _alternatives(words[0]))
        )
    return False


# A sed `s` command's pattern, a basic one's `\(` `\)` `\{` `\}` read as an extended one's, that
# finds each line's first `=` and all after it: whole, with `(=)` kept for `\1`, or with a group
# of at most _PREFIX characters after it, `=(.{4})`.
_SED_MASK = re.compile(r"(?:=|(\(=\))|=(\(\.\{[1-%d]\}\)))\.\*" % _PREFIX)


def _substitution(command: str) -> Optional[Tuple[str, str]]:
    """The pattern and the replacement of the sed command `command` when it is an `s` with no flag
    but `g`, which prints nothing of its own; None when it is another."""
    c = command.strip()
    if len(c) < 2 or c[0] != "s":
        return None
    parts = c[2:].split(c[1])
    if len(parts) != 3 or parts[2] not in ("", "g"):
        return None
    return parts[0], parts[1]


def _alternatives(pattern: str) -> List[str]:
    """The grep pattern `pattern` split on its `|` and `\\|` outside parentheses: each of them
    matches on its own. A basic pattern's `\\(`, `\\)` and `\\|` come back as `(`, `)` and `|`."""
    found = [""]
    depth = 0
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if depth == 0 and (c == "|" or pattern.startswith("\\|", i)):
            found.append("")
            i += 1 if c == "|" else 2
            continue
        if pattern.startswith(("\\(", "\\)", "\\|"), i):
            c = pattern[i + 1]
            i += 1
        depth += {"(": 1, ")": -1}.get(c, 0)
        found[-1] += c
        i += 1
    return found


def _secret_name(name: str) -> bool:
    """Whether the variable's name `name` says it holds a Secret."""
    return any(
        _SECRET_PART.fullmatch(part) for part in re.split(r"[_.\-]", name.upper()) if part
    )
