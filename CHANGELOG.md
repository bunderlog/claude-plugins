# Changelog

The marketplace's Releases, newest first.

## 0.83.6 — 2026-12-18

### louie

No feature changes or fixes.

## 0.83.5 — 2026-12-13

### bagheera

#### Fixes

- bagheera: the Status line's context turns yellow at 150K tokens and red at 200K (16adc08)

## 0.83.4 — 2026-12-12

### bagheera

#### Fixes

- bagheera: no-secrets-in-context lets rg -o through when it prints only an Env file's names (755af37)

### louie

#### Fixes

- louie: the verifier no longer expects a Workflow to leave it without the Guidelines list (60084f4)

## 0.83.3 — 2026-12-12

### bagheera

#### Fixes

- bagheera: the Assessment counts no Git hook failure in hathi's own repo (4f44ed4)
- bagheera: no-secrets-in-context checks a command whose path holds a NUL (f57fd9e)

## 0.83.2 — 2026-12-08

### bagheera

#### Fixes

- bagheera: setup and doctor leave a commit format of the project's own alone (c290565)

## 0.83.1 — 2026-12-06

### bagheera

#### Fixes

- bagheera: a proposal applied and later removed on purpose is no longer a mismatch (00ce442)

## 0.83.0 — 2026-12-06

### bagheera

#### Features

- bagheera: the status line shows a version's patch where it isn't 0, as 0.82.2 (fb8fb14)

## 0.82.2 — 2026-12-06

### bagheera

#### Fixes

- bagheera: setup writes hathi's commit rules as a paragraph of their own, wrapped at 100 (09d0c01)

## 0.82.1 — 2026-12-06

### bagheera

#### Fixes

- bagheera: setup's report runs doctor with the plugin's data folder (69cbf72)

## 0.82.0 — 2026-12-06

### baloo

#### Features

- baloo: session start tells Claude to give an ADR it changes today's Date (a769e74)

### bagheera

#### Features

- bagheera: setup writes hathi's commit rules into CLAUDE.md, and doctor names their absence (406ff73)

## 0.81.9 — 2026-12-05

### bagheera

#### Fixes

- bagheera: no Secret shows from a settings.local.json's env or a grep -r through an Env file (12837cf)
- bagheera: an Atlassian or Bitbucket API token is masked in what a Retro reads (629a967)
- bagheera: no-secrets-in-context lets through code that only writes an Env file (7622983)

### louie

No feature changes or fixes.

## 0.81.8 — 2026-12-05

### bagheera

#### Fixes

- a Check's denial in a headless session doesn't send Claude to ask the user (c2f5408)

## 0.81.7 — 2026-12-05

### bagheera

#### Fixes

- the Session review is told when the conversation's start is left out (555e11f)

## 0.81.6 — 2026-11-29

### baloo

No feature changes or fixes.

### bagheera

No feature changes or fixes.

### louie

No feature changes or fixes.

## 0.81.5 — 2026-11-29

### bagheera

#### Fixes

- bagheera: setup keeps a repo's tracked .githooks/ where husky left .husky/_ behind (92c4025)
- bagheera: an absolute core.hooksPath to the repo's own hook folder counts as Git hooks on (19b1893)

## 0.81.4 — 2026-11-28

### bagheera

#### Fixes

- bagheera: a Retro masks a value named as a Secret's, a hex or letters-only one too (6929216)

## 0.81.3 — 2026-11-28

### baloo

#### Fixes

- baloo: session start prints no shell error for an Inbox it can't read (e1793fb)

### bagheera

#### Fixes

