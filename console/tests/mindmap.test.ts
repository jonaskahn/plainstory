import { createHash } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { graphIndex } from '../src/lib/data/selectors';
import { allClosed, allOpen, balance, BRANCHES, clampZoom, curve, defaultOpen, featureMap, fit, layout, reveal, projectMap, toggle, ZOOM, zoomAt, type MapNode } from '../src/lib/mindmap';
import { buildModel, type Feature } from '../src/lib/model';
import { read, serve, serveDemo } from './golden';

const branch = (root: MapNode, key: string) => root.children.find((c) => c.kind === key);
const ids = (n: MapNode | undefined) => (n?.children ?? []).map((c) => c.id);

describe('the map of a feature in the trace project', async () => {
  // The trace fixture has no sources or assets; add one of each, the way the graph writes them.
  const graph = JSON.parse(read('trace', 'data/graph.json'));
  graph.nodes.push(
    { key: 'REF:SRC-001', kind: 'src', status: 'active', title: 'Workshop notes, refunds', scope: 'REF', path: 'inputs/sources/raw/notes.md', line: 1, tracker: null, aliases: [], station: null, condition: null },
    { key: 'REF:SRC-002', kind: 'src', status: 'active', title: 'Support ticket export', scope: 'REF', path: 'inputs/sources/raw/tickets.csv', line: 1, tracker: null, aliases: [], station: null, condition: null },
    { key: 'REF:ASSET-001', kind: 'asset', status: 'active', title: 'Refund screen mockup', scope: 'REF', path: 'inputs/assets/refund.png', line: 1, tracker: null, aliases: [], station: null, condition: null },
  );
  const edge = (from: string, rel: string, to: string) => ({ from, rel, to, class: 'declared', file: null, line: 0, resolution: 'resolved' });
  graph.edges.push(edge('REF:FEAT-001', 'sourced_from', 'REF:SRC-001'), edge('REF:SRC-002', 'supports', 'REF:AC-001-1'), edge('REF:FEAT-001', 'uses_asset', 'REF:ASSET-001'));
  const text = JSON.stringify(graph);
  const index = JSON.parse(read('trace', 'data/index.json'));
  index.files['graph.json'].sha256 = createHash('sha256').update(text).digest('hex').replace(/^/, 'sha256:');
  const loaded = await loadAll('./data/', serve('trace', { 'graph.json': text, 'index.json': JSON.stringify(index) }));
  const m = buildModel(loaded);
  const f = m.byId.get('REF:FEAT-001') as Feature;
  const root = featureMap(m, graphIndex(loaded), f);

  it('puts the feature in the middle with its status in words', () => {
    expect(root.role).toBe('root');
    expect(root.id).toBe('REF:FEAT-001');
    expect(root.mark).toBe(f.mood);
    expect(root.note).toBeTruthy();
  });

  it('always shows the core branches, and the others only when something is on them', () => {
    const kinds = root.children.map((c) => c.kind);
    for (const k of ['sources', 'criteria', 'tasks', 'questions', 'decisions']) expect(kinds).toContain(k);
    expect(kinds).not.toContain('diagrams');
    expect(branch(root, 'decisions')?.children).toEqual([]);
    expect(branch(root, 'decisions')?.note).toBe('No decisions');
    // Branches keep their drawing order.
    const order = BRANCHES.map((b) => b.key as string);
    expect([...kinds].sort((a, b) => order.indexOf(a) - order.indexOf(b))).toEqual(kinds);
  });

  it('gathers sources from the feature and from its criteria', () => {
    expect(ids(branch(root, 'sources'))).toEqual(['REF:SRC-001', 'REF:SRC-002']);
    expect(ids(branch(root, 'assets'))).toEqual(['REF:ASSET-001']);
  });

  it('hangs each criterion’s tasks under it and lists every task on its own branch', () => {
    const criteria = branch(root, 'criteria')!;
    expect(ids(criteria)).toEqual(f.criteria);
    const first = criteria.children[0];
    expect(first.children.length).toBeGreaterThan(0);
    for (const t of first.children) expect(t.kind).toBe('task');
    expect(ids(branch(root, 'tasks'))).toEqual(f.tasks);
    const blocked = branch(root, 'tasks')!.children.find((t) => t.id === 'REF:TASK-001-3')!;
    expect(blocked.mark).toBe('block');
    expect(blocked.note).toBe('Blocked');
  });

  it('shows the questions that touch it, the objective it serves and its tracker issue', () => {
    expect(ids(branch(root, 'questions'))).toContain('REF:Q-001');
    expect(ids(branch(root, 'serves'))).toEqual(['REF:BO-001']);
    expect(branch(root, 'tracker')?.children[0].title).toBe('PROJ-101');
  });

  it('gives every node a key no other node has', () => {
    const keys: string[] = [];
    const walk = (n: MapNode) => {
      keys.push(n.key);
      n.children.forEach(walk);
    };
    walk(root);
    expect(new Set(keys).size).toBe(keys.length);
  });

  it('opens every branch at first, and opens or closes one node at a time', () => {
    const open = defaultOpen(root);
    expect(open.has(root.key)).toBe(true);
    for (const c of root.children) expect(open.has(c.key)).toBe(true);
    const crit = branch(root, 'criteria')!.children[0];
    expect(open.has(crit.key)).toBe(false);
    const more = toggle(open, crit.key);
    expect(more.has(crit.key)).toBe(true);
    expect(toggle(more, crit.key).has(crit.key)).toBe(false);
    expect(open.has(crit.key)).toBe(false); // toggle never changes what it was given
    expect(allOpen(root).has(crit.key)).toBe(true);
    expect([...allClosed(root)]).toEqual([root.key]);
  });

  it('lays the map out on two sides without overlaps', () => {
    for (const open of [defaultOpen(root), allOpen(root)]) {
      const laid = layout(root, open);
      const center = laid.byKey.get(root.key)!;
      expect(center.x + center.w / 2).toBe(0);
      expect(center.y + center.h / 2).toBe(0);
      for (const p of laid.nodes) {
        if (p.depth === 0) continue;
        if (p.node.side === 1) expect(p.x).toBeGreaterThan(center.x + center.w);
        else expect(p.x + p.w).toBeLessThan(center.x);
      }
      for (const a of laid.nodes) {
        for (const b of laid.nodes) {
          if (a === b) continue;
          const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
          expect(apart, `${a.node.key} and ${b.node.key}`).toBe(true);
        }
      }
      expect(laid.links.length).toBe(laid.nodes.length - 1);
    }
  });

  it('hides what sits under a closed node and counts it', () => {
    const laid = layout(root, allClosed(root));
    expect(laid.nodes.length).toBe(1 + root.children.length);
    const crit = laid.byKey.get(branch(root, 'criteria')!.key)!;
    expect(crit.open).toBe(false);
    const under = branch(root, 'criteria')!.children;
    expect(crit.hidden).toBe(under.length + under.reduce((s, c) => s + c.children.length, 0));
    expect(layout(root, new Set()).nodes.length).toBe(1);
  });
});

