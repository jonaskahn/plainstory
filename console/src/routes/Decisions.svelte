<script lang="ts">
  // Questions, decisions and change requests in one place: what waits on you first, then what is on file.
  import { natural, naturalById } from '../lib/order';
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import DecisionCard from '../components/DecisionCard.svelte';
  import ListKit from '../components/ListKit.svelte';
  import RecordCard from '../components/RecordCard.svelte';
  import { app } from '../lib/data/store.svelte';
  import type { ListConfig } from '../lib/listkit';
  import { DECISION_WORD, type Decision, type Feature, type Rec } from '../lib/model';
  import { groupFilter } from '../lib/filters';
  import { arrive } from '../lib/motion';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';

  const m = $derived(app.model);
  const tab = $derived(app.route.query.get('tab') === 'file' ? 'file' : 'waiting');

  const waiting = $derived(m.decisions.filter((d) => !app.group || d.group === app.group));
  const waitConfig = $derived<ListConfig<Decision>>({
    noun: 'decisions',
    search: (d) => `${d.id} ${d.title}`,
    filters: [
      { key: 'kind', label: 'Type', options: () => Object.entries(DECISION_WORD), get: (d) => d.kind },
      ...(app.group ? [] : [groupFilter<Decision>((d) => d.group ?? '')]),
    ],
    toggles: [
      { key: 'now', label: 'Can do now', test: (d) => !d.first },
      { key: 'blocking', label: 'Blocking only', test: (d) => d.blocking },
    ],
    sorts: [
      { key: 'impact', label: 'Most impact', compare: () => 0 },
      { key: 'old', label: 'Oldest first', compare: (a, b) => (a.since ?? '9').localeCompare(b.since ?? '9') },
      { key: 'id', label: 'ID', compare: naturalById },
    ],
  });

  const groupOf = (r: Rec) => (m.byId.get(r.affects[0] ?? '') as Feature | undefined)?.group ?? '';
  const onFile = $derived(m.records.filter((r) => (!app.group || r.affects.some((a) => (m.byId.get(a) as Feature | undefined)?.group === app.group))));
  const kinds = $derived([...new Set(onFile.map((r) => r.kind))].sort());
  const statuses = $derived([...new Set(onFile.map((r) => r.status ?? ''))].filter(Boolean).sort());
  const fileConfig = $derived<ListConfig<Rec>>({
    noun: 'records',
    search: (r) => `${r.id} ${r.title}`,
    filters: [
      { key: 'kind', label: 'Type', options: () => kinds.map((k) => [k, kindWords(k, true)]), get: (r) => r.kind },
      { key: 'status', label: 'Status', options: () => statuses.map((s) => [s, label(s)]), get: (r) => r.status ?? '' },
      ...(app.group ? [] : [groupFilter<Rec>(groupOf)]),
    ],
    toggles: [
      { key: 'open', label: 'Open only', test: (r) => r.open },
      { key: 'blocking', label: 'Blocking only', test: (r) => r.blocking && r.open },
    ],
    sorts: [
      { key: 'open', label: 'Open first', compare: (a, b) => Number(b.open) - Number(a.open) || Number(b.blocking) - Number(a.blocking) || natural(a.id, b.id) },
      { key: 'id', label: 'ID', compare: naturalById },
      { key: 'aff', label: 'Most features', compare: (a, b) => b.affects.length - a.affects.length },
    ],
  });
</script>

<Ctx page="Decisions" />
<div class="page-h"><h1><Icon name="inbox" />Decisions</h1></div>
<div class="tabs" role="tablist">
  <button role="tab" type="button" aria-selected={tab === 'waiting'} onclick={() => app.setQuery({ tab: null })}><Icon name="flag" />Waiting on you <span class="pill" class:bad={waiting.length > 0}>{waiting.length}</span></button>
  <button role="tab" type="button" aria-selected={tab === 'file'} onclick={() => app.setQuery({ tab: 'file' })}><Icon name="records" />On file <span class="pill">{onFile.length}</span></button>
</div>
{#key tab}
<div in:arrive={{ y: 8 }}>
{#if tab === 'file'}
  <p class="sub lede">Every question, decision, change request and idea brief, open or closed.</p>
  <ListKit id="records" rows={onFile} config={fileConfig} keyOf={(r) => r.id}>
    {#snippet card(r: Rec)}<RecordCard {r} />{/snippet}
  </ListKit>
{:else}
  <p class="sub lede">What waits on you, blocking first and then what frees the most: purposes to agree, slices to accept, questions to answer, features to accept, tasks to confirm, decisions to take in, change requests to say yes to.</p>
  <ListKit id="decisions" rows={waiting} config={waitConfig} keyOf={(d) => d.kind + d.id}>
    {#snippet card(d: Decision)}<DecisionCard {d} />{/snippet}
  </ListKit>
{/if}
</div>
{/key}
