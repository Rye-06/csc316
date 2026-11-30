<!--
  Shared responsive SVG wrapper. Measures its container, applies margins, and hands the inner
  width/height to the visual through the `children` snippet, so each visual only draws.
  Use D3 for scales, axes and shapes, and Svelte for the DOM. The SVG is never laid out narrower than 280 units;
  in a smaller container it scales down.
-->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    /** outer height as a fraction of outer width */
    aspect?: number;
    /** fixed outer height in px; overrides aspect (for row-based layouts that shouldn't shrink with width) */
    height?: number;
    margin?: { top: number; right: number; bottom: number; left: number };
    /** accessible name for the chart: say what it shows, including the key values */
    label: string;
    /** draws inside the margins; width and height are the inner plot size */
    children: Snippet<[{ width: number; height: number }]>;
  }

  let { aspect = 0.6, height: fixedHeight, margin = { top: 24, right: 24, bottom: 48, left: 64 }, label, children }: Props = $props();

  let clientWidth = $state(640);
  const outerWidth = $derived(Math.max(280, clientWidth));
  const outerHeight = $derived(fixedHeight ?? Math.round(outerWidth * aspect));
  const width = $derived(outerWidth - margin.left - margin.right);
  const height = $derived(outerHeight - margin.top - margin.bottom);
</script>

<div class="frame" bind:clientWidth>
  <svg viewBox="0 0 {outerWidth} {outerHeight}" role="img" aria-label={label}>
    <g transform="translate({margin.left},{margin.top})">
      {@render children({ width, height })}
    </g>
  </svg>
</div>

<style>
  .frame { width: 100%; }
  svg { width: 100%; height: auto; display: block; }
</style>
