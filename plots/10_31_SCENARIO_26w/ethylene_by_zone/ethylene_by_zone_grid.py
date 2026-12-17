#!/usr/bin/env python3
"""
Ethylene production by zone, 2x2 biomass/storage grid (HB-HS, HB-LS, LB-HS, LB-LS).

Makes one figure per variant of the 10_31 1c ethylene case:
  sequestration    1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene
                   (ethylene end-use emission_rate = 0: product carbon counted as stored)
  nosequestration  ..._ethylene_nosequestration
                   (emission_rate = 3.14 t CO2/t: product carbon released)

Each panel has one horizontal stacked bar per zone, split by production route.
Categories, colors and hatches come from ETHYLENE_Macro_byZone.py, so the legend
matches the other ethylene plots. All panels in both figures share one x-axis,
so the two figures can be compared directly.

Reads <case>/<case>/results/annual_flow_results/balance_specific_flows/
annual_flows_balance_Ethylene.csv (written by Step 1).

Run:  ~/miniconda3/bin/python ethylene_by_zone_grid.py [--out DIR]
"""
import argparse
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

MACRO = "/Users/abbie/MacroEnergyExamples.jl/macro"
TEMPLATE = ("/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes/"
            "Macro Plots Codes/ETHYLENE_Macro_byZone.py")

BS = [("HB_HS", "HB-HS"), ("HB_LS", "HB-LS"), ("LB_HS", "LB-HS"), ("LB_LS", "LB-LS")]
VARIANTS = [
    ("sequestration", "", "ethylene carbon sequestered (end-use emission = 0)"),
    ("nosequestration", "_nosequestration", "ethylene carbon released (end-use emission = 3.14 t CO$_2$/t)"),
]


def load_template_style():
    """Exec only the style/zone definitions of the by-zone template (it runs Step 1 and plots at import)."""
    src = open(TEMPLATE).read()
    start = src.index("GJ_PER_TONNE_ETHYLENE")
    stop = src.index("# Read MACRO ethylene balance")
    g = {"pd": pd}
    exec(compile(src[start:stop], TEMPLATE, "exec"), g)
    return g


def case_dir(bs, suffix):
    c = f"1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene{suffix}"
    return os.path.join(MACRO, "10_31_SCENARIO_26w/baseline", bs, c)


def case_csv(bs, suffix):
    c = f"1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene{suffix}"
    return os.path.join(case_dir(bs, suffix), c, "results",
                        "annual_flow_results/balance_specific_flows/annual_flows_balance_Ethylene.csv")


def zone_table(path, st):
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    df["Annual_Flow"] = pd.to_numeric(df["Annual_Flow"], errors="coerce").fillna(0.0)
    df["Zone"] = df["Edge"].apply(st["extract_zone"])
    prod = df[df["Category"].isin(st["desired_order"])]
    unzoned = prod.loc[prod["Zone"].isna(), "Annual_Flow"].sum()
    if abs(unzoned) > 1:
        print(f"  WARNING {path}: {unzoned:,.0f} t of production has no zone")
    t = (prod.dropna(subset=["Zone"]).groupby(["Zone", "Category"])["Annual_Flow"].sum()
         .unstack().reindex(st["zone_list"]).fillna(0.0))
    t = t.reindex(columns=st["desired_order"], fill_value=0.0)
    return t * st["TONNE_TO_EJ"]


def existing_capacity(cdir, st):
    """Existing steam-cracker ethylene capacity per zone (EJ/yr) from <case>/assets/existing_steam_crackers.json:
    ethane_consumption_edge existing_capacity (MWh/h) x ethylene_production (t/MWh) x 8760 h x availability (= 1)."""
    s = pd.Series(0.0, index=st["zone_list"])
    path = os.path.join(cdir, "assets", "existing_steam_crackers.json")
    if not os.path.exists(path):
        return s
    for group in json.load(open(path)).values():
        for blk in group:
            for inst in blk["instance_data"]:
                z = st["extract_zone"](inst["id"])
                cap = inst["edges"]["ethane_consumption_edge"].get("existing_capacity", 0.0)
                if z in s.index:
                    s[z] += cap * inst["transforms"]["ethylene_production"] * 8760
    return s * st["TONNE_TO_EJ"]


