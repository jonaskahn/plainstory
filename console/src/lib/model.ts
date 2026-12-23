// One model of the work for every screen: the project, its groups in work order, features with
// their stage, state and waits, criteria, tasks with their tracker items, records, diagrams, and
// what waits on the business analyst. Read from the data files only; it decides nothing the kit
// has not written down.

import type { ActivityAgents, ActivityHistory, ActivityRow, FeaturesChanges, FeaturesRow, GraphEdge, ProjectGroups, RecordsRow, TasksRow } from '../../contract/types';
import type { Loaded } from './data/loader';
import { natural, naturalById } from './order';

/** A change request of one feature or several: its own accept and tasks. */
export type ChangeRequest = FeaturesChanges;
export const CR_STAGE_WORD: Record<FeaturesChanges['stage'], string> = { accept: 'Waits for your yes', tasks: 'Tasks to confirm', build: 'In delivery', done: 'Done', withdrawn: 'Withdrawn' };

/** Where a feature is on its way, as a business analyst reads it. From the kit's state and station. */
export const STAGES = [
  ['shape', 'Shape'],
  ['spec', 'Write'],
  ['review', 'Review'],
  ['tasks', 'Tasks'],
  ['ready', 'Handed over'],
  ['delivery', 'In delivery'],
  ['done', 'Done'],
] as const;
export type Stage = (typeof STAGES)[number][0];
export const STAGE_INDEX: Record<Stage, number> = Object.fromEntries(STAGES.map(([k], i) => [k, i])) as Record<Stage, number>;
export const STAGE_NAME: Record<Stage, string> = Object.fromEntries(STAGES) as Record<Stage, string>;

/** How a feature or task stands: shape and word together, never colour alone. */
export type Mood = 'done' | 'prog' | 'todo' | 'block' | 'wait';
export const MOOD_WORD: Record<Mood, string> = { done: 'Done', prog: 'In progress', todo: 'Not started', block: 'Blocked', wait: 'Needs you' };

export type Round = 'empty' | 'features' | 'tasks' | 'done';
export const ROUND_WORD: Record<Round, string> = { empty: 'Empty', features: 'Features', tasks: 'Feature by feature', done: 'Done' };

export interface Project {
  scope: string;
  name: string;
  tracker: string | null;
  /** When ps-ship last pulled the tracker status, or null when it never did. */
  synced: string | null;
  current: string | null;
}

export interface Group {
  key: string; // SCOPE:name
  scope: string;
  name: string;
  order: number;
  goal: string | null;
  round: Round;
  current: boolean;
  features: string[];
}

/** Another feature this one waits for: done first, here or in another project. */
export interface Wait {
  id: string;
  met: boolean;
  cross: boolean;
}

/** A picture that illustrates the feature or one of its criteria (diagrams/, SVG with a PNG twin). */
export interface Diagram {
  key: string;
  scope: string;
  title: string;
  path: string | null;
}

export interface Feature {
  id: string;
  scope: string;
  title: string;
  group: string;
  groupKey: string;
  stage: Stage;
  mood: Mood;
  row: FeaturesRow;
  criteria: string[];
  tasks: string[];
  /** Business objectives and rules it serves (graph: realizes, governed_by). */
  requirements: string[];
  diagrams: Diagram[];
  waits: Wait[];
  neededBy: string[];
  openQuestions: string[];
  blockingQuestion: string | null;
  /** Criteria no task covers, once the tasks are written. */
  gaps: number;
  /** The feature changed after its tasks: the tasks wait for an update. */
  staleTasks: boolean;
  updated: string | null;
}

export interface Criterion {
  id: string;
  scope: string;
  feature: string;
  title: string;
  tasks: string[];
  /** No task covers it although the feature's tasks are written. */
  gap: boolean;
}

export interface Task {
  id: string;
  scope: string;
  feature: string;
  title: string;
  progress: TasksRow['progress'];
  mood: Mood;
  criteria: string[];
  /** The change request the task belongs to, or null for the feature's own task. */
  change: string | null;
  trackerKey: string | null;
  /** Its status on the tracker at the last pull, in the tracker's words. */
  trackerStatus: string | null;
  why: string | null;
  /** Who set the status and through which agent ("tuyen via codex, 2026-12-10T03:40:00Z"). */
  statusBy: string | null;
  path: string | null;
}

