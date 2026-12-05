# A team's Team reports go to a Team server it runs itself, masked by a Hook of bagheera's

Date: 2026-12-05

A team's lead needs the Stalls of everyone's sessions to improve its Harness (PRD team-retro). They
go to a Team server: an MCP server, a product of its own in a repo of its own, that the team runs
on its own premises; bunderlog hosts none, so no company's Team reports are in bunderlog's keeping,
and the team's legal side is the same as for any tool it runs. No plugin declares it: a project
names it `bunderlog-team` in its committed `.mcp.json`, and Claude Code's own approval, sign-in and
disabling of a project's MCP server decide, per person, whether it is reached. The plugins keep
their shape (ADR plugin): Python with the standard library, no Config (ADR config), nothing of
theirs listening on a network.

What leaves the machine is the Team report alone: text a headless session writes from `condense`'s
output (ADR transcripts), sent every 7 days without the person reading it, or by hand from a Retro.
Numbers alone would tell the lead that commands fail, not which or why; a report each person had
to read first would be sent by few. A Transcript, the Assessment's records and anything naming
the person never leave (PRD assessment).

Every Team report is masked by bagheera's `PreToolUse` Hook on the Team server's tools
(`mcp__bunderlog-team__.*`), not by a skill's text, so the rule holds whatever session sends it: the
headless one, a Retro, or Claude asked in any session. The Hook rewrites the tool's input as
`condense` masks, the home folder written `~`, git's `user.name` and `user.email` masked as whole
words outside the origin URL, cut to 8,000 characters, and keeps a copy of what it let through in
bagheera's data folder. Unlike a Check, which only denies and lets the call run where the plugin
fails (ADR checks), it fails closed: where `python3` is missing or the plugin raises, the call is
denied, since what it would let through is the Leak.

A Team report is sent on its own only to the server the person was told of: the notice before the
first Team report names the server's URL, and bagheera keeps it per repo on the machine. Where
`.mcp.json` names another URL for `bunderlog-team`, as anyone who can push to the repo can make it,
the person is told again, and nothing is sent on its own until then: Claude Code approves a
project's server by its name, so a changed URL would otherwise send the team's Team reports
somewhere new without a word.

A headless session that finds no tool of `bunderlog-team` among its own, the server down or not
signed in, stops at once and is logged failed, and a failed run is tried again no sooner than a day
later: each run may spend up to $3, and a server down for a week would otherwise cost one at every
session's end.

## Considered options

- A Team server bunderlog hosts — one less thing for a team to run, but bunderlog would keep other
  companies' data: their people's personal data, and their clients' code in a Stall's commands,
  under their NDAs.
- The Team server declared in bagheera's `.mcp.json`, its URL from an environment variable — the
  plugin would carry a server most projects don't have, failing to connect in each, and a URL per
  project is a Config by another name.
- A Team report in the repo, as an Inbox item or a file each person commits — no server, but the
  author shows in git, nothing counts a Stall across machines, and a session's text lands in a repo
  that may be public.
- A Team report filed through the team's tracker connector, as the `ticket` skill files — no
  server, but each is filed under the person's name, and nothing counts across Team reports.
- Only numbers, counted by a script with no model — free and with no text to leak, but the lead
  sees that something fails, not what to fix.
- Each Team report read by its person before it is sent — no unread text leaves, but coverage
  rests on everyone remembering.
- Masking by the skill's text, or by the detached process before the headless session sends — a
  Team report sent by hand, or from another session, would skip it.
- Failing open where the plugin fails, as the Checks do — the Team report would leave unmasked.

## Consequences

- Session text leaves the person's machine for the first time in bunderlog: what `condense` can't
  mask (a hex Secret nothing names, a password of letters only, ADR transcripts) can reach the Team
  server, and so can fragments of the team's code in a Stall's commands.
- A machine where `python3` fails sends no Team report, by hand either.
- Anyone who can push to the repo can point `bunderlog-team` elsewhere; the second notice is the
  only guard, and someone who ignores it consents.
- The Team server's tools' names and the Team report's fields are not settled here: they wait for
  the Team server's PRD (Inbox).
- Revisit when a Secret or a person's name is found in a Team report, or when Claude Code approves
  a project's MCP server by its URL as well as its name.
