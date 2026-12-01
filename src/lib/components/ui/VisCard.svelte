<!-- One storyboard frame, in the "keep asking the next question" format (lecture 7): the question it answers (kicker),
the answer as a message (title), the chart, then a footer naming the dataset.
`blurTitle` keeps a title that gives the answer away unreadable (but in place, so nothing moves) until the chart says so;
`lock` then says on top of it what the reader has to do, and how far along they are. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  // frame: storyboard number. question: kicker text. source: dataset credit in the footer. id: link target.
  interface Props {
    title: string; frame: number; id?: string; blurTitle?: boolean; children: Snippet;
    question?: string; source?: string;
    lock?: { text: string; done: number; total: number };
  }
  let { title, frame, id, blurTitle = false, children, question, source, lock }: Props = $props();
</script>

<article {id} data-frame={frame}>
  <p class="kicker"><span class="fr">{frame}</span>{question ?? `Frame ${frame}`}</p>
  <!-- only the words blur; the accent bar stays sharp -->
  <h3>
    <span class:blurred={blurTitle} aria-hidden={blurTitle}>{title}</span>
    {#if blurTitle && lock}
      <em class="lock">
        <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" stroke-width="1.8" /><rect x="3" y="7" width="10" height="7.5" rx="1.5" fill="currentColor" /></svg>
        {lock.text} <b>{lock.done}/{lock.total}</b>
        <i style:width="{(lock.done / lock.total) * 100}%"></i>
      </em>
    {/if}
  </h3>
  {@render children()}
  {#if source}
    <footer>Data: {source}</footer>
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
  .fr { display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--acc, var(--series-1)); color: var(--card); font-size: var(--t-label); }
  h3 { margin: 0 0 12px; padding-left: 12px; border-left: 4px solid var(--acc, var(--series-1)); font-size: var(--t-title); font-weight: 600; line-height: 1.25; }
  h3 { position: relative; }
  .lock {
    position: absolute; left: 12px; top: 50%; transform: translateY(-50%); display: flex; align-items: center; gap: 8px;
    max-width: calc(100% - 12px); padding: 4px 12px; overflow: hidden; border-radius: 999px; background: var(--card);
    border: 1px solid var(--ink); font-style: normal; font-size: var(--t-label); line-height: 1.3;
  }
  .lock svg { flex: none; }
  .lock b { font-variant-numeric: tabular-nums; }
  .lock i { position: absolute; left: 0; bottom: 0; height: 3px; background: var(--worse); transition: width 300ms ease; }
  h3 > span { display: block; transition: filter 900ms ease, opacity 900ms ease; }
  h3 .blurred { filter: blur(7px); opacity: 0.6; user-select: none; }
  footer { margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--rule); font-size: var(--t-label); color: var(--faint); }
  @media (prefers-reduced-motion: reduce) { :global(html:not(.motion)) :is(h3 > span, .lock i) { transition: none; } }
</style>
