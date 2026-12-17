<script lang="ts">
  // An item's ID as a link to its details. Inside its own project it needs no prefix; an ID from
  // another project shows that project's prefix first.
  import { app } from '../lib/data/store.svelte';
  import { splitId } from '../lib/model';

  let { id, plain = false, open = null }: { id: string; plain?: boolean; open?: (() => void) | null } = $props();
  const parts = $derived(splitId(id, app.home));
  const label = $derived(parts.rest);
</script>

{#if plain}
  <span class="idt">{#if parts.prefix}<span class="pfx">{parts.prefix}:</span>{/if}{label}</span>
{:else}
  <button class="idl" type="button" title={id} onclick={(e) => { e.stopPropagation(); if (open) open(); else app.peek = id; }}>{#if parts.prefix}<span class="pfx">{parts.prefix}:</span>{/if}{label}</button>
{/if}
