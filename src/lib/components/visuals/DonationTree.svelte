<!-- Storyboard frame 5, "Where donations go". Data: Swedish second-hand sorting plant (Wargön Innovation, stations 1-2),
the destination sorters labelled each garment for (donations.csv): an intention, not a tracked outcome. `of100` is the same split as whole garments out of 100
(largest remainder, so the dots add up to exactly 100).
A branching tree: 100 donated garments (dots, 10 x 10) on the left; one ribbon per destination, its thickness = share of
garments; each destination is a block of dots, one per garment. When the frame scrolls into view the dots stream along
the ribbons one by one and take their destination's colour as they land; the export branch ends in a plane that flies
off, because the data does not follow those garments any further. Hover a branch for the exact count. -->
<script lang="ts">
  import { onDestroy } from "svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtInt, fmtOne } from "../../utils/format";
  import type { DonationRow } from "../../data/types";

  interface Props { data: DonationRow[]; items: number }
  let { data, items }: Props = $props();

  const LOOK: Record<string, { short: string; detail: string; cls: string }> = {
    "Reuse in Sweden": { short: "sorted for reuse in Sweden", detail: "meant for Swedish second-hand", cls: "d-local" },
    "Export for reuse": { short: "sorted for export", detail: "meant for reuse abroad; the data stops here", cls: "d-export" },
    "Recycling": { short: "sorted for recycling", detail: "meant to become material", cls: "d-recycle" },
    "Other": { short: "other", detail: "repair, remake or energy recovery", cls: "d-other" },
  };

  let W = $state(640);
  const wide = $derived(W >= 640);
  const c = $derived(wide ? 12 : 9); // one garment's cell
  const cs = $derived(wide ? c : 7); // source cell: smaller on phones so the labels fit
  const dot = $derived(c * 0.72);
  const gap = $derived(c * 1.4);
  const LABEL = 20; // narrow: one label line above each block
  const groups = $derived.by(() => {
    let y = 0, start = 0;
    return data.map((d) => {
      const rows = Math.max(1, Math.ceil(d.of100 / 10));
      // wide: label beside the block, so leave room for its two lines; narrow: label line on top
      const slot = wide ? Math.max(rows * c, 34) : rows * c + LABEL;
      const top = wide ? y + (slot - rows * c) / 2 : y + LABEL;
      const g = { ...d, ...LOOK[d.destination], rows, y, slot, top, mid: top + (rows * c) / 2, start };
      y += slot + gap; start += d.of100;
      return g;
    });
  });
  const destH = $derived(groups.length ? groups[groups.length - 1].y + groups[groups.length - 1].slot : 0);
  const H = $derived(Math.max(destH, 10 * cs + 24) + 8);
  const srcY = $derived((H - 10 * cs) / 2);
  const destX = $derived(wide ? Math.max(10 * c + 140, W * 0.36) : 10 * cs + 44);
  const labelX = $derived(wide ? destX + 10 * c + 14 : destX);
  const k = $derived(cs / 10); // px of ribbon per garment, so 100 garments span the source block

  // one entry per garment: where it starts (source grid, grouped by destination) and where it lands
  const dots = $derived(groups.flatMap((g) => Array.from({ length: g.of100 }, (_, i) => {
    const s = g.start + i;
    return {
      id: s, cls: g.cls,
      sx: (s % 10) * cs + cs / 2, sy: srcY + Math.floor(s / 10) * cs + cs / 2,
      dx: destX + (i % 10) * c + c / 2, dy: g.top + Math.floor(i / 10) * c + c / 2,
    };
  })));

  function ribbon(g: (typeof groups)[number]) {
    const x0 = 10 * cs + 4, x1 = destX - 4, mx = (x0 + x1) / 2;
    const a0 = srcY + g.start * k, a1 = a0 + g.of100 * k;
    const b0 = g.mid - (g.of100 * k) / 2, b1 = g.mid + (g.of100 * k) / 2;
    return `M${x0},${a0} C${mx},${a0} ${mx},${b0} ${x1},${b0} L${x1},${b1} C${mx},${b1} ${mx},${a1} ${x0},${a1} Z`;
  }

  // ---------------------------------------------------------------- the stream
  const STEP = 22, TRAVEL = 1000; // ms between garments, ms per trip
  let run = $state(reducedMotion() ? 2 : 0); // 0 waiting, 1 streaming, 2 done
  let timers: ReturnType<typeof setTimeout>[] = [];
  onDestroy(() => timers.forEach(clearTimeout));
  const landAt = (id: number) => id * STEP + TRAVEL;
  const groupDone = (g: (typeof groups)[number]) => landAt(g.start + g.of100 - 1);
  function play() {
    timers.forEach(clearTimeout); timers = [];
    if (reducedMotion()) { run = 2; return; }
    run = 0;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      run = 1;
      timers.push(setTimeout(() => (run = 2), landAt(99) + 1600));
    }));
  }
  const exportG = $derived(groups.find((g) => g.destination === "Export for reuse"));

  let tip = $state<{ x: number; y: number; d: string } | null>(null);
  const tipRow = $derived(tip ? groups.find((g) => g.destination === tip!.d) : null);
