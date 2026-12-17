import { describe, expect, it } from 'vitest';
import { liveByKey, liveLook, liveTitle, parseLive, runSummary, runWords } from '../src/lib/live';

const answer = {
  stamp: 'a1',
  scope: 'REF',
  run: { round: 'features', group: 'refunds', items: ['FEAT-001', 'FEAT-002', 'FEAT-003', 'FEAT-004'], started: '2026-12-04T16:00:00Z' },
  items: [
    { item: 'FEAT-001', state: 'settled', round: 'features' },
    { item: 'FEAT-002', state: 'working', round: 'features', note: 'drawing the flow', attempt: 2 },
    { item: 'FEAT-003', state: 'failed', round: 'features', why: 'stray write: questions/Q-099.md' },
    { item: 'FEAT-009', state: 'exploded' },
  ],
};

describe('live status', () => {
  it('reads the /live answer and drops what it does not know', () => {
    const snap = parseLive(JSON.stringify(answer))!;
    expect(snap.stamp).toBe('a1');
    expect(snap.items.map((b) => b.item)).toEqual(['FEAT-001', 'FEAT-002', 'FEAT-003']);
    expect(parseLive(JSON.stringify({ ...answer, run: null }))!.run).toBeNull();
    expect(parseLive('not json')).toBeNull();
    expect(parseLive(JSON.stringify({ stamp: 'a1' }))).toBeNull();
  });

  it('keys each heartbeat the way the data keys a feature', () => {
    const byKey = liveByKey(parseLive(JSON.stringify(answer)));
    expect(byKey.get('REF:FEAT-002')?.state).toBe('working');
    expect(byKey.has('FEAT-002')).toBe(false);
    expect(liveByKey(null).size).toBe(0);
  });

  it('shows working, failed and settled apart, never in colour alone', () => {
    const byKey = liveByKey(parseLive(JSON.stringify(answer)));
    const looks = ['REF:FEAT-001', 'REF:FEAT-002', 'REF:FEAT-003'].map((k) => liveLook(byKey.get(k)!));
    expect(looks.map((l) => l.label)).toEqual(['Just updated', 'Working', 'Check failed']);
    expect(new Set(looks.map((l) => l.shape)).size).toBe(3);
    expect(liveTitle(byKey.get('REF:FEAT-002')!)).toBe('Writing features. drawing the flow (try 2). Not checked yet.');
    expect(liveTitle(byKey.get('REF:FEAT-003')!)).toContain('stray write');
  });

  it('sums the open run', () => {
    const run = runSummary(parseLive(JSON.stringify(answer)))!;
    expect(run).toMatchObject({ round: 'features', working: 1, settled: 1, failed: 1, queued: 1, total: 4 });
    expect(runWords(run)).toBe('Writing features · refunds · 1 working · 1 of 4 done · 1 failed');
    expect(runSummary(parseLive(JSON.stringify({ ...answer, run: null })))).toBeNull();
    expect(runSummary(null)).toBeNull();
  });
});
