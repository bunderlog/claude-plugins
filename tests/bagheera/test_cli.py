import io
import json
import os
import re
import subprocess
import threading
import time
import unittest
from unittest import mock

from bagheera import cli, names, review, statusline
from tests import testkit
from tests.bagheera import commands
from tests.bagheera.commands import PLUGIN, RUN, in_repo, run, start, write

COLORS = re.compile(r"\x1b\[[0-9;]*m")


def manifest_version():
    with open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


class Run(unittest.TestCase):
    def test_run(self):
        commands.env(self)
        for args, want in [
            (["version"], (0, manifest_version() + "\n", "")),
            ([], (2, "", cli.USAGE + "\n")),
            (["nope"], (2, "", cli.USAGE + "\n")),
            (["version", "extra"], (2, "", cli.USAGE + "\n")),
        ]:
            with self.subTest(args=args):
                self.assertEqual(run(*args), want)

    # The entry script runs the commands as the Hooks run it, with python3 -E -s.
    def test_entry_script(self):
        p = subprocess.run(
            ["python3", "-E", "-s", RUN, "version"], stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
        )
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, manifest_version() + "\n", ""))


class StatusLine(unittest.TestCase):
    # The status-line command prints the Status line for what Claude Code gives it, a field of
    # another type left out, and nothing for what isn't JSON.
    def test_status_line(self):
        commands.env(self)
        # A Claude Code folder of its own, so a newer version in this machine's clone of the
        # marketplace adds no ⤓ mark to the line.
        os.environ["CLAUDE_CONFIG_DIR"] = testkit.tempdir(self)
        # 44 columns leave 40 for the line, which centers the 5 of the context after 17 spaces.
        os.environ["COLUMNS"] = "44"
        for stdin, want in [
            ('{"context_window": {"used_percentage": 12}}', " " * 17 + "▤ 12%\n"),
            ('{"effort": "high", "context_window": {"used_percentage": 12}}',
             " " * 17 + "▤ 12%\n"),
            ("nope", ""),
        ]:
            with self.subTest(stdin=stdin):
                code, out, err = run("status-line", stdin=stdin)
                self.assertEqual((code, COLORS.sub("", out), err), (0, want, ""))

    # The status-line command shows its default figures (PRD no-config).
    def test_bars(self):
        commands.env(self)
        dir = testkit.tempdir(self)
        os.mkdir(os.path.join(dir, ".git"))
        os.environ["COLUMNS"] = "80"
        stdin = json.dumps({
            "workspace": {"current_dir": dir}, "context_window": {"used_percentage": 12},
            "rate_limits": {"five_hour": {"used_percentage": 55},
                            "seven_day": {"used_percentage": 81}},
        })
        _, out, err = run("status-line", stdin=stdin)
        self.assertEqual(err, "")
        self.assertIn("▤", COLORS.sub("", out))


class Waiting(unittest.TestCase):
    def marks(self):
        folder = os.path.join(os.environ["CLAUDE_PLUGIN_DATA"], "waiting")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    # A turn's end, a permission asked and a question asked mark the session waiting, saying
    # nothing; its next prompt and its end clear the mark (PRD visibility).
    def test_marks(self):
        dir = in_repo(self)
        event = {"session_id": "s1", "cwd": dir, "transcript_path": ""}
        for command, extra in [("stop", {}), ("notification", {}),
                               ("pre-tool-use", {"tool_name": "AskUserQuestion",
                                                 "tool_input": {"questions": []}})]:
            with self.subTest(command=command):
                code, out, err = run(command, stdin=json.dumps(dict(event, **extra)))
                self.assertEqual((code, out, err), (0, "", ""))
                self.assertEqual(self.marks(), ["s1"])
                clear = "user-prompt-submit" if command != "notification" else "session-end"
                run(clear, stdin=json.dumps(event))
                self.assertEqual(self.marks(), [])

    # A headless session, a Session review's among them, is never marked waiting.
    def test_headless(self):
        dir = in_repo(self)
        event = json.dumps({"session_id": "s1", "cwd": dir})
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        run("stop", stdin=event)
        del os.environ["CLAUDE_CODE_ENTRYPOINT"]
        os.environ[review.ENV] = "1"
        run("stop", stdin=event)
        self.assertEqual(self.marks(), [])

    # The line counts the sessions waiting but its own and the projects needing attention, as the
    # last check found, and starts no check itself where that is fresh.
    def test_line(self):
        dir = in_repo(self)
        data = os.environ["CLAUDE_PLUGIN_DATA"]
        for session in ("s1", "s2"):
            run("stop", stdin=json.dumps({"session_id": session, "cwd": dir}))
        other = testkit.repo(self)
        write(os.path.join(other, names.INBOX), "## A\n")
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects", "o", "s.jsonl"),
              json.dumps({"type": "user", "cwd": other}) + "\n")
        run("attention")
        self.assertFalse(os.path.exists(os.path.join(data, "attention.running")))
        os.environ["COLUMNS"] = "120"
        _, out, _ = run("status-line", stdin=json.dumps({"session_id": "s1"}))
        self.assertTrue(COLORS.sub("", out).rstrip().endswith("⧗ 1 · ⚑ 1"), out)
        self.assertFalse(os.path.exists(os.path.join(data, "attention.running")))


