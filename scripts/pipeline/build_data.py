"""Clean the raw datasets in data/raw/ into the small tidy CSVs the site loads from public/data/.

Run after fetching:   python -I scripts/pipeline/fetch_all.py
                      python -I scripts/pipeline/build_data.py data/raw public/data

Sources (see public/data/README.md for licences and links):
  carbonfact/   Carbonfact open LCA database (GitHub), impact-scores.csv per process. GHG = kg CO2e, WTU = m3 world-eq
                (water-scarcity weighted water use), both per kg of output.
  norway/       Norway post-consumer garment data table (Zenodo 20440761), 16,464 garments.
  sweden/       Swedish second-hand sorting labels (Zenodo 12518734), one row per garment with its station
                (zenodo_labels.csv, read from the zip's JSON annotations by fetch_sweden_labels.py).
  eurostat/     env_wasgen, textile wastes (W076), EU27_2020, tonnes.
Plus published figures, not downloaded: the global average water footprint of cotton fabric (Mekonnen & Hoekstra 2011,
Table 3: 9,982 m3 per tonne, rounded to 10,000 L per kg), garments sold and wears per garment (Ellen MacArthur Foundation
2017) and US textile waste (EPA, 2000-2015 in frame 4; 2018 recycling and landfill shares in frame 6).

The pipeline has three layers:
  1. Load + schema check: every raw file must have the columns we use, or the run stops with a clear message.
  2. Clean: each step that drops, fixes or merges rows is recorded with the row count before and after
     (public/data/cleaning_log.csv), so every number on the site can be traced back to the raw file.
  3. Output checks: shares add up, funnels only shrink, "out of 100" counts sum to exactly 100, and the headline facts
     agree with the CSVs drawn on the page. Any failure stops the run before anything is written.
"""
import csv
import json
import os
import sys
from collections import Counter

import pandas as pd

RAW, OUT = sys.argv[1], sys.argv[2]
facts = {}      # headline numbers used in the story text
outputs = {}    # name -> DataFrame, written only after every check passes
LOG = []        # cleaning log: one row per cleaning step


class PipelineError(Exception):
    """A failed schema or output check. It stops the run."""


def check(cond, msg):
    """Raise PipelineError with msg unless cond is true (unlike assert, this still runs under python -O)."""
    if not cond:
        raise PipelineError(msg)


def require(df, cols, name):
    """Schema check: stop early, naming the missing columns, if a source changed its layout."""
    missing = [c for c in cols if c not in df.columns]
    check(not missing, f"{name}: missing columns {missing}. Has the source changed? Columns found: {list(df.columns)[:12]}...")


def log(dataset, step, before, after, note=""):
    """Record one cleaning step (row counts before and after) and print it."""
    LOG.append({"dataset": dataset, "step": step, "rows_before": int(before), "rows_after": int(after), "note": note})
    print(f"  [{dataset}] {step}: {before:,} -> {after:,} {note}")


def output(name, df):
    """Queue a table for writing; nothing reaches OUT until all output checks pass."""
    outputs[name] = df


def largest_remainder(counts, total):
    """Whole numbers proportional to `counts` (a Series) that add up to exactly `total`."""
    exact = counts / counts.sum() * total
    out = exact.astype(int)
    out[(exact - out).sort_values(ascending=False).index[: int(total - out.sum())]] += 1
    return out


