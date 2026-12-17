#!/usr/bin/env python3
"""
Liquid-fuel balance split by fuel (gasoline / diesel / jet fuel) for up to 4 cases, as a 2x2 grid
(one panel per case, one bar per fuel; supply +, demand -).

    ~/miniconda3/bin/python lf_by_fuel_grid.py --out DIR --title "..." --sub "..." \
        CASE_REL "Label" [CASE_REL "Label" ...]
    (CASE_REL relative to macro/; NONE as CASE_REL gives a "case not run" panel)

Same categories, labels and colors as the liquid_fuels_balance panel (LF_Macro.py); its total over
the three fuels equals that panel's bar. The fuel of each row is the "Balance" column of
annual_flows_balance_Liquid_Fuels.csv (multi-product plants such as FT therefore appear on every fuel
they make). Ethanol_to_X upgrading comes from all_nonzero_annual_flows_with_categories.csv, fuel from
the edge suffix. Demand: gasoline = gasoline into Global_Gasoline_Blending (pre-blend; the ethanol
blended in is noted per panel), diesel / jet = <Fuel>_MW_Global. Non-served demand per fuel from
non_served_demand.csv (time-weighted).

Writes lf_by_fuel_grid.(png|pdf) and lf_by_fuel_grid_values.csv into --out.
Results folder = $MACRO_RESULTS or newest results_NNN. Needs Step 1 (annual_flow_results).
"""
import argparse
import importlib.util
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

MB = "/Users/abbie/MacroEnergyExamples.jl/macro"
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
PL = "/Users/abbie/MacroEnergyExamples.jl/plots/10_31_SCENARIO_26w"
MWH_TO_EJ = 3.6e-9
EPS = 0.005  # EJ: categories below this in every panel are left out
FUELS = [("Gasoline", "gasoline"), ("Diesel", "diesel"), ("Jet Fuel", "jetfuel")]
BAL = {"gasoline": "gasoline", "diesel": "diesel", "jetfuel": "jetfuel"}  # Balance column, lower-cased
ETH_UPG = [  # (LF_Macro category, asset substring, exclude substring)
    ("Ethanol to Gasoline", "_Ethanol_to_Gasoline_", "_Ethanol_to_Gasoline_Diesel_"),
    ("Ethanol to Gasoline Diesel", "_Ethanol_to_Gasoline_Diesel_", None),
    ("Ethanol to Diesel", "_Ethanol_to_Diesel_", None),
    ("Ethanol to JetFuel", "_Ethanol_to_JetFuel_", None),
]
LABEL = {"Demand": "Demand (diesel, jet fuel)", "Gasoline Blending": "Gasoline demand (pre-blend)"}  # this figure only


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


elf = _load("ethanol_lf_by_zone_grid", f"{PL}/ethanol_lf_by_zone/ethanol_lf_by_zone_grid.py")
sys.path.insert(0, f"{PC}/lcoe/liquid_fuels")
from c_lf_lcoe_by_fuel_plot import find_results_dir  # noqa: E402

ST = elf.template("LF_Macro.py")  # desired_order, category_colors, label_map, map_macro_lf_category, ...


