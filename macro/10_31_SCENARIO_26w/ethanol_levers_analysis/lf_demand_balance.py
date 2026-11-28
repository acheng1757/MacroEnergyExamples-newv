"""
How gasoline, diesel and jet fuel demand are met in one Macro case: one
horizontal bar per fuel, demand to the left of zero, supply by route stacked
to the right (EJ/yr). Labels and colors follow Macro Plots Codes/LF_Macro.py.

    python3 lf_demand_balance.py <case_dir> [--out DIR]

Reads the Step_1 file results/annual_flow_results/balance_specific_flows/
annual_flows_balance_Liquid_Fuels.csv plus the blending ethanol edge from
all_nonzero_annual_flows_with_categories.csv. Gasoline demand is the BLENDED
gasoline demand (Gasoline_MW_Global), so blended ethanol appears as a supply.
Each producer's output is split by the fuel edge it lands on, so FT diesel
plants also show up in the gasoline and jet bars (their co-products).
Stops if any fuel's supply differs from its demand by more than 0.1%.
Writes lf_demand_balance.png/.pdf/.csv to --out (default: case_dir).
"""
import argparse
import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

EJ_PER_MWH = 3.6e-9
FUELS = [("gasoline", "Gasoline", "Gasoline_MW_Global"),
         ("diesel", "Diesel", "Diesel_MW_Global"),
         ("jetfuel", "Jet fuel", "JetFuel_MW_Global")]

# (key, legend label, color) in stack order; colors from LF_Macro.py
SOURCES = [
    ("E-Blend",   "Ethanol blending",            "#c9a227"),
    ("B-G",       "Bio-MTG",                     "lightblue"),
    ("B-G-CC31",  "Bio-MTG CC31",                "cornflowerblue"),
    ("B-G-CC99",  "Bio-MTG CC99",                "royalblue"),
    ("B-J-CC75",  "Bio-FT (Jet) CC75",           "sandybrown"),
    ("B-J-CC84",  "Bio-FT (Jet) CC84",           "chocolate"),
    ("B-J-CC99",  "Bio-FT (Jet) CC99",           "saddlebrown"),
    ("B-D",       "Bio-FT (Diesel)",             "yellowgreen"),
    ("B-D-CC53",  "Bio-FT (Diesel) CC53",        "limegreen"),
    ("B-D-CC99",  "Bio-FT (Diesel) CC99",        "forestgreen"),
    ("S-J",       "Syn-FT (Jet)",                "purple"),
    ("S-J-CC99",  "Syn-FT (Jet) CC99",           "indigo"),
    ("S-J-CC99R", "Syn-FT (Jet) CC99 recycled",  "mediumpurple"),
    ("E-G",       "Eth. Upgrading (Gasoline)",   "#ffe866"),
    ("E-GD",      "Eth. Upgrading (Gas.+Diesel)", "#ffcc00"),
    ("E-D",       "Eth. Upgrading (Diesel)",     "#ffd700"),
    ("E-J",       "Eth. Upgrading (Jet)",        "#e6b800"),
    ("Ethylene Aux", "Ethylene Gasoline",        "#e8630a"),
    ("Fossil",    "Fossil refinery",             "#6b6b6b"),
    ("Other",     "Other",                       "#bbbbbb"),
]
DEMAND_COLOR = "bisque"
UPGRADE = {"Ethanol_to_Gasoline_Diesel": "E-GD", "Ethanol_to_Gasoline": "E-G",
           "Ethanol_to_Diesel": "E-D", "Ethanol_to_JetFuel": "E-J"}
LABEL_MIN_EJ = 0.25               # direct-label segments at least this large
MIN_SOURCE_EJ = 1e-3              # routes below this in every fuel fold into "Other"


def fuel_of(edge):
    e = edge.lower()
    for f, _, _ in FUELS:
        if e.endswith(f"{f}_edge") or e.endswith(f"{f}_production_edge"):
            return f
    return None


def source_of(row):
    cat, edge = str(row["Category"]), str(row["Edge"])
    if row["Sector"] == "Ethanol Upgrading":
        return next(v for k, v in UPGRADE.items() if k in edge)
    if cat == "Fossil Petroleum Refinery":
        return "Fossil"
    if cat in {k for k, _, _ in SOURCES}:
        return cat
    print(f"  note: liquid-fuel category '{cat}' ({edge}) has no label; counted as Other")
    return "Other"


