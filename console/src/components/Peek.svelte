<script lang="ts">
  // The details drawer: any item, its links, and what the person can do to it.
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { historyOf, MOOD_WORD, STAGE_NAME, type Criterion, type Feature, type Rec, type Task } from '../lib/model';
  import { preview } from '../lib/preview.svelte';
  import { forKey } from '../lib/preview-target';
  import { href } from '../lib/router';
  import { arrive } from '../lib/motion';
  import { sheet } from '../lib/sheet.svelte';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';
  import History from './History.svelte';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';
  import State from './State.svelte';

  const id = $derived(app.peek);
  const m = $derived(app.model);
  const kind = $derived(id ? m.kindOf.get(id) : undefined);
  const item = $derived(id ? m.byId.get(id) : undefined);
  const feat = $derived(kind === 'feat' ? (item as Feature) : null);
  const ac = $derived(kind === 'ac' ? (item as Criterion) : null);
  const task = $derived(kind === 'task' ? (item as Task) : null);
  const rec = $derived(kind === 'rec' ? (item as Rec) : null);
  const kindWord = $derived(feat ? 'Feature' : ac ? 'Acceptance criterion' : task ? 'Task' : rec ? kindWords(rec.kind) : '');
  const kindIcon = $derived(feat ? 'features' : ac ? 'check' : task ? 'tasks' : rec ? (rec.kind === 'q' ? 'help' : rec.kind === 'dec' ? 'link' : rec.kind === 'idea' ? 'flag' : 'records') : 'file');
  const changes = $derived(id ? historyOf(m, id) : []);
  /** What Read opens: the item's own file. */
  const target = $derived(!id || app.loaded.status !== 'ready' ? null : forKey(app.loaded, id));
  const readable = $derived(!!target);
  let panel: HTMLElement | undefined = $state();

  $effect(() => {
    if (id) panel?.querySelector<HTMLElement>('[data-close]')?.focus();
  });

  function read() {
    if (!target) return;
    preview.open(target);
    app.peek = null;
  }
</script>

<button class="scrim" class:on={!!id && !!item} type="button" aria-label="Close the details" tabindex="-1" onclick={() => (app.peek = null)}></button>
<aside class="peek" class:on={!!id && !!item} aria-label="Details" bind:this={panel}>
  {#if id && item}
    <div class="peek-h">
      <span class="sub strong kind"><Icon name={kindIcon} size="sm" />{kindWord}</span><span class="spacer"></span>
      {#if feat}<a class="btn sm" href={href('features', feat.id)} onclick={() => (app.peek = null)}><Icon name="arrow" size="sm" />Open page</a>{/if}
      {#if readable}<button class="btn sm plain" type="button" onclick={read}><Icon name="file" />Read</button>{/if}
      <button class="btn icon plain" type="button" data-close aria-label="Close" onclick={() => (app.peek = null)}><Icon name="close" /></button>
    </div>
    {#key id}
    <div class="peek-b" in:arrive={{ y: 6, duration: 180 }}>
      <div><Ident id={id} plain /><h2>{item.title}</h2></div>
      {#if feat}
        <div><State mood={feat.mood} /></div>
        <div>
          <div class="kv"><span>Group</span><span class="cap-first">{feat.group}</span></div>
          <div class="kv"><span>Stage</span><span>{STAGE_NAME[feat.stage]}</span></div>
          <div class="kv"><span>Criteria</span><span>{feat.criteria.length}</span></div>
          <div class="kv"><span>Tasks</span><span>{feat.tasks.filter((t) => (m.byId.get(t) as Task).mood === 'done').length}/{feat.tasks.length} done</span></div>
          <div class="kv"><span>Waits for</span><span class="vals">{#each feat.waits as w (w.id)}<span><Ident id={w.id} /> <span class="sub">{w.met ? 'done ✓' : 'done first'}</span></span>{:else}—{/each}</span></div>
          <div class="kv"><span>Questions</span><span class="vals">{#each feat.openQuestions as q (q)}<Ident id={q} />{:else}—{/each}</span></div>
          {#if feat.row.tracker}<div class="kv"><span>Tracker</span><span><span class="mono">{feat.row.tracker}</span>{#if feat.row.trackerStatus} · {feat.row.trackerStatus}{/if}</span></div>{/if}
        </div>
      {:else if ac}
        <div>
          <div class="kv"><span>Feature</span><span><Ident id={ac.feature} /></span></div>
          <div class="kv"><span>Tasks</span><span class="vals">{#each ac.tasks as t (t)}<Ident id={t} />{:else}{#if ac.gap}<span class="pill bad"><Mk kind="gap" />No task covers it</span>{:else}No tasks yet{/if}{/each}</span></div>
        </div>
      {:else if task}
        <div><span class="pill"><Mk kind={task.mood} />{MOOD_WORD[task.mood]}</span></div>
        <div>
          <div class="kv"><span>Feature</span><span><Ident id={task.feature} /></span></div>
          <div class="kv"><span>Criteria</span><span class="vals">{#each task.criteria as c (c)}<Ident id={c} />{:else}<span class="t-warn">Not tied to a criterion</span>{/each}</span></div>
          <div class="kv"><span>Tracker</span><span>{#if task.trackerKey}<span class="mono">{task.trackerKey}</span>{#if task.trackerStatus} · {task.trackerStatus}{/if}{:else}Not published yet{/if}</span></div>
          {#if task.why}<div class="kv"><span>Blocked by</span><span>{task.why}</span></div>{/if}
          {#if task.statusBy}<div class="kv"><span>Status by</span><span>{task.statusBy}</span></div>{/if}
        </div>
      {:else if rec}
        <div>
          <div class="kv"><span>Status</span><span>{label(rec.status)}{rec.blocking && rec.open ? ' · blocking' : ''}</span></div>
          {#if rec.stage}<div class="kv"><span>Stage</span><span>{rec.stage === 'dev' ? 'For the developers' : 'A business question'}</span></div>{/if}
          <div class="kv"><span>{rec.kind === 'dec' ? 'Reaches' : rec.kind === 'idea' ? 'Features' : 'Affects'}</span><span class="vals">{#each rec.affects as a (a)}<Ident id={a} />{:else}—{/each}</span></div>
          {#if rec.pendingIn.length}<div class="kv"><span>Not taken in</span><span class="vals">{#each rec.pendingIn as a (a)}<Ident id={a} />{/each}</span></div>{/if}
          {#if rec.kind === 'idea'}<div class="kv"><span>Slices</span><span>{rec.slices ?? 0} proposed</span></div>{/if}
          {#if rec.path}<div class="kv"><span>File</span><span class="mono">{rec.path}</span></div>{/if}
        </div>
      {/if}
      <History rows={changes} kinds={kind === 'feat'} filter={kind === 'feat'} limit={6} />
      {#if act.edit}
        <div class="row-flex wrap">
          {#if rec && rec.kind === 'q' && rec.open}<button class="btn primary" type="button" onclick={() => sheet.open(rec.id, 'q-answer')}><Icon name="edit" size="sm" />Answer</button>{/if}
          {#if rec && rec.kind === 'dec' && rec.pendingIn.length}<button class="btn" type="button" onclick={() => sheet.open(rec.id, 'dec-apply')}><Icon name="check" size="sm" />Mark as taken in</button>{/if}
          {#if rec && rec.kind === 'idea' && rec.ready && rec.agreement !== 'fresh'}<button class="btn primary" type="button" onclick={() => sheet.open(rec.id, 'purpose-agree')}><Icon name="check" size="sm" />Read and agree</button>{/if}
        </div>
      {/if}
    </div>
    {/key}
  {/if}
</aside>
