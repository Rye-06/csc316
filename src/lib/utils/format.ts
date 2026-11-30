// Number formatting shared by the story text, charts, tooltips and tables, so figures read the same everywhere.
import { format } from "d3";

/** Whole number with thousands separators: 16464 -> "16,464" */
export const fmtInt = format(",.0f");
/** Exactly one decimal: 1.913 -> "1.9" */
export const fmtOne = format(",.1f");
/** Exactly two decimals: 1.913 -> "1.91" */
export const fmtTwo = format(",.2f");
/** Up to one decimal, trailing zero dropped: 130 -> "130", 17.7 -> "17.7" */
export const fmtNum = format(",.1~f");
/** Signed whole percent; values that round to zero print as "0%" (never "−0%"). */
export const fmtPct = (v: number) => {
  const r = Math.round(v);
  return r === 0 ? "0%" : `${r > 0 ? "+" : ""}${format(".0f")(r)}%`;
};
/** 0.689 -> "69%" */
export const fmtShare = (v: number) => `${Math.round(v * 100)}%`;
