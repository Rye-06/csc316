<!-- The data-storytelling arc (Dykes; lecture 7) as the page's progress bar: setting -> rising insights -> aha -> next
steps. A dot travels along the arc as the reader scrolls; it reaches each stage's marker when that stage's section
reaches the middle of the screen, so the shape doubles as a map of where the story is going. Click a stage to jump. -->
<script lang="ts">
  import { onMount } from "svelte";

  interface Stage { id: string; label: string; short: string }
  interface Props { stages: Stage[] }
  let { stages }: Props = $props();

  // arc geometry (viewBox units): flat setting, long rise, sharp peak, fall, flat resolution
  const PTS: [number, number][] = [[4, 30], [40, 30], [150, 6], [186, 22], [232, 22]];
  const D = `M${PTS[0]} L${PTS[1]} L${PTS[2]} L${PTS[3]} L${PTS[4]}`;
  const MARK = [PTS[0], PTS[1], PTS[2], PTS[3]]; // where each stage begins on the arc

  let path: SVGPathElement;
  let dot = $state({ x: PTS[0][0], y: PTS[0][1] });
  let active = $state(0);
  let fill = $state(0);

  onMount(() => {
    const total = path.getTotalLength();
    // arc length at each stage marker
    const at = MARK.map(([mx, my]) => {
      let best = 0, bd = Infinity;
      for (let l = 0; l <= total; l += 0.5) { const p = path.getPointAtLength(l); const d = Math.hypot(p.x - mx, p.y - my); if (d < bd) { bd = d; best = l; } }
      return best;
    });
    let raf = 0;
    const update = () => {
      raf = 0;
      const mid = window.innerHeight * 0.5;
      const tops = stages.map((s) => document.getElementById(s.id)?.getBoundingClientRect().top ?? Infinity);
      const end = document.documentElement.scrollHeight - window.scrollY - window.innerHeight; // px left to scroll
      // which stage the middle of the screen is in, and how far through it
      let i = 0;
      for (let k = 0; k < tops.length; k++) if (tops[k] <= mid) i = k;
      const start = tops[i];
      // last stage: run to the end of the arc as the page runs out
      const f = i + 1 < tops.length
        ? (mid - start) / Math.max(1, tops[i + 1] - start)
        : (mid - start) / Math.max(1, mid - start + end);
      const l0 = at[i], l1 = i + 1 < at.length ? at[i + 1] : total;
      // sections not on the page yet (data still loading) give Infinity; sit at the start then
      const L = Number.isFinite(f) ? l0 + (l1 - l0) * Math.min(1, Math.max(0, f)) : 0;
      const p = path.getPointAtLength(L);
      dot = { x: p.x, y: p.y }; active = i; fill = L / total;
    };
    const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    // the story's sections appear once the data loads, and the page grows as charts measure themselves
    const ro = new ResizeObserver(onScroll);
    ro.observe(document.body);
    update();
    return () => { window.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onScroll); ro.disconnect(); cancelAnimationFrame(raf); };
  });
</script>

<nav class="arc" aria-label="Story arc">
  <svg viewBox="0 0 236 36" aria-hidden="true">
    <path d={D} class="track" />
    <path bind:this={path} d={D} class="done" pathLength="1" style:stroke-dasharray="{fill} 1" />
    {#each MARK as [mx, my], i}
      <circle cx={mx} cy={my} r="3" class="mark" class:on={i <= active} />
    {/each}
    <circle cx={dot.x} cy={dot.y} r="5" class="dot" />
  </svg>
  <ol>
    {#each stages as s, i (s.id)}
      <li><a href="#{s.id}" class:on={i === active} aria-current={i === active ? "step" : undefined}>
        <span class="long">{s.label}</span><span class="short">{s.short}</span>
      </a></li>
    {/each}
  </ol>
</nav>

<style>
  .arc { display: flex; align-items: center; gap: 12px; margin-left: auto; min-width: 0; }
  /* the arc keeps its 236:36 viewBox ratio; sized up so the progress reads at a glance */
  svg { width: 210px; height: 32px; flex: none; overflow: visible; }
  .track { fill: none; stroke: var(--rule); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
  .done { fill: none; stroke: var(--worse); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
  .mark { fill: var(--card); stroke: var(--axis); stroke-width: 1.5; }
  .mark.on { stroke: var(--worse); }
  .dot { fill: var(--worse); stroke: var(--card); stroke-width: 2; }
  ol { display: flex; gap: 2px; list-style: none; margin: 0; padding: 0; overflow-x: auto; scrollbar-width: none; }
  a { display: block; padding: 6px 12px; border-radius: 999px; color: var(--ink); text-decoration: none; font-size: var(--t-body); white-space: nowrap; }
  a:hover:not(.on) { background: var(--wash); }
  a.on { background: var(--ink); color: var(--card); font-weight: 600; }
  a:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .short { display: none; }
  @media (max-width: 860px) { .arc { width: 100%; margin-left: 0; justify-content: space-between; } ol { order: -1; } .long { display: none; } .short { display: inline; } a { padding: 4px 10px; } svg { width: 140px; height: 21px; } }
  @media (max-width: 400px) { svg { width: 100px; height: 15px; } }
</style>
