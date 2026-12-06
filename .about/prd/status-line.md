# The Status line shows the session's work not yet committed or pushed, and when to restart

## Problem

What a session leaves undone in its own clone, and what it runs, shows only when someone asks: a
file changed and not committed, or a commit not pushed, in a `implement` worktree or on the branch in
front of the person, waits for `git status`; and a session that runs an older bagheera than is
installed tells only Claude, through a Hook's text, which Claude may or may not pass on (on
2026-11-11 a session here ran 0.51.1 with 0.52.0 installed).

The 5-hour and 7-day Usage figures are the account's, but Claude Code gives each session only what
its own last reply said: a new session shows neither until Claude Code has fetched them, a minute
or two after it starts, and a resumed one shows those of its last reply, a 7-day figure behind the
other sessions' and no 5-hour at all where its window began since (on 2026-11-11, `◷ 80% Sun` in a
resumed session beside `◷ 3% 18:50 · ◷ 81% Sun` in another).

## Users

- Each person who set bagheera's Status line (ADR status-line).
- Not for: a person with a Status line of their own; `git status` and `doctor` tell them the same.

## Success signal

The maintainer, asked after a week of use, names a commit, push or restart the line made them
do that they would otherwise have done later or not at all.

## Scope

- In the folder the line shows the branch of, one space after the branch, grey, each only when it
  isn't 0:
  - `±N`: the entries `git status --porcelain` lists, so a file staged and changed again counts
    once, and an untracked folder once.
  - `↑N`: the commits on what is checked out that aren't on its upstream; without an upstream, or
    with one that is gone, or on a detached HEAD, those not on `origin/HEAD`; with neither, none.
    It counts against what the clone last fetched: nothing is fetched.
- `⇡` and the version installed, its patch only where not 0 (`⇡ 0.54`, `⇡ 0.54.2`), yellow, after
  PRD visibility's `⧗` and `⚑` and before the model, while the session runs an older bagheera than
  Claude Code records as installed for its project, as `doctor` compares them (ADR doctor). The
  session's version is the one its session start ran, even once a later session's start points the
  Status line's link at a newer copy (ADR binary). The Release gives every plugin one version, so
  bagheera's stands for all three.
- `⤓` and the version released, its patch only where not 0 (`⤓ 0.72`, `⤓ 0.72.1`), yellow, after
  `⇡`, while Claude Code's clone of the marketplace holds a newer bagheera than it records as
  installed for the project, which an update, `/bagheera:setup`'s among them, installs. The clone is
  as fresh as Claude Code last refreshed it; the line reads its files and asks GitHub for nothing.
  Where the clone or a file on the way isn't there or has another shape, `⤓` doesn't show.
- The 5-hour and 7-day Usage figures show the latest any session of the person's got from Claude
  Code, kept in the plugin's data folder: of what Claude Code gives the session and what is kept,
  the highest percentage whose reset is still ahead, since use only grows until the limit resets;
  one whose reset has passed shows nowhere.
- The line runs `git` for `±` and `↑` each time it draws, and waits for it at most 150 ms; past
  that, it shows the counts it last got in that folder, or none, and a `git` in the background
  keeps them for the next draw.
- Where the line doesn't fit, PRD visibility's order holds (the details, then the model); `±N`,
  `↑N`, `⇡` and `⤓` stay. Past that, the folder's name is cut short with `…`, then the figures go.
- ADR status-line and the glossary's Status line are rewritten with the change that builds this,
  with PRD visibility's.

## Non-goals

- Commits behind the upstream (`↓N`): they need a fetch, and without one they mislead.
- A branch not checked out, and another project's uncommitted work.
- Fetching the limits itself: it would open a socket each draw, and Claude Code fetches them.
- Telling one account's limits from another's on the same machine: they are kept as one.
- The session's cost, lines added and removed, the Output style, Claude Code's version: they
  change no decision, or seldom, and take room every time.

## Anti-goals

- The line draws slower than PRD visibility's budget, or blank, because `git` is slow or fails.

## Acceptance criteria

- In a clone with 2 files changed, one of them staged and changed again, and an untracked folder
  of 3 files, the line shows `±3`; with none, no `±`.
  → test: tests/bagheera/test_statusline.py "Work.test_changed"
- On a branch 2 commits ahead of its upstream, the line shows `↑2`; on one with no upstream, or
  a detached HEAD, 2 commits past `origin/HEAD`, `↑2`; with neither, no `↑`.
  → test: tests/bagheera/test_statusline.py "Work.test_ahead"
- A session that started on 0.51.1 shows `⇡ 0.52` once 0.52.0 is installed for its project and
  another session has started on 0.52.0; a session that started on 0.52.0 doesn't.
  → test: tests/bagheera/test_statusline.py "Restart.test_restart"
  → test: tests/bagheera/test_statusline.py "Restart.test_recorded"
- With 0.71.0 installed for the project, the line shows `⤓ 0.72` once Claude Code's clone of the
  marketplace holds 0.72.1, yellow, after `⇡`; with 0.71.0 there, no clone, or bagheera listed
  with a source outside the clone, no `⤓`.
  → test: tests/bagheera/test_statusline.py "Update.test_update"
- With `git` made to take 1 s, the line draws within 300 ms, with the counts from the draw before,
  or with none on the first.
  → test: tests/bagheera/test_cli.py "Line.test_slow_git"
  → test: tests/bagheera/test_statusline.py "Work.test_slow"
- Drawing the line opens no socket and runs no `git fetch`, checked by a test that fails any.
  → test: tests/bagheera/test_cli.py "Line.test_offline"
- In 120 columns, in `claude-plugins` on `main` with `±`, `↑`, `⇡` and PRD visibility's `⧗` and
  `⚑`, the line shows all of them, every number with its details, and the model.
  → test: tests/bagheera/test_statusline.py "Fits.test_all_in_120"
- In a line too narrow for all of it, `±N`, `↑N` and `⇡` stay while the details and the model go.
  → test: tests/bagheera/test_statusline.py "Work.test_shown"
  → test: tests/bagheera/test_statusline.py "Fits.test_all_in_120"
- A session given no limits shows `◷ 3%` and `◷ 81%` once another session was given them; one
  given 7-day at 80% and no 5-hour shows the 3% and the 81% another was given in the same windows;
  a session given 4% after its 5-hour window reset shows 4%, not the 3% kept; and a limit whose
  reset has passed shows in none.
  → test: tests/bagheera/test_statusline.py "Limits.test_latest"
  → test: tests/bagheera/test_statusline.py "Limits.test_reset"
- Outside a repo, the line shows no `±` and no `↑`.
  → test: tests/bagheera/test_statusline.py "Work.test_outside"
- `±N` and `↑N` are grey, as work in progress is, and `⇡` is yellow.
  → test: tests/bagheera/test_statusline.py "Work.test_shown"
- The project's folder is light cyan and the branch light blue, as Claude Code draws inline code.
  → test: tests/bagheera/test_statusline.py "Render.test_folder"
  → test: tests/bagheera/test_statusline.py "Work.test_shown"
  → test: tests/bagheera/test_statusline.py "Restart.test_restart"
- In this repo, the whole line, with PRD visibility's part, draws in under 300 ms on the
  maintainer's machine, checked by hand.
