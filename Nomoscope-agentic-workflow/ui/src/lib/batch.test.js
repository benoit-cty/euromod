import { test } from 'node:test';
import assert from 'node:assert/strict';
import { acceptBatch, batchGate, isRoutine, tickKey } from './batch.js';

const item = (id, over = {}) => ({
  id,
  run_id: 'r1',
  status: 'pending',
  routing: 'unchanged',
  critique: { verdict: 'pass' },
  proposed_value: {
    value: 1,
    valid_from: '2025-01-01',
    legal_status: 'enacted_in_force',
    references: [{ supporting_extract: 'one' }],
  },
  ...over,
});

test('only a pending item that Accept would allow can be ticked', () => {
  assert.equal(batchGate(item('a')).ok, true);
  assert.equal(batchGate(item('a', { routing: 'changed' })).ok, true);
  assert.equal(batchGate(item('a', { status: 'rejected' })).ok, false);
  assert.equal(batchGate(item('a', { routing: 'provisional' })).ok, false);
  assert.equal(batchGate(item('a', { proposed_value: null })).ok, false);
});

test('check all takes the confirmed values whose checks passed', () => {
  assert.equal(isRoutine(item('a')), true);
  assert.equal(isRoutine(item('a', { routing: 'changed' })), false);
  assert.equal(isRoutine(item('a', { critique: { verdict: 'fail' } })), false);
  assert.equal(isRoutine(item('a', { critique: null })), false);
  assert.equal(isRoutine(item('a', { external_finding: { assistant: 'x' } })), false);
  assert.equal(isRoutine(item('a', { status: 'accepted' })), false);
});

test('a tick belongs to one run', () => {
  assert.notEqual(tickKey(item('a')), tickKey(item('a', { run_id: 'r2' })));
});

test('a batch skips what moved on and goes past a refusal', async () => {
  const ticked = ['ok', 'rerun', 'decided', 'gone', 'refused', 'last'].map((id) => item(id));
  const queue = new Map(ticked.map((i) => [i.id, i]));
  queue.set('rerun', item('rerun', { run_id: 'r2' }));
  queue.set('decided', item('decided', { status: 'rejected' }));
  queue.delete('gone');
  const sent = [];
  const result = await acceptBatch(ticked, {
    current: (id) => queue.get(id),
    accept: async (i) => {
      sent.push(i.id);
      if (i.id === 'refused') throw new Error('no');
    },
  });
  assert.deepEqual(sent, ['ok', 'refused', 'last']);
  assert.equal(result.accepted, 2);
  assert.equal(result.skipped, 3);
  assert.deepEqual(
    result.failed.map((f) => [f.item.id, f.error]),
    [['refused', 'Error: no']],
  );
});
