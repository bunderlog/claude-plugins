# louie gives an `sql` Guideline for a migration, kept only for rules an eval shows it changes

2026-12-12

## Symptom

louie has stack Guidelines for `go`, `python`, `typescript` and `vue`, none for SQL. Two projects
on the plugins now keep numbered SQL migrations (`checkmeup` and `chainofsale`,
`apps/api/migrations/NNN_<name>.sql`), and a schema change that isn't backward compatible (a column
renamed or dropped, or added `NOT NULL` with no default, in the same release as the code that
stops using it) breaks the running version during a deploy. The Inbox kept this until a project in
that stack took up the plugins; `react` and `rust` still have none, and wait for one.

## Evidence

- `~/Projects/checkmeup/apps/api/migrations/001_initial.sql` and on, and
  `~/Projects/chainofsale/apps/api/migrations/001_records.sql` and on.
- `plugins/louie/scripts/louie/guidelines.py:298`: each stack's signal is a file extension;
  there is none for `.sql`.
- PRD stack-guidelines and ADR evals: a rule stays in a Guideline only where its grader fails
  without louie and passes with it.

## Acceptance criteria

- An eval case in `evals/sql/`, written before any text of `sql.md`: in a repo with numbered
  migrations, Claude, asked for a schema change that would break the running code (rename a
  column, or add a required one), writes a new migration that the old code still runs against.
  Each grader is a rule, and is run 3 times an arm with louie and without, on the default model and
  on Claude Sonnet.
- `plugins/louie/guidelines/sql.md` holds only rules whose grader fails without louie in at least
  one run on one of the two models and passes with it in every run on both. Where no grader does,
  there is no `sql.md`, and ADR evals records the case as dropped.
- With `sql.md` in place, louie gives it when Claude works on a `.sql` file, as it gives `python`
  for a `.py` file, and the Guidelines index names it.