- bagheera: no-secrets-in-context denies a for loop that shows env files or keys by name (0eb969e)
- bagheera: no-secrets-in-context reads brace expansion, `cat {.env,.env.example}` (b5e24da)
- bagheera: no-secrets-in-context reads a long script in time, not past the Hook's timeout (da35817)
- bagheera: no-secrets-in-context never opens an env file that is a FIFO, which hung the Hook (5604b39)
- bagheera: the Checks read a `$(…)` to its own `)`, not one in quotes or a here-document (a541fcf)
- bagheera: no-secrets-in-context reads grep's bundled flags as grep does, `-el` as `-e l` (916951a)
- bagheera: a Retro masks a base64 Secret with a slash, and an OpenPGP private key block (a6fb71d)
- bagheera: a Retro masks a Secret before it cuts the text it shows (952d4e8)
- bagheera: a Proposal accepted or rejected can't be decided again, and counts once (586b92f)
- bagheera: a decided review's file moves out of a repo on another filesystem (08784d4)
- bagheera: a failed Session review is told once, in its own clone, not logged as ended well (0c6c2d4)
- bagheera: a session whose Transcript holds a lone surrogate is still reviewed and counted (29f9daf)
- bagheera: the summary of a compacted context isn't read as something the user said (9f255ce)
- bagheera: a call goes another way after a denial only where it reaches what was denied (82c51d3)
- bagheera: the Assessment over more days than a date reaches reports instead of failing (5235824)
- bagheera: setup keeps a file that isn't UTF-8 and adds to it, where it wrote over it (2ca1a33)
- bagheera: setup leaves a settings.json that has every item, where it rewrote it in its indent (812da14)
- bagheera: setup keeps CRLF line endings in a file it adds a line to, where it made it LF (2fd78b6)
- bagheera: a file setup can't write is named under failed:, where the run said it wrote nothing (a78a590)
- bagheera: doctor names git missing from the PATH, where it failed with a traceback (2ae5c3f)
- bagheera: doctor names a .claude/settings.json that isn't valid JSON, where it said not set up (3362e4b)
- bagheera: setup makes Git hooks that aren't executable executable again, and doctor names them (7aa009c)
- bagheera: husky 8's core.hooksPath counts as Git hooks on, where doctor said they were off (b09db77)
- bagheera: the Status line draws in a repo with a file name that isn't UTF-8, not blank (df4389d)
- bagheera: the Status line counts a wide character as two columns, where it overflowed (333e463)
- bagheera: the Status line shows the branch and counts where git is always slower than 150 ms (6a1731a)
- bagheera: two sessions on two versions no longer flip the Status line's link (cfae81e)
- bagheera: the Status line's background git runs no code of the project it is drawn in (b3be0d9)

### louie

#### Fixes

- bagheera: the Checks read a `$(…)` to its own `)`, not one in quotes or a here-document (a541fcf)
- louie: a NUL byte in a Bash command no longer stops its Guidelines (e2430d1)
- louie: a subagent's Read no longer keeps a Guideline from the main thread (d60c133)
- louie: give the Guidelines and name the ADRs and PRDs again after a compaction (26762b2)
- louie: two sessions on two versions no longer add the index at every prompt (b9c561b)
- louie: the code-host server answers a call naming no tool by a string, and lives on (2d4cd7f)
- louie: implement and merge take their list as text inside an object too (300f3cd)

## 0.81.2 — 2026-11-28

### bagheera

#### Fixes

- bagheera: the assessment counts a Guideline before an edit only where louie was on (5e5d273)

## 0.81.1 — 2026-11-28

### bagheera

No feature changes or fixes.

### louie

#### Fixes

- louie: /louie:merge shows its review and rework in phases of their own, not in its rebase's (b30bc92)
- louie: /louie:implement shows its review and rework in phases of their own (1eeb972)

## 0.81.0 — 2026-11-28

### bagheera

#### Fixes

- bagheera: the Assessment counts a stack Guideline only by edits in the session's repo (4eaa919)
- bagheera: no-secrets-in-context denies a script in a here-document that shows an Env file (f9b573c)
- bagheera: no-secrets-in-context no longer fails on a script whose text holds a range like [t-\] (b70422b)
- bagheera: a Check that fails no longer keeps the Checks after it from refusing the call (709e7b0)

### louie

#### Features

- louie: a Bash command that names a stack's file gives its Guideline, as a Read of it does (b0a3a72)

#### Fixes

- bagheera: no-secrets-in-context denies a script in a here-document that shows an Env file (f9b573c)

## 0.80.0 — 2026-11-28

### louie

#### Features

- louie: /louie:verify names a source it read nothing of, and lists what each verifier read (c55de71)

#### Fixes

- louie: /louie:merge's rebase reads the principles Guideline it resolves conflicts by (37bcdf5)

## 0.79.0 — 2026-11-28

### bagheera

#### Features

- bagheera: set a project up with hathi on a machine without mise (607bc5d)

## 0.78.1 — 2026-11-28

### bagheera

#### Fixes

- bagheera: the SessionEnd Hook no longer fails with "Hook cancelled" when Claude Code exits (db27a89)

## 0.78.0 — 2026-11-27

### louie

#### Features

- louie: a test waits for a state, never for a time, even where the tests beside it sleep (8841a83)
- louie: give testing to C, C++ and Robot tests, and debugging to a failed ctest or robot run (8150e71)

## 0.77.0 — 2026-11-27

### louie

#### Features

