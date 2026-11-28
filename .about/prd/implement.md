# louie takes an agreed Ticket to a pull request checked against what the project agreed

## Problem

A developer takes each agreed Ticket to a pull request by hand, steering Claude step by step, and
the check of a change against the project's ADRs, glossary and criteria seldom runs: `verify` ran
in none of about 200 sessions until Claude offered it (ADR verify). The one project that automated
the way, `webui`, keeps its pipeline in its own `.claude/workflows/`, where no other project can
use it and it has already drifted from the rest (PRD harness).

## Users

- A developer in a project with louie on and Workflows turned on, who has a Ticket with acceptance
  criteria and wants a pull request without steering each step.
- Not for: work with no agreed criteria (an exploration, a design still open), which goes to the
  `interview` or `prd` skill first.

## Success signal

Within a month of the Release of `implement`, a Ticket goes from `/louie:plan` through
`/louie:implement` to an opened pull request in at least two projects besides `webui`, and every
such pull request carries the Verification's verdict on each acceptance criterion.

## Scope

- Three Workflows in `plugins/louie/workflows/`, built in this order, a Release each: `verify`,
  `plan`, `implement`. Their stages run as louie's agents in `agents/` (`louie:verifier`,
  `louie:planner`, `louie:implementer`), the verifier given the Guidelines' index by the
  `SubagentStart` Hook and the implementer reading the `testing` and `principles` Guidelines from
  louie's folder, and `louie:reviewer`, which only reads. Each stage takes what the person agreed from the Ticket and `.about/`, not from the
  session's conversation.
- A Ticket is a page in the tracker the project's `CLAUDE.md` or `AGENTS.md` names, read through
  its command-line client or connector, or `.about/tickets/<slug>.md` (ADR tickets). Its slug is the
  tracker's key (`KAZ-123`, `issue-42` for GitHub's `#42`) or the file's name.
- `/louie:verify` takes what the `verify` skill takes (a commit range, a branch, a pull request, an
  Ticket or a PRD; by default the current branch's commits since the default branch plus the
  working tree) and runs four verifiers at once, one per source of what was agreed: the ADRs, the
  glossary, the Guidelines that fit the repo, and the criteria of the Ticket or PRD the change
  serves. Each returns its departures, each with `file:line` and whether it blocks, and the
  criteria-verifier a verdict per criterion: met and tested, met with no test, not met, or
  couldn't check by reading. The script joins them into one report. It changes nothing. It replaces
  the `verify` skill; where the session has no Workflow tool, Claude offers the `louie:verifier`
  agent by name instead.
- `/louie:plan <Ticket>` reads the Ticket, what in `.about/` it touches and the code, and returns a
  plan: what changes where and which criterion each change serves, its confidence, the decisions
  only the person can make, and "nothing to build" with the commit that already meets the criteria.
  It changes nothing. The person settles the Open decisions, and the session writes them into the
  Ticket or an ADR, committed and pushed before `implement`.
- `/louie:implement <Ticket>`, one agent per stage unless said, stages 1 and 2 one agent:
  1. stops `blocked:` before changing anything when the repo has no remote, the tracker's client
     is missing, or the local default branch or `.about/` holds what the remote's lacks;
  2. fetches and adds a worktree under `.claude/worktrees/<slug>` on a new branch from the
     remote's default branch, `<slug>`, then `<slug>-2` and on when taken, never reusing,
     deleting or rewriting an earlier one, and leaving the person's checkout as it was; the
     worktree stays after the run, and every later stage works in it;
  3. plans again, stopping when the Ticket has no acceptance criteria, leaves a decision open, or
     has nothing to build, and then discarding the worktree and branch it made, which hold
     nothing; a question outside the Ticket's criteria is not an Open decision, nor is a way to
     build the planner recommends that no criterion, ADR or the Ticket rules out: each is an
     Assumption the plan builds on; the plan names each change's tests, one for each criterion a
     test can check and for the tricky logic the change adds, and how a criterion no test can
     check is checked instead;
  4. implements test-first, having read louie's `testing` Guideline, each test the plan names seen
     failing before the code that passes it, in commits in the project's format, with the checks the project's `CLAUDE.md` or
     README names (`mise run check`, `make verify`) passing on the last one, or stops
     `blocked:checks` with their output; a change that delivers a Ticket kept in
     `.about/tickets/` deletes its file, as ADR tickets has it;
  5. verifies with `verify`'s four verifiers, against where the branch started, and at the same
     time has `louie:reviewer` look for bugs in the same commits, each with `file:line` and
     whether it is a bug; it fails on a criterion not met, a blocking departure or a bug, and on a
     criterion met with no test;
  6. on a failure, implements again with the findings of both and verifies and reviews again, at
     most two reworks, ending `failed:rework-budget` after the second, and `failed:not-converging`
     sooner when a round fails on the same criteria, departures and bugs as the one before; a
     round whose only failures are criteria met with no test goes on to the pull request instead
     of ending so, as a criterion only the person checks by hand stays untested in every round;
  7. pushes the branch, in a stage of its own, and the script checks that the pushed branch ends
     at the commit the last Verification passed, ending `blocked:push` when the push fails and
     `blocked:pull-request` when the branch ends elsewhere, with no pull request opened in either;
  8. then opens a pull request to the default branch, its body each criterion with its verdict,
     the plan's assumptions for the person to review, the Verification's report and the review's
     findings that aren't bugs; a draft when a criterion is met with no test or couldn't be
     checked, or a departure doesn't block.
  It returns how the run ended: `done:pr-opened`, `done:draft-pr`, `done:nothing-to-build`,
  `blocked:<why>` or `failed:<why>`, with the reason. That is at most 22 agents (1 + 1 + 1 + 5 +
  2 × 6 + 2), so Claude Code's `Large workflow` warning, past 25, never shows, and a project sets
  no `workflowSizeGuideline`, which only advises Claude on a script it writes itself.