def fuel_table(res):
    """DataFrame index = fuel key, columns = LF_Macro categories, EJ (demand negative); + ethanol blended EJ."""
    t = pd.DataFrame(0.0, index=[k for _, k in FUELS], columns=ST["desired_order"])
    b = pd.read_csv(ST["find_macro_lf_balance_file"](res))
    b.columns = b.columns.str.strip()
    b["EJ"] = pd.to_numeric(b["Annual_Flow"], errors="coerce").fillna(0.0) * MWH_TO_EJ
    b["cat"] = b.apply(ST["map_macro_lf_category"], axis=1)
    b["fuel"] = b["Balance"].astype(str).str.strip().str.lower()
    b = b[b["cat"].notna() & b["fuel"].isin(BAL)]
    for (f, c), v in b.groupby(["fuel", "cat"])["EJ"].sum().items():
        t.at[f, c] += v
    a = pd.read_csv(os.path.join(res, "annual_flow_results/all_nonzero_annual_flows_with_categories.csv"))
    a.columns = a.columns.str.strip()
    e = a["Edge"].astype(str)
    v = pd.to_numeric(a["Annual_Flow"], errors="coerce").fillna(0.0) * MWH_TO_EJ
    for cat, inc, exc in ETH_UPG:
        for _, k in FUELS:
            m = e.str.contains(inc, regex=False) & e.str.endswith(f"_{k}_production_edge")
            if exc:
                m &= ~e.str.contains(exc, regex=False)
            t.at[k, cat] += v[m].sum()
    t.at["gasoline", "Gasoline Blending"] = -abs(v[e == "Global_Gasoline_Blending_gasoline_edge"].sum())
    t.at["gasoline", "Demand"] = 0.0  # Gasoline_MW_Global is post-blend; LF_Macro excludes it too
    blended = abs(v[e == "Global_Gasoline_Blending_ethanol_edge"].sum())
    # non-served demand (supply side, like LF_Macro)
    nsd_p, tw_p = os.path.join(res, "non_served_demand.csv"), os.path.join(res, "time_weights.csv")
    if os.path.exists(nsd_p):
        nsd = pd.read_csv(nsd_p); tw = pd.read_csv(tw_p)
        w = pd.to_numeric(nsd["time"], errors="coerce").map(dict(zip(tw["time"], tw["weight"]))).fillna(0.0)
        for _, k in FUELS:
            cols = [c for c in nsd.columns if c.lower().startswith(k + "_")]
            t.at[k, "Non-Served Demand"] = sum((nsd[c] * w).sum() for c in cols) * MWH_TO_EJ
    return t, blended


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"
    cases = list(zip(a.pairs[0::2], a.pairs[1::2]))

    data, rows = [], []
    for rel, lab in cases:
        if rel == "NONE":
            data.append((lab, None)); continue
        res = find_results_dir(os.path.join(MB, rel))
        print(lab, "->", os.path.relpath(res, MB))
        t, blended = fuel_table(res)
        for name, k in FUELS:
            net = t.loc[k].sum()
            print(f"  {name:9s} supply {t.loc[k].clip(lower=0).sum():6.3f}  demand {t.loc[k].clip(upper=0).sum():7.3f}"
                  f"  net {net:+.4f}" + ("   <-- WARNING: does not balance" if abs(net) > 0.01 else ""))
            for c in ST["desired_order"]:
                if abs(t.at[k, c]) > 1e-9:
                    rows.append(dict(case=lab, fuel=name, category=c, label=ST["label_map"].get(c, c), EJ=t.at[k, c]))
        rows.append(dict(case=lab, fuel="Gasoline", category="Ethanol blended (note)", label="Ethanol blended", EJ=blended))
        data.append((lab, (t, blended)))
    live = [d[0] for _, d in data if d is not None]

    cols = [c for c in ST["desired_order"] if any(t[c].abs().max() > EPS for t in live)]
    pos = max(t[cols].clip(lower=0).sum(axis=1).max() for t in live)
    neg = min(t[cols].clip(upper=0).sum(axis=1).min() for t in live)
    s = pos - neg
    xlim = (neg - 0.04 * s, pos + 0.04 * s)

    fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
    y = np.arange(len(FUELS))
    axes[0, 0].invert_yaxis()
    for ax, (lab, d) in zip(axes.flat, data + [(None, None)] * (4 - len(data))):
        ax.set_yticks(y, [n for n, _ in FUELS])
        ax.set_xlim(*xlim)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
        ax.tick_params(labelsize=26)
        ax.grid(axis="x", color="#dddddd", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if lab is None:
            ax.set_visible(False); continue
        ax.set_title(lab, fontsize=30, fontweight="bold", loc="left")
        if d is None:
            ax.text(0.5, 0.5, "case not run", transform=ax.transAxes, ha="center", va="center",
                    fontsize=26, color="#888"); continue
        t, blended = d
        lp = np.zeros(len(FUELS)); ln = np.zeros(len(FUELS))
        for c in cols:
            v = t[c].reindex([k for _, k in FUELS]).to_numpy()
            if not np.abs(v).any():
                continue
            ax.barh(y, v, left=np.where(v >= 0, lp, ln), color=ST["category_colors"].get(c, "#333"),
                    linewidth=0, height=0.7, zorder=3)
            lp += np.clip(v, 0, None); ln += np.clip(v, None, 0)
        ax.axvline(0, color="black", ls="--", lw=1.2, zorder=4)
        ax.text(0.01, 0.03, f"+ {blended:.2f} EJ\nethanol\nblended", transform=ax.transAxes,
                ha="left", va="bottom", fontsize=16, color="#444", linespacing=1.1)
    for ax in axes[1]:
        ax.set_xlabel("Liquid fuel (EJ/yr)", fontsize=26)
    title = (a.title + ": " if a.title else "") + "liquid fuel balance by fuel"
    fig.suptitle(title, fontsize=32, fontweight="bold", y=1.085)
    sub = (a.sub + "; " if a.sub else "") + "+ supply / − demand"
    fig.text(0.5, 1.005, sub, ha="center", fontsize=22, color="#444")
    handles = [Patch(facecolor=ST["category_colors"].get(c, "#333"), linewidth=0,
                     label=LABEL.get(c, ST["label_map"].get(c, c))) for c in cols]
    leg = fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                     fontsize=21, frameon=True, fancybox=True)
    leg.get_frame().set_edgecolor("#4a4a4a")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(a.out, f"lf_by_fuel_grid.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "lf_by_fuel_grid_values.csv"), index=False)
    print("wrote", os.path.join(a.out, "lf_by_fuel_grid.png"))


if __name__ == "__main__":
    main()
