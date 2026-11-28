"""
Fossil refinery output possibilities vs what the model chose, for one case.

    python3 refinery_slate.py <case_dir> [--out DIR]

The ConstrainedFossilLiquidFuels refinery (assets/constrained_fossil_fuels_
upstream.json) bounds diesel and jet output relative to gasoline:
    min_diesel_ratio <= diesel/gasoline <= max_diesel_ratio
    min_jetfuel_ratio <= jet/gasoline   <= max_jetfuel_ratio
(The asset source is not on this machine; the per-gasoline reading is
inferred from the results, where diesel/gasoline sits exactly on
max_diesel_ratio and jet/gasoline exactly on min_jetfuel_ratio.)

Panel A: the feasible ratio box, the model's hourly operating points and the
annual point. Panel B: the product slate (% of refinery output) at the four
corners of the box and the model's annual slate.
Writes refinery_slate.png/.pdf/.csv to --out (default: case_dir).
"""
import argparse
import json
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

FUEL_COLORS = {"Gasoline": "#4d4d4d", "Diesel": "#8c8c8c", "Jet fuel": "#c2c2c2"}   # LF_Macro fossil colors
MODEL_COLOR = "#7b2d8e"


def bounds(case):
    data = json.load(open(os.path.join(case, "assets", "constrained_fossil_fuels_upstream.json")))
    t = next(iter(data.values()))[0]["global_data"]["transforms"]
    return dict(d_min=t["min_diesel_ratio"], d_max=t["max_diesel_ratio"],
                j_min=t["min_jetfuel_ratio"], j_max=t["max_jetfuel_ratio"])


def operation(case):
    res = os.path.join(case, os.path.basename(os.path.normpath(case)), "results")
    f = pd.read_csv(os.path.join(res, "flows.csv"))
    w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].values
    g, d, j = [f[f"Global_Fossil_Petroleum_Refinery_{x}_edge"].abs().values for x in ("gasoline", "diesel", "jetfuel")]
    G, D, J = (g * w).sum(), (d * w).sum(), (j * w).sum()
    return d / g, j / g, w, D / G, J / G


def slate(dg, jg):
    """% gasoline / diesel / jet of total refinery output for given ratios to gasoline."""
    tot = 1 + dg + jg
    return {"Gasoline": 100 / tot, "Diesel": 100 * dg / tot, "Jet fuel": 100 * jg / tot}


