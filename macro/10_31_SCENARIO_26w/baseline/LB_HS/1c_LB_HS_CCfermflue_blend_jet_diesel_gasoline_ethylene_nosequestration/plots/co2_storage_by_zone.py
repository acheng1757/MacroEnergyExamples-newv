#!/usr/bin/env python3
"""CO2 storage capacity vs CO2 injected, by zone, for one MACRO case.

Usage (from this plots/ folder):
    ~/miniconda3/bin/python co2_storage_by_zone.py [--out DIR]

- Storage capacity: system/nodes.json, rhs_policy.CO2StorageConstraint (t-CO2/yr)
  summed over the co2_storage_<ZONE>_<site> nodes in each zone.
- Injected: CO2 Injection rows of
  results/annual_flow_results/balance_specific_flows/annual_flows_balance_Captured_CO2.csv
  (zone = edge-name prefix).
- Injection capacity (results/capacity.csv, CO2Injection, t/hr x 8760) goes in the
  check table only. It is 1-2 orders of magnitude above storage and never binds.
"""
import os, json, argparse
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
CASE_DIR = os.path.dirname(HERE)
CASE = os.path.basename(CASE_DIR)
RESULTS = os.path.join(CASE_DIR, CASE, "results")

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=HERE)
args = ap.parse_args()

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
zones = json.load(open(os.path.join(CASE_DIR, "system", "locations.json")))["locations"]

# storage capacity (Mt/yr)
storage = {z: 0.0 for z in zones}
n_sites = {z: 0 for z in zones}
for blk in json.load(open(os.path.join(CASE_DIR, "system", "nodes.json")))["nodes"]:
    for inst in blk["instance_data"]:
        if inst["id"].startswith("co2_storage_"):
            z = inst["id"].split("_")[2]
            storage[z] += inst.get("rhs_policy", {}).get("CO2StorageConstraint", 0.0) / 1e6
            n_sites[z] += 1

# injected (Mt/yr)
bal = pd.read_csv(os.path.join(RESULTS, "annual_flow_results", "balance_specific_flows",
                               "annual_flows_balance_Captured_CO2.csv"))
inj = bal[bal["Category"] == "CO2 Injection"]
injected = (-inj.groupby(inj["Edge"].str.split("_").str[0])["Annual_Flow"].sum() / 1e6)
injected = injected.reindex(zones, fill_value=0.0)

# injection capacity (Mt/yr), for the table only
cap = pd.read_csv(os.path.join(RESULTS, "capacity.csv"))
inj_cap = (cap[cap["resource_type"] == "CO2Injection"].groupby("zone")["capacity"].sum()
           * 8760 / 1e6).reindex(zones, fill_value=0.0)

tbl = pd.DataFrame({
    "storage_sites": pd.Series(n_sites),
    "storage_capacity_Mt_yr": pd.Series(storage),
    "co2_injected_Mt_yr": injected,
    "utilization_pct": (injected / pd.Series(storage) * 100).where(pd.Series(storage) > 0),
    "injection_capacity_Mt_yr": inj_cap,
}).reindex(zones)
tot = tbl.sum(numeric_only=True)
tot["utilization_pct"] = tot["co2_injected_Mt_yr"] / tot["storage_capacity_Mt_yr"] * 100
tbl.loc["TOTAL"] = tot
print(f"Case: {CASE}\n")
print(tbl.round(3).to_string())
os.makedirs(args.out, exist_ok=True)
tbl.round(6).to_csv(os.path.join(args.out, "co2_storage_by_zone.csv"))

# plot: storage capacity (light) with injected overlaid (dark)
fig, ax = plt.subplots(figsize=(6.4, 4.6))
y = range(len(zones))
cap_vals = [storage[z] for z in zones]
ax.barh(y, cap_vals, height=0.72, color="#d9d9d9", edgecolor="#7f7f7f", lw=0.8)
ax.barh(y, injected.values, height=0.42, color="#3b6e8f")
for i, z in enumerate(zones):
    if cap_vals[i] > 0:
        ax.text(cap_vals[i] + max(cap_vals) * 0.01, i, f"{cap_vals[i]:.1f}",
                va="center", fontsize=11)
ax.set_yticks(list(y)); ax.set_yticklabels(zones, fontsize=14)
ax.invert_yaxis()
ax.set_title("CO$_2$ Storage by Zone (Mt CO$_2$/yr)", fontsize=16, fontweight="bold")
ax.tick_params(axis="x", labelsize=14)
ax.xaxis.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
ax.set_xlim(0, max(cap_vals) * 1.12)
leg = ax.legend([Patch(facecolor="#d9d9d9", edgecolor="#7f7f7f"), Patch(facecolor="#3b6e8f")],
                [f"Storage Capacity (total {tot['storage_capacity_Mt_yr']:.1f})",
                 f"CO$_2$ Injected (total {tot['co2_injected_Mt_yr']:.1f})"],
                loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(args.out, f"co2_storage_by_zone.{ext}"), dpi=300, bbox_inches="tight")
print("saved", os.path.join(args.out, "co2_storage_by_zone.png"))
