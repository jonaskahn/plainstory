<script lang="ts">
  // One feature on one page: where it stands, its criteria and tasks with their tracker items,
  // its diagrams, its change requests, and the questions and decisions that touch it.
  import History from '../components/History.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import LiveMark from '../components/LiveMark.svelte';
  import MindMap from '../components/MindMap.svelte';
  import Mk from '../components/Mk.svelte';
  import NextStep from '../components/NextStep.svelte';
  import State from '../components/State.svelte';
  import { app } from '../lib/data/store.svelte';
  import { docUrl } from '../lib/markdown/links';
  import { featureMap } from '../lib/mindmap';
  import { age, CR_STAGE_WORD, historyOf, MOOD_WORD, STAGE_INDEX, STAGES, type Criterion, type Feature, type Task } from '../lib/model';
  import { preview } from '../lib/preview.svelte';
  import { href } from '../lib/router';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';

  let { id }: { id: string } = $props();
  const view = $derived(app.prefs.featureView);
  const m = $derived(app.model);
  const f = $derived(m.byId.get(id) as Feature | undefined);
  const project = $derived(m.project);
  const at = $derived(f ? STAGE_INDEX[f.stage] : 0);
  const tasks = $derived(f ? f.tasks.map((t) => m.byId.get(t) as Task) : []);
  const done = $derived(tasks.filter((t) => t.mood === 'done').length);
  const records = $derived(f ? m.records.filter((r) => r.affects.includes(f.id) || f.openQuestions.includes(r.id)) : []);
  const pendingDecs = $derived(f ? m.records.filter((r) => r.kind === 'dec' && r.pendingIn.includes(f.id)) : []);
  const changes = $derived(f ? historyOf(m, f.id) : []);
  const requests = $derived(f ? (m.changes.get(f.id) ?? []) : []);
  const pictures = $derived(preview.docs === 'on');
  const fallback = $derived(
    f?.stage === 'delivery' || f?.stage === 'ready'
      ? 'Handed over. The tracker status is pulled on request (ps-ship).'
      : f?.stage === 'done'
        ? 'Done on the tracker. A change now goes into a change request, once you say yes.'
        : 'The agent works on this. Nothing to do.',
  );

  $effect(() => {
    if (f) app.visit(`features/${encodeURIComponent(f.id)}`, `${f.id.split(':').pop()} ${f.title}`);
  });
</script>