def balance(case):
    name = os.path.basename(os.path.normpath(case))
    afr = os.path.join(case, name, "results", "annual_flow_results")
    lf = pd.read_csv(os.path.join(afr, "balance_specific_flows", "annual_flows_balance_Liquid_Fuels.csv"))
    allf = pd.read_csv(os.path.join(afr, "all_nonzero_annual_flows_with_categories.csv"))

    supply = lf[lf["Annual_Flow"] > 0].copy()
    supply["fuel"] = supply["Edge"].map(fuel_of)
    supply = supply[supply["fuel"].notna()]
    supply["source"] = supply.apply(source_of, axis=1)
    tab = supply.groupby(["fuel", "source"])["Annual_Flow"].sum().unstack(fill_value=0.0)

    blend = allf.loc[allf["Edge"] == "Global_Gasoline_Blending_ethanol_edge", "Annual_Flow"].abs().sum()
    tab["E-Blend"] = 0.0
    tab.loc["gasoline", "E-Blend"] = blend

    demand = {f: -lf.loc[lf["Edge"] == e, "Annual_Flow"].sum() for f, _, e in FUELS}
    for f, title, _ in FUELS:
        s = tab.loc[f].sum()
        if abs(s - demand[f]) > 1e-3 * demand[f]:
            raise SystemExit(f"{title}: supply {s:.6g} MWh != demand {demand[f]:.6g} MWh")
    tab = tab * EJ_PER_MWH
    if "Other" not in tab.columns:
        tab["Other"] = 0.0
    tiny = [c for c in tab.columns if c != "Other" and tab[c].max() < MIN_SOURCE_EJ]
    tab["Other"] += tab[tiny].sum(axis=1)          # routes that barely ran
    keys = [k for k, _, _ in SOURCES if k in tab.columns and tab[k].max() >= MIN_SOURCE_EJ]
    return tab[keys], {f: v * EJ_PER_MWH for f, v in demand.items()}


def plot(tab, demand, title, prefix):
    colors = {k: c for k, _, c in SOURCES}
    labels = {k: l for k, l, _ in SOURCES}
    fig, ax = plt.subplots(figsize=(14, 6.2))
    ys = range(len(FUELS))
    for y, (f, _, _) in zip(ys, FUELS):
        ax.barh(y, -demand[f], height=0.62, color=DEMAND_COLOR, edgecolor="white", linewidth=1.5, zorder=2)
        ax.text(-demand[f] / 2, y, f"Demand\n{demand[f]:.2f} EJ", ha="center", va="center",
                fontsize=12, color="#333333", zorder=3)
        left = 0.0
        for k in tab.columns:
            v = tab.loc[f, k] if f in tab.index else 0.0
            if v <= 0:
                continue
            ax.barh(y, v, left=left, height=0.62, color=colors[k], edgecolor="white", linewidth=1.5, zorder=2)
            if v >= LABEL_MIN_EJ:
                dark = colors[k] in ("royalblue", "forestgreen", "chocolate", "saddlebrown", "#6b6b6b", "purple", "indigo")
                ax.text(left + v / 2, y, f"{v:.2f}", ha="center", va="center", fontsize=11,
                        color="white" if dark else "#222222", zorder=3)
            left += v
    ax.axvline(0, color="black", linestyle=(0, (4, 3)), linewidth=1.2, zorder=4)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([t for _, t, _ in FUELS], fontsize=16)
    ax.invert_yaxis()
    lim = max(demand.values()) * 1.04
    ax.set_xlim(-lim, lim)
    ax.set_xlabel("Annual flow (EJ/yr)   ← demand  |  supply →", fontsize=14)
    ax.tick_params(axis="x", labelsize=13)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#e6e6e6", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.set_title(title, fontsize=18, fontweight="bold", pad=14)
    handles = [Patch(color=DEMAND_COLOR, label="Demand (gasoline = blended)")] + \
              [Patch(color=colors[k], label=labels[k]) for k in tab.columns]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=12, frameon=True, fancybox=True,
               edgecolor="#bbbbbb", bbox_to_anchor=(0.5, -0.16))
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{prefix}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("case_dir")
    p.add_argument("--out")
    a = p.parse_args()
    case = os.path.abspath(a.case_dir)
    out = a.out or case
    os.makedirs(out, exist_ok=True)

    tab, demand = balance(case)
    csv = tab.copy()
    csv.columns = [dict((k, l) for k, l, _ in SOURCES)[c] for c in csv.columns]
    csv.insert(0, "demand_EJ", pd.Series(demand))
    csv.index.name = "fuel"
    csv.to_csv(os.path.join(out, "lf_demand_balance.csv"))
    print((csv * 1).round(3).T.to_string())

    label = os.path.basename(os.path.dirname(case))
    plot(tab, demand, f"How liquid-fuel demand is met — {label}: {os.path.basename(case)}",
         os.path.join(out, "lf_demand_balance"))
    print(f"Wrote {os.path.join(out, 'lf_demand_balance')}.png/.pdf/.csv")


if __name__ == "__main__":
    main()
