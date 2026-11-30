<!-- Sketch 3 / storyboard frame 3: blends vs pure fibres (diverging arrows + bars). Data: Carbonfact, 1 kg woven fabric.
Top: one row per fabric, two panels (CO2, water scarcity). Arrow starts at the 100% cotton line; its LENGTH = % change
(linear scale, constant thickness), red = worse, green = better, gray dot = about the same (within ±2%).
A fabric within ±2% on both measures (95/5 stretch cotton) is named in the text, not charted. Figures are the pipeline's full
factory chain with material losses.
Right column: how common the fibre mix is in the Norway post-consumer data (circle area = garments counted).
Below, in a collapsed "totals" section: absolute footprint per kg of fabric, one bar per fabric in the same colours;
worse is also hatched.
Hovering any row or bar focuses that fabric everywhere; the tooltip breaks it down by factory step.
-->
<script lang="ts">
  import { scaleLinear, scaleBand, scaleSqrt, max } from "d3";
  import ChartFrame from "../ui/ChartFrame.svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import { fmtInt, fmtOne, fmtTwo, fmtPct } from "../../utils/format";
  import type { BlendRow, BlendStepRow } from "../../data/types";

  interface Props { data: BlendRow[]; steps: BlendStepRow[] }
  let { data, steps }: Props = $props();

  const uid = $props.id();
  const SAME = 2; // |% change| at or below this reads as "about the same": finer than world-average factors can resolve
  const bases = [
    { key: "cotton", fabric: "100% cotton" },
    { key: "polyester", fabric: "100% polyester" },
  ] as const;
  // Fixed, with no UI to change it: the story compares with 100% cotton. The data also holds the vs-polyester columns.
  const base: "cotton" | "polyester" = "cotton";

  // co2_pct / water_pct = % change against the chosen baseline.
  type Row = BlendRow & { co2_pct: number; water_pct: number };
  const rows: Row[] = $derived(data.map((d) => ({
    ...d,
    co2_pct: base === "cotton" ? d.co2_vs_cotton_pct : d.co2_vs_polyester_pct,
    water_pct: base === "cotton" ? d.water_vs_cotton_pct : d.water_vs_polyester_pct,
  })));
  const baseline = $derived(rows.find((d) => d.fabric === bases.find((b) => b.key === base)!.fabric) ?? rows[0]);
  // A fabric within ±SAME% on both measures would only be a dot at 0, so it is named in the text instead of charted.
  const isSimilar = (d: Row) => d.fabric !== baseline.fabric && Math.abs(d.co2_pct) <= SAME && Math.abs(d.water_pct) <= SAME;
  const similar = $derived(rows.filter(isSimilar));
  const shown = $derived(rows.filter((d) => !isSimilar(d)));
  const others = $derived(shown.filter((d) => d.fabric !== baseline.fabric));
  const charted = $derived([baseline, ...others]); // the baseline row gives the Norway counts their reference
  // "Worst" = largest combined % increase across both measures; it drives the headline.
  const score = (d: Row) => d.co2_pct + d.water_pct;
  const worst = $derived(others.reduce((a, b) => (score(b) > score(a) ? b : a)));
  const stepsOf = (fabric: string) => steps.filter((s) => s.fabric === fabric);
  const dyeBaths = (fabric: string) => stepsOf(fabric).filter((s) => s.step.includes("dyeing")).length;

  let hovered = $state<string | null>(null);
  let tip = $state({ x: 0, y: 0 });
  const hoveredRow = $derived(rows.find((d) => d.fabric === hovered));

  const panels = [
    { key: "co2_pct", title: "CO₂e", tint: "t-co2" },
    { key: "water_pct", title: "Water scarcity", tint: "t-water" },
  ] as const;
  const bars = [
    { key: "co2_kg", pct: "co2_pct", title: "CO₂e per kg", unit: "kg CO₂e", fmt: fmtOne, tint: "t-co2" },
    { key: "water_m3", pct: "water_pct", title: "Water scarcity per kg", unit: "m³ world-eq", fmt: fmtTwo, tint: "t-water" },
  ] as const;

  // tone: class and colour for a % change. split: break a fabric name at its first space into two axis-label lines.
  // The pointer handlers below make the tooltip follow the cursor.
  const tone = (v: number) => (Math.abs(v) <= SAME ? "same" : v > 0 ? "worse" : "better");
  const split = (name: string) => { const i = name.indexOf(" "); return i < 0 ? [name] : [name.slice(0, i), name.slice(i + 1)]; };
  const enter = (d: Row, e: PointerEvent) => { hovered = d.fabric; tip = { x: e.clientX, y: e.clientY }; };
  const move = (e: PointerEvent) => (tip = { x: e.clientX, y: e.clientY });
  const leave = () => (hovered = null);

  // Bar with 4px rounded top corners, anchored flat on the baseline.
  function bar(x: number, y: number, w: number, h: number, r = 4) {
    r = Math.min(r, h, w / 2);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }

  // Arrow from the zero line; its length is proportional to |% change| (linear scale), its thickness is constant.
  const HALF = 9; // half the arrowhead's width
  function arrow(x0: number, cy: number, len: number, dir: number) {
    const s = 3.5, w = HALF, neck = x0 + dir * Math.max(0, len - 13), tip = x0 + dir * len;
    return `M${x0},${cy - s}H${neck}V${cy - w}L${tip},${cy}L${neck},${cy + w}V${cy + s}H${x0}Z`;
  }
