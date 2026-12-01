# Data

The cleaned files behind every chart. `scripts/pipeline/build_data.py` builds them from the sources below, so don't
edit them by hand: re-run the pipeline, then `npm run validate`. How each file is made, every cleaning step and the
caveats are in [`scripts/pipeline/README.md`](../../scripts/pipeline/README.md).

## Sources

| Name | Dataset | Frames |
| --- | --- | --- |
| Carbonfact | [Open LCA database for footwear and apparel](https://github.com/carbonfact/lca-database-footwear-apparel), release v.1.1.0 (CC BY-SA 4.0): CO₂e and water scarcity per kg for each factory step, world averages. Pinned because later releases withdrew the spinning, knitting and assembly values for correction | 2, 3, 8, 9 |
| Norway | [Norway post-consumer garments](https://zenodo.org/records/20440761): 16,464 garments from donation and textile-waste collection in six cities, summer 2025 | 1,2, 3, 6, 7, 8, 9 |
| Sweden | [Clothing dataset for second-hand fashion](https://zenodo.org/records/12518734): 24,572 garments labelled at Wargön Innovation's sorting plant | 5 |
| Eurostat | [env_wasgen](https://ec.europa.eu/eurostat/databrowser/view/env_wasgen/default/table): EU27 textile waste (code W076) in tonnes, 2004–2024 | 4 |
| Published figures | Ellen MacArthur Foundation, *A New Textiles Economy* (2017); [US EPA textiles data](https://www.epa.gov/facts-and-figures-about-materials-waste-and-recycling/textiles-material-specific-data); Mekonnen & Hoekstra (2011) water footprint; Barnardo's UK survey (2015) | 1, 4, 6, 8, 9 |

## Files

| File | Frame | One row is | Columns |
| --- | --- | --- | --- |
| `tshirt_stages.csv` | 2 | a factory step for a T-shirt of one fibre | `material`, `stage`, `co2_kg` (kg CO₂e per kg of T-shirt), `water_m3` (m³ world-eq. water scarcity per kg) |
| `blends.csv` | 3 | a fabric | `fabric`, `co2_kg` and `water_m3` (per kg of woven fabric), `n_norway` (Norway garments with that shell fabric), `co2_vs_cotton_pct`, `water_vs_cotton_pct`, `co2_vs_polyester_pct`, `water_vs_polyester_pct` (% difference) |
| `blend_steps.csv` | 3 (tooltip) | a factory step for a fabric | `fabric`, `step`, `co2_kg`, `water_m3` |
| `growth.csv` | 4 | a series in a year | `series`, `year`, `value`, `unit`, `index` (first year = 100), `source` |
| `eu_textile_waste.csv` | 4 (side panel) | a sector in a year | `sector`, `year`, `tonnes`, `index` (2004 = 100) |
| `donations.csv` | 5 | a destination | `destination`, `count` (garments), `per100` (%), `of100` (whole garments out of 100) |
| `recycling_funnel.csv` | 6 | a check, in order | `step`, `count` (garments still in), `per100` (%), `left_of100` (out of 100) |
| `recycling_icons.csv` | 6 (icons) | a reason × garment type | `fails_at` (first check failed), `garment`, `count` (out of 100) |
| `waste_condition.csv` | 7 | a condition grade | `grade`, `label`, `count` (garments), `per100` (%), `wearable` (`True` for 4–5), `price_tag` (garments still tagged) |
| `waste_icons.csv` | 7 (icons) | a grade × garment type | `grade`, `garment`, `count` (out of 135, the bin's garments) |
| `cleaning_log.csv` | footer | a cleaning step | `dataset` (`carbonfact`, `norway`, `sweden`, `eurostat`), `step`, `rows_before`, `rows_after`, `note` |
| `facts.json` | text | (one object) | the headline numbers the story prints; shares are 0–1 (see below) |

"Out of 100" (and out of 135) counts are whole garments by the largest-remainder method, so they add up exactly.

## Categories

**Fibres and factory steps** (Carbonfact)

- `material`, frame 2: `cotton`, `polyester`, `wool`. The fibre of a knitted T-shirt.
- `stage`, frame 2: `spinning` (fibre to yarn), `knitting` (yarn to fabric), `dyeing`, `sewing` (Carbonfact's generic
  T-shirt assembly).
- `fabric`, frame 3: `100% cotton`, `100% polyester`, `65/35 poly-cotton` (65% polyester, 35% cotton), `95/5 stretch
  cotton` (95% cotton, 5% elastane). For `n_norway`, any poly-cotton or cotton/elastane ratio counts.
- `step`, frame 3: `spinning`, `sizing` (coating the yarn for weaving), `weaving`, `desizing` (washing the coating out),
  `reactive dyeing (cotton)`, `disperse dyeing (polyester)`, `heat-setting` (only when there is polyester or elastane).
  A fabric gets one dye bath per fibre with at least a 10% share.

**Trends** (frame 4)

- `series`: `Garments sold` (billion pieces, world, 2000 and 2015, EMF), `US textile waste` (million US short tons,
  2000–2015, EPA), `Wears per garment` (index, 2000 = 100, EMF: 36% fewer by 2015).
- `sector`: `Households` (Eurostat code EP_HH) and `Textile & clothing factories` (NACE C13–C15: textiles, clothing,
  leather). Households has no 2012 or 2014 value.

**Where donations go** (frame 5, Sweden). `destination` is where the sorters meant each garment to go, not where it
ended up:

| `destination` | Sorter label | Meaning |
| --- | --- | --- |
| `Reuse in Sweden` | Reuse | sold second-hand in Sweden |
| `Export for reuse` | Export | sent abroad to be worn again; the data stops there |
| `Recycling` | Recycle | turned into material |
| `Other` | Repair, Remake, Energy recovery | 142 + 154 + 87 garments |

**Recycling checks** (frame 6, Norway). Applied in order to the 14,000 garments with fibre and layer counts. A blank trim
or decoration field counts as none. `fails_at` is the first check a garment fails:

| `fails_at` | Check (`step`) | Stops | Out of 100 |
| --- | --- | --- | --- |
| 1 | `Single fibre (no blends)` | blends: more than one fibre | 50 |
| 2 | `One layer` | lined or padded: more than one layer | 4 |
| 3 | `No zips, buttons, rivets or velcro` | hard parts: any zip, button, rivet, eyelet, aglet or velcro | 16 |
| 4 | `No sequins, membranes or big prints` | coated or decorated: any sequins, pearls, membrane, reflector, all-over print or print over 100 cm² | 8 |
| 5 | passes all four | recyclable into new fibre | 22 |

**Condition** (frame 7, Norway "textile waste, not for reuse" stream; the dataset's degree-of-wear scale):

| `grade` | `label` | Dataset definition | `wearable` |
| --- | --- | --- | --- |
| 1 | `Beyond repair` | not usable and cannot be repaired | no |
| 2 | `Unusable but repairable` | not usable but can be repaired | no |
| 3 | `Noticeable wear` | noticeable change from use | no |
| 4 | `Minor signs of use` | minor change from use | yes |
| 5 | `Looks new` | perfect condition, appears as new | yes |

**Garment types** (frames 6 and 7). `garment` groups the Norway dataset's product-type codes:

| `garment` | Codes | Includes |
| --- | --- | --- |
| `tee` | 1–4 | T-shirts, tops, blouses, shirts |
| `sweater` | 26 | sweaters, cardigans, pullovers |
| `jacket` | 7, 10, 11, 13 | winter clothing, vests, jackets, workwear |
| `trousers` | 5, 6 | trousers, shorts |
| `dress` | 8, 9 | dresses, jumpsuits, skirts |
| `other` | all other codes | baby clothes, underwear, socks, swimwear, scarves, gloves, hats, … |

## facts.json

- `tshirt_*`: the 140 g median of the 2,536 Norway T-shirts: factory CO₂e (1.91 kg), water footprint (1,400 L), the
  share from rivers and aquifers (33%), and the adult all-cotton median (158 g) for comparison. Frames 1, 2, 8, 9.
- `fabric_making_share_of_factory_co2`, `sewing_share_of_factory_co2`: frame 2's 99% / 1% split.
- `norway_*`: dataset totals and the share of blends. `eu_*`, `wears_decline_share`: frame 4.
- `sweden_*`: frame 5 totals, the export share and the raw label counts.
- `recyclable_share`, `recycling_funnel_garments`, `us_textile_*` (EPA 2018): frame 6.
- `waste_*`: frame 7, frame 8 (garments graded, wearable and looks-new shares, price-tag rate and grade).
- `wears_reference`: the 7 wears of the UK survey, frame 9.

## How each category is shown

Colour is never the only cue: every coloured category also has a label, a mark, an icon or a position, and frames 2–7
have a table of their numbers. Palettes were checked for protanopia and deuteranopia (OKLab ΔE × 100 between simulated
colours; 8 or more reads as different, 6–8 only with a second cue).

| Frame | Colours | Also shown by | Worst colour-blind ΔE (light / dark) |
| --- | --- | --- | --- |
| 2 | spinning blue, knitting green, dyeing orange, sewing in the text colour | stacking order, legend, the "sewing" label | 9.2 / 9.4 (neighbours) |
| 3 | worse red, better green, about the same grey | arrow direction and length, a dot for "same", signed % labels | 6.5 / 8.3 |
| 4 | garments sold blue, US waste orange, wears green | a name at the end of each line | 9.2 / 9.4 |
| 5 | reuse green, export orange, recycling blue, other grey | labels, icons (hanger, ship, recycling arrows, dots) | 9.2 / 9.4 |
| 6 | blends orange, lined violet, hard parts yellow, coated pink, recyclable teal | a mark on each garment (two tones, inner seam, zip, sequins; none if recyclable), the sieve it stays on, labels | 9.7 / 9.5 |
| 7 | grade 1 to 5: red, orange, grey, teal, blue | wear marks (holes, rip, stain, pilling; none on 5), sorted bands with labels | 12.0 / 8.6 |
| 9 | CO₂ orange and water blue for text; the shirt and curve shade from red (1 wear) to green (100) | text labels; slice size, the wear count and position on the curve | 24.7 / 26.8 (orange vs blue) |
