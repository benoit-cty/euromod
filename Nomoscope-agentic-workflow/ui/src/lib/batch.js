// "Accept all checked" on the review page. Pure functions: QueueList holds the
// ticks, App records the decisions, `npm test` checks the rules.

import { acceptGate, buildForm } from './proposal.js';

/** What a tick stands for: one run of one item. A re-run drops the tick. */
export function tickKey(item) {
  return `${item.id}|${item.run_id ?? ''}`;
}

/** Whether a row can be ticked: still pending, and Accept would allow it as proposed. */
export function batchGate(item) {
  if (item.status !== 'pending') return { ok: false, reason: 'already decided' };
  return acceptGate(buildForm(item.proposed_value), item.routing);
}

/**
 * Whether "Check all “No change”" ticks the row: the law confirms the value
 * EUROMOD holds and the automatic checks passed. Anything else, an external
 * assistant's finding included (no critic read it), is ticked by hand.
 */
export function isRoutine(item) {
  return (
    item.routing === 'unchanged' && item.critique?.verdict === 'pass' && !item.external_finding && batchGate(item).ok
  );
}

/**
 * Accept the ticked items one after the other, each its own decision.
 * `current(id)` is the item as the queue holds it now: one decided or re-run
 * since it was ticked is skipped. A refused decision does not stop the others.
 * Returns { accepted, skipped, failed: [{ item, error }] }.
 */
export async function acceptBatch(ticked, { current, accept, onprogress = () => {} }) {
  const result = { accepted: 0, skipped: 0, failed: [] };
  for (const [index, item] of ticked.entries()) {
    onprogress(index, ticked.length);
    const now = current(item.id);
    if (!now || tickKey(now) !== tickKey(item) || !batchGate(now).ok) {
      result.skipped += 1;
      continue;
    }
    try {
      await accept(now);
      result.accepted += 1;
    } catch (e) {
      result.failed.push({ item, error: String(e) });
    }
  }
  return result;
}
