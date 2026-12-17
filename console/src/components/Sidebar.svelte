<script lang="ts">
  // The one menu: every page, each with a plain line saying what it is for.
  // Which group to look at is picked in the top bar, never here.
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import { SECTIONS } from './nav';

  const m = $derived(app.model);
  const here = $derived(app.route.name);
  const mine = (group: string | null) => !app.group || group === app.group;
  const features = $derived(m.features.filter((f) => mine(f.group)));
  const counts = $derived<Record<string, { n: number; word: string; hot: boolean }>>({
    decisions: { n: m.decisions.filter((d) => mine(d.group)).length, word: 'waiting on you', hot: true },
    features: { n: features.filter((f) => f.mood === 'block').length, word: 'blocked', hot: false },
  });

  const folded = $derived(app.prefs.folded);
  const project = $derived(m.project);
</script>

<aside class="sidebar" id="side" aria-label="Pages">
  {#each SECTIONS as sec (sec.title)}
    <div class="sb-h">{sec.title}</div>
    {#each sec.items as item (item.route)}
      {@const c = counts[item.route]}
      {@const on = here === item.route}
      <a class="tn sc" href={href(item.route)} aria-current={on ? 'page' : undefined} title="{item.label}: {item.hint}">
        <Icon name={item.icon} />
        <span class="lbl"><b>{item.label}</b><small>{item.hint}</small></span>
        {#if c && c.n > 0}<span class="count" class:hot={c.hot} class:bad={!c.hot} title="{c.n} {c.word}" aria-label="{c.n} {c.word}">{c.n}</span>{/if}
      </a>
    {/each}
  {/each}
  <div class="sb-bottom">
    <div class="sb-foot">
      {#if project}
        {#if project.tracker}<span>Tracker: {project.tracker}</span>{/if}
        {#if project.synced}<span>Status pulled {project.synced}</span>{/if}
      {/if}
      <span>Data: {app.loaded.index?.layout ?? ''} · kit {app.loaded.index?.kit ?? ''}</span>
    </div>
    <button class="btn icon plain sb-toggle" type="button" aria-controls="side" aria-expanded={!folded} aria-label={folded ? 'Expand the menu' : 'Collapse the menu'} title={folded ? 'Expand the menu' : 'Collapse the menu'} onclick={() => app.setPref('folded', !app.prefs.folded)}><Icon name="sidebar" /></button>
  </div>
</aside>
