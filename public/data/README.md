# Data

Every file here is **built from the real datasets** by `scripts/pipeline/build_data.py`. Do not edit by hand.

```
python -I scripts/pipeline/fetch_all.py                     # downloads raw data into data/raw/ (git-ignored); or fetch_all.sh
python -I scripts/pipeline/build_data.py data/raw public/data
npm run validate                                            # re-checks every output and the numbers the story prints
```

Needs Python 3 with pandas (`pip install pandas truststore`; truststore lets Python use the Windows certificate store).

## Pipeline

1. **Load + schema check.** Each raw file must have the columns the pipeline reads; if a source changes its layout the
   run stops and names the missing columns.
2. **Clean.** Every step that drops, fixes or merges rows is written to `cleaning_log.csv` with row counts before and
   after (shown on the site under "How the data was cleaned"):
   - Norway: one row per garment ID; condition outside 1–5, price tag outside 0/1 and weights outside 0–10 kg set to
     missing; 53 free-text fibre names normalised to 38 (typos such as `polyamid`, `viscosen`, `woolm`, `acetane`,
     synonyms such as `polyamide or nylon`, `polyester fleece`; the non-fibre value `2` dropped); fibre count checked
     against the fibre names (reported, not changed).
   - Sweden: duplicate annotation files and annotations with no station dropped; destination labels normalised (case,
     `Rcycle` typo); unknown labels stop the run; only the sorting plant (stations 1–2) kept.
   - Eurostat: EU27, tonnes, W076, households and C13–C15 only; non-numeric or negative values dropped; one value per
     sector and year enforced.
   - Carbonfact: non-numeric or impossible impacts (negative, or a step needing less input than it outputs) dropped;
     each process lookup must match exactly one dataset.
3. **Output checks** (run fails before writing anything): "out of 100" counts add to exactly 100, funnels only shrink,
   shares are between 0 and 1, and headline facts agree with the CSVs the charts draw. `npm run validate`
   (`scripts/validate_data.mjs`, also in CI) repeats these checks on the committed files.

## Sources

