# Data

Every file here is **built from the real datasets** by `scripts/pipeline/build_data.py`. Do not edit by hand.

```
bash scripts/pipeline/fetch_all.sh                          # downloads raw data into data/raw/ (git-ignored)
python -I scripts/pipeline/build_data.py data/raw public/data
```

## Sources

| Folder in data/raw | Dataset | What we use |
| --- | --- | --- |
| `carbonfact/` | [Carbonfact open LCA database](https://github.com/carbonfact/lca-database-footwear-apparel) v1.1 (CC BY-SA 4.0) | `impact-scores.csv` per process: GHG (kg CO₂e/kg) and WTU (water scarcity, m³ world-eq/kg), world averages |
| `norway/` | [Norway post-consumer garments](https://zenodo.org/records/20440761) (data table only, not the images) | 16,464 garments: stream (donation / textile waste), condition 1–5, price tag, fibres per layer, layers, trims |
| `sweden/` | [Clothing Dataset for Second-Hand Fashion](https://zenodo.org/records/12518734) | `usage` label (where sorters sent each garment) and station for every labelled item. The Zenodo release is a single 27 GB zip of images; `fetch_sweden_labels.py` reads only its JSON annotations with HTTP range requests (`zenodo_labels.csv`). Stations 1–2 are Wargön Innovation's sorting plant, station 3 is Myrorna's shops |
| `eurostat/` | [Eurostat env_wasgen](https://ec.europa.eu/eurostat/databrowser/view/env_wasgen/default/table) | Textile wastes (W076), EU27_2020, tonnes, households (EP_HH) vs textile/clothing manufacturing (C13–C15), 2004–2024 biennial |
| `kaggle/` | [The Fast Fashion Industry Dataset 2000–2023](https://www.kaggle.com/datasets/harshinigande/the-fast-fashion-industry-dataset-2000-2023) | Sourced figures only: garments produced and wears per garment (McKinsey), US textile waste (EPA) |

## Files

| File | Used by | Columns | How it is made |
| --- | --- | --- | --- |
| `blends.csv` | Frame 3 (BlendDiverge) | `fabric, co2_kg, water_m3, n_norway, co2_vs_cotton_pct, water_vs_cotton_pct, co2_vs_polyester_pct, water_vs_polyester_pct` | Same factory chain for every fabric, per 1 kg woven fabric: ring spinning (share-weighted; elastane is dry-spun) → sizing → air-jet weaving → desizing → one dye bath per fibre family with ≥10% share (reactive for cotton, disperse for polyester) → heat-setting if any synthetic, with material losses. `n_norway` = Norway garments whose shell fabric is that fibre mix (any cotton/polyester or cotton/elastane ratio) |
| `blend_steps.csv` | Frame 3 tooltip | `fabric, step, co2_kg, water_m3` | The steps above |
| `tshirt_stages.csv` | Frame 2 draft | `material, stage, co2_kg, water_m3` | Knitted T-shirt per kg: spinning, circular knitting, dyeing, generic T-shirt assembly ("sewing"), with material losses |
| `growth.csv` | Frame 4 (GrowthLines) | `series, year, value, unit, index, source` | Kaggle rows for the three series; `index` = value / first year × 100 |
| `eu_textile_waste.csv` | Frame 4 side panel (drawn in tonnes) | `sector, year, tonnes, index` | Eurostat; `index` = 2004 = 100. Households has no 2012/2014 value |
| `donations.csv` | Frame 5, checklist | `destination, count, per100` | Swedish `usage` labels at the sorting plant (stations 1–2); typo `Rcycle` → Recycle, case normalised; repair, remake and energy recovery grouped as Other |
| `recycling_funnel.csv` | Frame 6 | `step, count, per100` | Norway garments with known fibre and layer counts, filtered in order: single fibre → one layer → no zips, buttons, rivets or velcro → no sequins, pearls, membranes, reflectors, all-over or >100 cm² prints |
| `waste_condition.csv` | Frame 7 | `grade, label, count, per100, wearable, price_tag` | Norway "textile waste, not for reuse" stream, condition 1–5; 4–5 = wearable. `price_tag` = garments in that condition that still had their price tag on (47 in all, 43 of them looking new; every tagged garment was graded) |
| `waste_icons.csv` | Frame 7 icons | `grade, garment, count` | The same stream as 135 garments, as many as it takes for one to carry a price tag (about 1 in 135): grades split by largest remainder (5/11/26/52/41), then each grade split the same way by garment type. Product-type codes from the dataset README: 1–4 → `tee` (T-shirts, tops, blouses, shirts), 26 → `sweater`, 7/10/11/13 → `jacket` (winter clothing, vests, jackets, workwear), 5–6 → `trousers` (incl. shorts), 8–9 → `dress` (incl. skirts), everything else → `other` |
| `facts.json` | Story text, Frame 8–9 | headline numbers | T-shirt CO₂ = cotton T-shirt chain (with material losses) × median weight of the 2,536 Norway T-shirts (140 g); T-shirt water = 10,000 L per kg × the same 140 g (see notes) |

## Notes and caveats

- Carbonfact values are factory steps only (no fibre farming, transport, use or end of life) and use a global energy mix.
  Frame 3 shows the full chain as computed, vs 100% cotton: polyester 0% CO₂ / −8% water, 65/35 poly-cotton
  +30% / +25%, 95/5 stretch cotton +2% / 0%. These replace the group's earlier hand-set Sketch 3 figures (polyester
  −7% / −12%, poly-cotton +31% / +22%, stretch cotton +1% / +1%), which the chain does not reproduce for polyester.
  The chart draws changes within ±2% as "about the same".
- Material losses are applied, as Carbonfact's README requires: each step is scaled by the kg of its output that the
  later steps need (`Input required (kg)`), e.g. 1.15 kg of fabric per kg of sewn T-shirt and 1.09 kg of greige fabric
  per kg of dyed fabric. This raises the T-shirt from 1.55 to 1.91 kg CO₂e. What happens to the lost material
  (Carbonfact's optional end-of-life waste flow) is not modelled.
- T-shirt water uses the [Water Footprint Network](https://waterfootprint.org/product-gallery/)'s global average for
  cotton fabric, 10,000 L per kg (Mekonnen & Hoekstra 2011), times the 140 g shirt: 1,400 L. It replaces the WWF figure
  in the Kaggle file (2,700 L for "a single t-shirt"), which gives no weight and, at the same rate, describes a shirt of
  about 270 g, twice ours. The footprint varies with where the cotton grows: 6,000 L/kg for Chinese cotton, 22,500 L/kg
  for Indian.
- The Kaggle file collects figures from named sources (McKinsey, EPA, WWF); the series have different years, so the
  chart only draws points where a figure exists.
- Recycling-funnel shares depend on the rule set above, and the process book used a slightly different one (19% vs our 22%).
- `donations.csv` leaves out Myrorna's shops (station 3): it is stock the shops resell themselves (97% "Reuse"), not a
  sample of donations. Pooling all three stations gives 60 / 32 / 7 / 1 instead of the sorting plant's 49 / 41 / 9 / 2.
- EU household textile waste partly rises because collection improved: EU countries must collect textiles separately
  from 2025, so more of it is recorded as textile waste instead of mixed waste.
