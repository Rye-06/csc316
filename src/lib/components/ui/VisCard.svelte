<!-- One storyboard frame, in the "keep asking the next question" format (lecture 7): the question it answers (kicker),
the answer as a message (title), the chart, then a footer naming the dataset and the question it raises next.
`blurTitle` keeps a title that gives the answer away unreadable (but in place, so nothing moves) until the chart says so. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    title: string; frame: number; id?: string; blurTitle?: boolean; children: Snippet;
    question?: string; source?: string; next?: { q: string; href: string };
  }
  let { title, frame, id, blurTitle = false, children, question, source, next }: Props = $props();
</script>

<article {id} data-frame={frame}>
  <p class="kicker"><span class="fr">{frame}</span>{question ?? `Frame ${frame}`}</p>
  <!-- only the words blur; the accent bar stays sharp -->
  <h3><span class:blurred={blurTitle}>{title}</span></h3>
  {@render children()}
  {#if source || next}
    <footer>
      {#if source}<span class="src">Data: {source}</span>{/if}
      {#if next}<a class="next" href={next.href}>Next: {next.q} <span aria-hidden="true">↓</span></a>{/if}
    </footer>
  {/if}
</article>

<style>
  article { background: var(--card); border: 1px solid var(--rule); border-radius: 12px; padding: 24px; margin-bottom: 28px; scroll-margin-top: 72px; }
  @media (max-width: 520px) { article { padding: 16px; } }
  .kicker {
    display: inline-flex; align-items: center; gap: 8px; margin: 0 0 8px; padding: 2px 12px 2px 3px; border-radius: 999px;
    font-size: var(--t-label); font-weight: 600; background: color-mix(in srgb, var(--acc, var(--series-1)) 14%, var(--card));
    color: color-mix(in srgb, var(--acc, var(--series-1)) 80%, var(--ink));
  }
  .fr { display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: var(--acc, var(--series-1)); color: var(--card); font-size: 0.72rem; }
  h3 { margin: 0 0 12px; padding-left: 12px; border-left: 4px solid var(--acc, var(--series-1)); font-size: var(--t-title); font-weight: 600; line-height: 1.25; }
  h3 span { display: block; transition: filter 900ms ease, opacity 900ms ease; }
  h3 .blurred { filter: blur(7px); opacity: 0.6; user-select: none; }
  footer { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 8px 16px; margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--rule); font-size: var(--t-label); }
  .src { color: var(--faint); }
  .next { margin-left: auto; color: var(--ink); font-weight: 600; text-decoration: none; border-bottom: 2px solid var(--acc, var(--worse)); }
  .next:hover span { display: inline-block; animation: nudge 600ms ease-in-out infinite alternate; }
  @keyframes nudge { to { transform: translateY(3px); } }
  @media (prefers-reduced-motion: reduce) { h3 span { transition: none; } .next:hover span { animation: none; } }
</style>
