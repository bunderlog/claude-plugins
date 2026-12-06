# An accepted Proposal whose text was later removed on purpose stays a mismatch for good

2026-12-06

## Symptom

A Proposal that was accepted and applied is reported as a mismatch once a later change removes its
text on purpose: the Inbox item it added was settled and deleted, or a later accepted Proposal
deleted it. Session start and every prompt then show the mismatch and ask to "fix the file or log
the decision", though the file and the log are both right. Nothing the user can do clears it short
of rewriting history: logging it `rejected` is false, and an empty `Applied:` block games the text
match. Because the mismatch also keeps the review's file in `.about/proposals/`, it is never moved
to `decided/`, and the next Proposal of the same review that ends this way adds another one.

The mismatch should flag a Proposal that was accepted and never applied, not one that was applied
and later removed.

## Evidence

- webui repo, bagheera 0.83.0. Review `20261119T082640Z-0709c56c` P2, an `inbox add` of
  "Bamboo's daily build never creates the next Jira Fix Version", accepted and applied in commit
  `06c3e9c23` (2026-11-23). Review `20261206T092821Z-eb0056e5` P1, an `inbox delete` of the same
  item, was accepted and applied in `c6d64ec06` (2026-12-06). From then on every prompt shows:
  `mismatch: 20261119T082640Z-0709c56c P2, accepted, but its After is not in .about/inbox.md`.
- Between the delete being logged and its commit reaching the checkout, the delete was the
  mismatch instead (`accepted, but its Before is still in .about/inbox.md`); that one clears on
  its own and is correct.
- `plugins/bagheera/scripts/bagheera/review.py`, `_stands()`: an accepted `add` or `edit` is a
  mismatch whenever its After (or Applied) is not in the file today, with no regard to whether it
  ever was.
- ADR session-review: "A Proposal whose log and file disagree, accepted but not in its file, or in
  its file with no decision logged, is shown as a mismatch", and under Consequences, "A text match
  decides stale and mismatch".

## Acceptance criteria

- Given review A's accepted `inbox add` P1 whose text was in the file, and review B's accepted
  `inbox delete` P1 whose Before is that same item and which is no longer in the file, A's P1 is
  not a mismatch, and session start and `doctor` don't count it.
- Given review A's accepted `inbox add` P1 whose After never reached the file, and no other
  Proposal touching it, A's P1 is still a mismatch.
- Given review A's other Proposals all decided and in their file as decided, A's file moves to
  `decided/` with the removed P1 counted as in its file as decided.

## Comments

### 2026-12-06 · cause

`_stands()` compares each accepted Proposal with the file as it is now. A mismatch was meant to
catch a decision that was logged but not applied; a text present at decision time and removed
later looks the same to a check that only sees today's file.

### 2026-12-06 · fix option: a later accepted delete settles the add

When an accepted `delete` in any review has a Before that contains an accepted `add`'s or
`edit`'s After (or Applied), the earlier one counts as in its file as decided. Cheap, stays within
the review files bagheera already reads, and keeps the ADR's text-match rule. It misses removals
that came by hand or through a skill (an Inbox item moved into a Ticket, or settled by a fix
commit that deleted it), which then still show.

### 2026-12-06 · fix option: record that the text reached the file

When a Proposal is first seen accepted and in its file, record that in the log (or move its file
once all are applied); after that, its text leaving the file is no longer a mismatch. Covers
removal by hand too. Changes what the log holds and when a review's file moves, so it needs an
edit to ADR session-review.

### 2026-12-06 · fix option: ask git

Treat an accepted Proposal as applied if its After was ever in the file per
`git log -S`. No new state, covers every removal, but costs a git call per Proposal at session
start and fails outside git or on a shallow clone.

### 2026-12-06 · a second cause: a review applied after its decision never moves

`_tidy` ran only inside `decide()`. A review whose last Proposal was logged before it was applied
stayed in `.about/proposals/` for good, as nothing decides it again: in webui, seven reviews
decided and applied with no mismatch were still there. Every later removal of their text then
became a mismatch.

### 2026-12-06 · fixed: note what reached the file, and tidy when a session looks

The second option, kept out of the decisions' log: `applied.log` beside it notes each accepted
Proposal seen in its file as decided, by `decide` or by `show` at session start and each prompt;
once noted, it stands whatever its file holds. `show` also moves each review decided and applied
to `decided/`. ADR session-review says so. A text applied and removed between two sessions is still
a mismatch, nothing showing it was applied.

webui's 18: a one-off `git log -S` noted the 8 whose lines were once in `.about/inbox.md`. The
other 10 never reached a commit of it (probably applied and triaged out within `06c3e9c23`) and are
the user's to settle: 9a00a2aa P1, ce6b5211 P1 P2 P3, f0491d02 P1, 21b49f86 P1, 63c28a6f P3,
0709c56c P3, 87004b29 P1, 0a70cb4f P1.
