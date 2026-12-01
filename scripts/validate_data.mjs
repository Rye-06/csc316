// Checks that the cleaned data in public/data is complete and agrees with itself, so every number the story prints
// (mostly from facts.json) matches the CSV the chart next to it draws. Runs in CI without Python:  npm run validate
// The Python pipeline runs the same kind of checks before writing; this guards against hand edits and stale files.
import { readFileSync } from "node:fs";
import { csvParse, autoType } from "d3";

const dir = new URL("../public/data/", import.meta.url);
const read = (f) => readFileSync(new URL(f, dir), "utf8");
const table = (f) => csvParse(read(f), autoType);
const facts = JSON.parse(read("facts.json"));

let failed = 0, passed = 0;
const check = (ok, msg) => { if (ok) passed++; else { failed++; console.error("FAIL", msg); } };
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const sum = (rows, k) => rows.reduce((s, r) => s + r[k], 0);

// every file the site loads, with the columns it reads
const schema = {
  "blends.csv": ["fabric", "co2_kg", "water_m3", "n_norway", "co2_vs_cotton_pct", "water_vs_cotton_pct"],
  "blend_steps.csv": ["fabric", "step", "co2_kg", "water_m3"],
  "growth.csv": ["series", "year", "value", "unit", "index", "source"],
  "eu_textile_waste.csv": ["sector", "year", "tonnes", "index"],
  "waste_condition.csv": ["grade", "label", "count", "per100", "wearable", "price_tag"],
  "waste_icons.csv": ["grade", "garment", "count"],
  "tshirt_stages.csv": ["material", "stage", "co2_kg", "water_m3"],
  "donations.csv": ["destination", "count", "per100", "of100"],
  "recycling_funnel.csv": ["step", "count", "per100", "left_of100"],
  "recycling_icons.csv": ["fails_at", "garment", "count"],
  "cleaning_log.csv": ["dataset", "step", "rows_before", "rows_after", "note"],
};
const T = {};
for (const [f, cols] of Object.entries(schema)) {
  T[f] = table(f);
  check(T[f].length > 0, `${f} is empty`);
  for (const c of cols) check(T[f].columns.includes(c), `${f} has no column ${c}`);
  for (const r of T[f]) for (const c of cols.filter((c) => c !== "note")) check(r[c] !== null && r[c] !== undefined && !Number.isNaN(r[c]), `${f}: missing ${c} in ${JSON.stringify(r)}`);
}

// frame 2: T-shirt stages; the 99% / 1% split in the headline
const st = T["tshirt_stages.csv"];
for (const m of ["cotton", "polyester", "wool"]) check(st.filter((r) => r.material === m).length === 4, `tshirt_stages: ${m} needs 4 stages`);
const sewing = sum(st.filter((r) => r.stage === "sewing"), "co2_kg") / sum(st, "co2_kg");
check(near(sewing, facts.sewing_share_of_factory_co2, 0.001), "facts.sewing_share_of_factory_co2 vs tshirt_stages.csv");
check(near(1 - sewing, facts.fabric_making_share_of_factory_co2, 0.001), "facts.fabric_making_share vs tshirt_stages.csv");
const cottonShirt = sum(st.filter((r) => r.material === "cotton"), "co2_kg") * facts.tshirt_weight_kg;
check(near(cottonShirt, facts.tshirt_factory_co2_kg, 0.01), "receipt CO2 (facts) vs cotton bar in frame 2");
check(facts.tshirt_water_litres === Math.round(10000 * facts.tshirt_weight_kg), "T-shirt water = 10,000 L/kg x weight");
check(near(facts.tshirt_blue_water_litres / facts.tshirt_water_litres, facts.tshirt_blue_water_share, 0.001), "blue water litres vs share");

// frame 3: blends vs cotton
const bl = T["blends.csv"], cot = bl.find((r) => r.fabric === "100% cotton");
for (const r of bl) check(near((r.co2_kg / cot.co2_kg - 1) * 100, r.co2_vs_cotton_pct, 0.15), `blends: ${r.fabric} CO2 % change`);

// frame 5: donations
const dn = T["donations.csv"];
check(sum(dn, "of100") === 100, `donations: dots add up to ${sum(dn, "of100")}, not 100`);
check(near(sum(dn, "per100"), 100, 0.5), "donations: per100 adds up to 100");
check(sum(dn, "count") === facts.sweden_items, "donations: counts add up to facts.sweden_items");
const exp = dn.find((r) => r.destination === "Export for reuse");
check(near(exp.count / facts.sweden_items, facts.sweden_export_share, 0.001), "facts.sweden_export_share vs donations.csv");
for (const r of dn) check(Math.abs(r.of100 - r.per100) < 1, `donations: ${r.destination} dots ${r.of100} drift from ${r.per100}%`);

