<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { CR_STAGE_WORD, STAGE_NAME, type Feature, type Task } from '../lib/model';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import LiveMark from './LiveMark.svelte';
  import Mk from './Mk.svelte';
  import State from './State.svelte';
  import TaskBar from './TaskBar.svelte';
  import Track from './Track.svelte';

  let { feature: f }: { feature: Feature } = $props();
  const tasks = $derived(f.tasks.map((id) => app.model.byId.get(id) as Task));
  const done = $derived(tasks.filter((t) => t.mood === 'done').length);
  const crossWaits = $derived(f.waits.filter((w) => w.cross && !w.met));
  const requests = $derived(app.model.changes.get(f.id) ?? []);
</script>

<a class="c click" class:blocked={f.mood === 'block'} class:need={f.mood === 'wait'} href={href('features', f.id)}>
  <span class="c-top"><Ident id={f.id} plain /><LiveMark id={f.id} /><span class="spacer"></span><State mood={f.mood} /></span>
  <h3>{f.title}</h3>
  <span class="tlabel"><span><Icon name="folder" size="sm" />{f.group}{#if f.row.milestone} · {f.row.milestone}{/if}</span><b>{STAGE_NAME[f.stage]}</b></span>
  <Track stage={f.stage} />
  {#if f.row.tracker}
    <span class="meta"><span><Icon name="link" size="sm" /><span class="mono">{f.row.tracker}</span>{#if f.row.trackerStatus} · {f.row.trackerStatus}{/if}</span></span>
  {/if}
  {#if tasks.length}
    <span class="meta"><span><Icon name="check" size="sm" />{f.criteria.length} criteria</span><span><Icon name="tasks" size="sm" />Done {done}/{tasks.length}</span></span>
    <TaskBar {tasks} />
  {:else if f.criteria.length}
    <span class="meta"><span><Icon name="check" size="sm" />{f.criteria.length} criteria</span><span><Icon name="tasks" size="sm" />no tasks yet</span></span>
  {/if}
  {#if requests.length}
    <span class="kind">Change requests · {requests.length}</span>
    {#each requests as request (request.id)}
      <span class="row-flex wrap"><span class="idt">{request.id.split(':').pop()}</span><span>{request.title}</span><span class="pill">{CR_STAGE_WORD[request.stage]}</span></span>
    {/each}
  {/if}
  {#if crossWaits.length || f.gaps || f.openQuestions.length || f.staleTasks || f.row.trackerUpdate}
    <span class="row-flex wrap">
      {#each crossWaits as w (w.id)}<span class="pill warn"><Mk kind="wait" />Waits for <Ident id={w.id} /></span>{/each}
      {#if f.gaps}<span class="pill bad"><Mk kind="gap" />{f.gaps} criteri{f.gaps > 1 ? 'a' : 'on'} without a task</span>{/if}
      {#if f.staleTasks}<span class="pill warn">Tasks out of date</span>{/if}
      {#if f.row.trackerUpdate}<span class="pill warn">Tracker needs an update</span>{/if}
      {#if f.openQuestions.length}<span class="pill warn">{f.openQuestions.length} open question{f.openQuestions.length > 1 ? 's' : ''}</span>{/if}
    </span>
  {/if}
</a>
