<!-- Storyboard frame 7: "Thrown out, still wearable". Data: Norway post-consumer garments, "textile waste, not for reuse"
stream, condition graded 1-5 (waste_condition.csv), shown as N garments by condition and garment type (waste_icons.csv).
N (135) is as many garments as it takes for one to carry a price tag, so the single tagged garment is the true rate.
The reader drags handfuls from a pile of grey, unsorted garments into a wheelie bin (or taps the pile / presses Enter).
Each garment shows its condition when it lands: a colour plus wear marks (pilling, a stain, a rip, holes). An arrow points from the pile to the bin until the pile is gone; a small "Skip" button tips the rest in for readers who
want the data fast. Hovering or tapping a legend key picks out its garments in the bin (the pile stays solid). Once all are
in, they sort themselves: looks new (5) at the bottom up to beyond repair (1) at the top, the legend slides to label each
band, and `done` turns true (the page un-blurs the frame title then, and the headline's locked numbers open). Narrow screens use 9 columns and put the legend
under the bin so the garments stay readable.
Drawing layers: bin body, then garments inside the bin, then rim and lid, then the pile and the garments in hand, so a
garment dropped from above falls behind the rim. A garment moving into the bin is re-created in the inside layer at its
current position and then sent to its slot on the next frame, so the move still animates. -->
<script lang="ts">
  import { onDestroy } from "svelte";
  import Tooltip from "../ui/Tooltip.svelte";
  import Locked from "../ui/Locked.svelte";
  import { fmtInt, fmtShare } from "../../utils/format";
  import type { Facts, Garment, WasteConditionRow, WasteIconRow } from "../../data/types";
  import { SHAPES, ORDER, mulberry32 } from "./garments";

  interface Props { icons: WasteIconRow[]; condition: WasteConditionRow[]; facts: Facts; done?: boolean; placed?: number }
  let { icons, condition, facts, done = $bindable(false), placed = $bindable(0) }: Props = $props();

  const uid = $props.id();
  const LOCK_NOTE = "hidden until every garment is in the bin";
  const N = $derived(icons.reduce((s, r) => s + r.count, 0));
  const HANDFUL = $derived(Math.ceil(N / 5));
  // bin proportions in units of one garment cell (c)
  const PAD = 0.35, TAPER = 0.6, HEAD = 1, RIM = 0.6, LID = 0.7, LID_OPEN = 16;

  // garment icons (SHAPES, ORDER) are shared with frame 6 in ./garments.ts

  // A garment's life: pile -> hand (while held) -> fall (into its landing slot) -> sorted. A tap, Enter/Space or Skip
  // adds a toss (thrown up to the bin's mouth) before the fall.
  // pileIdx = place in the shuffled pile; sortSlot = final sorted slot; slot = landing slot (-1 until binned);
  // armed = false while `from` holds it in place for one frame, so the CSS transition has a starting point.
  type Phase = "pile" | "hand" | "toss" | "fall" | "sorted";
  interface Item {
    id: number; grade: number; garment: Garment;
    pileIdx: number; sortSlot: number; slot: number;
    offX: number; offY: number; jr: number; jx: number;
    phase: Phase; armed: boolean; from: { x: number; y: number; r: number } | null; landed: boolean;
    dur: number; delay: number; ease: string; easeY: string;
  }

  /** One Item per icon, with a fixed seed so the pile looks the same on every visit. */
  function makeItems(): Item[] {
    const rnd = mulberry32(316);
    const list = icons.flatMap((r) => Array.from({ length: r.count }, () => ({ grade: r.grade, garment: r.garment })));
    // final order: looks new first (bottom of the bin), grouped by garment type inside each grade
    const sorted = [...list].sort((a, b) => b.grade - a.grade || ORDER.indexOf(a.garment) - ORDER.indexOf(b.garment));
    const items = sorted.map((d, i): Item => ({
      id: i, grade: d.grade, garment: d.garment, pileIdx: 0, sortSlot: i, slot: -1,
      offX: 0, offY: 0, jr: rnd() * 2 - 1, jx: rnd() * 2 - 1,
      phase: "pile", armed: true, from: null, landed: false, dur: 0, delay: 0, ease: "ease", easeY: "ease",
    }));
    // shuffle into the pile; the highest pileIdx sits on top and is grabbed first
    const order = items.map((d) => d.id);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    order.forEach((id, k) => { items[id].pileIdx = k; });
    for (const it of items) { const a = rnd() * Math.PI * 2, r = 0.25 + rnd() * 1.1; it.offX = Math.cos(a) * r; it.offY = Math.sin(a) * r * 0.8; }
    return items;
  }

  let items: Item[] = $state(makeItems());
  let nextSlot = 0;
  let sorted = $state(false);
  let dragging = $state(false);
  let pointer = $state({ x: 0, y: 0 });
  let overBin = $state(false);
  let missed = $state(false); // the last handful was let go away from the bin
  // "Tip it all in" was pressed: the rest of the pile is queued for the bin, a handful at a time. Until it has all gone
  // in, the pile can't be grabbed, tapped or tipped again, so no garment is ever queued twice.
  let pouring = $state(false);

  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const ms = (t: number) => (reduce ? 0 : t);
  let timers: ReturnType<typeof setTimeout>[] = [];
  const later = (t: number, fn: () => void) => { timers.push(setTimeout(fn, ms(t))); };
  onDestroy(() => timers.forEach(clearTimeout));

  // ---------------------------------------------------------------- layout (all in px; the svg is drawn 1:1)
  let W = $state(640);
  const wide = $derived(W >= 640);
  // narrow screens get fewer columns, a taller bin and the legend underneath, so each garment stays big enough to read
  const COLS = $derived(W >= 860 ? 12 : wide ? 10 : 9);
  const BIN_ROWS = $derived(Math.ceil(N / COLS));

  // pile: rows from the ground up, narrowing like a heap; they add up to N
  function heapRows(n: number) {
    const rows: number[] = [];
    let w = Math.ceil(Math.sqrt(n) * 1.55);
    for (let left = n; left > 0; left -= rows[rows.length - 1]) {
      rows.push(Math.min(w, left));
      w = Math.max(3, w - (rows.length > 6 ? 2 : 1));
    }
    return rows;
  }
  const HEAP = $derived(heapRows(N));

  const L = $derived.by(() => {
    const legendW = wide ? 200 : 0;
    const gutter = wide ? 0 : 0.8; // narrow: room left of the bin for the wearable bracket
    const pileW = wide ? Math.min(320, Math.max(220, W * 0.33)) : W;
    // widest row: [pile |] gutter + bin (COLS + 1.9 c) + rim overhang and handle (+ gap before the legend) [| legend]
    const span = gutter + COLS + 2 * PAD + 2 * TAPER + (wide ? 2.1 : 1.3);
    const c = Math.min(30, wide ? (W - pileW - 12 - legendW) / span : (W - 8) / span);
    const topW = c * (COLS + 2 * PAD + 2 * TAPER);
    const lidLen = topW + 0.6 * c;
    const lidHead = lidLen * Math.sin((LID_OPEN * Math.PI) / 180) + 0.6 * c;
    const pileTop = wide ? 0 : 1.6 * c;
    const pileH = (HEAP.length * 0.5 + 1.2) * c; // overlapping rows + a garment's height
    const binX = wide ? pileW + 12 + 0.3 * c : (gutter + 0.3) * c + 4;
    const rimY = (wide ? 0 : pileTop + pileH) + lidHead + LID * c;
    const topY = rimY + 0.5 * c;
    const botY = topY + (BIN_ROWS + HEAD + PAD) * c;
    const groundY = botY + 0.75 * c;
    const pileCx = wide ? pileW / 2 : W / 2;
    const pileBase = wide ? groundY - 0.55 * c : pileTop + pileH - 0.5 * c;
    const keyStep = Math.max(1.3 * c, 22);
    const legendTop = wide ? topY + 0.5 * c : groundY + 26; // narrow: a list under the bin
    return { c, topW, lidLen, binX, rimY, topY, botY, groundY, legendW, pileW, pileTop, pileH, pileCx, pileBase, keyStep,
      legendTop, H: wide ? groundY + 6 : legendTop + 4 * keyStep + 14, legendX: wide ? binX + topW + 1.6 * c : binX - 0.3 * c };
  });

  // the price tag goes on a garment in the condition most tagged garments were in, at the bin's bottom-right corner if it can
  const tagSlot = $derived.by(() => {
    const bySlot = [...items].sort((a, b) => a.sortSlot - b.sortSlot);
    return bySlot[COLS - 1]?.grade === facts.waste_price_tag_grade ? COLS - 1 : bySlot.findIndex((d) => d.grade === facts.waste_price_tag_grade);
  });

  const pilePos = $derived.by(() => {
    const { c, pileW, pileCx, pileBase } = L;
    const rnd = mulberry32(7);
    const dx = Math.min(0.7 * c, (pileW - 1.2 * c) / HEAP[0]);
    const out: { x: number; y: number; r: number }[] = [];
    HEAP.forEach((n, row) => {
      for (let k = 0; k < n; k++) {
        const x = pileCx + (k - (n - 1) / 2) * dx + (rnd() - 0.5) * dx * 0.8;
        const y = pileBase - row * 0.5 * c + (rnd() - 0.5) * 0.3 * c - Math.cos(((k + 0.5) / n - 0.5) * Math.PI) * 0.4 * c;
        out.push({ x, y, r: (rnd() - 0.5) * 70 });
      }
    });
    return out;
  });

  /** Centre of a bin slot. Slot 0 is bottom left; rows fill upward. */
  function slotPos(slot: number) {
    const { c, binX, botY } = L;
    const row = Math.floor(slot / COLS), col = slot % COLS;
    return { x: binX + (TAPER + PAD) * c + (col + 0.5) * c, y: botY - PAD * c - (row + 0.5) * c };
  }
  const mouth = $derived({ x: L.binX + L.topW / 2, y: L.rimY - 1.2 * L.c });

  /** Where a garment should be drawn now (position and rotation), based on its phase. */
  function pos(it: Item) {
    const { c } = L;
    if (!it.armed && it.from) return it.from;
    switch (it.phase) {
      case "pile": return pilePos[it.pileIdx];
      case "hand": return { x: pointer.x + it.offX * c, y: pointer.y + it.offY * c, r: it.jr * 25 };
      case "toss": return { x: mouth.x + it.offX * c * 1.6, y: mouth.y + it.offY * c * 0.6, r: it.jr * 40 };
      case "fall": { const p = slotPos(it.slot); return { x: p.x + it.jx * 0.08 * c, y: p.y, r: it.jr * 14 }; }
      case "sorted": return { ...slotPos(it.sortSlot), r: 0 };
    }
  }

  const inside = $derived(items.filter((d) => d.phase === "fall" || d.phase === "sorted").sort((a, b) => a.slot - b.slot));
  const outside = $derived(items.filter((d) => d.phase === "pile" || d.phase === "hand" || d.phase === "toss").sort((a, b) => a.pileIdx - b.pileIdx));
  const inPile = $derived(items.filter((d) => d.phase === "pile").sort((a, b) => b.pileIdx - a.pileIdx));
  const binned = $derived(items.filter((d) => d.slot >= 0).length);
  const revealed = $derived(new Set(items.filter((d) => d.landed).map((d) => d.grade)));
  const lidOpen = $derived(!done && (dragging || binned > 0 || overBin));
  $effect(() => { placed = binned; }); // the card's lock counts along

  const pileBox = $derived.by(() => {
    const ps = inPile.map((d) => pilePos[d.pileIdx]);
    if (!ps.length) return null;
    const c = L.c;
    const x0 = Math.min(...ps.map((p) => p.x)) - 0.7 * c, x1 = Math.max(...ps.map((p) => p.x)) + 0.7 * c;
    const y0 = Math.min(...ps.map((p) => p.y)) - 0.7 * c, y1 = Math.max(...ps.map((p) => p.y)) + 0.7 * c;
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  });

  // ---------------------------------------------------------------- moving garments
  function grab() { return inPile.slice(0, HANDFUL); }

  /** Send a handful to the next free slots; `toss` first throws it up to the bin's mouth. A garment that already has a
   *  slot is skipped: giving it a second one would put it past the last slot, in a row floating above the bin. */
  function intoBin(hand: Item[], toss: boolean) {
    hand.filter((it) => it.slot < 0).forEach((it, k) => {
      it.slot = nextSlot++;
      const fall = () => {
        it.from = pos(it); it.armed = false; it.phase = "fall";
        it.dur = ms(520 + (1 - it.slot / N) * 260); it.delay = 0; it.ease = "cubic-bezier(.3,.4,.6,1)"; it.easeY = "cubic-bezier(.55,0,.9,.5)";
        requestAnimationFrame(() => requestAnimationFrame(() => { it.armed = true; }));
        later(it.dur + 40, () => { it.landed = true; if (items.every((d) => d.landed)) finish(); });
      };
      if (toss) {
        it.phase = "toss"; it.dur = ms(460); it.delay = ms(k * 28); it.ease = "cubic-bezier(.4,.2,.6,1)"; it.easeY = "cubic-bezier(.1,.8,.3,1)";
        later(420 + k * 28, fall);
      } else later(k * 30, fall);
    });
  }

  /** Once everything has landed: pause, sort into condition bands, then set `done`. */
  function finish() {
    if (sorted) return;
    sorted = true;
    later(700, () => {
      for (const it of items) { it.phase = "sorted"; it.dur = ms(1000); it.delay = ms(Math.random() * 450); it.ease = it.easeY = "cubic-bezier(.65,0,.35,1)"; }
      later(1600, () => { done = true; });
    });
  }

  // for readers who want the data fast: tip the rest of the pile in, a handful at a time, without dragging
  function pourRest() {
    if (pouring) return;
    pouring = true; missed = false;
    const rest = [...inPile];
    for (let i = 0; i < rest.length; i += HANDFUL) {
      const batch = rest.slice(i, i + HANDFUL);
      later((i / HANDFUL) * 450, () => intoBin(batch, true));
    }
  }

  function reset() {
    timers.forEach(clearTimeout); timers = [];
    items = makeItems(); nextSlot = 0; sorted = false; done = false; dragging = false; missed = false; pouring = false;
    hover = null; pinned = null;
  }

  let svgEl: SVGSVGElement;
  let down = { x: 0, y: 0, t: 0 };
  let hand: Item[] = [];
  const local = (e: PointerEvent) => { const r = svgEl.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const isOverBin = (p: { x: number; y: number }) => p.x > L.binX - L.c && p.x < L.binX + L.topW + L.c && p.y < L.botY;

  // Drag and drop. A short press without movement counts as a tap and tosses the handful in.
  function onDown(e: PointerEvent) {
    if (!inPile.length || pouring) return;
    // capture on the svg, not the pile's hit area: grabbing the last handful removes that element mid-drag
    svgEl.setPointerCapture(e.pointerId);
    pointer = local(e); down = { ...pointer, t: performance.now() };
    hand = grab(); dragging = true; missed = false;
    hand.forEach((it, k) => { it.phase = "hand"; it.dur = ms(120 + k * 14); it.delay = 0; it.ease = it.easeY = "cubic-bezier(.2,.8,.3,1)"; });
  }
  function onMove(e: PointerEvent) {
    if (!dragging) return;
    pointer = local(e); overBin = isOverBin(pointer);
  }
  function onUp(e: PointerEvent) {
    if (!dragging) return;
    dragging = false; overBin = false;
    const p = local(e);
    const tap = Math.hypot(p.x - down.x, p.y - down.y) < 6 && performance.now() - down.t < 400;
    if (tap || isOverBin(p)) intoBin(hand, tap);
    else {
      missed = e.type === "pointerup";
      hand.forEach((it) => { it.phase = "pile"; it.dur = ms(450); it.delay = 0; it.ease = it.easeY = "cubic-bezier(.3,.7,.3,1)"; });
    }
    hand = [];
  }
  function onKey(e: KeyboardEvent) {
    if ((e.key === "Enter" || e.key === " ") && inPile.length && !pouring) { e.preventDefault(); missed = false; intoBin(grab(), true); }
  }

  // ---------------------------------------------------------------- guide: an arrow from the pile to the bin's mouth
  const guide = $derived.by(() => {
    if (!pileBox) return "";
    const { c, binX, topW, rimY, pileCx, pileTop, pileH } = L;
    const lidTop = rimY - LID * c;
    if (!wide) return `M${pileCx},${pileTop + pileH + 0.2 * c} V${lidTop - 0.5 * c}`;
    const x0 = pileCx, y0 = pileBox.y - 38, x1 = binX + topW * 0.3, y1 = lidTop - 0.6 * c;
    return `M${x0},${y0} Q${x0},${y1 - 2.5 * c} ${x1},${y1}`;
  });

  // ---------------------------------------------------------------- legend and labels
  const counts = $derived(new Map([1, 2, 3, 4, 5].map((g) => [g, items.filter((d) => d.grade === g).length])));
  const byGrade = $derived(new Map(condition.map((d) => [d.grade, d])));
  const legendY = $derived.by(() => {
    const { c, botY, keyStep, legendTop } = L;
    if (!wide || !sorted || !done) return new Map([1, 2, 3, 4, 5].map((g) => [g, legendTop + (g - 1) * keyStep]));
    // align each label with the middle of its band, then push apart from the bottom up
    let start = 0;
    const ys = new Map<number, number>();
    let prev = Infinity;
    for (const g of [5, 4, 3, 2, 1]) {
      const n = counts.get(g) ?? 0;
      let y = botY - PAD * c - ((start + n / 2) / COLS) * c;
      y = Math.min(y, prev - 20);
      ys.set(g, y); prev = y; start += n;
    }
    return ys;
  });
  const tagTotal = $derived(condition.reduce((s, d) => s + d.price_tag, 0));
  const wearable = $derived((counts.get(4) ?? 0) + (counts.get(5) ?? 0));
  const wearTop = $derived(L.botY - PAD * L.c - (wearable / COLS) * L.c);

  // ---------------------------------------------------------------- legend highlight
  // Hovering (or keyboard-focusing) a key picks out its garments and dims the rest; a click or tap pins it, so it works on
  // phones too. A condition only matches garments that have landed, so the highlight never shows a colour early.
  type Pick = { kind: "grade"; v: number } | { kind: "garment"; v: Garment };
  const gradePick = (v: number): Pick => ({ kind: "grade", v });
  const garmentPick = (v: Garment): Pick => ({ kind: "garment", v });
  let hover = $state<Pick | null>(null);
  let pinned = $state<Pick | null>(null);
  const hl = $derived(hover ?? pinned);
  const same = (a: Pick | null, b: Pick) => !!a && a.kind === b.kind && a.v === b.v;
  const picks = (it: Item, p: Pick) => (p.kind === "garment" ? it.garment === p.v : it.landed && it.grade === p.v);
  const lit = (it: Item) => !hl || picks(it, hl);
  const pin = (p: Pick) => { pinned = same(pinned, p) ? null : p; };
  // keyboard focus previews like hover; a mouse click also focuses the key, so only :focus-visible counts
  const focusPick = (e: FocusEvent, p: Pick) => { if ((e.currentTarget as Element).matches(":focus-visible")) hover = p; };
  const hlText = $derived.by(() => {
    const p = hl;
    if (!p) return "";
    const label = p.kind === "grade" ? byGrade.get(p.v)?.label ?? "" : SHAPES[p.v].name;
    const n = items.filter((it) => picks(it, p)).length;
    return n ? `${n} of ${N} garments: ${label}` : `${label}: none in the bin yet`;
  });

  // ---------------------------------------------------------------- tooltip
  let tip = $state<{ x: number; y: number; it: Item } | null>(null);
  const showTip = (e: PointerEvent, it: Item) => { if (it.landed && !dragging) tip = { x: e.clientX, y: e.clientY, it }; };

  const iconScale = $derived((L.c * 0.92) / 24);
  const binPath = $derived.by(() => {
    const { c, binX, topW, topY, botY } = L;
    const t = TAPER * c, r = 0.5 * c;
    return `M${binX},${topY} H${binX + topW} L${binX + topW - t},${botY - r} Q${binX + topW - t},${botY} ${binX + topW - t - r},${botY}
      H${binX + t + r} Q${binX + t},${botY} ${binX + t},${botY - r} Z`;
  });
</script>

<!-- the text never changes: its numbers sit behind the same lock as the title until every garment is in the bin, and
     what to do is said by the title's lock, the arrow on the pile and the status line, so nothing here goes out of date -->
<p class="headline">
  In Norway's "textile waste, not for reuse" stream, <Locked locked={!done} note={LOCK_NOTE}><strong>{Math.round(facts.waste_wearable_share * 100)} in 100</strong></Locked>
  graded garments were still wearable (minor signs of use, or looking new: grades 4–5 of 5), including
  <Locked locked={!done} note={LOCK_NOTE}><strong>{Math.round(facts.waste_looks_new_share * 100)} in 100</strong></Locked> that looked new.
</p>
<p class="sub">
  {N} garments standing in for the {fmtInt(facts.waste_garments_graded)} that researchers hand-graded from Norway's
  "textile waste, not for reuse" bins.
</p>

<ul class="legend shapes" aria-label="Garment shapes: hover or tap one to find those garments">
  {#each ORDER as g (g)}
    {@const p = garmentPick(g)}
    <li>
      <button type="button" class="pick" class:sel={same(hl, p)} class:off={hl?.kind === "garment" && !same(hl, p)} aria-pressed={same(pinned, p)}
        onpointerenter={() => (hover = p)} onpointerleave={() => (hover = null)}
        onfocus={(e) => focusPick(e, p)} onblur={() => (hover = null)} onclick={() => pin(p)}>
        <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d={SHAPES[g].d} class="shape-key" />{#if SHAPES[g].detail}<path d={SHAPES[g].detail} class="detail" />{/if}</svg>{SHAPES[g].name}
      </button>
    </li>
  {/each}
</ul>

<div class="stage" bind:clientWidth={W}>
  <svg bind:this={svgEl} width={W} height={L.H} viewBox="0 0 {W} {L.H}" role="group"
    aria-label="Bin of {N} garments from Norway's textile waste, by condition" class:dragging
    onpointermove={onMove} onpointerup={onUp} onpointercancel={onUp} onlostpointercapture={onUp}>
    <defs>
      <clipPath id="wb-body"><path d={binPath} /></clipPath>
      {#each ORDER as g (g)}<clipPath id="{uid}-{g}"><path d={SHAPES[g].d} /></clipPath>{/each}
    </defs>

    <!-- wear marks in the 24-unit icon box, worse with each grade, kept inside the garment's outline (5 = none) -->
    {#snippet wear(grade: number, garment: Garment, j: number, k: number)}
      {@const x = SHAPES[garment].at[0] + j * 1.2}
      {@const y = SHAPES[garment].at[1] + k}
      <g class="wear" clip-path="url(#{uid}-{garment})">
        {#if grade === 4}
          <circle class="pill" cx={x - 2.2} cy={y + 1} r="1" /><circle class="pill" cx={x + 1.6} cy={y - 1.6} r=".9" /><circle class="pill" cx={x + 2.4} cy={y + 2.2} r="1" />
        {:else if grade === 3}
          <path class="stain" d="M{x - 2.4},{y - 0.4}c1.2-2 3.8-1.6 4.2.2c.4 1.6-.6 3-2.2 3c-1.4.1-2.4-.8-2.6-1.6c-.6-.4-.2-1.2.6-1.6Z" />
        {:else if grade === 2}
          <path class="rip" d="M{x - 4},{y - 2.2}l1.5 1.7.7-1.6 1.5 2.1.8-1.4 1.5 2.3 1.1-1.1" />
        {:else if grade === 1}
          <circle class="hole" cx={x - 2.4} cy={y - 1.4} r="2" /><circle class="hole" cx={x + 2.4} cy={y + 2.4} r="1.5" /><circle class="hole" cx={x + 2.8} cy={y - 3} r="1" />
          <path class="rip" d="M{x - 4.2},{y + 3}l1.4-1.1.8 1.3 1.3-1" />
        {/if}
      </g>
    {/snippet}

    <!-- ground, wheels, handle and body -->
    <line class="ground" x1={wide ? 0 : L.binX - L.c} x2={wide ? W - L.legendW - 8 : L.binX + L.topW + L.c} y1={L.groundY - 0.5} y2={L.groundY - 0.5} />
    {#each [L.binX + (TAPER + 1.1) * L.c, L.binX + L.topW - (TAPER + 1.1) * L.c] as wx}
      <circle class="wheel" cx={wx} cy={L.groundY - 0.62 * L.c} r={0.62 * L.c} />
      <circle class="hub" cx={wx} cy={L.groundY - 0.62 * L.c} r={0.2 * L.c} />
    {/each}
    <path class="handle" d="M{L.binX + L.topW + 0.25 * L.c},{L.rimY + 0.15 * L.c} h{0.75 * L.c} v{1.1 * L.c}" />
    <path d={binPath} class="body" class:target={overBin} />
    <g clip-path="url(#wb-body)" class="ribs">
      {#each [0.25, 0.5] as f}
        <line x1={L.binX + f * TAPER * L.c} x2={L.binX + TAPER * L.c * (1 + f)} y1={L.topY} y2={L.botY} />
        <line x1={L.binX + L.topW - f * TAPER * L.c} x2={L.binX + L.topW - TAPER * L.c * (1 + f)} y1={L.topY} y2={L.botY} />
      {/each}
    </g>

    <!-- the empty space in the bin says what it is for, and how much is still to go -->
    {#if inPile.length}
      <g class="drop-zone" class:target={overBin}>
        <text x={L.binX + L.topW / 2} y={L.topY + 2 * L.c} text-anchor="middle">
          {overBin ? "Let go!" : binned === 0 ? "Drop clothes here" : `${inPile.length} still to go`}
        </text>
      </g>
    {/if}

    <!-- garments inside the bin -->
    {#each inside as it (it.id)}
      {@const p = pos(it)}
      <g class="item" class:landed={it.landed} style:transform="translateX({p.x}px)"
        style:transition="transform {it.armed ? it.dur : 0}ms {it.ease} {it.delay}ms"
        role="img" aria-label="{SHAPES[it.garment].name}: {byGrade.get(it.grade)?.label}"
        onpointerenter={(e) => showTip(e, it)} onpointermove={(e) => showTip(e, it)} onpointerleave={() => (tip = null)}>
        <g class="y" style:transform="translateY({p.y}px) rotate({p.r}deg)" style:transition="transform {it.armed ? it.dur : 0}ms {it.easeY} {it.delay}ms">
        <g transform="scale({iconScale}) translate(-12,-12)" class="art" class:dim={!lit(it)}>
          <path d={SHAPES[it.garment].d} class="shape" class:g3={it.grade === 3} style:--fill="var(--grade-{it.grade})" />
          {#if SHAPES[it.garment].detail}<path d={SHAPES[it.garment].detail} class="detail" />{/if}
          {@render wear(it.grade, it.garment, it.jx, it.jr)}
          {#if it.sortSlot === tagSlot && it.landed}
            <g class="tag"><path d="M15.5 6.5 19 3" /><path d="M18.4 1.2l4.6-.8.8 4.6-5.2 6.2-5.4-4.6Z" /><circle cx="21.6" cy="2.6" r=".8" /></g>
          {/if}
        </g>
        </g>
      </g>
    {/each}

    <!-- rim and lid (in front of the garments inside) -->
    <rect class="rim" x={L.binX - 0.3 * L.c} y={L.rimY} width={L.topW + 0.6 * L.c} height={RIM * L.c} rx={0.22 * L.c} />
    <g class="lid" style:transform-origin="{L.binX + L.topW + 0.3 * L.c}px {L.rimY}px"
      style:transform="rotate({lidOpen ? LID_OPEN : 0}deg)">
      <rect x={L.binX - 0.3 * L.c} y={L.rimY - LID * L.c} width={L.lidLen} height={LID * L.c} rx={0.3 * L.c} />
      {#if L.c >= 24}
        <text class="lid-text" x={L.binX + L.topW / 2} y={L.rimY - (LID * L.c) / 2} dy="0.35em" text-anchor="middle">Textile waste</text>
      {/if}
    </g>

    <!-- the pile, and garments in hand or in the air -->
    {#if pileBox && !sorted && !pouring}
      <rect class="pile-hit" x={pileBox.x} y={pileBox.y} width={pileBox.w} height={pileBox.h} rx="12"
        role="button" tabindex="0" aria-label="Pile of {inPile.length} garments. Press Enter to drop a handful into the bin."
        onpointerdown={onDown} onkeydown={onKey} />
    {/if}
    {#each outside as it (it.id)}
      {@const p = pos(it)}
      <g class="item loose" style:transform="translateX({p.x}px)" style:transition="transform {it.dur}ms {it.ease} {it.delay}ms">
        <g class="y" style:transform="translateY({p.y}px) rotate({p.r}deg)" style:transition="transform {it.dur}ms {it.easeY} {it.delay}ms">
          <!-- the pile never fades with the legend highlight: it hasn't been sorted yet, so it stays solid -->
          <g transform="scale({iconScale}) translate(-12,-12)">
            <path d={SHAPES[it.garment].d} class="shape" />
            {#if SHAPES[it.garment].detail}<path d={SHAPES[it.garment].detail} class="detail" />{/if}
          </g>
        </g>
      </g>
    {/each}
    {#if pileBox && !dragging && !pouring}
      <defs>
        <marker id="{uid}-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">
          <path class="guide-head" d="M0,0 L10,5 L0,10 Z" />
        </marker>
      </defs>
      <path class="guide" d={guide} marker-end="url(#{uid}-arrow)" />
      <!-- narrow: the pile touches the top of the chart, so the hint sits beside the arrow, under the pile -->
      <text class="hint" class:missed x={wide ? L.pileCx : L.pileCx + 12} y={wide ? pileBox.y - 12 : L.pileTop + L.pileH + 1.4 * L.c}
        text-anchor={wide ? "middle" : "start"}>
        {missed ? "Missed! Let go over the bin" : binned === 0 ? "Drag me to the bin" : "Keep going!"}
      </text>
    {/if}

    <!-- condition legend: a list while pouring, then one label per band -->
    {#each [1, 2, 3, 4, 5] as g (g)}
      {@const p = gradePick(g)}
      <g class="key" class:on={revealed.has(g)} class:sel={same(hl, p)} class:off={hl?.kind === "grade" && !same(hl, p)}
        style:transform="translate({L.legendX}px,{legendY.get(g)}px)"
        role="button" tabindex="0" aria-pressed={same(pinned, p)} aria-label="{byGrade.get(g)?.label}: find these garments in the bin"
        onpointerenter={() => (hover = p)} onpointerleave={() => (hover = null)}
        onfocus={(e) => focusPick(e, p)} onblur={() => (hover = null)} onclick={() => pin(p)}
        onkeydown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pin(p); } }}>
        <!-- a hit area the width of the label, so the key doesn't flicker between the icon and the text -->
        <rect class="key-hit" x="-4" y="-11" width={wide ? L.legendW - 4 : Math.min(280, W - L.legendX)} height="22" rx="6" />
        <g transform="translate(11,0) scale({22 / 24}) translate(-12,-12)">
          <path d={SHAPES.tee.d} class="shape" class:g3={g === 3} style:--fill="var(--grade-{g})" />{@render wear(g, "tee", 0, 0)}
        </g>
        <text x="28" dy="0.35em">{#if done}<tspan class="n">{Math.round(byGrade.get(g)?.per100 ?? 0)}%</tspan><tspan dx="0.35em">{byGrade.get(g)?.label}</tspan>{:else}{byGrade.get(g)?.label}{/if}</text>
      </g>
    {/each}

    <!-- wearable bracket, once sorted. Wide: labelled beside it, in the pile's old space. Narrow: the label fills the
         space the pile left above the bin. -->
    {#if done}
      <g class="bracket">
        <path d="M{L.binX - 0.4 * L.c},{L.botY - PAD * L.c} h{-0.35 * L.c} V{wearTop} h{0.35 * L.c}" />
        {#if wide}
          <text x={L.binX - 1 * L.c} y={(L.botY - PAD * L.c + wearTop) / 2} text-anchor="end">
            <tspan class="n" dy="-0.2em">{Math.round(facts.waste_wearable_share * 100)} in 100 wearable</tspan>
            <tspan x={L.binX - 1 * L.c} dy="1.4em">including {Math.round(facts.waste_looks_new_share * 100)} in 100 that looked new</tspan>
          </text>
        {:else}
          <text class="callout" x={W / 2} y={L.pileTop + L.pileH / 2} text-anchor="middle">
            <tspan class="n">{Math.round(facts.waste_wearable_share * 100)} in 100 wearable</tspan>
            <tspan x={W / 2} dy="1.5em">including {Math.round(facts.waste_looks_new_share * 100)} in 100 that looked new</tspan>
          </text>
        {/if}
      </g>
    {/if}
  </svg>
</div>

<div class="controls">
  {#if done}
    <button onclick={reset}>Empty the bin and try again</button>
  {:else if inPile.length && !dragging && !pouring}
    <button class="skip" onclick={pourRest}>Skip: tip it all in</button>
  {/if}
  <span class="status" aria-live="polite">{hl ? hlText : done ? "Sorted: looks new at the bottom, beyond repair at the top. Hover or tap a key to pick those garments out."
    : binned === 0 ? `Drag the pile into the bin a handful at a time, or tap it (${Math.ceil(N / HANDFUL)} handfuls)` : `${binned} of ${N} garments in the bin`}</span>
</div>

<p class="note">
  Each garment stands for about {Math.round(facts.waste_garments_graded / N)} graded garments. Wear marks show condition:
  pilling, a stain, a rip, holes. Condition 4–5 of 5 (minor signs of use, or looks new) counts as wearable.
  Percentages come from all {fmtInt(facts.waste_garments_graded)} graded garments; the icons round them to whole garments.
  About 1 in {Math.round(1 / facts.waste_price_tag_share)} still had its price tag on, hence {N} garments and one tag.
</p>

{#if tip}
  <Tooltip x={tip.x} y={tip.y} visible={true}>
    <div class="tt-head">{SHAPES[tip.it.garment].name}</div>
    <div>{byGrade.get(tip.it.grade)?.label} (condition {tip.it.grade} of 5)</div>
    {#if tip.it.sortSlot === tagSlot}<div class="tt-dim">Still had its price tag on</div>{/if}
  </Tooltip>
{/if}

<details class="table">
  <summary>Show the data</summary>
  <table>
    <thead><tr><th>Condition</th><th>Garments</th><th>Per 100</th><th>Wearable</th><th>Price tag on</th></tr></thead>
    <tbody>
      {#each [...condition].sort((a, b) => b.grade - a.grade) as d (d.grade)}
        <tr><td>{d.grade} · {d.label}</td><td>{fmtInt(d.count)}</td><td>{d.per100}</td><td>{d.wearable ? "yes" : "no"}</td><td>{fmtInt(d.price_tag)}</td></tr>
      {/each}
    </tbody>
    <tfoot>
      <tr><td>All graded</td><td>{fmtInt(facts.waste_garments_graded)}</td><td>100</td><td>{fmtShare(facts.waste_wearable_share)}</td><td>{fmtInt(tagTotal)}</td></tr>
    </tfoot>
  </table>
</details>

<style>
  .legend { display: flex; flex-wrap: wrap; gap: 6px 16px; list-style: none; margin: 0 0 8px; padding: 0; font-size: var(--t-label); color: var(--muted); }
  .legend li { display: flex; }
  .shape-key { fill: none; stroke: var(--muted); stroke-width: 1.6; stroke-linejoin: round; }
  /* garment-type keys: buttons that look like legend entries */
  .pick {
    display: flex; align-items: center; gap: 6px; margin: -2px -6px; padding: 2px 6px; border: 0; border-radius: 6px;
    font: inherit; color: inherit; background: none; cursor: pointer; transition: opacity 200ms, background 200ms;
  }
  .pick:hover, .pick.sel { color: var(--ink); background: var(--wash); }
  .pick.sel .shape-key { stroke: var(--ink); }
  .pick.off { opacity: 0.45; }
  .pick[aria-pressed="true"] { box-shadow: inset 0 0 0 1px var(--muted); }
  .pick:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }

  .stage { width: 100%; }
  svg { display: block; overflow: visible; user-select: none; -webkit-user-select: none; }
  svg.dragging { cursor: grabbing; }

  .ground { stroke: var(--axis); stroke-width: 1; }
  .wheel { fill: var(--bin); }
  .hub { fill: var(--card); }
  .handle { fill: none; stroke: var(--bin); stroke-width: 5; stroke-linecap: round; stroke-linejoin: round; }
  .body { fill: var(--card); stroke: var(--bin); stroke-width: 3; stroke-linejoin: round; transition: fill 200ms; }
  .body.target { fill: color-mix(in srgb, var(--bin) 8%, var(--card)); }
  .ribs line { stroke: var(--bin); stroke-width: 1.5; opacity: 0.35; }
  .rim { fill: var(--bin); }
  .lid { transition: transform 450ms cubic-bezier(.3,1.4,.5,1); }
  .lid rect { fill: var(--bin); }
  .lid-text { fill: #fff; opacity: 0.9; font-weight: 600; letter-spacing: 0.04em; pointer-events: none; }

  .item, .item .y { will-change: transform; }
  .item .shape { fill: var(--card); stroke: var(--muted); stroke-width: 1.4; stroke-linejoin: round; vector-effect: non-scaling-stroke; transition: fill 260ms, stroke 260ms; }
  .item.landed .shape { fill: var(--fill); stroke: var(--card); stroke-width: 2; }
  .detail { fill: none; stroke: var(--muted); stroke-width: 1.2; vector-effect: non-scaling-stroke; }
  .item.landed .detail { stroke: var(--card); opacity: 0.8; }
  /* the light grey keeps the condition scale colour-blind safe; a darker edge keeps those garments visible on the card */
  .item.landed .shape.g3, .key .shape.g3 { stroke: var(--faint); stroke-width: 1.2; }
  .wear { pointer-events: none; opacity: 0; transition: opacity 260ms; }
  .item.landed .wear, .key .wear { opacity: 1; }
  .hole { fill: var(--card); }
  .pill { fill: var(--card); opacity: 0.9; }
  .stain { fill: var(--ink); opacity: 0.3; }
  .rip { fill: none; stroke: var(--card); stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; vector-effect: non-scaling-stroke; }
  .loose { pointer-events: none; }
  /* legend highlight: everything that doesn't match fades back */
  .art { transition: opacity 200ms; }
  .art.dim { opacity: 0.12; }
  .tag path { fill: var(--card); stroke: var(--ink); stroke-width: 1; vector-effect: non-scaling-stroke; stroke-linejoin: round; }
  .tag path:first-child { fill: none; }
  .tag circle { fill: var(--ink); }

  .pile-hit { fill: transparent; cursor: grab; touch-action: none; outline: none; }
  .pile-hit:hover, .pile-hit:focus-visible { fill: var(--wash); }
  .pile-hit:focus-visible { stroke: var(--series-1); stroke-width: 2; stroke-dasharray: 4 3; }
  .hint { fill: var(--ink); font-weight: 600; pointer-events: none; animation: bob 1.6s ease-in-out infinite; }
  .hint.missed { fill: var(--worse); }
  .guide { fill: none; stroke: var(--worse); stroke-width: 2.5; stroke-dasharray: 7 6; stroke-linecap: round; pointer-events: none; animation: march 900ms linear infinite; }
  .guide-head { fill: var(--worse); }
  @keyframes march { to { stroke-dashoffset: -13; } }
  .drop-zone { pointer-events: none; }
  .drop-zone text { fill: var(--muted); font-weight: 600; }
  .drop-zone.target text { fill: var(--ink); }
  @keyframes bob { 50% { transform: translateY(3px); } }

  .key { opacity: 0.35; transition: opacity 300ms, transform 900ms cubic-bezier(.65,0,.35,1); cursor: pointer; outline: none; }
  .key.on { opacity: 1; }
  .key.off { opacity: 0.3; }
  .key-hit { fill: transparent; transition: fill 200ms; }
  .key:hover .key-hit, .key.sel .key-hit { fill: var(--wash); }
  .key[aria-pressed="true"] .key-hit { stroke: var(--muted); stroke-width: 1; }
  .key:focus-visible .key-hit { stroke: var(--series-1); stroke-width: 2; }
  .key .shape { fill: var(--fill); stroke: var(--card); stroke-width: 2; vector-effect: non-scaling-stroke; }
  .key text { fill: var(--ink); }
  .n { font-weight: 600; }
  .bracket path { fill: none; stroke: var(--ink); stroke-width: 1.5; }
  .bracket text { fill: var(--ink); }
  .bracket tspan:not(.n) { fill: var(--muted); }
  .callout { font-size: var(--t-body); }
  .bracket, .key text tspan { animation: fade 500ms ease both; }
  @keyframes fade { from { opacity: 0; } }

  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 12px; }
  .controls button {
    font: inherit; font-size: var(--t-body); color: var(--ink); background: var(--card); border: 1px solid var(--rule);
    border-radius: 8px; padding: 6px 12px; cursor: pointer;
  }
  .controls button:hover { border-color: var(--muted); }
  .controls .skip { font-size: var(--t-label); color: var(--muted); border-style: dashed; }
  .controls button:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
  .status { font-size: var(--t-label); color: var(--muted); font-variant-numeric: tabular-nums; }

  tfoot td { font-weight: 600; color: var(--ink); }

  .tt-head { font-weight: 600; margin-bottom: 2px; }
  .tt-dim { opacity: 0.75; }

  @media (prefers-reduced-motion: reduce) {
    .item, .item .y, .key, .lid, .art, .pick { transition: none !important; }
    .hint, .guide { animation: none; }
  }
</style>