</script>

<p class="headline">
  <strong>{worst.fabric}</strong> is no middle ground. It has <strong>{fmtPct(worst.co2_pct)} CO₂e</strong>
  and <strong>{fmtPct(worst.water_pct)} water scarcity</strong> versus 100% cotton, and {fmtPct(worst.co2_vs_polyester_pct)} and
  {fmtPct(worst.water_vs_polyester_pct)} versus 100% polyester.
</p>
<p class="sub">
  The model dyes the blend {dyeBaths(worst.fabric) === 2 ? "in two baths" : `in ${dyeBaths(worst.fabric)} bath(s)`}, one for each fibre.
  {#if similar.length}
    {similar.map((d) => d.fabric).join(" and ")}{similar.every((d) => dyeBaths(d.fabric) === 1) ? ", dyed once," : ""}
    {similar.length > 1 ? "are" : "is"} within ±{SAME}% of {baseline.fabric} and not charted, so not every blend is worse.
  {/if}
  Factory steps only, per 1 kg of woven fabric: making the fibre is not included and could change the ranking.
</p>

<ul class="legend" aria-label="Legend">
  <li><svg width="30" height="14" aria-hidden="true"><path d={arrow(1, 7, 28, 1)} class="h-worse" /></svg>Worse</li>
  <li><svg width="30" height="14" aria-hidden="true"><path d={arrow(29, 7, 28, -1)} class="h-better" /></svg>Better</li>
  {#if charted.length}
    <li><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" class="h-same" /></svg>Baseline or same (±{SAME}%)</li>
  {/if}
  <li class="muted">Longer arrow = bigger change</li>
</ul>

<ChartFrame label="Diverging arrows: percent change in CO2e and water scarcity versus {baseline.fabric} for {others.map((d) => `${d.fabric} (CO2e ${fmtPct(d.co2_pct)}, water ${fmtPct(d.water_pct)})`).join('; ')}."
  height={64 + charted.length * 76 + 34} margin={{ top: 56, right: 4, bottom: 34, left: 0 }}>
  {#snippet children({ width, height })}
    {@const narrow = width < 560}
    {@const labelW = narrow ? 0 : 150}
    {@const countW = narrow ? 58 : 128}
    {@const gap = narrow ? 14 : 24}
    {@const shift = narrow ? 12 : 0}
    {@const panelW = (width - labelW - countW - gap * 2) / 2}
    {@const zero = panelW / 2}
    {@const lim = max(others, (d) => Math.max(Math.abs(d.co2_pct), Math.abs(d.water_pct))) || 1}
    {@const len = scaleLinear().domain([0, lim]).range([0, zero - (narrow ? 6 : 46)])}
    {@const row = scaleBand<string>().domain(charted.map((d) => d.fabric)).range([0, height]).paddingInner(0.12)}
    {@const rMax = Math.min(row.bandwidth() / 2 - 4, narrow ? 16 : 24)}
    {@const r = scaleSqrt().domain([0, max(rows, (d) => d.n_norway) || 1]).range([0, rMax])}
    {@const countX = labelW + panelW * 2 + gap * 2}

    <!-- row bands double as hit targets: hovering a fabric anywhere in its row focuses it -->
    {#each charted as d (d.fabric)}
      <rect class="band" class:on={hovered === d.fabric} x="0" y={row(d.fabric)} width={width} height={row.bandwidth()} rx="6"
        role="img" aria-label="{d.fabric}: CO2e {fmtPct(d.co2_pct)}, water scarcity {fmtPct(d.water_pct)} versus {baseline.fabric}"
        onpointerenter={(e) => enter(d, e)} onpointermove={move} onpointerleave={leave} />
      <text class="fabric" x={narrow ? 4 : 10} y={(row(d.fabric) ?? 0) + (narrow ? 14 : row.bandwidth() / 2)} dy={narrow ? null : "0.35em"}>{d.fabric}</text>
    {/each}

    {#each panels as p, pi (p.key)}
      {@const px = labelW + pi * (panelW + gap)}
      <g transform="translate({px},0)">
        <text class="panel-title {p.tint}" x={zero} y="-36" text-anchor="middle">{narrow ? (pi ? "Water" : "CO₂e") : p.title}</text>
        <text class="axis-label" x={zero - 5} y="-16" text-anchor="end">← less</text>
        <text class="axis-label" x={zero + 5} y="-16">more →</text>
        <line class="zero" x1={zero} x2={zero} y1="-6" y2={height} />

        {#each charted as d (d.fabric)}
          {@const v = d[p.key]}
          {@const cy = (row(d.fabric) ?? 0) + row.bandwidth() / 2 + shift}
          {@const dir = Math.sign(v)}
          {@const t = tone(v)}
          {@const L = len(Math.abs(v))}
          <g class="mark" class:dim={hovered && hovered !== d.fabric}>
            {#if t === "same"}
              <circle cx={zero} cy={cy} r="6" class="h-same" />
              <text class="val" x={zero + 10} y={cy} dy="0.35em">{fmtPct(v)}</text>
            {:else}
              <path d={arrow(zero, cy, L, dir)} class="arrow h-{t}" />
              {#if narrow}
                <text class="val" x={zero + (dir * L) / 2} y={cy - HALF - 5} text-anchor="middle">{fmtPct(v)}</text>
              {:else}
                <text class="val" x={zero + dir * (L + 6)} y={cy} dy="0.35em" text-anchor={dir > 0 ? "start" : "end"}>{fmtPct(v)}</text>
              {/if}
            {/if}
          </g>
        {/each}
      </g>
    {/each}
    <text class="axis-label" x={labelW + panelW / 2} y={height + 32} text-anchor="middle" style:display={narrow ? "none" : null}>0 = {baseline.fabric}</text>
    <text class="axis-label" x={labelW + panelW * 1.5 + gap} y={height + 32} text-anchor="middle" style:display={narrow ? "none" : null}>0 = {baseline.fabric}</text>

    <g transform="translate({countX},0)">
      <text class="panel-title" x={countW / 2} y="-36" text-anchor="middle">{narrow ? "Norway" : "Seen in Norway"}</text>
      <text class="axis-label" x={countW / 2} y="-16" text-anchor="middle">garments</text>
      {#each charted as d (d.fabric)}
        {@const cy = (row(d.fabric) ?? 0) + row.bandwidth() / 2 + shift}
        <g class="mark" class:dim={hovered && hovered !== d.fabric}>
          <circle cx={narrow ? countW / 2 : rMax + 4} cy={narrow ? cy - 8 : cy} r={r(d.n_norway)} class="count" />
          <text class="val" x={narrow ? countW / 2 : rMax * 2 + 14} y={narrow ? cy + rMax : cy} dy="0.35em" text-anchor={narrow ? "middle" : "start"}>{fmtInt(d.n_norway)}</text>
          {#if !d.fabric.startsWith("100%")}<text class="axis-label" x={narrow ? countW / 2 : rMax * 2 + 14} y={narrow ? cy + rMax : cy} dy="1.6em" text-anchor={narrow ? "middle" : "start"}>any ratio</text>{/if}
        </g>
      {/each}
    </g>
  {/snippet}
</ChartFrame>

<!-- details on demand (Shneiderman): the arrows carry the message; the absolute totals are one click away -->
<details class="more">
<summary>See the totals per kg of fabric</summary>
<div class="bars">
  {#each bars as b (b.key)}
    <figure>
      <figcaption class={b.tint}>{b.title} <span>({b.unit})</span></figcaption>
      <ChartFrame label="Bar chart of {b.title}: {shown.map((d) => `${d.fabric} ${b.fmt(d[b.key])} ${b.unit}`).join(', ')}." height={240} margin={{ top: 34, right: 8, bottom: 62, left: 44 }}>
        {#snippet children({ width, height })}
          {@const x = scaleBand<string>().domain(shown.map((d) => d.fabric)).range([0, width]).paddingInner(0.28).paddingOuter(0.1)}
          {@const y = scaleLinear().domain([0, (max(shown, (d) => d[b.key]) ?? 1) * 1.12]).nice().range([height, 0])}
          {#each y.ticks(4) as t (t)}
            <g class="tick" transform="translate(0,{y(t)})"><line x1="0" x2={width} /><text x="-8" dy="0.32em" text-anchor="end">{b.fmt(t)}</text></g>
          {/each}
          <line class="axis" x1="0" x2={width} y1={height} y2={height} />
          <line class="ref" x1="0" x2={width} y1={y(baseline[b.key])} y2={y(baseline[b.key])} />
          {#each shown as d (d.fabric)}
            {@const bx = x(d.fabric) ?? 0}
            {@const by = y(d[b.key])}
            {@const t = d.fabric === baseline.fabric ? "base" : tone(d[b.pct])}
            <g class="mark" class:dim={hovered && hovered !== d.fabric} role="img" aria-label="{d.fabric}: {b.fmt(d[b.key])} {b.unit}"
              onpointerenter={(e) => enter(d, e)} onpointermove={move} onpointerleave={leave}>
              <!-- hit area is the whole column, bigger than the bar -->
              <rect x={bx - 4} y="-30" width={x.bandwidth() + 8} height={height + 30} fill="transparent" />
              <path d={bar(bx, by, x.bandwidth(), height - by)} class="bar {t}" />
              {#if t === "worse"}<path d={bar(bx, by, x.bandwidth(), height - by)} fill="url(#{uid}-hatch)" class="hatch" />{/if}
              <text class="val" x={bx + x.bandwidth() / 2} y={by - 8} text-anchor="middle">{b.fmt(d[b.key])}</text>
              {#if d.fabric !== baseline.fabric}
                <text class="pct" x={bx + x.bandwidth() / 2} y={by - 22} text-anchor="middle">{fmtPct(d[b.pct])}</text>
              {/if}
              {#each width < 420 ? d.fabric.split(" ") : split(d.fabric) as l, i}
                <text class="axis-label" x={bx + x.bandwidth() / 2} y={height + 17 + i * 17} text-anchor="middle">{l}</text>
              {/each}
            </g>
          {/each}
        {/snippet}
      </ChartFrame>
    </figure>
  {/each}
</div>
<p class="note">
  <svg class="swatch" width="14" height="14" aria-hidden="true"><rect width="14" height="14" rx="3" fill="url(#{uid}-hatch)" /></svg><span class="n-worse">Worse</span>
  <svg class="swatch" width="14" height="14" aria-hidden="true"><rect width="14" height="14" rx="3" class="bar better" /></svg><span class="n-better">Better</span>
  <svg class="swatch" width="14" height="14" aria-hidden="true"><rect width="14" height="14" rx="3" class="bar base" /></svg>{baseline.fabric} (dashed line) or within ±{SAME}%.

</p>
</details>
<p class="note-text">
  Water scarcity weights each litre by how short of water the place using it is (m³ world-eq), so it differs from the litres in frame 1.
  Carbonfact v1.1.0 world averages with factory losses. Norway = garments with that shell fabric, knit and woven; the poly-cotton count is any
  mix, not only 65/35. <strong>Provisional:</strong> the two dye baths are a modelling assumption, and Carbonfact has since withdrawn its spinning values for correction.
</p>

<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <pattern id="{uid}-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="6" height="6" class="hatch-bg" />
      <line x1="0" y1="0" x2="0" y2="6" class="hatch-line" />
    </pattern>
  </defs>
</svg>

<Tooltip x={tip.x} y={tip.y} visible={!!hoveredRow}>
  {#if hoveredRow}
    {@const d = hoveredRow}
    <div class="tt-head">{d.fabric}</div>
    <div><strong>{fmtOne(d.co2_kg)}</strong> kg CO₂e per kg {#if d.fabric !== baseline.fabric}<span class="tt-dim">({fmtPct(d.co2_pct)})</span>{/if}</div>
    <div><strong>{fmtTwo(d.water_m3)}</strong> m³ water scarcity {#if d.fabric !== baseline.fabric}<span class="tt-dim">({fmtPct(d.water_pct)})</span>{/if}</div>
    <table class="tt-steps"><tbody>
      {#each stepsOf(d.fabric) as s (s.step)}
        <tr><td>{s.step}</td><td>{fmtOne(s.co2_kg)} kg</td></tr>
      {/each}
    </tbody></table>
    <div class="tt-dim">{fmtInt(d.n_norway)} garments in the Norway data with this fibre mix{d.fabric.startsWith("100%") ? "" : " (any ratio)"}</div>
  {/if}
</Tooltip>

<details class="table">
  <summary>Show the numbers</summary>
  <table>
    <thead><tr><th>Fabric</th><th>CO₂e (kg/kg)</th><th>vs {baseline.fabric}</th><th>Water scarcity (m³/kg)</th><th>vs {baseline.fabric}</th><th>Norway garments (blends: any ratio)</th></tr></thead>
    <tbody>
      {#each rows as d (d.fabric)}
        <tr><td>{d.fabric}</td><td>{fmtTwo(d.co2_kg)}</td><td>{fmtPct(d.co2_pct)}</td><td>{fmtTwo(d.water_m3)}</td><td>{fmtPct(d.water_pct)}</td><td>{fmtInt(d.n_norway)}</td></tr>
      {/each}
    </tbody>
  </table>
</details>

<style>
  .legend { display: flex; flex-wrap: wrap; gap: 6px 18px; list-style: none; margin: 0 0 4px; padding: 0; font-size: var(--t-label); color: var(--muted); }
  .legend li { display: flex; align-items: center; gap: 6px; }
  .legend .muted { color: var(--faint); }
  .legend li:nth-child(1) { color: color-mix(in srgb, var(--worse) 70%, var(--ink)); font-weight: 600; }
  .legend li:nth-child(2) { color: color-mix(in srgb, var(--better) 70%, var(--ink)); font-weight: 600; }
  .n-worse { color: color-mix(in srgb, var(--worse) 70%, var(--ink)); font-weight: 600; }
  .n-better { color: color-mix(in srgb, var(--better) 70%, var(--ink)); font-weight: 600; }
  .t-co2 { fill: color-mix(in srgb, var(--series-2) 60%, var(--ink)); color: color-mix(in srgb, var(--series-2) 60%, var(--ink)); }
  .t-water { fill: color-mix(in srgb, var(--water) 65%, var(--ink)); color: color-mix(in srgb, var(--water) 65%, var(--ink)); }

  .band { fill: transparent; transition: fill 150ms; }
  .band.on { fill: var(--wash); }
  /* the halo keeps the zero line from striking through the names that sit on it */
  .fabric { font-weight: 600; pointer-events: none; paint-order: stroke; stroke: var(--card); stroke-width: 5px; stroke-linejoin: round; }
  .panel-title { font-weight: 600; }
  .zero { stroke: var(--muted); stroke-width: 1.5; }
  .axis { stroke: var(--axis); }

  .mark { transition: opacity 150ms; pointer-events: none; }
  .bars .mark { pointer-events: auto; }
  .mark.dim { opacity: 0.3; }
  .mark path, .mark circle, .mark text { transition: x 400ms ease, cx 400ms ease, d 400ms ease; }
  .arrow { stroke-width: 1.5; stroke-linejoin: round; }
  .h-worse { fill: var(--worse); stroke: var(--worse); }
  .h-better { fill: var(--better); stroke: var(--better); }
  .h-same { fill: var(--same); stroke: var(--card); stroke-width: 2; }
  .val { font-weight: 600; font-variant-numeric: tabular-nums; }
  .count { fill: var(--bar); stroke: var(--card); stroke-width: 2; }

  .note-text { margin: 12px 0 0; color: var(--faint); font-size: var(--t-label); }
  .more { margin-top: 16px; }
  .more summary { cursor: pointer; font-size: var(--t-label); color: var(--muted); font-weight: 600; }
  .bars { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px 24px; margin-top: 20px; }
  @media (min-width: 640px) { .bars { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  figure { margin: 0; }
  figcaption { font-size: var(--t-label); font-weight: 600; }
  figcaption span { font-weight: 400; color: var(--muted); }
  .bar { fill: var(--bar); }
  .bar.base { fill: var(--faint); }
  .bar.worse { fill: var(--worse); }
  .bar.better { fill: var(--better); }
  .bar.same { fill: var(--same); }
  .hatch { pointer-events: none; }
  .hatch-bg { fill: var(--worse); }
  .hatch-line { stroke: var(--card); stroke-width: 2; opacity: 0.55; }
  .ref { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 4 3; }
  .pct { fill: var(--muted); font-variant-numeric: tabular-nums; }

  .swatch { vertical-align: -2px; margin: 0 4px 0 6px; }
  .tt-head { font-weight: 600; margin-bottom: 4px; }
  .tt-dim { opacity: 0.75; }
  .tt-steps { border-collapse: collapse; margin: 4px 0; width: 100%; }
  .tt-steps td { padding: 0 0 0 0; opacity: 0.85; }
  .tt-steps td:last-child { text-align: right; padding-left: 12px; }

  @media (prefers-reduced-motion: reduce) { .mark path, .mark circle, .mark text { transition: none; } }
</style>
