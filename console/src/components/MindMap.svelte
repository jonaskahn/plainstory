<script lang="ts">
  // A mind map on a canvas: a feature with a branch per kind of linked item, or the project with a
  // branch per group and its features. Branches and items open and close; drag to move the map, pinch or Ctrl + scroll to zoom. An item
  // opens its details in the drawer, as everywhere else. Built from lib/mindmap.ts.
  import { untrack } from 'svelte';
  import { app } from '../lib/data/store.svelte';
  import { allClosed, allOpen, defaultOpen, fit, layout, reveal, toggle, zoomAt, ZOOM, type MapNode, type Placed, type View } from '../lib/mindmap';
  import { soft } from '../lib/motion';
  import { preview } from '../lib/preview.svelte';
  import { forKey } from '../lib/preview-target';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';

  let { tree, label = 'Map of this feature' }: { tree: MapNode; label?: string } = $props();

  // The page is rebuilt for each feature, so the first view of the map is set once, here.
  let open = $state<Set<string>>(untrack(() => defaultOpen(tree)));
  const laid = $derived(layout(tree, open));

  let frame: HTMLElement | undefined = $state();
  let width = $state(0);
  let height = $state(0);
  let view = $state<View>({ x: 0, y: 0, k: 1 });
  /** The layer eases to a new view after a button, and follows the pointer at once while dragging. */
  let gliding = $state(false);
  let full = $state(false);
  // The whole map comes into view, centred, once the frame has a size and again whenever that size
  // changes: in and out of full screen, or when the window is resized. Keyed on the size itself,
  // since the frame takes its new size a moment after full screen starts or ends.
  let fitted = '';
  $effect(() => {
    if (!width || !height) return;
    const key = `${tree.key}|${Math.round(width)}x${Math.round(height)}`;
    if (fitted === key) return;
    fitted = key;
    gliding = false;
    view = fit(untrack(() => laid.bounds), width, height);
  });

  function settle(next: View) {
    gliding = true;
    view = next;
    clearTimeout(glideTimer);
    glideTimer = setTimeout(() => (gliding = false), 340);
  }
  let glideTimer: ReturnType<typeof setTimeout> | undefined;

  /** Open or close a node, keeping it where it is on screen, then bring what opened into view. */
  function flip(n: MapNode) {
    const before = laid.byKey.get(n.key);
    open = toggle(open, n.key);
    const after = layout(tree, open);
    const now = after.byKey.get(n.key);
    if (!before || !now) return;
    let next = { ...view, x: view.x - (now.x - before.x) * view.k, y: view.y - (now.y - before.y) * view.k };
    if (open.has(n.key) && n.children.length) {
      const kids = n.children.map((c) => after.byKey.get(c.key)).filter((p): p is Placed => !!p);
      const y0 = Math.min(now.y, ...kids.map((p) => p.y));
      const y1 = Math.max(now.y + now.h, ...kids.map((p) => p.y + p.h));
      const x0 = Math.min(now.x, ...kids.map((p) => p.x));
      const x1 = Math.max(now.x + now.w, ...kids.map((p) => p.x + p.w));
      if ((y1 - y0) * next.k < height - 48) next = reveal(next, { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }, width, height);
    }
    settle(next);
  }

  function setAll(next: Set<string>) {
    open = next;
    settle(fit(layout(tree, next).bounds, width, height));
  }

  const zoomBy = (factor: number) => settle(zoomAt(view, factor, width / 2, height / 2));

  /** What a press on an item does: its details in the drawer, or its file in the preview. */
  function readable(id: string | null): boolean {
    if (!id) return false;
    return app.model.byId.has(id) || (app.loaded.status === 'ready' && !!forKey(app.loaded, id));
  }
  function show(n: MapNode) {
    if (!n.id) return;
    // The drawer and the preview sit outside the map, so leave full screen to show them.
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    if (n.role === 'root') return preview.openKey(n.id);
    if (app.model.byId.has(n.id)) app.peek = n.id;
    else preview.openKey(n.id);
  }

  // ---- moving the map: one pointer drags, two pointers pinch.
  const pointers = new Map<number, { x: number; y: number }>();
  let pinch = 0;
  let dragging = $state(false);

  function down(e: PointerEvent) {
    if ((e.target as HTMLElement).closest('button')) return;
    frame?.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    gliding = false;
    dragging = true;
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinch = Math.hypot(a.x - b.x, a.y - b.y);
    }
  }
  function move(e: PointerEvent) {
    const was = pointers.get(e.pointerId);
    if (!was) return;
    const now = { x: e.clientX, y: e.clientY };
    pointers.set(e.pointerId, now);
    if (pointers.size === 1) {
      view = { ...view, x: view.x + now.x - was.x, y: view.y + now.y - was.y };
    } else if (pointers.size === 2 && frame) {
      const [a, b] = [...pointers.values()];
      const span = Math.hypot(a.x - b.x, a.y - b.y);
      const box = frame.getBoundingClientRect();
      if (pinch) view = zoomAt(view, span / pinch, (a.x + b.x) / 2 - box.left, (a.y + b.y) / 2 - box.top);
      pinch = span;
    }
  }
  function up(e: PointerEvent) {
    pointers.delete(e.pointerId);
    pinch = 0;
    if (!pointers.size) dragging = false;
  }

  // Ctrl or ⌘ + scroll (and a trackpad pinch) zooms; a plain scroll moves the page, except in full screen.
  $effect(() => {
    const el = frame;
    if (!el) return;
    const wheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) {
        e.preventDefault();
        const box = el.getBoundingClientRect();
        gliding = false;
        view = zoomAt(view, Math.exp(-e.deltaY * 0.0025), e.clientX - box.left, e.clientY - box.top);
      } else if (full) {
        e.preventDefault();
        gliding = false;
        view = { ...view, x: view.x - e.deltaX, y: view.y - e.deltaY };
      }
    };
    el.addEventListener('wheel', wheel, { passive: false });
    return () => el.removeEventListener('wheel', wheel);
  });

  function keys(e: KeyboardEvent) {
    if (e.target !== frame) return;
    const step = 60;
    const moves: Record<string, [number, number]> = { ArrowLeft: [step, 0], ArrowRight: [-step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
    if (moves[e.key]) settle({ ...view, x: view.x + moves[e.key][0], y: view.y + moves[e.key][1] });
    else if (e.key === '+' || e.key === '=') zoomBy(ZOOM.step);
    else if (e.key === '-') zoomBy(1 / ZOOM.step);
    else if (e.key === '0') settle(fit(laid.bounds, width, height));
    else return;
    e.preventDefault();
  }

  /** A node reached with Tab comes into view. */
  function focused(p: Placed) {
    const next = reveal(view, p, width, height);
    if (next !== view) settle(next);
  }

  let shell: HTMLElement | undefined = $state();
  async function fullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await shell?.requestFullscreen();
    } catch {
      /* the browser refused; the map stays where it is */
    }
  }
  $effect(() => {
    const change = () => (full = document.fullscreenElement === shell);
    document.addEventListener('fullscreenchange', change);
    return () => document.removeEventListener('fullscreenchange', change);
  });

  const zoomWord = $derived(`${Math.round(view.k * 100)}%`);