export interface Rec {
  id: string;
  /** q, dec, cr, amendment, or idea (an idea brief before any feature exists). */
  kind: string;
  scope: string;
  title: string;
  status: string | null;
  affects: string[];
  blocking: boolean;
  stage: string | null;
  open: boolean;
  since: string | null;
  path: string | null;
  /** An accepted decision: the features that have not taken it in yet. */
  pendingIn: string[];
  /** An idea: whether its purpose is agreed, whether it can be, its proposed slices. */
  agreement?: 'none' | 'fresh' | 'stale';
  ready?: boolean;
  slices?: number;
}

export type DecisionKind = 'purpose' | 'shape' | 'answer' | 'accept' | 'confirm' | 'split' | 'apply' | 'change' | 'changeTasks';
export const DECISION_WORD: Record<DecisionKind, string> = {
  purpose: 'Agree the purpose',
  shape: 'Accept the split of an idea',
  answer: 'Answer a question',
  apply: 'Take in a decision',
  accept: 'Accept the feature',
  confirm: 'Confirm the tasks',
  split: 'Accept the slice',
  change: 'Say yes to a change request',
  changeTasks: 'Confirm the change tasks',
};

/** An icon name (components/Icon.svelte) for each kind of decision. */
export const DECISION_ICON: Record<DecisionKind, string> = { purpose: 'flag', shape: 'tree', answer: 'help', apply: 'link', accept: 'check', confirm: 'tasks', split: 'split', change: 'edit', changeTasks: 'tasks' };

export interface Decision {
  kind: DecisionKind;
  /** The console action that does it (kitlib/console_act.py); null when only the agent can. */
  action: string | null;
  /** What to tell the agent when the console has no action for it. */
  ask?: string;
  verb: string;
  id: string;
  scope: string;
  group: string | null;
  title: string;
  /** How many features it holds back. */
  frees: number;
  blocking: boolean;
  /** What has to happen first, when something does. */
  first: { id: string | null; text: string } | null;
  since: string | null;
}

export interface Model {
  /** The project this folder holds; null before its data is written. */
  project: Project | null;
  groups: Group[];
  features: Feature[];
  criteria: Criterion[];
  tasks: Task[];
  records: Rec[];
  /** Change requests, by each feature they change. */
  changes: Map<string, ChangeRequest[]>;
  decisions: Decision[];
  activity: ActivityRow[];
  /** Agents seen lately and not finished, newest first; working or quiet is `agentActive`. */
  agents: ActivityAgents[];
  /** Every change to every spec file, newest first (kitlib/history.py). */
  history: ActivityHistory[];
  byId: Map<string, Feature | Criterion | Task | Rec>;
  kindOf: Map<string, 'feat' | 'ac' | 'task' | 'rec'>;
  /** Group names in work order. */
  groupNames: string[];
}

const RETIRED = new Set(['superseded', 'withdrawn']);
const OPEN_Q = new Set(['open', 'proposed', 'candidate']);
const PROGRESS_MOOD: Record<TasksRow['progress'], Mood> = { done: 'done', 'in-progress': 'prog', 'not-started': 'todo', blocked: 'block' };
/** Links from a feature to what it serves: business objectives, rules, requirements. */
const SERVES = new Set(['realizes', 'governed_by']);

/** A task title without its tag: "[backend] Record it" → "Record it". */
export const taskTitle = (title: string): string => title.replace(/^\[[A-Za-z-]+\]\s*/, '');

/**
 * Where a feature stands, from the kit's own words (kitlib/lifecycle.py): its status says done
 * (the tracker pull marked every task done) or in development (a task started on the tracker);
 * its station says shape, review, tasks, or deliver (accepted, tasks confirmed: handed over).
 * Anything else is the feature still being written. Publishing is ps-ship's side step, not a
 * stage: a feature being published counts as handed over.
 */
