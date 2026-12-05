# A team improves its Harness from the Stalls of everyone's sessions

Status: proposed

## Problem

A Retro finds the Stalls of one person's sessions, on their machine, when they ask for it, and
what it found stays there. Whoever keeps a team's Harness (its projects' Setups, the issues it
files on bunderlog's plugins) sees only the Stalls of their own sessions, so a Stall that recurs
across people or projects is fixed late, in one project at a time, or never.

## Users

- Whoever keeps the team's Harness, called the lead here: they change the projects' Setups, and
  file what belongs to bunderlog or Claude Code.
- Everyone in the team whose sessions are counted: their Stalls reach the lead without their doing
  anything, they are told so before the first Team report, and can refuse.
- Not for: watching or judging people. A Team report names nobody and counts no one's work; it is
  about what the Harness costs, not what a person did. Nor for bunderlog's maintainer, whose
  figures are the Assessment's and stay on the machine (PRD assessment).

## Success signal

In a team with a Team server, changes to its Harness come from the Team reports: in its first
month, at least one change cites a Stall in two or more Team reports, and that Stall is gone from
the Team reports sent after the change.

## Scope

- **Team server**: kept in a repo of its own with its own PRD, run by the team on its own
  premises: the Team reports stay with the team, and bunderlog holds none. A project turns it on
  for everyone by committing it to its `.mcp.json` under the name `bunderlog-team`; no plugin
  declares it, and a project without it gets nothing of this feature. It offers two tools: one
  that takes a Team report, one that returns the Team reports the asker may read, of one repo or
  all, over a number of days.
- **On for a person**: sending is on in a repo for a person where Claude Code would load
  `bunderlog-team` for them there: approved by any of the ways Claude Code approves a project's
  MCP server, and not disabled. A repo without an origin sends nothing, as its Team reports could
  not be joined across machines.
- **Told first**: the first session with the user in a repo where sending is on is told once, at
  session start, what a Team report holds, the server's URL it goes to, every 7 days, and how to
  refuse; the repo is then marked told of that URL on that machine. No Team report is sent on its
  own from a repo not marked told, at the start of the session that ends, of the URL `.mcp.json`
  names then: a changed URL is told again (ADR team-server).
- **Sending on its own**: when a session with the user ends in a repo where sending is on and that
  was marked told before it began, bagheera's detached process, the one that starts the Session
  review, checks when this machine last sent a Team report of the repo, on its own or by hand; at
  7 days or more, or never, and with no such run still going, it starts a headless session that
  writes and sends one. That session reads, only through `condense` (ADR transcripts), the
  sessions with the user whose repo has the same origin, since that last Team report, at most 30
  days; it may read the repo's files (Read, Grep, Glob) to say where a fix lives, and may call the
  Team server's tool that takes a Team report; nothing else. It changes nothing in the repo: no
  edit, no commit, no Proposal.
- **A Team report**: one text, holding the repo's origin URL, the days it covers, the sessions
  counted, bagheera's version; up to 5 Stalls, each with what happened, how often and in how many
  sessions, its cost in tokens (ADR transcripts), the fix, and where the fix lives: this project's
  Setup, a person's own rules, one of bunderlog's plugins, or Claude Code; and the numbers
  `condense` summarizes over those sessions: failures by kind, interrupts, refused calls, each
  Check's denials and what followed, tokens per tool. No person's name, email, user name or
  machine.
- **Before it leaves**: every Team report sent to the Team server, on its own or by hand, whatever
  session sends it, is masked as `condense` masks; the home folder in a path is written `~`; git's
  `user.name` and `user.email`, each as a whole word, are masked outside the origin URL; and it is
  cut to 8,000 characters. A copy of each, as sent, stays in bagheera's data folder.
- **Refusing**: a person refuses by disabling `bunderlog-team` for themselves as Claude Code
  allows, such as listing it in `disabledMcpjsonServers` in their `.claude/settings.local.json`.
- **By hand**: `/bagheera:retro`, in a repo where sending is on, offers at its end to send the
  Stalls it reported as a Team report, even before the repo is marked told; the person picks yes
  or no.
- **The lead's view**: `/bagheera:retro` asked for the team reads the Team server's Team reports,
  of every repo the lead may read or of one named, 30 days by default or a number given; groups
  alike Stalls across Team reports and repos; ranks them by the Team reports they are in times
  their cost in tokens; and recommends each fix as a Retro does, the same change for every repo
  the Stall recurs in. It applies only the fixes the lead picks, in the repo it runs in, and writes
  out the rest: the change for each other repo, or an issue for bunderlog or Claude Code.
