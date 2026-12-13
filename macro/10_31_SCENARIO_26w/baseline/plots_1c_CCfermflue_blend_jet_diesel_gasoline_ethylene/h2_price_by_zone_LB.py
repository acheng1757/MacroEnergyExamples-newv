#!/usr/bin/env python3
"""Zonal H2 prices (h2_<zone> balance duals) for the LB 2x2:
LB_HS / LB_LS  x  sequestration (ethylene carbon stored) / nosequestration (ethylene carbon emitted).

Annual price = time-weighted mean of the hourly dual using results/time_weights.csv
(the representative weeks have unequal weights, so a plain mean is biased low).
Units: $/MWh-H2 as written by MACRO; $/kg shown using 33.33 MWh/t (LHV).

Usage: ~/miniconda3/bin/python h2_price_by_zone_LB.py
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def find_results_dir(case_dir):
    """MACRO results folder of a case: <case>/results_001/results (della
    download layout, 12_12_SCENARIO_26w on) or <case>/<case>/results (10_31)."""
    case_dir = os.path.normpath(case_dir)
    for cand in (os.path.join(case_dir, "results_001", "results"),
                 os.path.join(case_dir, os.path.basename(case_dir), "results")):
        if os.path.isdir(cand):
            return cand
    raise FileNotFoundError(f"no results_001/results or <case>/results in {case_dir}")

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)  # .../baseline
ZONES = ["CA", "NW", "SW", "NCEN", "CEN", "TX", "SE", "MIDAT", "NE"]
MWH_PER_T_H2 = 33.33
CASES = [  # (label, folder, color)
    ("LB_HS sequestration",   "LB_HS/1c_LB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene", "#1f4e79"),
    ("LB_HS nosequestration", "LB_HS/1c_LB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene_nosequestration", "#8fb3d9"),
    ("LB_LS sequestration",   "LB_LS/1c_LB_LS_CCfermflue_blend_jet_diesel_gasoline_ethylene", "#a0461f"),
    ("LB_LS nosequestration", "LB_LS/1c_LB_LS_CCfermflue_blend_jet_diesel_gasoline_ethylene_nosequestration", "#f0a982"),
]

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]

rows = {}
for label, folder, _ in CASES:
    res = find_results_dir(os.path.join(BASE, folder))
    d = pd.read_csv(os.path.join(res, "balance_duals.csv"), usecols=[f"h2_{z}" for z in ZONES])
    w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].to_numpy()
    assert len(d) == len(w)
    rows[label] = {z: float((d[f"h2_{z}"].to_numpy() * w).sum() / w.sum()) for z in ZONES}
    rows[label]["Zone mean"] = sum(rows[label][z] for z in ZONES) / len(ZONES)
    rows[label]["Max-min spread"] = max(rows[label][z] for z in ZONES) - min(rows[label][z] for z in ZONES)

tbl = pd.DataFrame(rows)  # zones x cases, $/MWh
tbl["Noseq - seq (HS)"] = tbl["LB_HS nosequestration"] - tbl["LB_HS sequestration"]
tbl["Noseq - seq (LS)"] = tbl["LB_LS nosequestration"] - tbl["LB_LS sequestration"]
tbl["LS - HS (seq)"] = tbl["LB_LS sequestration"] - tbl["LB_HS sequestration"]
tbl["LS - HS (noseq)"] = tbl["LB_LS nosequestration"] - tbl["LB_HS nosequestration"]
print(tbl.round(1).to_string())
tbl.round(3).to_csv(os.path.join(HERE, "h2_price_by_zone_LB_usd_per_MWh.csv"))
(tbl * MWH_PER_T_H2 / 1000).round(3).to_csv(os.path.join(HERE, "h2_price_by_zone_LB_usd_per_kg.csv"))

fig, ax = plt.subplots(figsize=(7.2, 6.2))
n = len(CASES); h = 0.8 / n
for k, (label, _, color) in enumerate(CASES):
    ys = [i - 0.4 + h * (k + 0.5) for i in range(len(ZONES))]
    ax.barh(ys, [rows[label][z] for z in ZONES], height=h, color=color, label=label)
ax.set_yticks(range(len(ZONES))); ax.set_yticklabels(ZONES, fontsize=14)
ax.invert_yaxis()
ax.set_xlabel(r"\$/MWh-H$_2$ (time-weighted annual mean)", fontsize=13)
ax.tick_params(axis="x", labelsize=13)
ax.set_title("H$_2$ Price by Zone: LB_HS vs LB_LS", fontsize=16, fontweight="bold")
top = ax.secondary_xaxis("top", functions=(lambda x: x * MWH_PER_T_H2 / 1000, lambda y: y * 1000 / MWH_PER_T_H2))
top.set_xlabel(r"\$/kg-H$_2$ (LHV)", fontsize=13); top.tick_params(labelsize=12)
ax.set_xlim(0, max(max(r[z] for z in ZONES) for r in rows.values()) * 1.08)
leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, f"h2_price_by_zone_LB.{ext}"), dpi=300, bbox_inches="tight")
print("saved", os.path.join(HERE, "h2_price_by_zone_LB.png"))