export function stageOf(row: Pick<FeaturesRow, 'state' | 'station'>): Stage {
  if (row.state === 'done') return 'done';
  if (row.state === 'in-development') return 'delivery';
  switch (row.station) {
    case 'shape':
      return 'shape';
    case 'review':
      return 'review';
    case 'tasks':
      return 'tasks';
    case 'deliver':
    case 'publish':
      return 'ready';
    default:
      return 'spec';
  }
}

function roundOf(value: string | null | undefined): Round {
  return value === 'features' || value === 'tasks' || value === 'done' ? value : 'empty';
}

export function buildModel(d: Loaded): Model {
  const top = d.data.project;
  const scope = top?.scope ?? '';
  const groupRows: ProjectGroups[] = top?.groups ?? [];
  const featureRows = (d.data.features?.rows ?? []).filter((f) => !RETIRED.has(f.state));
  const taskRows = (d.data.tasks?.rows ?? []).filter((t) => t.status === 'active');
  const recordRows: RecordsRow[] = d.data.records?.rows ?? [];
  const edges: GraphEdge[] = d.data.graph?.edges ?? [];
  const nodes = d.data.graph?.nodes ?? [];

  const project: Project | null = top
    ? {
        scope,
        name: top.name,
        tracker: top.trackerPlace ? `${top.trackerKind} · ${top.trackerPlace}` : top.trackerKind && top.trackerKind !== 'none' ? top.trackerKind : null,
        synced: top.trackerSynced ?? null,
        current: top.currentGroup,
      }
    : null;

  // Groups: the project's own list, plus any group a feature names that the list lacks.
  const groups: Group[] = groupRows.map((g) => ({
    key: `${scope}:${g.name}`,
    scope,
    name: g.name,
    order: g.order,
    goal: g.goal,
    round: roundOf(g.round),
    current: g.current,
    features: [],
  }));
  const groupBy = new Map(groups.map((g) => [g.key, g]));
  for (const f of featureRows) {
    const key = `${f.scope}:${f.group ?? 'general'}`;
    if (!groupBy.has(key)) {
      const g: Group = { key, scope: f.scope, name: f.group ?? 'general', order: f.groupOrder || 99, goal: f.groupGoal, round: roundOf(f.groupRound), current: false, features: [] };
      groups.push(g);
      groupBy.set(key, g);
    }
  }

  // Criteria from the graph: the feature that has them, the tasks that cover them.
  const nodeBy = new Map(nodes.map((n) => [n.key, n]));
  const criteria: Criterion[] = [];
  const critBy = new Map<string, Criterion>();
  const featCriteria = new Map<string, string[]>();
  const serves = new Map<string, string[]>();
  const illustrated = new Map<string, Set<string>>();
  for (const e of edges) {
    if (SERVES.has(e.rel)) serves.set(e.from, [...(serves.get(e.from) ?? []), e.to]);
    if (e.rel === 'illustrates') illustrated.set(e.to, (illustrated.get(e.to) ?? new Set()).add(e.from));
    if (e.rel !== 'has_ac' || critBy.has(e.to)) continue;
    const c: Criterion = { id: e.to, scope: e.to.split(':')[0], feature: e.from, title: nodeBy.get(e.to)?.title ?? e.to, tasks: [], gap: false };
    criteria.push(c);
    critBy.set(e.to, c);
    featCriteria.set(e.from, [...(featCriteria.get(e.from) ?? []), e.to]);
  }

  const tasks: Task[] = taskRows.map((t) => ({
    id: t.id,
    scope: t.scope,
    feature: t.feature,
    title: taskTitle(t.title),
    progress: t.progress,
    mood: PROGRESS_MOOD[t.progress] ?? 'todo',
    criteria: t.traces.filter((x) => critBy.has(x)),
    change: t.change ?? null,
    trackerKey: t.trackerKey ?? null,
    trackerStatus: t.trackerStatus ?? null,
    why: t.blockedBecause ?? null,
    statusBy: t.statusBy ?? null,
    path: t.path,
  }));
  tasks.sort(naturalById);
  criteria.sort(naturalById);
  for (const list of featCriteria.values()) list.sort(natural);
  const taskBy = new Map(tasks.map((t) => [t.id, t]));
  for (const t of tasks) for (const c of t.criteria) critBy.get(c)?.tasks.push(t.id);
  for (const e of edges) {
    if (e.rel !== 'implements') continue;
    const c = critBy.get(e.to);
    if (c && !c.tasks.includes(e.from) && taskBy.has(e.from)) c.tasks.push(e.from);
  }
  for (const c of criteria) c.tasks.sort(natural);
  const tasksOf = new Map<string, string[]>();
  for (const t of tasks) tasksOf.set(t.feature, [...(tasksOf.get(t.feature) ?? []), t.id]);

  const changes = new Map<string, ChangeRequest[]>();
  for (const c of d.data.features?.changes ?? []) {
    // One request can change several features; it shows under each of them.
    for (const f of new Set([c.feature, ...(c.features ?? [])])) changes.set(f, [...(changes.get(f) ?? []), c]);
  }
  for (const list of changes.values()) list.sort(naturalById);

  const records: Rec[] = recordRows.map((r) => ({
    id: r.id,
    kind: r.kind,
    scope: r.scope,
    title: r.title,
    status: r.status,
    affects: r.affects,
    blocking: r.kind === 'q' && !!r.blocking,
    stage: r.stage ?? null,
    open: r.kind === 'q' ? OPEN_Q.has(r.status ?? '') : r.kind === 'cr' ? r.status === 'proposed' || r.status === 'open' : false,
    since: r.created ?? r.updated,
    path: r.path,
    pendingIn: r.pendingIn ?? [],
  }));
  // A nested change request is a record too, even where the records file does not list it.
  const recordIds = new Set(records.map((r) => r.id));
  for (const c of d.data.features?.changes ?? []) {
    if (recordIds.has(c.id)) continue;
    records.push({ id: c.id, kind: 'cr', scope: c.scope, title: c.title, status: c.status, affects: c.features ?? [c.feature], blocking: false, stage: null, open: c.stage === 'accept' || c.stage === 'tasks', since: c.created, path: c.path, pendingIn: [] });
  }
  for (const i of d.data.features?.ideas ?? []) {
    records.push({
      id: i.id,
      kind: 'idea',
      scope: i.scope,
      title: i.title,
      status: i.agreement === 'fresh' ? 'agreed' : i.agreement === 'stale' ? 'changed since agreed' : 'not agreed',
      affects: i.features,
      blocking: false,
      stage: null,
      open: i.agreement !== 'fresh' || (i.slices > 0 && !i.features.length),
      since: i.updated,
      path: i.path,
      pendingIn: [],
      agreement: i.agreement,
      ready: i.ready,
      slices: i.slices,
    });
  }
  records.sort(naturalById);
  const openQs = new Map<string, Rec[]>();
  for (const r of records) if (r.kind === 'q' && r.open) for (const a of r.affects) openQs.set(a, [...(openQs.get(a) ?? []), r]);

  const known = new Set(featureRows.map((f) => f.id));
  const features: Feature[] = featureRows.map((row) => {
    const missing = new Set(row.waitsFor.map((w) => w.split(':').slice(1).join(':')));
    const waits: Wait[] = row.dependsOn.map((id) => ({ id, met: !missing.has(id), cross: id.split(':')[0] !== row.scope }));
    const mine = tasksOf.get(row.id) ?? [];
    const crit = featCriteria.get(row.id) ?? [];
    const written = mine.length > 0 || row.tasksState === 'confirmed' || row.tasksState === 'unconfirmed';
    for (const c of crit) {
      const item = critBy.get(c);
      if (item && written && !item.tasks.length) item.gap = true;
    }
    const stage = stageOf(row);
    const qs = openQs.get(row.id) ?? [];
    const drawn = new Set([row.id, ...crit].flatMap((k) => [...(illustrated.get(k) ?? [])]));
    const diagrams: Diagram[] = [...drawn].sort(natural).map((key) => {
      const n = nodeBy.get(key);
      return { key, scope: n?.scope ?? row.scope, title: n?.title || key.split('/').pop() || key, path: n?.path ?? null };
    });
    return {
      id: row.id,
      scope: row.scope,
      title: row.title,
      group: row.group ?? 'general',
      groupKey: `${row.scope}:${row.group ?? 'general'}`,
      stage,
      mood: 'todo' as Mood,
      row,
      criteria: crit,
      tasks: mine,
      requirements: [...new Set(serves.get(row.id) ?? [])].sort(natural),
      diagrams,
      waits,
      neededBy: [],
      openQuestions: [...new Set([...row.openQuestions, ...qs.map((q) => q.id)])].sort(natural),
      blockingQuestion: qs.find((q) => q.blocking && q.stage !== 'dev')?.id ?? null,
      gaps: crit.filter((c) => critBy.get(c)?.gap).length,
      staleTasks: (row.tasksState ?? '').startsWith('stale'),
      updated: row.updated,
    };
  });
  const featBy = new Map(features.map((f) => [f.id, f]));
  for (const f of features) {
    for (const w of f.waits) featBy.get(w.id)?.neededBy.push(f.id);
    groupBy.get(f.groupKey)?.features.push(f.id);
  }
  for (const g of groups) g.features.sort(natural);
  groups.sort((a, b) => a.scope.localeCompare(b.scope) || a.order - b.order);

  // What waits on a person, in the order a person should take it.
  const decisions: Decision[] = [];
  for (const r of records) {
    if (r.kind === 'idea' && r.agreement !== 'fresh' && r.ready)
      decisions.push({ kind: 'purpose', action: 'purpose-agree', verb: 'Agree the purpose', id: r.id, scope: r.scope, group: null, title: r.title, frees: Math.max(1, r.slices ?? 0), blocking: true, first: null, since: r.since });
    else if (r.kind === 'idea' && r.agreement === 'fresh' && (r.slices ?? 0) > 0 && !r.affects.length)
      decisions.push({ kind: 'shape', action: null, ask: `accept the split of ${r.id}`, verb: 'Accept the split', id: r.id, scope: r.scope, group: null, title: r.title, frees: r.slices ?? 1, blocking: true, first: null, since: r.since });
    if (r.kind === 'dec' && r.pendingIn.length) {
      const first = featureRows.find((f) => f.id === r.pendingIn[0]);
      decisions.push({ kind: 'apply', action: 'dec-apply', verb: 'Mark as taken in', id: r.id, scope: r.scope, group: first?.group ?? null, title: r.title, frees: r.pendingIn.length, blocking: false, first: null, since: r.since });
    }
    if (r.kind !== 'q' || !r.open) continue;
    const first = r.affects.map((a) => featBy.get(a)).find(Boolean);
    decisions.push({ kind: 'answer', action: 'q-answer', verb: 'Answer', id: r.id, scope: r.scope, group: first?.group ?? null, title: r.title, frees: r.affects.filter((a) => known.has(a)).length || r.affects.length, blocking: r.blocking, first: null, since: r.since });
  }
  for (const f of features) {
    const common = { id: f.id, scope: f.scope, group: f.group, title: f.title, blocking: false, since: f.updated, frees: f.neededBy.length + 1 };
    const bq = f.blockingQuestion ? { id: f.blockingQuestion, text: 'a blocking question is still open' } : null;
    if (f.stage === 'review' && f.row.featureState !== 'confirmed') decisions.push({ ...common, kind: 'accept', action: 'feature-accept', verb: 'Accept feature', first: bq });
    else if (f.stage === 'shape') decisions.push({ ...common, kind: 'split', action: 'accept-slice', verb: 'Accept slice', first: null });
    else if (f.row.featureState === 'confirmed' && f.row.tasksState === 'unconfirmed') decisions.push({ ...common, kind: 'confirm', action: 'tasks-confirm', verb: 'Confirm tasks', first: f.gaps ? { id: null, text: `${f.gaps} criteria have no task` } : null });
    for (const c of changes.get(f.id) ?? []) {
      if (c.feature !== f.id) continue; // asked once, under the feature it is kept with
      const cr = { id: c.id, scope: c.scope, group: f.group, title: c.title, blocking: false, since: c.created, frees: c.features?.length ?? 1 };
      if (c.stage === 'accept' && c.acceptState !== 'fresh') decisions.push({ ...cr, kind: 'change', action: 'cr-accept', verb: 'Say yes', first: c.blockers.length ? { id: null, text: c.blockers[0] } : null });
      else if (c.stage === 'tasks' && c.tasksState === 'unconfirmed') decisions.push({ ...cr, kind: 'changeTasks', action: 'cr-tasks-confirm', verb: 'Confirm tasks', first: null });
    }
  }
  // Blocking first; among those, the earliest stops on the rail (a purpose, then an idea's split).
  const rail = (d: Decision) => (d.kind === 'purpose' ? 0 : d.kind === 'shape' ? 1 : 2);
  decisions.sort((a, b) => Number(b.blocking) - Number(a.blocking) || rail(a) - rail(b) || Number(!!a.first) - Number(!!b.first) || b.frees - a.frees || natural(a.id, b.id));

  const waiting = new Set(decisions.filter((x) => x.kind !== 'answer').map((x) => x.id));
  for (const f of features) {
    const blockedTask = f.tasks.some((t) => taskBy.get(t)?.progress === 'blocked');
    if (f.stage === 'done') f.mood = 'done';
    else if (f.row.condition === 'blocked' || f.blockingQuestion || blockedTask) f.mood = 'block';
    else if (waiting.has(f.id)) f.mood = 'wait';
    else if (f.row.condition === 'not-started') f.mood = 'todo';
    else f.mood = 'prog';
  }

  const byId = new Map<string, Feature | Criterion | Task | Rec>();
  const kindOf = new Map<string, 'feat' | 'ac' | 'task' | 'rec'>();
  for (const [list, kind] of [[features, 'feat'], [criteria, 'ac'], [tasks, 'task'], [records, 'rec']] as const) {
    for (const item of list) {
      byId.set(item.id, item);
      kindOf.set(item.id, kind);
    }
  }

  // Group names in the order work meets them.
  const first = new Map<string, number>();
  for (const g of groups) first.set(g.name, Math.min(first.get(g.name) ?? Infinity, g.order));
  const groupNames = [...first.keys()].sort((a, b) => first.get(a)! - first.get(b)! || natural(a, b));

  return { project, groups, features, criteria, tasks, records, changes, decisions, activity: d.data.activity?.rows ?? [], agents: d.data.activity?.agents ?? [], history: d.data.activity?.history ?? [], byId, kindOf, groupNames };
}

