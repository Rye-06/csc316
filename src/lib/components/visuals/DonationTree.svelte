<!-- Storyboard frame 5, "Where donations go". Data: Swedish second-hand sorting plant (Wargön Innovation, stations 1-2),
the destination sorters labelled each garment for (donations.csv): an intention, not a tracked outcome. `of100` is the same split as whole garments out of 100
(largest remainder, so the dots add up to exactly 100).
A branching tree: 100 donated garments (dots, 10 x 10) on the left; one ribbon per destination, its thickness = share of
garments; each destination is a block of dots, one per garment, with an icon for where it is headed (a hanger for
second-hand in Sweden, a cargo ship for export, the recycling arrows, three dots for other). When the frame scrolls into
view the dots stream along the ribbons one by one and take their destination's colour as they land. Hover a branch for
the exact count.
Layout: the tree always fills the card's width. Wide: the icon and a two-line label sit beside each block (the export
note wraps onto two lines when room is short). Narrow: a one-line label above each block, the icon beside it. Cell sizes
and ribbon lengths are worked out from the width and from the labels' measured text, so nothing is squeezed to one side
or runs off the card, whatever the font. -->
<script lang="ts">
  import { onDestroy } from "svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtInt, fmtOne } from "../../utils/format";
  import type { DonationRow } from "../../data/types";

  interface Props { data: DonationRow[]; items: number }
  let { data, items }: Props = $props();

  // Wording and style per destination. Keys must match the destination column in donations.csv.
  // `wrap`: the detail split over two lines, for when the label column has to be narrower
  const LOOK: Record<string, { short: string; detail: string; wrap?: string[]; cls: string }> = {
    "Reuse in Sweden": { short: "sorted for reuse in Sweden", detail: "meant for Swedish second-hand", cls: "d-local" },
    "Export for reuse": { short: "sorted for export", detail: "meant for reuse abroad; the data stops here", wrap: ["meant for reuse abroad;", "the data stops here"], cls: "d-export" },
    "Recycling": { short: "sorted for recycling", detail: "meant to become material", cls: "d-recycle" },
    "Other": { short: "other", detail: "repair, remake or energy recovery", cls: "d-other" },
  };
  const dest = $derived(data.map((d) => ({ ...d, ...LOOK[d.destination], narrow: LOOK[d.destination].short.replace("sorted ", "") })));

  // ---------------------------------------------------------------- layout
  // Text sizes come from a hidden copy of the labels (under the chart), measured again whenever the fonts change, so the
  // tree makes exactly enough room for its labels.
  let em = $state(14); // px in 1em of the label font
  let wFull = $state(0), wWrap = $state(0); // widest line of the wide labels: export note on one line / on two
  let wNarrow = $state<number[]>([]); // each one-line narrow label
  let wSrc = $state(0), wSrc2 = $state(0); // "100 donated", and "donated" alone
  const fullW = $derived((wFull || 19.5 * em) + 2); // (estimates until measured)
  const wrapW = $derived((wWrap || 15 * em) + 2);
  const narrowW = (i: number) => (wNarrow[i] || 11.2 * em) + 2;

  let W = $state(640);
  const G1 = 14, G2 = 12; // gaps: block to icon, icon to text
  const L = $derived.by(() => {
    // Wide: the icon and a two-line label beside each block, everything right up to the card's right edge. The ribbons
    // take what is left: at least 14 cells long before the export note wraps onto a second line, at least 6 after.
    for (const wrap of [false, true]) {
      const I = 40;
      const blockEnd = W - G1 - I - G2 - (wrap ? wrapW : fullW); // room for the source, the ribbons and the blocks
      if (blockEnd < (wrap ? 26 : 34) * 10) continue;
      const c = Math.min(15, Math.max(10, Math.round(blockEnd / 17) / 2)); // cells grow with the width, in half pixels
      return { wide: true, wrap, c, cs: c, I, destX: blockEnd - 10 * c, iconX: blockEnd + G1, textX: blockEnd + G1 + I + G2 };
    }
    // Narrow: a one-line label above each block and the icon beside it. The biggest cells that fit; ribbons take the rest.
    const I = W >= 360 ? 32 : 28;
    const labelW = Math.max(0, ...dest.map((_, i) => narrowW(i)));
    for (let c = 14; c >= 6; c--) {
      for (let cs = c; cs >= Math.max(5, Math.ceil(c * 0.6)); cs--) { // if need be, a smaller source grid
        const R = Math.min(W - 10 * c - G1 - I, W - labelW) - 10 * cs;
        if (R >= Math.max(24, 4 * c)) {
          const destX = 10 * cs + R;
          return { wide: false, wrap: false, c, cs, I, destX, iconX: destX + 10 * c + G1, textX: destX };
        }
      }
    }
    return { wide: false, wrap: false, c: 6, cs: 5, I, destX: 74, iconX: 74 + 60 + G1, textX: 74 };
  });

  const c = $derived(L.c); // one garment's cell
  const cs = $derived(L.cs); // source cell
  const dot = $derived(c * 0.72);
  const gap = $derived(c * 1.4);
  const LABEL = $derived(1.6 * em); // narrow: the label line above each block
  const PITCH = $derived(1.2 * em); // wide: line spacing of the labels
  const TOP = $derived(0.6 * em); // room above the first label for its big number's full height
  const groups = $derived.by(() => {
    let y = TOP, start = 0;
    return dest.map((d, i) => {
      const rows = Math.max(1, Math.ceil(d.of100 / 10)), bh = rows * c;
      const detail = L.wrap && d.wrap ? d.wrap : [d.detail];
      let top: number, iconY: number, slot: number, base = 0;
      if (L.wide) {
        // the number line (its digits ~1.13em tall) and the detail lines (descent ~0.25em), centred on the block
        const n = 1 + detail.length;
        slot = Math.max(bh, L.I + 4, (1.38 + 1.2 * (n - 1)) * em + 4);
        top = y + (slot - bh) / 2;
        iconY = top + bh / 2;
        base = iconY - ((1.2 * (n - 1) - 0.88) * em) / 2;
      } else {
        top = y + LABEL;
        // an icon taller than its block pokes up beside the label line: fine next to a short label, not under a long one
        const mid = top + bh / 2;
        iconY = L.destX + narrowW(i) + 4 > L.iconX && mid - L.I / 2 < top ? top + L.I / 2 : mid;
        slot = LABEL + Math.max(bh, iconY + L.I / 2 - top);
      }
      const g = { ...d, rows, y, slot, top, mid: top + bh / 2, iconY, base, detail, start };
      y += slot + gap; start += d.of100;
      return g;
    });
  });
  const destH = $derived(groups.length ? groups[groups.length - 1].y + groups[groups.length - 1].slot : 0);
  const H = $derived(Math.max(destH, 10 * cs + 24) + 8);
  const srcY = $derived((H - 10 * cs) / 2);
  const destX = $derived(L.destX);
  const k = $derived(cs / 10); // px of ribbon per garment, so 100 garments span the source block
  // "100 donated" sits centred over the source grid; on the smallest phones the grid is narrower than that, so the
  // label goes on two lines and never runs off the left edge or into the ribbons
  const srcTwo = $derived((wSrc || 5.6 * em) > 10 * cs + 8);
  const srcX = $derived(Math.max(((srcTwo ? wSrc2 || 4.1 * em : wSrc || 5.6 * em) + 2) / 2, 5 * cs));

  // one entry per garment: where it starts (source grid, grouped by destination) and where it lands
  const dots = $derived(groups.flatMap((g) => Array.from({ length: g.of100 }, (_, i) => {
    const s = g.start + i;
    return {
      id: s, cls: g.cls,
      sx: (s % 10) * cs + cs / 2, sy: srcY + Math.floor(s / 10) * cs + cs / 2,
      dx: destX + (i % 10) * c + c / 2, dy: g.top + Math.floor(i / 10) * c + c / 2,
    };
  })));

  /** SVG path of a branch: from its slice of the source grid to its destination block, 1 garment = k px thick. */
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
  /** Start or replay the stream. Waits two frames so the dots are drawn back at the source before they move. */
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
    <!-- where each branch is headed, drawn in a 24-unit box -->
    {#snippet glyph(cls: string)}
      {#if cls === "d-local"}
        <!-- a clothes hanger: worn again, second-hand -->
        <path class="ln" d="M9.8 7.9a2.2 2.2 0 1 1 2.2 2.2v1.4M12 11.5 3 18.3h18Z" />
      {:else if cls === "d-export"}
        <!-- a container ship: exported clothes leave in bales, mostly by sea -->
        <g transform="translate(0 -.2)">
          <path class="fl" d="M4.2 5.2h3.2v6.6H4.2zM8.2 8.6h10.8v3.2H8.2zM10.1 5h7v3h-7zM2 12.4h20l-2.6 4.2H4.6Z" />
          <path class="cut" d="M11.8 8.6v3.2M15.4 8.6v3.2M13.6 5v3" />
          <path class="ln wave" d="M2.5 19.4c1.25 0 1.75-.9 3-.9s1.75.9 3 .9 1.75-.9 3-.9 1.75.9 3 .9 1.75-.9 3-.9 1.75.9 3 .9" />
        </g>
      {:else if cls === "d-recycle"}
        <!-- the recycling symbol: three bent arrows chasing each other round a triangle (shifted so it sits centred) -->
        <g transform="translate(.43 -.98)">
          {#each [0, 120, 240] as a (a)}
            <g transform="rotate({a} 12 13)">
              <path class="ln" d="M9.04 9.13 11.07 5.62Q12 4 12.94 5.62L14.57 8.46" />
              <path class="fl" d="M12 9.4 15.74 10.48 16.68 6.7Z" />
            </g>
          {/each}
        </g>
      {:else}
        <!-- three dots: everything else -->
        <circle class="fl" cx="6.5" cy="12" r="2.1" /><circle class="fl" cx="12" cy="12" r="2.1" /><circle class="fl" cx="17.5" cy="12" r="2.1" />
      {/if}
    {/snippet}

    <!-- ribbons: thickness = garments; they double as hover targets -->
    {#each groups as g (g.destination)}
      <path d={ribbon(g)} class="ribbon {g.cls}" class:on={run > 0} class:dim={tip && tip.d !== g.destination}
        style:transition-delay="{run === 1 ? g.start * STEP : 0}ms"
        role="img" aria-label="{g.destination}: {fmtInt(g.count)} garments"
        onpointerenter={(e) => (tip = { x: e.clientX, y: e.clientY, d: g.destination })}
        onpointermove={(e) => (tip = { x: e.clientX, y: e.clientY, d: g.destination })}
        onpointerleave={() => (tip = null)} />
    {/each}

    <text class="src-label" x={srcX} y={srcY - 10} text-anchor="middle">
      {#if srcTwo}<tspan x={srcX} dy="-1.2em">100</tspan><tspan x={srcX} dy="1.2em">donated</tspan>{:else}100 donated{/if}
    </text>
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

    <!-- destination icons and labels, each appearing as its last garment lands -->
    {#each groups as g (g.destination)}
      <g class="label {g.cls}" class:on={run > 0} style:transition-delay="{run === 1 ? groupDone(g) : 0}ms">
        <g class="icon" transform="translate({L.iconX + L.I / 2} {g.iconY})">
          <circle r={L.I / 2} class="ic-bg" />
          <g transform="scale({(L.I * 0.6) / 24}) translate(-12 -12)">{@render glyph(g.cls)}</g>
        </g>
        {#if L.wide}
          <text x={L.textX} y={g.base}><tspan class="n">{g.of100}</tspan><tspan dx="0.4em" class="what">{g.short}</tspan></text>
          {#each g.detail as line, j (j)}
            <text class="detail" x={L.textX} y={g.base + (j + 1) * PITCH}>{line}</text>
          {/each}
        {:else}
          <text x={L.textX} y={g.top - 0.43 * em}><tspan class="n">{g.of100}</tspan><tspan dx="0.4em" class="what">{g.narrow}</tspan></text>
        {/if}
      </g>
    {/each}
  </svg>

  <!-- the labels' text set out of sight, only to measure it (the layout above makes room for it) -->
  <div class="measure" aria-hidden="true">
    <div class="m-em" bind:clientHeight={em}></div>
    <div class="m-col m-src" bind:clientWidth={wSrc}>100 donated</div>
    <div class="m-col m-src" bind:clientWidth={wSrc2}>donated</div>
    <div class="m-col" bind:clientWidth={wFull}>
      {#each dest as d (d.destination)}<div><span class="m-n">{d.of100}</span><span class="m-what">{d.short}</span></div><div>{d.detail}</div>{/each}
    </div>
    <div class="m-col" bind:clientWidth={wWrap}>
      {#each dest as d (d.destination)}<div><span class="m-n">{d.of100}</span><span class="m-what">{d.short}</span></div>{#each d.wrap ?? [d.detail] as line, j (j)}<div>{line}</div>{/each}{/each}
    </div>
    {#each dest as d, i (d.destination)}
      <div class="m-col" bind:clientWidth={wNarrow[i]}><span class="m-n">{d.of100}</span><span class="m-what">{d.narrow}</span></div>
    {/each}
  </div>
</div>

<div class="controls">
  <button onclick={play}>Replay</button>
  <span class="src">Each dot is one garment out of 100. Thicker branch = more garments.{#if !L.wide}{" "}Export means reuse abroad; the data does not follow where garments end up.{/if}</span>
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
  .stage { position: relative; width: 100%; }
  svg { display: block; overflow: visible; }
  /* categorical: green stays, orange leaves (the message), blue recycled, grey other. Other is the --muted grey, not
     --faint: in dark mode --faint sat too close to the green under protanopia (ΔE 4.4); --muted passes in both modes */
  .d-local { --c: var(--series-3); }
  .d-export { --c: var(--series-2); }
  .d-recycle { --c: var(--series-1); }
  .d-other { --c: var(--muted); }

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

  /* icons: the branch's colour, deepened like its number, on a soft disc of the same colour */
  .icon { --ic: color-mix(in srgb, var(--c) 75%, var(--ink)); --ic-bg: color-mix(in srgb, var(--c) 15%, var(--card)); pointer-events: none; }
  .ic-bg { fill: var(--ic-bg); }
  .icon .ln { fill: none; stroke: var(--ic); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
  .icon .wave { stroke-width: 1.5; }
  .icon .fl { fill: var(--ic); }
  .icon .cut { fill: none; stroke: var(--ic-bg); stroke-width: 0.9; }

  /* hidden copy of the labels, for measuring only */
  .measure {
    position: absolute; left: 0; top: 0; height: 0; overflow: hidden; visibility: hidden; pointer-events: none;
    font-size: var(--t-label); line-height: 1; white-space: nowrap;
  }
  .m-em { height: 1em; }
  .m-col { width: max-content; }
  .m-n { font-size: var(--t-title); font-weight: 600; }
  .m-what { font-weight: 600; margin-left: 0.4em; }
  .m-src { font-weight: 600; }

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
  }
</style>