class Line(unittest.TestCase):
    def setUp(self):
        commands.patient_git(self)

    # Drawing the whole line, with a git slower than it waits for, shows what the draw before got
    # and leaves none of its gits running (PRD status-line).
    def test_slow_git(self):
        dir = in_repo(self)
        testkit.git(dir, "commit", "-q", "--allow-empty", "-m", "a")
        write(os.path.join(dir, "a"), "\n")
        os.environ["COLUMNS"] = "120"
        stdin = json.dumps({"session_id": "s1", "workspace": {"current_dir": dir, "project_dir": dir}})
        run("attention")  # what it found is fresh, so the line starts no check of its own
        _, first, _ = run("status-line", stdin=stdin)
        # The background run would keep what a git that never ends gives, nothing, as the counts.
        with commands.fake_git({}) as started, mock.patch.object(statusline, "_refresh"):
            _, again, _ = run("status-line", stdin=stdin)
        self.assertTrue(started)
        self.assertTrue(all(git.killed for git in started))
        self.assertIn("main ±1", COLORS.sub("", again))
        self.assertEqual(COLORS.sub("", again), COLORS.sub("", first))

    # Drawing the line, the check it starts included, opens no socket and runs no git that
    # reaches a remote (PRD status-line, PRD visibility).
    def test_offline(self):
        dir = in_repo(self)
        origin = testkit.repo(self)
        testkit.git(origin, "commit", "-q", "--allow-empty", "-m", "a")
        testkit.git(dir, "remote", "add", "origin", origin)
        log = os.path.join(testkit.tempdir(self), "git.log")
        real = subprocess.run(["sh", "-c", "command -v git"], stdout=subprocess.PIPE, text=True).stdout.strip()
        bin = testkit.tempdir(self)
        write(os.path.join(bin, "git"), f'#!/bin/sh\necho "$@" >> {log}\nexec {real} "$@"\n', 0o755)
        os.environ["PATH"] = bin + os.pathsep + os.environ["PATH"]
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects", "p", "s.jsonl"),
              json.dumps({"type": "user", "cwd": dir}) + "\n")
        stdin = json.dumps({"session_id": "s1", "workspace": {"current_dir": dir, "project_dir": dir}})
        with mock.patch("socket.socket", side_effect=AssertionError("a socket was opened")), \
                mock.patch("subprocess.Popen", wraps=subprocess.Popen) as popen:
            run("attention")
            code, _, err = run("status-line", stdin=stdin)
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(popen.called)
        with open(log) as f:
            ran = f.read()
        for word in ("fetch", "pull", "ls-remote", "remote update"):
            self.assertNotIn(word, ran)


def pre_tool_use(test, stdin):
    """The decision pre-tool-use prints for Claude Code on the tool call `stdin`, "" for none, with
    its reason."""
    code, out, err = run("pre-tool-use", stdin=stdin)
    test.assertEqual((code, err), (0, ""))
    if not out:
        return "", ""
    hook = json.loads(out)["hookSpecificOutput"]
    test.assertEqual(hook["hookEventName"], "PreToolUse")
    return hook["permissionDecision"], hook["permissionDecisionReason"]