/** What one group holds. */
export interface GroupSummary {
  name: string;
  groups: Group[];
  features: Feature[];
  order: number;
  current: boolean;
  round: Round;
  goal: string | null;
}

export function summarize(m: Model, name: string): GroupSummary {
  const gs = m.groups.filter((g) => g.name === name);
  const fs = gs.flatMap((g) => g.features.map((id) => m.byId.get(id) as Feature));
  const rounds = gs.map((g) => g.round);
  return {
    name,
    groups: gs,
    features: fs,
    order: Math.min(...gs.map((g) => g.order), 99),
    current: gs.some((g) => g.current),
    round: rounds.find((r) => r !== 'done' && r !== 'empty') ?? (rounds.includes('done') ? 'done' : 'empty'),
    goal: gs.find((g) => g.goal)?.goal ?? null,
  };
}

/** The ID as a person reads it here: bare inside its own project, prefixed anywhere else. */
export function splitId(id: string, scope: string): { prefix: string | null; rest: string } {
  const at = id.indexOf(':');
  if (at < 0) return { prefix: null, rest: id };
  const prefix = id.slice(0, at);
  let rest = id.slice(at + 1);
  if (rest.includes('/')) rest = rest.split('/').pop() ?? rest;
  return { prefix: prefix === scope ? null : prefix, rest };
}

