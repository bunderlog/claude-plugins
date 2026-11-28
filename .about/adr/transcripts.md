# A Retro reads Transcripts only through the plugin's condenser, which masks Secrets

Date: 2026-11-28

A Transcript keeps every tool call's full output, so it can hold a Secret a Check missed. The
`retro` skill reads Transcripts only through the plugin's `condense`, never the raw file, so a Retro
doesn't Leak that Secret into one more context and Transcript. `condense` keeps what a Retro needs:
the user's prompts and commands, failed and refused tool calls, interrupts, repeated calls and
expensive ones; a denial by a Check is known by its `bagheera:<check>:` prefix, or `baloo:<check>:`
before 0.41.0. bagheera's count of each session at its end (PRD assessment) reads it only through
`condense` too, which keeps the events that count needs.

A call's cost is the tokens it added to the context, read from the `usage` Claude Code records with
the next response: what Anthropic counted, in tokens, not dollars. The one figure in dollars is the
Assessment's cost of a louie Workflow run (PRD assessment): its agents' tokens at Anthropic's list
prices, from a table in bagheera dated when it was read, since which Workflow and phase cost most is
what optimizing them is decided by, and runs of several models are compared only in dollars; a model
the table lacks counts in tokens, and says so. A session's report names its
largest calls, and a summary of several sessions the tokens per tool, so an MCP server that spends a
lot in small calls shows too. What came back before that response, the results of calls made in
parallel and Claude Code's own attachments, shares its growth by the length of its text, so a call
is charged only its own result's part; an image or a document counts as 6,000 characters, about
1,500 tokens, whatever the size of its data. To look at one moment, the skill asks it for the lines
around it, up to 2,000 characters a block, masked. Headless sessions, sessions where only
`/clear` was typed and subagents' Transcripts are left out.

`condense` masks in three passes: first each kind of Secret `no-secrets-in-commits` knows, then a
value given a Secret's name (`API_KEY=…`, `"client_secret": "…"`, a YAML `password: …`), then
anything shaped like one: a long run of letters and digits mixed, base64, or a private key block.
The first catches a known key however short; the second, one whose shape tells nothing, hex or
letters only; the third, one of a kind no list has yet. Hex with no such name stays: by its shape
a commit, a sha256 or a session's id is the same as `openssl rand -hex 32`, and a Retro needs the
first three. The names are narrower than `no-secrets-in-context`'s, as a Transcript holds
`"key":"RPG-4726"` and `--- PASS: TestX`: a lone `key` or `pass` doesn't count, nor a key of no
Secret's kind (`projectTypeKey`).

`no-secrets-in-context` doesn't deny reading a raw Transcript: that would also stop looking into
one for anything else, a grep that only counts lines too. The rule rests on the skill's text.

When a Stall's cause is in one of bunderlog's plugins, such as a Check's false alarm or a skill's
rule, a Retro writes out an issue to file on `bunderlog/claude-plugins` rather than a change: a
project's copy of the plugin is replaced by its next Release. In this repo, the plugins' own, it
makes the change.

## Considered options

- The condenser as a TypeScript script run with `bun` — `bun` would have to be on every machine
  (ADR binary).
- Masking by shape only — a short token, or one without digits, would still show.
- Masking only the kinds `no-secrets-in-commits` knows — one of an unknown kind would show.
- A call's size in characters — simple and exactly one call's, but only an estimate of tokens.
- Dollars for a Retro's calls, from a price table in the plugin — stale with each new model or
  price, and nothing on a subscription is paid per token; the Assessment's Workflow cost takes that
  cost (above), as a table read again for each new model is cheaper than comparing runs by hand.
- `no-secrets-in-context` denying reads of `~/.claude/projects/**/*.jsonl` — no Secret would come
  back by any path, but every other look into a Transcript would be denied too.

## Consequences

- Nothing stops Claude reading a raw Transcript but the skill's text.
- A long id that mixes letters and digits is masked too; a password of letters only, or a hex
  Secret, still shows where nothing names it.
- Revisit when a Retro is found to have read a raw Transcript, or a Secret shows through the mask.
