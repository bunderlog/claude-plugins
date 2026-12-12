import os
import random
import unittest

from bagheera.checks import no_git_hook_bypass, no_hidden_characters, no_secrets_in_context
from tests import testkit

# Pieces of the commands the Checks read past (ADR checks): wrappers, `sh -c`, `eval`, command
# substitutions, interpreters' code, here-documents, quotes left open, the names they look for,
# and characters a person can't see, given by code point so this file holds none.
PIECES = [
    "sh -c", "bash -lc", "eval", "sudo", "timeout 5", "env A=1", "xargs", "exec", "command",
    "python3 -c", "python3 -", "node -e", "ruby -e", "perl -e",
    "<<EOF\n", "<<'EOF'\n", "<<-EOF\n", "\nEOF", "EOF",
    "$(", ")", "`", "${", "}", "(", "{", ";", "&&", "||", "|", "&", "\n", "\\", "\\\n",
    "'", '"', "''", '""', "$'\\x41'", "#", "~", "=", "*", "?", "[", "]", "!", "<", ">", ">>",
    "2>&1", "<(", "<<<", "--", "-", "-c",
    "git", "commit", "push", "--no-verify", "-n", "core.hooksPath=", "config",
    "core.hooksPath", ".githooks", "--global", "--unset", "GIT_CONFIG_COUNT=1",
    "GIT_CONFIG_KEY_0=core.hooksPath", "GIT_CONFIG_VALUE_0=/dev/null",
    "cat", "head", "grep KEY", "source", ".", "printenv", "env", "open(", "'.env'", '".env"',
    ".env", ".env.local", ".e*", "id_rsa", "~/.ssh/id_ed25519", "x.pem", "'w'", '"a"',
    "print(", "read", "while", "do", "done", "for", "in", "if", "then", "fi", "",
] + [chr(c) for c in (0x200B, 0x202E, 0xFEFF, 0x00, 0xE9)]
# Characters a word may be made of, those of shell syntax and glob patterns among them.
CHARS = "ae.t/*?[]!^-\\{},'\"$()`;|&<> \n="
SEEDS = [1, 7, 42, 1337, 2026]
# Commands each seed makes: the five seeds' run in about a second, and the first fails the Checks
# of 0.78.1 at its 755th command, on a range in quotes, as they failed in a session (b70422b).
EACH = 4000


def piece(rng: random.Random) -> str:
    """One of PIECES, a bracket range such as `[t-\\]`, or a word of up to 6 of CHARS; one in
    five in quotes."""
    kind = rng.random()
    if kind < 0.7:
        word = rng.choice(PIECES)
    elif kind < 0.85:
        word = "[" + rng.choice(CHARS) + "-" + rng.choice(CHARS) + "]"
    else:
        word = "".join(rng.choice(CHARS) for _ in range(rng.randint(1, 6)))
    quote = rng.choice(["'", '"']) if rng.random() < 0.2 else ""
    return quote + word + quote


def command(rng: random.Random) -> str:
    """A command of up to 12 pieces, each after a space or none."""
    return "".join(rng.choice(["", " "]) + piece(rng) for _ in range(rng.randint(1, 12)))


class Fuzz(unittest.TestCase):
    """No Check raises on a generated command: one that does lets the call run unchecked, as
    `no-secrets-in-context` did in 0.78.1. The seeds are fixed, so a failure names the command
    that raised and runs again the same."""

    def setUp(self):
        self.dir = testkit.repo(self)
        with open(os.path.join(self.dir, ".env"), "w", encoding="utf-8") as f:
            f.write("API_KEY=x\n")

    def test_no_check_raises_on_a_generated_command(self):
        for seed in SEEDS:
            rng = random.Random(seed)
            for i in range(EACH):
                cmd = command(rng)
                calls = [
                    {"tool_name": "Bash", "tool_input": {"command": cmd}},
                    {"tool_name": "Write", "tool_input": {"file_path": cmd, "content": cmd}},
                    {"tool_name": "Edit",
                     "tool_input": {"file_path": "a.py", "old_string": "", "new_string": cmd}},
                ]
                try:
                    results = [no_git_hook_bypass(cmd, self.dir)]
                    for call in calls:
                        results += [no_secrets_in_context(call, self.dir),
                                    no_hidden_characters(call)]
                except Exception as e:
                    self.fail(f"seed {seed}, command {i}: {cmd!r}: {type(e).__name__}: {e}")
                for r in results:
                    self.assertIsInstance(r, str)


if __name__ == "__main__":
    unittest.main()
