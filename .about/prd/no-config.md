# bunderlog's plugins work without a Config of their own: each part is on where Claude Code turns its plugin on

## Problem

A project turned the plugin's parts on and off in a Config, a file the plugin created in the repo
at a clone's first session, with its own YAML parser and about 1,300 lines that only read it and
wrote Claude Code's settings from it; a teammate's clone got a Config before anyone decided on it,
and what was on differed from project to project for no reason anyone recorded (PRD harness: no
Config, Claude Code's settings are the only switch).

## Users

- Everyone in a project: whatever plugin Claude Code turns on there, they get all of it, the same
  in every project.
- Each person: their Output style and Status line are theirs, in their own settings.
- Not for: a project that wants one part of a plugin off; it turns that plugin off.

## Success signal

No plugin reads or writes a settings file of its own, and no plugin's session start writes a file
in a project.

## Scope

- What each key of the old Config became:

  | Key | Became |
  | --- | --- |
  | `claude-hooks` | bagheera's Checks in Hooks, each always on (ADR checks) |
  | `guidelines` | louie's Guidelines, each given where it fits, as below |
  | `output-style` | the person's own `outputStyle`; session start writes none (ADR output-styles) |
  | `status-line` and its bars and thresholds | the person's own `statusLine`; the line draws its default figures at their default thresholds (ADR status-line) |
  | `session-review` | bagheera's Session review, run in every repo with bagheera on (ADR session-review) |
  | `format-on-edit` | gone: a project adds its own `PostToolUse` Hook (ADR format-on-edit, PRD project-setup) |

- Guidelines without a switch: louie's Hooks give each by its task's signal, and its session start
  names those that fit the repo by its files, once per session start (ADR guidelines); outside a
  repo, none.
- Where no settings file Claude Code reads (the person's, the project's or the clone's local) sets
  an `outputStyle`, or a `statusLine`, bagheera's first session start in a clone tells Claude to
  offer the person, once, to add bagheera's: to `~/.claude/settings.json` where bagheera is on
  there, else to the clone's local settings, never the committed ones. Where a settings file still
  picks `baloo:short-replies`, it tells, once, to pick `bagheera:short-replies` there. A headless
  session says nothing of either and leaves the telling for the next.
- bagheera's `doctor` names, for the person to remove, a `statusLine` in a clone's
  `.claude/settings.local.json` whose command ends `# managed by baloo`, and an `outputStyle` of
  `baloo:short-replies` there.

## Non-goals

- Removing what an earlier baloo wrote into the projects: setting each project up does (PRD setup).
- Writing the person's `~/.claude/settings.json` for them: session start only offers the lines.
- A simpler Session review: ADR session-review.

## Anti-goals

- A part of a plugin that a project can turn off only by editing a file the plugin owns.
- A session start writing into a project, tracked or not.

## Acceptance criteria

- louie's session start names the Guidelines that fit the repo, and a Read of a `.ts` file gives
  the `typescript` Guideline once in the session.
  → test: tests/louie/test_session_start.py "test_guidelines"
  → test: tests/louie/test_cli.py "test_gives_guidelines"
- Where no settings file sets `outputStyle` or `statusLine`, the first interactive session start
  in a clone offers both, and the next says nothing of them; where both are set, it says nothing;
  a headless session start says nothing and the next interactive one still offers them; with
  bagheera on only in the clone's local settings, the lines are offered for that file.
  → test: tests/bagheera/test_session_start.py "test_personal"
  → test: tests/bagheera/test_session_start.py "test_personal_local"
- Where a settings file picks `baloo:short-replies`, the first interactive session start tells to
  pick `bagheera:short-replies` there, and the next says nothing of it.
  → test: tests/bagheera/test_session_start.py "test_old_output_style"
- A session's end in a repo starts a Session review.
  → test: tests/bagheera/test_cli.py "test_session_end"
- Claude's edit runs no formatter of the plugin's.
  → test: tests/louie/test_cli.py "test_format_on_edit"
- In a fresh repo, no file under the repo's folder, `.git/` included, is created or changed by
  bagheera's or louie's session start.
  → test: tests/bagheera/test_session_start.py "test_writes_nothing"
  → test: tests/louie/test_session_start.py "test_writes_nothing"
- `doctor` names a `statusLine` or an `outputStyle` an earlier baloo wrote into
  `.claude/settings.local.json`, and not the person's own there.
  → test: tests/bagheera/test_doctor.py "test_left_in_local"