/** "3 days ago", "today", from an ISO date and today's date. */
export function age(iso: string | null, today: Date): string {
  if (!iso) return '';
  const then = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(then.getTime())) return '';
  const days = Math.floor((today.getTime() - then.getTime()) / 86_400_000);
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  if (days < 45) return `${days} days ago`;
  return then.toISOString().slice(0, 10);
}

// ---------------------------------------------------------------- agents

/** An agent with a note this recent is working; older, it went quiet (kitlib/activity.py). */
export const ACTIVE_MINUTES = 60;
export const agentActive = (last: string, now: number): boolean => now - Date.parse(last) <= ACTIVE_MINUTES * 60_000;

/** Two letters for an agent's mark: "claude-code" → "CC", "codex" → "CO", "you" → "YOU". */
export function agentMark(who: string): string {
  if (who === 'you') return 'YOU';
  const parts = who.split(/[-._\s]+/).filter(Boolean);
  const text = parts.length > 1 ? parts[0][0] + parts[1][0] : (parts[0] ?? '?').slice(0, 2);
  return text.toUpperCase();
}

/** A stable colour slot (0–3) per agent name, so one agent keeps its colour everywhere. */
export function agentHue(who: string): number {
  let n = 0;
  for (const ch of who) n = (n * 31 + ch.charCodeAt(0)) >>> 0;
  return n % 4;
}

