<!-- Storyboard frame 2, "Making the fabric" (sketch 11). Data: Carbonfact, factory steps of a knitted T-shirt
(tshirt_stages.csv, per kg of T-shirt, material losses applied), scaled to one T-shirt by the median weight of the Norway
T-shirts (facts.tshirt_weight_kg, 140 g) so the cotton bar matches the receipt in frame 8.
One stacked bar per fibre: spinning, knitting, dyeing (shades of one hue, faint to strong in process order) and sewing (ink),
so position on a common scale carries the totals and the one contrasting colour carries the message: sewing is a sliver.
When the frame scrolls into view the bars build up one factory step at a time; then a bracket labels "making the fabric"
and a leader line points at the sewing slice. Hovering a step (in the bars or the key) focuses it in every bar. -->
<script lang="ts">
  import { scaleBand, scaleLinear, max, sum } from "d3";
  import ChartFrame from "../ui/ChartFrame.svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtShare, fmtTwo } from "../../utils/format";
  import type { Facts, TshirtStageRow } from "../../data/types";

  interface Props { data: TshirtStageRow[]; facts: Facts }
  let { data, facts }: Props = $props();

  // Factory process order. Each key must match the stage column in tshirt_stages.csv; cls picks the shade.
  const STAGES = [
    { key: "spinning", label: "Spinning yarn", cls: "s1" },
    { key: "knitting", label: "Knitting fabric", cls: "s2" },
    { key: "dyeing", label: "Dyeing", cls: "s3" },
    { key: "sewing", label: "Sewing", cls: "s4" },
  ] as const;
  const MATERIALS = ["cotton", "polyester", "wool"];

  const kg = $derived(facts.tshirt_weight_kg);
  const grams = $derived(Math.round(kg * 1000));
  // one row per fibre: per-T-shirt kg CO2e for each step, stacked in process order
  const bars = $derived(MATERIALS.map((m) => {
    const rows = STAGES.map((s) => data.find((d) => d.material === m && d.stage === s.key)!);
    let y = 0;
    const segs = rows.map((r, i) => { const v = r.co2_kg * kg; const seg = { stage: STAGES[i], v, y0: y, y1: y + v }; y += v; return seg; });
    return { material: m, total: y, segs };
  }));
  const sewingShare = $derived(sum(data.filter((d) => d.stage === "sewing"), (d) => d.co2_kg) / sum(data, (d) => d.co2_kg));
  const sewingGrams = $derived(Math.round((data.find((d) => d.material === "cotton" && d.stage === "sewing")?.co2_kg ?? 0) * kg * 1000));

  // shown = the build-up has started (immediately under reduced motion). focus = highlighted step in every bar.
  let shown = $state(reducedMotion());
  let focus = $state<string | null>(null);
  let tip = $state<{ x: number; y: number; m: string; s: string } | null>(null);
  const tipBar = $derived(tip ? bars.find((b) => b.material === tip!.m) : null);
  const tipSeg = $derived(tipBar?.segs.find((s) => s.stage.key === tip!.s));
  const cap = (s: string) => s[0].toUpperCase() + s.slice(1);
</script>

<p class="headline">
  Almost all of a T-shirt's factory carbon comes from <strong>making the fabric</strong>. Sewing is a sliver:
  <strong>about {fmtShare(sewingShare)}</strong> in this model.
</p>
<p class="sub">Factory CO₂e to make one {grams} g T-shirt, one factory step at a time. Making the fibre itself (cotton or sheep farming,
  plastic from oil) is not included, so the bars don't rank the fibres.</p>

