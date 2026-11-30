import { csv, json, autoType } from "d3";
import type {
  BlendRow, BlendStepRow, CleaningRow, Dataset, DonationRow, EuWasteRow, Facts, FunnelIconRow, FunnelRow, GrowthRow, TshirtStageRow,
  WasteConditionRow, WasteIconRow,
} from "./types";

const url = (file: string) => `${import.meta.env.BASE_URL}data/${file}`;

// autoType converts numeric columns; strings (fabric, series, ...) stay strings.
export async function loadDataset(): Promise<Dataset> {
  const [blends, blendSteps, growth, euWaste, wasteCondition, wasteIcons, tshirtStages, donations, funnel, funnelIcons, cleaningLog, facts] = await Promise.all([
    csv(url("blends.csv"), autoType) as Promise<BlendRow[]>,
    csv(url("blend_steps.csv"), autoType) as Promise<BlendStepRow[]>,
    csv(url("growth.csv"), autoType) as Promise<GrowthRow[]>,
    csv(url("eu_textile_waste.csv"), autoType) as Promise<EuWasteRow[]>,
    csv(url("waste_condition.csv"), (d) => ({ ...autoType(d), wearable: d.wearable === "True" })) as Promise<WasteConditionRow[]>,
    csv(url("waste_icons.csv"), autoType) as Promise<WasteIconRow[]>,
    csv(url("tshirt_stages.csv"), autoType) as Promise<TshirtStageRow[]>,
    csv(url("donations.csv"), autoType) as Promise<DonationRow[]>,
    csv(url("recycling_funnel.csv"), autoType) as Promise<FunnelRow[]>,
    csv(url("recycling_icons.csv"), autoType) as Promise<FunnelIconRow[]>,
    csv(url("cleaning_log.csv"), autoType) as Promise<CleaningRow[]>,
    json(url("facts.json")) as Promise<Facts>,
  ]);
  return { blends, blendSteps, growth, euWaste, wasteCondition, wasteIcons, tshirtStages, donations, funnel, funnelIcons, cleaningLog, facts };
}
