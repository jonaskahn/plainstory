<script lang="ts">
  // "Showing": the one place to narrow every page to a group. It always says what is on.
  import { app } from '../lib/data/store.svelte';
  import { drop } from '../lib/motion';
  import { ROUND_WORD, type Round } from '../lib/model';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';

  let open = $state(false);
  let host: HTMLElement | undefined = $state();

  const m = $derived(app.model);
  const narrowed = $derived(!!app.group);
  const rounds = $derived(
    m.groups.map((g) => ({ key: g.key, name: g.name, round: g.round, current: g.current, note: `${g.features.filter((id) => (m.byId.get(id) as { stage: string }).stage === 'done').length}/${g.features.length}` })),
  );
  const label = $derived(app.group ?? 'All groups');
  const roundKind = (r: Round, current: boolean) => (current ? 'tasks' : r === 'empty' ? 'none' : r);

  function pickGroup(name: string | null) {
    app.group = name;
    open = false;
    if (name && app.route.name === 'features' && app.route.param) location.hash = href('features');
  }

  function everything() {
    app.group = null;
    open = false;
  }

  function onWindow(e: Event) {
    if (open && host && e.target instanceof Node && !host.contains(e.target)) open = false;
  }
  function onKey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') open = false;
  }
</script>

<svelte:window onpointerdown={onWindow} onkeydown={onKey} />

<div class="pop-host scope" bind:this={host}>
  <button class="scope-btn" class:narrowed type="button" aria-expanded={open} aria-haspopup="dialog" onclick={() => (open = !open)} title="Choose what every page shows">
    <Icon name="layers" /><span class="sc-k">Showing</span><span class="sc-v">{label}</span><Icon name="chevron" size="chev" />
  </button>
  {#if open}
    <div class="menu scope-menu" transition:drop role="dialog" aria-label="Choose what to show">
      <div class="sc-h">Group</div>
      <button class="opt" class:on={!app.group} type="button" onclick={() => pickGroup(null)}><span class="lbl">All groups</span></button>
      {#each rounds as g (g.key)}
        <button class="opt" class:on={app.group === g.name} type="button" onclick={() => pickGroup(g.name)}>
          <i class="rm {roundKind(g.round, g.current)}" aria-hidden="true"></i><span class="lbl">{g.name}</span>{#if g.current}<span class="now-t">NOW</span>{/if}<span class="count" title={ROUND_WORD[g.round]}>{g.note}</span>
        </button>
      {/each}
      {#if narrowed}<button class="btn sc-reset" type="button" onclick={everything}>Show everything</button>{/if}
    </div>
  {/if}
</div>
