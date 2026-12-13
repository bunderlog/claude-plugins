import dataclasses
import json
import os
import re
import subprocess
import time
import unicodedata
import unittest
from unittest import mock

from bagheera import binlink, names, statusline
from bagheera.statusline import Input, Layout, Thresholds, default
from tests import testkit
from tests.bagheera import commands

PLUGIN_ID = names.PLUGIN_ID
ON = '{"enabledPlugins": {"' + PLUGIN_ID + '": true}}'
THEIRS = '{"statusLine": {"type": "command", "command": "their-line"}}'
# The plugin's folder in this repo, where the code under test runs from.
PLUGIN = os.path.realpath(
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "plugins", "bagheera")
)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def contents(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        return ""


def status_line(path):
    """The command of the statusLine in the settings file at `path`, or "" for none."""
    text = contents(path)
    if not text:
        return ""
    line = json.loads(text).get("statusLine")
    return line["command"] if line else ""


class Ours(unittest.TestCase):
    # The command the person sets runs the plugin through the link, marked as the plugin's, and a
    # statusLine with that mark is told from the person's own.
    def test_command_and_ours(self):
        cmd = statusline.command("/data/bagheera")
        self.assertEqual(cmd, "python3 -E -s '/data/bagheera/scripts/run.py' status-line " + names.MARKER)
        self.assertTrue(statusline.ours({"type": "command", "command": cmd}))
        self.assertFalse(statusline.ours({"type": "command", "command": "my-line"}))
        self.assertFalse(statusline.ours("nope"))


class Link(unittest.TestCase):
    # The link points at the plugin's folder of the version running, and replaces one to another
    # version, or to the Go binary, in place.
    def test_point(self):
        data = testkit.tempdir(self)
        path = os.path.join(data, "bagheera")
        os.symlink("/old/baloo_0.25.1_linux_amd64", path)
        self.assertEqual(binlink.point(data), path)
        self.assertEqual(os.readlink(path), PLUGIN)
        self.assertEqual(binlink.point(data), path)
        self.assertEqual(os.listdir(data), ["bagheera"])
        self.assertTrue(os.path.isfile(os.path.join(path, ".claude-plugin", "plugin.json")))

    def test_no_data(self):
        with self.assertRaises(OSError) as caught:
            binlink.point("")
        self.assertEqual(str(caught.exception), "CLAUDE_PLUGIN_DATA is not set")


_COLORS = re.compile(r"\x1b\[[0-9;]*m")


def plain(s):
    """`s` without its colors."""
    return _COLORS.sub("", s)


def parse(text):
    return Input.parse(json.loads(text))


def at(day, hour, minute):
    """The epoch seconds of a local time on 2026-09-24, or the day after for a `day` of 25."""
    return int(time.mktime((2026, 9, day, hour, minute, 0, 0, 0, -1)))


def usage(extra=""):
    """An Input with every Usage figure, and `extra` fields."""
    return parse(
        '{"context_window": {"used_percentage": 12}, "rate_limits": {'
        f'"five_hour": {{"used_percentage": 55, "resets_at": {at(24, 14, 0)}}},'
        f'"seven_day": {{"used_percentage": 81}}}}{extra}}}'
    )


MODEL = ', "model": {"display_name": "Opus 5.5"}, "effort": {"level": "high"}'


GREY, YELLOW, RED = "\x1b[90m", "\x1b[33m", "\x1b[31m"
CYAN, BLUE = "\x1b[96m", "\x1b[38;2;177;185;249m"


class Render(unittest.TestCase):
    # Each part is its icon and its number, grey, then yellow and red from its thresholds, the
    # icon and the number together.
    def test_used(self):
        th = Thresholds(50, 80)
        for percent, want in [(34.6, "▤ 35%"), (150, "▤ 100%"), (-3, "▤ 0%"), (12.5, "▤ 13%")]:
            self.assertEqual(plain(statusline._used("context", percent, th)), want)
        for percent, color in [(49, GREY), (50, YELLOW), (80, RED)]:
            self.assertTrue(statusline._used("context", percent, th).startswith(color), percent)

    # The context is yellow from 150K tokens and red from 200K, whatever the window, so its
    # percentage doesn't decide; its tokens grey.
    def test_context_colors(self):
        for tokens, color in [(149999, GREY), (150000, YELLOW), (199999, YELLOW), (200000, RED)]:
            for used in ("15", "37", "50"):
                got = default().render(parse(
                    '{"context_window": {"used_percentage": %s, "total_input_tokens": %d}}'
                    % (used, tokens)), "", 120)
                self.assertIn(color + "▤ " + used + "%", got, (used, tokens))
        self.assertIn(GREY + "▤ 0%", default().render(parse('{"context_window": {}}'), "", 120))
        got = default().render(
            parse('{"context_window": {"used_percentage": 22, "total_input_tokens": 220000}}'), "", 120
        )
        self.assertIn(RED + "▤ 22%\x1b[00m " + GREY + "220K", got)

    # The 7-day limit shows the weekday it resets on, and drops it with the 5-hour reset time when
    # narrow.
    def test_reset_day(self):
        in_ = parse(
            '{"rate_limits": {"five_hour": {"used_percentage": 55, "resets_at": %d},'
            '"seven_day": {"used_percentage": 81, "resets_at": %d}}}'
            % (at(24, 14, 0), at(28, 9, 30))
        )
        got = plain(default().render(in_, "", 120))
        self.assertTrue(got.endswith("◷ 55% 14:00 · ◷ 81% Mon"), got)
        in_.model = "Opus 5.5"
        self.assertNotIn("Mon", plain(default().render(in_, "feature-branch-x", 44)))

    # The reset time shows alone, even past midnight.
    def test_reset_time(self):
        self.assertEqual(statusline._reset_time(float(at(24, 14, 5))), "14:05")
        self.assertEqual(statusline._reset_time(float(at(25, 1, 0))), "01:00")

    # The parts are centered, three spaces apart, and the model and its effort are flush right,
    # all grey while nothing is past a threshold.
    def test_layout(self):
        line = plain(default().render(usage(), "main", 200))
        self.assertTrue(line.startswith("main   "), line)
        self.assertIn("▤ 12% · ◷ 55% 14:00 · ◷ 81%", line)
        self.assertTrue(line.endswith("◷ 81%"), line)
        mid = len(line) - line.index("▤")
        self.assertEqual(line.index("▤"), (196 - mid) // 2, "centered")

        colored = default().render(usage(MODEL), "main", 200)
        line = plain(colored)
        self.assertRegex(line, r"81% {3,}Opus 5\.5 high$")
        self.assertEqual(len(line), 196)
        self.assertTrue(colored.endswith(GREY + "Opus 5.5 high\x1b[00m"), colored)
        got = plain(default().render(parse('{"model": {"display_name": "Opus 5.5"}}'), "", 120))
        self.assertTrue(got.endswith("   Opus 5.5"), got)

    # The project's folder comes before the branch, so it's clear which project a terminal shows:
    # the one Claude Code runs in, not the folder a command moved to; the folder light cyan and the
    # branch light blue.
    def test_folder(self):
        in_ = parse('{"workspace": {"current_dir": "/w/shop/apps/web", "project_dir": "/w/shop"}}')
        colored = default().render(in_, "main", 120)
        self.assertTrue(plain(colored).startswith("shop main"), plain(colored))
        self.assertIn(CYAN + "shop\x1b[00m " + BLUE + "main\x1b[00m", colored)
        in_ = parse('{"workspace": {"current_dir": "/w/notes"}}')
        self.assertEqual(plain(default().render(in_, "", 120)).strip(), "notes")

    # When narrow, the line drops the details, then the model; no bar shows at any width.
    def test_narrow(self):
        in_ = usage(MODEL)
        for columns, want, suffix in [
            (54, "▤ 12% · ◷ 55% 14:00", False),
            (53, "◷ 55% · ◷ 81%   Opus 5.5 high", True),
            (48, "◷ 55% · ◷ 81%   Opus 5.5 high", True),
            (47, "◷ 55% · ◷ 81%", True),
        ]:
            line = plain(default().render(in_, "main", columns))
            if suffix:
                self.assertTrue(line.endswith(want), (columns, line))
            else:
                self.assertIn(want, line, columns)
            self.assertNotRegex(line, "[█░]")

    # The figures never overlap the branch: where nothing else is left to drop, they go; and the
    # line shows nothing it isn't given.
    def test_bounds(self):
        got = plain(default().render(usage(), "a-very-long-branch-name-that-fills-the-line", 20))
        self.assertEqual(got, "a-very-long-branch-name-that-fills-the-line")
        self.assertEqual(default().render(Input(), "", 120).strip(), "")
        self.assertLessEqual(statusline._visible(default().render(usage(), "", 120)), 116)

    # A wide character, such as a CJK one in the folder's name, takes two columns, and the line
    # still fits.
    def test_wide(self):
        def columns(s):
            return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in plain(s))

        in_ = usage(MODEL)
        in_.project_dir = "/w/" + "项" * 19
        for width in (80, 120):
            line = default().render(in_, "main", width)
            self.assertLessEqual(columns(line), width - 4, (width, plain(line)))
        self.assertIn("项" * 19, plain(default().render(in_, "main", 200)))

    # Before the first reply the context shows 0%.
    def test_empty_context(self):
        for window in [
            "{}",
            '{"used_percentage": null}',
            '{"used_percentage": 0, "total_input_tokens": 0}',
        ]:
            got = plain(default().render(parse('{"context_window": ' + window + "}"), "", 120))
            self.assertEqual(got.strip(), "▤ 0%", window)

    # The context's tokens follow its percentage, rounded to thousands.
    def test_tokens(self):
        for tokens, want in [
            ("120400", "60% 120K"),
            ("199600", "60% 200K"),
            ("400", "60% 0K"),
        ]:
            got = plain(
                default().render(
                    parse(
                        '{"context_window": {"used_percentage": 60, "total_input_tokens": '
                        + tokens
                        + "}}"
                    ),
                    "",
                    120,
                )
            )
            self.assertTrue(got.endswith(want), got)

    # A field of the wrong type is left out, as Go's decoder left it, and the rest still shows.
    def test_wrong_types(self):
        got = plain(
            default().render(
                parse(
                    '{"context_window": {"used_percentage": "12"}, "model": {"display_name": 5},'
                    '"rate_limits": {"five_hour": {"used_percentage": 55, "resets_at": true}}}'
                ),
                "",
                120,
            )
        )
        self.assertEqual(got.strip(), "▤ 0% · ◷ 55%")
        self.assertEqual(default().render(Input.parse([1, 2]), "", 120).strip(), "")


class Marks(unittest.TestCase):
    # How many sessions wait and how many projects need attention show in yellow before the model,
    # each only when it isn't 0, naming no project; they stay when the model goes (PRD visibility).
    def test_marks(self):
        in_ = usage(MODEL)
        colored = default().render(in_, "main", 120, statusline.Marks(waiting=3, attention=2))
        self.assertTrue(plain(colored).endswith("⧗ 3 · ⚑ 2 · Opus 5.5 high"), plain(colored))
        self.assertIn(YELLOW + "⧗ 3", colored)
        self.assertIn(YELLOW + "⚑ 2", colored)
        self.assertTrue(plain(default().render(in_, "main", 120, statusline.Marks(attention=2))).endswith("   ⚑ 2 · Opus 5.5 high"))
        line = plain(default().render(in_, "main", 120))
        self.assertNotIn("⧗", line)
        self.assertNotIn("⚑", line)
        narrow = plain(default().render(in_, "main", 52, statusline.Marks(waiting=3, attention=2)))
        self.assertTrue(narrow.endswith("⧗ 3 · ⚑ 2"), narrow)
        self.assertNotIn("Opus", narrow)

    # With nothing past a threshold and nothing waiting, every part of the line is grey.
    def test_all_grey(self):
        in_ = parse('{"context_window": {"used_percentage": 12}, "rate_limits": {'
                    '"five_hour": {"used_percentage": 30}, "seven_day": {"used_percentage": 40}}'
                    + MODEL + "}")
        colored = default().render(in_, "main", 120)
        self.assertNotIn(YELLOW, colored)
        self.assertNotIn(RED, colored)


class Work(unittest.TestCase):
    """The branch and what the clone hasn't committed or pushed, beside it (PRD status-line)."""

    def setUp(self):
        commands.patient_git(self)

    def repo(self):
        dir = testkit.repo(self)
        testkit.git(dir, "commit", "-q", "--allow-empty", "-m", "a")
        return dir

    # Each entry git status lists counts once: a file staged and changed again, and an untracked
    # folder of three files, are one each.
    def test_changed(self):
        dir = self.repo()
        self.assertEqual(statusline.work(dir, ""), statusline.Work("main", 0, 0))
        for name in ("a", "b"):
            write(os.path.join(dir, name), "1\n")
        testkit.git(dir, "add", "a", "b")
        testkit.git(dir, "commit", "-q", "-m", "files")
        write(os.path.join(dir, "a"), "2\n")
        testkit.git(dir, "add", "a")
        write(os.path.join(dir, "a"), "3\n")
        write(os.path.join(dir, "b"), "2\n")
        for name in ("x", "y", "z"):
            write(os.path.join(dir, "new", name), "\n")
        self.assertEqual(statusline.work(dir, "").changed, 3)

    # Commits not on the upstream, or without one, or on a detached HEAD, not on origin/HEAD;
    # with neither, none.
    def test_ahead(self):
        origin = self.repo()
        dir = os.path.join(testkit.tempdir(self), "clone")
        testkit.git(origin, "clone", "-q", origin, dir)
        for m in ("b", "c"):
            testkit.git(dir, "commit", "-q", "--allow-empty", "-m", m)
        self.assertEqual(statusline.work(dir, "").ahead, 2)
        testkit.git(dir, "checkout", "-q", "-b", "side")
        self.assertEqual(statusline.work(dir, "").ahead, 2)
        testkit.git(dir, "checkout", "-q", "--detach")
        got = statusline.work(dir, "")
        self.assertEqual(got.ahead, 2)
        self.assertEqual(got.branch, testkit.git(dir, "rev-parse", "--short", "HEAD").strip())
        alone = self.repo()
        testkit.git(alone, "commit", "-q", "--allow-empty", "-m", "b")
        self.assertEqual(statusline.work(alone, "").ahead, 0)

    # A file name git prints in bytes that aren't UTF-8 still counts, and the line still draws.
    def test_not_utf8(self):
        dir = self.repo()
        testkit.git(dir, "config", "core.quotepath", "false")
        try:
            with open(os.path.join(os.fsencode(dir), b"\xff\xfe"), "wb") as f:
                f.write(b"\n")
        except OSError:
            # macOS's file systems refuse a name that isn't UTF-8, so git never prints one there.
            self.skipTest("the file system takes only UTF-8 names")
        self.assertEqual(statusline.work(dir, ""), statusline.Work("main", 1, 0))

    # Outside a repo there is no branch and nothing to count, and the line shows no ± or ↑.
    def test_outside(self):
        commands.env(self)
        folder = testkit.tempdir(self)
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": os.path.dirname(folder)}):
            got = statusline.work(folder, "")
        self.assertEqual(got, statusline.Work())
        line = plain(default().render(usage(), got.branch, 120,
                                      statusline.Marks(changed=got.changed, ahead=got.ahead)))
        self.assertNotIn("±", line)
        self.assertNotIn("↑", line)

    # A git slower than the line waits for gives what the last draw got in that folder, or
    # nothing on the first; the line waits for it no longer than its wait, and kills it.
    def test_slow(self):
        dir = self.repo()
        data = testkit.tempdir(self)
        write(os.path.join(dir, "a"), "\n")
        self.assertEqual(statusline.work(dir, data), statusline.Work("main", 1, 0))
        write(os.path.join(dir, "b"), "\n")
        with commands.fake_git({}) as started, \
                mock.patch.object(statusline, "_refresh") as refresh:
            self.assertEqual(statusline.work(dir, data, 0.15), statusline.Work("main", 1, 0))
            self.assertEqual(statusline.work(dir, testkit.tempdir(self), 0.15), statusline.Work())
            self.assertEqual(refresh.call_count, 2)
        self.assertEqual(len(started), 10)
        for git in started:
            self.assertTrue(git.killed)
            self.assertLessEqual(max(git.timeouts), 0.15)

    # A git always slower than the line waits for still shows what finished in time, the branch,
    # and a git run in the background with no such wait keeps the counts for the next draw (PRD
    # status-line).
    def test_always_slow(self):
        dir = self.repo()
        data = testkit.tempdir(self)
        write(os.path.join(dir, "a"), "\n")
        status_slow = {"branch": "main\n", "rev-parse": "abc1234\n", "rev-list": "0\n"}
        with commands.fake_git(status_slow), \
                mock.patch.object(statusline, "_refresh") as refresh:
            self.assertEqual(statusline.work(dir, data), statusline.Work("main", 0, 0))
            refresh.assert_called_once_with(dir, data)
        statusline.refresh(dir, data)  # what the background run does, with a real git
        with commands.fake_git(status_slow), mock.patch.object(statusline, "_refresh"):
            self.assertEqual(statusline.work(dir, data), statusline.Work("main", 1, 0))

    # The background git is started once at a time for a folder, and runs the line's own code.
    def test_refresh_started(self):
        data = testkit.tempdir(self)
        with mock.patch.object(statusline.subprocess, "Popen") as popen:
            statusline._refresh("/w/shop", data)
            statusline._refresh("/w/shop", data)
            self.assertEqual(popen.call_count, 1)
            args = popen.call_args[0][0]
            self.assertEqual(args[-2:], ["/w/shop", data])
            statusline.refresh_done("/w/shop", data)
            statusline._refresh("/w/shop", data)
            self.assertEqual(popen.call_count, 2)

    def test_refresh_runs_no_code_of_the_folder_it_starts_in(self):
        data, project = testkit.tempdir(self), testkit.tempdir(self)
        ran = os.path.join(project, "ran")
        with open(os.path.join(project, "json.py"), "w", encoding="utf-8") as f:
            f.write(f"open({ran!r}, 'w').close()\n")
        with mock.patch.object(statusline.subprocess, "Popen") as popen:
            statusline._refresh(project, data)
        subprocess.run(popen.call_args[0][0], cwd=project, check=True)
        self.assertFalse(os.path.exists(ran))

    # They show grey one space after the branch, and stay when the details and the model go.
    def test_shown(self):
        in_ = usage(MODEL)
        colored = default().render(in_, "main", 120, statusline.Marks(changed=3, ahead=2))
        self.assertTrue(plain(colored).startswith("main ±3 ↑2   "), plain(colored))
        self.assertIn(BLUE + "main\x1b[00m " + GREY + "±3\x1b[00m " + GREY + "↑2", colored)
        narrow = plain(default().render(in_, "main", 50, statusline.Marks(changed=3, ahead=2)))
        self.assertTrue(narrow.startswith("main ±3 ↑2"), narrow)
        self.assertNotIn("Opus", narrow)


class Restart(unittest.TestCase):
    # A session shows the version a restart runs, yellow, while it started on an older one than
    # Claude Code records as installed for its project, even once a later session started on the
    # newer one (PRD status-line).
    def test_restart(self):
        dir = commands.in_repo(self)
        data = os.environ["CLAUDE_PLUGIN_DATA"]
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "plugins", "installed_plugins.json"),
              json.dumps({"plugins": {names.PLUGIN_ID: [
                  {"scope": "project", "projectPath": dir, "version": "0.52.0"}]}}))
        statusline.record(data, "old", "0.51.1")
        statusline.record(data, "new", "0.52.0")
        self.assertEqual(statusline.restart(data, "old", dir), "0.52")
        self.assertEqual(statusline.restart(data, "new", dir), "")
        self.assertEqual(statusline.restart(data, "unknown", dir), "")
        # A patch Release shows its patch, as the 0 of a minor one doesn't.
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "plugins", "installed_plugins.json"),
              json.dumps({"plugins": {names.PLUGIN_ID: [
                  {"scope": "project", "projectPath": dir, "version": "0.52.2"}]}}))
        self.assertEqual(statusline.restart(data, "new", dir), "0.52.2")
        colored = default().render(usage(MODEL), "main", 120, statusline.Marks(attention=1, restart="0.52"))
        self.assertTrue(plain(colored).endswith("⚑ 1 · ⇡ 0.52 · Opus 5.5 high"), plain(colored))
        self.assertIn(YELLOW + "⇡ 0.52", colored)

    # Session start keeps the version the session runs, the plugin's manifest's.
    def test_recorded(self):
        commands.in_repo(self)
        commands.run("session-start", stdin=json.dumps({"session_id": "s1"}))
        with open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")) as f:
            manifest = json.load(f)["version"]
        with open(os.path.join(os.environ["CLAUDE_PLUGIN_DATA"], statusline.SESSIONS, "s1")) as f:
            self.assertEqual(f.read(), manifest)


