import { test } from 'node:test'
import assert from 'node:assert/strict'
import { run } from './harness.mjs'

const empty = { departures: [], criteria: [], checked: ['.about/x.md'], not_checked: [], change: 'main..HEAD: a.py' }

// One verifier per source; a blocking departure or an unmet criterion fails the change, and the
// report names each finding's source and file:line (PRD implement).
test('verify fails on an ADR departure and an unmet criterion', async () => {
  const { result, calls } = await run('verify', 'main..HEAD', {
    agent: (_, o) =>
      o.label === 'adr'
        ? { ...empty, departures: [{ at: 'a.py:3', what: 'calls B', from: 'ADR ordering', blocks: true }] }
        : o.label === 'criteria'
          ? { ...empty, checked: ['.about/prd/x.md'], criteria: [{ criterion: 'c1', at: 'a.py:1', verdict: 'not-met', why: 'no code' }] }
          : empty,
  })
  assert.deepEqual(calls.map((c) => c.label), ['adr', 'glossary', 'guidelines', 'criteria'])
  assert.ok(calls.every((c) => c.agentType === 'louie:verifier'))
  assert.equal(result.verdict, 'fail')
  assert.match(result.report, /\[adr\] a\.py:3 — calls B — ADR ordering \(blocks\)/)
  assert.match(result.report, /not-met: c1 — a\.py:1 — no code/)
})

test('verify takes its target as an array of one', async () => {
  const { calls } = await run('verify', ['main..HEAD'], { agent: () => empty })
  assert.match(calls[0].prompt, /main\.\.HEAD/)
})

test('verify passes with nothing found, and names a verifier that returned nothing', async () => {
  const met = { ...empty, criteria: [{ criterion: 'c1', at: 'a.py:1', verdict: 'met-tested', why: 't1' }] }
  const { result } = await run('verify', undefined, {
    agent: (_, o) => (o.label === 'glossary' ? null : o.label === 'criteria' ? met : empty),
  })
  assert.equal(result.verdict, 'pass')
  assert.deepEqual(result.not_checked, ['Glossary: the verifier returned nothing'])
})

// A verifier that read nothing, or read a PRD and returned no criterion, is named under Not checked,
// and what each read is listed, so a pass that checked nothing doesn't read as one that looked.
test('verify names a source that checked nothing, and what each read', async () => {
  const { result } = await run('verify', 'main..HEAD', {
    agent: (_, o) =>
      o.label === 'glossary'
        ? { ...empty, checked: [] }
        : o.label === 'criteria'
          ? { ...empty, checked: ['.about/prd/x.md'] }
          : empty,
  })
  assert.equal(result.verdict, 'pass')
  assert.deepEqual(result.not_checked, [
    'Glossary: the verifier read nothing of its source',
    'Acceptance criteria: the verifier read .about/prd/x.md but returned no criterion',
  ])
  assert.match(result.report, /Checked:\n- ADRs: \.about\/x\.md\n/)
})
