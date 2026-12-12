# Each Check a Hook runs is always on

Date: 2026-12-12

The Checks a Hook runs, `no-git-hook-bypass`, `no-secrets-in-context` and `no-hidden-characters`,
are bagheera's (ADR plugin), and always on, outside a repo too: they guard against accidents where
nobody set anything up, and turning bagheera off is the only way to turn them off (PRD no-config). A
`claude-hooks` key left in an earlier baloo's Config does nothing: no plugin reads that file, and
none names it (ADR config).

The plugin has no commit Check: those are `hathi`'s, run by a project's own Git hooks and CI (ADR
git-hooks).

A Check only denies; none asks the user first, and nothing asks before a change to Claude Code's
settings that may turn the Checks off (ADR measurement).

One `PreToolUse` Hook, on Bash, Read, Grep, Edit, Write and MultiEdit, runs the plugin's
`pre-tool-use`, which runs every Check, `no-hidden-characters` last, so that one failing leaves the
others run. `no-git-hook-bypass` and `no-secrets-in-context` each read the command's words, not a
full shell: it looks past wrappers such as `sudo`, `timeout` and `env`, into `sh -c`, `eval`,
command substitutions and the code an interpreter is given, in `python3 -c` or a here-document
(`python3 - <<EOF`, as Claude writes a script in auto mode), where a file's name in quotes counts as
read unless the code compares it or opens it only to write (`"w"`, `"a"`, `"x"`), and a pattern such as `.e*` stands for the files it matches; what it can't
follow, such as a file copied first and shown after, goes through. Where `python3` is missing or the
plugin fails, it says nothing, and the call runs: session start has already said that no Check runs
that session (ADR binary). A Check that raises lets the call run too, and `pre-tool-use` keeps the
last such failure in `${CLAUDE_PLUGIN_DATA}`, its Check, tool and place in the plugin's code but no
word of the call or the error's message, which may carry a Secret; `doctor` names it as a problem
while the version that failed runs (ADR doctor), since the Hook's stderr is dropped and nothing else
would. That record shows a failure only after a call went through unchecked, so a seeded fuzz test
(`tests/bagheera/checks/test_fuzz.py`) runs every Check on commands built from shell syntax as Bash,
Write and Edit, and fails on any exception, naming the seed and the command, before a Release.

`no-git-hook-bypass` lets `git config core.hooksPath` through only where it turns a project's own
Git hooks on: the clone's local config, set to `.githooks` or `.husky/_`, the folders a set-up
project keeps them in (PRD project-setup), and only where git tracks a file in that folder: one
merely there, made empty a moment before, would turn them all off. Every other value, scope
(`--global`, `--system`, `--file`) or an unset is denied, since a path with no hooks in it turns
them all off; so is `core.hooksPath` set for one command, through `-c` or `GIT_CONFIG_*`, whatever
the subcommand.

`no-hidden-characters` reads only what a call writes, a Bash command's text as it stands, and
denies a character a person can't see that real text doesn't need (PRD hidden-characters); its
denial names the escape to write instead, so a character that is meant has a way through.

`no-secrets-in-context` counts `.claude/settings.local.json` as a file of Secrets where its `env`
holds a value under a Secret's name, as people keep tokens there (one team's README tells them to);
one without is read as any other file, so Claude still edits its permissions, and one that isn't
JSON counts as holding them. `.claude/settings.json`, which a team commits and Claude reads for its
permissions and Hooks, never counts. A recursive search that would show an Env file's lines among
its matches is denied: `grep -r` or `-R` printing lines, unless its `--exclude`, `--include` or
`--exclude-dir` leaves the Env files out; and `rg` with `-u` or `--no-ignore`, since `rg` skips
what git ignores, as an Env file is taken to be, a hidden one only with `-uu` or `--hidden` too.
The denial names `--exclude='*.env*'` and `rg`. The search's folders are walked without `.git` and
`node_modules`, and no further than 2,000 folders, so the Hook keeps within its timeout: an Env
file past them, or one git doesn't ignore that `rg --hidden` shows, goes through.

Claude Code's `Read` deny rules, in a set-up project's settings (PRD project-setup) and in each
person's own (PRD deny), are a second layer under `no-secrets-in-context`, not its replacement:
they cover what the Check can't see, such as a Glob's results, an `@`-mentioned file and a
symlink, and hold where the plugin fails.

## Considered options

- A recursive search through an Env file let through as a known limit, as a copy shown after is
  (until 2026-12-05) — no extra step for a common `grep -r`, but the Env file's lines show among
  its matches.