describe('the map of every demo feature', async () => {
  const loaded = await loadAll('./data/', serveDemo());
  const m = buildModel(loaded);
  const g = graphIndex(loaded);

  it('places every linked change request, decision and dependency', () => {
    for (const f of m.features) {
      const root = featureMap(m, g, f);
      const laid = layout(root, allOpen(root));
      expect(laid.nodes.length).toBeGreaterThan(5);
      for (const w of f.waits) expect(ids(branch(root, 'depends'))).toContain(w.id);
      for (const r of m.records.filter((r) => r.kind === 'dec' && r.affects.includes(f.id))) expect(ids(branch(root, 'decisions'))).toContain(r.id);
      for (const c of m.changes.get(f.id) ?? []) expect(ids(branch(root, 'changes'))).toContain(c.id);
    }
    const waiting = m.features.find((f) => f.waits.length)!;
    expect(ids(branch(featureMap(m, g, waiting), 'depends'))).toEqual(waiting.waits.map((w) => w.id));
    const needed = m.features.find((f) => f.neededBy.length)!;
    expect(ids(branch(featureMap(m, g, needed), 'neededBy'))).toEqual(needed.neededBy);
  });
});

describe('the map of the whole project', async () => {
  const loaded = await loadAll('./data/', serveDemo());
  const m = buildModel(loaded);
  const root = projectMap(m);

  it('puts the project in the middle and a branch for each group in work order', () => {
    expect(root.role).toBe('root');
    expect(root.title).toBe(m.project?.name);
    expect(root.note).toContain(`${m.features.length} feature`);
    const groups = root.children.map((c) => c.title);
    expect(new Set(groups)).toEqual(new Set(m.features.map((f) => f.group)));
    const known = groups.filter((g) => m.groupNames.includes(g));
    expect(known).toEqual(m.groupNames.filter((g) => known.includes(g)));
    for (const b of root.children) expect(b.role).toBe('branch');
  });

  it('hangs every feature under its group with its milestone as a tag and its status in words', () => {
    const placed = root.children.flatMap((b) => b.children.map((c) => ({ group: b.title, c })));
    expect(placed.map((p) => p.c.id).sort()).toEqual(m.features.map((f) => f.id).sort());
    for (const { group, c } of placed) {
      const f = m.byId.get(c.id!) as Feature;
      expect(f.group).toBe(group);
      expect(c.tag).toBe(f.row.milestone ? `Milestone ${f.row.milestone}` : 'No milestone');
      expect(c.mark).toBe(f.mood);
      expect(c.note).toContain(' · ');
    }
    // The demo has no milestones yet; with one set, the tag names it and its features lead the group.
    const f = m.features.find((x) => m.features.filter((y) => y.group === x.group).length > 1)!;
    const before = f.row.milestone;
    f.row.milestone = 'M1';
    try {
      const group = projectMap(m).children.find((b) => b.title === f.group)!;
      expect(group.children[0].id).toBe(f.id);
      expect(group.children[0].tag).toBe('Milestone M1');
    } finally {
      f.row.milestone = before;
    }
  });

  it('balances the groups over both sides and lays them out without overlaps', () => {
    if (root.children.length > 1) expect(new Set(root.children.map((c) => c.side))).toEqual(new Set([1, -1]));
    const laid = layout(root, allOpen(root));
    for (const a of laid.nodes) {
      for (const b of laid.nodes) {
        if (a === b) continue;
        const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
        expect(apart, `${a.node.key} and ${b.node.key}`).toBe(true);
      }
    }
    // A tagged feature takes a taller box for its tag.
    const tagged = laid.nodes.find((p) => p.node.tag && p.node.role === 'item')!;
    expect(tagged.h).toBeGreaterThan(56);
  });

  it('splits groups so each side holds about as many features, keeping their order', () => {
    expect(balance([])).toBe(0);
    expect(balance([4])).toBe(1);
    expect(balance([3, 3])).toBe(1);
    expect(balance([1, 1, 4])).toBe(2);
    expect(balance([5, 1, 1, 1, 1])).toBe(1);
  });
});

