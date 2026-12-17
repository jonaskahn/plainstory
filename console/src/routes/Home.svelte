<script lang="ts">
  // What needs the business analyst now, and where the work stands, the tracker included.
  import Agent from '../components/Agent.svelte';
  import Ctx from '../components/Ctx.svelte';
  import DecisionCard from '../components/DecisionCard.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import MindMap from '../components/MindMap.svelte';
  import Mk from '../components/Mk.svelte';
  import StaleBanner from '../components/StaleBanner.svelte';
  import { app } from '../lib/data/store.svelte';
  import { projectMap } from '../lib/mindmap';
  import { agentActive, STAGES, type Task } from '../lib/model';
  import { move } from '../lib/motion';
  import { natural } from '../lib/order';
  import { href } from '../lib/router';

  const STAGE_ICON: Record<string, string> = { shape: 'shapes', spec: 'file', review: 'eye', tasks: 'tasks', ready: 'arrow', delivery: 'play', done: 'check' };
  const m = $derived(app.model);
  const decisions = $derived(m.decisions);
  const feats = $derived(m.features);
  const project = $derived(m.project);
  const tasks = $derived(feats.flatMap((f) => f.tasks.map((t) => m.byId.get(t) as Task)));
  // How many features stand at each stage, and how many of them wait on a person or are blocked.
  const stages = $derived(
    STAGES.map(([key, name]) => {
      const here = feats.filter((f) => f.stage === key);
      return { key, name, n: here.length, blocked: here.filter((f) => f.mood === 'block').length, need: here.filter((f) => f.mood === 'wait').length };
    }),
  );
  const count = (kind: string) => decisions.filter((d) => d.kind === kind).length;
  const attention = $derived({
    review: count('accept') + count('split') + count('confirm'),
    questions: count('answer'),
    changes: count('change') + count('changeTasks'),
    stale: feats.filter((f) => f.staleTasks).length,
    tracker: feats.filter((f) => f.row.trackerUpdate).length,
    blocked: feats.filter((f) => f.mood === 'block').length,
    gaps: feats.reduce((n, f) => n + f.gaps, 0),
  });
  /** Tasks by their status on the tracker at the last pull, most common first. */
  const byTracker = $derived.by(() => {
    const out = new Map<string, number>();
    for (const t of tasks) if (t.trackerKey) out.set(t.trackerStatus ?? 'Not pulled yet', (out.get(t.trackerStatus ?? 'Not pulled yet') ?? 0) + 1);
    return [...out.entries()].sort((a, b) => b[1] - a[1] || natural(a[0], b[0]));
  });
  const published = $derived(tasks.filter((t) => t.trackerKey).length);
  const doneTasks = $derived(tasks.filter((t) => t.mood === 'done').length);
  const activity = $derived(m.activity.slice(0, 8));
  // Agents report themselves; working or quiet follows the clock, so it ticks every minute.
  let clock = $state(Date.now());
  $effect(() => {
    const timer = setInterval(() => (clock = Date.now()), 60_000);
    return () => clearInterval(timer);
  });
  const agents = $derived(m.agents.filter((a) => agentActive(a.last, clock)));
  const title = $derived(project?.name ?? 'Home');

  function preset(filters: Record<string, string>, toggles: Record<string, boolean>) {
    const s = app.list('features');
    Object.assign(s, { q: '', filters, toggles, page: 1 });
    location.hash = href('features');
  }

  function decide(kinds: string) {
    const s = app.list('decisions');
    Object.assign(s, { q: '', filters: kinds ? { kind: kinds } : {}, toggles: {}, page: 1 });
    location.hash = href('decisions');
  }

  function when(at: string): string {
    const d = new Date(at);
    if (Number.isNaN(d.getTime())) return '';
    return d.toDateString() === app.today.toDateString() ? d.toTimeString().slice(0, 5) : at.slice(5, 10);
  }

  const moodOf = (verb: string, outcome: string, mark: string) => (outcome === 'error' ? 'block' : outcome === 'pending' ? 'wait' : mark === 'working' ? 'prog' : /asked|opened/.test(verb) ? 'wait' : /status|started/.test(verb) ? 'prog' : 'done');
</script>

<Ctx page="Home" withGroup={false} />
<div class="page-h">
  <div>
    <h1><Icon name="home" />{title}</h1>
    <p class="lede2"><b>{feats.length}</b> feature{feats.length === 1 ? '' : 's'} · <b>{decisions.length}</b> waiting on you · tasks done <b>{doneTasks}/{tasks.length}</b></p>
  </div>
</div>
<StaleBanner />