- louie: open, check and merge pull requests on Bitbucket Cloud too, through louie's MCP server (444c5d8)

## 0.76.0 — 2026-11-25

### louie

#### Features

- louie: start a go-vue product with hathi 1.3.0, which finds a People Data Labs API key (3187856)

## 0.75.0 — 2026-11-25

### bagheera

#### Features

- bagheera: mask a People Data Labs API key in a Transcript (cf2802c)

## 0.74.2 — 2026-11-23

### louie

#### Fixes

- louie: take UUIDs from Go 1.27's uuid package in the go Guideline, and drop chi (0e25472)
- louie: drop the typescript Guideline's rules Claude keeps unasked, and bun for scripts (0c4bf39)
- louie: drop the vue Guideline's rules Claude keeps unasked (a16e6ea)
- louie: wait 7 days for a fresh release and run the audit, in the dependencies Guideline (cb5385c)
- louie: drop the tailwind Guideline, whose rules Claude keeps unasked or skips when read (6c0b67a)
- louie: start new behavior with a test seen red, in the rules for every task (7c0e8b9)

## 0.74.1 — 2026-11-22

### bagheera

#### Fixes

- bagheera: count no Guideline in the context from a Hook context cut to a preview (00eca22)

### louie

#### Fixes

- louie: give a new file's Guidelines whole within Claude Code's limit, and name the rest (2606198)

## 0.74.0 — 2026-11-22

### louie

#### Features

- louie: have /louie:plan name each change's tests, and the implementer build test-first (f2215c3)
- louie: have /louie:implement rework for a criterion met with no test, before a draft (194f74c)

## 0.73.1 — 2026-11-22

### baloo

#### Fixes

- baloo: keep "the checks pass" out of a Ticket's acceptance criteria (db0512a)

### bagheera

No feature changes or fixes.

### louie

#### Fixes

- louie: take the Tickets or pull requests as a list in the Workflows' args (ff5c304)

## 0.73.0 — 2026-11-22

### bagheera

#### Features

- bagheera: deny writing characters a person can't see, with the Check no-hidden-characters (8481aa7)

### louie

#### Features

- louie: have the reviewer try to disprove each finding before reporting it (41b58a1)

## 0.72.1 — 2026-11-22

### bagheera

#### Fixes

- bagheera: have doctor name Git hooks off in the clone, in the words the attention list uses (19b7395)

## 0.72.0 — 2026-11-22

### bagheera

#### Features

- bagheera: show ⤓ and the version in the Status line where a newer Release is out to update to (95b4db0)

### louie

#### Features

- bagheera: show ⤓ and the version in the Status line where a newer Release is out to update to (95b4db0)

## 0.71.1 — 2026-11-22

### bagheera

#### Fixes

- have setup name mise's installer, and a PATH Git hooks' shells get, where it can't find hathi (2198a0a)

## 0.71.0 — 2026-11-21

### bagheera

#### Features

- bagheera: count the python Guideline before the first edit of a .py file (dc6d248)

### louie

#### Features

- louie: give Claude a python Guideline when it reads or edits a .py file (6a54777)

## 0.70.0 — 2026-11-18

### louie

#### Features

- add /louie:merge, which merges louie's pull requests one at a time, each checked again (c834fd2)

#### Fixes

- list implement's stages in /workflows in the order they run, with no empty Plan phase (ff46864)

## 0.69.0 — 2026-11-18

### bagheera

No feature changes or fixes.

### louie

#### Features

- have /louie:implement review each round for bugs and check the pushed head (080e14d)
- have /louie:implement push in a stage of its own and open a pull request only if verified (6cd9785)

#### Fixes

- cite ADR tickets in the implementer's instructions, its name since 0.68.0 (ce6d454)
- run louie:reviewer only inside implement, and keep its fields in its instructions alone (57dfad8)

## 0.68.0 — 2026-11-18

### baloo

#### Breaking changes

- rename Issues to Tickets: the baloo:ticket skill and .about/tickets/ (c0a7347)

#### Fixes

- say "file a ticket" in the inbox skill's description, as its steps do (c31561c)

### bagheera

#### Breaking changes

- rename /louie:deliver to /louie:implement (62be3ba)
- rename Issues to Tickets: the baloo:ticket skill and .about/tickets/ (c0a7347)

### louie

#### Breaking changes

- rename /louie:deliver to /louie:implement (62be3ba)
- rename Issues to Tickets: the baloo:ticket skill and .about/tickets/ (c0a7347)

## 0.67.0 — 2026-11-16

### louie

#### Features

