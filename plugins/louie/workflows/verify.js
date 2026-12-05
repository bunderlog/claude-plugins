export const meta = {
  name: 'verify',
  description: 'Verify a change against what the project agreed: its ADRs, glossary, Guidelines, and the acceptance criteria of its Ticket or PRD, one verifier for each, and report each departure with file:line. Changes nothing.',
  whenToUse: 'When the user asks to verify or check a change against the project\'s decisions or criteria. Offer it, in a line and once, at the end of a task that serves a Ticket or a PRD with acceptance criteria, before its commit or PR, and run it only if the user agrees. Takes a commit range, a branch, a PR, a Ticket or a PRD; by default the current branch and the working tree. Not for hunting bugs, which a code review does, or for whether the change works when run, which Claude Code\'s /verify checks.',
  phases: [{ title: 'Verify' }],
}

// args: what the user named, as text (a commit range, a branch, a PR, a Ticket or a PRD), an array
// of it, or { target }; nothing for the current branch and the working tree.
//
// One verifier for each source of what was agreed (PRD implement), so each reads its source whole
// rather than a quarter of four; the script, not a model, joins their findings and decides. The
// agent's name repeats names.VERIFIER, as a script can't import it.

const target = typeof args === 'string' ? args : Array.isArray(args) ? args.join(' ') : (args && args.target) || ''

const SOURCES = [
  { key: 'adr', title: 'ADRs' },
  { key: 'glossary', title: 'Glossary' },
  { key: 'guidelines', title: 'Guidelines' },
  { key: 'criteria', title: 'Acceptance criteria' },
]

const SCHEMA = {
  type: 'object',
  properties: {
    departures: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          at: { type: 'string', description: 'file:line of the change' },
          what: { type: 'string', description: 'what the change does there, one sentence' },
          from: { type: 'string', description: 'what it departs from: ADR <subject>, the glossary\'s <term>, <guideline>.md\'s rule, or the criterion, quoted in a line, with its file:line' },
          blocks: { type: 'boolean', description: 'true when it contradicts a decision, a term\'s meaning or a criterion, so the change shouldn\'t merge as it is; false for what a later edit can fix' },
        },
        required: ['at', 'what', 'from', 'blocks'],
      },
    },
    criteria: {
      type: 'array',
      description: 'the acceptance criteria source only: each criterion the change serves; empty for the other sources',
      items: {
        type: 'object',
        properties: {
          criterion: { type: 'string', description: 'the criterion, quoted in a line' },
          at: { type: 'string', description: 'file:line of the code or test that meets it, or of the criterion where nothing does' },
          verdict: { type: 'string', enum: ['met-tested', 'met-untested', 'not-met', 'not-checked'] },
          why: { type: 'string', description: 'the test that checks it, or what is missing, one sentence' },
        },
        required: ['criterion', 'at', 'verdict', 'why'],
      },
    },
    checked: {
      type: 'array',
      items: { type: 'string' },
      description: 'what of your source you read, each by its path: the ADRs, the glossary, the Guidelines, or the Ticket or PRD whose criteria you took; empty when you found none',
    },
    not_checked: {
      type: 'array',
      items: { type: 'string' },
      description: 'what you could not check by reading, and why, one sentence each; empty when nothing',
    },
    change: { type: 'string', description: 'the change you checked: its range or branch, and its files' },
  },
  required: ['departures', 'criteria', 'checked', 'not_checked', 'change'],
}

phase('Verify')
const results = await parallel(
  SOURCES.map((s) => () =>
    agent(
      `Source: ${s.title} only. Check the change against this one source, as your instructions' ` +
        `section for it says, and leave the other sources to the other verifiers.\n` +
        `The change: ${target || 'the default, the current branch and the working tree'}.`,
      // medium, not the session's effort: on 2026-12-05 it found as much as xhigh for about a third
      // less (ADR verify).
      { agentType: 'louie:verifier', effort: 'medium', schema: SCHEMA, label: s.key },
    ),
  ),
)

const departures = []
const criteria = []
const notChecked = []
const checked = []
const lines = []
results.forEach((r, i) => {
  const s = SOURCES[i]
  if (!r) {
    notChecked.push(`${s.title}: the verifier returned nothing`)
    return
  }
  r.departures.forEach((d) => departures.push({ ...d, source: s.key }))
  if (s.key === 'criteria') criteria.push(...r.criteria)
  // A verifier that read nothing, or a Ticket or PRD it took no criterion from, finds nothing as
  // one that looked and found nothing does: the report says so rather than pass it unremarked.
  const read = r.checked || []
  if (!read.length) notChecked.push(`${s.title}: the verifier read nothing of its source`)
  else if (s.key === 'criteria' && !r.criteria.length)
    notChecked.push(`${s.title}: the verifier read ${read.join(', ')} but returned no criterion`)
  if (read.length) checked.push(`${s.title}: ${read.join(', ')}`)
  r.not_checked.forEach((n) => notChecked.push(`${s.title}: ${n}`))
  if (!lines.length) lines.push(`Change: ${r.change}`)
})

departures.sort((a, b) => Number(b.blocks) - Number(a.blocks))
const fails = departures.some((d) => d.blocks) || criteria.some((c) => c.verdict === 'not-met')
const verdict = fails ? 'fail' : 'pass'

lines.push('', `Verdict: ${verdict}`, '', 'Departures:')
if (!departures.length) lines.push('- none')
departures.forEach((d) => lines.push(`- [${d.source}] ${d.at} — ${d.what} — ${d.from}${d.blocks ? ' (blocks)' : ''}`))
lines.push('', 'Acceptance criteria:')
if (!criteria.length) lines.push('- none found for this change')
criteria.forEach((c) => lines.push(`- ${c.verdict}: ${c.criterion} — ${c.at} — ${c.why}`))
if (checked.length) {
  lines.push('', 'Checked:')
  checked.forEach((c) => lines.push(`- ${c}`))
}
if (notChecked.length) {
  lines.push('', 'Not checked:')
  notChecked.forEach((n) => lines.push(`- ${n}`))
}

return { verdict, departures, criteria, checked, not_checked: notChecked, report: lines.join('\n') }
