import hashlib
import io
import json
import os
import platform
import subprocess
import tarfile
import time
import unittest
from unittest import mock

from bagheera import names, setup, version
from tests import testkit
from tests.bagheera import commands
from tests.bagheera.commands import in_repo, read, run, start, write

# A stand-in for hathi on the PATH: its version, its hook scripts and its default types.
FAKE_HATHI = """#!/bin/sh
case "$1 $2" in
  "version "*) echo 1.2.0 ;;
  "hooks print") printf '#!/bin/sh\\nexec hathi check %s "$@"\\n' "$3" ;;
  "config --default") printf 'conventional-commits:\\n  # The types\\n  types: [feat, fix]\\n' ;;
esac
"""
HOOKS = ["commit-msg", "pre-commit", "pre-push"]
# A stand-in that appends its folder and arguments to the file it names, then runs `then`.
STAND_IN = """#!/bin/sh
printf '%s %s\\n' "$(pwd -P)" "$*" >> '{log}'
{then}
"""
# What the stand-in npm does after recording, as husky's prepare script does.
NPM_OK = "git config core.hooksPath .husky/_"


def tree(dir):
    """Every file under `dir` but .git/, by its path from `dir`, with its content."""
    got = {}
    for folder, dirs, files in os.walk(dir):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(folder, name)
            got[os.path.relpath(path, dir)] = read(path)
    return got


