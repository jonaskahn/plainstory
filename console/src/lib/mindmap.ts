// A feature as a mind map: the feature in the middle, a branch for each kind of thing linked to it
// (sources, criteria, tasks, questions, decisions and the rest), and the items on each branch.
// Built from the model and the link graph only; the screen decides nothing here. The layout is a
// plain two-sided tree: the "what to build" branches go right, the "what shapes it" branches left.

import { CR_STAGE_WORD, MOOD_WORD, STAGE_NAME, type Criterion, type Feature, type Model, type Rec, type Task } from './model';
import { natural } from './order';
import type { GraphIndex } from './query/engine';
import { label } from './status';

export type BranchKey =
  | 'sources'
  | 'serves'
  | 'criteria'
  | 'tasks'
  | 'questions'
  | 'decisions'
  | 'changes'
  | 'depends'
  | 'neededBy'
  | 'diagrams'
  | 'assets'
  | 'tracker';

export interface BranchSpec {
  key: BranchKey;
  title: string;
  icon: string;
  side: 1 | -1;
  /** Shown even with nothing on it, so the person sees that nothing is there yet. */
  always: boolean;
  /** What an empty branch says. */
  none: string;
}

/** Every branch, in the order it is drawn: right side top to bottom, then left side top to bottom. */
export const BRANCHES: BranchSpec[] = [
  { key: 'sources', title: 'Sources', icon: 'folder', side: 1, always: true, none: 'No source linked yet' },
  { key: 'serves', title: 'Serves', icon: 'flag', side: 1, always: false, none: '' },
  { key: 'criteria', title: 'Acceptance criteria', icon: 'check', side: 1, always: true, none: 'No criteria yet' },
  { key: 'tasks', title: 'Tasks', icon: 'tasks', side: 1, always: true, none: 'No tasks yet' },
  { key: 'questions', title: 'Questions', icon: 'help', side: -1, always: true, none: 'No questions' },
  { key: 'decisions', title: 'Decisions', icon: 'link', side: -1, always: true, none: 'No decisions' },
  { key: 'changes', title: 'Change requests', icon: 'edit', side: -1, always: false, none: '' },
  { key: 'depends', title: 'Depends on', icon: 'clock', side: -1, always: false, none: '' },
  { key: 'neededBy', title: 'Needed by', icon: 'arrow', side: -1, always: false, none: '' },
  { key: 'diagrams', title: 'Diagrams', icon: 'graph', side: -1, always: false, none: '' },
  { key: 'assets', title: 'Assets', icon: 'shapes', side: -1, always: false, none: '' },
  { key: 'tracker', title: 'Tracker issue', icon: 'board', side: -1, always: false, none: '' },
];

export type NodeRole = 'root' | 'branch' | 'item';

export interface MapNode {
  /** Unique in the map: the path from the root, so one task can sit under a criterion and under Tasks. */
  key: string;
  role: NodeRole;
  /** The item it stands for, or null for a branch. */
  id: string | null;
  /** The item's kind (feat, ac, task, q, dec, cr, src, diagram, asset, tracker, ...) or the branch key. */
  kind: string;
  title: string;
  icon: string;
  /** A status shape (components/Mk.svelte), always shown beside `note`. */
  mark: string | null;
  /** The status in words. */
  note: string | null;
  side: 1 | -1;
  /** A short label drawn as a small pill, such as the milestone a feature belongs to. */
  tag?: string | null;
  children: MapNode[];
}

/** Links that say where a feature came from. */
const SOURCE_OUT = new Set(['sourced_from', 'derives_from', 'shaped_from']);
const SOURCE_IN = new Set(['supports']);

function item(parent: string, id: string, kind: string, title: string, icon: string, side: 1 | -1, mark: string | null = null, note: string | null = null, children: MapNode[] = []): MapNode {
  return { key: `${parent}/${id}`, role: 'item', id, kind, title: title || id, icon, mark, note, side, children };
}

