#!/usr/bin/env python3
"""Ethylene production by zone for one MACRO case.

Usage (from this plots/ folder):
    ~/miniconda3/bin/python ethylene_balance_by_zone.py [--out DIR]

- Production rows from results/annual_flow_results/balance_specific_flows/
  annual_flows_balance_Ethylene.csv, grouped by zone (edge-name prefix) and
  Category. Colors, hatches, labels, and category order come from
  ETHYLENE_Macro.py so the plot matches the national ethylene balance.
- Demand is not plotted (all of it sits on the national node ethylene_demand_global).
- Red dashed marker on each bar: existing steam cracker capacity in that zone
  (existing_steam_crackers.json), converted the same way as ETHYLENE_Macro.py.
- Demand check: zonal Dolphyn demand (Ethylene_Demand.csv, Load_tonneperhr_z1..z9)
  summed over zones vs the MACRO national demand (system/demand.csv,
  Ethylene_Global_Demand), plus MACRO production vs the demand edge vs NSD.
"""
import os, sys, json, argparse
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D

PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
ETHYLENE_SCRIPT = os.path.join(PC, "Macro Plots Codes", "ETHYLENE_Macro.py")
DOLPHYN_ETHYLENE_DEMAND = ("/Users/abbie/Desktop/Dolphyn_to_Macro/Ethylene_Case_5_13/dolphyn/"
                           "B5_HB_HS_11w/Ethylene_Demand.csv")
# Dolphyn zone numbering (Generators_data.csv Zone/region)
DOLPHYN_ZONES = {1: "CA", 2: "NW", 3: "SW", 4: "TX", 5: "NCEN", 6: "CEN", 7: "SE", 8: "MIDAT", 9: "NE"}

HERE = os.path.dirname(os.path.abspath(__file__))
CASE_DIR = os.path.dirname(HERE)
CASE = os.path.basename(CASE_DIR)
RESULTS = os.path.join(CASE_DIR, CASE, "results")

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=HERE)
args = ap.parse_args()

# --- styling shared with ETHYLENE_Macro.py (category order/colors/hatches/labels)
src = open(ETHYLENE_SCRIPT).read()
style_src = src[src.index("desired_order = ["):src.index("# MACRO ethylene balance mapping")]
style = {}
exec(style_src, style)
desired_order, category_colors = style["desired_order"], style["category_colors"]
category_hatch, label_map = style["category_hatch"], style["label_map"]
sys.path.insert(0, PC)
from legend_utils import significant_legend_cols

GJ_PER_TONNE_ETHYLENE = 50.3
TONNE_TO_EJ = GJ_PER_TONNE_ETHYLENE * 1e-9
T_ETHANE_PER_T_ETHYLENE = 1.4277269
MWH_PER_T_ETHANE = 14.41666667

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]

# --- zones in model order
zones = json.load(open(os.path.join(CASE_DIR, "system", "locations.json")))["locations"]

# --- MACRO ethylene balance
bal = pd.read_csv(os.path.join(RESULTS, "annual_flow_results", "balance_specific_flows",
                               "annual_flows_balance_Ethylene.csv"))
bal["Annual_Flow"] = pd.to_numeric(bal["Annual_Flow"], errors="coerce").fillna(0.0)

def edge_zone(edge):
    e = edge[len("Existing_"):] if edge.startswith("Existing_") else edge
    z = e.split("_")[0]
    return z if z in zones else None

bal["Zone"] = bal["Edge"].map(edge_zone)
demand_rows = bal[bal["Zone"].isna()]
prod = bal[bal["Zone"].notna()]

unknown = sorted(set(prod["Category"]) - set(desired_order))
if unknown:
    raise ValueError(f"Categories not in ETHYLENE_Macro desired_order: {unknown}")

by_zone_t = (prod.groupby(["Zone", "Category"])["Annual_Flow"].sum()
             .unstack(fill_value=0.0).reindex(index=zones, fill_value=0.0))
by_zone = by_zone_t * TONNE_TO_EJ
active = [c for c in desired_order if c in by_zone.columns and by_zone[c].abs().sum() > TONNE_TO_EJ]
by_zone = by_zone[active]

# --- existing cracker capacity by zone (EJ/yr)
crackers = json.load(open(os.path.join(CASE_DIR, "assets", "existing_steam_crackers.json")))
exist_cap = {z: 0.0 for z in zones}
for blk in crackers["steamcracker_existing"]:
    for inst in blk["instance_data"]:
        z = edge_zone(inst["id"])
        mwh_hr = inst["edges"]["ethane_consumption_edge"]["existing_capacity"]
        exist_cap[z] += mwh_hr / MWH_PER_T_ETHANE / T_ETHANE_PER_T_ETHYLENE * 8760 * TONNE_TO_EJ

# --- demand checks
tw = pd.read_csv(os.path.join(RESULTS, "time_weights.csv"))
dem = pd.read_csv(os.path.join(CASE_DIR, "system", "demand.csv"))
nat_t_hr = dem["Ethylene_Global_Demand"]
nat_annual_t = float(nat_t_hr.mean() * 8760)

dz = pd.read_csv(DOLPHYN_ETHYLENE_DEMAND)
zcols = [c for c in dz.columns if c.startswith("Load_tonneperhr_z")]
zonal_t_hr = dz[zcols].mean().rename(lambda c: DOLPHYN_ZONES[int(c.split("_z")[-1])])
zonal_sum_series = dz[zcols].sum(axis=1)