- name the ADRs and PRDs a file concerns when Claude first reads, edits or writes it (15810db)

## 0.66.1 — 2026-11-16

### louie

#### Fixes

- louie: tell the verifier every Guideline that fits, those a Hook gives too (3c5798a)

## 0.66.0 — 2026-11-16

### bagheera

#### Fixes

- bagheera: let through masked env files, short prefixes and names code only compares (1c129b7)

### louie

#### Features

- louie: give the go Guideline when Claude first reads or edits a .go file (2ee1cd2)

## 0.65.0 — 2026-11-16

### bagheera

#### Features

- bagheera: /bagheera:assess counts hathi's Checks in Git hooks, louie's Guidelines, Workflows (1f02286)
- bagheera: /bagheera:assess counts what each of louie's Workflow runs cost (749906c)

#### Fixes

- bagheera: let git config core.hooksPath turn a project's own Git hooks on (8e3a982)
- bagheera: deny core.hooksPath set to a hooks folder git doesn't track (ffe758a)

### louie

#### Features

- louie: give a Workflow run's result with the tokens, agents and minutes it took (fe4cb26)

## 0.64.1 — 2026-11-16

### bagheera

#### Fixes

- bagheera: leave a Git hook that runs hathi last as it is, and count it in doctor (145dd89)

## 0.64.0 — 2026-11-16

### bagheera

#### Features

- bagheera: /bagheera:setup installs hathi and the plugins, and turns the Git hooks on (b1da288)

#### Fixes

- bagheera: name the Git hooks in full in setup's failed: lines (c08dfa4)
- bagheera: keep .claude/settings.json as committed when setup installs a plugin (7e86eb5)

### louie

#### Features

- louie: offer an Issue, /louie:plan and /louie:deliver once a PRD changes or before building it (fac65fd)
- bagheera: /bagheera:setup installs hathi and the plugins, and turns the Git hooks on (b1da288)

## 0.63.1 — 2026-11-16

### bagheera

#### Fixes

- bagheera: name a committed statusLine or outputStyle in doctor as what it is (0e961ef)

## 0.63.0 — 2026-11-16

### bagheera

#### Features

- bagheera: name the machine's projects whose baloo or louie install is older than the Release (104b3db)

#### Fixes

- bagheera: name the statusLine item doctor says is missing without a double negative (5ea768a)

## 0.62.0 — 2026-11-16

### bagheera

#### Features

- bagheera: name a plugin a project turns on but hasn't installed, or has from an older Release (bba6095)
- bagheera: set up the machine's other projects that lack an item, from one session (ba73f82)

#### Fixes

- bagheera: say in setup which projects it offers, and go on when this repo's run stops (e8740a0)

### louie

#### Features

- bagheera: name a plugin a project turns on but hasn't installed, or has from an older Release (bba6095)

## 0.61.1 — 2026-11-13

### louie

#### Fixes

- louie: head a plan's choices for the person "Open decisions", as the glossary names them (ac83e83)

## 0.61.0 — 2026-11-12

### louie

#### Features

- louie: build on a way to build the plan recommends, and list its assumptions in the PR (f784a5d)

## 0.60.0 — 2026-11-12

### louie

#### Features

- louie: leave a comment saying why when a fix departs from the obvious way (3261f83)

## 0.59.0 — 2026-11-12

### bagheera

#### Features

- bagheera: name in doctor the last Check that failed and let a call through (ca420fe)

## 0.58.4 — 2026-11-12

### baloo

#### Fixes

- baloo: ask at session start where the code already breaks the ADR a task touches (ae567dc)

### bagheera

#### Fixes

- bagheera: read a Session review's add with a Before as the edit it is (e5862c9)

## 0.58.3 — 2026-11-12

### bagheera

#### Fixes

- bagheera: leave edits to a worktree's .about/ out of the Assessment's index figure (0f4cb25)

## 0.58.2 — 2026-11-12

### bagheera

#### Fixes