</script>

<p class="headline">
  {#if exportG}About <strong>{Math.round(exportG.of100 / 10)} in 10</strong> garments at one Swedish plant are sorted for export.{/if}
  Fewer than half are sorted for reuse in Sweden.
</p>
<p class="sub">Follow 100 donated garments through one Swedish sorting plant. Export means reuse abroad.</p>

<div class="stage" bind:clientWidth={W} use:inview={{ enter: play }}>
  <svg width={W} height={H} viewBox="0 0 {W} {H}" role="img"
    aria-label="Tree of 100 donated garments: {groups.map((g) => `${g.of100} ${g.short}`).join(', ')}.">
    <!-- ribbons: thickness = garments; they double as hover targets -->
    {#each groups as g (g.destination)}
      <path d={ribbon(g)} class="ribbon {g.cls}" class:on={run > 0} class:dim={tip && tip.d !== g.destination}
        style:transition-delay="{run === 1 ? g.start * STEP : 0}ms"
        role="img" aria-label="{g.destination}: {fmtInt(g.count)} garments"
        onpointerenter={(e) => (tip = { x: e.clientX, y: e.clientY, d: g.destination })}
        onpointermove={(e) => (tip = { x: e.clientX, y: e.clientY, d: g.destination })}
        onpointerleave={() => (tip = null)} />
    {/each}

    <text class="src-label" x={5 * cs} y={srcY - 10} text-anchor="middle">100 donated</text>
    <!-- where the garments started: faint outlines stay behind as the dots leave -->
    {#each dots as d (d.id)}
      <circle class="ghost" cx={d.sx} cy={d.sy} r={(cs * 0.72) / 2} />
    {/each}

    <!-- garments: x and y move on separate easings, so each one follows an S-curve like its ribbon -->
    {#each dots as d (d.id)}
      <g class="dx" class:go={run > 0} style:transform="translateX({run > 0 ? d.dx : d.sx}px)"
        style:transition-delay="{run === 1 ? d.id * STEP : 0}ms" style:transition-duration="{run === 1 ? TRAVEL : 0}ms">
        <g class="dy" style:transform="translateY({run > 0 ? d.dy : d.sy}px)"
          style:transition-delay="{run === 1 ? d.id * STEP : 0}ms" style:transition-duration="{run === 1 ? TRAVEL : 0}ms">
          <circle r={dot / 2} class="dot {d.cls}" class:landed={run > 0}
            style:transition-delay="{run === 1 ? landAt(d.id) - 200 : 0}ms" />
        </g>
      </g>
    {/each}

    <!-- destination labels, each appearing as its last garment lands -->
    {#each groups as g (g.destination)}
      {@const cy = g.mid}
      <g class="label {g.cls}" class:on={run > 0} style:transition-delay="{run === 1 ? groupDone(g) : 0}ms">
        {#if wide}
          <text x={labelX} y={cy} dy="-0.15em"><tspan class="n">{g.of100}</tspan><tspan dx="0.4em" class="what">{g.short}</tspan></text>
          <text class="detail" x={labelX} y={cy} dy="1.2em">{g.detail}</text>
        {:else}
          <text x={labelX} y={g.top - 6}><tspan class="n">{g.of100}</tspan><tspan dx="0.4em" class="what">{g.short.replace("sorted ", "")}</tspan></text>
        {/if}
      </g>
      {#if g.destination === "Export for reuse"}
        <g class="plane" class:fly={run === 2} style:transform="translate({destX + 10 * c - 4}px,{g.top - 14}px)">
          <path d="M0 6.5 13 4.2 18 0h2.2l-3 4.6 6.3-.5 1.8-2.2H27L25.6 6.5 27 10.9h-1.7l-1.8-2.2-6.3-.5 3 4.6H18l-5-4.2L0 6.5Z" />
        </g>
      {/if}
    {/each}
  </svg>
</div>

<div class="controls">
  <button onclick={play}>Replay</button>
  <span class="src">Each dot is one garment out of 100. Thicker branch = more garments.{#if !wide}{" "}Export means reuse abroad; the data does not follow where garments end up.{/if}</span>
</div>

{#if tip && tipRow}
  <Tooltip x={tip.x} y={tip.y} visible={true}>
    <div class="tt-head">{tipRow.destination}</div>
    <div><strong>{fmtInt(tipRow.count)}</strong> of {fmtInt(items)} garments sorted ({fmtOne(tipRow.per100)}%)</div>
  </Tooltip>
{/if}

<details class="table">
  <summary>Show the numbers</summary>
  <table>
    <thead><tr><th>Sorted for</th><th>Garments</th><th>Per 100</th><th>Dots</th></tr></thead>
    <tbody>
      {#each groups as g (g.destination)}
        <tr><td>{g.destination}</td><td>{fmtInt(g.count)}</td><td>{fmtOne(g.per100)}</td><td>{g.of100}</td></tr>
      {/each}
    </tbody>
    <tfoot><tr><td>All</td><td>{fmtInt(items)}</td><td>100</td><td>100</td></tr></tfoot>
  </table>
  <p>Garments labelled at Wargön Innovation's sorting plant (Zenodo 12518734, stations 1–2). Labels are the sorters' intended destination, at one plant, not a tracked outcome. "Other" = repair, remake and
    energy recovery. Dots use the largest-remainder method so they add up to 100.</p>
</details>

<style>
  .stage { width: 100%; }
  svg { display: block; overflow: visible; }
  /* categorical: green stays, orange leaves (the message), blue recycled, grey other */
  .d-local { --c: var(--series-3); }
  .d-export { --c: var(--series-2); }
  .d-recycle { --c: var(--series-1); }
  .d-other { --c: var(--faint); }

  .ribbon { fill: var(--c); opacity: 0; transition: opacity 600ms ease; }
  .ribbon.on { opacity: 0.16; }
  .ribbon.on:hover { opacity: 0.3; }
  .ribbon.dim { opacity: 0.06; }
  .src-label { fill: var(--muted); font-weight: 600; }
  .ghost { fill: none; stroke: var(--axis); stroke-width: 1; }

  .dx { transition-property: transform; transition-timing-function: linear; }
  .dy { transition-property: transform; transition-timing-function: cubic-bezier(.65,0,.35,1); }
  .dot { fill: var(--bar); transition: fill 300ms; pointer-events: none; }
  .dot.landed { fill: var(--c); }

  .label { opacity: 0; transition: opacity 400ms; }
  .label.on { opacity: 1; }
  .label text { fill: var(--ink); }
  .label .n { font-size: var(--t-title); font-weight: 600; fill: color-mix(in srgb, var(--c) 75%, var(--ink)); }
  .label .what { font-weight: 600; }
  .label .detail { fill: var(--muted); }
  .d-export .detail { fill: var(--ink); }

  .plane path { fill: var(--muted); }
  .plane { opacity: 0; }
  .plane.fly { animation: takeoff 2.4s cubic-bezier(.5,0,.8,.6) forwards; }
  @keyframes takeoff {
    0% { opacity: 0; translate: 0 0; rotate: 0deg; }
    15% { opacity: 1; translate: 0 0; rotate: 0deg; }
    100% { opacity: 0; translate: 160px -70px; rotate: -18deg; }
  }

  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 12px; }
  .controls button {
    font: inherit; color: var(--ink); background: var(--card); border: 1px solid var(--rule);
    border-radius: 8px; padding: 6px 12px; cursor: pointer;
  }
  .controls button:hover { border-color: var(--muted); }
  .controls button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .src { font-size: var(--t-label); color: var(--faint); }
  .tt-head { font-weight: 600; margin-bottom: 2px; }
  details p { margin: 8px 0 0; }

  @media (prefers-reduced-motion: reduce) {
    :global(html:not(.motion)) :is(.dx, .dy, .dot, .label, .ribbon) { transition: none !important; }
    :global(html:not(.motion)) .plane.fly { animation: none; }
  }
</style>
