<!-- Storyboard frame 9, novel view: "Wear it longer".
The garment is the chart. A T-shirt silhouette is cut into N horizontal slices, one per wear; the highlighted slice is
the share of the T-shirt's fixed footprint that a single wear carries. Changing N (slider, presets, or dragging along the
per-wear curve, or -1 / +1) re-slices the shirt and updates the per-wear numbers, so "every extra wear makes each wear cheaper"
is something you do rather than read. It starts at 1 wear, a solid red shirt; the colour moves to green as wears go up
(on a log scale, because the early wears change the per-wear footprint the most).
Numbers: factory CO2e of one cotton T-shirt (Carbonfact chain with material losses x median Norway T-shirt weight) and its
water (Water Footprint Network, 10,000 L per kg of cotton fabric x the same weight); reference point: 7 wears (Barnardo's survey
of UK women, 2015). Production only: washing is not included.
-->
<script lang="ts">
  import { scaleLinear, scaleLog, scaleBand, line, range, pointer, type ScaleLinear } from "d3";
  import ChartFrame from "../ui/ChartFrame.svelte";
  import { fmtInt, fmtOne, fmtTwo, fmtShare } from "../../utils/format";
  import type { Facts } from "../../data/types";

  interface Props { facts: Facts }
  let { facts }: Props = $props();

  const uid = $props.id();
  // MAX = upper end of the stepper, slider and curve.
  const MAX = 100;
  const co2g = $derived(facts.tshirt_factory_co2_kg * 1000);
  const water = $derived(facts.tshirt_water_litres);
  let wears = $state(1);
  /** Change the selected wear count by d, kept between 1 and MAX. */
  const step = (d: number) => { wears = Math.max(1, Math.min(MAX, wears + d)); };
  // 0% = red (1 wear), 100% = green (MAX wears)
  const green = (n: number) => `color-mix(in oklch, var(--better) ${Math.round((Math.log(n) / Math.log(MAX)) * 100)}%, var(--worse))`;

  const ref = $derived(facts.wears_reference);
  // Preset buttons: the survey reference and twice that, then two example wear counts.
  const presets = $derived([
    { n: ref, label: `${ref} wears`, note: "UK survey, 2015" },
    { n: ref * 2, label: `${ref * 2} wears`, note: "twice as often" },
    { n: 52, label: "52 wears", note: "e.g. weekly for a year" },
    { n: 100, label: "100 wears", note: "e.g. weekly for two years" },
  ]);
  const perCo2 = $derived(co2g / wears);
  const perWater = $derived(water / wears);
  const vsRef = $derived(1 - ref / wears); // saving per wear vs the reference

  // T-shirt silhouette in a 200 x 220 box
  const SHIRT = "M62,12 L84,4 Q100,22 116,4 L138,12 L192,46 L170,84 L150,72 L150,214 L50,214 L50,72 L30,84 L8,46 Z";
  const TOP = 4, BOTTOM = 214;
  const slices = $derived(scaleBand<number>().domain(range(wears)).range([TOP, BOTTOM]).paddingInner(wears === 1 ? 0 : wears > 40 ? 0.35 : 0.18)); // 1 wear: no gaps, a solid shirt

  /** Press or drag on the curve to select the nearest wear count (hovering alone does nothing). */
  function setFromCurve(e: PointerEvent & { currentTarget: SVGRectElement }, x: ScaleLinear<number, number>) {
    if (e.type === "pointermove" && e.buttons !== 1) return;
    const n = Math.round(x.invert(pointer(e, e.currentTarget)[0]));
    step(n - wears);
  }
</script>

<p class="headline">
  Wear it {ref} times instead of once, and the footprint per wear drops <strong>{fmtShare(1 - 1 / ref)}</strong>. The first few wears matter most.
</p>
<p class="sub">
  Before its first wear, a {fmtInt(facts.tshirt_weight_kg * 1000)} g cotton T-shirt already carries <strong class="c-co2">{fmtTwo(facts.tshirt_factory_co2_kg)} kg of factory CO₂e</strong>
  and a <strong class="c-water">{fmtInt(water)} L water footprint</strong>, mostly from growing the cotton.
  These production-only figures leave out washing and the carbon from growing that cotton.
</p>

