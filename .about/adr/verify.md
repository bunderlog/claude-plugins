# A Verification is louie's verifier, one per source, run by the `verify` Workflow when asked

Date: 2026-12-12

A change can depart from what the project agreed (an ADR, a glossary term, a Guideline's rule, an
Ticket's or PRD's acceptance criteria) without breaking a test, and the session that wrote it is the
one least likely to see it. Claude Code's own code review hunts bugs, and its `/verify` runs the
change to see it work; neither knows anything of `.about/`. So louie ships one agent,
`agents/verifier.md`, which checks a change against these in a context of its own and reports each
departure with `file:line`. It doesn't hunt bugs, which the code review does. Inside an `implement`
or `merge` run nobody runs that code review before the pull request or the merge, so there louie's
`louie:reviewer` does, beside the verifiers each round, and a bug it finds is reworked as a blocking
departure is (PRD implement, PRD merge). It is not a verifier: it looks for bugs, not for what the
project agreed, and reads no `.about/`.

The `verify` Workflow runs four of it at once, one per source: the ADRs, the glossary, the
Guidelines and the acceptance criteria, each told its one source and returning its findings in a
schema; the script, not a model, joins them into one report and decides the verdict: it fails on a
departure that blocks or a criterion not met (PRD implement). So the user has `/louie:verify`, and
`implement` and `merge` run the same Workflow as a stage. Where the session has no Workflow tool, as
on Pro until Workflows are turned on, Claude runs the agent by its name instead, checking every
source in one context. A Verification runs only when the user asks or agrees, or as a stage of an
`implement` or `merge` run they started, as it is a whole run's tokens. Claude offers one, in a line
and once, at the end of a task that serves a Ticket or a PRD with acceptance criteria, before its
commit or PR: there it has criteria to check against, and few tasks have one. The Workflow's
description says so, and a line in `principles`' On every task, which session start prints in every
session (ADR guidelines): on 2026-11-02 the description alone made Claude offer it in 3 of 3 runs on
Opus but 0 of 3 on Sonnet, the line in 3 of 3 on both, and without the plugin in none
(`evals/verify/offer`, run against the skill's description, which the Workflow's `whenToUse` now
carries). By default it looks at the current branch's commits since the default branch, plus the
working tree; a commit range, a branch or a PR given overrides that. It checks the criteria of the
Ticket or PRD it is given, or else of the one the branch's name, its commits or its files point to,
and says so when it finds none rather than guessing. Checking a built feature's whole PRD, every
criterion's test link, stays the `prd` skill's (ADR prd): a Verification looks at the criteria one
change serves.

Its tools are Read, Grep, Glob and Bash, for git and the tracker's client; that it writes nothing
holds only by its prompt, since a plugin's agent can't set a permission mode and Bash can write. Its
findings are its reply: the session that asked decides with the user what to fix, and sends what is
left for later to the Inbox, as `principles` says for a code review's findings (ADR inbox). What it
can't check by reading, whether the change works when run, it names for `/verify`. It runs on Claude
Sonnet, whatever the user's model: across 21 Workflow runs to 2026-11-22, all on Claude Opus 5.5,
the verifiers cost about $28 of $57, and the one case of the verifier finding a departure, run by
hand on 2026-11-02 (`cancel_purchase` where the glossary avoids "purchase"), scored 0.67 with the
plugin on both. It runs at effort medium, not the session's: on 2026-12-05, on a change seeded with
five departures (an ADR, the glossary, `python.md`, a criterion with no test, one not done), three
runs each found all five on Sonnet at medium for $0.092 a run, on Sonnet at xhigh for $0.134, and 14
of 15 on Opus at low for $0.109, checking every source at once rather than one. Nothing turns it off but louie itself: a plugin's agent and Workflow can't be hidden
from one project anyway.

