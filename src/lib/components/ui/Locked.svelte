<!-- Words in a frame's text that give its answer away (usually a number), kept unreadable behind the same lock as the
card's title until the reader finishes the frame's interaction. The lock sits on top of the blurred words instead of
beside them, so nothing moves when it opens: the sentence keeps its exact place and line breaks. Screen readers hear a
short note instead. -->
<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props { locked: boolean; note?: string; children: Snippet }
  let { locked, note = "hidden until you finish the chart", children }: Props = $props();
</script>

<span class="lk" class:on={locked}><span class="v" aria-hidden={locked}>{@render children()}</span><svg class="pad" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9.3" class="disc" /><g transform="translate(10 10) scale(.66) translate(-8 -8.25)"><path d="M5 7V5a3 3 0 0 1 6 0v2" class="shackle" /><rect x="3" y="7" width="10" height="7.5" rx="1.5" class="body" /></g></svg>{#if locked}<span class="sr">{note}</span>{/if}</span>

<style>
  .lk { position: relative; display: inline-block; white-space: nowrap; }
  .v { display: inline-block; transition: filter 700ms ease, opacity 700ms ease; }
  .on .v { filter: blur(5px); opacity: 0.6; user-select: none; }
  /* the badge: a disc in the card colour with an ink ring, like the lock on the card's title */
  .pad {
    position: absolute; left: 50%; top: 50%; width: 1.3em; height: 1.3em; pointer-events: none;
    opacity: 0; transform: translate(-50%, -50%) scale(0.6); transition: opacity 300ms ease, transform 300ms ease;
  }
  .on .pad { opacity: 1; transform: translate(-50%, -50%); }
  .disc { fill: var(--card); stroke: var(--ink); stroke-width: 1.2; }
  .shackle { fill: none; stroke: var(--ink); stroke-width: 1.8; }
  .body { fill: var(--ink); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  @media (prefers-reduced-motion: reduce) { :global(html:not(.motion)) .v, :global(html:not(.motion)) .pad { transition: none; } }
</style>