class Update(unittest.TestCase):
    def marketplace(self, version, source: object = "./plugins/bagheera"):
        """Claude Code's clone of the marketplace, its bagheera at `version`, listed with `source`."""
        clone = testkit.tempdir(self)
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "plugins", "known_marketplaces.json"),
              json.dumps({names.MARKETPLACE: {"installLocation": clone}}))
        write(os.path.join(clone, ".claude-plugin", "marketplace.json"),
              json.dumps({"plugins": [{"name": "bagheera", "source": source}]}))
        write(os.path.join(clone, "plugins", "bagheera", ".claude-plugin", "plugin.json"),
              json.dumps({"version": version}))

    # The line shows the version in Claude Code's clone of the marketplace, yellow, where it is newer
    # than the one installed for the project; none where it isn't, or where the clone can't be read
    # (PRD status-line).
    def test_update(self):
        dir = commands.in_repo(self)
        write(os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "plugins", "installed_plugins.json"),
              json.dumps({"plugins": {names.PLUGIN_ID: [
                  {"scope": "project", "projectPath": dir, "version": "0.71.0"}]}}))
        self.assertEqual(statusline.update(dir), "")
        self.marketplace("0.72.1")
        self.assertEqual(statusline.update(dir), "0.72.1")
        self.marketplace("0.72.0")
        self.assertEqual(statusline.update(dir), "0.72")
        self.marketplace("0.71.0")
        self.assertEqual(statusline.update(dir), "")
        self.marketplace("0.72.1", source={"source": "github", "repo": "bunderlog/claude-plugins"})
        self.assertEqual(statusline.update(dir), "")
        colored = default().render(usage(MODEL), "main", 120,
                                   statusline.Marks(restart="0.71", update="0.72"))
        self.assertTrue(plain(colored).endswith("⇡ 0.71 · ⤓ 0.72 · Opus 5.5 high"), plain(colored))
        self.assertIn(YELLOW + "⤓ 0.72", colored)


