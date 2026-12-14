#!/usr/bin/env python3
"""
CO2 storage price and H2 price by zone, 2x2 biomass/storage grid, sequestration vs nosequestration.

Cases (10_31): 1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene[_nosequestration]
for XX_XX in HB_HS, HB_LS, LB_HS, LB_LS.

Prices are time-weighted annual means of the hourly balance duals,
sum_t(dual_t * w_t) / sum_t(w_t), using results/time_weights.csv. This is the same
method as co2_price_storage_compare.py and h2_price_by_zone_LB.py.
  CO2 storage price = -(co2_captured_<zone> dual)            $/t CO2
  H2 price          = h2_<zone> dual ($/MWh) x 33.33 MWh/t / 1000   $/kg (LHV)
Each panel title also gives the CO2 cap price (co2_cap_duals.csv), seq / noseq.

Writes price_by_zone_{co2_storage,h2}.(png|pdf), price_by_zone_summary.(png|pdf)
and price_by_zone_values.csv.

Run:  ~/miniconda3/bin/python price_by_zone_grid.py [--out DIR]
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from PIL import Image

MACRO = "/Users/abbie/MacroEnergyExamples.jl/macro"
ZONES = ["CA", "NW", "SW", "TX", "NCEN", "CEN", "SE", "MIDAT", "NE"]
BS = [("HB_HS", "HB-HS"), ("HB_LS", "HB-LS"), ("LB_HS", "LB-HS"), ("LB_LS", "LB-LS")]
VARIANTS = [("sequestration", "", "#1a4f80"), ("nosequestration", "_nosequestration", "#9cc3e6")]
MWH_PER_T_H2 = 33.33
METRICS = [
    ("co2_storage", "CO$_2$ storage price by zone", r"CO$_2$ storage price (\$/t CO$_2$)"),
    ("h2", "H$_2$ price by zone", r"H$_2$ price (\$/kg, LHV)"),
]


def find_results_dir(case_dir):
    name = os.path.basename(case_dir.rstrip("/"))
    for p in (os.path.join(case_dir, "results_001", "results"), os.path.join(case_dir, name, "results")):
        if os.path.isdir(p):
            return p
    raise FileNotFoundError(case_dir)


def load(bs, suffix):
    c = f"1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene{suffix}"
    res = find_results_dir(os.path.join(MACRO, "10_31_SCENARIO_26w/baseline", bs, c))
    d = pd.read_csv(os.path.join(res, "balance_duals.csv"))
    w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].to_numpy()
    tw = lambda col: float((d[col].to_numpy() * w).sum() / w.sum())
    cap = float(pd.read_csv(os.path.join(res, "co2_cap_duals.csv"))["CO2_Shadow_Price"].iloc[0])
    return {
        "co2_storage": {z: -tw(f"co2_captured_{z}") for z in ZONES},
        "h2": {z: tw(f"h2_{z}") * MWH_PER_T_H2 / 1000 for z in ZONES},
        "co2_cap": cap,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"

    data = {(v, bs): load(bs, suf) for v, suf, _ in VARIANTS for bs, _ in BS}

    rows = []
    for (v, bs), r in data.items():
        for z in ZONES:
            rows.append(dict(variant=v, bs=bs, zone=z, co2_storage_usd_per_t=r["co2_storage"][z],
                             h2_usd_per_kg=r["h2"][z], h2_usd_per_MWh=r["h2"][z] * 1000 / MWH_PER_T_H2,
                             co2_cap_usd_per_t=r["co2_cap"]))
    pd.DataFrame(rows).round(3).to_csv(os.path.join(args.out, "price_by_zone_values.csv"), index=False)

    pngs = []
    for key, title, xlabel in METRICS:
        vals = [data[k][key][z] for k in data for z in ZONES]
        lo, hi = min(0, min(vals)), max(vals)
        pad = 0.22 * (hi - lo)  # room for value labels
        fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
        y = np.arange(len(ZONES))
        h = 0.38
        for ax, (bs, lab) in zip(axes.flat, BS):
            for i, (v, _, col) in enumerate(VARIANTS):
                xs = [data[(v, bs)][key][z] for z in ZONES]
                yy = y - h / 2 + i * h
                ax.barh(yy, xs, height=h, color=col, linewidth=0)
                for yi, x in zip(yy, xs):
                    ax.text(x + (hi - lo) * 0.01, yi, f"{x:.0f}" if key == "co2_storage" else f"{x:.2f}",
                            va="center", fontsize=15, color="#333")
            cs, cn = data[("sequestration", bs)]["co2_cap"], data[("nosequestration", bs)]["co2_cap"]
            ax.set_title(lab, fontsize=30, fontweight="bold")
            ax.text(1.0, 1.02, f"CO$_2$ cap \\${cs:.0f} / \\${cn:.0f}", transform=ax.transAxes,
                    ha="right", va="bottom", fontsize=17, color="#444")
            ax.set_yticks(y, ZONES)
            ax.set_xlim(lo, hi + pad)
            ax.tick_params(labelsize=26)
            ax.grid(axis="x", color="#dddddd", linewidth=0.8)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        axes[0, 0].invert_yaxis()
        for ax in axes[1]:
            ax.set_xlabel(xlabel, fontsize=26)
        ax0 = axes[0, 0]
        ax0.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
        fig.suptitle(f"{title}: sequestration vs. nosequestration (10_31)", fontsize=32, fontweight="bold", y=1.085)
        fig.text(0.5, 1.01, "time-weighted annual mean of hourly prices; top right of each panel: CO$_2$ cap price ($/t), seq / noseq".replace("$/t", r"\$/t"),
                 ha="center", fontsize=20, color="#444")
        handles = [Patch(facecolor=c, label=v) for v, _, c in VARIANTS]
        leg = fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                         fontsize=21, frameon=True, fancybox=True)
        leg.get_frame().set_edgecolor("#4a4a4a")
        fig.tight_layout()
        base = os.path.join(args.out, f"price_by_zone_{key}")
        for ext in ("png", "pdf"):
            fig.savefig(f"{base}.{ext}", dpi=300, bbox_inches="tight")
        plt.close(fig)
        pngs.append(base + ".png")
        print("wrote", base + ".png/.pdf")

    # side-by-side summary, panels scaled to a common height
    ims = [Image.open(p).convert("RGB") for p in pngs]
    H = max(im.height for im in ims)
    ims = [im.resize((int(im.width * H / im.height), H)) for im in ims]
    gap = 120
    canvas = Image.new("RGB", (sum(im.width for im in ims) + gap * (len(ims) + 1), H + 2 * gap), "white")
    x = gap
    for im in ims:
        canvas.paste(im, (x, gap))
        x += im.width + gap
    out = os.path.join(args.out, "price_by_zone_summary")
    canvas.save(out + ".png")
    canvas.save(out + ".pdf", resolution=300)
    print("wrote", out + ".png/.pdf")


if __name__ == "__main__":
    main()