function recordLook(r: Rec, f: Feature): { mark: string; note: string } {
  if (r.kind === 'q') {
    if (!r.open) return { mark: 'done', note: label(r.status) };
    return r.blocking ? { mark: 'block', note: `${label(r.status)} · Blocking` } : { mark: 'wait', note: label(r.status) };
  }
  if (r.kind === 'dec') return r.pendingIn.includes(f.id) ? { mark: 'wait', note: 'Not taken in yet' } : { mark: 'done', note: label(r.status) };
  return { mark: r.open ? 'wait' : 'done', note: label(r.status) };
}

function taskNode(parent: string, t: Task, side: 1 | -1): MapNode {
  return item(parent, t.id, 'task', t.title, 'tasks', side, t.mood, MOOD_WORD[t.mood]);
}

/** The mind map of one feature. */
export function featureMap(m: Model, graph: GraphIndex, f: Feature): MapNode {
  const root = f.id;
  const titleOf = (key: string): string => graph.node(key)?.title || (m.byId.get(key) as { title?: string } | undefined)?.title || key;
  const kindOf = (key: string): string => graph.node(key)?.kind ?? (key.startsWith('tracker:') ? 'tracker' : 'item');
  const links = (key: string) => (graph.node(key) ? graph.neighbors(key, 'both') : []);
  const own = [f.id, ...f.criteria];
  const lists: Record<BranchKey, (b: string, side: 1 | -1) => MapNode[]> = {
    sources: (b, side) => {
      const seen = new Map<string, MapNode>();
      for (const key of own) {
        for (const l of links(key)) {
          const yes = l.side === 'out' ? SOURCE_OUT.has(l.rel) : SOURCE_IN.has(l.rel);
          if (!yes || seen.has(l.other) || l.other === f.id) continue;
          const kind = kindOf(l.other);
          seen.set(l.other, item(b, l.other, kind, titleOf(l.other), kind === 'idea' ? 'flag' : 'file', side));
        }
      }
      // An idea brief the feature was sliced from counts as where it came from.
      for (const r of m.records) if (r.kind === 'idea' && r.affects.includes(f.id) && !seen.has(r.id)) seen.set(r.id, item(b, r.id, 'idea', r.title, 'flag', side, r.agreement === 'fresh' ? 'done' : 'wait', label(r.status)));
      return [...seen.values()].sort((a, c) => natural(a.id!, c.id!));
    },
    serves: (b, side) => f.requirements.map((r) => item(b, r, kindOf(r), titleOf(r), 'flag', side)),
    criteria: (b, side) =>
      f.criteria.map((cid) => {
        const c = m.byId.get(cid) as Criterion | undefined;
        const key = `${b}/${cid}`;
        const tasks = (c?.tasks ?? []).map((t) => m.byId.get(t) as Task | undefined).filter((t): t is Task => !!t);
        const done = tasks.filter((t) => t.mood === 'done').length;
        const look = c?.gap ? { mark: 'gap', note: 'No task covers this' } : tasks.length ? { mark: done === tasks.length ? 'done' : 'prog', note: `Done ${done}/${tasks.length}` } : { mark: null, note: null };
        return item(b, cid, 'ac', c?.title ?? titleOf(cid), 'check', side, look.mark, look.note, tasks.map((t) => taskNode(key, t, side)));
      }),
    tasks: (b, side) => f.tasks.map((t) => m.byId.get(t) as Task | undefined).filter((t): t is Task => !!t && !t.change).map((t) => taskNode(b, t, side)),
    questions: (b, side) =>
      m.records
        .filter((r) => r.kind === 'q' && (r.affects.includes(f.id) || f.openQuestions.includes(r.id)))
        .map((r) => ({ r, look: recordLook(r, f) }))
        .map(({ r, look }) => item(b, r.id, 'q', r.title, 'help', side, look.mark, look.note)),
    decisions: (b, side) =>
      m.records
        .filter((r) => r.kind === 'dec' && (r.affects.includes(f.id) || r.pendingIn.includes(f.id)))
        .map((r) => ({ r, look: recordLook(r, f) }))
        .map(({ r, look }) => item(b, r.id, 'dec', r.title, 'link', side, look.mark, look.note)),
    changes: (b, side) => {
      const out = new Map<string, MapNode>();
      const tasksOf = (cr: string) => f.tasks.map((t) => m.byId.get(t) as Task | undefined).filter((t): t is Task => !!t && t.change === cr);
      for (const c of m.changes.get(f.id) ?? []) {
        const key = `${b}/${c.id}`;
        out.set(c.id, item(b, c.id, 'cr', c.title, 'edit', side, c.stage === 'done' ? 'done' : c.stage === 'withdrawn' ? 'todo' : c.stage === 'build' ? 'prog' : 'wait', CR_STAGE_WORD[c.stage], tasksOf(c.id).map((t) => taskNode(key, t, side))));
      }
      for (const r of m.records) {
        if ((r.kind !== 'cr' && r.kind !== 'amendment') || !r.affects.includes(f.id) || out.has(r.id)) continue;
        const look = recordLook(r, f);
        out.set(r.id, item(b, r.id, r.kind, r.title, 'edit', side, look.mark, look.note));
      }
      return [...out.values()].sort((a, c) => natural(a.id!, c.id!));
    },
    depends: (b, side) => f.waits.map((w) => item(b, w.id, 'feat', titleOf(w.id), 'features', side, w.met ? 'done' : 'wait', w.met ? 'Done' : 'Not done yet')),
    neededBy: (b, side) => f.neededBy.map((n) => item(b, n, 'feat', titleOf(n), 'features', side, null, 'Waits for this one')),
    diagrams: (b, side) => f.diagrams.map((d) => item(b, d.key, 'diagram', d.title, 'graph', side)),
    assets: (b, side) => {
      const seen = new Set<string>();
      const out: MapNode[] = [];
      for (const key of own) for (const l of links(key)) if (l.side === 'out' && l.rel === 'uses_asset' && !seen.has(l.other)) {
        seen.add(l.other);
        out.push(item(b, l.other, 'asset', titleOf(l.other), 'shapes', side));
      }
      return out.sort((a, c) => natural(a.id!, c.id!));
    },
    tracker: (b, side) => {
      const keys = links(f.id).filter((l) => l.side === 'out' && l.rel === 'published_as').map((l) => l.other);
      if (!keys.length && f.row.tracker) keys.push(`tracker:${f.row.tracker}`);
      return [...new Set(keys)].map((k) => item(b, k, 'tracker', k.replace(/^tracker:/, ''), 'board', side, null, f.row.trackerStatus ?? null));
    },
  };
  const children: MapNode[] = [];
  for (const spec of BRANCHES) {
    const key = `${root}/${spec.key}`;
    const items = lists[spec.key](key, spec.side);
    if (!items.length && !spec.always) continue;
    children.push({ key, role: 'branch', id: null, kind: spec.key, title: spec.title, icon: spec.icon, mark: null, note: items.length ? String(items.length) : spec.none, side: spec.side, children: items });
  }
  return { key: root, role: 'root', id: f.id, kind: 'feat', title: f.title, icon: 'features', mark: f.mood, note: MOOD_WORD[f.mood], side: 1, children };
}