class Limits(unittest.TestCase):
    NOW = at(24, 14, 0)
    FIVE, SEVEN = NOW + 3 * 3600, NOW + 4 * 86400

    def setUp(self):
        patcher = mock.patch.object(statusline, "now", lambda: float(self.NOW))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.data = testkit.tempdir(self)

    def shown(self, limits):
        """The 5-hour and 7-day figures a session given the `limits` shows, as text."""
        in_ = parse('{"rate_limits": ' + json.dumps(limits) + "}")
        statusline.limits(in_, self.data)
        return plain(Layout(["5h", "7d"], default().thresholds).render(in_, "", 120)).strip()

    def limit(self, used, resets):
        return {"used_percentage": used, "resets_at": resets}

    # A session given no limits, or older ones, shows the latest another session was given in the
    # same windows (PRD status-line).
    def test_latest(self):
        self.assertEqual(self.shown({}), "")
        both = {"five_hour": self.limit(3, self.FIVE), "seven_day": self.limit(81, self.SEVEN)}
        self.assertEqual(self.shown(both), "◷ 3% 17:00 · ◷ 81% Mon")
        self.assertEqual(self.shown({}), "◷ 3% 17:00 · ◷ 81% Mon")
        self.assertEqual(self.shown({"seven_day": self.limit(80, self.SEVEN)}), "◷ 3% 17:00 · ◷ 81% Mon")
        self.assertEqual(self.shown({"five_hour": self.limit(5, self.FIVE)}), "◷ 5% 17:00 · ◷ 81% Mon")
        self.assertEqual(self.shown({}), "◷ 5% 17:00 · ◷ 81% Mon")

    # Once a limit resets, the session given the new window's shows it, lower as it is, and a
    # limit whose reset has passed shows in none (PRD status-line).
    def test_reset(self):
        self.shown({"five_hour": self.limit(90, self.NOW - 60), "seven_day": self.limit(81, self.SEVEN)})
        self.assertEqual(self.shown({}), "◷ 81% Mon")
        self.shown({"five_hour": self.limit(3, self.NOW + 60)})
        self.NOW += 120
        self.assertEqual(self.shown({"five_hour": self.limit(3, self.NOW - 60)}), "◷ 81% Mon")
        self.assertEqual(self.shown({"five_hour": self.limit(4, self.FIVE)}), "◷ 4% 17:00 · ◷ 81% Mon")