{#if !f}
  <div class="empty"><h3>No feature {id}</h3><p>It may be retired, or belong to another project.</p><a class="btn" href={href('features')}>All features</a></div>
{:else}
  <div class="ctx">
    <nav class="crumbs" aria-label="You are here">
      <button type="button" onclick={() => { app.group = null; location.hash = href('features'); }}>{project?.name ?? f.scope}</button><span aria-hidden="true">›</span>
      <button type="button" class="here link" onclick={() => { app.group = f.group; location.hash = href('features'); }}>{f.group}</button><span aria-hidden="true">›</span>
      <Ident id={f.id} plain />
    </nav>
  </div>
  <div class="page-h">
    <div>
      <div class="row-flex wrap"><span class="idt">{f.id}</span>{#if f.row.milestone}<span class="pill">Milestone {f.row.milestone}</span>{/if}{#each f.row.tags as t (t)}<span class="pill">{t}</span>{/each}{#if f.row.tracker}<span class="pill"><span class="mono">{f.row.tracker}</span>{#if f.row.trackerStatus}&nbsp;· {f.row.trackerStatus}{/if}</span>{/if}</div>
      <h1>{f.title}</h1>
    </div>
    <div class="row-flex wrap"><LiveMark id={f.id} /><State mood={f.mood} /><button class="btn sm" type="button" onclick={() => preview.openKey(f.id)}><Icon name="file" />Read the feature</button></div>
  </div>
  <div class="stations" role="list" aria-label="Stages">
    {#each STAGES as [key, name], i (key)}
      {@const past = i < at || f.stage === 'done'}
      <div class="sta" class:past class:here={i === at && f.stage !== 'done'} role="listitem"><b>{past ? '✓ ' : ''}{name}</b>{i === at && f.stage !== 'done' ? `Now${f.updated ? ' · ' + age(f.updated, app.today) : ''}` : past ? 'Passed' : ''}</div>
    {/each}
  </div>
  {#if f.row.blockers.length || f.staleTasks || f.row.trackerUpdate}
    <div class="banner warn mb-sm"><Icon name="warn" /><div>
      {#each f.row.blockers as b (b)}<p>{b}</p>{/each}
      {#if f.staleTasks}<p>The feature changed after its tasks were written: the tasks wait for an update (ps-craft).</p>{/if}
      {#if f.row.trackerUpdate}<p>The feature changed after it was published: its tracker item needs an update (ps-ship).</p>{/if}
    </div></div>
  {/if}
  <div class="row-flex mb-sm">
    <div class="seg" role="group" aria-label="Show this feature as">
      <button type="button" aria-pressed={view === 'map'} onclick={() => app.setPref('featureView', 'map')}><Icon name="tree" size="sm" />Map</button>
      <button type="button" aria-pressed={view === 'details'} onclick={() => app.setPref('featureView', 'details')}><Icon name="list" size="sm" />Details</button>
    </div>
    <span class="sub">{view === 'map' ? 'Everything linked to this feature, around it. Press an item for its details.' : 'Criteria, tasks and history in full.'}</span>
  </div>
  {#if view === 'map'}
  <MindMap tree={featureMap(app.model, app.graph, f)} />
  {:else}
  <div class="fgrid">
    <div class="pile">
      <div class="card pad-md">
        <div class="row-flex mb-sm"><b class="kind"><Icon name="check" />Acceptance criteria</b><span class="spacer"></span>{#if f.gaps}<span class="pill bad"><Mk kind="gap" />{f.gaps} without a task</span>{:else if f.criteria.length && tasks.length}<span class="pill ok"><Mk kind="done" />Every criterion has a task</span>{/if}</div>
        {#each f.criteria as cid (cid)}
          {@const c = m.byId.get(cid) as Criterion}
          <div class="acrow">
            <div><Ident id={cid} /> <b>{c.title}</b></div>
            <div class="tl">
              {#if c.gap}
                <span class="pill bad"><Mk kind="gap" />No task covers this</span>
                <button class="btn sm" type="button" onclick={() => app.ask(`ps-craft: cover ${cid} of ${f.id} with a task`)}><Icon name="copy" size="sm" />Copy request for the agent</button>
              {:else}
                {#each c.tasks as tid (tid)}
                  {@const t = m.byId.get(tid) as Task}
                  <span class="tchip"><Mk kind={t.mood} /><Ident id={tid} /> {t.title}</span>
                {:else}
                  <span class="sub">No tasks yet</span>
                {/each}
              {/if}
            </div>
          </div>
        {:else}
          <p class="sub">No criteria yet: this feature is at {STAGES[at][1]}.</p>
        {/each}
      </div>
      <div class="card pad-md">
        <div class="row-flex mb-sm"><b class="kind"><Icon name="tasks" />Tasks</b><span class="spacer"></span>{#if tasks.length}<span class="sub">Done {done}/{tasks.length}</span>{/if}</div>
        {#if tasks.length}
          <div class="md-table">
            <table>
              <thead><tr><th>Task</th><th>Status</th><th>Tracker</th></tr></thead>
              <tbody>
                {#each tasks as t (t.id)}
                  <tr>
                    <td><button class="link" type="button" onclick={() => (app.peek = t.id)}><Ident id={t.id} plain /></button> {t.title}{#if t.change} <span class="sub">· <Ident id={t.change} plain /></span>{/if}{#if t.why}<div class="sub"><Icon name="block" size="sm" /> {t.why}</div>{/if}</td>
                    <td><span class="pill"><Mk kind={t.mood} />{MOOD_WORD[t.mood]}</span></td>
                    <td>{#if t.trackerKey}<span class="mono">{t.trackerKey}</span>{#if t.trackerStatus}<div class="sub">{t.trackerStatus}</div>{/if}{:else}<span class="sub">Not published</span>{/if}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
          {#if project?.synced}<p class="sub mt4">Tracker status as pulled on {project.synced}.</p>{:else if f.row.tracker}<p class="sub mt4">The tracker status was never pulled: ask ps-ship to pull it.</p>{/if}
        {:else}
          <p class="sub">No tasks yet. ps-craft writes them once the feature is accepted.</p>
        {/if}
      </div>
      {#if f.diagrams.length}
        <section class="card pad-md" aria-label="Diagrams">
          <b class="kind"><Icon name="graph" />Diagrams</b>
          <div class="dgm-grid mt4">
            {#each f.diagrams as d (d.key)}
              <button class="dgm" type="button" onclick={() => preview.openKey(d.key)}>
                {#if pictures && d.path?.endsWith('.svg')}<img src={docUrl(d.scope, d.path)} alt={d.title} loading="lazy" />{/if}
                <span>{d.title}</span>
              </button>
            {/each}
          </div>
          {#if !pictures}<p class="sub mt4">Pictures show when the console runs with <code>view.py serve</code>.</p>{/if}
        </section>
      {/if}
      {#if requests.length}
        <section class="card pad-md" aria-label="Change requests">
          <b class="kind"><Icon name="edit" />Change requests</b>
          <p class="sub">A request carries one change, to this feature and to others that need it. The text here follows: at once when you say yes, or when the change is delivered if this feature is already done.</p>
          {#each requests as request (request.id)}
            <div class="lnk">
              <div><Ident id={request.id} /> <span class="pill">{CR_STAGE_WORD[request.stage]}</span>{#if request.taskCount}<span class="sub"> · Done {request.doneTasks}/{request.taskCount}</span>{/if}</div>
              <span>{request.title}</span>
              {#if (request.features?.length ?? 0) > 1}<span class="sub">Also changes {#each request.features.filter((x) => x !== f.id) as other (other)}<Ident id={other} /> {/each}</span>{/if}
              {#if request.next}<span class="sub">Next: {request.next}</span>{/if}
              {#each request.blockers as b (b)}<span class="sub"><Icon name="warn" size="sm" /> {b}</span>{/each}
            </div>
          {/each}
        </section>
      {/if}
      <div class="card pad-md">
        <History rows={changes} kinds filter title="History of this feature" limit={10} />
        {#if f.row.acceptedBy || f.row.tasksConfirmedBy}
          <p class="sub mt4">{#if f.row.acceptedBy}Feature accepted by {f.row.acceptedBy}.{/if} {#if f.row.tasksConfirmedBy}Tasks confirmed by {f.row.tasksConfirmedBy}.{/if}</p>
        {/if}
      </div>
    </div>
    <div class="aside">
      <NextStep id={f.id} {fallback} />
      <div class="card">
        <h3><Icon name="records" />Questions and decisions</h3>
        {#each records as r (r.id)}
          <div class="lnk"><div><Ident id={r.id} /> <span class="sub">{kindWords(r.kind)} · {label(r.status)}</span>{#if r.blocking && r.open}<span class="pill bad">Blocking</span>{/if}</div><span class="sub">{r.title}</span></div>
        {:else}
          <p class="sub">None.</p>
        {/each}
        {#each pendingDecs as r (r.id)}<p class="sub mt4"><Ident id={r.id} /> is not taken in here yet.</p>{/each}
      </div>
      {#if f.waits.length || f.neededBy.length}
        <div class="card">
          <h3><Icon name="clock" />Depends on</h3>
          {#each f.waits as w (w.id)}
            <div class="lnk"><div><Ident id={w.id} /> {#if w.met}<span class="wait met">✓ Done</span>{:else}<span class="wait"><Mk kind="wait" />Not done yet</span>{/if}</div><span class="sub">{(m.byId.get(w.id) as Feature | undefined)?.title ?? ''}</span></div>
          {/each}
          {#each f.neededBy as n (n)}
            <div class="lnk"><div><Ident id={n} /> <span class="sub">waits for this one</span></div><span class="sub">{(m.byId.get(n) as Feature | undefined)?.title ?? ''}</span></div>
          {/each}
        </div>
      {/if}
      {#if f.requirements.length}
        <div class="card"><h3><Icon name="flag" />Serves</h3>{#each f.requirements as r (r)}<div class="lnk"><div><Ident id={r} /></div><span class="sub">{app.graph.node(r)?.title ?? ''}</span></div>{/each}</div>
      {/if}
    </div>
  </div>
  {/if}
{/if}