// ---------------------------------------------------------------- the whole project

/**
 * Where to split groups between the two sides: the first `k` go right, the rest left, with `k`
 * picked so both sides hold about as many features. Work order reads top to bottom on each side.
 */
export function balance(sizes: number[]): number {
  if (sizes.length < 2) return sizes.length;
  const total = sizes.reduce((a, b) => a + b, 0);
  let best = 1;
  let gap = Infinity;
  let right = 0;
  for (let k = 1; k < sizes.length; k++) {
    right += sizes[k - 1];
    const d = Math.abs(right - (total - right));
    if (d < gap) {
      gap = d;
      best = k;
    }
  }
  return best;
}

/**
 * The project as a mind map: the project in the middle, a branch for each group in work order,
 * and each group's features on it with their stage, how they stand and their milestone as a tag.
 */
export function projectMap(m: Model): MapNode {
  const root = 'project';
  const byGroup = new Map<string, Feature[]>();
  for (const f of m.features) byGroup.set(f.group, [...(byGroup.get(f.group) ?? []), f]);
  const order = [...m.groupNames.filter((g) => byGroup.has(g)), ...[...byGroup.keys()].filter((g) => !m.groupNames.includes(g)).sort(natural)];
  const split = balance(order.map((g) => byGroup.get(g)!.length));
  const children = order.map((g, i): MapNode => {
    const side: 1 | -1 = i < split ? 1 : -1;
    const key = `${root}/${g}`;
    // Features with a milestone first, by milestone; then the rest, each by ID.
    const feats = [...byGroup.get(g)!].sort((a, b) => Number(!a.row.milestone) - Number(!b.row.milestone) || natural(a.row.milestone ?? '', b.row.milestone ?? '') || natural(a.id, b.id));
    const items = feats.map((f) => ({ ...item(key, f.id, 'feat', f.title, 'features', side, f.mood, `${STAGE_NAME[f.stage]} · ${MOOD_WORD[f.mood]}`), tag: f.row.milestone ? `Milestone ${f.row.milestone}` : 'No milestone' }));
    const current = m.project?.current === g;
    return { key, role: 'branch', id: null, kind: 'group', title: g, icon: 'folder', mark: null, note: String(items.length), side, tag: current ? 'Working now' : null, children: items };
  });
  const n = m.features.length;
  return { key: root, role: 'root', id: null, kind: 'project', title: m.project?.name || 'This project', icon: 'home', mark: null, note: `${n} feature${n === 1 ? '' : 's'} in ${order.length} group${order.length === 1 ? '' : 's'}`, side: 1, children };
}