- **A run's end**: the detached process waits for the headless session and logs it in a log of
  its own beside the Session review's `runs.log`, with the same fields: `started`, `ok` or
  `failed`, its cost and why it failed. One that finds no tool of `bunderlog-team` stops at once. A
  failed one is tried again at a session's end a day or more later, its window still starting at
  the last Team report sent. It may spend $3 (`--max-budget-usd`), as a
  Session review may.
- `doctor` shows, in a repo with `bunderlog-team` in its `.mcp.json`, whether sending is on, off
  because refused, or waiting for approval; the last Team report sent, with its copy's path; and
  the last run's result, with why it failed, a sign-in to the Team server included.

## Non-goals

- The Team server itself: how a team installs it, sign-in, who is in a team and who is its lead, a
  web panel, its price. Its own PRD.
- A Team server bunderlog hosts: the reports would be other companies' data in bunderlog's keeping.
- The team's own legal side as the one keeping its people's Team reports (personal data, a works
  council's consent): the team's, as for any tool it runs.
- A shared place for a fix every project needs, such as a team's own plugin: the lead gets the
  same change for each repo.
- A Team report per person, or anything that tells the lead who sent one.
- Sending the Assessment's records, or anything to bunderlog's maintainer: a fix in a plugin
  reaches them as an issue the lead files.
- The person reading a Team report before it is sent on its own.
- Sending from a machine where no session ends: a Team report rides on a session's end, not on a
  schedule.
- Anything at session start or in the Status line about sending, but the one notice before the
  first Team report.

## Anti-goals

- A Secret, or who the person is, reaches the Team server.
- The Team reports are used to rank or watch people rather than to fix the Harness.
- Ending a session gets slower.
- The Team reports cost a person more than $3 a week.

## Acceptance criteria

- In a repo where sending is on and marked told, a session with the user ends 8 days after this
  machine's last Team report of the repo: one headless session starts to write and send one. At
  6 days, with one still running, without `bunderlog-team` in `.mcp.json`, with it in
  `disabledMcpjsonServers` in `.claude/settings.local.json`, without an origin, or when a headless
  session ends: none starts.
- In a repo where sending is on and not yet marked told, the first session with the user is told at
  session start what is sent, where, how often and how to refuse; the second is not; and none
  starts at the first one's end. A Team report sent by hand in the first session is sent.
- The SessionEnd Hook reads neither `.mcp.json` nor any Transcript: with the server named, it does
  the same as without it, and the check happens in the detached process.
- The headless session is started with only `condense`, Read, Grep, Glob and the Team server's tool
  that takes a Team report allowed: an Edit, a Write or a `git commit` in it is denied.
- A Team report sent to the Team server, on its own or by hand, whose text held
  `AKIAIOSFODNN7EXAMPLE`, the home folder's path, and git's `user.name` and `user.email`, reaches
  the server with none of them but the origin URL whole; one of 20,000 characters reaches it as
  8,000; and bagheera's data folder holds a copy equal to what the server got.
- A Team report sent by hand 2 days ago means no headless session starts at today's session end;
  the next one's window starts at that Team report.
- The headless session's window, over sessions in two repos, a headless session, one in a louie
  worktree of the repo, and one 40 days old, holds only the sessions with the user whose repo has
  the repo's origin, the worktree's included, from the last 30 days and since the last Team report.
- A headless session that fails, by its budget or by the server's tool refusing the Team report,
  is logged `failed` with its cost and why; a session ending an hour later starts none, one ending
  a day later starts another, whose window starts at the same last Team report.
- With `bunderlog-team`'s URL in `.mcp.json` changed after the repo was marked told, the next
  session with the user is told again, naming the new URL, and none starts at its end.
- Where bagheera's Hook on the Team server's tools fails, the call sending a Team report is denied.
- `doctor` in a repo with `bunderlog-team` in its `.mcp.json` shows sending on, with the date and
  copy of the last Team report sent; with it in `disabledMcpjsonServers`, off; not yet approved,
  waiting for approval; and the last run's failure with its reason. Without the server in
  `.mcp.json`, it shows nothing of this feature.
- `condense`'s summary of several sessions counts their interrupts and each Check's denials with
  what followed.
- Each Stall in a Team report names where its fix lives: this project's Setup, a person's own
  rules, one of bunderlog's plugins, or Claude Code.
- In an eval session of `/bagheera:retro` in a repo where sending is on, the reply ends by offering
  to send its Stalls; without the server, it doesn't.
- In an eval session of `/bagheera:retro` for the team, given three Team reports, each Stall at the
  same cost, of which two hold the same Stall in other words, that Stall comes first, counted in 2.
- In an eval session of `/bagheera:retro` for the team, given Team reports from two repos holding
  the same Stall, it recommends one change naming both repos, applies it in the repo it runs in,
  and writes it out for the other.

## Open questions

- The two tools' names and the Team report's fields: settled with the Team server's PRD, into ADR
  team-server.
