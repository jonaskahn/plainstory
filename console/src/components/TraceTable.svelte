<script lang="ts">
  // Requirement → feature → task → tracker item, one row per feature, with the missing links.
  import { app } from '../lib/data/store.svelte';
  import { MOOD_WORD, STAGE_NAME, type Feature, type Task } from '../lib/model';
  import { href } from '../lib/router';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';

  let { features }: { features: Feature[] } = $props();
  const m = $derived(app.model);
  let q = $state('');
  let onlyGaps = $state(false);

  /** What is missing on one feature's line: a requirement, a task per criterion, a tracker item. */
  function missing(f: Feature): string[] {
    const out: string[] = [];
    if (!f.requirements.length) out.push('serves no requirement');
    if (f.gaps) out.push(`${f.gaps} criteri${f.gaps > 1 ? 'a' : 'on'} without a task`);
    if (f.row.tracker && f.tasks.some((t) => !(m.byId.get(t) as Task).trackerKey)) out.push('tasks not on the tracker');
    return out;
  }
  const lines = $derived(
    features
      .map((f) => ({ f, tasks: f.tasks.map((t) => m.byId.get(t) as Task), gaps: missing(f) }))
      .filter((l) => (!onlyGaps || l.gaps.length) && (!q || `${l.f.id} ${l.f.title} ${l.f.requirements.join(' ')} ${l.tasks.map((t) => `${t.id} ${t.trackerKey ?? ''}`).join(' ')}`.toLowerCase().includes(q.toLowerCase()))),
  );
  const gapCount = $derived(features.filter((f) => missing(f).length).length);
</script>

<div class="row-flex wrap mb-sm">
  <input type="search" aria-label="Filter the trace" placeholder="Filter by identifier, title or tracker key" bind:value={q} />
  <label class="row-flex"><input type="checkbox" bind:checked={onlyGaps} />Missing links only <span class="pill" class:bad={gapCount > 0}>{gapCount}</span></label>
</div>
<div class="md-table">
  <table>
    <thead><tr><th>Requirement</th><th>Feature</th><th>Tasks</th><th>Tracker</th></tr></thead>
    <tbody>
      {#each lines as l (l.f.id)}
        <tr>
          <td>{#each l.f.requirements as r (r)}<div><Ident id={r} /></div>{:else}<span class="sub">—</span>{/each}</td>
          <td>
            <a class="link" href={href('features', l.f.id)}><Ident id={l.f.id} plain /></a> {l.f.title}
            <div class="sub">{STAGE_NAME[l.f.stage]}{#if l.f.row.tracker} · <span class="mono">{l.f.row.tracker}</span>{#if l.f.row.trackerStatus} {l.f.row.trackerStatus}{/if}{/if}</div>
            {#each l.gaps as g (g)}<div class="t-bad"><Mk kind="gap" /> {g}</div>{/each}
          </td>
          <td>{#each l.tasks as t (t.id)}<div><Mk kind={t.mood} /> <Ident id={t.id} /> <span class="sub">{MOOD_WORD[t.mood]}</span></div>{:else}<span class="sub">No tasks yet</span>{/each}</td>
          <td>{#each l.tasks as t (t.id)}<div>{#if t.trackerKey}<span class="mono">{t.trackerKey}</span>{#if t.trackerStatus} <span class="sub">{t.trackerStatus}</span>{/if}{:else}<span class="sub">—</span>{/if}</div>{/each}</td>
        </tr>
      {:else}
        <tr><td colspan="4" class="sub">Nothing to show.</td></tr>
      {/each}
    </tbody>
  </table>
</div>