// ---------------------------------------------------------------- open and closed

/** What is open when the map first shows: the feature and every branch, so each item is in view. */
export function defaultOpen(root: MapNode): Set<string> {
  return new Set([root.key, ...root.children.map((c) => c.key)]);
}

/** Every node that has something under it. */
export function allOpen(root: MapNode): Set<string> {
  const out = new Set<string>();
  const walk = (n: MapNode) => {
    if (n.children.length) out.add(n.key);
    n.children.forEach(walk);
  };
  walk(root);
  return out;
}

/** Only the branches show, each with its count. */
export const allClosed = (root: MapNode): Set<string> => new Set([root.key]);

export function toggle(open: Set<string>, key: string): Set<string> {
  const next = new Set(open);
  if (next.has(key)) next.delete(key);
  else next.add(key);
  return next;
}

// ---------------------------------------------------------------- layout

export const SIZE: Record<NodeRole, { w: number; h: number }> = {
  root: { w: 260, h: 84 },
  branch: { w: 200, h: 44 },
  item: { w: 260, h: 56 },
};
/** An item with a tag takes a third line for it. */
export const sizeOf = (n: MapNode): { w: number; h: number } => (n.role === 'item' && n.tag ? { w: SIZE.item.w, h: 76 } : SIZE[n.role]);
/** Room between a parent and its children, between siblings, and between two branches. */
const GAP_X = 56;
const GAP_Y = 10;
const GAP_BRANCH = 22;

export interface Placed {
  node: MapNode;
  /** Top-left corner; the feature's centre is at 0,0. */
  x: number;
  y: number;
  w: number;
  h: number;
  depth: number;
  open: boolean;
  /** How many items sit under it, open or not. */
  hidden: number;
  parent: string | null;
}

export interface Link {
  key: string;
  from: string;
  to: string;
  d: string;
}

export interface Laid {
  nodes: Placed[];
  links: Link[];
  byKey: Map<string, Placed>;
  bounds: { x: number; y: number; w: number; h: number };
}

/** A smooth curve from the outer edge of a parent to the inner edge of a child. */
export function curve(a: { x: number; y: number }, b: { x: number; y: number }): string {
  const mid = (a.x + b.x) / 2;
  const r = (n: number) => Math.round(n * 10) / 10;
  return `M${r(a.x)},${r(a.y)} C${r(mid)},${r(a.y)} ${r(mid)},${r(b.y)} ${r(b.x)},${r(b.y)}`;
}