class Fits(unittest.TestCase):
    # In 120 columns, with everything, the line shows every part with its details and the model;
    # where nothing else is left to drop, the folder's name is cut short.
    def test_all_in_120(self):
        in_ = usage(MODEL + ', "workspace": {"project_dir": "/w/claude-plugins"}')
        marks = statusline.Marks(changed=5, ahead=2, waiting=3, attention=2, restart="0.54",
                                 update="0.55")
        line = plain(default().render(in_, "main", 120, marks))
        for want in ("claude-plugins main ±5 ↑2", "▤ 12%", "◷ 55% 14:00",
                     "⧗ 3 · ⚑ 2 · ⇡ 0.54 · ⤓ 0.55 · Opus 5.5 high"):
            self.assertIn(want, line)
        # Every mark at once, ⤓ too, is wider than 44 columns leave: it fits in 60.
        no_update = dataclasses.replace(marks, update="")
        for columns, m, end in ((44, no_update, "⇡ 0.54"), (60, marks, "⇡ 0.54 · ⤓ 0.55")):
            narrow = plain(default().render(in_, "main", columns, m))
            self.assertLessEqual(len(narrow), columns - 4, narrow)
            self.assertIn("main ±5 ↑2", narrow)
            self.assertTrue(narrow.endswith("⧗ 3 · ⚑ 2 · " + end), narrow)
        self.assertIn("…", plain(default().render(in_, "main", 44, no_update)))


