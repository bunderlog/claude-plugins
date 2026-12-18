## A Proposal kind that has earned it applies itself

2026-11-18 · user, from a post on a smart home that grows its own controls · kept 2026-12-12

The post's devices climb a ladder of trust: watch, suggest, act on a command, act alone on agreed
scenarios, each step up only by the person's leave, and a dangerous one only switched off. The
Session review stands at suggest: every Proposal waits for the user (ADR measurement, after it
wrote into `.about/` unasked). A kind the user accepted every time, such as a glossary edit
accepted 10 times of 10, might with the user's yes apply itself and say so. On 2026-11-18 the
log held 11 accepted and 3 rejected in 30 days, across every kind. On 2026-11-22, across every
repo on the machine over 30 days: `adr edit` accepted unedited 12 of 13, `glossary edit` 6 of 7,
`inbox add` 39 of 46 (5 rejected); the user kept every Proposal asked, the samples being small.
On 2026-12-12, over 30 days: 29 accepted, 5 rejected; that day's `adr edit` was accepted only
after a trim, so an `adr edit` still needs a look.
Settled by the Session review's log showing a kind accepted unedited often enough to trust, and
the user's yes; or by keeping every Proposal asked.

## Checking a PRD's Success signal after its Release

2026-11-22 · user · kept 2026-12-12

Most PRDs name a Success signal with a window ("in the first 30 days after the Release"), but
nothing reminds anyone to check it once the window ends: the Assessment counts how the plugins do,
not whether a project's feature met its PRD. The rest of the cycle after a merge (deploy, CI,
monitoring) stays the project's and the person's (PRD harness, Anti-goals; PRD hand-back), so this
is the one gap worth closing. Settled by deciding whether, and where, a reminder is left: e.g. an
Inbox item `/louie:merge` writes when it merges a change serving a PRD, dated for the window's
end, or `/baloo:prd` checking signals whose window has passed; or by deciding not to.

## louie's agents can't read a Ticket kept in a tracker reached only by a connector

2026-11-27 · user, while settling PRD code-host · kept 2026-12-12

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

2026-11-30 · claude.dev blog "Lessons from building Claude Code: how we use skills" · kept 2026-12-12

A skill's frontmatter can register hooks that last only for the session that invokes it (the
post's `/careful` blocks `rm -rf`, force-push and `DROP TABLE`; `/freeze` blocks Edit and Write
outside one folder). No skill here does this; bagheera's Checks are always on. A candidate is a
freeze on the Ticket's worktree while louie's implementer builds, so it can't edit the person's
checkout. Settled by deciding which Check, if any, becomes skill-scoped, once a run shows the
implementer editing the person's checkout.

## The Team server's tools and the Team report's fields

2026-12-05 · adr · kept 2026-12-12

PRD team-retro and ADR team-server settle that a Team server offers a tool that takes a Team report
and one that returns the reports the asker may read, and that a Team report is one text; not the
tools' names, their inputs, or the fields a Team report holds, which the server needs to group
Stalls. Settled by the Team server's PRD, written into ADR team-server.

## Knowledge shared by teams on separate repos

2026-12-05 · user · kept 2026-12-12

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
2026-12-05 · Assessment · kept 2026-12-12
"Before the first edit of its files" counts every session louie was on in, whatever louie it ran.
In the 30 days to 2026-12-05 every late or missing one came from a louie without the fix:
`python` before its Hook existed (2026-11-21, 5 of 9), a Bash read before the Bash signal
(2026-11-28), a subagent's mark (fixed in 0.81.3), the 10,000-character cut (2026-11-22), and a
session still running louie 0.71.0 on 2026-12-02. The two sessions on 0.81.3 and later got each
one before its first edit, 3 of 3. A session's count records bagheera's version only
(`assess.py`, `version.read()`), not louie's. Kept on 2026-12-12 to let the old sessions age out
of the window by 2027-01-04: then delete it if the figure holds, or record louie's version.

## ADRs that name the files carrying them
2026-12-08 · user · kept 2026-12-12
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
On 2026-12-12 no path in an ADR or PRD named a file that's gone, but for examples and what they
record as removed (`scripts/loader`, `.about/index.md`): kept until one breaks.

## Retro checks whether a fix it applied held
2026-12-08 · user · kept 2026-12-12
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

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08) · kept 2026-12-12

