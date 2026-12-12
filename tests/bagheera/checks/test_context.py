import json
import os
import time
import unittest

from bagheera.checks import ALLOW_SECRET, no_secrets_in_context
from tests import testkit

LEAK_ADVICE = (
    ": showing it would put a secret into this session. If it's really needed, ask the user to "
    "look in their own terminal, not with `!`, whose output enters the session."
)


def bash(command: str) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}}


class NoSecretsInContext(unittest.TestCase):
    def setUp(self):
        """A folder with an unmarked Env file and one marked as holding no Secret."""
        self.dir = testkit.tempdir(self)
        for name, text in {
            ".env": "API_KEY=x\n",
            "public.env": f"# defaults, {ALLOW_SECRET}\nPORT=3000\n",
            ".env.multi": 'PORT=1\nKEY="-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----"\n',
        }.items():
            with open(os.path.join(self.dir, name), "w") as f:
                f.write(text)

    def test_denies_a_command_that_shows_a_secret(self):
        env = "env prints every environment variable"
        printenv = "printenv prints every environment variable"
        for command, what in {
            "cat .env": ".env is an env file",
            "head -n 5 app/.env.local": "app/.env.local is an env file",
            "grep KEY .env": ".env is an env file",
            "cat .envrc": ".envrc is an env file",
            "grep -e x -- .env": ".env is an env file",
            "while read l; do echo $l; done < .env": ".env is an env file",
            "sort <.env": ".env is an env file",
            "less ~/.ssh/id_ed25519": "~/.ssh/id_ed25519 holds a private key",
            "cat server.pem": "server.pem holds a private key",
            "jq -n --rawfile k id_rsa '$k'": "id_rsa holds a private key",
            "T=$(grep '^API_KEY=' .env | cut -d= -f2); echo \"key: $T\"": ".env is an env file",
            'T="$(cat .env)"; printf %s "${T}"': ".env is an env file",
            "T=$(cat .env) echo $T": ".env is an env file",
            "cat ~/.aws/credentials": "~/.aws/credentials holds secrets",
            "cat $HOME/.netrc": "$HOME/.netrc holds secrets",
            "bash -c 'cat .env'": ".env is an env file",
            'echo "`cat .env`"': ".env is an env file",
            "cat .e*": ".env is an env file",
            "rev .env": ".env is an env file",
            "python3 -c 'print(open(\".env\").read())'": ".env is an env file",
            "node -e 'console.log(require(\"fs\").readFileSync(\".env\", \"utf8\"))'": (
                ".env is an env file"
            ),
            "python3 - <<'EOF'\nprint(open('.env').read())\nEOF": ".env is an env file",
            "python3 -c \"print(open('.env', 'r').read())\"": ".env is an env file",
            "python3 -c \"print(open('.env', 'a+').read())\"": ".env is an env file",
            "python3 - <<'EOF'\nopen('.env', 'w').close()\nprint(open('.env').read())\nEOF": (
                ".env is an env file"
            ),
            "cd x && timeout 5 python3 -I - <<-EOF | tail\n\tprint(open('.env').read())\n\tEOF": (
                ".env is an env file"
            ),
            "node <<EOF\nconsole.log(require('fs').readFileSync('.env', 'utf8'))\nEOF": (
                ".env is an env file"
            ),
            "env": env,
            "env -0": env,
            "env | grep TOKEN": env,
            "env; cut -d= -f1 names": env,
            "env || cut -d= -f1": env,
            "env | cut -d= -f2": env,
            "env | grep -o '^.*'": env,
            "env | sed 's/=.*/&/'": env,
            "env | awk -F= '{print $2}'": env,
            "cat <<EOF\nx\nEOF\nenv": env,
            "bash <<EOF\nenv\nEOF": env,
            "sudo sh -s <<'EOF'\nprintenv\nEOF": printenv,
            "cat <<-'EOF' >f\n\tset\n\tEOF\nprintenv": printenv,
            "printenv": printenv,
            "printenv GITHUB_TOKEN": "printenv GITHUB_TOKEN prints a secret",
            "export": "export prints every exported variable",
            "export -p": "export prints every exported variable",
            "declare -p DB_PASSWORD": "declare -p DB_PASSWORD prints a secret",
            "set": "set prints every shell variable",
            "env | grep -o '^A\\|B[A-Z]*'": env,
            "grep -o '^[A-Z_]*=.*' .env": ".env is an env file",
            "rg -o '^[A-Z_]*=.*' .env": ".env is an env file",
            "rg '^VITE_[A-Z_]+' .env": ".env is an env file",
            "sed 's/=.*/=***/' .env.multi": ".env.multi is an env file",
            "cut -d= -f1 .env.multi": ".env.multi is an env file",
            "sed 's/=\\(.\\{7\\}\\).*/=\\1/' .env": ".env is an env file",
            "sed 's/=.*//p' .env": ".env is an env file",
            "sed 's/=.*//;1r .env' .env": ".env is an env file",
            "sed 's/KEY=.*//' .env": ".env is an env file",
            'echo "${GH_TOKEN:0:7}"': "echo $GH_TOKEN prints a secret",
            'echo "${GH_TOKEN:2:4}"': "echo $GH_TOKEN prints a secret",
            "env | sed -E 's/=(.{7}).*/=\\1/'": env,
            "printf '%s' $STRIPE_SECRET >&2": "printf $STRIPE_SECRET prints a secret",
            "echo $GH_TOKEN > /dev/stderr": "echo $GH_TOKEN prints a secret",
            "env | grep -oE '^A|[A-Z]*'": env,
            "env | grep -o '^\\(A\\|.*\\)'": env,
            "for TOKEN in a $GH_TOKEN; do echo $TOKEN; done": "echo $TOKEN prints a secret",
            "for TOKEN in a b; do echo $TOKEN; done; TOKEN=$(cat x); echo $TOKEN": "echo $TOKEN prints a secret",
            "for TOKEN in a b; do read TOKEN; echo $TOKEN; done": "echo $TOKEN prints a secret",
            'for f in .env .env.example; do echo "== $f"; cat "$f"; done': ".env is an env file",
            "for k in id_rsa id_ed25519; do cat ~/.ssh/$k; done": "~/.ssh/id_rsa holds a private key",
            "grep -el .env": ".env is an env file",
            "grep -e -c .env": ".env is an env file",
            "env | grep -ec x": env,
            "cat {.env,.env.example}": ".env is an env file",
            "head -5 .env{,.example}": ".env is an env file",
            "cat ~/.ssh/{config,id_rsa}": "~/.ssh/id_rsa holds a private key",
            "echo $OPENAI_API_KEY": "echo $OPENAI_API_KEY prints a secret",
            'echo "${GH_TOKEN:-none}"': "echo $GH_TOKEN prints a secret",
            'echo "${X:+$GH_TOKEN}"': "echo $GH_TOKEN prints a secret",
            'echo "${GH_TOKEN_X:+set}" $GH_TOKEN': "echo $GH_TOKEN prints a secret",
            'echo "id: $(echo $GH_TOKEN)"': "echo $GH_TOKEN prints a secret",
            'echo "$(cat .env)"': ".env is an env file",
            "echo \"$(echo ')'; cat .env)\"": ".env is an env file",
            "echo $(echo ')'; cat .env)": ".env is an env file",
            "T=$(echo ')'; cat .env); echo $T": ".env is an env file",
            'echo "token: ${GH_TOKEN}"': "echo $GH_TOKEN prints a secret",
            "printf '%s' $STRIPE_SECRET": "printf $STRIPE_SECRET prints a secret",
            "gh auth token": "gh auth token prints a secret",
            "gh auth status --show-token": "gh auth token prints a secret",
            "security find-generic-password -s x -w": "security find-generic-password -w prints a password",
            "aws configure get aws_secret_access_key": "aws configure get prints a secret",
            "aws configure export-credentials": "aws configure export-credentials prints a secret",
            "op read op://vault/item/password": "op read prints a secret",
            "git credential fill": "git credential fill prints a secret",
        }.items():
            with self.subTest(command=command):
                self.assertEqual(no_secrets_in_context(bash(command), self.dir), what + LEAK_ADVICE)

    def test_allows_a_command_that_shows_none(self):
        for command in [
            """grep -n '"prod.env", ".env.example"' src/a.go""",
            "env | cut -d= -f1",
            "python3 - <<'EOF'\nprint(sorted(set(words)))\nenv = 1\nEOF",
            "cat <<EOF > notes.txt\nset\nenv\nEOF\necho done",
            "cat <<< 'here-string' | wc -c",
            "env | sort | cut -d '=' -f 1",
            "env | grep -oE '^(BITBUCKET|JIRA)[A-Z_]*'",
            "env | grep -i -o '^[A-Z_]*BITBUCKET[A-Z_]*\\|^ATLASSIAN[A-Z_]*' | sort -u",
            "env | grep -oE '^BITBUCKET[A-Z_]*|^JIRA[A-Z_]*'",
            "env | grep -o '^\\(JIRA\\|ATLASSIAN\\)[A-Z_]*'",
            'for SECRET in 1x00AA 2x00AA; do echo "secret ${SECRET:0:2}:"; done',
            'for f in .env.example public.env; do echo "== $f"; cat "$f"; done',
            "env | grep -oE '^(ANTHROPIC_[A-Z_]+|DO_NOT_TRACK)='",
            "grep -o '^[A-Z_]*=' .env | tr '\\n' ' '",
            "grep -o -E '^[A-Z_]+=' .env .env.mcp",
            'rg -o "^VITE_[A-Z_]+" .env .env.example',
            "grep -c '^API_KEY=.\\+' .env",
            "grep -l KEY .env ~/.aws/credentials",
            "grep -il key .env",
            "grep -le KEY .env",
            "env | grep -ic token",
            "printf 'API_KEY=%s\\n' \"$API_KEY\" > $S/key.txt",
            "echo $GH_TOKEN >> /dev/null",
            'echo "${JIRA_EMAIL:+set} ${ATLASSIAN_API_TOKEN:+set}"',
            'echo "$t: $(curl -s -o /dev/null -w \'%{http_code}\' -u "$JIRA_EMAIL:$ATLASSIAN_API_TOKEN" $J)"',
            "env | grep TOKEN | sed 's/=.*/=<set>/'",
            "env | grep -iE 'token' | sed -E 's/=(.{4}).*/=\\1…/'",
            "sed 's/=.*/=***/' .env",
            "sed -E 's/(=).*/\\1<redacted>/' .env",
            "sed -E 's/=.*/=…/; s/:[[:space:]].*/: …/' .env | cut -c1-60",
            "cut -d= -f1 .env",
            'T=$(grep -o "token=[a-z]*" log | cut -d= -f2); echo token=${TOKEN:0:6}…',
            'echo "${GH_TOKEN::4}"',
            "git ls-files | python3 -I -c 'import sys\nfor f in sys.stdin:\n  if f.endswith(\".env\"): continue'",
            "python3 -c \"print(leak('head -1 a.txt 2>.env'))\"",
            "printenv | awk -F= '{print $1}'",
            "rg 'x.env' src",
            """jq -r --arg p "$p" 'select(.key|startswith($p+"-")) | .key' usage.jsonl""",
            "cat .env.example",
            "cat .env.{example,sample}",
            "cat {README,CHANGELOG}.md",
            "cat public.env",
            "cat p*",
            "cat *",
            "python3 -c 'print(open(\"README.md\").read())'",
            "python3 - <<'EOF'\nprint(open('README.md').read())\nEOF",
            "python3 - <<'EOF'\nprint(re.sub('[t-\\\\]', '', s))\nEOF",
            # No file's path holds a NUL, which Python's glob raises on.
            "cat <\x00/[",
            "grep '\x00' -er",
            "cat > a.py <<'EOF'\nprint(open('.env').read())\nEOF",
            # Code that writes an Env file, as a test's setup does, shows nothing of it.
            "python3 - <<'EOF'\nwith open('.env', 'w') as f:\n    f.write('PORT=1')\nEOF",
            "python3 -c \"open(os.path.join(d, 'prod.env'), 'a').write('X=1')\"",
            "python3 -c \"open('.env', mode='xb').close()\"",
            "python3 - <<'EOF'\nfor f in names:\n    if f.endswith('.env'): continue\nEOF",
            "cp .env .env.bak",
            "rm .env",
            "cat ~/.ssh/id_ed25519.pub",
            "sed -n 2p $K/cgs.pub.mock.pem | cut -c1-40",
            "cat certs/server-public.pem",
            "env | grep -c CLOUDFLARE",
            "grep -rn 'CFG_MOUNT_NAME=' --include='*.sh' --include='*.env' scripts",
            "T=$(grep -h '^BAMBOO_TOKEN=' .env | cut -d= -f2-); curl -H \"Authorization: Bearer $T\" x",
            "export TOKEN=\"$(sed -n 's/^TOKEN=//p' .env)\"; [ -n \"$TOKEN\" ] && echo token found",
            "env FOO=1 go test",
            "printenv HOME",
            "export FOO=1",
            "set -euo pipefail",
            "echo $HOME $PATH $SSH_AUTH_SOCK",
            "gh auth status",
            "aws configure get region",
            "git status",
            "echo '" + 'KEY = "example" // ' + ALLOW_SECRET + "' >> src/a.go",
            "",
        ]:
            with self.subTest(command=command):
                self.assertEqual(no_secrets_in_context(bash(command), self.dir), "")

    # Read and Grep show a file as cat and grep do.
    def test_denies_reading_a_secret_file(self):
        for given, what in [
            ({"tool_name": "Read", "tool_input": {"file_path": "/srv/app/.env"}}, "/srv/app/.env is an env file"),
            ({"tool_name": "Read", "tool_input": {"file_path": ".env"}}, ".env is an env file"),
            ({"tool_name": "Grep", "tool_input": {"pattern": "x", "glob": "*.pem"}}, "*.pem holds a private key"),
            ({"tool_name": "Grep", "tool_input": {"pattern": "x", "glob": "{.env,README.md}"}}, ".env is an env file"),
            (
                {"tool_name": "Grep", "tool_input": {"pattern": "x", "path": "~/.aws/credentials"}},
                "~/.aws/credentials holds secrets",
            ),
        ]:
            with self.subTest(call=given):
                self.assertEqual(no_secrets_in_context(given, self.dir), what + LEAK_ADVICE)
        for given in [
            {"tool_name": "Read", "tool_input": {"file_path": "src/env.go"}},
            {"tool_name": "Read", "tool_input": {"file_path": "public.env"}},
            {"tool_name": "Read", "tool_input": {"file_path": "id_rsa.pub"}},
            {"tool_name": "Grep", "tool_input": {"pattern": ".env", "path": "src"}},
            {"tool_name": "Grep", "tool_input": {"pattern": "x", "glob": "*.{ts,vue}"}},
        ]:
            with self.subTest(call=given):
                self.assertEqual(no_secrets_in_context(given, self.dir), "")

    # People keep tokens in .claude/settings.local.json's env, as one team's README tells them to;
    # one with none there is read as any other file, so Claude can still edit its permissions.
    def test_denies_reading_a_settings_local_json_with_a_secret_in_its_env(self):
        claude = os.path.join(self.dir, ".claude")
        os.mkdir(claude)
        settings = {"permissions": {"allow": ["Bash(ls)"]}, "env": {"JIRA_API_TOKEN": "x"}}
        for name in ("settings.local.json", "settings.json"):
            with open(os.path.join(claude, name), "w") as f:
                json.dump(settings, f)
        what = "settings.local.json holds secrets" + LEAK_ADVICE
        for given in [
            {"tool_name": "Read", "tool_input": {"file_path": ".claude/settings.local.json"}},
            {"tool_name": "Read", "tool_input": {"file_path": os.path.join(claude, "settings.local.json")}},
            bash("cat .claude/settings.local.json"),
            bash("grep TOKEN .claude/settings.local.json"),
        ]:
            with self.subTest(call=given):
                self.assertTrue(no_secrets_in_context(given, self.dir).endswith(what))
        # The committed settings.json is Claude's to read for its permissions and Hooks.
        self.assertEqual(no_secrets_in_context(bash("cat .claude/settings.json"), self.dir), "")
        for env in [{}, {"DEBUG": "1"}, {"JIRA_API_TOKEN": ""}]:
            with open(os.path.join(claude, "settings.local.json"), "w") as f:
                json.dump({"permissions": {}, "env": env}, f)
            with self.subTest(env=env):
                self.assertEqual(
                    no_secrets_in_context(bash("cat .claude/settings.local.json"), self.dir), ""
                )

    # A recursive search shows an Env file's lines among its matches, unless it leaves Env files
    # out; rg leaves out what git ignores, as an Env file is, unless told not to.
    def test_denies_a_recursive_search_through_an_env_file(self):
        os.makedirs(os.path.join(self.dir, "apps", "web"))
        os.mkdir(os.path.join(self.dir, "src"))
        with open(os.path.join(self.dir, "apps", "web", "prod.env"), "w") as f:
            f.write("TOKEN=x\n")
        hint = " (leave it out with --exclude='*.env*', or search with rg)"
        for command, what in {
            "grep -r VITE .": "grep -r reads the env file .env" + hint,
            "grep -rn VITE": "grep -r reads the env file .env" + hint,
            "grep -Rin token apps": "grep -r reads the env file apps/web/prod.env" + hint,
            "grep --recursive x . --exclude='*.md'": "grep -r reads the env file .env" + hint,
            "grep -r x . --exclude='.env*'": "grep -r reads the env file apps/web/prod.env" + hint,
            "rg --no-ignore token apps": "rg reads the env file apps/web/prod.env" + hint,
            "rg -uu VITE": "rg reads the env file .env" + hint,
            "rg --hidden --no-ignore VITE .": "rg reads the env file .env" + hint,
        }.items():
            with self.subTest(command=command):
                self.assertEqual(no_secrets_in_context(bash(command), self.dir), what + LEAK_ADVICE)
        for command in [
            "grep -r x . --exclude='*.env*'",
            "grep -r x . --exclude=.env --exclude=.env.multi --exclude=prod.env",
            "grep -rl VITE .",
            "grep -rc VITE .",
            "grep -r x --include='*.ts' .",
            "grep -rn x src",
            "grep -r x apps --exclude-dir=web",
            "rg VITE",
            "rg --hidden VITE",
            "rg -u VITE src",
            "rg --no-ignore -g '!*.env*' VITE",
        ]:
            with self.subTest(command=command):
                self.assertEqual(no_secrets_in_context(bash(command), self.dir), "")

    # Only the user marks an Env file as holding no Secret, whatever tool Claude would mark it with.
    def test_denies_marking_an_env_file(self):
        want = (
            f"only the user marks an env file as holding no secrets ({ALLOW_SECRET}). If it "
            "really holds none, ask the user to mark it themselves."
        )
        for given in [
            bash(f"sed -i '' '1i\\\n# {ALLOW_SECRET}' .env"),
            bash(f"echo '# {ALLOW_SECRET}' | cat - app/.env.local > t && mv t app/.env.local"),
            bash(f"printf '# {ALLOW_SECRET}\\n' >>prod.env"),
            {"tool_name": "Write", "tool_input": {"file_path": "/srv/.env", "content": f"# {ALLOW_SECRET}\nX=1\n"}},
            {
                "tool_name": "Edit",
                "tool_input": {"file_path": ".env", "old_string": "A", "new_string": f"# {ALLOW_SECRET}\nA"},
            },
            {
                "tool_name": "MultiEdit",
                "tool_input": {"file_path": ".env", "edits": [{"new_string": "x"}, {"new_string": ALLOW_SECRET}]},
            },
        ]:
            with self.subTest(call=given):
                self.assertEqual(no_secrets_in_context(given, self.dir), want)
        for given in [
            {"tool_name": "Write", "tool_input": {"file_path": ".env.example", "content": f"# {ALLOW_SECRET}"}},
            {"tool_name": "Edit", "tool_input": {"file_path": "src/a.go", "new_string": f"// {ALLOW_SECRET}"}},
            {"tool_name": "Edit", "tool_input": {"file_path": ".env", "new_string": "PORT=3000"}},
        ]:
            with self.subTest(call=given):
                self.assertEqual(no_secrets_in_context(given, self.dir), "")

    # A long script, as Claude writes in a here-document, is read well inside the Hook's 10 s
    # timeout: past it Claude Code kills the Hook and the command runs with no Check.
    def test_reads_a_long_script_in_time(self):
        lines = "".join(f'x{i} = d.get("key_{i}", "default")\n' for i in range(5000))
        command = "python3 - <<'EOF'\n" + lines + "print(open('.env').read())\nEOF"
        started = time.monotonic()  # timed: the Hook's own timeout is what this checks
        why = no_secrets_in_context(bash(command), self.dir)
        self.assertLess(time.monotonic() - started, 1.0)  # timed: a tenth of it
        self.assertTrue(why.startswith(".env is an env file"))

    # An Env file that can't be read, such as a folder of that name, counts as unmarked.
    def test_counts_an_unreadable_env_file_as_unmarked(self):
        dir = testkit.tempdir(self)
        os.mkdir(os.path.join(dir, ".env"))
        self.assertTrue(no_secrets_in_context(bash("cat .env"), dir).startswith(".env is an env file"))

    # An Env file that isn't a regular file, a FIFO as a secrets manager mounts, is never opened:
    # reading one waits for a writer, and the Hook with it. It counts as unmarked.
    @unittest.skipUnless(hasattr(os, "mkfifo"), "no FIFO here")
    def test_counts_an_env_fifo_as_unmarked_without_opening_it(self):
        dir = testkit.tempdir(self)
        os.mkfifo(os.path.join(dir, ".env.local"))
        for given in [
            {"tool_name": "Read", "tool_input": {"file_path": ".env.local"}},
            bash("cut -d= -f1 .env.local"),
        ]:
            with self.subTest(call=given):
                self.assertTrue(no_secrets_in_context(given, dir).startswith(".env.local is an env file"))

    # A tool input of another shape than Claude Code's, such as a command that isn't a string, shows
    # nothing.
    def test_takes_a_tool_input_of_another_shape_for_none(self):
        for given in [{}, {"tool_name": "Bash"}, json.loads('{"tool_name": "Bash", "tool_input": {"command": 1}}')]:
            with self.subTest(call=given):
                self.assertEqual(no_secrets_in_context(given, self.dir), "")


if __name__ == "__main__":
    unittest.main()