<section class="card rail-card" aria-labelledby="rail-t">
  <div class="rail-h">
    <h2 id="rail-t"><Icon name="trace" />Where the features stand</h2>
    <span class="sub">{feats.length} feature{feats.length === 1 ? '' : 's'} by stage</span>
    <span class="spacer"></span>
    <a class="more" href={href('features')}>Open features ›</a>
  </div>
  <ol class="rail">
    {#each stages as s (s.key)}
      <li>
        <button class="stn" class:has={s.n > 0} class:none={s.n === 0} class:fin={s.key === 'done' && s.n > 0} class:need={s.key !== 'done' && s.need > 0} type="button" aria-label={`${s.name}: ${s.n} feature${s.n === 1 ? '' : 's'}${s.blocked ? `, ${s.blocked} blocked` : ''}${s.need ? `, ${s.need} need you` : ''}. Show them.`} onclick={() => preset({ stage: s.key }, {})}>
          <span class="stn-top"><span class="stn-node" aria-hidden="true"></span><i class="stn-line" aria-hidden="true"></i></span>
          <span class="stn-count num">{s.n}</span>
          <span class="stn-name"><Icon name={STAGE_ICON[s.key]} size="sm" />{s.name}</span>
          {#if s.blocked}<span class="stn-note bad">{s.blocked} blocked</span>{:else if s.key !== 'done' && s.need}<span class="stn-note need">{s.need} need{s.need === 1 ? 's' : ''} you</span>{:else}<span class="stn-note">&nbsp;</span>{/if}
        </button>
      </li>
    {/each}
  </ol>
</section>

{#if feats.length}
  <div class="home-map">
    <MindMap tree={projectMap(m)} label="Map of the project: its groups and their features" />
  </div>
{/if}

<div class="home-grid">
  <div>
    <div class="sec-h"><h2><Icon name={decisions.length ? 'flag' : 'check'} />{decisions.length ? 'Needs you now' : 'Nothing waits on you'}</h2>{#if decisions.length}<a class="more" href={href('decisions')}>All {decisions.length} ›</a>{/if}</div>
    {#if decisions.length}
      <div class="pile">
        {#each decisions.slice(0, 4) as d (d.kind + d.id)}<div animate:move><DecisionCard {d} /></div>{/each}
      </div>
    {:else}
      <div class="card"><p>Every question is answered, and every feature and task list that needs your yes has it.</p></div>
    {/if}

    <div class="sec-h"><h2><Icon name="history" />Recent activity</h2><span class="sub">newest first</span></div>
    <div class="card pad-md">
      <div class="rows">
        {#each activity as a, i (i)}
          <div class="ev">
            <time datetime={a.at}>{when(a.at)}</time><Mk kind={moodOf(a.verb, a.outcome, a.mark)} />
            <span><Agent who={a.who} /> {a.verb} {#if a.item}<Ident id={a.item} />{/if}{#if a.doing} <span class="sub">· {a.doing}</span>{/if}{#if a.outcome === 'error'} <span class="t-bad">· failed</span>{:else if a.outcome === 'pending'} <span class="t-warn">· not finished</span>{/if}</span>
          </div>
        {:else}
          <p class="sub">Nothing recorded yet. What the agents and your console actions change shows here.</p>
        {/each}
      </div>
    </div>
  </div>

  <div>
    <div class="sec-h"><h2><Icon name="warn" />Needs a look</h2><span class="sub">tap one to see them</span></div>
    <div class="ledger">
      <button type="button" onclick={() => decide('answer')}><Icon name="help" /><span>Open questions</span><span class="n" class:hot={attention.questions > 0}>{attention.questions}</span></button>
      <button type="button" onclick={() => decide('')}><Icon name="eye" /><span>Features and tasks waiting for your yes</span><span class="n" class:hot={attention.review > 0}>{attention.review}</span></button>
      <button type="button" onclick={() => decide('change')}><Icon name="edit" /><span>Change requests waiting for your yes</span><span class="n" class:hot={attention.changes > 0}>{attention.changes}</span></button>
      <button type="button" onclick={() => preset({}, { stale: true })}><Icon name="tasks" /><span>Tasks out of date after a feature edit</span><span class="n" class:warn={attention.stale > 0}>{attention.stale}</span></button>
      <button type="button" onclick={() => preset({}, { tracker: true })}><Icon name="refresh" /><span>Features that need a tracker update</span><span class="n" class:warn={attention.tracker > 0}>{attention.tracker}</span></button>
      <button type="button" onclick={() => preset({ mood: 'block' }, {})}><Icon name="block" /><span>Blocked features</span><span class="n" class:bad={attention.blocked > 0}>{attention.blocked}</span></button>
      <button type="button" onclick={() => preset({}, { gaps: true })}><Icon name="gap" /><span>Criteria without a task</span><span class="n" class:bad={attention.gaps > 0}>{attention.gaps}</span></button>
    </div>

    <div class="sec-h"><h2><Icon name="link" />Tracker</h2><span class="sub">pulled on request by ps-ship</span></div>
    <div class="card pad-md">
      {#if project}
        <p class="row-flex wrap"><b>{project.tracker ?? 'No tracker set'}</b><span class="sub">{project.synced ? `status pulled on ${project.synced}` : 'status never pulled'}</span></p>
      {/if}
      <p class="sub mt4">{published} of {tasks.length} task{tasks.length === 1 ? '' : 's'} on the tracker.</p>
      {#if byTracker.length}
        <div class="layers mt4">
          {#each byTracker as [word, n] (word)}<span class="lk">{word}</span><span class="num">{n}</span>{/each}
        </div>
      {/if}
    </div>

    {#if agents.length}
      <div class="sec-h"><h2><Icon name="bot" />Working now</h2></div>
      <div class="card pad-md">
        {#each agents as a (a.scope + a.who)}
          <p class="row-flex wrap"><Agent who={a.who} />{#if a.item}<Ident id={a.item} />{/if}<span class="sub">{a.doing ?? 'Working'}</span></p>
        {/each}
      </div>
    {/if}
  </div>
</div>
