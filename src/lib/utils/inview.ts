/** Svelte action: calls `enter` once, the first time at least `threshold` of the element is on screen.
 *  Charts use it to start their build-up animation only when the reader gets there. */
export function inview(node: Element, opts: { enter: () => void; threshold?: number }) {
  if (typeof IntersectionObserver === "undefined") { opts.enter(); return {}; }
  const io = new IntersectionObserver((entries) => {
    if (entries.some((e) => e.isIntersecting)) { io.disconnect(); opts.enter(); }
  }, { threshold: opts.threshold ?? 0.35 });
  io.observe(node);
  return { destroy: () => io.disconnect() };
}

/** Adding `?motion` to the URL plays the animations even when the OS asks for reduced motion (for demos and
 *  testing on machines with Windows "Animation effects" off). main.ts sets `html.motion` so the CSS follows. */
export const forceMotion = () => typeof location !== "undefined" && new URLSearchParams(location.search).has("motion");

/** True when the reader asked the OS for less motion: animations then jump straight to their end state. */
export const reducedMotion = () =>
  typeof window !== "undefined" && !forceMotion() && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