</script>

<section class="mm" class:full bind:this={shell} aria-label={label}>
  <div class="mm-bar">
    <b class="kind"><Icon name="tree" />Map</b>
    <span class="sub mm-hint">Drag to move. Pinch or Ctrl + scroll to zoom.</span>
    <span class="spacer"></span>
    <div class="row-flex">
      <button class="btn sm plain" type="button" onclick={() => setAll(allOpen(tree))}><Icon name="unfold" size="sm" />Open all</button>
      <button class="btn sm plain" type="button" onclick={() => setAll(allClosed(tree))}><Icon name="foldup" size="sm" />Close all</button>
      <span class="mm-sep" aria-hidden="true"></span>
      <button class="btn sm icon plain" type="button" aria-label="Zoom out" disabled={view.k <= ZOOM.min} onclick={() => zoomBy(1 / ZOOM.step)}>−</button>
      <span class="sub mm-zoom" aria-live="polite">{zoomWord}</span>
      <button class="btn sm icon plain" type="button" aria-label="Zoom in" disabled={view.k >= ZOOM.max} onclick={() => zoomBy(ZOOM.step)}>+</button>
      <button class="btn sm plain" type="button" onclick={() => settle(fit(laid.bounds, width, height))}>Fit</button>
      <button class="btn sm icon plain" type="button" aria-label={full ? 'Leave full screen' : 'Full screen'} aria-pressed={full} onclick={fullscreen}><Icon name={full ? 'close' : 'overview'} size="sm" /></button>
    </div>
  </div>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div
    class="mm-frame"
    class:dragging
    bind:this={frame}
    bind:clientWidth={width}
    bind:clientHeight={height}
    tabindex="0"
    role="group"
    aria-label="Mind map canvas. Arrow keys move it, plus and minus zoom, zero fits it to the frame."
    onpointerdown={down}
    onpointermove={move}
    onpointerup={up}
    onpointercancel={up}
    onkeydown={keys}
  >
    <div class="mm-layer" class:gliding style:transform={`translate(${view.x}px, ${view.y}px) scale(${view.k})`}>
      <svg class="mm-links" aria-hidden="true" width="1" height="1">
        {#each laid.links as l (l.key)}
          <path d={l.d} class:lead={!laid.byKey.get(l.from)?.parent} transition:soft />
        {/each}
      </svg>
      {#each laid.nodes as p (p.node.key)}
        {@const n = p.node}
        {@const kids = n.children.length > 0}
        <div class="mm-node {n.role} k-{n.kind}" class:left={n.side === -1} class:empty={n.role === 'branch' && !kids} style:transform={`translate(${p.x}px, ${p.y}px)`} style:inline-size={`${p.w}px`} style:block-size={`${p.h}px`} transition:soft>
          {#if n.role === 'branch'}
            <button class="mm-body" type="button" disabled={!kids} aria-expanded={kids ? p.open : undefined} onfocus={() => focused(p)} onclick={() => flip(n)}>
              <Icon name={n.icon} size="sm" /><span class="mm-title">{n.title}</span>{#if n.tag}<span class="mm-tag">{n.tag}</span>{/if}<span class="mm-count">{n.note}</span>
            </button>
          {:else}
            <button class="mm-body" type="button" disabled={!readable(n.id)} title={n.id ?? undefined} onfocus={() => focused(p)} onclick={() => show(n)}>
              {#if n.role === 'root' && n.id}<span class="mm-id"><Ident id={n.id} plain /></span>{/if}
              <span class="mm-title">{#if n.role === 'item'}<Icon name={n.icon} size="sm" />{/if}{n.title}</span>
              <span class="mm-meta">{#if n.role === 'item' && n.id && n.kind !== 'tracker'}<Ident id={n.id} plain />{/if}{#if n.mark}<span class="mm-state"><Mk kind={n.mark} />{n.note}</span>{:else if n.note}<span>{n.note}</span>{/if}</span>
              {#if n.tag}<span class="mm-tags"><span class="mm-tag">{n.tag}</span></span>{/if}
            </button>
            {#if kids && n.role === 'item'}
              <button class="mm-toggle" type="button" aria-expanded={p.open} aria-label={`${p.open ? 'Close' : 'Open'} what sits under ${n.title}`} onfocus={() => focused(p)} onclick={() => flip(n)}>{p.open ? '−' : `+${p.hidden}`}</button>
            {/if}
          {/if}
        </div>
      {/each}
    </div>
  </div>
</section>
