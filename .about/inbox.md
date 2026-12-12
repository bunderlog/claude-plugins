## Guidelines for more stacks

2026-10-03 · user · kept 2026-11-22

Guidelines beside `go`, `python`, `typescript` and `vue` for `rust`, `react`, `sql`
(migrations, a schema change that stays backward compatible). From 2026-11-09 they
are louie's (ADR plugin): each is a file whose `paths:` say which files bring it, so no stack is
detected for a Config. Settled by deciding which stacks get one, or none. Kept to write each when
a project in that stack takes up the plugins; `python`, this repo's stack (ADR binary), shipped in
0.71.0 on 2026-11-21. `docker` gets none: on 2026-11-22 its four eval cases (not as root, `.env`
and `.git` kept out of the build context, Compose without `version:`, a Secret as a build mount)
scored 1.00 without louie on the default model and Claude Sonnet, 3 runs an arm (ADR evals).

## Eval cases for verify, doctor, retro, new and setup

2026-11-01 · evals · kept 2026-11-22

Their cases need Bash (the verifier reads the diff through git, doctor and retro run the plugin's
scripts). On 2026-11-02 Bash was granted by moving every link out of `~/.docker` for the run
(`contexts` and `features.json`, both Docker Desktop's WSL links; moving them within `~/.docker`
isn't enough) and back after it, with `--allow-tools 'Bash(git *)' 'Bash(python3 *)'
'Bash(CLAUDE_PLUGIN_DATA=*)'`. What the runs then showed:
- The sandbox can't read the home folder, so a `python3` installed there (mise's) fails to start;
  a run needs `PATH=/usr/bin:/bin` and `claude` by its full path, for the system's python3.
- The harness runs git with `core.hooksPath=/dev/null`, so no Git hook runs in a case and doctor's
  case of the team's `commit-msg` hook is about the harness, not the plugin: 0.67 with and 0.67
  without on Opus, 0.00 both ways on Sonnet, most replies naming `/dev/null`.
- `verify`'s case (`cancel_purchase` where the glossary avoids "purchase", a criterion without a
  test) found the word without the plugin too, and its judge split on the same reply: 0.67 with,
  0.33 without on Opus; 0.67 with, 0.00 without on Sonnet. Some of the verifier's git calls were
  denied.
- `retro` reads Transcripts from Claude Code's config, which the sandbox hides; a case for it can't
  run under `claude plugin eval` as it is.
Settled by a sandbox that runs Git hooks, lets a skill read the session's Transcript, and lets a
script write `.claude/settings.json` and a folder outside any git repo, or by dropping these cases; each is kept only once it fails without the plugin (ADR evals). From
2026-11-09 `verify` becomes a louie Workflow and `doctor` and `retro` bagheera's (ADR plugin), so
each case moves with its part, in the PRD of that move. On 2026-11-12 none of the three is in
`evals/`, having only been run by hand (`evals/verify/offer` is another case, the offer of a
Verification), and on Claude Code 2.1.322 a run granted `Bash(git *)` still refuses to start while
`~/.docker/contexts` holds a link, even with `DOCKER_CONFIG` set to an empty folder.
On 2026-11-22, on 2.1.330, moving `~/.docker/contexts` alone out of `~/.docker` for the run was
enough to grant `Bash`. `new`'s and `setup`'s cases were written and run with the plugin, and
neither can pass in the sandbox, so neither was kept:
- `new` (a Go and Vue product in `./acme-shop`): the sandbox's home folder, which holds the run's
  folder, is a git repo, so louie's `new` refuses to write inside it, even with the workspace's own
  `.git` removed.
- `setup` (the shop set up without hathi): the sandbox denies the plugin's script a write to
  `.claude/settings.json` (`Read-only file system`), so setup stops having written nothing.
`assess` was kept (case `evals/assess/checks`) though it reads no Transcript there either, as
`retro`: it pins the report being run instead of a guess.

## A commit's body says why

2026-11-08 · Missing Semester 2026, Beyond the Code · kept 2026-11-22

The lecture asks a commit's body for what forced the change, the alternatives weighed, the
trade-offs and what may surprise, at a length that grows with the change: a subject alone for a
typo, Problem → Solution → Implications for a subtle fix; an LLM writes it in the session that
made the change, and asks the user for what it doesn't know. `hathi` checks only a commit's
format (`conventional-commits`) and nothing says what its body holds. Its half on comments became
a line in `principles` on 2026-11-12 (case `evals/principles/why-comment`); a case for a body
needs the agent to commit, with Bash, which the sandbox doesn't run yet (see the item on verify's
cases).
Settled by an eval case where Claude writes a body that only restates the diff, failing without
the rule and passing with it (ADR evals): then lines in `principles`; or by dropping the idea.

## A Guideline that names the discipline it rests on

2026-11-18 · user, from a post on nine personal agents · kept 2026-11-22

The post's agents work well once each is given a recognised method to follow (a textbook, a
standard, a book such as Nygard's *Release It!*), not rules written from scratch. louie's
Guidelines cite no source. A model knows such books, so naming one may stand in for paragraphs of
rules and shorten what every session reads: `debugging` on Agans' *Debugging: The 9
Indispensable Rules*, `design` and the `architecture` skill on Ousterhout's *A Philosophy of
Software Design*, whose deep modules they already follow, `ci` on *Release It!*. Settled by an
eval of one Guideline, rewritten to name its source and cut what that source already says,
scoring as well as the current text (ADR evals): then the same for the others; or by dropping the
idea.

## The Assessment asks about a figure that crosses a line

2026-11-18 · user, from a post on a smart home that grows its own controls · kept 2026-11-22

The post's system watches how a device is used and comes with one apt question. The Assessment
watches, but says nothing until asked, by its Non-goal "Showing anything in the Status line or at
session start" (PRD assessment). Its report of 2026-11-18 had such figures: `no-git-hook-bypass`
4 of 4 denials false, `baloo:architecture` loaded once in 30 days, `go`, `typescript` and `vue`
before the first edit of their files 0 of 13, 0 of 9 and 0 of 5. Settled by deciding the lines
(a Check's denials mostly false, a part unused for 30 days) and where the question goes, such as
a Proposal to this repo's Inbox; or by keeping the report asked for.

A post of 2026-11-25 (habr.com/ru/articles/1112164, Agentic Playbooks) gives such lines for its
own learned rules: a rule only after three alike signals, then a trial; quarantined while its
violations are at least its applications; retired after 90 days unapplied. They would fit a
Guideline or a Check here: `no-git-hook-bypass` at 4 of 4 false is past the quarantine line.

## A Proposal kind that has earned it applies itself

2026-11-18 · user, from a post on a smart home that grows its own controls · kept 2026-11-22

The post's devices climb a ladder of trust: watch, suggest, act on a command, act alone on agreed
scenarios, each step up only by the person's leave, and a dangerous one only switched off. The
Session review stands at suggest: every Proposal waits for the user (ADR measurement, after it
wrote into `.about/` unasked). A kind the user accepted every time, such as a glossary edit
accepted 10 times of 10, might with the user's yes apply itself and say so. On 2026-11-18 the
log held 11 accepted and 3 rejected in 30 days, across every kind. On 2026-11-22, across every
repo on the machine over 30 days: `adr edit` accepted unedited 12 of 13, `glossary edit` 6 of 7,
`inbox add` 39 of 46 (5 rejected); the user kept every Proposal asked, the samples being small.
Settled by the Session review's log showing a kind accepted unedited often enough to trust, and
the user's yes; or by keeping every Proposal asked.

## Checking a PRD's Success signal after its Release

2026-11-22 · user · kept 2026-11-28

Most PRDs name a Success signal with a window ("in the first 30 days after the Release"), but
nothing reminds anyone to check it once the window ends: the Assessment counts how the plugins do,
not whether a project's feature met its PRD. The rest of the cycle after a merge (deploy, CI,
monitoring) stays the project's and the person's (PRD harness, Anti-goals; PRD hand-back), so this
is the one gap worth closing. Settled by deciding whether, and where, a reminder is left: e.g. an
Inbox item `/louie:merge` writes when it merges a change serving a PRD, dated for the window's
end, or `/baloo:prd` checking signals whose window has passed; or by deciding not to.

## louie's agents can't read a Ticket kept in a tracker reached only by a connector

2026-11-27 · user, while settling PRD code-host · kept 2026-11-28

`louie:planner`, `louie:implementer` and `louie:verifier` name only `Read, Grep, Glob, Bash` in
their `tools:`, and an agent with that list gets no MCP tool, so a Workflow's stage reads a
tracker's Ticket only through a command-line client in Bash (`gh issue view`, `jira`). A project
whose tracker is reached only by a connector (Atlassian's, say) gets no Ticket in `/louie:plan`,
`/louie:implement` or `/louie:verify`; a company project's subagents read Jira only because its own
agents name the Jira server's tools. Not checked in a run. Settled by a run on a Jira Ticket with
no `jira` client, and, if it fails, by the skill that starts the Workflow reading the Ticket in the
main session, which has the connectors, and handing its text to the Workflow; where Tickets are
kept stays as ADR tickets has it.

## Hooks that a skill turns on only while it runs

2026-11-30 · claude.dev blog "Lessons from building Claude Code: how we use skills" · kept 2026-12-05

A skill's frontmatter can register hooks that last only for the session that invokes it (the
post's `/careful` blocks `rm -rf`, force-push and `DROP TABLE`; `/freeze` blocks Edit and Write
outside one folder). No skill here does this; bagheera's Checks are always on. A candidate is a
freeze on the Ticket's worktree while louie's implementer builds, so it can't edit the person's
checkout. Settled by deciding which Check, if any, becomes skill-scoped, once a run shows the
implementer editing the person's checkout.

## The verifier may not know a Workflow gives it the Guidelines index

2026-12-05 · harness audit (`/claude-api harness-audit`) · kept 2026-12-05

`plugins/louie/agents/verifier.md:35` says a Workflow run gives the verifier no Guidelines list,
so it looks for louie's folder itself; but louie's `SubagentStart` Hook (`cli.py`
`subagent_start`) gives the verifier that list. Claude Code's docs say `SubagentStart` fires for
the Agent tool's subagents and say nothing of a Workflow's `agent()`. Settled by a Workflow run
whose verifier logs whether the Hook's context reached it: if it does, the sentence goes; if not,
it stays and the Hook's docstring says it doesn't reach a Workflow.

## The Team server's tools and the Team report's fields

2026-12-05 · adr · kept 2026-12-05

PRD team-retro and ADR team-server settle that a Team server offers a tool that takes a Team report
and one that returns the reports the asker may read, and that a Team report is one text; not the
tools' names, their inputs, or the fields a Team report holds, which the server needs to group
Stalls. Settled by the Team server's PRD, written into ADR team-server.

## Knowledge shared by teams on separate repos

2026-12-05 · user · kept 2026-12-05

Front, back and QA work in separate repos with a glossary in common and one of their own each; ADR
about-folder gives each repo its own `.about/`, and only a monorepo one glossary. The first step
needs nothing of bunderlog: the shared knowledge is a repo of its own, edited only in its own
sessions, where baloo works on it whole, and each code repo imports it in its CLAUDE.md
(`@../shared-knowledge/.about/glossary.md`), keeping its own terms in its own glossary. What that
leaves out: the clone must sit at the same path beside each checkout (none in CI or cloud
sessions), nothing pins its version, session start's index and the verifier know only the repo's
own glossary, the `glossary` skill may write a shared term into the repo's own, a term in both goes
unnoticed, and the whole shared glossary is in every session's context.
Settled by Stalls in Retros or Team reports that come from one of these gaps: then a PRD for a
shared layer the plugins read, such as a git submodule at a fixed path; or by none showing.

## The Assessment's stack Guideline figure counts sessions of a louie that couldn't give it
2026-12-05 · Assessment
"Before the first edit of its files" counts every session louie was on in, whatever louie it ran.
In the 30 days to 2026-12-05 every late or missing one came from a louie without the fix:
`python` before its Hook existed (2026-11-21, 5 of 9), a Bash read before the Bash signal
(2026-11-28), a subagent's mark (fixed in 0.81.3), the 10,000-character cut (2026-11-22), and a
session still running louie 0.71.0 on 2026-12-02. The two sessions on 0.81.3 and later got each one before its first edit, 3 of 3.
Settled by recording the louie version a session ran and counting a Guideline only from the version
that gives it as now, or by the old sessions ageing out of the window by 2027-01-04.

## A commit's description can't start with a glossary term
2026-12-06 · Assessment
`hathi`'s `conventional-commits` refuses a description starting in uppercase, and this project's
terms are capitalized (Team report, PRD, Guideline): 4 of its 35 failures in the 30 days to
2026-12-05 were one of them, and Claude reworded each ("a team's Team reports"). Settled in
`hathi`'s repo, by letting a description start with a term the glossary defines, or by keeping the
rule.

## The Assessment counts `hathi`'s own tests of its Checks as failures
2026-12-06 · Assessment
In `hathi`'s repo Claude commits made-up tokens and bad subjects on purpose to try a Check: 19 of
the 67 Git hooks' failures in the 30 days to 2026-12-05. Settled by leaving out a repo whose
`.hathi.yml` is the Check's own, or by a note in the report.

## ADRs that name the files carrying them
2026-12-08 · user
louie's `PostToolUse` Hook names the ADRs and PRDs that concern a file (PRD index), and the
Assessment counts an ADR read in time, both by finding the file's path in the ADR's text
(`assess.py` `_names`: a path ending with the file's or its folder's). A moved folder or a bare
file name breaks the link with nothing to say so. From a review of `larrynovsky/larry-health-os`,
whose claims declare their carriers (`⟨carriers: path::symbol⟩`) and fail when one is missing: an
ADR could hold a line `Carriers: <path>, …`, which louie's index, the Assessment and the verifier
read (the verifier now picks every ADR whose subject the change touches by itself), and which
`hathi` checks (its Inbox: a Check that an ADR's carriers exist and that a commit touching one
names the ADR). Open: the line's form; whether it replaces paths in the text or adds to them;
whether `tidy` writes it into ADRs that exist. Settled by a change to ADR adr-format and PRD index.

## Retro checks whether a fix it applied held
2026-12-08 · user
Retro applies the fixes the user picks and keeps nothing of them, so nothing tells whether a stall
it fixed came back, or whether a written line ever mattered. From a review of
`larrynovsky/larry-health-os` (`lessons.yaml`: a lesson is `adopted`, then `confirmed` when the
next work on its subject went without the same cause, or `failed` when it recurred): Retro, when
it applies a fix, records in bagheera's data folder the date, the file changed and the stall's
mark, names only, as `condense` sorts failures (`exit · make`, `check · bagheera:env-file`,
`permission · Bash(docker …)`). The Assessment then counts the mark after the fix against how
often the same work ran: held (ran N times, failed 0), failed (it recurred), or no data (the work
didn't run again), which is not a hold. The next Retro starts with them: a failed fix is its first
finding; a written line that held may become a Check (Retro's order: enforced, configured,
written); one never needed is cut, since a fix costs too. It counts one machine, as the
Assessment does. Open: the mark's grain (too fine never recurs, too coarse always does); how long
a fix is watched. Settled by PRD criteria for Retro and the Assessment.

## Process steps in the principles Guideline

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08)

The post finds that fixed process guidance adds cost without better results on Opus 5 and later:
give the goal, the reason and the criteria for done, and prescribe steps only where their order or
completeness matters; a rule kept says when it applies and why. `principles.md`'s numbered
sections prescribe steps (frame the problem first, mark each assumption validated, assumed or
unknown), and some of its rules give no why. Settled by an eval run (ADR evals) with and without
each section on the default model, keeping what scores higher or costs less (ADR measurement).

## The plan stage as an agent of its own

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08)

The post calls fixed sub-agent roles and mandatory delegation anti-patterns: Claude now plans and
delegates unprompted, and a split by role repeats work. louie's Workflows run fixed roles
(planner, implementer, reviewer, verifier). The verifier and reviewer check finished work once a
round, as the post recommends; the planner before the implementer may be a role the implementer
no longer needs. Settled by comparing `/louie:implement` with and without the planner stage on the
same Tickets: the Verification's findings, tokens and minutes.

## Stack Guidelines against Opus 5.5

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08)

The post: Claude Code cut over 80% of its system prompt for Opus 5 and Fable 5 with no loss on
coding evals, and outdated rules should go. louie's Guidelines hold about 6,500 words; ADR
stack-guidelines keeps only rules that change what Claude writes, last measured on earlier models.
Settled by rerunning each Guideline's eval cases on the current default model and cutting the
rules that score the same without louie; `/doctor prompt-audit` over the skills, the Guidelines
and CLAUDE.md may name candidates first.

## Time, budget and a problem report for unattended Workflow agents

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08)

The post: an agent shown the real elapsed time and token limits paces itself better, and an
unattended run needs a tool to report a problem with its task or environment (a missing file, a bad
credential, a silent tool failure). Whether louie's Workflow agents get either is unchecked.
Settled by reading `implement.js` and `merge.js` for what each agent is told, and, if neither is,
a PRD criterion for the implement PRD.

## A fuzz test for bagheera's `pre-tool-use`

2026-12-12 · github.com/mksglu/context-mode (tests/prd10-hook-fuzz.test.mjs)

context-mode pipes seeded random payloads (500 per host, fixed seeds, so a red run reproduces)
into its hook and checks that each call exits 0, prints nothing or JSON of the documented shape,
and ends within the hook's timeout. bagheera's Checks read a command's words through `sh -c`,
`eval`, here-documents and `python3 -c` (ADR checks), where an exception is likeliest; today one is
found only after it happens, by `doctor` naming the failure kept in `${CLAUDE_PLUGIN_DATA}`. No test
in `tests/bagheera/` feeds random input. Settled by a seeded stdlib (`random`) test of
`pre-tool-use` that no Check raises on generated commands, or a decision that the hand-written
cases are enough.

## The plugins' fixed cost at session start

2026-12-12 · github.com/mksglu/context-mode (bench/RESULTS.md)

context-mode publishes the fixed prompt cost it adds to every session, about 2,000 tokens. What
baloo, louie and bagheera add at session start (the index, the Guidelines' rules and list, pending
Proposals) is not measured: in one session on 2026-12-12 it was about 7 KB, some 1,800 tokens. The
Assessment counts Usage and Cache figures but not this one (ADR measurement). Settled by adding the
session-start bytes each plugin adds to the Assessment, or by deciding it isn't worth counting;
the figure also serves the item on stack Guidelines against Opus 5.5.