<div class="wear-tone" style:--wear={green(wears)}>
<div class="stage">
  <figure class="shirt">
    <svg viewBox="0 0 200 222" role="img" aria-label="T-shirt cut into {wears} slices, one per wear; one slice highlighted.">
      <defs><clipPath id="{uid}-clip"><path d={SHIRT} /></clipPath></defs>
      <path d={SHIRT} class="shirt-bg" />
      <g clip-path="url(#{uid}-clip)">
        {#each range(wears) as i (i)}
          <rect x="0" width="200" y={slices(i)} height={slices.bandwidth()} class="slice" class:this={i === wears - 1} />
        {/each}
      </g>
      <path d={SHIRT} class="shirt-outline" />
    </svg>
    <figcaption><span class="chip"></span> = one wear's share ({wears > 10 ? fmtOne(100 / wears) : fmtInt(100 / wears)}%)</figcaption>
  </figure>

  <div class="numbers">
    <div class="stepper">
      <button onclick={() => step(-1)} disabled={wears <= 1} aria-label="One wear fewer">−1</button>
      <p class="wears" aria-live="polite"><strong>{wears}</strong> {wears === 1 ? "wear" : "wears"}</p>
      <button onclick={() => step(1)} disabled={wears >= MAX} aria-label="One wear more">+1</button>
    </div>
    <dl>
      <div><dt class="c-co2">Factory CO₂e per wear</dt><dd><strong class="c-co2">{perCo2 >= 100 ? fmtInt(perCo2) : fmtOne(perCo2)}</strong> g</dd></div>
      <div><dt class="c-water">Water footprint per wear</dt><dd><strong class="c-water">{perWater >= 100 ? fmtInt(perWater) : fmtOne(perWater)}</strong> L</dd></div>
    </dl>
    <p class="compare">
      {#if wears > ref}
        <strong>{Math.round(vsRef * 100)}% less</strong> per wear than at {ref} wears.
      {:else if wears < ref}
        <strong>{wears === 1 ? `${ref}×` : `${fmtOne(ref / wears)}×`} as much</strong> per wear as at {ref} wears.
      {:else}
        UK women in a 2015 survey wore the average purchase at most {ref} times.
      {/if}
    </p>
    <label class="slider">
      <span>How many wears?</span>
      <input type="range" min="1" max={MAX} bind:value={wears} aria-valuetext="{wears} wears, {fmtInt(perCo2)} grams CO2e per wear" />
    </label>
    <div class="presets">
      {#each presets as p (p.n)}
        <button class:on={wears === p.n} onclick={() => (wears = p.n)}><strong>{p.label}</strong><span>{p.note}</span></button>
      {/each}
    </div>
  </div>
</div>

<div class="curve">
  <p class="curve-title">Factory CO₂e per wear (g, log scale). Drag the curve. Water falls the same way.</p>
  <ChartFrame label="Curve of grams of CO2e per wear against number of wears, on a log scale; it falls steeply over the first 20 wears." height={180} margin={{ top: 16, right: 16, bottom: 28, left: 44 }}>
    {#snippet children({ width, height })}
      {@const x = scaleLinear().domain([1, MAX]).range([0, width])}
      {@const y = scaleLog().domain([co2g / MAX, co2g]).range([height, 0])}
      {@const path = line<number>().x((n) => x(n)).y((n) => y(co2g / n))(range(1, MAX + 1)) ?? ""}
      <defs>
        <linearGradient id="{uid}-tone" gradientUnits="userSpaceOnUse" x1="0" x2={width} y1="0" y2="0">
          {#each [1, 2, 4, 7, 15, 30, 52, 100] as n (n)}<stop offset={(n - 1) / (MAX - 1)} style:stop-color={green(n)} />{/each}
        </linearGradient>
      </defs>
      {#each [10, 100, 1000].filter((t) => t >= co2g / MAX && t <= co2g) as t (t)}
        <g class="tick" transform="translate(0,{y(t)})"><line x1="0" x2={width} /><text x="-8" dy="0.32em" text-anchor="end">{fmtInt(t)}</text></g>
      {/each}
      {#each width < 420 ? [1, 25, 50, 100] : [1, 25, 50, 75, 100] as t (t)}
        <text class="axis-label" x={x(t)} y={height + 18} text-anchor={t === 100 ? "end" : "middle"}>{t === 100 ? "100 wears" : t}</text>
      {/each}
      <path d={path} class="curve-line" stroke="url(#{uid}-tone)" />
      {#each [ref * 2, ref] as n (n)}
        <line class="ref" x1={x(n)} x2={x(n)} y1={y(co2g / n)} y2={height} />
        <text class="ref-label" x={x(n) + 4} y={height - (n === ref ? 4 : 22)}>{n === ref ? `${ref} wears` : "twice that"}</text>
      {/each}
      <line class="now-line" x1={x(wears)} x2={x(wears)} y1="0" y2={height} />
      <circle class="now" cx={x(wears)} cy={y(perCo2)} r="7" />
      <text class="now-label" x={x(wears) + (x(wears) > width - 90 ? -10 : 10)} y={y(perCo2) < 16 ? y(perCo2) + 4 : y(perCo2) - 10} text-anchor={x(wears) > width - 90 ? "end" : "start"}>{fmtInt(perCo2)} g</text>
      <rect class="hit" width={width} height={height} role="presentation"
        onpointerdown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); setFromCurve(e, x); }}
        onpointermove={(e) => setFromCurve(e, x)} />
    {/snippet}
  </ChartFrame>
</div>
</div>

<style>
  .stage { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; align-items: center; }
  @media (min-width: 680px) { .stage { grid-template-columns: minmax(200px, 5fr) minmax(0, 7fr); } }

  .shirt { margin: 0; text-align: center; }
  .shirt svg { width: min(100%, 300px); height: auto; display: block; margin: 0 auto; }
  .shirt-bg { fill: var(--wash); }
  .shirt-outline { fill: none; stroke: var(--ink); stroke-width: 2; stroke-linejoin: round; }
  .slice { fill: color-mix(in srgb, var(--wear) 30%, var(--card)); transition: y 350ms ease, height 350ms ease, fill 350ms ease; }
  .slice.this { fill: var(--wear); }
  figcaption { font-size: var(--t-label); font-weight: 600; color: color-mix(in oklch, var(--wear) 70%, var(--ink)); margin-top: 6px; }
  .chip { display: inline-block; width: 18px; height: 8px; border-radius: 2px; background: var(--wear); vertical-align: 0; }

  .numbers { min-width: 0; }
  .wears { margin: 0; font-size: var(--t-body); color: var(--muted); }
  .wears strong { font-size: var(--t-display); color: var(--ink); font-variant-numeric: tabular-nums; margin-right: 4px; }
  dl { display: flex; gap: 28px; margin: 4px 0 8px; flex-wrap: wrap; }
  dt { font-size: var(--t-label); color: var(--muted); }
  dd { margin: 0; font-size: var(--t-body); color: var(--muted); }
  dd strong { font-size: var(--t-title); color: var(--ink); font-variant-numeric: tabular-nums; }
  .compare { margin: 0 0 14px; font-size: var(--t-body); }

  .slider { display: grid; gap: 6px; font-size: var(--t-body); color: var(--muted); }
  .slider input { width: 100%; accent-color: var(--wear); }
  .presets { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; margin-top: 12px; }
  .presets button {
    display: grid; gap: 2px; text-align: left; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--rule);
    background: var(--card); color: var(--ink); font: inherit; font-size: var(--t-body); cursor: pointer;
  }
  .presets button span { color: var(--muted); font-size: var(--t-label); }
  .presets button.on { border-color: var(--wear); box-shadow: inset 0 0 0 1px var(--wear); }
  .stepper { display: flex; align-items: center; gap: 12px; }
  .stepper .wears { min-width: 7.5ch; text-align: center; font-size: var(--t-body); }
  .stepper button {
    min-width: 48px; height: 40px; border-radius: 8px; border: 2px solid var(--wear); background: var(--card); color: var(--ink);
    font: inherit; font-weight: 600; cursor: pointer; font-variant-numeric: tabular-nums;
  }
  .stepper button:hover:not(:disabled) { background: color-mix(in srgb, var(--wear) 14%, var(--card)); }
  .stepper button:disabled { opacity: 0.4; cursor: default; }
  .stepper button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 2px; }
  .presets button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }

  .curve { margin-top: 18px; }
  .curve-title { margin: 0; font-size: var(--t-label); font-weight: 600; color: color-mix(in srgb, var(--series-2) 60%, var(--ink)); }
  .c-co2 { color: color-mix(in srgb, var(--series-2) 60%, var(--ink)) !important; }
  .c-water { color: color-mix(in srgb, var(--water) 65%, var(--ink)) !important; }
  .curve-line { fill: none; stroke-width: 3; }
  .ref { stroke: var(--faint); stroke-dasharray: 3 3; }
  .ref-label { fill: var(--faint); }
  .now-line { stroke: var(--wear); stroke-width: 1; opacity: 0.4; }
  .now { fill: var(--wear); stroke: var(--card); stroke-width: 2; }
  .now-label { font-weight: 600; font-variant-numeric: tabular-nums; }
  .hit { fill: transparent; cursor: ew-resize; touch-action: none; }

  @media (prefers-reduced-motion: reduce) { .slice { transition: none; } }
</style>