- Dropping the parts of `no-secrets-in-context` that deny rules cover, Read and Grep of Secrets'
  files and `cat`, `head`, `tail`, `sed` and `tee` of them (2026-11-11) — less code of the
  plugin's own, but a rule can't name every Env file the Check knows (`.env.prod`, where `.env.*`
  would deny `.env.example` too), the rules hold only where a person or a project added them, and
  a Check that guarded a session would stop (PRD bagheera).

- Each Check turned on or off by its own key under `claude-hooks`, on without it (until
  2026-11-09) — a committed Config could turn one off for everyone who opened the repo, a Leak
  waiting to happen, for a switch nobody used but in tests.

- The commit Checks under `git-hooks`, run by the Git hooks the plugin wrote, with `baloo check`
  for CI, and session start turning off Claude Code's commit attribution and telling Claude the
  commit format where they were on (until 2026-11-09) — `hathi` has every one of them, and a
  project's committed settings and `CLAUDE.md` say the rest (ADR git-hooks).
- One Check for both jobs, with one key — a bypass of the Git hooks and a Leak into Claude's
  context are unrelated, and one can't be turned off alone.
- Every Check off without its key, the Checks a Hook runs too (until 2026-10-01) —
  one rule for all, but no protection outside a repo or in a Config made before the keys.
- `no-secrets-in-context` always on, with no key — no repo could turn it off, but a false alarm
  would have no way around it.
- Every key under `checks` (until 2026-10-01) — one list for two kinds of Check with opposite
  defaults, which only a comment told apart.
- Each key at the top of the Config — ten keys mixed with the other settings.
- A Hook per Check — a Python start per Check on every Bash call, each reading the Config.
- A failed Check kept with the call's text or the error's message (2026-11-12) — easier to
  debug, but either can carry the Secret the call names, into a file outside every deny rule.
- A failed Check shown by session start, or for a week whatever runs — `doctor` is where state
  is asked for, and the Release that fixes the Check is what ends the failure.
- A project's own rules for commands to deny or ask about — no project has asked for them.
- `no-secrets-in-context` letting through a command that filters by a name with no secret word
  (`env | grep -i SESSIONEND`), masks only some names, or prints part of a value (`grep -o
  "^DATABASE_URL=postgres://[^:]*:"`) (2026-11-28) — 15 of its 21 denials in the 30 days to
  2026-11-28 were false (`/bagheera:assess`), but each was false only because the person knew what
  the value held: the same rules let a `DATABASE_URL` with its password through, and which part of
  a value a pattern cuts can't be told in general. Those that print only names, counts or a
  variable's assignment already go through.
- `no-git-hook-bypass` denying every write of `core.hooksPath` (until 2026-11-16) — all 4 of its
  denials in the 30 days from 2026-10-14 were false (`/bagheera:assess`), two of them
  `git config core.hooksPath .githooks`, the line a set-up project's README gives.
- `no-git-hook-bypass` letting `-c core.hooksPath=…` through on a subcommand that runs no hook,
  such as `rev-parse` (2026-11-16) — one false denial in a month, and the list of subcommands that
  run a hook would go stale as git grows.
- `no-destructive-commands` (until 2026-10-07), denying a Bash command that destroys work beyond
  undo, such as `git push --force`, `rm -rf /` or `git reset --hard` with changes to lose, and
  asking before `git push --delete` of an unmerged branch — of its two denials in about three
  weeks (ADR measurement), Claude reached the same effect another way once, and Claude Code's
  auto mode classifier refuses the same commands itself.
- Asking the user before a change to the Config, or to Claude Code's settings that may turn the
  Hooks off (`disableAllHooks`, `enabledPlugins`, `claude plugin disable`), and before
  `no-destructive-commands`' commands to ask about (until 2026-10-07) — the user allowed 11 of
  its 12 questions (ADR measurement): friction, not protection, and a question said yes to
  unread. Asking about every Bash command that names the Config, or every change to Claude
  Code's settings, asked more and taught the same.
- `protected-paths`, asking before Claude edits generated files, lock files or vendored code —
  Claude Code's own `permissions.ask` rules already do.
- `no-edits-outside-repo`, asking before a Write or an Edit outside the repo — Claude Code already
  asks before writing outside its working directories.

## Consequences

- A Config made before 2026-11-09 with `claude-hooks` or `checks` turns nothing off, and stays in
  the repo, read by nothing, until someone deletes it.
- Claude can turn a Check off only by turning bagheera off in Claude Code's settings, without a
  question.
- Nothing in the plugin stops a command that destroys work: Claude Code's permissions and its
  auto mode do.
- Revisit when a false alarm would make people turn bagheera off wholesale, or a session shows work
  destroyed that a Check would have stopped.
