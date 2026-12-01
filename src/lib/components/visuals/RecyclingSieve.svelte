<!-- Storyboard frame 6, "Can recycling fix it?" (hand-drawn sketch 6: four round sieves, shrinking, shirts on each).
Data: Norway garments with fibre and layer counts, put through the four checks fibre-to-fibre recycling needs, in order
(recycling_funnel.csv), drawn as 100 garments by the check that stops them and garment type (recycling_icons.csv).
The reader shakes each sieve: drag it side to side, tap it, or focus it and press Enter. Every shake lets part of the
garments that pass this check fall through the mesh; they drop with gravity, tumble and bounce into the next sieve, and
the ones left behind hop and settle into the gaps. When only the garments this check stops are left, they show why: a
colour plus a mark (two tones = blend, inner seam = lining, zip = hard parts, sequins = coated or decorated). The ones
that pass all four land in the tray and turn teal (with no mark). For readers who want the data fast, "Shake them for me" plays it
and "Skip to the result" jumps to the end. `sifted` (sieves done, 0-4) and `done` drive the card's lock, the blurred
title and the locked number in the headline.
Drawing layers: every sieve's mesh and back rim, then all garments, then every sieve's front band and lip, so garments
sit inside the drums and fall out through the bottom. Which garments fall first is random; how many each check stops
is the data. -->
<script lang="ts">
  import { onDestroy, untrack } from "svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import Locked from "../ui/Locked.svelte";
  import SieveMark from "./SieveMark.svelte";
  import { inview, reducedMotion } from "../../utils/inview";
  import { fmtInt, fmtOne } from "../../utils/format";
  import { SHAPES, ORDER, mulberry32 } from "./garments";
  import type { Facts, FunnelIconRow, FunnelRow, Garment } from "../../data/types";

  interface Props { data: FunnelRow[]; icons: FunnelIconRow[]; facts: Facts; done?: boolean; sifted?: number }
  let { data, icons, facts, done = $bindable(false), sifted = $bindable(0) }: Props = $props();
  const uid = $props.id();

  // the question each sieve asks and what it stops, in the pipeline's order
  const SIEVES = [
    { q: "One fibre only?", caught: "blends", why: "Mixed fibres can't be separated again." },
    { q: "One layer?", caught: "lined or padded", why: "Linings and padding are a second material." },
    { q: "No zips, buttons, rivets or velcro?", caught: "hard parts", why: "Metal and plastic parts must come off before shredding." },
    { q: "No sequins, membranes or big prints?", caught: "coated or decorated", why: "They can contaminate the recycled fibre. Also pearls, reflectors and all-over prints." },
  ];
  // colour by the check that stops a garment (1-4), 5 = passes all four (tokens in app.css, validated as a set)
  const FILL = ["", "var(--stop-1)", "var(--stop-2)", "var(--stop-3)", "var(--stop-4)", "var(--recyclable)"];

  const left = $derived(data.map((d) => d.left_of100)); // [100, 50, 46, 30, 22]
  const removed = $derived(SIEVES.map((_, k) => left[k] - left[k + 1]));

  // ---------------------------------------------------------------- garments
  interface Body {
    id: number; fails: number; garment: Garment; // fails: the check (1-4) that stops it, 5 = passes all four
    level: number;                                // the sieve it is on or falling to (0-3), 4 = the tray
    x: number; y: number; vx: number; vy: number; r: number; vr: number; tilt: number;
    flying: boolean;                              // falling from one sieve to the next
    moving: boolean;                              // under gravity: falling, hopping or settling
    wait: number;                                 // seconds before it starts to fall, so drops are staggered
    shown: boolean;                               // shows why it was stopped (or teal, in the tray)
  }
  /** The 100 garments in a shuffled order. The seed is fixed, so every visit starts the same way. */
  function makeBodies(): Body[] {
    const rnd = mulberry32(62);
    const list = icons.flatMap((r) => Array.from({ length: r.count }, () => ({ fails: r.fails_at, garment: r.garment })));
    for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
    return list.map((d, id) => ({
      id, ...d, level: 0, x: 0, y: 0, vx: 0, vy: 0, r: 0, vr: 0, tilt: (rnd() - 0.5) * 14,
      flying: false, moving: false, wait: 0, shown: false,
    }));
  }
  let bodies = $state<Body[]>(makeBodies());
  let stacks = $state<number[][]>([]); // garment ids on each level, bottom row first
  let slotOf: number[] = []; // garment id -> its position in that level's stack
  const restack = (k: number) => stacks[k].forEach((id, i) => (slotOf[id] = i));
  function resetStacks() {
    stacks = [bodies.map((b) => b.id), [], [], [], []];
    stacks.forEach((_, k) => restack(k));
  }
  resetStacks();

  // ---------------------------------------------------------------- layout (px; the svg is drawn 1:1)
  let W = $state(640);
  const wide = $derived(W >= 720);
  const COLS = [20, 14, 13, 11, 11]; // garments per row on each sieve and in the tray: narrower each level, like the sketch
  const c = $derived(Math.max(11, Math.min(wide ? 19 : 17, (W - (wide ? 380 : 12)) / (COLS[0] + 1.6))));
  const rowH = $derived(0.84 * c);
  const LV = $derived.by(() => {
    let y = wide ? 8 : 4;
    return COLS.map((n, k) => {
      const rows = Math.max(1, Math.ceil((left[k] ?? 0) / n));
      const top = y + (wide ? 0 : 24); // narrow: the question sits above each sieve
      const rim = top + rows * rowH + 0.4 * c; // the mesh the garments stand on
      const bottom = rim + (k < 4 ? 1.25 : 0.45) * c; // drum side, deep like the sketch's sieves (the tray is shallower)
      y = bottom + (k < 4 ? (wide ? 1.9 : 1.7) * c : 0);
      return { k, n, rows, top, rim, bottom, rx: (n * c + 1.6 * c) / 2, ry: 0.5 * c };
    });
  });
  const cx = $derived(wide ? Math.round(Math.min(W - 180 - LV[0].rx, Math.max(LV[0].rx + 230, W / 2))) : W / 2);
  const H = $derived(LV[4].bottom + 0.3 * c + 16);
  const iconScale = $derived((0.92 * c) / 24);
  const tray = $derived.by(() => {
    const L = LV[4], top = L.rim - L.rows * rowH - 0.3 * c, x0 = cx - L.rx, x1 = cx + L.rx;
    return `M${x0},${top} V${L.rim} Q${x0},${L.bottom} ${x0 + 0.5 * c},${L.bottom} H${x1 - 0.5 * c} Q${x1},${L.bottom} ${x1},${L.rim} V${top}`;
  });

  /** Resting position of the garment in `slot` of a level holding `count` garments; each row is centred. */
  function slotXY(level: number, slot: number, count: number) {
    const L = LV[level];
    const row = Math.floor(slot / L.n), col = slot % L.n;
    const inRow = Math.min(L.n, count - row * L.n);
    // the bottom row stands a little inside the drum, so the front lip hides its feet
    return { x: cx + (col - (inRow - 1) / 2) * c, y: L.rim + 0.2 * c - (row + 0.5) * rowH };
  }
  const target = (b: Body) => slotXY(b.level, slotOf[b.id] ?? 0, stacks[b.level].length);

  function snapAll() {
    for (const b of bodies) {
      if (b.flying) continue;
      const t = target(b);
      Object.assign(b, { x: t.x, y: t.y, vx: 0, vy: 0, vr: 0, r: b.tilt, wait: 0, moving: false });
    }
  }
  snapAll();
  $effect(() => { void [W, c, cx, LV]; untrack(snapAll); }); // a new width moves every resting garment to its new spot

  // ---------------------------------------------------------------- gravity
  const reduce = reducedMotion();
  const off = $state([0, 0, 0, 0]); // each sieve's sideways shift while it is shaken
  const offV = [0, 0, 0, 0];
  let raf = 0, last = 0;
  let timers: ReturnType<typeof setTimeout>[] = [];
  const later = (t: number, fn: () => void) => timers.push(setTimeout(fn, t));
  const clearTimers = () => { timers.forEach(clearTimeout); timers = []; };
  onDestroy(() => { cancelAnimationFrame(raf); clearTimers(); });
  function kick() { if (!raf && !reduce) { last = performance.now(); raf = requestAnimationFrame(tick); } }

  /** One animation frame: move falling garments and shaken sieves, then stop once everything is at rest. */
  function tick(now: number) {
    const dt = Math.min(1 / 30, Math.max(0, (now - last) / 1000)); last = now;
    const g = 150 * c; // gravity in px/s², scaled with the drawing so it looks the same at every size
    let busy = false;
    for (const b of bodies) {
      if (!b.moving) continue;
      busy = true;
      if (b.wait > 0) { b.wait -= dt; continue; }
      const t = target(b);
      b.vy += g * dt;
      b.y += b.vy * dt;
      b.x = b.flying ? b.x + b.vx * dt : b.x + (t.x - b.x) * Math.min(1, dt * 12);
      b.r += b.vr * dt;
      if (b.y < t.y) continue;
      b.y = t.y;
      if (b.vy > 5 * c) { b.vy *= -0.32; b.vr *= -0.4; b.vx *= 0.3; continue; } // bounce, losing most of the speed
      b.vy = 0; b.vr = 0;
      if (b.flying) { b.flying = false; if (b.level === 4) b.shown = true; }
      b.r += (b.tilt - b.r) * Math.min(1, dt * 10);
      if (Math.abs(t.x - b.x) < 0.4 && Math.abs(b.tilt - b.r) < 0.5) { b.x = t.x; b.r = b.tilt; b.moving = false; }
    }
    for (let k = 0; k < 4; k++) { // a spring pulls each sieve back to the middle once it is let go
      if (drag?.k === k || (off[k] === 0 && offV[k] === 0)) continue;
      offV[k] += (-200 * off[k] - 20 * offV[k]) * dt;
      off[k] += offV[k] * dt;
      if (Math.abs(off[k]) < 0.2 && Math.abs(offV[k]) < 2) { off[k] = 0; offV[k] = 0; } else busy = true;
    }
    progress();
    raf = busy || drag ? requestAnimationFrame(tick) : 0;
  }

  // reduced motion: everything goes straight to where it lands
  function settleAll() {
    for (const b of bodies) {
      if (!b.moving) continue;
      const t = target(b);
      Object.assign(b, { x: t.x, y: t.y, vx: 0, vy: 0, vr: 0, r: b.tilt, wait: 0, moving: false });
      if (b.flying) { b.flying = false; if (b.level === 4) b.shown = true; }
    }
    progress();
  }

  // ---------------------------------------------------------------- sieving
  let complete = $state([false, false, false, false]);
  let shakes = $state([0, 0, 0, 0]);
  let status = $state("");
  const active = $derived(sifted < 4 ? sifted : -1); // the sieve to shake now

  /** One shake of sieve k: part of the garments that pass its check (the lowest ones touch the mesh) fall to the next
   *  level, aimed at their spot there; the rest hop and settle into the gaps. */
  function shakeOnce(k: number) {
    const s = stacks[k];
    const passers = s.filter((id) => bodies[id].fails > k + 1);
    if (!passers.length) return;
    const n = Math.min(passers.length, Math.max(2, Math.ceil(passers.length * 0.45)));
    const pool = passers.slice(0, Math.min(passers.length, n * 2));
    for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
    const picks = pool.slice(0, n);
    for (const id of picks) {
      const b = bodies[id];
      s.splice(s.indexOf(id), 1);
      stacks[k + 1].push(id);
      b.x += off[k]; // leave from where the shaken sieve drew it
      Object.assign(b, { level: k + 1, flying: true, moving: true, wait: Math.random() * 0.2,
        vy: (0.4 + Math.random() * 0.8) * c, vr: (Math.random() - 0.5) * 420 });
    }
    restack(k); restack(k + 1);
    const g = 150 * c;
    for (const id of picks) {
      const b = bodies[id], t = target(b), dy = Math.max(1, t.y - b.y);
      b.vx = (t.x - b.x) / ((-b.vy + Math.sqrt(b.vy * b.vy + 2 * g * dy)) / g);
    }
    for (const id of s) {
      const b = bodies[id];
      b.moving = true; b.vy = -(6 + Math.random() * 5) * c; b.vr += (Math.random() - 0.5) * 100;
    }
    if (reduce) settleAll(); else kick();
  }

  /** A sieve is finished once nothing that passes its check is left on it or still falling into it; then what it
   *  stopped shows why, and the next sieve takes over. */
  function progress() {
    let n = 0;
    while (n < 4 && !bodies.some((b) => b.level === n && (b.fails > n + 1 || b.flying))) n++;
    for (let k = 0; k < n; k++) if (!complete[k]) { complete[k] = true; reveal(k); }
    if (sifted !== n) sifted = n;
    if (!done && n === 4 && !bodies.some((b) => b.level === 4 && (b.flying || !b.shown))) {
      done = true;
      status = `All four checks done: ${left[4]} in 100 garments can be recycled into new fibre.`;
    }
  }
  function reveal(k: number) {
    for (const id of stacks[k]) {
      const b = bodies[id];
      b.shown = true;
      if (!reduce) { b.moving = true; b.vy = -7 * c * (0.8 + Math.random() * 0.4); }
    }
    status = `Check ${k + 1}: ${left[k + 1]} went through, ${removed[k]} ${SIEVES[k].caught} stayed behind.`;
    kick();
  }

  function wiggleShake(k: number) {
    if (k < 0) return;
    offV[k] += (Math.random() < 0.5 ? -1 : 1) * 16 * c;
    shakeOnce(k);
    shakes[k]++;
    kick();
  }

  // ---------------------------------------------------------------- dragging a sieve
  let svgEl: SVGSVGElement;
  let drag: { k: number; x0: number; last: number; dir: number; travel: number; moved: number } | null = null;
  let grabbing = $state(false);
  let over = $state(false);
  const local = (e: PointerEvent) => { const r = svgEl.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const inSieve = (k: number, p: { x: number; y: number }) =>
    k >= 0 && Math.abs(p.x - cx) < LV[k].rx + c && p.y > LV[k].top - 0.6 * c && p.y < LV[k].bottom + 0.4 * c;

  // Pointer events live on the svg: swinging the active sieve side to side shakes it; a tap shakes it once.
  function onDown(e: PointerEvent) {
    if (active < 0 || auto) return;
    const p = local(e);
    if (!inSieve(active, p)) return;
    e.preventDefault();
    try { svgEl.setPointerCapture(e.pointerId); } catch { /* a pointer the browser no longer tracks: the drag still works over the svg */ }
    drag = { k: active, x0: p.x - off[active], last: p.x, dir: 0, travel: 0, moved: 0 };
    grabbing = true; tip = null;
    kick();
  }
  function onMove(e: PointerEvent) {
    const p = local(e);
    over = inSieve(active, p);
    if (!drag) return;
    const dx = p.x - drag.last;
    drag.last = p.x; drag.moved += Math.abs(dx);
    off[drag.k] = Math.max(-1.8 * c, Math.min(1.8 * c, p.x - drag.x0));
    const d = Math.sign(dx);
    if (d && d !== drag.dir) { // each change of direction after a real swing is one shake
      if (drag.dir !== 0 && drag.travel > 0.6 * c) { shakeOnce(drag.k); shakes[drag.k]++; }
      drag.dir = d; drag.travel = 0;
    }
    drag.travel += Math.abs(dx);
  }
  function onUp() {
    if (!drag) return;
    const { k, moved, travel } = drag;
    drag = null; grabbing = false;
    if (moved < 6) wiggleShake(k); // a tap shakes it once
    else if (travel > 0.6 * c) { shakeOnce(k); shakes[k]++; } // letting go mid-swing: the spring-back is the last swing
    if (reduce) off[k] = 0;
    kick();
  }

  // ---------------------------------------------------------------- for readers who want the data fast
  let auto = $state(false);
  function shakeForMe() {
    auto = true;
    const step = () => {
      if (!auto || done) { auto = false; return; }
      const k = active;
      if (k >= 0 && stacks[k].some((id) => bodies[id].fails > k + 1)) wiggleShake(k);
      later(reduce ? 30 : 380, step);
    };
    step();
  }
  function skipToEnd() {
    clearTimers(); auto = false; drag = null; grabbing = false;
    const fresh: number[][] = [[], [], [], [], []];
    for (const b of bodies) fresh[b.fails === 5 ? 4 : b.fails - 1].push(b.id);
    stacks = fresh;
    stacks.forEach((_, k) => restack(k));
    for (const b of bodies) { b.level = b.fails === 5 ? 4 : b.fails - 1; b.flying = false; b.moving = false; b.shown = true; }
    snapAll();
    off.fill(0); offV.fill(0);
    complete = [true, true, true, true];
    sifted = 4; done = true;
    status = `Skipped to the result: ${left[4]} in 100 garments can be recycled into new fibre.`;
  }
  function restart() {
    clearTimers(); auto = false; drag = null; grabbing = false;
    bodies = makeBodies();
    resetStacks(); snapAll();
    off.fill(0); offV.fill(0);
    complete = [false, false, false, false]; shakes = [0, 0, 0, 0];
    sifted = 0; done = false; status = ""; hover = null; pinned = null;
  }
  // when the frame comes into view, the top sieve rocks once to show it can be shaken
  function invite() {
    if (reduce) return;
    later(300, () => { if (shakes[0] === 0 && !drag) { offV[0] += 12 * c; kick(); } });
  }

  // ---------------------------------------------------------------- legend highlight and tooltips
  // hover (or keyboard-focus) a reason to pick out the garments it stopped; click or tap pins it. Garments that haven't
  // shown their reason yet never fade: like frame 7's pile, they stay solid.
  let hover = $state<number | null>(null);
  let pinned = $state<number | null>(null);
  const hl = $derived(hover ?? pinned);
  const keyOn = (k: number) => (k < 5 ? complete[k - 1] : done);
  const focusKey = (e: FocusEvent, k: number) => { if ((e.currentTarget as Element).matches(":focus-visible")) hover = k; };

  let tip = $state<{ x: number; y: number; b?: Body; k?: number } | null>(null);
  const showTip = (e: PointerEvent, b: Body) => { if (!drag) tip = { x: e.clientX, y: e.clientY, b }; };
  const fate = (b: Body) =>
    !b.shown ? (b.level === 0 ? "Not checked yet" : `Through ${b.level} of 4 checks so far`)
    : b.fails < 5 ? `Stopped by check ${b.fails}: ${SIEVES[b.fails - 1].caught}` : "Passed all four checks: recyclable into new fibre";
  const hintText = $derived(active < 0 ? "" : shakes[active] > 0 ? "Keep shaking" : active === 0 ? "Grab the sieve and shake it" : "Now shake this one");
</script>

<p class="headline">
  Only <Locked locked={!done} note="hidden until all four sieves are shaken"><strong>{left[4]} in 100</strong></Locked> sampled
  garments are simple enough to recycle into new fibre.
</p>
<p class="sub">
  Run 100 discarded garments through the four checks a fibre-to-fibre recycler needs.
</p>

<ul class="keys" aria-label="Why garments get stopped: hover or tap one to find those garments">
  {#each [1, 2, 3, 4, 5] as k (k)}
    <li>
      <button type="button" class="key" class:on={keyOn(k)} class:sel={hl === k} class:off={hl !== null && hl !== k}
        aria-pressed={pinned === k} title={k < 5 ? SIEVES[k - 1].why : "Passes all four checks"}
        onpointerenter={() => (hover = k)} onpointerleave={() => (hover = null)}
        onfocus={(e) => focusKey(e, k)} onblur={() => (hover = null)} onclick={() => (pinned = pinned === k ? null : k)}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" style:--fill={FILL[k]}>
          <path d={SHAPES.tee.d} class="key-shape" />
          {#if k < 5}<SieveMark {k} garment="tee" clip="{uid}-tee" />{/if}
        </svg>
        {k < 5 ? SIEVES[k - 1].caught : "recyclable"}{#if keyOn(k)}<b>{k < 5 ? removed[k - 1] : left[4]}</b>{/if}
      </button>
    </li>
  {/each}
</ul>

<div class="stage" bind:clientWidth={W} use:inview={{ enter: invite, threshold: 0.35 }}>
  <svg bind:this={svgEl} width={W} height={H} viewBox="0 0 {W} {H}" role="group" class:grab={over && active >= 0 && !auto} class:grabbing
    aria-label="Four sieves: of 100 garments, {left.slice(1).map((n, k) => `${n} pass '${SIEVES[k].q}'`).join(', ')}."
    onpointerdown={onDown} onpointermove={onMove} onpointerup={onUp} onpointercancel={onUp} onlostpointercapture={onUp}
    onpointerleave={() => (over = false)}>
    <defs>
      <pattern id="{uid}-mesh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <path d="M0,0 V6 M0,0 H6" class="mesh-line" />
      </pattern>
      {#each ORDER as g (g)}<clipPath id="{uid}-{g}"><path d={SHAPES[g].d} /></clipPath>{/each}
    </defs>

    <!-- the sieve to shake: a keyboard target too -->
    {#if active >= 0}
      {@const L = LV[active]}
      <rect class="hit" x={cx - L.rx - c} y={L.top - 0.6 * c} width={2 * L.rx + 2 * c} height={L.bottom - L.top + 1.2 * c} rx="10"
        role="button" tabindex="0" aria-label="Sieve {active + 1}: {SIEVES[active].q} Drag it side to side, or press Enter, to shake it."
        onkeydown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); wiggleShake(active); } }} />
    {/if}

    <!-- back: each sieve's mesh and back rim; the tray's wash -->
    {#each LV.slice(0, 4) as L (L.k)}
      <g transform="translate({off[L.k]} 0)">
        <ellipse class="floor" cx={cx} cy={L.rim} rx={L.rx} ry={L.ry} fill="url(#{uid}-mesh)" />
        <path class="rim" d="M{cx - L.rx},{L.rim} A{L.rx},{L.ry} 0 0 1 {cx + L.rx},{L.rim}" />
      </g>
    {/each}
    <path class="tray-bg" class:full={done} d="{tray} Z" />

    <!-- garments -->
    {#each bodies as b (b.id)}
      <g class="g" class:shown={b.shown} class:dim={hl !== null && b.shown && b.fails !== hl}
        transform="translate({b.flying ? b.x : b.x + (off[b.level] ?? 0)} {b.y}) rotate({b.r})"
        role="img" aria-label="{SHAPES[b.garment].name}: {fate(b)}"
        onpointerenter={(e) => showTip(e, b)} onpointermove={(e) => showTip(e, b)} onpointerleave={() => (tip = null)}>
        <g transform="scale({iconScale}) translate(-12 -12)" style:--fill={b.shown ? FILL[b.fails] : null}>
          <path d={SHAPES[b.garment].d} class="shape" />
          {#if SHAPES[b.garment].detail}<path d={SHAPES[b.garment].detail} class="detail" />{/if}
          {#if b.shown && b.fails < 5}<SieveMark k={b.fails} garment={b.garment} clip="{uid}-{b.garment}" />{/if}
        </g>
      </g>
    {/each}

    <!-- front: each sieve's side band and front lip, so garments sit inside and fall out through the bottom -->
    {#each LV.slice(0, 4) as L (L.k)}
      <g transform="translate({off[L.k]} 0)" class="drum" class:active={L.k === active}>
        <path class="band" d="M{cx - L.rx},{L.rim} A{L.rx},{L.ry} 0 0 0 {cx + L.rx},{L.rim} V{L.bottom} A{L.rx},{L.ry} 0 0 1 {cx - L.rx},{L.bottom} Z" />
        <path class="lip" d="M{cx - L.rx},{L.rim} A{L.rx},{L.ry} 0 0 0 {cx + L.rx},{L.rim}" />
      </g>
    {/each}
    <path class="tray" class:full={done} d={tray} />

    <!-- labels: the question on the left, the result on the right (wide); the question above each sieve (narrow) -->
    {#each LV.slice(0, 4) as L (L.k)}
      {@const k = L.k}
      <g class="q" role="img" aria-label="Check {k + 1}: {SIEVES[k].q} {SIEVES[k].why}"
        onpointerenter={(e) => (tip = { x: e.clientX, y: e.clientY, k })} onpointermove={(e) => (tip = { x: e.clientX, y: e.clientY, k })}
        onpointerleave={() => (tip = null)}>
        <text x={wide ? cx - L.rx - 16 : cx} y={wide ? L.rim : L.top - 8} dy={wide ? "0.35em" : null} text-anchor={wide ? "end" : "middle"}>
          <tspan class="num">{k + 1}</tspan><tspan dx="0.45em">{SIEVES[k].q}</tspan>{#if !wide && complete[k]}<tspan class="inline-res" dx="0.5em">→ {left[k + 1]} left</tspan>{/if}
        </text>
      </g>
      {#if wide}
        <g class="res" class:on={complete[k]}>
          <text x={cx + L.rx + 16} y={L.rim} dy="-0.15em"><tspan class="n">{left[k + 1]}</tspan> left</text>
          <rect x={cx + L.rx + 16} y={L.rim + 0.35 * c} width="10" height="10" rx="2" style:fill={FILL[k + 1]} />
          <text class="caught" x={cx + L.rx + 31} y={L.rim + 0.35 * c + 5} dy="0.35em">−{removed[k]} {SIEVES[k].caught}</text>
        </g>
        {#if k === 0 && !complete[0]}
          <text class="start" x={cx + L.rx + 16} y={L.top + 0.4 * c} dy="0.35em">{left[0]} garments</text>
        {/if}
      {/if}
    {/each}
    <text class="tray-q" class:on={done} x={wide ? cx - LV[4].rx - 16 : cx} y={wide ? LV[4].rim - 0.3 * c : LV[4].top - 8}
      dy={wide ? "0.35em" : null} text-anchor={wide ? "end" : "middle"}>Recyclable into new fibre{#if !wide && done}: {left[4]} of 100{/if}</text>
    {#if wide}
      <text class="res" class:on={done} x={cx + LV[4].rx + 16} y={LV[4].rim - 0.3 * c} dy="0.35em"><tspan class="n good">{left[4]}</tspan> of 100</text>
    {/if}

    <!-- what to do next, beside (wide) or under (narrow) the sieve to shake -->
    {#if active >= 0 && !grabbing && !auto}
      {@const L = LV[active]}
      <text class="hint" x={wide ? cx + L.rx + 16 : cx} y={wide ? L.rim : L.bottom + 0.95 * c} dy={wide ? "0.35em" : null}
        text-anchor={wide ? "start" : "middle"}>↔ {hintText}</text>
    {/if}
  </svg>
</div>

<div class="controls">
  {#if done}
    <button onclick={restart}>Start over</button>
  {:else}
    {#if !auto}<button onclick={shakeForMe}>Shake them for me</button>{/if}
    <button class="skip" onclick={skipToEnd}>Skip to the result</button>
  {/if}
  <span class="status" aria-live="polite">{status || `Sieve 1 of 4: drag it side to side, or tap it`}</span>
</div>
<p class="note">
  Each garment stands for about {fmtInt(facts.recycling_funnel_garments / 100)} of the {fmtInt(facts.recycling_funnel_garments)} Norway
  garments with fibre and layer counts; shapes show garment types in the same proportions. Which ones fall first is
  random; how many each check stops is the data. Hover a garment or a question for details.
</p>

<p class="today">
  <strong>And in practice?</strong> In the US, {Math.round(facts.us_textile_recycled_share * 100)}% of textile waste was
  recycled in {facts.us_textile_year} (EPA's latest year), in any form. {Math.round(facts.us_textile_landfill_share * 100)}% went to landfill.
</p>

{#if tip}
  <Tooltip x={tip.x} y={tip.y} visible={true}>
    {#if tip.b}
      <div class="tt-head">{SHAPES[tip.b.garment].name}</div>
      <div>{fate(tip.b)}</div>
      {#if tip.b.shown && tip.b.fails < 5}<div class="tt-dim">{SIEVES[tip.b.fails - 1].why}</div>{/if}
    {:else if tip.k !== undefined}
      <div class="tt-head">{tip.k + 1}. {SIEVES[tip.k].q}</div>
      <div>{SIEVES[tip.k].why}</div>
      {#if complete[tip.k]}<div class="tt-dim">{fmtInt(data[tip.k + 1].count)} of {fmtInt(data[0].count)} garments pass all checks so far</div>{/if}
    {/if}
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
  .keys { display: flex; flex-wrap: wrap; gap: 4px 14px; list-style: none; margin: 4px 0 6px; padding: 0; font-size: var(--t-label); color: var(--muted); }
  .key {
    display: flex; align-items: center; gap: 6px; margin: -2px -6px; padding: 2px 6px; border: 0; border-radius: 6px;
    font: inherit; color: inherit; background: none; cursor: pointer; opacity: 0.5; transition: opacity 200ms, background 200ms;
  }
  .key.on { opacity: 1; }
  .key:hover, .key.sel { color: var(--ink); background: var(--wash); }
  .key.on.off { opacity: 0.4; }
  .key[aria-pressed="true"] { box-shadow: inset 0 0 0 1px var(--muted); }
  .key:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .key b { font-weight: 600; color: var(--ink); margin-left: 2px; font-variant-numeric: tabular-nums; }
  .key-shape { fill: var(--fill); stroke: color-mix(in srgb, var(--fill) 55%, var(--ink)); stroke-width: 1.2; stroke-linejoin: round; vector-effect: non-scaling-stroke; }

  .stage { width: 100%; }
  svg { display: block; overflow: visible; touch-action: pan-y; user-select: none; -webkit-user-select: none; }
  svg.grab { cursor: grab; }
  svg.grabbing { cursor: grabbing; }

  .mesh-line { stroke: var(--muted); stroke-width: 0.8; opacity: 0.55; }
  .rim { fill: none; stroke: var(--ink); stroke-width: 2; }
  .band { fill: var(--card); stroke: var(--ink); stroke-width: 2; stroke-linejoin: round; transition: fill 300ms; }
  .lip { fill: none; stroke: var(--ink); stroke-width: 2.6; stroke-linecap: round; }
  .drum.active .band { fill: color-mix(in srgb, var(--worse) 7%, var(--card)); }
  .tray-bg { fill: transparent; transition: fill 400ms; }
  .tray-bg.full { fill: color-mix(in srgb, var(--recyclable) 8%, transparent); }
  .tray { fill: none; stroke: var(--axis); stroke-width: 2.5; stroke-linejoin: round; transition: stroke 400ms; }
  .tray.full { stroke: var(--recyclable); }
  .hit { fill: transparent; outline: none; }
  .hit:focus-visible { stroke: var(--series-1); stroke-width: 2; stroke-dasharray: 4 3; }

  .g { transition: opacity 200ms; }
  .g.dim { opacity: 0.15; }
  .g .shape { fill: var(--card); stroke: var(--ink); stroke-width: 1.3; stroke-linejoin: round; vector-effect: non-scaling-stroke; transition: fill 300ms, stroke 300ms; }
  .g.shown .shape { fill: var(--fill); stroke: color-mix(in srgb, var(--fill) 55%, var(--ink)); }
  .g .detail { fill: none; stroke: var(--muted); stroke-width: 1.1; vector-effect: non-scaling-stroke; }
  .g.shown .detail { stroke: var(--card); opacity: 0.85; }

  .q { cursor: help; }
  .q text { fill: var(--ink); font-weight: 600; }
  .num { fill: var(--faint); }
  .inline-res { fill: var(--muted); font-weight: 400; }
  .res { opacity: 0; transition: opacity 400ms; pointer-events: none; }
  .res.on { opacity: 1; }
  .res text, text.res { fill: var(--ink); }
  .n { font-size: var(--t-title); font-weight: 600; }
  .n.good { fill: color-mix(in srgb, var(--recyclable) 75%, var(--ink)); }
  .caught { fill: var(--muted); }
  .start { fill: var(--muted); font-weight: 600; }
  .tray-q { fill: var(--muted); font-weight: 600; transition: fill 400ms; }
  .tray-q.on { fill: color-mix(in srgb, var(--recyclable) 75%, var(--ink)); }
  /* red deepened toward the ink, so the small text reads in both light and dark mode */
  .hint { fill: color-mix(in srgb, var(--worse) 75%, var(--ink)); font-weight: 600; pointer-events: none; animation: nudge 1.2s ease-in-out infinite; }
  @keyframes nudge { 50% { transform: translateX(5px); } }

  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 12px; }
  .controls button {
    font: inherit; color: var(--ink); background: var(--card); border: 1px solid var(--rule);
    border-radius: 8px; padding: 6px 12px; cursor: pointer;
  }
  .controls button:hover { border-color: var(--muted); }
  .controls button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .controls .skip { font-size: var(--t-label); color: var(--muted); border-style: dashed; }
  .status { font-size: var(--t-label); color: var(--muted); }
  .note { margin: 10px 0 0; }
  .today { margin: 14px 0 0; padding: 10px 14px; border-radius: 8px; background: var(--wash); font-size: var(--t-body); }
  .tt-head { font-weight: 600; margin-bottom: 2px; }
  .tt-dim { opacity: 0.75; margin-top: 2px; }
  details p { margin: 8px 0 0; }

  @media (prefers-reduced-motion: reduce) {
    :global(html:not(.motion)) :is(.g, .g .shape, .res, .tray, .tray-bg, .band, .key) { transition: none !important; }
    :global(html:not(.motion)) .hint { animation: none; }
  }
</style>