// frame 6: recycling funnel
const fn = T["recycling_funnel.csv"];
check(fn[0].left_of100 === 100 && fn[0].count === facts.recycling_funnel_garments, "funnel starts at 100 / every garment with fibre and layer counts");
for (let i = 1; i < fn.length; i++) {
  check(fn[i].count <= fn[i - 1].count && fn[i].left_of100 <= fn[i - 1].left_of100, `funnel: step ${i} adds garments`);
  check(Math.abs(fn[i].left_of100 - fn[i].per100) < 1, `funnel: step ${i} whole count drifts from share`);
}
check(near(fn.at(-1).count / fn[0].count, facts.recyclable_share, 0.001), "facts.recyclable_share vs funnel");
// the sieve's 100 garment icons: each check holds back as many as the funnel drops there, and 5 = passes all four
const ri = T["recycling_icons.csv"];
check(sum(ri, "count") === 100, `recycling_icons: ${sum(ri, "count")} garments, not 100`);
for (let k = 1; k <= 5; k++) {
  const want = k < 5 ? fn[k - 1].left_of100 - fn[k].left_of100 : fn.at(-1).left_of100;
  check(sum(ri.filter((r) => r.fails_at === k), "count") === want, `recycling_icons: check ${k} holds ${want} in the funnel`);
}

// frame 7: waste bin
const wc = T["waste_condition.csv"];
check(sum(wc, "count") === facts.waste_garments_graded, "waste_condition counts vs facts.waste_garments_graded");
const wearable = sum(wc.filter((r) => r.grade >= 4), "count") / sum(wc, "count");
check(near(wearable, facts.waste_wearable_share, 0.001), "facts.waste_wearable_share vs waste_condition.csv");
for (const r of wc) check(String(r.wearable).toLowerCase() === String(r.grade >= 4), `waste_condition: grade ${r.grade} wearable flag`);
check(near(wc.find((r) => r.grade === 5).count / facts.waste_garments_graded, facts.waste_looks_new_share, 0.001), "facts.waste_looks_new_share vs waste_condition.csv");
// price tags: the rate behind "1 in N", and the condition most tagged garments were in (where the bin puts its tag)
check(near(sum(wc, "price_tag") / facts.waste_garments_graded, facts.waste_price_tag_share, 0.0001), "facts.waste_price_tag_share vs waste_condition.csv");
check(wc.reduce((a, b) => (b.price_tag > a.price_tag ? b : a)).grade === facts.waste_price_tag_grade, "facts.waste_price_tag_grade vs waste_condition.csv");
for (const r of wc) check(r.price_tag >= 0 && r.price_tag <= r.count, `waste_condition: grade ${r.grade} price tags exceed garments`);
const icons = T["waste_icons.csv"];
check(sum(icons, "count") === Math.round(1 / facts.waste_price_tag_share), "waste_icons add up to 1 / price-tag rate");
for (const r of wc) {
  const n = sum(icons.filter((d) => d.grade === r.grade), "count");
  check(Math.abs(n - (r.count / facts.waste_garments_graded) * sum(icons, "count")) < 1, `waste_icons: grade ${r.grade} has ${n} icons, out of proportion`);
}

// frame 4: growth + EU
const gr = T["growth.csv"];
const wears = gr.filter((r) => r.series === "Wears per garment");
check(near(1 - wears.at(-1).value / wears[0].value, facts.wears_decline_share, 0.001), "wears decline vs growth.csv");
const usWaste = gr.filter((r) => r.series === "US textile waste");
check(usWaste.at(-1).year === 2015, "frame 4: US textile waste series should end in 2015");
check(usWaste.at(-1).year <= facts.us_textile_year, "frame 4 US series runs past the EPA year used in frame 6");
for (const s of new Set(gr.map((r) => r.series))) check(gr.find((r) => r.series === s).index === 100, `growth: ${s} starts at 100`);
const eu = T["eu_textile_waste.csv"], hh = eu.filter((r) => r.sector === "Households");
check(hh.at(-1).tonnes === facts.eu_households_tonnes_last, "EU households last year vs facts");
check(near(hh.at(-1).index / 100 - 1, facts.eu_households_change, 0.001), "EU households change vs facts");

// shares are shares
for (const [k, v] of Object.entries(facts)) if (k.endsWith("_share")) check(v >= 0 && v <= 1, `facts.${k} = ${v} is not a share`);

console.log(`${passed} checks passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
