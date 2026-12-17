// Live status: what the server's /live answer says is being worked on right now.
// Heartbeats are unchecked (a worker says it is busy); the data files are the checked state.
// The two are shown apart so nobody reads "working" as "done".

import type { Look } from './status';

export type LiveState = 'working' | 'settled' | 'failed';

export interface LiveItem {
  item: string;
  state: LiveState;
  round?: string;
  note?: string;
  why?: string;
  attempt?: number;
  started?: string;
  updated?: string;
}

export interface LiveRun {
  round: string;
  group: string | null;
  items: string[];
  started?: string;
  updated?: string;
}

/** The project's open run (if any) and its heartbeats, as /live answers. */
export interface LiveSnapshot {
  stamp: string;
  scope: string;
  run: LiveRun | null;
  items: LiveItem[];
}

const STATES: readonly LiveState[] = ['working', 'settled', 'failed'];
const text = (v: unknown): string | undefined => (typeof v === 'string' && v ? v : undefined);

/** Read a /live answer; anything that does not have its shape reads as null. */
export function parseLive(body: string): LiveSnapshot | null {
  let raw: unknown;
  try {
    raw = JSON.parse(body);
  } catch {
    return null;
  }
  if (!raw || typeof raw !== 'object') return null;
  const p = raw as Record<string, unknown>;
  if (typeof p.stamp !== 'string' || typeof p.scope !== 'string') return null;
  const r = p.run as Record<string, unknown> | null | undefined;
  const run: LiveRun | null =
    r && typeof r === 'object' && typeof r.round === 'string'
      ? {
          round: r.round,
          group: text(r.group) ?? null,
          items: Array.isArray(r.items) ? r.items.filter((i): i is string => typeof i === 'string') : [],
          started: text(r.started),
          updated: text(r.updated),
        }
      : null;
  const items: LiveItem[] = [];
  for (const b of Array.isArray(p.items) ? (p.items as Record<string, unknown>[]) : []) {
    if (!b || typeof b.item !== 'string' || !STATES.includes(b.state as LiveState)) continue;
    items.push({
      item: b.item,
      state: b.state as LiveState,
      round: text(b.round),
      note: text(b.note),
      why: text(b.why),
      attempt: typeof b.attempt === 'number' ? b.attempt : undefined,
      started: text(b.started),
      updated: text(b.updated),
    });
  }
  return { stamp: p.stamp, scope: p.scope, run, items };
}

/** Each heartbeat by the key the data uses for a feature: `SCOPE:FEAT-NNN`. */
export function liveByKey(snap: LiveSnapshot | null): Map<string, LiveItem> {
  const out = new Map<string, LiveItem>();
  for (const b of snap?.items ?? []) out.set(`${snap!.scope}:${b.item}`, b);
  return out;
}

const ROUND_WORDS: Record<string, string> = {
  features: 'Writing features',
  tasks: 'Writing tasks',
  review: 'Reviewing',
};

export function roundWords(round: string): string {
  return ROUND_WORDS[round] ?? round.charAt(0).toUpperCase() + round.slice(1);
}

/** The pill beside a feature while its run is open. */
export function liveLook(b: LiveItem): Look {
  if (b.state === 'working') return { shape: 'diamond', tone: 'live', label: 'Working' };
  if (b.state === 'failed') return { shape: 'triangle', tone: 'danger', label: 'Check failed' };
  return { shape: 'check', tone: 'ok', label: 'Just updated' };
}

/** A pill's hover text: what the worker said, or why the check failed. */
export function liveTitle(b: LiveItem): string {
  const round = b.round ? `${roundWords(b.round)}. ` : '';
  if (b.state === 'failed') return `${round}${b.why ?? 'Its check failed.'}`;
  if (b.state === 'working') return `${round}${b.note ?? 'Started'}${b.attempt && b.attempt > 1 ? ` (try ${b.attempt})` : ''}. Not checked yet.`;
  return `${round}Checked and saved; the page shows the new state.`;
}

export interface RunSummary {
  round: string;
  group: string | null;
  working: number;
  settled: number;
  failed: number;
  queued: number;
  total: number;
}

/** The open run summed up; null when no run is open. */
export function runSummary(snap: LiveSnapshot | null): RunSummary | null {
  const run = snap?.run;
  if (!snap || !run) return null;
  const mine = snap.items.filter((b) => run.items.includes(b.item));
  const count = (s: LiveState) => mine.filter((b) => b.state === s).length;
  return {
    round: run.round,
    group: run.group,
    working: count('working'),
    settled: count('settled'),
    failed: count('failed'),
    queued: run.items.length - mine.length,
    total: run.items.length,
  };
}

/** The run in words: "Writing features · general · 2 working · 1 of 4 done". */
export function runWords(r: RunSummary): string {
  const parts = [roundWords(r.round)];
  if (r.group) parts.push(r.group);
  if (r.working) parts.push(`${r.working} working`);
  parts.push(`${r.settled} of ${r.total} done`);
  if (r.failed) parts.push(`${r.failed} failed`);
  return parts.join(' · ');
}
