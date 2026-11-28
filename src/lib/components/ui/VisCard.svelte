<!-- One storyboard frame: numbered kicker, title (the frame's question or claim), then the chart or placeholder.
`blurTitle` keeps a title that gives the answer away unreadable (but in place, so nothing moves) until the chart says so. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props { title: string; frame: number; id?: string; blurTitle?: boolean; children: Snippet }
  let { title, frame, id, blurTitle = false, children }: Props = $props();
</script>

<article {id} data-frame={frame}>
  <p class="kicker">Frame {frame}</p>
  <!-- only the words blur; the accent bar stays sharp -->
  <h3><span class:blurred={blurTitle}>{title}</span></h3>
  {@render children()}
</article>

<style>
  article { background: var(--card); border: 1px solid var(--rule); border-radius: 12px; padding: 24px; margin-bottom: 28px; scroll-margin-top: 72px; }
  @media (max-width: 520px) { article { padding: 16px; } }
  .kicker {
    display: inline-block; margin: 0 0 8px; padding: 2px 10px; border-radius: 999px;
    font-size: var(--t-label); font-weight: 600;
    background: var(--accent, var(--series-1)); color: var(--accent-ink, #fff);
  }
  h3 { margin: 0 0 12px; padding-left: 12px; border-left: 4px solid var(--accent, var(--series-1)); font-size: var(--t-title); font-weight: 600; line-height: 1.25; }
  h3 span { display: block; transition: filter 900ms ease, opacity 900ms ease; }
  h3 .blurred { filter: blur(7px); opacity: 0.6; user-select: none; }
  @media (prefers-reduced-motion: reduce) { h3 span { transition: none; } }
</style>