def bash(command):
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


class PreToolUse(unittest.TestCase):
    # pre-tool-use runs the Checks a Hook runs that the Config turns on, which are all of them
    # without a key, and only denies: it asks the user nothing (ADR measurement).
    def test_pre_tool_use(self):
        dir = in_repo(self)
        env_file = (
            " is an env file: showing it would put a secret into this session. If it's really "
            "needed, ask the user to look in their own terminal, not with `!`, whose output enters "
            "the session."
        )
        for stdin, want in [
            (bash("git commit --no-verify"), ("deny", (
                "bagheera:no-git-hook-bypass: git commit --no-verify bypasses the Git hooks. If it's "
                "really needed, ask the user to run it themselves with `! <command>`."
            ))),
            (bash("git status; cat .env"),
             ("deny", "bagheera:no-secrets-in-context: .env" + env_file)),
            ('{"tool_name": "Read", "tool_input": {"file_path": "' + dir + '/.env"}}',
             ("deny", "bagheera:no-secrets-in-context: " + dir + "/.env" + env_file)),
            ('{"tool_name": "Edit", "tool_input": {"file_path": "' + dir + '/notes.yml"}}',
             ("", "")),
            (json.dumps({"tool_name": "Write", "tool_input": {
                "file_path": dir + "/a.py", "content": "a" + chr(0x202E)}}),
             ("deny", "bagheera:no-hidden-characters: the Write holds U+202E RIGHT-TO-LEFT "
                      "OVERRIDE at line 1, column 2, which a person can't see in a terminal or a "
                      "diff. If it's meant, write it as an escape, such as \\u202e.")),
            (bash("claude plugin disable bagheera@bunderlog"), ("", "")),
            (bash("git push -f"), ("", "")),
            (bash("git status"), ("", "")),
            ("nope", ("", "")),
            ('{"tool_name": "Bash", "tool_input": {"command": 1}}', ("", "")),
        ]:
            with self.subTest(stdin=stdin):
                self.assertEqual(pre_tool_use(self, stdin), want)

    # A headless session, such as `claude -p` run by a project's own Git hook, has nobody to run a
    # command denied: the reason doesn't send Claude to ask the user.
    def test_a_denial_in_a_headless_session_asks_nobody(self):
        in_repo(self)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}):
            got = pre_tool_use(self, bash("git commit --no-verify"))
        self.assertEqual(got, (
            "deny", "bagheera:no-git-hook-bypass: git commit --no-verify bypasses the Git hooks."
        ))

    # A Check that raises leaves the Checks after it run: a bug in one never lets a Secret through
    # another would stop (ADR checks).
    def test_a_check_that_raises_leaves_the_others(self):
        in_repo(self)
        with mock.patch("bagheera.checks.no_git_hook_bypass", side_effect=KeyError("x")):
            decision, reason = pre_tool_use(self, bash("cat .env"))
        self.assertEqual(decision, "deny")
        self.assertIn("bagheera:no-secrets-in-context: .env is an env file", reason)


def condense_project(test):
    """A project folder, the folder commands run in until the test ends, whose Transcripts, in
    Claude Code's config folder, are the sessions "one" and "two", "two" the newer."""
    commands.env(test)
    config = testkit.tempdir(test)
    os.environ["CLAUDE_CONFIG_DIR"] = config
    project = testkit.tempdir(test)
    commands.chdir(test, project)
    transcripts = os.path.join(config, "projects", re.sub(r"[^A-Za-z0-9]", "-", project))
    for i, id in enumerate(["one", "two"]):
        path = os.path.join(transcripts, id + ".jsonl")
        write(path, '{"type":"user","message":{"content":"prompt of ' + id + " with AKIA"
              + 'IOSFODNN7EXAMPLE"}}\n')
        when = time.time() + (i - 2) * 3600
        os.utime(path, (when, when))
    return project, transcripts