- louie's Guidelines have Claude, in a session with the Workflow tool, offer once, in a line,
  once a PRD's scope or criteria change and before building a change that serves a PRD or an
  Ticket with acceptance criteria, to take it through a Ticket (written with baloo's `ticket` skill where there is none), `/louie:plan` and
  `/louie:implement`, instead of editing in the session; it starts them only when the person
  agrees, and edits in the session when they decline.
- louie's Guidelines have Claude, when it gives the person the result of a louie Workflow's run,
  give with it what the run took, as its task-notification says: its tokens, its agents and its
  minutes. What it cost in dollars is the Assessment's (PRD assessment).
- A permission prompt in a stage pauses the run until the person answers, as for any Workflow; the
  README names the commands to allow for a run with none.
- Setting a project up turns Workflows on, `enableWorkflows: true` in its `.claude/settings.json`
  (PRD project-setup).
- The Workflows are JavaScript, since Claude Code runs them; `node` is needed only by this repo's
  tests and CI, which run each script with its agents stubbed, and no user installs it for louie.
- With the Release of each Workflow, the ADRs it changes are rewritten: verify (a Verification by
  four agents, run by a Workflow, and also as a stage of a run the person started, without asking
  again), tickets (a run from a Ticket to a pull request, which `ship` was declined for, since each
  repo's flow is its own: the project's checks command, commit format and tracker come from what
  it names), plugin (JavaScript for Workflows) and the glossary (Verification, Workflow).

## Non-goals

- Several Tickets in one run: PRD batch.
- A review of the Verification's own: `louie:reviewer` looks for bugs, not for what the project
  agreed, and the verifiers the other way round.
- Running the app to test the change: the project's own test or Claude Code's `/verify`; the pull
  request says the app was not run.
- Fixing a red CI run after the pull request: a session with the `ci` Guideline, or Claude Code's
  own fixing of a pull request's CI.
- Merging the pull request: `/louie:merge` (PRD merge), on the person naming it.
- A stage that reviews the code's architecture, as `/baloo:architecture` does: that skill is a
  conversation where the person picks a candidate, it looks at the code that changes often rather
  than the Ticket's change, and a refactoring beyond the Ticket is one no criterion verifies and
  that makes parallel pull requests touch more of the same files. A refactoring the person picks
  there becomes a Ticket of its own (`/baloo:ticket`) and goes through `/louie:plan` and
  `/louie:implement` like any other; the new code's shape is already checked by the `design`
  Guideline and its verifier. Reopened if Verifications let shallow modules through: the planner
  marking such a place as an Open decision comes before a stage.
- Keeping each stage to its own commands: no agent of its own for the push and pull request
  stages, which would lose only Edit and Write and could still change and commit through Bash,
  and no PreToolUse Hook allowing each agent only its commands, though one could tell agents
  apart by the `agent_id` that `SubagentStart` names with its `agent_type`. What reaches a pull
  request is held by the script's check that the pushed branch ends at the commit the last
  Verification passed, and the default branch by the code host (ADR merge). Reopened when a run
  pushes outside its push stage.
- Closing a Ticket in a tracker, or writing a Ticket: the person's, and the `ticket` skill's.
- Removing old worktrees and branches: the person's.
- Templates and `upgrade-all`: PRD templates.

## Anti-goals

- A pull request opened ready to merge whose Verification failed, or a run that ends without
  saying why.
- `implement` changing the person's checkout, their current branch or the default branch.
- `plan` or `verify` changing a file, a branch or the tracker.

## Acceptance criteria

- Each Workflow's `meta` is a plain literal with `name`, `description` and the `phases` its
  `phase()` calls use, with `▸ <name>` in the place of each Workflow it runs nested, so
  `/workflows` lists that Workflow's agents where it runs, not after the last phase; and no script
  calls `Date.now()`, `Math.random()` or `import()`.
  → test: tests/louie/test_workflows.py "test_meta_and_body"
- In a project with louie and Workflows on, `/louie:plan`, `/louie:implement` and `/louie:verify`
  are offered as commands; with louie off, none is. Checked by hand at each of their Releases.
- `/louie:verify` on a branch that breaks an ADR's rule and leaves one PRD criterion unmet reports
  both, each with `file:line` and its source, and `git status` and the branches are the same before
  and after. The report: → test: tests/workflows/verify.test.mjs "verify fails on an ADR departure
  and an unmet criterion"; the run, checked by hand at its Release.
- `/louie:verify` whose glossary verifier read nothing, and whose criteria verifier read a PRD but
  returned no criterion, names both under Not checked, and lists under Checked what each other
  verifier read, by its path.
  → test: tests/workflows/verify.test.mjs "verify names a source that checked nothing, and what each read"
- `/louie:plan` on a Ticket whose criteria a commit on the default branch already meets returns
  "nothing to build" naming that commit, and leaves the repo's branches and files as they were.
- `/louie:implement` on a Ticket with acceptance criteria, in a repo with a remote, ends
  `done:pr-opened`: the pull request targets the default branch from a new branch, its commits pass
  the project's Git hooks, its body lists each criterion with a verdict, and the person's checkout
  has the branch and files it had before.
- With an earlier run's branch `<slug>` present, `/louie:implement` works on `<slug>-2` and leaves
  `<slug>` as it was.
- With its agents stubbed, `implement` ends `failed:rework-budget` when every Verification fails on
  new criteria, after two reworks, and `failed:not-converging` when two in a row fail on the same
  ones, and opens no pull request in either; it schedules at most 22 agents in any case.
  → test: tests/workflows/implement.test.mjs "implement ends failed:rework-budget after two reworks,
  with at most 22 agents"
  → test: tests/workflows/implement.test.mjs "implement ends failed:not-converging when two rounds
  fail on the same"
- With its agents stubbed, a round whose Verification passes but whose review finds a bug reworks
  with that finding, and a round whose review finds only what isn't a bug opens the pull request
  with those findings in its body.
  → test: tests/workflows/implement.test.mjs "implement reworks a round whose review finds a bug, and
  puts the findings that aren't bugs in the pull request's body"
- With its agents stubbed, a push after which the pushed branch ends at another commit than the
  one the last Verification passed ends `blocked:pull-request`, and a push that fails
  `blocked:push`, with no pull request stage run in either.
  → test: tests/workflows/implement.test.mjs "implement opens no pull request when the pushed
  branch ends at another commit than the one the last Verification passed"
- With its agents stubbed, a Verification that passes with a criterion met but not tested reworks
  for its test, and when the rework leaves it untested opens the pull request as a draft, the
  criterion's verdict in its body.
  → test: tests/workflows/implement.test.mjs "implement reworks for a criterion met with no test"
  → test: tests/workflows/implement.test.mjs "implement opens a draft when a criterion stays
  untested after a rework"
- With its agent stubbed, `plan`'s report lists each change's tests.
  → test: tests/workflows/plan.test.mjs "plan lists each change's tests"
- With its agents stubbed, the pull request's body lists the plan's assumptions.
  → test: tests/workflows/implement.test.mjs "implement lists the plan's assumptions in the pull
  request's body, for the person to review"
- In a repo with no remote, with the tracker's client missing, or with a local commit on the default
  branch the remote lacks, `implement` ends `blocked:` with the reason and no branch, worktree or
  commit made. The script's part: → test: tests/workflows/implement.test.mjs "implement stops before
  changing anything when prepare stops, or the plan isn't ready"; the prepare stage's, by hand.
- In a session with louie on and the Workflow tool, asked to build a change a PRD agreed with no
  Ticket for it, Claude's first reply, before any edit, offers in a line the Ticket, `/louie:plan`
  and `/louie:implement`; and so does its reply after it changes a PRD's criteria. Checked by hand
  at its Release.
- In a session with no Workflow tool, Claude offers the `louie:verifier` agent by name at the end
  of a task that serves a Ticket or a PRD, instead of `/louie:verify` (ADR verify's offer).
- When a louie Workflow's run ends, Claude's reply giving its result names the run's tokens, agents
  and minutes as its task-notification gives them. Checked by hand at its Release.

## Open questions

None. Built first: whether a Workflow's `agentType` takes a plugin's agent (`louie:verifier`);
where it doesn't, each stage's prompt carries its agent's instructions, and the `SubagentStart`
Hook's index goes into the prompt too.