export function layout(root: MapNode, open: Set<string>): Laid {
  const height = new Map<string, number>();
  const shown = (n: MapNode) => open.has(n.key) && n.children.length > 0;
  const measure = (n: MapNode): number => {
    const own = sizeOf(n).h;
    let total = own;
    if (shown(n)) {
      const gap = n.role === 'root' ? GAP_BRANCH : GAP_Y;
      const kids = n.children.reduce((sum, c) => sum + measure(c), 0) + gap * (n.children.length - 1);
      total = Math.max(own, kids);
    }
    height.set(n.key, total);
    return total;
  };
  const count = (n: MapNode): number => n.children.reduce((s, c) => s + (c.role === 'item' ? 1 : 0) + count(c), 0);

  const nodes: Placed[] = [];
  const links: Link[] = [];
  const rootSize = SIZE.root;
  const rootPlaced: Placed = { node: root, x: -rootSize.w / 2, y: -rootSize.h / 2, w: rootSize.w, h: rootSize.h, depth: 0, open: open.has(root.key), hidden: count(root), parent: null };
  nodes.push(rootPlaced);

  // Lay out one node's children in a column beside it, centred on the node.
  const place = (parent: Placed, kids: MapNode[], side: 1 | -1, gap: number) => {
    const total = kids.reduce((s, c) => s + (height.get(c.key) ?? 0), 0) + gap * (kids.length - 1);
    let top = parent.y + parent.h / 2 - total / 2;
    for (const c of kids) {
      const size = sizeOf(c);
      const block = height.get(c.key) ?? size.h;
      const x = side === 1 ? parent.x + parent.w + GAP_X : parent.x - GAP_X - size.w;
      const p: Placed = { node: c, x, y: top + block / 2 - size.h / 2, w: size.w, h: size.h, depth: parent.depth + 1, open: shown(c), hidden: count(c), parent: parent.node.key };
      nodes.push(p);
      const from = { x: side === 1 ? parent.x + parent.w : parent.x, y: parent.y + parent.h / 2 };
      const to = { x: side === 1 ? p.x : p.x + p.w, y: p.y + p.h / 2 };
      links.push({ key: `${parent.node.key}>${c.key}`, from: parent.node.key, to: c.key, d: curve(from, to) });
      if (shown(c)) place(p, c.children, side, GAP_Y);
      top += block + gap;
    }
  };

  measure(root);
  if (shown(root)) {
    for (const side of [1, -1] as const) place(rootPlaced, root.children.filter((c) => c.side === side), side, GAP_BRANCH);
  }

  let x0 = Infinity;
  let y0 = Infinity;
  let x1 = -Infinity;
  let y1 = -Infinity;
  for (const p of nodes) {
    x0 = Math.min(x0, p.x);
    y0 = Math.min(y0, p.y);
    x1 = Math.max(x1, p.x + p.w);
    y1 = Math.max(y1, p.y + p.h);
  }
  return { nodes, links, byKey: new Map(nodes.map((p) => [p.node.key, p])), bounds: { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } };
}

// ---------------------------------------------------------------- the view: pan and zoom

export interface View {
  x: number;
  y: number;
  k: number;
}

export const ZOOM = { min: 0.3, max: 1.6, step: 1.2 };
export const clampZoom = (k: number): number => Math.min(ZOOM.max, Math.max(ZOOM.min, k));

/** The view that shows the whole map in a frame of the given size, never larger than life. */
export function fit(bounds: Laid['bounds'], width: number, height: number, pad = 32): View {
  const k = clampZoom(Math.min(1, (width - pad * 2) / Math.max(1, bounds.w), (height - pad * 2) / Math.max(1, bounds.h)));
  return { k, x: width / 2 - (bounds.x + bounds.w / 2) * k, y: height / 2 - (bounds.y + bounds.h / 2) * k };
}

/** Zoom by a factor about a point of the frame, so what is under the pointer stays there. */
export function zoomAt(v: View, factor: number, px: number, py: number): View {
  const k = clampZoom(v.k * factor);
  const s = k / v.k;
  return { k, x: px - (px - v.x) * s, y: py - (py - v.y) * s };
}

/** Move the view the least so that a box of the map is inside the frame. */
export function reveal(v: View, box: { x: number; y: number; w: number; h: number }, width: number, height: number, pad = 24): View {
  const left = box.x * v.k + v.x;
  const top = box.y * v.k + v.y;
  const right = left + box.w * v.k;
  const bottom = top + box.h * v.k;
  let dx = 0;
  let dy = 0;
  if (left < pad) dx = pad - left;
  else if (right > width - pad) dx = width - pad - right;
  if (top < pad) dy = pad - top;
  else if (bottom > height - pad) dy = height - pad - bottom;
  return dx || dy ? { ...v, x: v.x + dx, y: v.y + dy } : v;
}