The post finds that fixed process guidance adds cost without better results on Opus 5 and later:
give the goal, the reason and the criteria for done, and prescribe steps only where their order or
completeness matters; a rule kept says when it applies and why. `principles.md`'s numbered
sections prescribe steps (frame the problem first, mark each assumption validated, assumed or
unknown), and some of its rules give no why. Settled by an eval run (ADR evals) with and without
each section on the default model, keeping what scores higher or costs less (ADR measurement).
`evals/principles/` has two cases, `why-comment` and `workflow-figures`, and none for the steps:
they are to be written first, and run with the stack Guidelines' cases.
On 2026-12-18, from a prompt audit, §1 and §2 state the outcome instead of the order ("a proposed
solution names the user, the problem and the job to be done"; "name the assumptions the work
rests on") and the opening line no longer biases toward caution, unmeasured; the eval still
settles whether each section stays.

## The plan stage and the four verifiers as agents of their own

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08) · kept 2026-12-12

The post calls fixed sub-agent roles and mandatory delegation anti-patterns: Claude now plans and
delegates unprompted, and a split by role repeats work. louie's Workflows run fixed roles
(planner, implementer, reviewer, verifier). The verifier and reviewer check finished work once a
round, as the post recommends; the planner before the implementer may be a role the implementer
no longer needs. Settled by comparing `/louie:implement` with and without the planner stage on the
same Tickets: the Verification's findings, tokens and minutes.

2026-12-18: anthropic.com/institute/scaling-agents (2026-12-15) finds a team's cost front-loaded
in a setup period (reading the task, splitting the work) that more agents barely shorten, and
agents in a team overcautious, applying instructions more broadly than meant; about a third of
its agents' output tokens go to checks. Each round of `/louie:implement` runs four verifiers, one
per source (ADR verify), each reading the diff and the repo afresh. The same comparison settles
them: one verifier given every source against four, on the same Tickets, with the share of a
run's tokens its Verification takes.

2026-12-18: a harness audit (`/claude-api harness-audit` over `plugins/louie/workflows/`) points
at ADR verify's own figures: its 2026-12-05 measurement had one verifier check every source at
once, and Sonnet at medium found all five seeded departures, while the verifiers took about $28 of
$57 over 21 runs. The four stay until the comparison above runs: they run in parallel, and ADR
verify settled them.

## Effort of the Workflows' other stages

2026-12-18 · `/claude-api harness-audit` over `plugins/louie/workflows/`

Only the verifier sets its effort (`verify.js`, medium, measured 2026-12-05). The planner, the
implementer's stages and the reviewer run at the session's, unmeasured on Opus 5.5, whose levels
don't map from Opus 5's: at medium it beats Opus 5 at high on coding and code review. The
mechanical stages (prepare, discard, push, pull-request, ci, merge) may hold at low. Settled by a
sweep per stage on the same Tickets: cost per Ticket done, the runs' verdicts and their reworks.
`MAX_REWORK = 2` is unmeasured too, set to keep a run under the `Large workflow` warning: the same
runs give how many end `failed:rework-budget` or `failed:not-converging`.

## Workflow stages that may need no agent of their own

2026-12-18 · `/claude-api harness-audit` over `plugins/louie/workflows/`

Prepare, discard, push, pull-request, ci and merge each start a `louie:implementer`, up to 6 of a
Ticket's 22 agents, for work its inputs fully decide; and each rework starts a new implementer,
which reads the code afresh, instead of continuing the one that built it. Settled by whether the
Workflow runtime can run a command or an MCP call without an agent, or continue an agent: if it
can, by comparing a run with them against one without, on the same Tickets; if not, dropped. The
check after the push that the branch ends at the commit the Verification passed stays either way.

## Stack Guidelines against Opus 5.5

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08) · kept 2026-12-12