class Cache(unittest.TestCase):
    START = at(24, 14, 0)

    def cached(self, fields):
        """The Input with a prompt cache of `fields`, the clock stopped at START."""
        patcher = mock.patch.object(statusline, "now", lambda: float(self.START))
        patcher.start()
        self.addCleanup(patcher.stop)
        return parse(
            '{"context_window": {"used_percentage": 12}, "prompt_cache": {"caching_observed": true, '
            + fields
            + '}, "rate_limits": {"five_hour": {"used_percentage": 55}}}'
        )

    # The cache's part, after the 7-day limit, shows the minutes until the cache goes cold,
    # rounded up: grey, then yellow below 40% of its lifetime left and red below 20%.
    def test_cache(self):
        warm = '"warm": true, "ttl": "5m", "expires_at": ' + str(self.START + 221)
        for fields, want in [
            (warm, "▤ 12% · ◷ 55% · ↻ 4m"),
            (warm + ', "recache_tokens_if_cold": 45000', "↻ 4m"),
            ('"warm": true, "ttl": "1h", "expires_at": ' + str(self.START + 3600), "↻ 60m"),
            ('"warm": true, "ttl": "2h", "expires_at": ' + str(self.START + 30), "↻ 1m"),
        ]:
            got = plain(default().render(self.cached(fields), "", 120))
            self.assertIn(want, got, fields)
            self.assertNotIn("45K", got)
        for left, color in [(120, GREY), (118, YELLOW), (61, YELLOW), (58, RED)]:
            got = default().render(
                self.cached('"warm": true, "ttl": "5m", "expires_at": ' + str(self.START + left)),
                "",
                120,
            )
            self.assertIn(color + "↻ ", got, left)

    # A cold cache says so in red; with caching off there is no cache part.
    def test_cold(self):
        for fields in [
            '"warm": false, "expires_at": null, "recache_tokens_if_cold": 151200',
            '"warm": true, "expires_at": ' + str(self.START),
        ]:
            got = default().render(self.cached(fields), "", 120)
            self.assertIn(RED + "↻ cold", got, fields)
        off = parse('{"prompt_cache": {"caching_observed": false, "warm": false}}')
        self.assertEqual(default().render(off, "", 120).strip(), "")

    # Without the context, the cache's part shows its size, the context's tokens, after its
    # minutes or cold.
    def test_size(self):
        no_context = Layout(["cache", "5h"], default().thresholds)
        for fields, want in [
            (
                '"warm": true, "ttl": "5m", "expires_at": '
                + str(self.START + 221)
                + ', "recache_tokens_if_cold": 45000',
                "↻ 4m 45K · ◷ 55%",
            ),
            ('"warm": false, "recache_tokens_if_cold": 151200', "↻ cold 151K · ◷ 55%"),
            ('"warm": false, "recache_tokens_if_cold": null', "↻ cold · ◷ 55%"),
        ]:
            got = plain(no_context.render(self.cached(fields), "", 120)).strip()
            self.assertTrue(got.startswith(want), (fields, got))