# ================================================================ Carbonfact
print("Carbonfact")
def carbonfact():
    """Read the per-process impact scores into {descriptor: (GHG, WTU, input_kg)}.
    input_kg is the kg of input needed per kg of output (1 when the file leaves it blank)."""
    rows, n_bad = {}, 0
    for proc in ["spinning", "weaving", "knitting", "dyeing", "finishing", "textile-assembly"]:
        path = os.path.join(RAW, "carbonfact", "datasets", proc, "impact-scores.csv")
        check(os.path.exists(path), f"Carbonfact: {path} not found (run fetch_all.py)")
        with open(path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            require(pd.DataFrame(columns=reader.fieldnames), ["descriptor", "GHG", "WTU"], f"carbonfact/{proc}")
            for r in reader:
                # kg of input needed per kg of output ("Input_required_kg"; knitting calls it "Input required (kg)")
                need = next((v for k, v in r.items() if k and k.lower().startswith("input")), "")
                try:
                    ghg, wtu, need = float(r["GHG"]), float(r["WTU"]), float(need or 1)
                except ValueError:
                    n_bad += 1
                    continue
                if ghg < 0 or wtu < 0 or need < 1:  # impacts can't be negative; a step can't need less than it makes
                    n_bad += 1
                    continue
                check(r["descriptor"] not in rows, f"Carbonfact: duplicate descriptor {r['descriptor']}")
                rows[r["descriptor"]] = (ghg, wtu, need)
    log("carbonfact", "parse impact scores (6 process files)", len(rows) + n_bad, len(rows),
        f"{n_bad} rows with non-numeric or impossible values dropped")
    return rows


CF = carbonfact()


def cf(key):
    """Look up one Carbonfact dataset by a unique substring of its descriptor."""
    hits = [d for d in CF if key in d]
    check(len(hits) == 1, f"Carbonfact: expected one process matching {key!r}, found {len(hits)}: {hits[:3]}")
    return CF[hits[0]]


SPIN = {  # 1 kg of yarn, world average
    "cotton": cf("SPINNING/FOR_WOVEN/RING#PLANT_FIBERS/COTTON?DTEX=150@"),
    "polyester": cf("SPINNING/RING#SYNTHETIC_FIBERS/POLYESTER?DTEX=150@"),
    "elastane": cf("SPINNING/DRY#SYNTHETIC_FIBERS/ELASTANE@"),  # spandex is dry-spun filament
}
DYE = {  # each fibre family needs its own dye class; a blend goes through both baths
    "cotton": ("reactive dyeing (cotton)", cf("DYEING/FABRIC/REACTIVE/BATCH/SOFTFLOW_JET#NATURAL_FIBERS@")),
    "polyester": ("disperse dyeing (polyester)", cf("DYEING/FABRIC/DISPERSE/BATCH/SOFTFLOW_JET#SYNTHETIC_FIBERS@")),
}


def with_losses(steps):
    """Carbonfact factors are per kg of each step's own output and leave material losses out; its README says to scale
    each upstream step by the kg its later steps need ("Input required"). Walking back from 1 kg of the final product
    gives every step's impact per kg of that product. [(step, (co2, water, need))] -> [(step, (co2, water))]"""
    out, kg = [], 1.0
    for step, (g, w, need) in reversed(steps):
        out.append((step, (g * kg, w * kg)))
        kg *= need
    return out[::-1]


def woven_fabric(mix):
    """Factory steps to make 1 kg of dyed woven fabric from a fibre mix {fibre: share}.
    Same chain for every fabric so only the fibre-dependent steps differ:
    spinning (share-weighted) -> sizing -> air-jet weaving -> desizing -> dyeing (one bath per fibre family with
    >= 10% share) -> heat-setting (only if the fabric has synthetic fibre), with material losses applied."""
    check(abs(sum(mix.values()) - 1) < 1e-9, f"fibre mix {mix} does not add up to 100%")
    steps = [("spinning", tuple(sum(SPIN[f][i] * s for f, s in mix.items()) for i in (0, 1, 2)))]
    steps.append(("sizing", cf("PREPARATION/SIZING/NATURAL_FIBERS#")))
    steps.append(("weaving", cf("WEAVING/AIR_JET#ANY?DTEX=150@")))
    steps.append(("desizing", cf("PREPARATION/DESIZING#")))
    for fibre in ("cotton", "polyester"):
        if mix.get(fibre, 0) >= 0.10:
            steps.append(DYE[fibre])
    if mix.get("polyester", 0) + mix.get("elastane", 0) > 0:
        steps.append(("heat-setting", cf("FINISHING/HEAT_SETTING#")))
    return with_losses(steps)


FABRICS = [
    ("100% cotton", {"cotton": 1.0}),
    ("100% polyester", {"polyester": 1.0}),
    ("65/35 poly-cotton", {"polyester": 0.65, "cotton": 0.35}),
    ("95/5 stretch cotton", {"cotton": 0.95, "elastane": 0.05}),
]

# ================================================================ Norway
print("Norway")
NOR = pd.read_csv(os.path.join(RAW, "norway", "NPCGA_datatable_1.1.csv"), sep=";", encoding="utf-8-sig", low_memory=False)
NOR.columns = [c.strip() for c in NOR.columns]
COND, TAG, KIND, WEIGHT = "Degree-of-wear (Condition scale, 1-5)", "Price Tag (0,1)", "Product type (#)", "Weight [gram]"
NFIB, NLAY = "Number of fibre (1+)", "Number of Layers (1+)"
require(NOR, ["ID (AXXXX)", "Sorted_as", "Age category (A, C, B)", WEIGHT, KIND, COND, TAG, NFIB, NLAY, "Fibre 1 Layer 1"], "norway")
n0 = len(NOR)

# 1. one row per garment
NOR = NOR.drop_duplicates()
NOR = NOR[~NOR["ID (AXXXX)"].duplicated()]
log("norway", "drop duplicate rows and garment IDs", n0, len(NOR))

# 2. numeric columns: coerce, and blank out values outside the scale the README defines (kept as rows, value = missing)
num_cols = [COND, TAG, NFIB, NLAY, WEIGHT, KIND] + [c for c in NOR.columns if c.startswith("Number of") or c.endswith("(0,1)") or c.endswith("(0,1+)")]
for c in dict.fromkeys(num_cols):
    NOR[c] = pd.to_numeric(NOR[c], errors="coerce")
bad_cond = NOR[COND].notna() & ~NOR[COND].isin([1, 2, 3, 4, 5])
bad_tag = NOR[TAG].notna() & ~NOR[TAG].isin([0, 1])
bad_w = NOR[WEIGHT].notna() & ((NOR[WEIGHT] <= 0) | (NOR[WEIGHT] > 10_000))
NOR.loc[bad_cond, COND], NOR.loc[bad_tag, TAG], NOR.loc[bad_w, WEIGHT] = None, None, None
log("norway", "range-check condition (1-5), price tag (0/1), weight (0-10 kg)", len(NOR), len(NOR),
    f"{int(bad_cond.sum())} conditions, {int(bad_tag.sum())} tags, {int(bad_w.sum())} weights set to missing")

# 3. stream labels
check(set(NOR.Sorted_as.dropna()) <= {"Donation", "T_waste"}, f"norway: unexpected Sorted_as values {set(NOR.Sorted_as.dropna())}")

# 4. fibre names: free text with typos and synonyms. Normalise to one name per fibre; drop values that are not fibres.
fibre_cols = [c for c in NOR.columns if c.startswith("Fibre") and not c.endswith("[%]")]
SYN = {"polyamid": "polyamide", "polyamide or nylon": "polyamide", "acryl": "acrylic", "polypropylenee": "polypropylene",
       "polyeurathane": "polyurethane", "eco cotton": "cotton", "viscosen": "viscose", "model": "modal", "woolm": "wool",
       "elastaneultiester": "elastomultiester", "acetane": "acetate", "polyester fleece": "polyester",
       "alpaca wool": "alpaca", "metallised": "metallic", "metal": "metallic", "true hemp": "hemp"}
NOT_FIBRE = {"2", ""}
raw_names = pd.concat([NOR[c] for c in fibre_cols]).dropna().astype(str).str.strip().str.lower()
fixed = raw_names.map(lambda v: SYN.get(v, v))
log("norway", "normalise fibre names (typos, synonyms, case)", raw_names.nunique(), fixed[~fixed.isin(NOT_FIBRE)].nunique(),
    f"{int((raw_names != fixed).sum())} labels renamed, {int(fixed.isin(NOT_FIBRE).sum())} non-fibre values dropped")


def fibres(row):
    """Set of fibre names in layer 1 (the shell fabric), normalised."""
    out = set()
    for c in [c for c in fibre_cols if c.endswith("Layer 1")]:
        v = row[c]
        if isinstance(v, str) and v.strip():
            v = SYN.get(v.strip().lower(), v.strip().lower())
            if v not in NOT_FIBRE:
                out.add(v)
    return frozenset(out)


NOR["fibres"] = NOR.apply(fibres, axis=1)
# consistency: the recorded fibre count should match the names listed (used only as a reported check, not a fix)
both = NOR[NOR[NFIB].notna() & (NOR["fibres"].map(len) > 0)]
mismatch = int((both[NFIB] < both["fibres"].map(len)).sum())
log("norway", "cross-check fibre count vs fibre names (layer 1)", len(both), len(both) - mismatch,
    f"{mismatch} garments list more layer-1 fibres than their fibre count (count covers all layers); not changed")

kinds = {
    "100% cotton": lambda s: s == {"cotton"},
    "100% polyester": lambda s: s == {"polyester"},
    "65/35 poly-cotton": lambda s: s == {"cotton", "polyester"},  # any poly-cotton ratio
    "95/5 stretch cotton": lambda s: s == {"cotton", "elastane"},  # any cotton/elastane ratio
}

blend_rows, step_rows = [], []
for name, mix in FABRICS:
    steps = woven_fabric(mix)
    co2, water = sum(s[1][0] for s in steps), sum(s[1][1] for s in steps)
    blend_rows.append({"fabric": name, "co2_kg": round(co2, 3), "water_m3": round(water, 3),
                       "n_norway": int(NOR["fibres"].map(kinds[name]).sum())})
    for step, (g, w) in steps:
        step_rows.append({"fabric": name, "step": step, "co2_kg": round(g, 3), "water_m3": round(w, 3)})
blends = pd.DataFrame(blend_rows)
steps_df = pd.DataFrame(step_rows)

# Frame 3 shows these full-chain results as they are. (They replaced the earlier hand-set Sketch 3 figures: polyester
# -7% CO2 / -12% water, poly-cotton +31% / +22%, stretch cotton +1% / +1%, which the chain does not reproduce.)
for base, col in (("100% cotton", "cotton"), ("100% polyester", "polyester")):
    b = blends.set_index("fabric").loc[base]
    blends[f"co2_vs_{col}_pct"] = ((blends.co2_kg / b.co2_kg - 1) * 100).round(1)
    blends[f"water_vs_{col}_pct"] = ((blends.water_m3 / b.water_m3 - 1) * 100).round(1)
output("blends.csv", blends)
output("blend_steps.csv", steps_df)
facts["norway_garments"] = len(NOR)
facts["norway_with_fibre_label"] = int((NOR["fibres"].map(len) > 0).sum())
facts["norway_blend_share"] = round(float((NOR["fibres"].map(len) > 1).sum() / (NOR["fibres"].map(len) > 0).sum()), 3)

# Frame 2: footprint of making a knitted T-shirt, by stage, per kg of garment (material losses applied)
# Wool is not in SPIN or DYE (no woven fabric uses it), so its two datasets are looked up here.
TSHIRT_STEPS = lambda fibre: [
    ("spinning", SPIN.get(fibre) or cf("SPINNING/RING#ANIMAL_FIBERS/WOOL_WORSTED?DTEX=150@")),
    ("knitting", cf("KNITTING/CIRCULAR#ANY?DTEX=150@")),
    ("dyeing", {"cotton": DYE["cotton"][1], "polyester": DYE["polyester"][1],
                "wool": cf("DYEING/FABRIC/ACID/BATCH/SOFTFLOW_JET#WOOL_AND_SILK@")}[fibre]),
    ("sewing", cf("ASSEMBLY/GENERIC#TSHIRT@")),
]
stage_rows = []
for fibre in ("cotton", "polyester", "wool"):
    for step, (g, w) in with_losses(TSHIRT_STEPS(fibre)):
        stage_rows.append({"material": fibre, "stage": step, "co2_kg": round(g, 3), "water_m3": round(w, 3)})
stages = pd.DataFrame(stage_rows)
output("tshirt_stages.csv", stages)
fabric_share = stages[stages.stage != "sewing"].co2_kg.sum() / stages.co2_kg.sum()
facts["fabric_making_share_of_factory_co2"] = round(float(fabric_share), 3)
facts["sewing_share_of_factory_co2"] = round(1 - float(fabric_share), 3)

# The story's T-shirt (frames 1, 2, 8 and 9): median weight of the T-shirts in the Norway data (weights outside 0-10 kg removed)
tees = NOR.loc[NOR[KIND] == 1, WEIGHT].dropna()
check(len(tees) > 1000, f"norway: only {len(tees)} T-shirts with a weight")
tshirt_kg = float(tees.median()) / 1000
log("norway", "T-shirts (product type 1) with a valid weight", int((NOR[KIND] == 1).sum()), len(tees), f"median {tshirt_kg * 1000:.0f} g")
cotton_tshirt = stages[stages.material == "cotton"]
facts["tshirt_count"] = len(tees)
facts["tshirt_weight_kg"] = round(tshirt_kg, 3)
facts["tshirt_factory_co2_kg"] = round(float(cotton_tshirt.co2_kg.sum()) * tshirt_kg, 3)
# Water for the same shirt: the Water Footprint Network's 10,000 L per kg of cotton fabric (mostly growing the cotton).
# That total mixes rain on the fields (green, 54%), water taken from rivers and aquifers (blue, 33%) and the volume needed
# to dilute pollution (grey, 13%): 5,384 + 3,253 + 1,344 = 9,982 m3 per tonne (Mekonnen & Hoekstra 2011, Table 3).
WFN_COTTON_L_PER_KG = 10_000
facts["tshirt_water_litres"] = round(WFN_COTTON_L_PER_KG * tshirt_kg)
facts["tshirt_blue_water_share"] = round(3253 / 9982, 3)
facts["tshirt_blue_water_litres"] = round(WFN_COTTON_L_PER_KG * tshirt_kg * 3253 / 9982)
# for the caveat: the same median for adult T-shirts labelled cotton only (age category is a / c / b in the file)
adult_cotton = NOR.loc[(NOR[KIND] == 1) & (NOR["Age category (A, C, B)"].astype(str).str.strip().str.lower() == "a")
                       & (NOR["fibres"] == frozenset({"cotton"})), WEIGHT].dropna()
facts["tshirt_adult_cotton_weight_kg"] = round(float(adult_cotton.median()) / 1000, 3)
facts["tshirt_adult_cotton_count"] = int(len(adult_cotton))

# Frame 7: condition of garments in the "textile waste, not for reuse" stream
waste_all = NOR[NOR.Sorted_as == "T_waste"]
waste = waste_all
grade = waste[COND].dropna().astype(int)
log("norway", "textile-waste stream, garments with a condition grade", len(waste_all), len(grade))
labels = {1: "Beyond repair", 2: "Unusable but repairable", 3: "Noticeable wear", 4: "Minor signs of use", 5: "Looks new"}
cond = grade.value_counts().sort_index()
tag = waste[TAG].dropna()
# condition of the garments that still had their price tag on; every one of them was graded, so the column sums to all
tagged = waste[waste[TAG] == 1][COND].dropna().astype(int)
check(len(tagged) == int(tag.sum()), "norway: some price-tagged waste garments have no condition grade")
output("waste_condition.csv", pd.DataFrame({
    "grade": cond.index, "label": [labels[g] for g in cond.index], "count": cond.values,
    "per100": (cond.values / cond.sum() * 100).round(1), "wearable": [g >= 4 for g in cond.index],
    "price_tag": tagged.value_counts().reindex(cond.index, fill_value=0).values}))
facts["waste_garments_graded"] = int(cond.sum())
facts["waste_wearable_share"] = round(float((grade >= 4).mean()), 3)
facts["waste_looks_new_share"] = round(float((grade == 5).mean()), 3)
facts["waste_price_tag_share"] = round(float(tag.mean()), 4)

# Frame 7 icons: the same stream as n_icons garments, by condition and garment type (Product type codes from the dataset
# README). n_icons is as many garments as it takes for one of them to carry a price tag (1 / tag rate), so the bin's
# single tagged garment shows the true rate.
n_icons = round(1 / float(tag.mean()))
GARMENT = {1: "tee", 2: "tee", 3: "tee", 4: "tee", 26: "sweater", 7: "jacket", 10: "jacket", 11: "jacket", 13: "jacket",
           5: "trousers", 6: "trousers", 8: "dress", 9: "dress"}  # everything else (hats, gloves, baby clothes, ...) = other
graded = waste.loc[grade.index]
kind = graded[KIND].map(GARMENT).fillna("other")
per_grade = largest_remainder(cond, n_icons)
icons = []
for g, n in per_grade.items():
    for k, c in largest_remainder(kind[grade == g].value_counts(), int(n)).items():
        if c:
            icons.append({"grade": g, "garment": k, "count": int(c)})
output("waste_icons.csv", pd.DataFrame(icons))
facts["waste_price_tag_grade"] = int(tagged.mode().iloc[0])  # the condition most price-tagged garments were in

# Frame 6: how many garments are simple enough for fibre-to-fibre recycling (sequential filters)
# A missing trim or decoration count is treated as 0 (none).
num = lambda c: NOR[c].fillna(0)
known = NOR[NOR[NFIB].notna() & NOR[NLAY].notna()].copy()
log("norway", "recycling funnel: garments with known fibre and layer counts", len(NOR), len(known),
    f"{len(NOR) - len(known)} without a fibre or layer count left out")
# hard parts that must be cut off before shredding
trims = sum(num(c) for c in ["Number of velcro  (0,1+)", "Number of metal buttons  (0,1+)", "Number of plastic buttons  (0,1+)",
                             "Number of metal zippers  (0,1+)", "Number of plastic zippers  (0,1+)",
                             "Number of metal rivets, eyelets or aglets (0,1+)"]).loc[known.index]
# coatings and decorations that contaminate the fibre stream
decor = sum(num(c) for c in ["Sequins (0,1)", "Number of pearls (0,1+)", "Membrane (0,1)", "Reflector (0,1+)",
                             "All over printed (0,1)", [c for c in NOR.columns if c.startswith("Print >")][0]]).loc[known.index]
# Each filter builds on the previous mask (steps[-1][1]), so the counts only go down.
steps = [("Garments with fibre and layer counts", pd.Series(True, index=known.index)),
         ("Single fibre (no blends)", known[NFIB] == 1)]
steps.append(("One layer", steps[-1][1] & (known[NLAY] == 1)))
steps.append(("No zips, buttons, rivets or velcro", steps[-1][1] & (trims == 0)))
steps.append(("No sequins, membranes or big prints", steps[-1][1] & (decor == 0)))
counts = pd.Series([int(m.sum()) for _, m in steps])
# whole garments out of 100: largest remainder over what each sieve removes (and what passes), so they add up to 100
removed = pd.concat([-counts.diff().iloc[1:], counts.iloc[[-1]]]).reset_index(drop=True)
removed_100 = largest_remainder(removed, 100)
left_100 = [100 - int(removed_100.iloc[:i].sum()) for i in range(len(steps))]
output("recycling_funnel.csv", pd.DataFrame({
    "step": [s for s, _ in steps], "count": counts.values,
    "per100": [round(m.sum() / len(known) * 100, 1) for _, m in steps], "left_of100": left_100}))
facts["recyclable_share"] = round(float(steps[-1][1].mean()), 3)
facts["recycling_funnel_garments"] = int(len(known))  # funnel denominator (fibre + layer count known)

# Frame 6 icons: the same 100 garments by the check that stops them (1-4; 5 = passes all four) and garment type, so the
# sieves show which kinds of clothes each check catches. Each check keeps its whole-garment count from removed_100 and
# splits it by garment type with the largest remainder, like frame 7's bin.
fails_at = pd.Series(5, index=known.index)
for k in range(len(steps) - 1, 0, -1):
    fails_at[steps[k - 1][1] & ~steps[k][1]] = k
kind6 = known[KIND].map(GARMENT).fillna("other")
sieve_icons = []
for k, n in enumerate(removed_100.values, start=1):
    for g, c in largest_remainder(kind6[fails_at == k].value_counts(), int(n)).items():
        if c:
            sieve_icons.append({"fails_at": k, "garment": g, "count": int(c)})
output("recycling_icons.csv", pd.DataFrame(sieve_icons))

# ================================================================ Sweden
print("Sweden")
# "Where donations go" uses the sorting plant only: stations 1-2 are Wargön Innovation, which sorts donated textiles.
# Station 3 is Myrorna's shops labelling stock they resell themselves (97% "Reuse"), not a sample of donations, and
# pooling it in would make donations look more local than they are.
sw = pd.read_csv(os.path.join(RAW, "sweden", "zenodo_labels.csv"), keep_default_na=False)
require(sw, ["path", "station", "usage"], "sweden")
n0 = len(sw)
sw = sw.drop_duplicates(subset="path")
log("sweden", "drop duplicate annotation files", n0, len(sw))
n0 = len(sw)
sw = sw[sw.station != ""]
log("sweden", "drop annotations with no station in their path", n0, len(sw))
n0 = len(sw)
sw["usage"] = sw.usage.str.strip()
sw = sw[~sw.usage.isin(["", "None", "none", "nan"])]
log("sweden", "drop garments with no destination label", n0, len(sw))
fix = {"rcycle": "Recycle"}  # typo; case also varies ("reuse", "Energy Recovery")
before = sw.usage.copy()
sw["usage"] = sw.usage.map(lambda u: fix.get(u.lower(), u[:1].upper() + u[1:].lower()))
log("sweden", "normalise destination labels (case, 'Rcycle' typo)", before.nunique(), sw.usage.nunique(),
    f"{int((before != sw.usage).sum())} labels fixed")
KNOWN_USAGE = {"Reuse", "Export", "Recycle", "Remake", "Repair", "Energy recovery"}
check(set(sw.usage) <= KNOWN_USAGE, f"sweden: unexpected destination labels {set(sw.usage) - KNOWN_USAGE}")
n0 = len(sw)
plant = sw[sw.station.isin(["station1", "station2"])]
log("sweden", "keep the sorting plant (stations 1-2), not Myrorna's shops (station 3)", n0, len(plant))
usage = Counter(plant.usage)
# the label is the sorters' intended destination, not a tracked outcome; "Export" means reuse outside Sweden
names = {"Reuse": "Reuse in Sweden", "Export": "Export for reuse", "Recycle": "Recycling"}
order = ["Reuse in Sweden", "Export for reuse", "Recycling", "Other"]
dest = Counter()
for label, n in usage.items():
    dest[names.get(label, "Other")] += n  # Other = repair, remake, energy recovery
total = sum(dest.values())
dcount = pd.Series([dest[d] for d in order], index=order)
output("donations.csv", pd.DataFrame({"destination": order, "count": dcount.values,
                                      "per100": [round(dest[d] / total * 100, 1) for d in order],
                                      "of100": largest_remainder(dcount, 100).values}))
facts["sweden_items"] = total
facts["sweden_usage_raw"] = dict(usage.most_common())
facts["sweden_export_share"] = round(dest["Export for reuse"] / total, 3)

# ================================================================ Eurostat
print("Eurostat")
eu = pd.read_csv(os.path.join(RAW, "eurostat", "env_wasgen_textiles.csv"))
require(eu, ["geo", "unit", "nace_r2", "hazard", "waste", "TIME_PERIOD", "OBS_VALUE"], "eurostat")
n0 = len(eu)
eu = eu[(eu.geo == "EU27_2020") & (eu.unit == "T") & eu.nace_r2.isin(["EP_HH", "C13-C15"]) & (eu.waste == "W076")
        & (eu.hazard == "HAZ_NHAZ")]
log("eurostat", "keep EU27, tonnes, textile waste (W076), households and textile factories", n0, len(eu))
n0 = len(eu)
eu = eu.assign(OBS_VALUE=pd.to_numeric(eu.OBS_VALUE, errors="coerce"), TIME_PERIOD=pd.to_numeric(eu.TIME_PERIOD, errors="coerce"))
eu = eu.dropna(subset=["OBS_VALUE", "TIME_PERIOD"])
eu = eu[eu.OBS_VALUE >= 0]
log("eurostat", "drop missing or negative values", n0, len(eu), "households have no 2012/2014 value")
check(not eu.duplicated(subset=["nace_r2", "TIME_PERIOD"]).any(), "eurostat: more than one value per sector and year")
eu["sector"] = eu.nace_r2.map({"EP_HH": "Households", "C13-C15": "Textile & clothing factories"})
eu = eu.rename(columns={"TIME_PERIOD": "year", "OBS_VALUE": "tonnes"})[["sector", "year", "tonnes"]].sort_values(["sector", "year"])
eu["year"] = eu.year.astype(int)
base = eu[eu.year == eu.year.min()].set_index("sector").tonnes
check(len(base) == 2, "eurostat: both sectors need a value in the first year")
eu["index"] = (eu.tonnes / eu.sector.map(base) * 100).round(1)
output("eu_textile_waste.csv", eu)
last = eu[eu.year == eu.year.max()].set_index("sector")
facts["eu_years"] = [int(eu.year.min()), int(eu.year.max())]
facts["eu_households_tonnes_last"] = int(last.loc["Households", "tonnes"])
facts["eu_households_change"] = round(float(last.loc["Households", "index"] / 100 - 1), 3)
facts["eu_factories_change"] = round(float(last.loc["Textile & clothing factories", "index"] / 100 - 1), 3)

# ================================================================ published figures (frames 4, 6 and 9)
print("Published figures")
# Primary sources, not downloaded. They replace the Kaggle "Fast Fashion Industry 2000-2023" file, whose "McKinsey" and
# "EPA" rows could not be traced: no source for 130 bn garments in 2019 or 15 -> 7 wears, and EPA's series ends in 2018.
EMF = "Ellen MacArthur Foundation 2017"  # A New Textiles Economy, p. 18 fig. 1 (sales, approximate) and p. 19 (wears -36%)
EPA = "EPA, Textiles: Material-Specific Data"  # textiles generated, million US short tons
PUBLISHED = [  # (series, unit, source, {year: value})
    ("Garments sold", "billion pieces", EMF, {2000: 50, 2015: 100}),  # 2015 is "more than 100 billion"
    # frame 4 stops at 2015, the same end year as the garments and wears series, so all three lines span 2000-2015
    ("US textile waste", "million US tons", EPA, {2000: 9.48, 2005: 11.51, 2010: 13.22, 2015: 16.06}),
    ("Wears per garment", "index", EMF, {2000: 100, 2015: 64}),  # "decreased by 36% compared to 15 years ago"
]
growth = []
for name, unit, src, vals in PUBLISHED:
    first = vals[min(vals)]
    for yr, v in sorted(vals.items()):
        growth.append({"series": name, "year": yr, "value": float(v), "unit": unit, "index": round(v / first * 100, 1), "source": src})
output("growth.csv", pd.DataFrame(growth))
facts["wears_decline_share"] = 0.36
# Frame 9's reference: a UK survey of women (Barnardo's 2015) put the average purchase at no more than 7 wears. Not a global average.
facts["wears_reference"] = 7
# Frame 6 context: what the US did with its textile waste in 2018, EPA's latest year (recycled 2.51, landfilled 11.30 of 17.03)
facts["us_textile_year"] = 2018
facts["us_textile_waste_mtons"] = 17.03
facts["us_textile_recycled_share"] = round(2.51 / 17.03, 3)
facts["us_textile_landfill_share"] = round(11.30 / 17.03, 3)

# ================================================================ output checks
print("Checks")
o = outputs
for name in ["donations.csv"]:
    d = o[name]
    check(d.of100.sum() == 100, f"{name}: of100 adds up to {d.of100.sum()}, not 100")
    check(abs(d.per100.sum() - 100) < 0.5, f"{name}: per100 adds up to {d.per100.sum()}")
f = o["recycling_funnel.csv"]
check(f["count"].is_monotonic_decreasing and f.left_of100.is_monotonic_decreasing, "funnel: a sieve can't add garments")
check(f.left_of100.iloc[0] == 100, "funnel: must start at 100")
check(abs(f.left_of100.iloc[-1] - f.per100.iloc[-1]) < 1, "funnel: whole-garment count drifted from the share")
ri = o["recycling_icons.csv"]
per_check = [int(x) for x in -f.left_of100.diff().iloc[1:]] + [int(f.left_of100.iloc[-1])]
check(ri.groupby("fails_at")["count"].sum().tolist() == per_check, "recycling icons don't match the funnel's garments per check")
check(o["waste_icons.csv"]["count"].sum() == n_icons, "waste icons don't add up to the bin size")
wc = o["waste_condition.csv"]
check(abs(wc[wc.wearable]["count"].sum() / wc["count"].sum() - facts["waste_wearable_share"]) < 0.001, "wearable share mismatch")
check(all(len(o["tshirt_stages.csv"].query("material == @m")) == 4 for m in ["cotton", "polyester", "wool"]), "T-shirt stages incomplete")
for k, v in facts.items():
    if k.endswith("_share"):
        check(0 <= v <= 1, f"facts.{k} = {v} is not a share")
check(abs(facts["sweden_export_share"] * 100 - o["donations.csv"].set_index("destination").loc["Export for reuse", "per100"]) < 0.1, "export share mismatch")
print("  all checks passed")

# ================================================================ write
os.makedirs(OUT, exist_ok=True)
for name, df in outputs.items():
    df.to_csv(os.path.join(OUT, name), index=False, lineterminator="\n")
    print(f"{name}: {len(df)} rows")
pd.DataFrame(LOG).to_csv(os.path.join(OUT, "cleaning_log.csv"), index=False, lineterminator="\n")
print(f"cleaning_log.csv: {len(LOG)} steps")
with open(os.path.join(OUT, "facts.json"), "w", encoding="utf-8") as fh:
    json.dump(facts, fh, indent=2)
print(json.dumps(facts, indent=2))