<ul class="key" aria-label="Factory steps">
  {#each STAGES as s (s.key)}
    <li class:dim={focus && focus !== s.key} onpointerenter={() => (focus = s.key)} onpointerleave={() => (focus = null)}>
      <span class="sw {s.cls}"></span>{s.label}
    </li>
  {/each}
</ul>

<div use:inview={{ enter: () => (shown = true) }}>
  <ChartFrame label="Stacked bars of factory CO2e per {grams} g T-shirt: {bars.map((b) => `${b.material} ${fmtTwo(b.total)} kg, of which sewing ${fmtTwo(b.segs[3].v)} kg`).join('; ')}."
    height={300} margin={{ top: 26, right: 4, bottom: 46, left: 40 }}>
    {#snippet children({ width, height })}
      {@const narrow = width < 480}
      {@const noteW = narrow ? 112 : 190}
      {@const x = scaleBand<string>().domain(MATERIALS).range([0, width - noteW]).paddingInner(0.35).paddingOuter(0.15)}
      {@const y = scaleLinear().domain([0, (max(bars, (b) => b.total) ?? 1) * 1.08]).nice().range([height, 0])}
      {@const last = bars[bars.length - 1]}
      {@const lx = (x(last.material) ?? 0) + x.bandwidth()}
      {@const fabricTop = y(last.segs[2].y1)}
      {@const sewY = y(last.segs[3].y1)}

      <!-- segment index 3 is sewing: it gets a minimum height so the sliver stays visible -->
      {#each y.ticks(4) as t (t)}
        <g class="tick" transform="translate(0,{y(t)})"><line x1="0" x2={width - noteW} /><text x="-8" dy="0.32em" text-anchor="end">{t}</text></g>
      {/each}
      <text class="axis-label" x="-8" y="-12">kg CO₂e, fibre not included</text>

      {#each bars as b, bi (b.material)}
        {@const bx = x(b.material) ?? 0}
        {#each b.segs as s, si (s.stage.key)}
          <rect class="seg {s.stage.cls}" class:dim={focus && focus !== s.stage.key} class:on={shown}
            x={bx} y={y(s.y1)} width={x.bandwidth()} height={Math.max(si === 3 ? 2.5 : 0, y(s.y0) - y(s.y1))}
            style:transition-delay="{si * 450 + bi * 90}ms"
            role="img" aria-label="{cap(b.material)} T-shirt, {s.stage.label}: {fmtTwo(s.v)} kg CO2e"
            onpointerenter={(e) => { focus = s.stage.key; tip = { x: e.clientX, y: e.clientY, m: b.material, s: s.stage.key }; }}
            onpointermove={(e) => tip && (tip = { ...tip, x: e.clientX, y: e.clientY })}
            onpointerleave={() => { focus = null; tip = null; }} />
        {/each}
        <text class="total" class:on={shown} x={bx + x.bandwidth() / 2} y={y(b.total) - 8} text-anchor="middle"
          style:transition-delay="{1800 + bi * 90}ms">{fmtTwo(b.total)}</text>
        <text class="mat" x={bx + x.bandwidth() / 2} y={height + 20 + (narrow && bi % 2 ? 18 : 0)} text-anchor="middle">{cap(b.material)}</text>
      {/each}
      <line class="base" x1="0" x2={width - noteW} y1={height} y2={height} />

      <!-- the message, drawn on the last bar: a bracket over the fabric steps, a leader to the sewing sliver -->
      <g class="note" class:on={shown}>
        <path class="bracket" d="M{lx + 6},{height} h6 V{fabricTop + 2} h-6" />
        <text x={lx + 18} y={(height + fabricTop) / 2} dy="-0.2em"><tspan class="big">~{fmtShare(1 - sewingShare)}</tspan></text>
        <text x={lx + 18} y={(height + fabricTop) / 2} dy="1.1em">{narrow ? "fabric" : "making the fabric"}</text>
        <path class="leader" d="M{lx + 3},{sewY + 1} L{lx + 16},{sewY - 14} h4" />
        <text class="sew" x={lx + 22} y={sewY - 14} dy="0.35em">~{fmtShare(sewingShare)} sewing{narrow ? "" : ` (${sewingGrams} g)`}</text>
      </g>
    {/snippet}
  </ChartFrame>
</div>

<p class="note-text">
  Sewing is the thin line on top of each bar. Carbonfact world averages, factory steps only (no fibre production, shipping or washing).
  <strong>Provisional:</strong> Carbonfact has since withdrawn its spinning, knitting and sewing values for correction, so the exact split may change.
</p>

{#if tip && tipBar && tipSeg}
  <Tooltip x={tip.x} y={tip.y} visible={true}>
    <div class="tt-head">{cap(tipBar.material)} T-shirt · {tipSeg.stage.label}</div>
    <div><strong>{fmtTwo(tipSeg.v)} kg</strong> CO₂e ({fmtShare(tipSeg.v / tipBar.total)} of {fmtTwo(tipBar.total)} kg)</div>
  </Tooltip>
{/if}

<details class="table">
  <summary>Show the numbers</summary>
  <table>
    <thead><tr><th>T-shirt ({grams} g)</th>{#each STAGES as s (s.key)}<th>{s.label}</th>{/each}<th>Total</th><th>Sewing share</th></tr></thead>
    <tbody>
      {#each bars as b (b.material)}
        <tr><td>{cap(b.material)}</td>{#each b.segs as s (s.stage.key)}<td>{fmtTwo(s.v)}</td>{/each}<td>{fmtTwo(b.total)}</td><td>{fmtShare(b.segs[3].v / b.total)}</td></tr>
      {/each}
    </tbody>
  </table>
  <p>kg CO₂e per T-shirt = Carbonfact kg CO₂e per kg of T-shirt × {kg} kg (median weight of the T-shirts in the Norway data).</p>
</details>

<style>
  .key { display: flex; flex-wrap: wrap; gap: 4px 16px; list-style: none; margin: 0 0 4px; padding: 0; font-size: var(--t-label); color: var(--muted); }
  .key li { display: flex; align-items: center; gap: 6px; cursor: default; transition: opacity 150ms; }
  .key li.dim { opacity: 0.35; }
  .sw { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }

  /* one hue, faint to strong in process order; sewing is the one ink-coloured step (dark in light mode, light in dark
     mode, so the note under the chart doesn't name its colour) */
  .s1 { fill: color-mix(in srgb, var(--series-2) 38%, var(--card)); background: color-mix(in srgb, var(--series-2) 38%, var(--card)); }
  .s2 { fill: color-mix(in srgb, var(--series-2) 68%, var(--card)); background: color-mix(in srgb, var(--series-2) 68%, var(--card)); }
  .s3 { fill: var(--series-2); background: var(--series-2); }
  .s4 { fill: var(--ink); background: var(--ink); }

  .seg {
    stroke: var(--card); stroke-width: 1; transform-box: fill-box; transform-origin: 50% 100%; transform: scaleY(0);
    transition: transform 520ms cubic-bezier(.2,.8,.3,1), opacity 150ms;
  }
  .seg.s4 { stroke: none; }
  .seg.on { transform: scaleY(1); }
  .seg.dim { opacity: 0.25; }
  .total { font-weight: 600; font-variant-numeric: tabular-nums; opacity: 0; transition: opacity 400ms; }
  .total.on { opacity: 1; }
  .mat { font-weight: 600; }
  .base { stroke: var(--axis); }

  .note { opacity: 0; transition: opacity 600ms 2000ms; }
  .note.on { opacity: 1; }
  .note text { fill: var(--ink); }
  .big { font-size: var(--t-title); font-weight: 600; fill: color-mix(in srgb, var(--series-2) 70%, var(--ink)); }
  .bracket, .leader { fill: none; stroke: var(--ink); stroke-width: 1.5; }
  .sew { font-weight: 600; }
  .note-text { margin: 8px 0 0; color: var(--faint); font-size: var(--t-label); }
  .tt-head { font-weight: 600; margin-bottom: 2px; }
  details p { margin: 8px 0 0; }

  @media (prefers-reduced-motion: reduce) { :global(html:not(.motion)) :is(.seg, .total, .note) { transition: none; } }
</style>
