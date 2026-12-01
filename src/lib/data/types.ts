// One interface per file in public/data (built by scripts/pipeline/build_data.py). Keep in sync with public/data/README.md.

/** Carbonfact: making 1 kg of dyed woven fabric. water_m3 = water-scarcity score (m³ world-eq). */
export interface BlendRow {
  fabric: string; co2_kg: number; water_m3: number; n_norway: number;
  co2_vs_cotton_pct: number; water_vs_cotton_pct: number; co2_vs_polyester_pct: number; water_vs_polyester_pct: number;
}
/** One factory step of a fabric's chain (blend_steps.csv); same units as BlendRow. */
export interface BlendStepRow { fabric: string; step: string; co2_kg: number; water_m3: number }
/** Published figures (Ellen MacArthur Foundation 2017, EPA); index = value / first year's value × 100. */
export interface GrowthRow { series: string; year: number; value: number; unit: string; index: number; source: string }
/** Eurostat env_wasgen, EU27, textile waste (W076); index = 2004 = 100. */
export interface EuWasteRow { sector: string; year: number; tonnes: number; index: number }

/** Norway "textile waste, not for reuse" stream, condition 1 (beyond repair) to 5 (looks new); 4-5 = wearable.
 *  price_tag = how many garments in that condition still had their price tag on. */
export interface WasteConditionRow { grade: number; label: string; count: number; per100: number; wearable: boolean; price_tag: number }
/** The same stream as N garments, N = 1 / price-tag rate (135) so exactly one carries the tag: how many of each garment
 *  type in each condition (sums to N). */
export type Garment = "tee" | "sweater" | "jacket" | "trousers" | "dress" | "other";
export interface WasteIconRow { grade: number; garment: Garment; count: number }

/** Carbonfact: factory steps of a knitted T-shirt, per kg of T-shirt (material losses applied). water_m3 = scarcity score. */
export interface TshirtStageRow { material: string; stage: string; co2_kg: number; water_m3: number }
/** Swedish sorting plant: the destination sorters labelled each garment for. of100 = whole garments out of 100 (largest remainder, sums to 100). */
export interface DonationRow { destination: string; count: number; per100: number; of100: number }
/** Norway garments, filtered in order by what fibre-to-fibre recycling needs. left_of100 = garments still in, out of 100. */
export interface FunnelRow { step: string; count: number; per100: number; left_of100: number }
/** The same 100 garments by the check that stops them (1-4; 5 = passes all four) and garment type (sums to 100). */
export interface FunnelIconRow { fails_at: number; garment: Garment; count: number }

/** One cleaning step of the pipeline: rows before and after, per dataset. */
export interface CleaningRow { dataset: string; step: string; rows_before: number; rows_after: number; note: string | null }

/** Headline numbers (facts.json). Every "share" is a fraction from 0 to 1; fmtShare turns it into a percentage. */
export interface Facts {
  // The story's one cotton T-shirt: median Norway T-shirt weight, with water and factory CO2e scaled to it.
  tshirt_water_litres: number; tshirt_factory_co2_kg: number; tshirt_weight_kg: number;
  // Blue water = the part taken from rivers and aquifers. The adult cotton-only median and its sample size back a
  // caveat about the weight. tshirt_count = T-shirts behind the story's median weight.
  tshirt_blue_water_share: number; tshirt_blue_water_litres: number; tshirt_adult_cotton_weight_kg: number; tshirt_adult_cotton_count: number;
  // Published wear figures: the fall in wears per garment (2000-2015), and the 7-wear reference point used in frame 9.
  wears_decline_share: number; wears_reference: number; tshirt_count: number;
  // US EPA textile waste in its latest year: million US short tons, and the shares recycled and landfilled.
  us_textile_year: number; us_textile_waste_mtons: number; us_textile_recycled_share: number; us_textile_landfill_share: number;
  // Split of factory CO2e across the three T-shirt materials: spinning + knitting + dyeing vs sewing.
  fabric_making_share_of_factory_co2: number; sewing_share_of_factory_co2: number;
  // Norway data: all garments, and the share of fibre-labelled ones whose shell fabric mixes two or more fibres.
  norway_blend_share: number; norway_garments: number; norway_with_fibre_label: number;
  // Norway "textile waste" stream. Wearable = grade 4-5, looks new = grade 5. waste_price_tag_grade is the grade
  // that most price-tagged garments were in.
  waste_wearable_share: number; waste_looks_new_share: number; waste_price_tag_share: number; waste_price_tag_grade: number; waste_garments_graded: number;
  // recyclable_share is out of recycling_funnel_garments. The Sweden figures cover the sorting plant (stations 1-2) only.
  recyclable_share: number; recycling_funnel_garments: number; sweden_export_share: number; sweden_items: number;
  // Garment count per sorter label at the sorting plant, before grouping into donation destinations.
  sweden_usage_raw: Record<string, number>;
  // EU textile waste: changes are fractions from the first to the last of eu_years (1.07 = up 107%).
  eu_households_change: number; eu_factories_change: number; eu_households_tonnes_last: number; eu_years: [number, number];
}

/** Everything the page needs, as returned by loadDataset(). */
export interface Dataset {
  blends: BlendRow[];
  blendSteps: BlendStepRow[];
  growth: GrowthRow[];
  euWaste: EuWasteRow[];
  wasteCondition: WasteConditionRow[];
  wasteIcons: WasteIconRow[];
  tshirtStages: TshirtStageRow[];
  donations: DonationRow[];
  funnel: FunnelRow[];
  funnelIcons: FunnelIconRow[];
  cleaningLog: CleaningRow[];
  facts: Facts;
}