nsd_t = 0.0
nsd_path = os.path.join(RESULTS, "non_served_demand.csv")
if os.path.exists(nsd_path):
    nsd = pd.read_csv(nsd_path)
    cols = [c for c in nsd.columns if c.lower().startswith("ethylene_demand_")]
    if cols:
        w = tw.set_index("time")["weight"] if "time" in tw.columns else None
        s = nsd[cols].sum(axis=1)
        nsd_t = float((s.values * nsd["time"].map(w).values).sum()) if w is not None and "time" in nsd.columns else float(s.sum())

total_prod_t = float(prod["Annual_Flow"].sum())
lines = []
lines.append(f"Case: {CASE}")
lines.append("")
lines.append("Zonal ethylene demand (Dolphyn Ethylene_Demand.csv), t/hr and Mt/yr:")
for z in zones:
    v = float(zonal_t_hr.get(z, 0.0))
    lines.append(f"  {z:6s} {v:12.4f} t/hr  {v*8760/1e6:8.3f} Mt/yr  ({v/nat_t_hr.mean()*100:5.1f}%)")
zsum = float(zonal_t_hr.sum())
lines.append(f"  {'SUM':6s} {zsum:12.4f} t/hr  {zsum*8760/1e6:8.3f} Mt/yr")
lines.append(f"MACRO national (Ethylene_Global_Demand): {nat_t_hr.mean():.4f} t/hr "
             f"(min {nat_t_hr.min():.4f}, max {nat_t_hr.max():.4f})  {nat_annual_t/1e6:.3f} Mt/yr")
diff = zsum - nat_t_hr.mean()
lines.append(f"Zonal sum - national = {diff:+.3e} t/hr  "
             f"[{'MATCH' if abs(diff) < 1e-6 * nat_t_hr.mean() else 'MISMATCH'}]; "
             f"zonal sum varies by hour by at most {zonal_sum_series.max()-zonal_sum_series.min():.2e} t/hr")
lines.append("")
lines.append("MACRO results:")
for _, r in demand_rows.iterrows():
    lines.append(f"  Demand-side edge {r['Edge']} ({r['Category']}): {r['Annual_Flow']/1e6:.4f} Mt/yr")
lines.append(f"  Ethylene non-served demand: {nsd_t/1e6:.4f} Mt/yr")
lines.append(f"  Total zonal production: {total_prod_t/1e6:.4f} Mt/yr  "
             f"(vs national demand {nat_annual_t/1e6:.4f} Mt/yr, diff {(total_prod_t+nsd_t-nat_annual_t)/1e6:+.2e})")
lines.append("")
lines.append("Production by zone (Mt/yr) vs zonal demand and existing cracker capacity:")
for z in zones:
    p = by_zone_t.loc[z].sum() / 1e6
    lines.append(f"  {z:6s} prod {p:8.3f}  demand {zonal_t_hr.get(z,0)*8760/1e6:8.3f}  "
                 f"existing cap {exist_cap[z]/TONNE_TO_EJ/1e6:8.3f}")
report = "\n".join(lines)
print(report)
os.makedirs(args.out, exist_ok=True)
open(os.path.join(args.out, "ethylene_balance_by_zone_check.txt"), "w").write(report + "\n")
(by_zone_t / 1e6).round(6).to_csv(os.path.join(args.out, "ethylene_balance_by_zone_Mt.csv"))

# --- plot
fig, ax = plt.subplots(figsize=(6.4, 4.6))
by_zone.plot(kind="barh", stacked=True, width=0.72, ax=ax,
             color=[category_colors[c] for c in active])
for container, col in zip(ax.containers, active):
    h = category_hatch.get(col, "")
    for p in container.patches:
        p.set_hatch(h); p.set_edgecolor("white" if h else "none")

for i, z in enumerate(zones):
    if exist_cap[z] > 0:
        ax.plot([exist_cap[z]] * 2, [i - 0.45, i + 0.45], color="red", lw=1.5, ls="--")

ax.set_yticklabels(zones, fontsize=14)
ax.set_ylabel("")
ax.set_title("Ethylene Production by Zone (EJ)", fontsize=16, fontweight="bold")
ax.tick_params(axis="x", labelsize=14)
ax.xaxis.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
ax.axvline(0, color="black", lw=1, ls="--")
ax.set_xlim(0, max(by_zone.sum(axis=1).max(), max(exist_cap.values())) * 1.08)
ax.invert_yaxis()

handles, labels = ax.get_legend_handles_labels()
h_by_l = dict(zip(labels, handles))
# Legend: categories >= 1% of national production (per-zone shares would list
# everything, since near-empty zones make tiny categories look significant)
sig = significant_legend_cols(by_zone.sum().to_frame().T, active)
leg_h = [h_by_l[c] for c in sig if c in h_by_l]
leg_l = [label_map.get(c, c) for c in sig if c in h_by_l]
if any(v > 0 for v in exist_cap.values()):
    leg_h.append(Line2D([0], [0], color="red", lw=1.5, ls="--"))
    leg_l.append("Existing Capacity (zone)")
leg = ax.legend(leg_h, leg_l, loc="upper center", bbox_to_anchor=(0.5, -0.12),
                ncol=2, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(args.out, f"ethylene_balance_by_zone.{ext}"), dpi=300, bbox_inches="tight")
print("saved", os.path.join(args.out, "ethylene_balance_by_zone.png"))
