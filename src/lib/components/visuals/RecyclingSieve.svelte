<!-- Storyboard frame 6, "Is recycling the fix?". Data: Norway post-consumer garments with known fibre and layer counts,
filtered in order by what fibre-to-fibre recycling needs (recycling_funnel.csv). `left_of100` = garments still in, out
of 100 (largest remainder over the garments each sieve removes, so the counts add up).
100 garments sit in the top sieve. Each sieve shakes, keeps back the garments that fail its test (they turn grey and
stay in that sieve) and lets the rest fall to the next, narrower one; the ones that pass all four land in the
recycling tray and turn green. Which garments fail is shuffled with a fixed seed, so they drop from all over the sieve
the way a real sieve works; the counts are the data. Plays when scrolled into view; Replay or press a sieve to stop there. -->
<script lang="ts">
  import { onDestroy } from "svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtInt, fmtOne } from "../../utils/format";
  import type { Facts, FunnelRow } from "../../data/types";

  interface Props { data: FunnelRow[]; facts: Facts }
  let { data, facts }: Props = $props();

  // the question each sieve asks, and what it catches (same order as the pipeline's filters)
  const SIEVES = [
    { q: "One fibre only?", caught: "blends", why: "Mixed fibres can't be separated again." },
    { q: "One layer?", caught: "lined or padded", why: "Linings and padding are a second material." },
    { q: "No zips, buttons, rivets or velcro?", caught: "hard parts", why: "Metal and plastic parts must come off before shredding." },
    { q: "No sequins, membranes or big prints?", caught: "coated or decorated", why: "They can contaminate the recycled fibre. Also pearls, reflectors and all-over prints." },
  ];
  const TEE = "M8 3 4.5 4.5 1.5 9 4.5 10.8 6 9.6V21h12V9.6l1.5 1.2L22.5 9 19.5 4.5 16 3c-1.6 2.2-6.4 2.2-8 0Z";

  const left = $derived(data.map((d) => d.left_of100)); // [100, 50, 46, 30, 22]
  const removed = $derived(SIEVES.map((_, k) => left[k] - left[k + 1]));
  const N = $derived(left[0] ?? 100);

  // which sieve each garment fails at (1-4), or 5 = passes all; spread over the pile with a fixed seed
  function mulberry32(a: number) {
    return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const fails = $derived.by(() => {
    const out: number[] = new Array(N).fill(5);
    const order = Array.from({ length: N }, (_, i) => i);
    const rnd = mulberry32(62);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    let p = 0;
    removed.forEach((n, k) => { for (let j = 0; j < n; j++) out[order[p++]] = k + 1; });
    return out;
  });

  // ---------------------------------------------------------------- layout
  let W = $state(640);
  const wide = $derived(W >= 860);
  const COLS = [20, 14, 14, 12, 11]; // narrower each level, like the sketch's shrinking sieves
  const c = $derived(Math.min(wide ? 18 : 15, (W - 8) / 21));
  const bands = $derived.by(() => {
    let y = wide ? 8 : 4;
    return COLS.map((cols, k) => {
      const occ = left[k] ?? 0;
      const rows = Math.max(1, Math.ceil(occ / cols));
      const top = y + (wide ? 0 : 20);
      const base = top + rows * c;
      y = base + c * (wide ? 1.9 : 1.6) + (wide ? 0 : 8);
      return { k, cols, rows, top, base, w: cols * c + c * 0.8 };
    });
  });
  const H = $derived(bands[4].base + c * 1.2);
  const cx = $derived(wide ? Math.min(W / 2, W - 250 - bands[0].w / 2) : W / 2);

  let step = $state(0);     // sieves done: 0..4
  let shaking = $state(0);  // the sieve that is shaking now (1-4), 0 = none
  const bandOf = (i: number) => (fails[i] <= step ? fails[i] - 1 : step);
  // slot of each garment inside its band: fill rows from the bottom, in id order
  const pos = $derived.by(() => {
    const per: number[][] = bands.map(() => []);
    for (let i = 0; i < N; i++) per[bandOf(i)].push(i);
    const out: { x: number; y: number; band: number }[] = new Array(N);
    per.forEach((ids, b) => {
      const B = bands[b];
      ids.forEach((id, j) => {
        const row = Math.floor(j / B.cols), col = j % B.cols;
        const inRow = Math.min(B.cols, ids.length - row * B.cols);
        out[id] = { x: cx + (col - (inRow - 1) / 2) * c, y: B.base - (row + 0.5) * c, band: b };
      });
    });
    return out;
  });

  // ---------------------------------------------------------------- playback
  let timers: ReturnType<typeof setTimeout>[] = [];
  const later = (t: number, fn: () => void) => timers.push(setTimeout(fn, t));
  onDestroy(() => timers.forEach(clearTimeout));
  function goTo(target: number) {
    timers.forEach(clearTimeout); timers = []; shaking = 0;
    if (reducedMotion()) { step = target; return; }
    if (target < step) step = 0;
    let t = 300;
    for (let s = step + 1; s <= target; s++) {
      const k = s;
      later(t, () => (shaking = k));
      later(t + 650, () => { shaking = 0; step = k; });
      t += 1700;
    }
  }
  const replay = () => { timers.forEach(clearTimeout); timers = []; step = 0; shaking = 0; later(50, () => goTo(4)); };

  let tip = $state<{ x: number; y: number; k: number } | null>(null);
</script>

<p class="headline">
  Only <strong>{left[4]} in 100</strong> sampled garments are simple enough to recycle into new fibre.
</p>
<p class="sub">Run 100 discarded garments through the four checks a fibre-to-fibre recycler needs.</p>

<div class="stage" bind:clientWidth={W} use:inview={{ enter: () => goTo(4), threshold: 0.25 }}>
  <svg width={W} height={H} viewBox="0 0 {W} {H}" role="img"
    aria-label="Sieve funnel: of 100 garments, {left.slice(1).map((n, k) => `${n} left after '${SIEVES[k].q}'`).join(', ')}.">
    {#each bands as B (B.k)}
      {@const isTray = B.k === 4}
      {@const done = step >= B.k + 1}
      <g class="band" class:shake={shaking === B.k + 1}>
        {#if isTray}
          <path class="tray" class:full={step === 4} d="M{cx - B.w / 2},{B.base - B.rows * c - 4} V{B.base + 2} Q{cx - B.w / 2},{B.base + 8} {cx - B.w / 2 + 6},{B.base + 8} H{cx + B.w / 2 - 6} Q{cx + B.w / 2},{B.base + 8} {cx + B.w / 2},{B.base + 2} V{B.base - B.rows * c - 4}" />
        {:else}
          <!-- a sieve: a shallow bowl with mesh -->
          <path class="bowl" d="M{cx - B.w / 2},{B.base - c * 0.4} Q{cx},{B.base + c * 0.9} {cx + B.w / 2},{B.base - c * 0.4}" />
          <path class="mesh" d="M{cx - B.w / 2 + 4},{B.base - c * 0.2} Q{cx},{B.base + c * 0.65} {cx + B.w / 2 - 4},{B.base - c * 0.2}" />
        {/if}
      </g>

      <!-- labels: the question on the left, the result on the right (stacked above on narrow screens) -->
      {#if isTray}
        <text class="q tray-q" class:on={step === 4} x={wide ? cx - B.w / 2 - 16 : cx} y={wide ? B.base - (B.rows * c) / 2 : B.top - 8}
          text-anchor={wide ? "end" : "middle"} dy="0.35em">Simple enough for new fibre</text>
        <text class="res" class:on={step === 4} x={wide ? cx + B.w / 2 + 16 : cx} y={B.base - (B.rows * c) / 2} dy="0.35em"
          style:display={wide ? null : "none"}><tspan class="n good">{left[4]}</tspan> of 100</text>
      {:else}
        {@const ly = wide ? B.base - c * 0.1 : B.top - 8}
        <g role="button" tabindex="0" class="qbtn" aria-label="Sieve {B.k + 1}: {SIEVES[B.k].q} Show the result up to here."
          onclick={() => goTo(B.k + 1)} onkeydown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), goTo(B.k + 1))}
          onpointerenter={(e) => (tip = { x: e.clientX, y: e.clientY, k: B.k })} onpointermove={(e) => (tip = { x: e.clientX, y: e.clientY, k: B.k })}
          onpointerleave={() => (tip = null)}>
          <text class="q" x={wide ? cx - B.w / 2 - 16 : cx} y={ly} text-anchor={wide ? "end" : "middle"} dy="0.35em">
            <tspan class="num">{B.k + 1}</tspan><tspan dx="0.5em">{SIEVES[B.k].q}</tspan>{#if !wide && done}<tspan class="inline-res" dx="0.6em">{left[B.k + 1]} left</tspan>{/if}
          </text>
        </g>
        {#if wide}
          <g class="res" class:on={done}>
            <text x={cx + B.w / 2 + 16} y={ly} dy="-0.25em"><tspan class="n">{left[B.k + 1]}</tspan> left</text>
            <text class="caught" x={cx + B.w / 2 + 16} y={ly} dy="1.05em">−{removed[B.k]} {SIEVES[B.k].caught}</text>
          </g>
        {/if}
      {/if}
    {/each}

    <!-- the garments -->
    {#each fails as f, i (i)}
      {@const p = pos[i]}
      {@const out = f <= step}
      <g class="g" style:transform="translate({p.x}px,{p.y}px)" style:transition-delay="{(i % 17) * 18}ms">
        <g class:wiggle={shaking && p.band === shaking - 1} style:animation-delay="{(i % 7) * -60}ms">
          <path d={TEE} transform="scale({(c * 0.86) / 24}) translate(-12,-12)" class="tee" class:out class:pass={step === 4 && f === 5} />
        </g>
      </g>
    {/each}
  </svg>
</div>

<div class="controls">
  <button onclick={replay}>Replay</button>
  <span class="src">Press a sieve to stop there. Each shirt is one garment out of 100.</span>
</div>

<p class="today">
  <strong>And in practice?</strong> In the US, {Math.round(facts.us_textile_recycled_share * 100)}% of textile waste was
  recycled in {facts.us_textile_year} (EPA's latest year), in any form. {Math.round(facts.us_textile_landfill_share * 100)}% went to landfill.
</p>

{#if tip}
  <Tooltip x={tip.x} y={tip.y} visible={true}>
    <div class="tt-head">{tip.k + 1}. {SIEVES[tip.k].q}</div>
    <div>{SIEVES[tip.k].why}</div>
    <div class="tt-dim">{fmtInt(data[tip.k + 1].count)} of {fmtInt(data[0].count)} garments pass all checks so far</div>
  </Tooltip>
{/if}

<details class="table">
  <summary>Show the numbers</summary>
  <table>
    <thead><tr><th>Check (in order)</th><th>Garments still in</th><th>Per 100</th><th>Shirts</th></tr></thead>
    <tbody>
      {#each data as d (d.step)}
        <tr><td>{d.step}</td><td>{fmtInt(d.count)}</td><td>{fmtOne(d.per100)}</td><td>{d.left_of100}</td></tr>
      {/each}
    </tbody>
  </table>
  <p>Norway post-consumer garments (Zenodo 20440761): {fmtInt(facts.recycling_funnel_garments)} of {fmtInt(facts.norway_garments)} had
    fibre and layer counts recorded; the other {fmtInt(facts.norway_garments - facts.recycling_funnel_garments)} are left out. Hard parts = zips,
    buttons, rivets or velcro; decorations = sequins, pearls, membranes, reflectors, all-over or large (&gt;100 cm²) prints. Blank trim or decoration
    fields count as none, and inconsistent fibre counts are kept, so {left[4]} is a slightly high estimate (either stricter rule gives about 21). The reasons for each check are
    general recycling guidance, not from this dataset.</p>
</details>

<style>
  .stage { width: 100%; }
  svg { display: block; overflow: visible; }
  .bowl { fill: none; stroke: var(--bin, var(--muted)); stroke-width: 3; stroke-linecap: round; }
  .mesh { fill: none; stroke: var(--muted); stroke-width: 1.5; stroke-dasharray: 2 4; opacity: 0.7; }
  .tray { fill: none; stroke: var(--axis); stroke-width: 2.5; stroke-linejoin: round; transition: stroke 400ms, fill 400ms; }
  .tray.full { stroke: var(--better); fill: color-mix(in srgb, var(--better) 8%, transparent); }
  .band.shake { animation: shake 650ms ease-in-out; }
  @keyframes shake { 20% { translate: -5px 0; } 40% { translate: 5px 0; } 60% { translate: -4px 0; } 80% { translate: 3px 0; } }

  .g { transition: transform 750ms cubic-bezier(.5,0,.4,1.15); }
  .wiggle { animation: wiggle 220ms ease-in-out infinite alternate; }
  @keyframes wiggle { from { translate: -2px 0; rotate: -6deg; } to { translate: 2px 0; rotate: 6deg; } }
  .tee { fill: var(--card); stroke: var(--ink); stroke-width: 1.3; vector-effect: non-scaling-stroke; stroke-linejoin: round; transition: fill 400ms, stroke 400ms, opacity 400ms; }
  .tee.out { fill: var(--bar); stroke: var(--faint); opacity: 0.6; }
  .tee.pass { fill: var(--better); stroke: var(--card); }

  .q { fill: var(--ink); font-weight: 600; }
  .num { fill: var(--faint); }
  .qbtn { cursor: pointer; outline: none; }
  .qbtn:hover .q, .qbtn:focus-visible .q { text-decoration: underline; }
  .inline-res { fill: var(--muted); font-weight: 400; }
  .tray-q { opacity: 0.4; transition: opacity 400ms; }
  .tray-q.on { opacity: 1; fill: color-mix(in srgb, var(--better) 70%, var(--ink)); }
  .res { opacity: 0; transition: opacity 400ms; }
  .res.on { opacity: 1; }
  .res text, text.res { fill: var(--ink); }
  .n { font-size: var(--t-title); font-weight: 600; }
  .n.good { fill: color-mix(in srgb, var(--better) 70%, var(--ink)); }
  .caught { fill: var(--muted); }

  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 12px; }
  .controls button {
    font: inherit; color: var(--ink); background: var(--card); border: 1px solid var(--rule);
    border-radius: 8px; padding: 6px 12px; cursor: pointer;
  }
  .controls button:hover { border-color: var(--muted); }
  .controls button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .src { font-size: var(--t-label); color: var(--faint); }
  .today { margin: 14px 0 0; padding: 10px 14px; border-radius: 8px; background: var(--wash); font-size: var(--t-body); }
  .tt-head { font-weight: 600; margin-bottom: 2px; }
  .tt-dim { opacity: 0.75; margin-top: 2px; }
  details p { margin: 8px 0 0; }

  @media (prefers-reduced-motion: reduce) {
    :global(html:not(.motion)) :is(.g, .tee, .res, .tray) { transition: none !important; }
    :global(html:not(.motion)) :is(.band.shake, .wiggle) { animation: none; }
  }
</style>
