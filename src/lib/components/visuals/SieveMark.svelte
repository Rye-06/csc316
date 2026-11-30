<svelte:options namespace="svg" />

<!-- The mark frame 6 draws on a garment to show which recycling check stopped it, in the garment's 24-unit icon box and
clipped to its outline (`clip` = id of a clipPath with that garment's shape). The colour comes from `--fill` on a parent.
1 blend: two tones split down the middle · 2 lined or padded: a second seam inside · 3 hard parts: a zip ·
4 coated or decorated: sequins and a sparkle. -->
<script lang="ts">
  import { SHAPES } from "./garments";
  import type { Garment } from "../../data/types";

  interface Props { k: number; garment: Garment; clip: string }
  let { k, garment, clip }: Props = $props();
  const ax = $derived(SHAPES[garment].at[0]);
  const ay = $derived(SHAPES[garment].at[1]);
</script>

<g class="mark" clip-path="url(#{clip})">
  {#if k === 1}
    <rect x="12" y="0" width="12" height="24" class="half" />
    <path d="M12 0V24" class="seam" />
  {:else if k === 2}
    <path d={SHAPES[garment].d} transform="translate(12 12) scale(.62) translate(-12 -12)" class="lining" />
  {:else if k === 3}
    <path d="M{ax} {ay - 6}V{ay + 4}" class="zip" />
    <path d="M{ax - 1.3} {ay - 4.5}h2.6M{ax - 1.3} {ay - 2.5}h2.6M{ax - 1.3} {ay - 0.5}h2.6M{ax - 1.3} {ay + 1.5}h2.6" class="teeth" />
    <rect x={ax - 1.2} y={ay + 3} width="2.4" height="3" rx=".7" class="pull" />
  {:else if k === 4}
    <circle cx={ax - 3.2} cy={ay - 2.2} r="1.15" class="sq" /><circle cx={ax + 2.8} cy={ay - 3.6} r=".95" class="sq" />
    <circle cx={ax + 3.2} cy={ay + 1.8} r="1.15" class="sq" /><circle cx={ax - 1.6} cy={ay + 3.2} r=".95" class="sq" />
    <path d="M{ax} {ay - 2.2}l.6 1.6 1.6.6-1.6.6-.6 1.6-.6-1.6-1.6-.6 1.6-.6Z" class="sparkle" />
  {/if}
</g>

<style>
  .mark { pointer-events: none; }
  .half { fill: color-mix(in srgb, var(--fill) 45%, var(--card)); }
  .seam { stroke: var(--card); stroke-width: 1.2; vector-effect: non-scaling-stroke; }
  .lining { fill: none; stroke: var(--card); stroke-width: 1.3; stroke-dasharray: 2 1.6; vector-effect: non-scaling-stroke; }
  .zip { stroke: var(--ink); stroke-width: 1.4; vector-effect: non-scaling-stroke; }
  .teeth { stroke: var(--ink); stroke-width: 1; vector-effect: non-scaling-stroke; }
  .pull { fill: var(--ink); }
  .sq { fill: var(--card); }
  .sparkle { fill: var(--card); }
</style>