class Setup(unittest.TestCase):
    def setUp(self):
        self.dir = in_repo(self)
        self.bin = testkit.tempdir(self)
        self.logs = testkit.tempdir(self)
        write(os.path.join(self.bin, "hathi"), FAKE_HATHI, 0o755)
        self.stand_in("claude")
        self.stand_in("mise", "exit 1")
        self.stand_in("npm", NPM_OK)
        os.environ["PATH"] = self.bin + os.pathsep + "/usr/bin:/bin"
        # A home of the test's own, and hathi's Releases out of reach, so no test writes the
        # person's ~/.local/bin or reaches GitHub; release() puts a stand-in Release there.
        os.environ["HOME"] = testkit.tempdir(self)
        self.releases = testkit.tempdir(self)
        patcher = mock.patch.object(setup, "RELEASE", "file://" + self.releases + "/latest.json")
        patcher.start()
        self.addCleanup(patcher.stop)

    def stand_in(self, name, then="exit 0"):
        """Puts a stand-in `name` on the PATH, which records each run for `calls`; `then` is the
        sh it runs after."""
        log = os.path.join(self.logs, name)
        write(os.path.join(self.bin, name), STAND_IN.format(log=log, then=then), 0o755)

    def release(self, sums=None, system=None):
        """Serves a stand-in for hathi's latest GitHub Release, v1.4.0, with an archive for
        `system`, by default this machine's, holding a hathi of that version, and `sums` as its
        SHA256SUMS, by default the archive's own."""
        binary = FAKE_HATHI.replace("echo 1.2.0", "echo 1.4.0").encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            info = tarfile.TarInfo("hathi")
            info.size, info.mode = len(binary), 0o755
            tar.addfile(info, io.BytesIO(binary))
        system = system or (setup.SYSTEMS[platform.system()] + "_"
                            + setup.ARCHES[platform.machine().lower()])
        name = f"hathi_1.4.0_{system}.tar.gz"
        archive = buf.getvalue()
        if sums is None:
            sums = f"{hashlib.sha256(archive).hexdigest()}  {name}\n"
        with open(os.path.join(self.releases, name), "wb") as f:
            f.write(archive)
        write(os.path.join(self.releases, "SHA256SUMS"), sums)
        write(os.path.join(self.releases, "latest.json"), json.dumps({
            "tag_name": "v1.4.0",
            "assets": [{"name": n, "browser_download_url": f"file://{self.releases}/{n}"}
                       for n in [name, "SHA256SUMS"]],
        }))

    def local_bin(self):
        return os.path.join(os.environ["HOME"], ".local", "bin")

    def calls(self, name):
        """Each run of the stand-in `name` so far: the folder it ran in and its arguments."""
        return read(os.path.join(self.logs, name)).splitlines()

    def path(self, rel):
        return os.path.join(self.dir, rel)

    def setup(self, *args):
        code, out, err = run("setup", *args)
        self.assertEqual((code, err), (0, ""), out)
        return out

    def set_up_elsewhere(self):
        """Another project of the machine's, turning baloo on but lacking every other item."""
        other = testkit.repo(self)
        write(os.path.join(other, names.PROJECT_SETTINGS),
              json.dumps({"enabledPlugins": {p: True for p in setup.PLUGINS}}))
        return other

    def settings(self):
        return json.loads(read(self.path(names.PROJECT_SETTINGS)))

    # In a new repo with only a README, setup with hathi added leaves every item of PRD
    # project-setup's list but the ADR, and setup.needs, the ADR written, names none missing.
    def test_new_repo(self):
        write(self.path("README.md"), "# App\n")
        out = self.setup("--hathi")
        s = self.settings()
        self.assertEqual(s["extraKnownMarketplaces"]["bunderlog"]["source"],
                         {"source": "github", "repo": "bunderlog/claude-plugins"})
        self.assertEqual(s["enabledPlugins"], {"baloo@bunderlog": True, "louie@bunderlog": True})
        self.assertIs(s["enableWorkflows"], True)
        self.assertEqual(s["attribution"], {"commit": "", "pr": ""})
        self.assertIn("Read(**/.env)", s["permissions"]["deny"])
        self.assertIn("Read(~/.aws/credentials)", s["permissions"]["deny"])
        self.assertEqual(len(s["permissions"]["deny"]), 14)
        self.assertIn("@.hathi.yml", read(self.path("CLAUDE.md")))
        self.assertIn("conventional-commits:\n  types: [feat, fix]\n",
                      read(self.path(".hathi.yml")))
        for hook in HOOKS:
            path = self.path(os.path.join(".githooks", hook))
            self.assertEqual(read(path), f'#!/bin/sh\nexec hathi check {hook} "$@"\n')
            self.assertTrue(os.access(path, os.X_OK))
        readme = read(self.path("README.md"))
        self.assertIn("## Development\n", readme)
        self.assertIn("git config core.hooksPath .githooks", readme)
        gitignore = read(self.path(".gitignore")).splitlines()
        self.assertIn("/.about/proposals/", gitignore)
        self.assertIn("/.claude/worktrees/", gitignore)
        self.assertIn(".about/adr/repo-setup.md", out)
        self.assertIn("ran:\n  git config core.hooksPath .githooks\n", out)
        self.assertNotIn("core.hooksPath", out.split("left:")[1])
        self.assertEqual(testkit.git(self.dir, "config", "core.hooksPath").strip(), ".githooks")
        self.assertEqual(setup.needs(self.dir), [
            "the ADR .about/adr/repo-setup.md on how this repo is set up is missing"])
        write(self.path(".about/adr/repo-setup.md"), "# This repo runs hathi\n")
        self.assertEqual(setup.needs(self.dir), [])

    # With a mise.toml, hathi is pinned there to the installed version, and a second run keeps it.
    def test_mise_pin(self):
        write(self.path("mise.toml"), '[tools]\nnode = "24"\n')
        self.setup("--hathi")
        self.assertEqual(read(self.path("mise.toml")),
                         '[tools]\n"github:bunderlog/hathi" = "1.2.0"\nnode = "24"\n')

    # In a repo with husky whose pre-commit runs npm test, hathi goes first in each of the three
    # Git hooks there, no .githooks/ is written, and npm install turns them on; an npm install
    # that fails is named with its error, every item still written, and the run exits 1.
    def test_husky(self):
        write(self.path(".husky/pre-commit"), "npm test\n", 0o755)
        out = self.setup("--hathi")
        self.assertEqual(read(self.path(".husky/pre-commit")),
                         'hathi check pre-commit "$@" || exit $?\nnpm test\n')
        for hook in ("commit-msg", "pre-push"):
            self.assertIn(f"hathi check {hook}", read(self.path(".husky/" + hook)))
        self.assertFalse(os.path.exists(self.path(".githooks")))
        self.assertIn("npm install", read(self.path("CLAUDE.md")))
        self.assertEqual(self.calls("npm"), [os.path.realpath(self.dir) + " install"])
        self.assertIn("ran:\n  npm install\n", out)

        self.dir = in_repo(self)
        write(self.path(".husky/pre-commit"), "npm test\n", 0o755)
        self.stand_in("npm", "echo 'npm ERR! no package.json' >&2; exit 2")
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("failed:\n  npm install: npm ERR! no package.json\n", out)
        self.assertEqual(setup.missing(self.dir), [
            f"the ADR {setup.ADR} on how this repo is set up"])

    # A pre-push that runs the project's own check and then hathi stays as it is, and setup.needs
    # names only the ADR missing.
    def test_keeps_hathi_last(self):
        hook = '#!/bin/sh\nmise run check </dev/null || exit 1\nexec hathi check pre-push "$@"\n'
        write(self.path(".githooks/pre-push"), hook, 0o755)
        self.setup("--hathi")
        self.assertEqual(read(self.path(".githooks/pre-push")), hook)
        self.assertEqual(setup.needs(self.dir), [
            "the ADR .about/adr/repo-setup.md on how this repo is set up is missing"])

    # The project's own settings stay as they were.
    def test_keeps_settings(self):
        write(self.path(names.PROJECT_SETTINGS), json.dumps({
            "permissions": {"allow": ["Bash(npm test)"], "deny": ["Read(secrets/**)"]},
            "env": {"A": "1"},
        }))
        self.setup("--hathi")
        s = self.settings()
        self.assertEqual(s["permissions"]["allow"], ["Bash(npm test)"])
        self.assertEqual(s["env"], {"A": "1"})
        self.assertEqual(s["permissions"]["deny"][0], "Read(secrets/**)")
        self.assertEqual(len(s["permissions"]["deny"]), 15)

    # What an earlier baloo wrote goes: its Git hooks, a committed outputStyle, its Config and
    # its statusLine in the clone's settings.local.json; a person's own statusLine stays.
    def test_removes_baloo(self):
        hooks = os.path.join(self.dir, ".git", "hooks")
        write(os.path.join(hooks, "pre-commit"), "#!/bin/sh\n# managed by baloo\nexit 0\n", 0o755)
        write(os.path.join(hooks, "pre-rebase.sample"), "#!/bin/sh\n")
        write(self.path(names.PROJECT_SETTINGS), '{"outputStyle": "baloo:short-replies"}')
        local = self.path(names.LOCAL_SETTINGS)
        write(local, json.dumps({"statusLine": {
            "type": "command", "command": "/x/baloo status-line # managed by baloo"}}))
        self.setup("--hathi")
        self.assertFalse(os.path.exists(os.path.join(hooks, "pre-commit")))
        self.assertTrue(os.path.exists(os.path.join(hooks, "pre-rebase.sample")))
        self.assertNotIn("outputStyle", self.settings())
        self.assertEqual(json.loads(read(local)), {})

        own = {"statusLine": {"type": "command", "command": "my-line"}}
        write(local, json.dumps(own))
        self.setup()
        self.assertEqual(json.loads(read(local)), own)

    # A husky Git hook's line an earlier baloo added goes, and its own lines stay.
    def test_removes_baloo_line_in_husky(self):
        write(self.path(".husky/pre-commit"),
              'baloo_hook=x; "$baloo_hook" || exit $? # managed by baloo\nnpm run lint\n', 0o755)
        self.setup("--hathi")
        self.assertEqual(read(self.path(".husky/pre-commit")),
                         'hathi check pre-commit "$@" || exit $?\nnpm run lint\n')

    # A file that isn't UTF-8 keeps its bytes and its lines: setup adds to it, as to any other
    # (PRD setup).
    def test_keeps_other_encodings(self):
        def put(rel, data):
            os.makedirs(os.path.dirname(self.path(rel)) or self.dir, exist_ok=True)
            with open(self.path(rel), "wb") as f:
                f.write(data)

        def got(rel):
            with open(self.path(rel), "rb") as f:
                return f.read()

        put(".gitignore", b"caf\xe9/\nnode_modules/\n")
        put("CLAUDE.md", b"# Caf\xe9\n\nRun make test.\n")
        put(names.PROJECT_SETTINGS,
            b'{"model": "opus", "env": {"CITY": "K\xf6ln"}, "permissions": {"allow": ["Bash(ls)"]}}')
        self.setup("--hathi")
        self.assertTrue(got(".gitignore").startswith(b"caf\xe9/\nnode_modules/\n"))
        self.assertIn(b"/.about/proposals/", got(".gitignore"))
        self.assertTrue(got("CLAUDE.md").startswith(b"# Caf\xe9\n\nRun make test.\n"))
        self.assertIn(b"@.hathi.yml", got("CLAUDE.md"))
        s = got(names.PROJECT_SETTINGS)
        self.assertIn(b'"model": "opus"', s)
        self.assertIn(b'"CITY": "K\xf6ln"', s)
        self.assertIn(b'"Bash(ls)"', s)
        self.assertIn(b'"enableWorkflows": true', s)
        self.assertIn("nothing to change", self.setup())

    # A settings.json that has every item is left as it is, whatever its indent; one that lacks
    # an item keeps its indent (PRD setup).
    def test_settings_indent(self):
        self.setup("--hathi")
        path = self.path(names.PROJECT_SETTINGS)
        four = json.dumps(self.settings(), indent=4) + "\n"
        write(path, four)
        self.assertNotIn(names.PROJECT_SETTINGS, self.setup())
        self.assertEqual(read(path), four)
        s = self.settings()
        del s["attribution"]
        write(path, json.dumps(s, indent=4) + "\n")
        self.setup()
        self.assertEqual(read(path), four)

    # A file with CRLF line endings keeps them on the lines setup adds (PRD setup).
    def test_crlf(self):
        def got(rel):
            with open(self.path(rel), "rb") as f:
                return f.read()

        for rel, text in [("CLAUDE.md", b"# App\r\n\r\nRun make test.\r\n"),
                          (".gitignore", b"node_modules/\r\n"),
                          ("README.md", b"# App\r\n\r\n## Development\r\n\r\nRun it.\r\n")]:
            with open(self.path(rel), "wb") as f:
                f.write(text)
        self.setup("--hathi")
        for rel in ("CLAUDE.md", ".gitignore", "README.md"):
            data = got(rel)
            self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), (rel, data))
        self.assertTrue(got("CLAUDE.md").startswith(b"# App\r\n\r\nRun make test.\r\n"))
        self.assertIn("nothing to change", self.setup())

    # A file it can't write is named under failed: with its error, and what it wrote is named
    # under changed:, the run going on with the rest (PRD setup).
    def test_write_fails(self):
        if os.geteuid() == 0:
            self.skipTest("root writes a read-only file")
        write(self.path(".gitignore"), "node_modules/\n", 0o444)
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("  CLAUDE.md\n", out.split("failed:")[0])
        self.assertIn("  .claude/settings.json\n", out.split("failed:")[0])
        self.assertNotIn(".gitignore", out.split("failed:")[0])
        self.assertIn("failed:\n  write .gitignore: Permission denied", out)
        self.assertIn("@.hathi.yml", read(self.path("CLAUDE.md")))

    # Git hooks that aren't executable, which git skips, are a need, and a run makes them
    # executable again (PRD setup).
    def test_hooks_not_executable(self):
        self.setup("--hathi")
        write(self.path(setup.ADR), "# x\n")
        for hook in HOOKS:
            os.chmod(self.path(os.path.join(".githooks", hook)), 0o644)
        self.assertEqual(setup.needs(self.dir), [
            "the Git hooks in .githooks/ aren't executable, so git skips them"])
        self.setup()
        for hook in HOOKS:
            self.assertTrue(os.access(self.path(os.path.join(".githooks", hook)), os.X_OK))
        self.assertEqual(setup.needs(self.dir), [])

    # husky 8's core.hooksPath, its .husky/ folder itself, runs the committed hooks too, so they
    # are on, and a run leaves it (PRD project-setup).
    def test_husky_8(self):
        write(self.path(".husky/pre-commit"), "npm test\n", 0o755)
        testkit.git(self.dir, "add", ".husky")
        testkit.git(self.dir, "config", "core.hooksPath", ".husky")
        self.assertEqual(setup.needs(self.dir), [])
        out = self.setup("--hathi")
        self.assertNotIn("npm install", out.split("left:")[0])
        self.assertEqual(testkit.git(self.dir, "config", "core.hooksPath").strip(), ".husky")

    # A clone that moved from husky to .githooks/ keeps husky's untracked runtime in .husky/_,
    # which doesn't make the repo husky's: the tracked .githooks/ is its layout (PRD setup).
    def test_husky_left_over(self):
        write(self.path(".githooks/pre-commit"), "#!/bin/sh\nexec hathi check pre-commit\n", 0o755)
        testkit.git(self.dir, "add", ".githooks")
        write(self.path(".husky/_/.gitignore"), "*\n")
        write(self.path(".husky/_/pre-commit"), "#!/bin/sh\n", 0o755)
        testkit.git(self.dir, "config", "core.hooksPath", ".githooks")
        out = self.setup("--hathi")
        self.assertEqual(sorted(os.listdir(self.path(".husky"))), ["_"])
        self.assertEqual(self.calls("npm"), [])
        self.assertNotIn("npm install", out)

    # A core.hooksPath naming the committed folder by its absolute path runs its hooks too, so
    # they are on, and a run leaves it (PRD project-setup).
    def test_hooks_path_absolute(self):
        self.setup("--hathi")
        testkit.git(self.dir, "add", ".githooks")
        absolute = os.path.join(self.dir, ".githooks")
        testkit.git(self.dir, "config", "core.hooksPath", absolute)
        self.assertNotIn("its Git hooks are off in this clone", setup.needs(self.dir))
        self.setup("--hathi")
        self.assertEqual(testkit.git(self.dir, "config", "core.hooksPath").strip(), absolute)

    # CLAUDE.md keeps its text, and gets one line importing .hathi.yml and one with the rules of
    # hathi's format that .hathi.yml doesn't show.
    def test_claude_md(self):
        write(self.path("CLAUDE.md"), "# CLAUDE.md\n\nRun make test.\n")
        self.setup("--hathi")
        text = read(self.path("CLAUDE.md"))
        self.assertTrue(text.startswith("# CLAUDE.md\n\nRun make test.\n"))
        self.assertEqual(text.count("@.hathi.yml"), 1)
        self.assertEqual(text.count("starts in lowercase"), 1)
        # The rules' paragraph stands apart in Markdown and wraps at 100, as the files around it.
        self.assertIn("\n\nA commit message's description", text)
        self.assertTrue(all(len(line) <= 100 for line in text.splitlines()))

    # A CLAUDE.md with the rules on one line, as setup wrote them first, gets no second copy.
    def test_claude_md_rules_on_one_line(self):
        rules = ("A commit message's description starts in lowercase and ends without a period, "
                 "a blank line comes before its body, and every line, the body's too, keeps within "
                 "`.hathi.yml`'s `max-length`, 100 where it sets none.\n")
        write(self.path("CLAUDE.md"), "# CLAUDE.md\n\n@.hathi.yml\n" + rules)
        self.setup("--hathi")
        self.assertEqual(read(self.path("CLAUDE.md")).count("starts in lowercase"), 1)

    # A project set up before the rules' line, which imports .hathi.yml in words of its own, gets
    # the rules' line and no second import.
    def test_claude_md_set_up_before(self):
        write(self.path("CLAUDE.md"), "# CLAUDE.md\n\nThe format is .hathi.yml's: @.hathi.yml\n")
        self.setup("--hathi")
        text = read(self.path("CLAUDE.md"))
        self.assertTrue(text.startswith("# CLAUDE.md\n\nThe format is .hathi.yml's: @.hathi.yml\n"))
        self.assertEqual(text.count("@.hathi.yml"), 1)
        self.assertEqual(text.count("starts in lowercase"), 1)

    # A .hathi.yml that turns conventional-commits off leaves the project's own commit format:
    # setup imports no .hathi.yml into CLAUDE.md, writes no hathi rules there and lists no types,
    # a second run as well, and setup.missing names none of the three.
    def test_format_off(self):
        config = "# app's own format\nconventional-commits: false  # KAZ-1234: Area: text\n"
        write(self.path(".hathi.yml"), config)
        write(self.path("CLAUDE.md"), "# CLAUDE.md\n\nCommits: KAZ-1234: Area: text.\n")
        write(self.path("README.md"), "# App\n")
        for _ in range(2):
            self.setup()
            self.assertEqual(read(self.path(".hathi.yml")), config)
            self.assertEqual(read(self.path("CLAUDE.md")),
                             "# CLAUDE.md\n\nCommits: KAZ-1234: Area: text.\n")
        self.assertEqual(setup.missing(self.dir), [
            f"the ADR {setup.ADR} on how this repo is set up"])
        for hook in HOOKS:
            self.assertTrue(os.path.exists(self.path(os.path.join(".githooks", hook))))

    # A second run changes no file, makes no commit, and git's config differs only in the
    # core.hooksPath that turns the Git hooks on.
    def test_second_run(self):
        write(self.path("README.md"), "# App\n\n## Development\n\nRun it.\n\n## License\n\nMIT\n")
        write(self.path("mise.toml"), '[tools]\n')
        config = testkit.git(self.dir, "config", "--local", "--list")
        self.setup("--hathi")
        first = tree(self.dir)
        self.assertIn("Run it.\n\nTurn the Git hooks", first["README.md"])
        self.assertTrue(first["README.md"].endswith("## License\n\nMIT\n"))
        self.assertIn("nothing to change", self.setup())
        self.assertEqual(tree(self.dir), first)
        self.assertEqual(testkit.git(self.dir, "config", "--local", "--list"),
                         config + "core.hookspath=.githooks\n")
        p = subprocess.run(["git", "-C", self.dir, "rev-parse", "--verify", "-q", "HEAD"],
                           stdout=subprocess.PIPE)
        self.assertNotEqual(p.returncode, 0, "setup made a commit")

    # Setup stops and writes nothing: hathi asked for and neither it nor mise on the PATH, husky's
    # setup in package.json, lefthook, and a repo without .hathi.yml that didn't say whether to add
    # it.
    def test_stops(self):
        write(self.path("README.md"), "# App\n")
        before = tree(self.dir)
        os.environ["PATH"] = "/usr/bin:/bin"
        for files, args, why in [
            ({}, ["--hathi"], "install hathi from https://github.com/bunderlog/hathi/releases"),
            ({"package.json": '{"husky": {"hooks": {"pre-commit": "npm test"}}}'}, ["--hathi"],
             "husky's hooks in package.json"),
            ({"lefthook.yml": "pre-commit:\n"}, ["--no-hathi"], "lefthook.yml"),
            ({}, [], "--hathi or --no-hathi"),
        ]:
            with self.subTest(why=why):
                for rel, text in files.items():
                    write(self.path(rel), text)
                code, out, err = run("setup", *args)
                self.assertEqual((code, out), (1, ""))
                self.assertIn(why, err)
                self.assertEqual(tree(self.dir), {**before, **files})
                for rel in files:
                    os.remove(self.path(rel))

    # setup --in completes another project that is set up, writing nothing in the session's own
    # repo and making no commit there; one that isn't set up it names and leaves alone (PRD setup).
    def test_in_another_project(self):
        self.setup("--hathi")
        mine = tree(self.dir)
        other = testkit.repo(self)
        write(os.path.join(other, "README.md"), "# Other\n")

        # Not set up at all: its owner's to set up from a session there.
        code, out, err = run("setup", "--in", other)
        self.assertEqual(code, 1, out)
        self.assertIn("doesn't turn baloo on: run /bagheera:setup in a session there", err)
        self.assertEqual(tree(other), {"README.md": "# Other\n"})

        # Set up but lacking items: the run completes it.
        write(os.path.join(other, names.PROJECT_SETTINGS),
              json.dumps({"enabledPlugins": {p: True for p in setup.PLUGINS}}))
        code, out, err = run("setup", "--in", other, "--hathi")
        self.assertEqual((code, err), (0, ""), out)
        # Only the ADR is left, which the skill writes, as in the session's own repo.
        missing = setup.missing(other)
        self.assertEqual(len(missing), 1, missing)
        self.assertIn(setup.ADR, missing[0])
        self.assertEqual(tree(self.dir), mine, "it wrote in the session's own repo")
        self.assertEqual(
            subprocess.run(["git", "-C", other, "log", "--oneline"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True).stdout, "",
            "it committed in the other project")

    # Of two projects, the one whose run stops is named with what stopped it and nothing is
    # written there; the other is still completed (PRD setup).
    def test_in_another_project_stops(self):
        stops, works = (self.set_up_elsewhere() for _ in range(2))
        write(os.path.join(stops, "package.json"),
              '{"husky": {"hooks": {"pre-commit": "npm test"}}}')
        before = tree(stops)
        code, out, err = run("setup", "--in", stops, "--hathi")
        self.assertEqual(code, 1, out)
        self.assertIn("husky's hooks in package.json", err)
        self.assertEqual(tree(stops), before)
        code, out, err = run("setup", "--in", works, "--hathi")
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual([m for m in setup.missing(works) if setup.ADR not in m], [])

    # A run with no other project named leaves every other project's files as they were.
    def test_leaves_other_projects(self):
        others = [self.set_up_elsewhere() for _ in range(2)]
        before = [tree(o) for o in others]
        self.setup("--hathi")
        self.assertEqual([tree(o) for o in others], before)

    # setup --others names each project that is set up and lacks an item, has a plugin to install
    # or update, or its Git hooks off, what it needs and whether a run there needs the hathi
    # question answered; with none, it says so.
    def test_others(self):
        self.setup("--hathi")
        self.assertEqual(run("setup", "--others")[1], "no other project to complete\n")
        other = self.set_up_elsewhere()
        folder = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects", "a")
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        done = self.set_up_elsewhere()
        self.assertEqual(run("setup", "--in", done, "--hathi")[0], 0)
        write(os.path.join(done, setup.ADR), "# x\n")
        for n, d in enumerate((other, done)):
            write(os.path.join(folder, f"{n}.jsonl"),
                  json.dumps({"type": "user", "timestamp": stamp, "cwd": d}) + "\n")
        code, out, err = run("setup", "--others")
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn(other + "\n", out)
        self.assertIn("  hathi\tno .hathi.yml: ask whether to add hathi\n", out)
        self.assertIn("attribution off in .claude/settings.json", out)
        self.assertNotIn(self.dir + "\n", out, "it offered the session's own repo")
        self.assertNotIn(done + "\n", out, "it offered a project that needs nothing")

        # Lacking no item, it is still offered for its Git hooks off, or for an old install.
        testkit.git(done, "add", ".githooks")
        testkit.git(done, "config", "--unset", "core.hooksPath")
        out = run("setup", "--others")[1]
        self.assertIn(f"{done}\n  needs\tits Git hooks are off in this clone\n"
                      "  hathi\thas .hathi.yml\n", out)
        testkit.git(done, "config", "core.hooksPath", ".githooks")
        commands.installed(done, **{names.KNOWLEDGE_ID: [
            {"scope": "project", "version": "0.0.1", "projectPath": done}]})
        out = run("setup", "--others")[1]
        self.assertIn(f"{done}\n  needs\t{names.KNOWLEDGE_ID} 0.0.1 is installed, older than the "
                      f"{version.read()} this machine has\n", out)

    # With hathi added and none on the PATH, or one older than 1.2.0, it installs the latest with
    # mise and pins that version in mise.toml; where mise's hathi still isn't on the PATH, it stops
    # naming how to put mise's shims on every shell's PATH, and writes nothing (PRD setup).
    def test_installs_hathi(self):
        newer = os.path.join(testkit.tempdir(self), "hathi")
        write(newer, FAKE_HATHI.replace("echo 1.2.0", "echo 1.4.0"), 0o755)
        hathi = os.path.join(self.bin, "hathi")
        for old in ["", FAKE_HATHI.replace("echo 1.2.0", "echo 1.1.0")]:
            with self.subTest(old=old):
                self.dir = in_repo(self)
                write(self.path("mise.toml"), "[tools]\n")
                if old:
                    write(hathi, old, 0o755)
                elif os.path.exists(hathi):
                    os.remove(hathi)
                ran = len(self.calls("mise"))
                self.stand_in("mise", f"cp '{newer}' '{hathi}'")
                self.setup("--hathi")
                self.assertEqual(len(self.calls("mise")), ran + 1)
                self.assertTrue(self.calls("mise")[-1].endswith(
                    " use --global github:bunderlog/hathi@latest"), self.calls("mise"))
                self.assertIn('"github:bunderlog/hathi" = "1.4.0"', read(self.path("mise.toml")))

        self.dir = in_repo(self)
        write(self.path("README.md"), "# App\n")
        before = tree(self.dir)
        os.remove(hathi)
        self.stand_in("mise")
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("put mise's shims on the PATH of every shell", err)
        self.assertIn("bash -c 'command -v hathi'", err)
        self.assertEqual(tree(self.dir), before)

    # With neither hathi nor mise on the PATH, it puts the hathi of the latest Release, checked
    # against its SHA256SUMS, in ~/.local/bin, made where it is missing, and pins that version in
    # mise.toml, running no mise (PRD setup).
    def test_downloads_hathi(self):
        os.remove(os.path.join(self.bin, "hathi"))
        os.remove(os.path.join(self.bin, "mise"))
        os.environ["PATH"] = self.local_bin() + os.pathsep + os.environ["PATH"]
        self.release()
        write(self.path("mise.toml"), "[tools]\n")
        self.setup("--hathi")
        hathi = os.path.join(self.local_bin(), "hathi")
        self.assertTrue(os.access(hathi, os.X_OK))
        self.assertIn("echo 1.4.0", read(hathi))
        self.assertIn('"github:bunderlog/hathi" = "1.4.0"', read(self.path("mise.toml")))
        self.assertEqual(self.calls("mise"), [])

    # With SHA256SUMS that doesn't match the archive or lacks it, no archive for the machine, or
    # the Release out of reach, it stops naming hathi's Releases page, writes nothing in the repo,
    # and leaves the older hathi in ~/.local/bin as it was (PRD setup).
    def test_download_stops(self):
        os.remove(os.path.join(self.bin, "hathi"))
        os.remove(os.path.join(self.bin, "mise"))
        os.environ["PATH"] = self.local_bin() + os.pathsep + os.environ["PATH"]
        old = FAKE_HATHI.replace("echo 1.2.0", "echo 1.1.0")
        hathi = os.path.join(self.local_bin(), "hathi")
        write(hathi, old, 0o755)
        write(self.path("README.md"), "# App\n")
        before = tree(self.dir)
        mine = (f"hathi_1.4.0_{setup.SYSTEMS[platform.system()]}_"
                f"{setup.ARCHES[platform.machine().lower()]}.tar.gz")
        for why, serve in [
            ("doesn't match", lambda: self.release(sums="0" * 64 + "  " + mine + "\n")),
            ("doesn't match", lambda: self.release(sums="")),
            ("no archive for", lambda: self.release(system="plan9_mips")),
            ("can't be read", lambda: os.remove(os.path.join(self.releases, "latest.json"))),
        ]:
            with self.subTest(why=why):
                serve()
                code, out, err = run("setup", "--hathi")
                self.assertEqual((code, out), (1, ""))
                self.assertIn(why, err)
                self.assertIn("install hathi from https://github.com/bunderlog/hathi/releases",
                              err)
                self.assertEqual(tree(self.dir), before)
                self.assertEqual(read(hathi), old)
                self.assertEqual(sorted(os.listdir(self.local_bin())), ["hathi"])

    # With the download done but ~/.local/bin not on the PATH, it stops naming it and how to check
    # it; with an older hathi first on the PATH, it stops naming that one's path and version.
    # Either way it writes nothing in the repo (PRD setup).
    def test_downloaded_not_usable(self):
        os.remove(os.path.join(self.bin, "hathi"))
        os.remove(os.path.join(self.bin, "mise"))
        self.release()
        write(self.path("README.md"), "# App\n")
        before = tree(self.dir)
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("put ~/.local/bin on the PATH of every shell", err)
        self.assertIn("bash -c 'command -v hathi'", err)
        self.assertEqual(tree(self.dir), before)

        older = os.path.join(self.bin, "hathi")
        write(older, FAKE_HATHI.replace("echo 1.2.0", "echo 1.1.0"), 0o755)
        os.environ["PATH"] += os.pathsep + self.local_bin()
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, out), (1, ""))
        self.assertIn(f"hathi 1.1.0 is older than 1.2.0, at {older}, which comes first", err)
        self.assertEqual(tree(self.dir), before)

    # It sets core.hooksPath where it is unset; a clone with a core.hooksPath of its own keeps
    # it, and gets the command named under failed:, with exit 1 (PRD setup).
    def test_hooks_on(self):
        out = self.setup("--hathi")
        self.assertIn("  git config core.hooksPath .githooks\n", out)
        self.assertEqual(testkit.git(self.dir, "config", "core.hooksPath").strip(), ".githooks")

        self.dir = in_repo(self)
        testkit.git(self.dir, "config", "core.hooksPath", "hooks")
        code, out, err = run("setup", "--hathi")
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("failed:\n  git config core.hooksPath .githooks: core.hooksPath is hooks",
                      out)
        self.assertEqual(testkit.git(self.dir, "config", "core.hooksPath").strip(), "hooks")
        self.assertTrue(os.path.exists(self.path(".githooks/pre-commit")))

    def record(self, **plugins):
        """Records bagheera and the plugins as installed for the repo at the version running,
        `plugins` overriding one by its id."""
        commands.installed(self.dir, **plugins)

    # A plugin the repo turns on with no install of it is installed at project scope, and one
    # older than the bagheera installed is updated at its install's scope, each in the repo, with
    # no committed file changed (PRD setup).
    def test_plugins(self):
        self.setup("--hathi")
        first = tree(self.dir)
        self.record(**{names.BUILD_ID: [], names.KNOWLEDGE_ID: [
            {"scope": "project", "version": "0.0.1", "projectPath": self.dir}]})
        # The real one rewrites the project's settings with their keys reordered.
        self.stand_in("claude", "python3 -c 'import json; p = \".claude/settings.json\"; "
                      "s = json.load(open(p)); json.dump(dict(reversed(list(s.items()))), "
                      "open(p, \"w\"))'")
        out = self.setup()
        here = os.path.realpath(self.dir)
        self.assertEqual(self.calls("claude"), [
            f"{here} plugin update {names.KNOWLEDGE_ID} --scope project",
            f"{here} plugin install {names.BUILD_ID} --scope project",
        ])
        self.assertIn(f"ran:\n  claude plugin update {names.KNOWLEDGE_ID} --scope project\n"
                      f"  claude plugin install {names.BUILD_ID} --scope project\n", out)
        self.assertEqual(tree(self.dir), first)

        # A user install is updated at the user's scope.
        self.record(**{names.KNOWLEDGE_ID: [{"scope": "user", "version": "0.0.1"}]})
        self.assertIn(f"claude plugin update {names.KNOWLEDGE_ID} --scope user\n", self.setup())

    # With no claude on the PATH, or one that exits non-zero, each plugin is named with its
    # command and the error, every other item is written, and the run exits 1 (PRD setup).
    def test_plugins_failed(self):
        for then, error in [(None, "claude isn't on the PATH"),
                            ("echo 'Plugin not found' >&2; exit 1", "Plugin not found")]:
            with self.subTest(error=error):
                self.dir = in_repo(self)
                if then is None:
                    os.remove(os.path.join(self.bin, "claude"))
                else:
                    self.stand_in("claude", then)
                self.record(**{names.KNOWLEDGE_ID: [], names.BUILD_ID: []})
                code, out, err = run("setup", "--hathi")
                self.assertEqual((code, err), (1, ""), out)
                self.assertIn(
                    f"failed:\n  claude plugin install {names.KNOWLEDGE_ID} --scope project: "
                    f"{error}\n  claude plugin install {names.BUILD_ID} --scope project: "
                    f"{error}\n", out)
                self.assertEqual(setup.missing(self.dir), [
                    f"the ADR {setup.ADR} on how this repo is set up"])
                self.assertIn("ran:\n  git config core.hooksPath .githooks\n", out)

    # Without hathi, setup writes no Git hook, and setup.needs names the Secrets check missing.
    def test_no_hathi(self):
        self.setup("--no-hathi")
        self.assertFalse(os.path.exists(self.path(".githooks")))
        self.assertFalse(os.path.exists(self.path(".hathi.yml")))
        self.assertNotIn("@", read(self.path("CLAUDE.md")) if os.path.exists(self.path("CLAUDE.md"))
                         else "")
        missing = setup.needs(self.dir)
        self.assertTrue(any("checks for Secrets" in line for line in missing), missing)

    # setup.needs names, a sentence each, the items a set-up repo lacks, a plugin turned on with
    # no install or with one older than the Release, and Git hooks the repo tracks that its clone
    # hasn't turned on; nothing of a repo that is set up in full, and no item of one that isn't
    # set up at all (PRD setup).
    def test_needs(self):
        self.assertEqual(setup.needs(self.dir), [])
        self.setup("--hathi")
        write(self.path(".about/adr/repo-setup.md"), "# x\n")
        s = self.settings()
        del s["attribution"]
        s["outputStyle"] = "Explanatory"
        write(self.path(names.PROJECT_SETTINGS), json.dumps(s))
        write(self.path(".gitignore"), "/.about/proposals/\n")
        self.assertEqual(setup.needs(self.dir), [
            "attribution off in .claude/settings.json is missing",
            "statusLine or outputStyle in .claude/settings.json, where each person sets their own",
            "/.claude/worktrees/ in .gitignore is missing",
        ])

        self.dir = in_repo(self)
        commands.set_up(self.dir)
        testkit.git(self.dir, "add", ".githooks")
        testkit.git(self.dir, "config", "core.hooksPath", ".githooks")
        self.assertEqual(setup.needs(self.dir), [])
        louie = names.BUILD_ID
        commands.installed(self.dir, **{louie: [
            {"scope": "project", "version": "0.0.1", "projectPath": self.dir}]})
        self.assertEqual(setup.needs(self.dir), [
            f"{louie} 0.0.1 is installed, older than the {version.read()} this machine has"])
        commands.installed(self.dir, **{louie: []})
        self.assertEqual(setup.needs(self.dir), [
            f"{louie} is turned on with no install of it for this project"])
        commands.installed(self.dir)
        testkit.git(self.dir, "config", "--unset", "core.hooksPath")
        self.assertEqual(setup.needs(self.dir), ["its Git hooks are off in this clone"])

        # A repo that isn't set up lacks every item, and none of them is a need.
        self.dir = in_repo(self)
        self.assertNotEqual(setup.missing(self.dir), [])
        self.assertEqual(setup.needs(self.dir), [])

    # Session start says once per clone that the repo isn't set up, and never in a set-up repo or
    # a headless session.
    def test_session_start(self):
        told = "this repo isn't set up for bunderlog's plugins"
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        self.assertNotIn(told, start(self)[1])
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        self.assertIn(told, start(self)[1])
        self.assertNotIn(told, start(self)[1])

        self.dir = in_repo(self)
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        self.setup("--no-hathi")
        write(self.path(".githooks/pre-commit"), "#!/bin/sh\ngitleaks protect --staged\n", 0o755)
        write(self.path(".about/adr/repo-setup.md"), "# x\n")
        self.setup("--no-hathi")
        self.assertEqual(setup.needs(self.dir), [])
        self.assertNotIn(told, start(self)[1])


if __name__ == "__main__":
    unittest.main()
