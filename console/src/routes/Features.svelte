<script lang="ts">
  // Every feature by group and milestone, with its stage and tracker item; and, on the Trace tab,
  // each requirement down to its features, their tasks and the tracker items, with the gaps.
  import { natural, naturalById } from '../lib/order';
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import FeatureCard from '../components/FeatureCard.svelte';
  import ListKit from '../components/ListKit.svelte';
  import TraceTable from '../components/TraceTable.svelte';
  import { app } from '../lib/data/store.svelte';
  import { groupFilter } from '../lib/filters';
  import type { ListConfig } from '../lib/listkit';
  import { MOOD_WORD, STAGE_INDEX, STAGES, type Feature } from '../lib/model';
  import { arrive } from '../lib/motion';

  const m = $derived(app.model);
  const tab = $derived(app.route.query.get('tab') === 'trace' ? 'trace' : 'list');
  const rows = $derived(m.features.filter((f) => !app.group || f.group === app.group));
  const order = (f: Feature) => m.groups.find((g) => g.key === f.groupKey)?.order ?? 99;
  const milestones = $derived([...new Set(rows.map((f) => f.row.milestone ?? ''))].filter(Boolean).sort(natural));
  const config = $derived<ListConfig<Feature>>({
    noun: 'features',
    search: (f) => `${f.id} ${f.title} ${f.group} ${f.row.tracker ?? ''}`,
    filters: [
      ...(app.group ? [] : [groupFilter<Feature>((f) => f.group)]),
      ...(milestones.length ? [{ key: 'milestone', label: 'Milestone', options: () => milestones.map((x) => [x, x] as [string, string]), get: (f: Feature) => f.row.milestone ?? '' }] : []),
      { key: 'stage', label: 'Stage', options: () => STAGES.map(([k, l]) => [k, l]), get: (f) => f.stage },
      { key: 'mood', label: 'Status', options: () => Object.entries(MOOD_WORD), get: (f) => f.mood },
    ],
    toggles: [
      { key: 'tracker', label: 'Tracker needs an update', test: (f) => f.row.trackerUpdate },
      { key: 'stale', label: 'Tasks out of date', test: (f) => f.staleTasks },
      { key: 'gaps', label: 'Criteria without a task', test: (f) => f.gaps > 0 },
      { key: 'xwait', label: 'Waits on another project', test: (f) => f.waits.some((w) => w.cross && !w.met) },
    ],
    sorts: [
      { key: 'work', label: 'Work order', compare: (a, b) => a.scope.localeCompare(b.scope) || order(a) - order(b) || natural(a.id, b.id) },
      { key: 'milestone', label: 'Milestone', compare: (a, b) => natural(a.row.milestone ?? '~', b.row.milestone ?? '~') || natural(a.id, b.id) },
      { key: 'stage', label: 'Furthest stage', compare: (a, b) => STAGE_INDEX[b.stage] - STAGE_INDEX[a.stage] },
      { key: 'id', label: 'ID', compare: naturalById },
    ],
  });
</script>

<Ctx page="Features" />
<div class="page-h"><h1><Icon name="features" />Features</h1></div>
<div class="tabs" role="tablist">
  <button role="tab" type="button" aria-selected={tab === 'list'} onclick={() => app.setQuery({ tab: null })}><Icon name="list" />List</button>
  <button role="tab" type="button" aria-selected={tab === 'trace'} onclick={() => app.setQuery({ tab: 'trace' })}><Icon name="trace" />Trace</button>
</div>
{#key tab}
<div in:arrive={{ y: 8 }}>
{#if tab === 'trace'}
  <TraceTable features={rows} />
{:else}
  <ListKit id="features" {rows} {config} keyOf={(f) => f.id}>
    {#snippet card(f: Feature)}<FeatureCard feature={f} />{/snippet}
  </ListKit>
{/if}
</div>
{/key}