// ---------------------------------------------------------------- history of the spec files

export type HistoryRow = ActivityHistory;

/** What each kind of spec file is called beside a history line. */
export const HISTORY_KIND_WORD: Record<HistoryRow['kind'], string> = {
  idea: 'Idea brief',
  objective: 'Objective',
  feature: 'Feature',
  question: 'Question',
  decision: 'Decision',
  change: 'Change',
};

/**
 * The history lines that belong to one item, newest first. A feature gathers the lines of its file
 * (feature and tasks); a task, the lines of that file that were about it (its status) and the line
 * that wrote the tasks; a criterion, its feature's lines; a record, its own file.
 */
export function historyOf(m: Model, key: string): HistoryRow[] {
  const kind = m.kindOf.get(key);
  if (kind === 'feat') return m.history.filter((h) => h.feature === key);
  if (kind === 'task') {
    const feature = (m.byId.get(key) as Task | undefined)?.feature;
    // A feature file holds its tasks, so a line about a task names it as its target.
    return m.history.filter((h) => h.feature === feature && h.target === key);
  }
  if (kind === 'ac') {
    const feature = (m.byId.get(key) as Criterion | undefined)?.feature;
    return m.history.filter((h) => h.kind === 'feature' && h.feature === feature);
  }
  return m.history.filter((h) => h.item === key);
}