class Condense(unittest.TestCase):
    # condense prints the latest session, the latest few with a summary, the sessions named, or
    # the lines around a moment of one, all masked.
    def test_condense(self):
        _, transcripts = condense_project(self)
        one = (
            "# Session one\n, 0 min, 0 tool calls, 0 failed\nTools: none\n\n"
            "[1] prompt: prompt of one with *****\n"
        )
        two = (
            "# Session two\n, 0 min, 0 tool calls, 0 failed\nTools: none\n\n"
            "[1] prompt: prompt of two with *****\n"
        )
        summary = "\n# Across 2 sessions\n"
        for args, want in [
            ([], two),
            (["--last", "5"], two + "\n" + one + summary),
            (["one"], one),
            ([os.path.join(transcripts, "one.jsonl"), "two"], one + "\n" + two + summary),
            (["two", "--around", "1"], "[1] user: prompt of two with *****\n"),
        ]:
            with self.subTest(args=args):
                self.assertEqual(run("condense", *args), (0, want, ""))
        code, _, err = run("condense", "nope")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("bagheera condense: open "), err)

    # Arguments condense can't read get the usage.
    def test_wrong_arguments(self):
        condense_project(self)
        for args in [["--last"], ["--last", "0"], ["two", "--around", "x"]]:
            with self.subTest(args=args):
                self.assertEqual(run("condense", *args)[0], 2)

    # Without the project's Transcripts, condense says where it looked.
    def test_without_transcripts(self):
        commands.env(self)
        os.environ["CLAUDE_CONFIG_DIR"] = testkit.tempdir(self)
        commands.chdir(self, testkit.tempdir(self))
        code, _, err = run("condense")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("bagheera condense: no sessions of "), err)