- bagheera: stop denying a read of git config core.hooksPath with a redirect (0f72675)
- bagheera: stop denying names-only greps with \( \|, and loop values a command spells out (a96c606)

## 0.58.1 — 2026-11-12

### bagheera

#### Fixes

- bagheera: find stale eval suites where git prints commit times in UTC (822f121)

## 0.58.0 — 2026-11-12

### bagheera

#### Features

- bagheera: count each session at its end and report how useful each part of bunderlog is (cf27b7c)

#### Fixes

- retro: send a Check's or a skill's fix to bunderlog's plugins, not to baloo (f026b67)
- bagheera: name what each Assessment figure decides for; read Transcripts via condense (4143d2f)

## 0.57.0 — 2026-11-11

### bagheera

#### Features

- bagheera: show the latest 5-hour and 7-day limits any session got in the Status line (ca1439a)

## 0.56.0 — 2026-11-11

### bagheera

#### Features

- bagheera: show the project's folder light cyan and the branch light blue in the Status line (d7afc37)

## 0.55.0 — 2026-11-11

### bagheera

#### Features

- bagheera: show uncommitted and unpushed work and a restart's version in the Status line (0c90715)

## 0.54.0 — 2026-11-11

### bagheera

#### Features

- bagheera: show sessions waiting and projects needing attention in the Status line and doctor (ef8cdb4)

## 0.53.0 — 2026-11-11

### bagheera

#### Features

- bagheera: set a repo up in one step with /bagheera:setup, and name what it lacks in doctor (f252fd3)
- bagheera: offer each person deny rules that keep Secrets' files out of every session (d2b0514)

## 0.52.0 — 2026-11-10

### baloo

#### Features

- baloo: name every ADR, PRD, Issue and term of the project at session start (2542bc0)

## 0.51.1 — 2026-11-10

### louie

#### Fixes

- louie: have the go-vue template's test helper take t and mark itself a helper (f49d35e)
- louie: answer an unknown path or method of the go-vue template's API with respond's JSON (fc98a4e)
- louie: open the go-vue template's database from sqlc's internal/db, not a second package (ec889da)
- louie: stop the go-vue template's CLAUDE.md restating setup and asking for check before a push (cfe4c7a)
- louie: open each of the go-vue template's .vue files with a comment saying what it is (f8b9a01)

## 0.51.0 — 2026-11-10

### louie

#### Features

- louie: deliver up to five Issues at once, all planned before any is built (49e157e)

## 0.50.0 — 2026-11-10

### bagheera

#### Features

- bagheera: offer to add its Status line and Output style, and add them on a yes (681ec6e)

#### Fixes

- bagheera: refuse the simple variants of a Git hook bypass (883e103)
- bagheera: refuse showing an env file through a pattern or an inline script (ce17c44)
- bagheera: quote the Session review's decision command for any path (5d116a5)

### louie

#### Fixes

- bagheera: refuse the simple variants of a Git hook bypass (883e103)

## 0.49.1 — 2026-11-10

### louie

#### Fixes

- louie: log the go-vue template's failed response writes with the request's context (73468ff)

## 0.49.0 — 2026-11-10

### louie

#### Features

- louie: run the go-vue template with mise run dev and deploy it with Kamal (4e07a46)

## 0.48.0 — 2026-11-10

### louie

#### Features

- louie: give the go-vue template apps/app, a Vue app in a pnpm workspace (c101f4f)

## 0.47.0 — 2026-11-10

### louie

#### Features

- louie: give the go-vue template apps/api, a Go module serving GET /api/up (ab6cece)

## 0.46.0 — 2026-11-10

### louie

#### Features

- louie: add /louie:new, which starts a Go and Vue product from the go-vue template (66938fd)

## 0.45.1 — 2026-11-10

### louie

#### Fixes

- deliver: stop only on the Issue's own decisions, and leave no empty worktree (097c5ea)

## 0.45.0 — 2026-11-10

### louie

#### Features

- louie: add /louie:deliver, which takes an agreed Issue to a pull request (8d84920)

## 0.44.1 — 2026-11-10

### bagheera

#### Fixes

- session-start: tell once to pick bagheera:short-replies where baloo's is still set (a35936f)
- retro: count an earlier baloo's Check denials as Checks (2a4f2e3)

## 0.44.0 — 2026-11-10

### louie

#### Features

- louie: add /louie:plan, which plans an agreed Issue and changes nothing (2b7c869)

## 0.43.1 — 2026-11-10

### louie

#### Fixes

- verify: find the Guidelines in a Workflow, and name each finding's source (5ca4c56)

## 0.43.0 — 2026-11-10

### louie

#### Features

- louie: run /louie:verify as a Workflow, one verifier per source (d621ab7)

## 0.42.1 — 2026-11-10

### bagheera

#### Fixes

- on a python3 older than 3.9, say louie gives no Guideline, and exit 2 (8a5bd82)

### louie

#### Fixes

- on a python3 older than 3.9, say louie gives no Guideline, and exit 2 (8a5bd82)

## 0.42.0 — 2026-11-10

### baloo

#### Breaking changes

- split louie out of baloo: the Guidelines and the verifier, for building (dddecdb)

### bagheera

#### Fixes

- doctor: name bagheera, not baloo, in the doctor skill (f2b953e)

### louie

#### Breaking changes

- split louie out of baloo: the Guidelines and the verifier, for building (dddecdb)

## 0.41.0 — 2026-11-10

### baloo

#### Breaking changes

- split bagheera out of baloo: each person's session machinery, installed once (3532a7e)

### bagheera

#### Breaking changes

- split bagheera out of baloo: each person's session machinery, installed once (3532a7e)

## 0.40.0 — 2026-11-10

### Features

- session-review: propose only what a session settled, not what it left open (6cccb4b)

## 0.39.0 — 2026-11-10

### Breaking changes

- drop the Config: the Session review always runs, and Format on edit goes (3130ce5)

## 0.38.0 — 2026-11-10

### Breaking changes

- leave the Output style and Status line to each person's own settings (3b44007)

## 0.37.0 — 2026-11-09

### Breaking changes

- keep the Checks and Guidelines always on, whatever the Config says (539ab5e)

## 0.36.0 — 2026-11-09

### Breaking changes

- leave commits to hathi: write no Git hooks, and let old ones through (97cb23c)

## 0.35.0 — 2026-11-09

### Features

- prd: have a fresh subagent read a PRD before it is agreed, and name its Anti-goals (39a4a99)
- interview: ask the approach first, and show options that look different in a preview (8c0b89b)
- verify: offer a Verification at the end of a task that serves an Issue or PRD (76a9cc1)
- principles: end a task that serves an Issue or PRD with an offer of /baloo:verify (f5cb9c9)

### Fixes

- prd: load the skill when the user agrees a PRD, so its fresh read runs (c316d42)
- prd: keep the due date out of a PRD's Success signal (c82dbe1)

## 0.34.0 — 2026-10-31

### Features

- status-line: show the project's folder before the branch (2f4ae6a)

## 0.33.0 — 2026-10-31

### Features

- inbox: go through the Session review's Inbox proposals in /baloo:inbox, not at session start (9af8b1f)

## 0.32.1 — 2026-10-31

### Fixes

- checks: let no-secrets-in-context pass counts, captured values, flags and public keys (11008fd)

## 0.32.0 — 2026-10-31

### Features

- tell Claude at session start the commit message conventional-commits takes (61ac850)

## 0.31.1 — 2026-10-31

### Fixes

- checks: don't take a jq program for a private key file when --arg comes before it (f44f3a0)

## 0.31.0 — 2026-10-30

### Features

- name a Guideline the repo fits but the Config turns off, at session start and in doctor (bc371dc)

### Fixes

- session-review: leave a blank line before each fence of a Proposal, as Markdown linters want (0ffafc8)
- retro: recommend at most three fixes worth their cost, in the project, not the user's setup (481b071)

## 0.30.0 — 2026-10-30

### Features

- guidelines: have a Go handler parse its input once into types the code behind trusts (cabb59c)
- keep ADRs and the glossary only in .about/, offering to move numbered ADRs and CONTEXT.md (28f449e)

### Fixes

- git-hooks: stay quiet at session start when core.hooksPath is /dev/null, as in an eval run (01ebb27)
- guidelines: give the ci Guideline only when a look at CI shows a failure, not at green checks (b812ab8)
- tell Claude at the first prompt after an update, not drop it as two JSON answers (f74a8d5)
- glossary: load the skill when the user asks to record or define a term (3381902)
- guidelines: give debugging for a failed test run, but not one meant to fail (c1a89d7)

## 0.29.1 — 2026-10-20

### Fixes

- adr: write into a project's own ADRs, and say why when a decision gets none (9bd57dd)
- give the testing Guideline when a test is edited, not when it is read (2870af2)

## 0.29.0 — 2026-10-19

### Features

- say when a Session review failed, cap it at $3, and review a resumed session only anew (e24838a)

## 0.28.0 — 2026-10-14

### Features

- session start names the files in .about/ that git hasn't committed (0f03c3d)
- doctor and the next prompt say when a newer version is installed than the session runs (dbbbe32)

## 0.27.0 — 2026-10-14

### Features

- give the Guidelines tied to a task when the task shows, not only by session start's index (2c52acf)

### Fixes

- guidelines: cut what principles repeats or what Claude does anyway (6000f75)

## 0.26.2 — 2026-10-14

### Fixes

- let no-secrets-in-context allow a grep of names or counts, and output into a file (ba003ef)
- leave what is still to do on a ticket out of the Session review's Inbox items (a9c5db2)

## 0.26.1 — 2026-10-14

### Fixes

- stop no-secrets-in-context denying commands that print no secret (6e0ecc7)

## 0.26.0 — 2026-10-14

### Breaking changes

- run the Hooks and Git hooks with python3 instead of a downloaded binary (65a54e9)

### Fixes

- guidelines: drop the pre-coding questions and the plan template, so Claude doesn't over-plan (a46ca63)

## 0.25.1 — 2026-10-09

### Fixes

- session-review: read a Proposal fenced with backticks, not only tildes (3b16a1d)

## 0.25.0 — 2026-10-09

### Features

- git-hooks: run the project's own command under git-hook-commands once the Checks pass (b4903ef)

## 0.24.1 — 2026-10-07

### Fixes

- session-review: start no review of an Agent SDK session either, only of one with the user (9ee77c6)

## 0.24.0 — 2026-10-07

### Features

- guidelines: give typescript, vue and testing whole when Claude first reads or edits a file (dbfdb27)

## 0.23.0 — 2026-10-07

### Features

- session-review: propose changes to .about/ for the user to accept, reject or defer (5eedae5)

## 0.22.0 — 2026-10-07

### Breaking changes

- remove the Stop check, no-destructive-commands and the checks' questions to the user (c82c986)

## 0.21.1 — 2026-10-05

### Fixes

- linear-history: pass the merges a branch brings along from the remote's default branch (f51eb51)

## 0.21.0 — 2026-10-04

### Features

- status-line: show how long the prompt cache stays warm, and the 7-day reset day (b0714f1)
- config: pick the Status line's bars, their order and thresholds (6836bf5)
- status-line: show the Cache bar last by default (ff6259a)

## 0.20.0 — 2026-10-03

### Features

- checks: refuse a commit that adds conflict markers or a file over 1 MB (afd41e9)

### Fixes

- skills: add an Inbox item without a heading for the file, as the Guidelines do (1ba3931)

## 0.19.1 — 2026-10-03

### Fixes

- loader: download the binary at the first prompt after a mid-session update (443ca78)

## 0.19.0 — 2026-10-03

### Features

- doctor: show baloo's state in a repo and what is wrong with it with /baloo:doctor (00d20fb)
- session-start: stop showing baloo's version at session start (296438b)

## 0.18.0 — 2026-10-03

### Features

- guidelines: update outdated dependencies with the dependencies Guideline (5132939)
- config: list a new Config's Guidelines and Checks sorted by name (50932e7)

## 0.17.0 — 2026-10-03

### Features

- guidelines: fix a failed CI run with the ci Guideline, on where the repo has a CI (528c61f)

### Fixes

- verify: tell a Verification apart from Claude Code's /verify, and name what to run there (9f35853)

## 0.16.0 — 2026-10-02

### Features

- guidelines: answer a question without acting, commit only the task's changes, check each part (94453f1)

## 0.15.1 — 2026-10-02

### Fixes

- checks: see the program after a shell keyword, and let a for loop read the Config (4ab2d49)

## 0.15.0 — 2026-10-02

### Features

- verify: verify a change against the project's decisions with the verifier agent (a1518da)

## 0.14.3 — 2026-10-01

### Fixes

- checks: don't ask before a Bash command that only reads the Config (6b3db33)

## 0.14.2 — 2026-10-01

### Fixes

- retro: say that --around cuts each block at 2,000 characters (05ee900)

## 0.14.1 — 2026-10-01

### Fixes

- retro: charge a call by its text, an image by an estimate; skip Claude Code's own messages (15af2d6)
- session-review: let the review delete .about/inbox.md with its last item (1f8a810)
- issue: write an Inbox item in the Inbox's format; allow the tracker's command-line client (df89942)

## 0.14.0 — 2026-10-01

### Features

- issue: write an Issue to the project's tracker or .about/issues/ with the issue skill (08bbaff)
- tidy: recheck the ADRs' facts against the code and each other (b9bdb19)
- retro: look for expensive calls, by the tokens each added to the context (5e9d881)
- session-start: show the user the plugin's version (27547de)
- guidelines: let a part inside a module keep a seam and tests of its own (890381c)
- stop-check: hand the command the HEAD the turn started from in BALOO_BASE (3a87eb3)
- inbox: delete .about/inbox.md with its last item (49a69b9)
- inbox: go through the Inbox in rounds the user can stop and pick up later (6c7face)

## 0.13.0 — 2026-10-01

### Features

- guidelines: keep a seam inside a module out of its interface (823dc82)
- interview: rename the ask skill to interview (a5ae77c)
- architecture: flag callers relying on what a module doesn't promise; name what's behind a seam (244b5c8)

## 0.12.0 — 2026-10-01

### Features

- retro: look for missing information and unchecked projects, and enforce fixed-pattern mistakes (e928915)
- inbox: keep what is still open in .about/inbox.md, and go through it with the inbox skill (05eb3fd)

### Fixes

- checks: read an ADR's Date in a file with CRLF line endings (03dcf96)

## 0.11.0 — 2026-10-01

### Features

- checks: deny pruning unreachable commits and deleting .git; find JWTs and URL passwords (ae9f83a)
- guidelines: rules for stale builds, measured claims and removing what has consumers (85a996b)
- guidelines: rules for pkill -f, fixing every instance, and the project's own checks (02ab671)
- checks: let git push --delete pass for a branch the remote's default branch holds (795cfa2)
- session-start: turn off Claude Code's commit attribution where no-ai-coauthor is on (efbe90d)

### Fixes

- session-review: change nothing but the glossary and ADRs in the review's own session (2d88127)

## 0.10.0 — 2026-10-01

### Features

- guidelines: defer to the codebase's conventions; rules for async, reactivity, stale data (5f346cc)
- guidelines: add a tailwind Guideline, on where the repo depends on tailwindcss (30bec04)
- retro: move workarounds kept in auto-memory into the skills and settings they patch (e3858c4)
- guidelines: tell Claude the rules zsh needs where the Bash tool runs zsh (d956864)
- format-on-edit: run the project's formatter on each file Claude edits (4bc1678)

### Fixes

- loader: never block a prompt or the end of a turn when the binary is missing or fails (ffd6c2e)
- loader: keep a session's binary while only its quiet hooks run it (dab1b0c)
- checks: let no-secrets-in-context pass env piped into a filter that keeps only the names (06b8900)
- checks: read a here-document's body as text, not commands, unless a shell runs it (e9da588)

## 0.9.0 — 2026-10-01

### Features

- config: group the Checks' keys under claude-hooks and git-hooks, for what runs them (a9a4e5e)
- checks: name the setting that makes git pull rebase when linear-history fails (779c0fe)
- git-hooks: write the Git hooks that run the Checks the Config turns on, with husky 9 too (a6d27ba)
- stop-check: run the Config's command when Claude ends a turn that changed the working tree (1e0ab04)

### Fixes

- config: say that the Checks on Claude's tool calls are on without their key (2932918)

## 0.8.0 — 2026-10-01

### Features

- guidelines: add debugging (7bf923c)
- checks: ask before a tool call that may turn the Hooks off (0e1239c)

## 0.7.0 — 2026-10-01

### Features

- checks: reject an accepted ADR changed without today's Date (bc6dfec)
- retro: review past sessions for stalls and the setup changes that would spare them (4fe6687)
- session-review: record what a closed session settled but nobody wrote down (1a0a623)

## 0.6.0 — 2026-10-01

### Features

- checks: reject an AI co-author or credit in a commit message (ad91efe)
- checks: check that a commit message is a Conventional Commit (d32a66c)
- checks: reject secrets and env files in the staged changes (73f8185)
- checks: reject merge commits in a push (b91957b)
- checks: deny a Bash command that bypasses the Git hooks (029c9b1)
- checks: deny a Bash command that destroys work beyond undo (87d058d)
- checks: deny a tool call that would show a secret to Claude (f7ea750)
- checks: turn each Check on or off in the Config, and run them on Claude's tool calls (3c17b0f)

### Fixes

- status-line: keep the Status line when the Config's key can't be read (9fcc5ed)
- status-line: give way to a status line the team sets later (16ba040)
- status-line: show the line when a field has an unexpected type (84fb02b)

## 0.5.0 — 2026-09-30

### Features

- status-line: show the branch, usage bars and model under the prompt (44d3c4e)

## 0.4.0 — 2026-09-30

### Features

- guidelines: name the Guidelines the Config turns on at session start (b5f2e6d)

### Fixes

- output-style: offer more help only when it is needed (240d58f)

## 0.3.0 — 2026-09-30

### Features

- output-style: pick short-replies at session start where no style is set (8443562)

## 0.2.0 — 2026-09-30

### Features

- skills: add the adr, architecture, ask, glossary, prd and tidy skills (b438905)
- config: create .claude/baloo.yml at session start (3286a95)

## 0.1.0 — 2026-09-29

### Features

- scaffold the baloo plugin with a downloaded Go binary (02087b0)
