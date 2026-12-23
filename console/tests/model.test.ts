import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { age, agentActive, agentHue, agentMark, buildModel, splitId, stageOf, summarize, taskTitle, type Feature, type Rec, type Task } from '../src/lib/model';
import { serve, serveDemo } from './golden';

describe('the model of the trace project', async () => {
  const m = buildModel(await loadAll('./data/', serve('trace')));
  const f = (id: string) => m.byId.get(id) as Feature;

  it('reads each feature’s stage from its state and station', () => {
    expect(m.features.map((x) => [x.id, x.stage])).toEqual([
      ['REF:FEAT-001', 'review'],
      ['REF:FEAT-002', 'spec'],
      ['REF:FEAT-003', 'spec'],
    ]);
    expect(stageOf({ state: 'done', station: 'deliver' })).toBe('done');
    expect(stageOf({ state: 'in-development', station: 'deliver' })).toBe('delivery');
    expect(stageOf({ state: 'draft', station: 'shape' })).toBe('shape');
    expect(stageOf({ state: 'ready-to-publish', station: 'publish' })).toBe('ready'); // handed over, not yet in delivery
    expect(stageOf({ state: 'in-development', station: 'publish' })).toBe('delivery');
  });

  it('ties tasks to their criteria, and keeps why a task is blocked', () => {
    const t = (id: string) => m.byId.get(id) as Task;
    expect(t('REF:TASK-001-3').mood).toBe('block');
    expect(t('REF:TASK-001-3').why).toMatch(/refund window/);
    expect(t('REF:TASK-001-1').title).not.toMatch(/^\[/);
    expect(f('REF:FEAT-001').criteria).toEqual(['REF:AC-001-1', 'REF:AC-001-2']);
  });

  it('marks a criterion no task covers once the feature has tasks', () => {
    const gaps = m.criteria.filter((c) => c.gap).map((c) => c.id);
    for (const id of gaps) expect(f((m.byId.get(id) as { feature: string }).feature).tasks.length).toBeGreaterThan(0);
    expect(f('REF:FEAT-001').gaps).toBe(gaps.filter((g) => g.startsWith('REF:AC-001')).length);
  });

  it('puts blocked work first and lists what waits on a person', () => {
    expect(f('REF:FEAT-001').mood).toBe('block'); // a task of it is blocked
    const kinds = m.decisions.map((d) => d.kind);
    expect(kinds).toContain('answer');
    expect(kinds).toContain('accept');
    const accept = m.decisions.find((d) => d.kind === 'accept')!;
    expect(accept.action).toBe('feature-accept');
    expect(m.decisions.findIndex((d) => d.blocking)).toBeLessThanOrEqual(0);
  });

  it('knows every group of the project in work order', () => {
    expect(m.groups.map((g) => [g.name, g.order, g.current])).toEqual([
      ['general', 1, true],
      ['notify', 2, false],
    ]);
    expect(m.groupNames).toEqual(['general', 'notify']);
  });
});

describe('BA-local question presentation', () => {
  it('keeps a Dev question informational while the feature is in review', async () => {
    const data = await loadAll('./data/', serve('trace'));
    const row = data.data.features!.rows.find((r) => r.id === 'REF:FEAT-001')!;
    row.condition = 'in-progress';
    row.station = 'review';
    row.state = 'draft';
    const question = data.data.records!.rows.find((r) => r.kind === 'q')!;
    question.affects = [row.id];
    question.stage = 'dev';
    question.blocking = true;
    question.status = 'open';
    const model = buildModel(data);
    const feature = model.features.find((f) => f.id === row.id)!;
    expect(feature.openQuestions).toContain(question.id);
    expect(feature.blockingQuestion).toBeNull();
    expect(model.decisions.find((d) => d.kind === 'accept' && d.id === row.id)?.first).toBeNull();
    question.stage = 'spec';
    expect(buildModel(data).features.find((f) => f.id === row.id)!.blockingQuestion).toBe(question.id);
  });
});

describe('the model of the demo project', async () => {
  const m = buildModel(await loadAll('./data/', serveDemo()));

  it('keeps a change request inside its feature, never as its own feature or group round', () => {
    const [[feature, crs]] = [...m.changes.entries()];
    expect(crs.map((c) => c.id)).toEqual([`${feature.split(':')[0]}:CR-900`]);
    expect(m.features.some((x) => x.id === crs[0].id)).toBe(false);
    const f = m.byId.get(feature) as Feature;
    expect(f.stage).toBe('done');
    expect(m.groups.find((g) => g.key === f.groupKey)!.round).not.toBe('features');
  });

  it('shows one request under every feature it changes, and asks for it once', () => {
    const [request] = [...m.changes.values()][0];
    expect(request.features.length).toBe(2);
    expect([...m.changes.keys()].sort()).toEqual([...request.features].sort());
    expect(m.decisions.filter((d) => d.id === request.id).length).toBe(1);
    expect((m.byId.get(request.id) as Rec).affects).toEqual(request.features);
  });

  it('loads the one project with its groups in work order', () => {
    expect([m.project?.scope, m.project?.name]).toEqual(['SHOP', 'Online shop']);
    expect(m.groups.map((g) => g.name)).toEqual(['login', 'checkout', 'refunds', 'order-history', 'notifications', 'admin']);
    expect(m.groups.filter((g) => g.current).map((g) => g.key)).toEqual(['SHOP:refunds']);
  });

  it('says which waits are met, and who needs a feature', () => {
    const target = m.features.find((x) => x.waits.length > 0)!;
    const w = target.waits[0];
    expect(w.cross).toBe(false);
    expect((m.byId.get(w.id) as Feature).neededBy).toContain(target.id);
  });

  it('summarises one group', () => {
    const refunds = summarize(m, 'refunds');
    expect(refunds.groups.map((g) => g.key)).toEqual(['SHOP:refunds']);
    expect(refunds.features.every((x) => x.group === 'refunds')).toBe(true);
    expect(refunds.current).toBe(true);
  });

  it('puts the first stops of the rail in the inbox: agree a purpose, split an agreed idea', () => {
    const purpose = m.decisions.find((d) => d.kind === 'purpose')!;
    expect([purpose.id, purpose.action]).toEqual(['SHOP:IDEA-loyalty', 'purpose-agree']);
    const shape = m.decisions.find((d) => d.kind === 'shape')!;
    expect([shape.id, shape.action, shape.ask]).toEqual(['SHOP:IDEA-offline', null, 'accept the split of SHOP:IDEA-offline']);
    expect(m.decisions.some((d) => d.id === 'SHOP:IDEA-refunds')).toBe(false); // agreed and shaped
    expect((m.byId.get('SHOP:IDEA-refunds') as { affects: string[] }).affects.length).toBeGreaterThan(0);
  });

  it('leads with the earliest stops of the rail', () => {
    expect(m.decisions.slice(0, 2).map((d) => d.kind)).toEqual(['purpose', 'shape']);
  });

  it('asks to mark a decision taken in where a feature has not yet', () => {
    const apply = m.decisions.filter((d) => d.kind === 'apply');
    expect(apply.length).toBeGreaterThan(0);
    for (const d of apply) {
      expect(d.action).toBe('dec-apply');
      expect(d.frees).toBe((m.byId.get(d.id) as { pendingIn: string[] }).pendingIn.length);
    }
  });

  it('orders decisions: blocking first, then what can be done now, then by impact', () => {
    const d = m.decisions;
    for (let i = 1; i < d.length; i++) {
      const a = d[i - 1];
      const b = d[i];
      if (a.blocking !== b.blocking) expect(a.blocking).toBe(true);
    }
  });
});

describe('agents in the demo project', async () => {
  const m = buildModel(await loadAll('./data/', serveDemo()));

  it('lists the agents that report themselves, working or quiet by the clock', () => {
    expect(m.agents.map((a) => [a.who, a.scope])).toEqual([['claude-code', 'SHOP'], ['codex', 'SHOP'], ['gemini-cli', 'SHOP']]);
    const at = Date.parse('2026-12-06T11:40:00Z');
    expect(m.agents.map((a) => agentActive(a.last, at))).toEqual([true, true, false]);
  });

  it('gives each agent a short mark and a stable colour', () => {
    expect([agentMark('claude-code'), agentMark('codex'), agentMark('you')]).toEqual(['CC', 'CO', 'YOU']);
    expect(agentHue('codex')).toBe(agentHue('codex'));
    expect(agentHue('codex')).toBeLessThan(4);
  });
});

describe('reading helpers', () => {
  it('drops the project prefix inside its own project only', () => {
    expect(splitId('API:FEAT-001', 'API')).toEqual({ prefix: null, rest: 'FEAT-001' });
    expect(splitId('API:FEAT-001', 'WEB')).toEqual({ prefix: 'API', rest: 'FEAT-001' });
    expect(splitId('API:FEAT-001', '*')).toEqual({ prefix: 'API', rest: 'FEAT-001' });
    expect(splitId('API:diagram/refund-flow', 'API')).toEqual({ prefix: null, rest: 'refund-flow' });
  });

  it('says an age in words', () => {
    const today = new Date('2026-12-06T12:00:00');
    expect(age('2026-12-06', today)).toBe('today');
    expect(age('2026-12-05', today)).toBe('yesterday');
    expect(age('2026-12-01', today)).toBe('5 days ago');
    expect(age(null, today)).toBe('');
  });

  it('strips a layer tag from a task title', () => {
    expect(taskTitle('[backend] Record it')).toBe('Record it');
    expect(taskTitle('Record it')).toBe('Record it');
  });
});