def plot(b, dg, jg, w, DG, JG, title, prefix):
    fig, (axA, axB) = plt.subplots(1, 2, figsize=(19, 7.8), gridspec_kw=dict(width_ratios=[1, 1.15]))

    # ── A: feasible ratio box ────────────────────────────────────────────────
    axA.add_patch(Rectangle((b["d_min"], b["j_min"]), b["d_max"] - b["d_min"], b["j_max"] - b["j_min"],
                            facecolor="#eeeeee", edgecolor="#555555", linewidth=1.8, zorder=1))
    axA.scatter(dg, jg, s=10 + 25 * w / w.max(), color=MODEL_COLOR, alpha=0.25, linewidths=0, zorder=3)
    axA.scatter([DG], [JG], s=320, marker="*", color=MODEL_COLOR, edgecolor="white", linewidth=1.2, zorder=4)
    corners = {"Min diesel,\nmin jet": (b["d_min"], b["j_min"]), "Max diesel,\nmin jet": (b["d_max"], b["j_min"]),
               "Min diesel,\nmax jet": (b["d_min"], b["j_max"]), "Max diesel,\nmax jet": (b["d_max"], b["j_max"])}
    dx, dy = 0.012, 0.004
    for name, (x, y) in corners.items():
        axA.plot(x, y, "s", color="#555555", markersize=7, zorder=2)
        ha = "right" if x == b["d_min"] else "left"
        va = "top" if y == b["j_min"] else "bottom"
        axA.text(x + (-dx if ha == "right" else dx), y + (-dy if va == "top" else dy), name,
                 ha=ha, va=va, fontsize=12, color="#333333")
    axA.annotate(f"Model (annual)\nD/G = {DG:.4f}, J/G = {JG:.4f}", xy=(DG, JG), xytext=(-150, 70),
                 textcoords="offset points", fontsize=12, color=MODEL_COLOR, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=MODEL_COLOR, lw=1.4))
    padx, pady = 0.09, 0.03
    axA.set_xlim(b["d_min"] - padx, b["d_max"] + padx)
    axA.set_ylim(b["j_min"] - pady, b["j_max"] + pady)
    axA.set_xlabel("Diesel / gasoline output", fontsize=14)
    axA.set_ylabel("Jet fuel / gasoline output", fontsize=14)
    axA.tick_params(labelsize=12)
    for s in ("top", "right"):
        axA.spines[s].set_visible(False)
    axA.grid(color="#e6e6e6", linewidth=0.8, zorder=0)
    axA.set_axisbelow(True)
    axA.set_title("Allowed output ratios", fontsize=17, fontweight="bold", pad=12)
    axA.annotate("A.", xy=(-0.12, 1), xycoords="axes fraction", xytext=(0, 8), textcoords="offset points",
                 fontsize=20, fontweight="bold", va="bottom")
    axA.legend(handles=[Patch(facecolor="#eeeeee", edgecolor="#555555", label="Feasible region"),
                        Line2D([], [], marker="o", color=MODEL_COLOR, alpha=0.4, linestyle="none", markersize=7,
                               label="Model, each time step"),
                        Line2D([], [], marker="*", color=MODEL_COLOR, linestyle="none", markersize=15,
                               label="Model, annual")],
               loc="lower center", bbox_to_anchor=(0.5, -0.27), ncol=3, fontsize=12,
               frameon=True, fancybox=True, edgecolor="#bbbbbb")

    # ── B: product slates ───────────────────────────────────────────────────
    rows = {n.replace("\n", " "): slate(x, y) for n, (x, y) in corners.items()}
    rows["Model (annual)"] = slate(DG, JG)
    names = list(rows)
    for yi, n in enumerate(names):
        left = 0.0
        for fuel, c in FUEL_COLORS.items():
            v = rows[n][fuel]
            axB.barh(yi, v, left=left, height=0.62, color=c, edgecolor="white", linewidth=1.5, zorder=2)
            axB.text(left + v / 2, yi, f"{v:.1f}%", ha="center", va="center", fontsize=12,
                     color="white" if fuel != "Jet fuel" else "#222222", zorder=3)
            left += v
    axB.set_yticks(range(len(names)))
    axB.set_yticklabels(names, fontsize=13)
    for t in axB.get_yticklabels():
        if t.get_text() == "Model (annual)":
            t.set_color(MODEL_COLOR)
            t.set_fontweight("bold")
    axB.invert_yaxis()
    axB.set_xlim(0, 100)
    axB.set_xlabel("Share of refinery output (%)", fontsize=14)
    axB.tick_params(axis="x", labelsize=12)
    axB.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        axB.spines[s].set_visible(False)
    axB.set_title("Product slate at each corner", fontsize=17, fontweight="bold", pad=12)
    axB.annotate("B.", xy=(-0.3, 1), xycoords="axes fraction", xytext=(0, 8), textcoords="offset points",
                 fontsize=20, fontweight="bold", va="bottom")
    axB.legend(handles=[Patch(color=c, label=f) for f, c in FUEL_COLORS.items()], loc="lower center",
               bbox_to_anchor=(0.5, -0.27), ncol=3, fontsize=13, frameon=True, fancybox=True, edgecolor="#bbbbbb")

    fig.suptitle(title, fontsize=18, fontweight="bold", y=1.02)
    fig.tight_layout(w_pad=5)
    for ext in ("png", "pdf"):
        fig.savefig(f"{prefix}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    return pd.DataFrame(rows).T.rename_axis("operating point")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("case_dir")
    p.add_argument("--out")
    a = p.parse_args()
    case = os.path.abspath(a.case_dir)
    out = a.out or case
    os.makedirs(out, exist_ok=True)

    b = bounds(case)
    dg, jg, w, DG, JG = operation(case)
    label = os.path.basename(os.path.dirname(case))
    tab = plot(b, dg, jg, w, DG, JG,
               f"Fossil refinery output possibilities — {label}: {os.path.basename(case)}",
               os.path.join(out, "refinery_slate"))
    tab.to_csv(os.path.join(out, "refinery_slate.csv"))
    print(f"bounds: {b}")
    print(f"model annual D/G {DG:.4f}, J/G {JG:.4f}")
    print(f"share of hours at max D/G: {w[dg >= b['d_max'] * (1 - 1e-3)].sum() / w.sum():.1%}, "
          f"at min J/G: {w[jg <= b['j_min'] * (1 + 1e-3)].sum() / w.sum():.1%}")
    print(tab.round(1).to_string())
    print(f"Wrote {os.path.join(out, 'refinery_slate')}.png/.pdf/.csv")


if __name__ == "__main__":
    main()
