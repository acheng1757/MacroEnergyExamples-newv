#!/usr/bin/env python3
"""
Biomass utilization by zone, 2x2 biomass/storage grid (HB-HS, HB-LS, LB-HS, LB-LS),
one figure per variant of the 10_31 1c ethylene case (sequestration / nosequestration).

Per zone: gray bar = total biomass available (sum of supply caps x 8760 h over all
feedstocks), stacked colored bars = biomass used, by feedstock; the label at the
end is % of available used. Uses utilization() from
macro/10_31_SCENARIO_26w/ethanol_levers_analysis/biomass_utilization.py,
so numbers match that script (and its Step 1 cross-check runs for each case).
All panels in both figures share one x-axis.

Run:  ~/miniconda3/bin/python biomass_by_zone_grid.py [--out DIR]
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

MACRO = "/Users/abbie/MacroEnergyExamples.jl/macro"
sys.path.insert(0, os.path.join(MACRO, "10_31_SCENARIO_26w/ethanol_levers_analysis"))
import biomass_utilization as bu  # noqa: E402

ZONES = ["CA", "NW", "SW", "TX", "NCEN", "CEN", "SE", "MIDAT", "NE"]
BS = [("HB_HS", "HB-HS"), ("HB_LS", "HB-LS"), ("LB_HS", "LB-HS"), ("LB_LS", "LB-LS")]
VARIANTS = [
    ("sequestration", "", "ethylene carbon sequestered (end-use emission = 0)"),
    ("nosequestration", "_nosequestration", "ethylene carbon released (end-use emission = 3.14 t CO$_2$/t)"),
]
TYPES = [("corn", "Corn", "#e6b422"), ("agri", "Agricultural residues", "#5a9e3a"),
         ("herb", "Energy crops (herbaceous)", "#a6d96a"), ("wood", "Woody biomass", "#8c5a2b")]
AVAIL_COLOR = "#e3e3e3"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"

    dfs = {}
    for v, suf, _ in VARIANTS:
        for bs, _ in BS:
            c = f"1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene{suf}"
            df = bu.utilization(os.path.join(MACRO, "10_31_SCENARIO_26w/baseline", bs, c))
            dfs[(v, bs)] = df.assign(variant=v, bs=bs)
    allv = pd.concat(dfs.values())
    allv.to_csv(os.path.join(args.out, "biomass_by_zone_values.csv"), index=False)

    avail_max = max(d.groupby("zone")["available_t_yr"].sum().max() for d in dfs.values()) / 1e6
    xlim = avail_max * 1.2

    for v, _, sub in VARIANTS:
        fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
        axes[0, 0].invert_yaxis()
        y = np.arange(len(ZONES))
        for ax, (bs, lab) in zip(axes.flat, BS):
            d = dfs[(v, bs)]
            avail = d.groupby("zone")["available_t_yr"].sum().reindex(ZONES).fillna(0) / 1e6
            used = d.pivot_table(index="zone", columns="type", values="used_t_yr", aggfunc="sum") \
                    .reindex(index=ZONES).fillna(0) / 1e6
            ax.barh(y, avail, height=0.8, color=AVAIL_COLOR, zorder=2)
            left = np.zeros(len(ZONES))
            for t, _, col in TYPES:
                if t in used:
                    ax.barh(y, used[t], left=left, height=0.5, color=col, zorder=3, linewidth=0)
                    left += used[t].to_numpy()
            for yi, a, u in zip(y, avail, left):
                if a > 0:
                    ax.text(a + xlim * 0.012, yi, f"{100 * u / a:.0f}%", va="center", fontsize=16, color="#333")
            tu, ta = left.sum(), avail.sum()
            ax.set_title(lab, fontsize=30, fontweight="bold")
            ax.text(1.0, 1.02, f"{tu:.0f} of {ta:.0f} Mt ({100 * tu / ta:.0f}%)", transform=ax.transAxes,
                    ha="right", va="bottom", fontsize=17, color="#444")
            ax.set_yticks(y, ZONES)
            ax.set_xlim(0, xlim)
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
            ax.tick_params(labelsize=26)
            ax.grid(axis="x", color="#dddddd", linewidth=0.8, zorder=0)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        for ax in axes[1]:
            ax.set_xlabel("Biomass (Mt/yr)", fontsize=26)
        fig.suptitle(f"Biomass utilization by zone: {v}", fontsize=32, fontweight="bold", y=1.09)
        fig.text(0.5, 1.015, sub + "; label = % of available used", ha="center", fontsize=22, color="#444")
        handles = [Patch(facecolor=AVAIL_COLOR, label="Available (supply cap × 8,760 h)")] + \
                  [Patch(facecolor=c, label=f"Used: {l}") for t, l, c in TYPES if allv.loc[allv.type == t, "used_t_yr"].sum() > 0
                   or allv.loc[allv.type == t, "available_t_yr"].sum() > 0]
        leg = fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                         fontsize=21, frameon=True, fancybox=True)
        leg.get_frame().set_edgecolor("#4a4a4a")
        fig.tight_layout()
        base = os.path.join(args.out, f"biomass_by_zone_{v}")
        for ext in ("png", "pdf"):
            fig.savefig(f"{base}.{ext}", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("wrote", base + ".png/.pdf")

    t = allv.groupby(["variant", "bs", "type"])[["used_t_yr", "available_t_yr"]].sum() / 1e6
    t["pct"] = 100 * t.used_t_yr / t.available_t_yr
    print(t.round(1).unstack("type").to_string())


if __name__ == "__main__":
    main()
