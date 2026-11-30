// Garment icons shared by frame 6 (the recycling sieves) and frame 7 (the waste bin), so the same kinds of clothes look
// the same in both. Each path sits in a 24-unit box centred on (12, 12); `at` is a point on the garment's body where
// marks (wear in frame 7, the reason it was caught in frame 6) go. Product-type codes map to these in build_data.py.
import type { Garment } from "../../data/types";

export const SHAPES: Record<Garment, { d: string; detail?: string; name: string; at: [number, number] }> = {
  tee: { name: "T-shirt, top or shirt", d: "M8 3 4.5 4.5 1.5 9 4.5 10.8 6 9.6V21h12V9.6l1.5 1.2L22.5 9 19.5 4.5 16 3c-1.6 2.2-6.4 2.2-8 0Z", at: [12, 15] },
  sweater: { name: "Sweater or cardigan", d: "M8 3 4.5 4 2.2 9.5 1.6 20.5h3L6 11.5V21h12v-9.5l1.4 9h3l-.6-11L19.5 4 16 3c-1.6 2-6.4 2-8 0Z", detail: "M6 19.4h12", at: [12, 14] },
  jacket: { name: "Jacket or coat", d: "M8.5 2.5 4.5 4 2.2 9.5 1.6 20.5h3L6 11.5V21h12v-9.5l1.4 9h3l-.6-11L19.5 4l-4-1.5L12 8Z", detail: "M12 8v13", at: [12, 15] },
  trousers: { name: "Trousers or shorts", d: "M6 2h12l1.6 20h-5.4L12 9.5 9.8 22H4.4Z", at: [12, 6.5] },
  dress: { name: "Dress or skirt", d: "M9 2h1.6l1.4 2.4L13.4 2H15l-.4 5.4 1.2 1.8L20.5 22h-17l4.7-12.8 1.2-1.8Z", at: [12, 16] },
  other: { name: "Other: hats, gloves, scarves, baby clothes…", d: "M8 2h6v11l5 3.5c2 1.6 1.4 5.2-1.6 5.3-.8 0-1.6-.3-2.4-.8L9.2 17C8.4 16.4 8 15.7 8 14.8Z", at: [11, 8] },
};
export const ORDER: Garment[] = ["tee", "sweater", "jacket", "dress", "trousers", "other"];

/** Deterministic random numbers (mulberry32), so a pile or a shuffle looks the same on every visit. */
export function mulberry32(a: number) {
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
