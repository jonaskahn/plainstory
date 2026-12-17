<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { runSummary, runWords } from '../lib/live';
  import { href } from '../lib/router';
  const run = $derived(runSummary(app.live));
  const words = $derived(run ? runWords(run) : '');
</script>

{#if run}
  <a class="live-run" class:failed={run.failed > 0} href={href('features')} title={`${words}. Each feature updates as soon as it is checked.`} aria-label={words} aria-live="polite">
    <span class="dot" class:pulse={run.working > 0} aria-hidden="true"></span><span class="words" aria-hidden="true">{words}</span><span class="short" aria-hidden="true">{run.settled}/{run.total}</span>
  </a>
{/if}