/** The person on a history line as a person reads it: the name, else the username. */
export const historyWho = (h: Pick<HistoryRow, 'name' | 'user'>): string => h.name || h.user || 'unknown';

/** Two letters for a person: "Tuyen Nguyen" → "TN", "tuyen" → "TU". */
export function personMark(name: string): string {
  const parts = name.split(/[\s._-]+/).filter(Boolean);
  const text = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? '?').slice(0, 2);
  return text.toUpperCase();
}

/** What happened on one line, in a few words; a line that names a target ends "…of". */
export function historyWhat(h: HistoryRow): string {
  if (h.action === 'commit') return `committed${h.commit ? ` ${h.commit.slice(0, 7)}` : ''} (from git)`;
  if (h.action === 'moved') return `moved here${h.from ? ` from ${h.from.split('/').slice(0, -1).join('/')}` : ''}`;
  if (h.action === 'edited') return 'edited outside the kit';
  if (h.action === 'removed') return h.detected ? 'removed outside the kit' : 'removed';
  if (h.action === 'created') return h.detected ? 'created outside the kit' : h.backfilled ? 'created (from git)' : 'created';
  const verb = h.verb || 'changed';
  return h.target && h.target !== h.item ? verb : verb.replace(/ (of|for|on)$/, '');
}

/** Who made a file: its first "created" line (or, seeded from git, its first commit). */
export function createdBy(rows: HistoryRow[]): HistoryRow | null {
  for (let i = rows.length - 1; i >= 0; i--) if (rows[i].action === 'created') return rows[i];
  return null;
}