The post: Claude Code cut over 80% of its system prompt for Opus 5 and Fable 5 with no loss on
coding evals, and outdated rules should go. louie's Guidelines hold about 6,500 words; ADR
stack-guidelines keeps only rules that change what Claude writes, last measured on earlier models.
Settled by rerunning each Guideline's eval cases on the current default model and cutting the
rules that score the same without louie; `/doctor prompt-audit` over the skills, the Guidelines
and CLAUDE.md may name candidates first. One ran on 2026-12-18 (as `/claude-api prompt-audit`:
Claude can't run the built-in `/doctor`): no boosters, scratchpads or old model names; it named
`debugging.md`'s nine techniques "roughly in order" and its "list 3–5" hypotheses as candidates
for the eval, low confidence, left as they are. What baloo, louie and bagheera add at session
start is the cost to set against them: about 7 KB, some 1,800 tokens, in one session on
2026-12-12 (as context-mode publishes its own, about 2,000 tokens).
One arm of the run may name the discipline a Guideline rests on instead of its rules (`debugging`
on Agans' *Debugging*, `design` on Ousterhout's *A Philosophy of Software Design*, `ci` on Nygard's
*Release It!*), as a model knows the books: kept where it scores as well for fewer words.

## Time and budget for unattended Workflow agents

2026-12-11 · claude.dev/blog/unhobbling-agent-harnesses (2026-12-08) · kept 2026-12-12

The post: an agent shown the real elapsed time and token limits paces itself better, and an
unattended run needs a tool to report a problem with its task or environment. The second is there:
each stage of `implement.js` returns a `blocker` when it can't finish, which ends its Ticket's run
as `blocked:*`. No agent is told the elapsed time or a token limit; only `merge.js` waits for CI
for `CI_MINUTES`. Settled once a run is seen running long or over its budget: then a PRD
criterion for the implement PRD; or dropped if none is.

## What bunderlog gives in cloud sessions and Project threads

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post: `~/.claude/settings.json` doesn't reach a cloud session, and a Project thread reads no
`.claude/settings.json`, so neither deny rules nor Hooks apply there; CLAUDE.md and CI do. Then a
cloud session runs without bagheera (installed for the person) and without the deny rules of PRD
deny, and a thread without louie's Guidelines, which only its Hooks give (ADR guidelines), and
without any Check. The post keeps one plain sentence in CLAUDE.md for each rule a Hook or a deny
rule enforces, as threads and auto mode's classifier read it. Settled by a criterion in PRD
harness or project-setup naming what holds in each, and whether the CLAUDE.md `/bagheera:setup`
writes carries such sentences; checked first by one cloud session and one thread in this repo.

## Deny rules for git commands that lose uncommitted work

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post tests each rule by "if Claude gets this wrong once, can you take it back?" and denies what
fails it: `git reset --hard`, `git checkout -- *`, `git stash drop`, `git clean`, `git restore`,
which discard uncommitted work that `/rewind` can't bring back. bagheera's deny rules (PRD deny)
cover only Secrets' files, and no Check stops these. Auto mode's classifier blocks some by
default, unasked, but not in other modes. Settled by deciding whether PRD deny takes Bash rules
too, or this stays with auto mode; a Bash rule matches only the command's text (`git checkout .`
passes `git checkout -- *`).

## Edits to the Harness's own files

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post denies Claude edits to what checks its work: `.claude/hooks/**`, `.claude/settings*.json`,
the check script, the acceptance tests. no-git-hook-bypass stops `--no-verify` and a changed
`core.hooksPath`, but Claude can still edit `.githooks/**`, `.hathi.yml`, `.claude/settings.json`
or the CI workflow, and a commit then passes checks it loosened itself. Settled by deciding
whether project-setup's Setup adds `Edit(...)` deny rules for these, weighed against the friction
in a repo like this one, where changing them is ordinary work; or by a run showing such an edit.

## Retro from merged pull requests

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post's learning loop: every few weeks read the last 50 merged pull requests for a problem seen
in at least two, and turn each into a test, a lint rule or a review rule. Retro reads only
Transcripts (ADR transcripts); a pull request's review comments and fix-up commits show what the
session didn't. Settled by a Retro on this repo's pull requests, through louie's `code-host` or
`gh`, set against one from its Transcripts: kept if it finds a Stall the Transcripts don't.

## louie's reviewer and a project's REVIEW.md

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post keeps a repo's review rules in `REVIEW.md`, which Claude Code's Code Review reads: what
counts as important here, the parts that broke before, what to skip, at most five nits. louie's
reviewer reads no such file, so a project's rules reach Claude Code's review but not louie's.
Settled once a project with a `REVIEW.md` runs `/louie:implement`: the reviewer reads it, or the
project's rules go to its CLAUDE.md.

## This repo's CLAUDE.md describes its layout

2026-12-18 · claude.dev/blog/rethinking-claude-code-best-practices (2026-12-16)

The post removes descriptions of the code from CLAUDE.md, such as the folders, since Claude reads
the code and they go stale; it keeps what the code doesn't show. The first paragraph of this
repo's CLAUDE.md names each plugin's folders and parts. Settled by an eval or a few sessions
without the paragraph: kept only what a session got wrong without it.
