<!-- Storyboard frame 8, "The so what" (the aha). Follows the storyboard sketch in three beats:
  1. "Much of a garment's footprint is fixed before purchase…": a T-shirt and its receipt (water, factory carbon), stamped
     PAID before the first wear.
  2. "…and most discarded clothes are still wearable": a bin with a shirt in it and the wearable share from frame 7.
  3. The message band: wear and keep each piece longer; every extra wear carries a smaller share of the total.
When the frame scrolls into view the receipt prints out of its slot, the stamp lands, then the share counts up.
Numbers come from facts.json: the same receipt values as frames 1, 2 and 9 and the same share as frame 7. -->
<script lang="ts">
  import { onDestroy } from "svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtInt, fmtTwo, fmtShare } from "../../utils/format";
  import type { Facts } from "../../data/types";

  interface Props { facts: Facts }
  let { facts }: Props = $props();

  const wearable = $derived(Math.round(facts.waste_wearable_share * 100));
  let shown = $state(reducedMotion());
  let count = $state(0); // set when the frame comes into view
  let raf = 0, timer: ReturnType<typeof setTimeout> | undefined;
  onDestroy(() => { cancelAnimationFrame(raf); clearTimeout(timer); });

  function play() {
    if (reducedMotion()) { shown = true; count = wearable; return; }
    shown = true;
    // count up once the receipt has printed and been stamped (2100 ms follows the CSS timings below: keep them in step)
    timer = setTimeout(() => {
      const t0 = performance.now(), dur = 1100;
      const tick = (t: number) => {
        const k = Math.min(1, (t - t0) / dur);
        count = Math.round(wearable * (1 - Math.pow(1 - k, 3)));
        if (k < 1) raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    }, 2100);
  }
</script>

<div class="sowhat" class:on={shown} use:inview={{ enter: play, threshold: 0.3 }}>
  <!-- beat 1 -->
  <p class="claim">Much of a garment's footprint is fixed <em>before purchase</em>…</p>
  <div class="beat1">
    <svg class="tee" viewBox="0 0 200 222" aria-hidden="true">
      <path d="M62,12 L84,4 Q100,22 116,4 L138,12 L192,46 L170,84 L150,72 L150,214 L50,214 L50,72 L30,84 L8,46 Z" />
      <!-- the price tag the receipt belongs to -->
      <g class="tag"><path d="M150 96 L176 92 L184 104 L176 116 L150 112 Z" /><circle cx="156" cy="104" r="3" /></g>
    </svg>
    <div class="printer">
      <div class="slot" aria-hidden="true"></div>
      <div class="paper-clip">
        <div class="receipt" aria-label="Receipt for one cotton T-shirt: {fmtInt(facts.tshirt_water_litres)} litres of water, {fmtTwo(facts.tshirt_factory_co2_kg)} kg CO2e factory carbon, paid before the first wear">
          <p class="r-title">Receipt<span>1 cotton T-shirt ({Math.round(facts.tshirt_weight_kg * 1000)} g)</span></p>
          <dl>
            <div><dt>Water</dt><dd>{fmtInt(facts.tshirt_water_litres)} L</dd></div>
            <div><dt>Factory carbon</dt><dd>{fmtTwo(facts.tshirt_factory_co2_kg)} kg CO₂e</dd></div>
          </dl>
          <p class="paid"><span class="stamp">PAID</span><span class="when">before the first wear</span></p>
        </div>
      </div>
    </div>
  </div>

  <!-- beat 2 -->
  <p class="claim">…and most discarded clothes are <em>still wearable</em></p>
  <div class="beat2">
    <svg class="bin" viewBox="0 0 64 64" aria-hidden="true">
      <path class="shirt" d="M22 14 L28 11 Q32 16 36 11 L42 14 L50 22 L45 28 L42 26 L42 34 L22 34 L22 26 L19 28 L14 22 Z" />
      <path class="can" d="M12 30 H52 L48 60 H16 Z" />
      <path class="lid" d="M9 26 H55 V31 H9 Z" />
      <path class="ribs" d="M24 36 V56 M32 36 V56 M40 36 V56" />
    </svg>
    <p class="share"><span class="big">{count}%</span>
      <span class="of">of the graded garments in Norway's “textile waste, not for reuse” stream could still be worn.
        <a href="#f7">See frame 7</a></span>
    </p>
  </div>

  <!-- beat 3: the message -->
  <div class="band">
    <p class="so">So, wear and keep each piece longer.</p>
    <p>Every extra wear makes each wear carry a smaller share of that fixed footprint. <a href="#wear">See frame 9</a></p>
  </div>
</div>

<p class="note">
  Water is mostly for growing the cotton (Mekonnen &amp; Hoekstra 2011). Carbon is factory steps only and provisional
  (frame 2). Washing and drying add more and aren't counted. {fmtShare(facts.waste_looks_new_share)} of the same
  textile waste looked new.
</p>

<style>
  .sowhat { display: grid; gap: 4px; }
  .claim { margin: 8px 0 4px; font-size: var(--t-title); font-weight: 600; line-height: 1.3; }
  .claim em { font-style: normal; color: var(--worse); }

  /* beat 1: tee + printer */
  .beat1 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr); gap: 16px; align-items: start; max-width: 620px; }
  @media (max-width: 520px) { .beat1 { grid-template-columns: minmax(0, 1fr); } .beat1 .tee { max-width: 120px; margin-top: 0; } }
  .tee { width: 100%; max-width: 220px; justify-self: center; margin-top: 18px; }
  .tee > path { fill: var(--card); stroke: var(--ink); stroke-width: 3; stroke-linejoin: round; }
  .tag path { fill: var(--card); stroke: var(--worse); stroke-width: 2.5; stroke-linejoin: round; }
  .tag circle { fill: var(--worse); }
  .tag { transform-origin: 150px 104px; }
  .on .tag { animation: swing 1.4s 0.2s ease-in-out; }
  @keyframes swing { 25% { transform: rotate(-10deg); } 60% { transform: rotate(6deg); } }

  .printer { position: relative; max-width: 300px; width: 100%; justify-self: center; }
  .slot { height: 10px; border-radius: 5px; background: var(--ink); margin: 0 -8px; position: relative; z-index: 1; }
  .paper-clip { overflow: hidden; margin-top: -4px; }
  .receipt {
    background: var(--card); border: 1px solid var(--rule); border-top: none; padding: 18px 20px 26px;
    font-variant-numeric: tabular-nums; /* one font across the site */
    mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) bottom / 16px 51% repeat-x, linear-gradient(#000 0 0) top / 100% 50% no-repeat;
    transform: translateY(-101%); transition: transform 1.3s steps(14, end);
  }
  .on .receipt { transform: none; }
  .r-title { margin: 0 0 10px; text-align: center; font-weight: 600; border-bottom: 1px dashed var(--rule); padding-bottom: 10px; }
  .r-title span { display: block; font-weight: 400; color: var(--muted); font-size: var(--t-label); }
  .receipt dl { margin: 0; }
  .receipt dl div { display: flex; justify-content: space-between; gap: 12px; padding: 4px 0; }
  .receipt dt { color: var(--muted); }
  .receipt dd { margin: 0; font-weight: 600; color: var(--acc-1); white-space: nowrap; }
  /* The stamp is tilted 8°, which layout ignores: a tilted box reaches about sin(8°) x half its width (~0.3em here)
     above and below its upright box. The em margins reserve that room, so it scales with the font on any screen and
     "PAID" never sits on "before the first wear". Stacked as a column so the two lines can't share a line box. */
  .paid { margin: 14px 0 0; text-align: center; border-top: 1px dashed var(--rule); padding-top: 12px; display: flex; flex-direction: column; align-items: center; }
  .stamp {
    display: inline-block; color: var(--worse); font-weight: 600; font-size: var(--t-title); letter-spacing: 0.2em;
    border: 3px solid var(--worse); border-radius: 6px; padding: 2px 10px 2px 14px;
    /* Keep tilt and scale together in transform: the production CSS minifier folds a separate `scale` into transform,
       so animating `scale` back to 1 would leave the stamp at 1.8x, covering the text under it. */
    margin: 0.45em 0; opacity: 0; transform: rotate(-8deg) scale(1.8);
  }
  .on .stamp { animation: stamp 380ms 1.5s cubic-bezier(.5,0,.6,1.4) forwards; }
  @keyframes stamp { to { opacity: 1; transform: rotate(-8deg) scale(1); } }
  .when { display: block; margin-top: 4px; color: color-mix(in srgb, var(--worse) 75%, var(--ink)); } /* small text: deepened red reads in both modes */

  /* beat 2: bin + share */
  .beat2 { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
  .bin { width: 72px; height: 72px; flex: none; }
  .bin .can, .bin .lid { fill: var(--card); stroke: var(--bin); stroke-width: 2.5; stroke-linejoin: round; }
  .bin .ribs { stroke: var(--bin); stroke-width: 1.5; opacity: 0.4; }
  .bin .shirt { fill: var(--grade-4); stroke: var(--card); stroke-width: 1.5; stroke-linejoin: round; transform: translateY(-20px); opacity: 0; }
  .on .bin .shirt { animation: drop 600ms 1.9s cubic-bezier(.5,0,.7,1.3) forwards; }
  @keyframes drop { to { transform: none; opacity: 1; } }
  .share { margin: 0; display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; flex: 1; min-width: 220px; }
  .big { font-size: var(--t-display); font-weight: 600; color: var(--worse); font-variant-numeric: tabular-nums; line-height: 1; min-width: 3ch; }
  .of { flex: 1; min-width: 200px; color: var(--muted); }
  .of a, .band a { color: var(--faint); font-size: var(--t-label); white-space: nowrap; }

  /* beat 3 */
  .band { margin-top: 16px; padding: 14px 16px; border-top: 3px solid var(--worse); background: color-mix(in srgb, var(--worse) 7%, var(--card)); border-radius: 0 0 8px 8px; }
  .band p { margin: 0; }
  .band .so { font-size: var(--t-title); font-weight: 600; color: color-mix(in srgb, var(--worse) 75%, var(--ink)); margin-bottom: 4px; }
  .note { margin: 12px 0 0; color: var(--faint); font-size: var(--t-label); }

  @media (prefers-reduced-motion: reduce) {
    :global(html:not(.motion)) .receipt { transition: none; }
    :global(html:not(.motion)) :is(.stamp, .bin .shirt) { animation: none; opacity: 1; transform: none; }
    :global(html:not(.motion)) .stamp { transform: rotate(-8deg); }
    :global(html:not(.motion)) .tag { animation: none; }
  }
</style>