Session start's context doesn't reach a subagent, so the plugin adds a `SubagentStart` Hook for
the agent alone (`^louie:verifier$`): the plugin's `subagent-start` gives it the Guidelines index
session start prints, with a line too for each that fits but a Hook gives, since no such Hook
reaches the agent. A Workflow's verifier gets it too: 108 of the 112 from 2026-11-13 to
2026-12-12 did, the other 4 in one run on Claude Code 2.1.311. Where `python3` is missing or the
plugin fails, the agent starts without the index, takes louie's folder from Claude Code's
`plugins/installed_plugins.json` and reads the Guidelines that fit itself.

## Considered options

- The verifier at the session's effort (until 2026-12-05) — no setting, but at xhigh it found no
  more than at medium, for about a half more.
- The verifier on Opus at effort low — Anthropic's measurements on coding put it level with Sonnet
  at its default for a little more; on the seeded change it cost more than Sonnet at medium and
  missed a departure once.

- Four agents: analyzing a Ticket, implementing, reviewing and testing (reviewing until
  2026-11-18, now `louie:reviewer` inside `implement` and `merge` only, as above) — analyzing is what the
  built-in Explore and the `debugging` Guideline do already, with the conversation the session
  has and an agent lacks; implementing in an agent hides the work from the user, who can no longer
  steer it; testing is the project's checks' and building test-first's, and what remains of it,
  checking the criteria, is this agent's.
- A pipeline from Ticket to tested change (until 2026-11-10) — each repo's flow is its own, as for
  `ship` (ADR tickets); PRD implement's `implement` takes it from what the project names, its checks
  command, commit format and tracker.
- Bugs too — one run instead of two, but a copy of the code review in a longer prompt; inside
  `implement` the reviewer is an agent of its own for that reason.
- `louie:reviewer` as a fifth agent in the `verify` Workflow, or a bug-hunting command of louie's
  own (rejected 2026-11-24) — one report in a schema for agreements and bugs, but one more agent in
  every run, and Claude Code's `/code-review` already hunts bugs outside `implement` and `merge`;
  checking a change by hand is `/louie:verify` and `/code-review` both.
- Claude Code's own code review as `implement`'s review — no setup, but its answer is prose the
  script can't decide on, where the reviewer's is a schema of findings, each a bug or not.
- The verifier on the user's model, as the Session review is (until 2026-11-22) — no setting to
  learn, but the run's dearest step paid Opus prices for reading text against text.
- Claude running it by itself after each task — catches more, at a run's cost nearly every time.
- Run only when the user asks, never offered (until 2026-11-02) — in about 200 sessions in five
  projects up to 2026-10-30 neither the skill nor the agent ever ran, by the user or by Claude.
- Offered after every non-trivial edit of code — catches more, but offered nearly every session,
  it soon goes unread.
- Offered before a PR only — never, in a project that commits straight to `main`.
- Only the agent, with no skill — no `/louie:verify`; the user would have to know
  `@agent-louie:verifier`. Where Workflows are off, that is how it is, and Claude offers the agent
  by name.
- The `verify` skill running the one agent with `context: fork` (until 2026-11-10) — one context
  read every source, the agent judged its own verdict, and `implement` would have needed its own
  copy of the Verification.
- Only a skill forked onto `general-purpose` — no agent file, but its tools can't be limited.
- The diff put into the prompt by the skill, with no Bash — truly unable to write, but a large
  diff fills the prompt, and a PR or a run by the agent's name has none.
- Writing its findings to the Inbox itself — it would need Edit, and what the session fixes a
  minute later would still land there.
- The agent finding the Guidelines itself always, or the caller passing them — the first copies
  the index's rules into a prompt, so it is only the fallback where the Hook doesn't run; the second
  is forgotten, and a run by the agent's name has none.
- `review` for the name — the word is a Session review's, a Retro's and a code review's already
  (ADR inbox).

## Consequences

- The agent's and the Workflow's descriptions are in every session, the project's using them or
  not.
- A Verification can still write through Bash if its prompt is ignored; the user's permission
  rules are what stop it.
- A task that serves a Ticket or PRD ends with one more line, the offer, though the user may
  decline it every time.
- Revisit when Claude Code lets a plugin's agent set its permissions, users ask to verify every
  change without asking, a measurement finds the offer declined nearly every time or never
  made, or a departure a Verification on Sonnet missed reaches main.