| Folder in data/raw | Dataset | What we use |
| --- | --- | --- |
| `carbonfact/` | [Carbonfact open LCA database](https://github.com/carbonfact/lca-database-footwear-apparel) release `v.1.1.0`, pinned (CC BY-SA 4.0). Later versions took spinning, knitting and textile assembly offline for correction; see caveats | `impact-scores.csv` per process: GHG (kg CO₂e/kg) and WTU (water scarcity, m³ world-eq/kg), world averages |
| `norway/` | [Norway post-consumer garments](https://zenodo.org/records/20440761) (data table only, not the images) | 16,464 garments: stream (donation / textile waste), condition 1–5, price tag, fibres per layer, layers, trims |
| `sweden/` | [Clothing Dataset for Second-Hand Fashion](https://zenodo.org/records/12518734) | `usage` label (where sorters sent each garment) and station for every labelled item. The Zenodo release is a single 27 GB zip of images; `fetch_sweden_labels.py` reads only its JSON annotations with HTTP range requests (`zenodo_labels.csv`). Stations 1–2 are Wargön Innovation's sorting plant, station 3 is Myrorna's shops |
| `eurostat/` | [Eurostat env_wasgen](https://ec.europa.eu/eurostat/databrowser/view/env_wasgen/default/table) | Textile wastes (W076), EU27_2020, tonnes, households (EP_HH) vs textile/clothing manufacturing (C13–C15), 2004–2024 biennial |

## Files

| File | Used by | Columns | How it is made |
| --- | --- | --- | --- |
| `blends.csv` | Frame 3 (BlendDiverge) | `fabric, co2_kg, water_m3, n_norway, co2_vs_cotton_pct, water_vs_cotton_pct, co2_vs_polyester_pct, water_vs_polyester_pct` | Same factory chain for every fabric, per 1 kg woven fabric: ring spinning (share-weighted; elastane is dry-spun) → sizing → air-jet weaving → desizing → one dye bath per fibre family with ≥10% share (reactive for cotton, disperse for polyester) → heat-setting if any synthetic, with material losses. `n_norway` = Norway garments whose shell fabric is that fibre mix (any cotton/polyester or cotton/elastane ratio) |
| `blend_steps.csv` | Frame 3 tooltip | `fabric, step, co2_kg, water_m3` | The steps above |
| `tshirt_stages.csv` | Frame 2 (FabricStages) | `material, stage, co2_kg, water_m3` | Knitted T-shirt per kg: spinning, circular knitting, dyeing, generic T-shirt assembly ("sewing"), with material losses. The chart multiplies by the 140 g median T-shirt, so the cotton bar (1.91 kg) equals the frame 8 receipt |
| `growth.csv` | Frame 4 (GrowthLines) | `series, year, value, unit, index, source` | Published figures, not downloaded (constants in `build_data.py`): garments sold 2000 and 2015 and wears per garment (index, −36% over 15 years) from the Ellen MacArthur Foundation's *A New Textiles Economy* (2017); US textile waste in million short tons from [EPA](https://www.epa.gov/facts-and-figures-about-materials-waste-and-recycling/textiles-material-specific-data), 2000–2018. `index` = value / first year × 100 |
| `eu_textile_waste.csv` | Frame 4 side panel (drawn in tonnes) | `sector, year, tonnes, index` | Eurostat; `index` = 2004 = 100. Households has no 2012/2014 value |
| `donations.csv` | Frame 5 (DonationTree), checklist | `destination, count, per100, of100` | Swedish `usage` labels at the sorting plant (stations 1–2): the sorters' intended destination, not a tracked outcome ("Export" = reuse outside Sweden); typo `Rcycle` → Recycle, case normalised; repair, remake and energy recovery grouped as Other. `of100` = whole garments out of 100 by largest remainder (49 / 41 / 9 / 1, sums to 100) |
| `recycling_funnel.csv` | Frame 6 (RecyclingSieve), checklist | `step, count, per100, left_of100` | Norway garments with known fibre and layer counts, filtered in order: single fibre → one layer → no zips, buttons, rivets or velcro → no sequins, pearls, membranes, reflectors, all-over or >100 cm² prints. `left_of100` = garments still in, out of 100 (100 / 50 / 46 / 30 / 22; largest remainder over what each sieve removes) |
| `recycling_icons.csv` | Frame 6 icons | `fails_at, garment, count` | The same 100 garments by the check that stops them (1–4; 5 = passes all four) and garment type: each check keeps its whole-garment count from the funnel (50 / 4 / 16 / 8, and 22 pass), split by garment type with the largest remainder. Garment types as in `waste_icons.csv` |
| `cleaning_log.csv` | Footer | `dataset, step, rows_before, rows_after, note` | One row per cleaning step (see Pipeline) |
| `waste_condition.csv` | Frame 7 | `grade, label, count, per100, wearable, price_tag` | Norway "textile waste, not for reuse" stream, condition 1–5; 4–5 = wearable. `price_tag` = garments in that condition that still had their price tag on (47 in all, 43 of them looking new; every tagged garment was graded) |
| `waste_icons.csv` | Frame 7 icons | `grade, garment, count` | The same stream as 135 garments, as many as it takes for one to carry a price tag (about 1 in 135): grades split by largest remainder (5/11/26/52/41), then each grade split the same way by garment type. Product-type codes from the dataset README: 1–4 → `tee` (T-shirts, tops, blouses, shirts), 26 → `sweater`, 7/10/11/13 → `jacket` (winter clothing, vests, jackets, workwear), 5–6 → `trousers` (incl. shorts), 8–9 → `dress` (incl. skirts), everything else → `other` |
| `facts.json` | Story text and most frames | headline numbers | T-shirt CO₂ = cotton T-shirt chain (with material losses) × median weight of the 2,536 Norway T-shirts (140 g); T-shirt water = 10,000 L per kg × the same 140 g (see notes). `tshirt_blue_water_*` = the share taken from rivers and aquifers (33%). `us_textile_*` = EPA 2018 recycled / landfilled ÷ generated (frame 6). `wears_reference` = 7 (Barnardo's UK survey 2015, frame 9) |

## Notes and caveats

- **Carbonfact withdrawal.** Carbonfact's current (unreleased) changelog says it found errors in its spinning, knitting
  and textile-assembly datasets, took them offline, and asks users not to use those values from earlier releases until
  the corrected ones are published. Frames 2, 3, 8 and 9 depend on them, so the pipeline is pinned to `v.1.1.0` and the
  site says so in its sources. Re-run the pipeline against the corrected release when it is out; frame 2's 99% / 1%
  split and the 1.9 kg receipt may change.
- `recycling_funnel.csv` and the process book differ (22 vs 19 in 100) because the rule sets differ slightly; the site
  uses the pipeline's.

- Carbonfact values are factory steps only (no fibre farming, transport, use or end of life) and use a global energy mix.
  Frame 3 shows the full chain as computed, vs 100% cotton: polyester 0% CO₂ / −8% water, 65/35 poly-cotton
  +30% / +25%, 95/5 stretch cotton +2% / 0%. These replace the group's earlier hand-set Sketch 3 figures (polyester
  −7% / −12%, poly-cotton +31% / +22%, stretch cotton +1% / +1%), which the chain does not reproduce for polyester.
  The chart draws changes within ±2% as "about the same".
- Material losses are applied, as Carbonfact's README requires: each step is scaled by the kg of its output that the
  later steps need (`Input required (kg)`), e.g. 1.15 kg of fabric per kg of sewn T-shirt and 1.09 kg of greige fabric
  per kg of dyed fabric. This raises the T-shirt from 1.55 to 1.91 kg CO₂e. What happens to the lost material
  (Carbonfact's optional end-of-life waste flow) is not modelled.
- T-shirt water uses the global average water footprint of cotton fabric, 9,982 m³ per tonne (Mekonnen & Hoekstra 2011,
  Table 3), rounded to 10,000 L per kg, times the 140 g shirt: 1,400 L. It mixes rain (54%), rivers and aquifers (33%) and
  dilution of pollution (13%). It varies with where the cotton grows: 6,000 L/kg for Chinese cotton, 22,500 L/kg for Indian.
- The 140 g is the median of all 2,536 Norway T-shirts (514 children's, every fibre). Adult T-shirts labelled cotton only
  have a median of 158 g (958 shirts), which would raise the water and carbon by 13%. The site keeps 140 g and says so.
- The cotton T-shirt chain uses Carbonfact's woven-yarn spinning value. Its knit-yarn value would give 1.86 kg instead of
  1.91 kg. Kept until the corrected Carbonfact release is out.
- Frame 4 used to read a Kaggle file whose "McKinsey" and "EPA" rows could not be traced: no primary source for 130 bn
  garments in 2019 or for 15 → 7 wears, and EPA's series ends in 2018. It was replaced with the primary sources above.
- Eurostat flags both 2024 values as imputed. Waste statistics moved from NACE Rev. 1.1 to Rev. 2 in reference year 2008,
  so the 2006–2008 drop may be partly a classification change. Households + factories fell from 3.2 to 1.7 Mt.
- The recycling funnel counts blank trim and decoration fields as none. Dropping garments with any blank gives 21.0%;
  treating the 237 inconsistent fibre counts as blends also gives 21.0% (site: 21.6%).
- `donations.csv` leaves out Myrorna's shops (station 3): it is stock the shops resell themselves (97% "Reuse"), not a
  sample of donations. Pooling all three stations gives 60 / 32 / 7 / 1 instead of the sorting plant's 49 / 41 / 9 / 1.
- EU household textile waste partly rises because collection improved: EU countries must collect textiles separately
  from 2025, so more of it is recorded as textile waste instead of mixed waste.