def nice_step(span, n=3):
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw:
            return m * mag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    st = load_template_style()
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["hatch.color"] = "white"
    plt.rcParams["hatch.linewidth"] = 1.2

    tables = {(v, bs): zone_table(case_csv(bs, suf), st) for v, suf, _ in VARIANTS for bs, _ in BS}
    eps = 0.005  # EJ (~100 kt): routes smaller than this in every panel are left out of the plot and legend
    active = [c for c in st["desired_order"] if any(t[c].abs().sum() > eps for t in tables.values())]
    dropped = {c: max(t[c].abs().sum() for t in tables.values()) for c in st["desired_order"] if c not in active}
    print("left out (max EJ in any panel):", {c: round(v, 4) for c, v in dropped.items() if v > 0})
    existing = {(v, bs): existing_capacity(case_dir(bs, suf), st) for v, suf, _ in VARIANTS for bs, _ in BS}
    xmax = max([t[active].sum(axis=1).max() for t in tables.values()] +
               [e.max() for e in existing.values()]) * 1.12
    step = nice_step(xmax)

    rows = []
    for (v, bs), t in tables.items():
        for z in st["zone_list"]:
            for c in active:
                if abs(t.at[z, c]) > 0:
                    rows.append(dict(variant=v, bs=bs, zone=z, category=c, EJ=t.at[z, c],
                                     Mt=t.at[z, c] / st["TONNE_TO_EJ"] / 1e6))
            e = existing[(v, bs)][z]
            rows.append(dict(variant=v, bs=bs, zone=z, category="Existing steam cracker capacity", EJ=e,
                             Mt=e / st["TONNE_TO_EJ"] / 1e6))
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "ethylene_by_zone_values.csv"), index=False)

    for v, _, sub in VARIANTS:
        fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
        axes[0, 0].invert_yaxis()
        for ax, (bs, lab) in zip(axes.flat, BS):
            t = tables[(v, bs)]
            left = pd.Series(0.0, index=t.index)
            for c in active:
                vals = t[c]
                if vals.abs().sum() <= eps:
                    continue
                ax.barh(t.index, vals, left=left, color=st["category_colors"].get(c, "#333"),
                        hatch=st["category_hatch"].get(c, ""), edgecolor="white", linewidth=0, height=0.75)
                left += vals
            for z, x in existing[(v, bs)].items():
                if x > 1e-6:
                    yi = list(t.index).index(z)
                    ax.plot([x, x], [yi - 0.42, yi + 0.42], color="red", lw=2.5, zorder=4)
            ax.set_title(lab, fontsize=30, fontweight="bold")
            ax.set_xlim(0, xmax)
            ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(step))
            ax.tick_params(labelsize=26)
            ax.grid(axis="x", color="#dddddd", linewidth=0.8)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        for ax in axes[1]:
            ax.set_xlabel("Ethylene production (EJ/yr)", fontsize=26)
        fig.suptitle(f"Ethylene production by zone: {v}", fontsize=32, fontweight="bold", y=1.075)
        fig.text(0.5, 1.005, sub, ha="center", fontsize=22, color="#444")
        handles = [Patch(facecolor=st["category_colors"].get(c, "#333"), hatch=st["category_hatch"].get(c, ""),
                         edgecolor="white", linewidth=0, label=st["label_map"].get(c, c)) for c in active]
        if any(existing[(v, bs)].max() > 0 for bs, _ in BS):
            handles.append(Line2D([], [], color="red", lw=2.5, label="Existing steam cracker capacity"))
        leg = fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                         fontsize=21, frameon=True, fancybox=True)
        leg.get_frame().set_edgecolor("#4a4a4a")
        fig.tight_layout()
        base = os.path.join(args.out, f"ethylene_by_zone_{v}")
        for ext in ("png", "pdf"):
            fig.savefig(f"{base}.{ext}", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("wrote", base + ".png/.pdf")

    for v, _, _ in VARIANTS:
        print(f"\n{v} totals (EJ):", {lab: round(tables[(v, bs)].to_numpy().sum(), 3) for bs, lab in BS})


if __name__ == "__main__":
    main()