describe('pan and zoom', () => {
  const bounds = { x: -600, y: -200, w: 1200, h: 400 };

  it('fits the whole map in the frame, never larger than life', () => {
    const v = fit(bounds, 800, 600);
    expect(v.k).toBeCloseTo((800 - 64) / 1200);
    expect(v.x + (bounds.x + bounds.w / 2) * v.k).toBeCloseTo(400);
    expect(v.y + (bounds.y + bounds.h / 2) * v.k).toBeCloseTo(300);
    expect(fit({ x: -10, y: -10, w: 20, h: 20 }, 800, 600).k).toBe(1);
    expect(fit({ x: 0, y: 0, w: 100000, h: 10 }, 800, 600).k).toBe(ZOOM.min);
  });

  it('keeps the point under the pointer still while zooming, within limits', () => {
    const v = { x: 100, y: 50, k: 1 };
    const z = zoomAt(v, 1.5, 300, 200);
    expect((300 - z.x) / z.k).toBeCloseTo((300 - v.x) / v.k);
    expect((200 - z.y) / z.k).toBeCloseTo((200 - v.y) / v.k);
    expect(clampZoom(99)).toBe(ZOOM.max);
    expect(clampZoom(0)).toBe(ZOOM.min);
  });

  it('moves the least to bring a node into view, and not at all when it is in view', () => {
    const v = { x: 0, y: 0, k: 1 };
    expect(reveal(v, { x: 10, y: 10, w: 50, h: 20 }, 800, 600, 0)).toBe(v);
    expect(reveal(v, { x: 900, y: 10, w: 100, h: 20 }, 800, 600, 0)).toEqual({ x: -200, y: 0, k: 1 });
    expect(reveal(v, { x: 10, y: -50, w: 100, h: 20 }, 800, 600, 0)).toEqual({ x: 0, y: 50, k: 1 });
  });

  it('draws a link as a curve between two points', () => {
    expect(curve({ x: 0, y: 0 }, { x: 100, y: 50 })).toBe('M0,0 C50,0 50,50 100,50');
  });
});