class SessionEnd(unittest.TestCase):
    # A session that ends in a repo starts a Session review; a session start while it runs says so,
    # and the prompt after it ends shows its Proposals, once; the user's decision is logged by
    # review-decision. A headless session is shown none.
    def test_session_end(self):
        dir = in_repo(self)
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        bin = testkit.tempdir(self)
        proposal = (
            "# Session review T\n\n## P1 · glossary · add · .about/glossary.md · Order\n\n"
            "After:\n~~~markdown\n**Order**:\nA request to buy.\n~~~\n"
        )
        # The fake review runs until the test has seen it running and lets it go on.
        go = os.path.join(testkit.tempdir(self), "go")
        write(os.path.join(bin, "claude"), (
            f"#!/bin/sh\ncat >/dev/null\nwhile [ ! -e {go} ]; do sleep 0.01; done\n"
            "mkdir -p .about/proposals\nprintf '%s' '"
            + proposal + "' > .about/proposals/T.md\necho 'P1 adds Order.'\n"
        ), 0o755)
        os.environ["PATH"] = bin + os.pathsep + os.environ["PATH"]
        transcript = os.path.join(testkit.tempdir(self), "s.jsonl")
        write(transcript, '{"type":"user","message":{"content":"' + "x" * 3000 + '"}}\n')
        end = json.dumps({"session_id": "s0", "transcript_path": transcript, "cwd": dir})
        self.assertEqual(run("session-end", stdin=end), (0, "", ""))
        # The review starts in a process the Hook detached, a moment after it returns.
        def running():
            code, out, _ = start(self, "s1")
            self.assertEqual(code, 0)
            return out if "still running" in out else ""

        out = testkit.until(running)
        self.assertIn("Session review of an earlier session is still running", out)
        write(go, "")

        def prompt():
            code, out, err = run("user-prompt-submit", stdin='{"session_id":"s1"}')
            self.assertEqual(code, 0, err)
            return out

        shown = testkit.until(prompt)
        self.assertIn('"hookEventName":"UserPromptSubmit"', shown)
        self.assertIn("T P1 glossary add .about/glossary.md: Order", shown)
        self.assertIn(
            "review-decision <review> <id> accepted|accepted-edited|rejected|deferred", shown
        )
        self.assertEqual(prompt(), "")

        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        self.assertNotIn("Session review", start(self)[1])
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        code, out, err = run("review-decision", "T", "P1", "rejected")
        self.assertEqual((code, out), (0, "logged T P1 rejected\n"), err)
        self.assertFalse(os.path.exists(os.path.join(dir, names.PROPOSALS, "T.md")))
        data = os.environ["CLAUDE_PLUGIN_DATA"]
        kept = [
            p for p in os.listdir(os.path.join(data, "session-review"))
            if os.path.exists(os.path.join(data, "session-review", p, "decided", "T.md"))
        ]
        self.assertEqual(len(kept), 1)

        # A Session review's own end starts none. A session start right after it can't tell, as
        # the review's process may not have started yet, so the start itself is what's checked.
        for value, started in [("1", False), ("", True)]:
            with self.subTest(env=value), mock.patch("subprocess.Popen") as popen:
                os.environ[review.ENV] = value
                self.assertEqual(cli.session_end(end, io.StringIO()), 0)
                self.assertEqual(popen.called, started)

    # The Hook returns without reading the Transcript (ADR session-review): Claude Code cancels a
    # SessionEnd Hook still running when it exits. A FIFO no one writes to blocks whoever reads it.
    def test_session_end_never_reads_the_transcript(self):
        dir = in_repo(self)
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        transcript = os.path.join(testkit.tempdir(self), "s.jsonl")
        os.mkfifo(transcript)
        # Lets the detached process that reads it end, once the test is done.
        self.addCleanup(lambda: threading.Thread(
            target=lambda: open(transcript, "w").close(), daemon=True).start())
        end = json.dumps({"session_id": "s0", "transcript_path": transcript, "cwd": dir})
        done = threading.Event()
        threading.Thread(target=lambda: (run("session-end", stdin=end), done.set()),
                         daemon=True).start()
        self.assertTrue(done.wait(5))

    # proposals lists the Proposals still waiting, a line each, for the inbox skill; outside a repo
    # it fails and says why.
    def test_proposals(self):
        dir = in_repo(self)
        write(os.path.join(dir, names.PROPOSALS, "T.md"), (
            "# Session review T\n\n## P1 · inbox · add · .about/inbox.md · Flaky suite\n\n"
            "After:\n~~~markdown\n## Flaky suite\n~~~\n"
        ))
        self.assertEqual(run("proposals"), (0, "T P1 inbox add .about/inbox.md: Flaky suite\n", ""))
        os.environ["CLAUDE_PROJECT_DIR"] = commands.outside_repo(self)
        self.assertEqual(run("proposals"), (
            1, "", "bagheera proposals: " + os.environ["CLAUDE_PROJECT_DIR"] + " is not in a repo\n"
        ))

    # review-decision outside a repo, or of a Proposal there isn't, fails and says why.
    def test_review_decision_fails(self):
        dir = in_repo(self)
        code, _, err = run("review-decision", "T", "P1", "rejected")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("bagheera review-decision: "), err)
        os.environ["CLAUDE_PROJECT_DIR"] = commands.outside_repo(self)
        code, _, err = run("review-decision", "T", "P1", "rejected")
        self.assertEqual((code, err), (
            1, "bagheera review-decision: " + os.environ["CLAUDE_PROJECT_DIR"] + " is not in a repo\n"
        ))
        self.assertTrue(dir)


    # A session running an older version than the one installed for the project is told, once,
    # to have the user restart, at its next prompt: no session start runs for it again.
    def test_prompt_names_a_newer_install(self):
        dir = in_repo(self)
        write(
            os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "plugins", "installed_plugins.json"),
            json.dumps({"plugins": {names.PLUGIN_ID: [
                {"scope": "local", "projectPath": dir, "version": "99.0.0"}
            ]}}),
        )

        def prompt():
            code, out, err = run("user-prompt-submit", stdin='{"session_id":"s1"}')
            self.assertEqual((code, err), (0, ""))
            return out

        out = prompt()
        self.assertIn('"hookEventName":"UserPromptSubmit"', out)
        self.assertIn("but 99.0.0 is installed for this project: tell the user to restart", out)
        self.assertNotIn("99.0.0", prompt())

if __name__ == "__main__":
    unittest.main()
