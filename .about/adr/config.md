# No plugin has a Config: each part is on where Claude Code turns its plugin on

Date: 2026-11-28

None of bunderlog's plugins reads a settings file of its own or creates one (PRD no-config):
bagheera's Checks in Hooks and Session review, louie's Guidelines and baloo's skills are on in
every repo where Claude Code's `enabledPlugins` turns their plugin on, and turning that plugin off
is the only switch. The Output style and the Status line are each person's, in their own settings
(ADR output-styles, ADR status-line), and a project that wants its formatter run on Claude's edits
adds its own `PostToolUse` Hook (ADR format-on-edit). A Hook of bagheera's or louie's finds the
repo it runs in as the nearest folder up from the project that holds a `.git`, without running
git, and none in the home folder or Claude Code's own folder.

## Considered options

- The Config, a settings file of the plugin's own in the repo, created at a clone's first session start with every Check on
  and the Guidelines that fit the repo, each part turned on or off by a key of its own, read by
  the plugin's own YAML parser (until 2026-11-10) — a teammate's clone got a Config before anyone
  decided on one, what was on differed from project to project for no reason anyone recorded, and
  about 1,300 lines did nothing but read it and write Claude Code's settings from it.