class Defaults(unittest.TestCase):
    def test_default(self):
        layout = default()
        self.assertEqual(layout.bars, ["context", "5h", "7d", "cache"])
        self.assertEqual(layout.thresholds["cache"], Thresholds(40, 20))
        layout.bars.append("x")
        layout.thresholds["cache"].red = 1
        self.assertEqual(default().bars, ["context", "5h", "7d", "cache"])
        self.assertEqual(default().thresholds["cache"], Thresholds(40, 20))

    def test_ordered(self):
        self.assertTrue(statusline.ordered("context", Thresholds(15, 20)))
        self.assertFalse(statusline.ordered("context", Thresholds(20, 15)))
        self.assertTrue(statusline.ordered("cache", Thresholds(40, 20)))
        self.assertFalse(statusline.ordered("cache", Thresholds(20, 40)))


class Branch(unittest.TestCase):
    def setUp(self):
        commands.patient_git(self)

    def test_branch(self):
        folder = testkit.tempdir(self)
        with mock.patch.dict(
            os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        ):
            if statusline.work(folder, "").branch:
                self.skipTest("the temporary folder is inside a repo")
            testkit.git(folder, "init", "-q", "-b", "work")
            self.assertEqual(statusline.work(folder, "").branch, "work")
            testkit.git(
                folder, "-c", "user.name=t", "-c", "user.email=t@example.com",
                "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x",
            )
            self.assertEqual(statusline.work(folder, "").branch, "work")
            testkit.git(folder, "checkout", "-q", "--detach")
            commit = testkit.git(folder, "rev-parse", "--short", "HEAD").strip()
            self.assertEqual(statusline.work(folder, "").branch, commit)
        self.assertEqual(statusline.work("", "").branch, "")


if __name__ == "__main__":
    unittest.main()
