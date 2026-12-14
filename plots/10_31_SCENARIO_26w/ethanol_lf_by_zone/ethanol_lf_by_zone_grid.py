#!/usr/bin/env python3
"""
Ethanol and liquid-fuel (LF) production by zone, 2x2 biomass/storage grid
(HB-HS, HB-LS, LB-HS, LB-LS), one figure per fuel per variant:

  sequestration    1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene
  nosequestration  ..._ethylene_nosequestration

Categories, colors, hatches and labels are read from ETHANOL_Macro_byZone.py
and LF_Macro_byZone.py, so the legends match the other plots.

Ethanol: production (+) by route. Ethanol consumed by dehydration to ethylene
and by ethanol upgrading is shown as negative. Per-zone DryMill Retirement
segment (standing rule) = 90% x (existing - deployed dry-mill capacity in that
zone), from results/capacity.csv DryMill_* biomass_consumption_edges, floored
at 0. It is converted with the existing_drymill.json ethanol_production ratio.
Red tick = 90% of the zone's existing dry-mill capacity.

LF: production by route. Fossil supply is a single global node with no zone, so
its system total is printed on each panel instead.

All panels of one fuel share an x-axis across both variants.

Run:  ~/miniconda3/bin/python ethanol_lf_by_zone_grid.py [--out DIR]
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

MACRO = "/Users/abbie/MacroEnergyExamples.jl/macro"
TPL = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes/Macro Plots Codes"
MWH_TO_EJ = 3.6e-9
DRYMILL_AVAILABILITY = 0.9
RETIRE = "DryMill Retirement"
RETIRE_STYLE = dict(color="#f2f2f2", hatch="//", hatch_color="#c8c8c8")
LABEL_OVERRIDE = {"Ethylene": "Dehydration to ethylene (consumption)"}
EPS = 0.005  # EJ: categories below this in every panel are left out

BS = [("HB_HS", "HB-HS"), ("HB_LS", "HB-LS"), ("LB_HS", "LB-HS"), ("LB_LS", "LB-LS")]
VARIANTS = [
    ("sequestration", "", "ethylene carbon sequestered (end-use emission = 0)"),
    ("nosequestration", "_nosequestration", "ethylene carbon released (end-use emission = 3.14 t CO$_2$/t)"),
]


def template(name):
    """Exec only the definitions of a *_byZone.py template (they run Step 1 and plot at import)."""
    src = open(os.path.join(TPL, name)).read()
    start = src.index("desired_order = [")
    stop = src.index("# Read MACRO")
    stop = src.rfind("# ----", 0, stop)
    g = {"pd": pd, "os": os, "json": json}
    exec(compile(src[start:stop], name, "exec"), g)
    return g


CASESETS = {  # set -> (folder under 10_31, case-name pattern, title tag, output file prefix)
    "baseline": ("baseline", "1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene{suf}", "", ""),
    "no_corn": ("no_corn", "1_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene_no_corn{suf}", " (no corn)", "no_corn_"),
}
CASESET = "baseline"


def case_dir(bs, suffix):
    folder, pat, _, _ = CASESETS[CASESET]
    c = pat.format(bs=bs, suf=suffix)
    root = os.path.join(MACRO, "10_31_SCENARIO_26w", folder, bs, c)
    return root, os.path.join(root, c, "results")


# ---------------------------------------------------------------- ethanol
def ethanol_table(st, cdir, res):
    b = pd.read_csv(os.path.join(res, "annual_flow_results/balance_specific_flows/annual_flows_balance_Ethanol.csv"))
    b.columns = b.columns.str.strip()
    b["EJ"] = pd.to_numeric(b["Annual_Flow"], errors="coerce").fillna(0.0) * MWH_TO_EJ
    b["cat"] = b.apply(st["map_macro_ethanol_category"], axis=1)
    b["Zone"] = b["Edge"].apply(st["extract_zone"])
    keep = b[b["cat"].isin(st["desired_order"])]
    unz = keep.loc[keep["Zone"].isna(), "EJ"].sum()
    if abs(unz) > 1e-4:
        print(f"  WARNING {res}: {unz:.4f} EJ ethanol unzoned")
    t = (keep.dropna(subset=["Zone"]).groupby(["Zone", "cat"])["EJ"].sum().unstack()
         .reindex(st["zone_list"]).fillna(0.0).reindex(columns=st["desired_order"], fill_value=0.0))
    for cat, zv in st["_load_ethanol_upgrading_consumption_by_zone"](res).items():
        if cat in t.columns:
            for z, v in zv.items():
                if z in t.index:
                    t.at[z, cat] = v * MWH_TO_EJ

    # per-zone dry-mill retirement + 90% existing line
    dm_path = os.path.join(cdir, "assets", "existing_drymill.json")
    if not os.path.exists(dm_path):  # e.g. no-corn cases: no existing dry mills
        t[RETIRE] = 0.0
        return t, pd.Series(0.0, index=st["zone_list"])
    dm = json.load(open(dm_path))
    mwh_p_t = dm["drymill"][0]["instance_data"][0]["transforms"]["ethanol_production"]
    to_ej = mwh_p_t * 8760 * MWH_TO_EJ
    c = pd.read_csv(os.path.join(res, "capacity.csv")).drop_duplicates()
    comp = c["component_id"].astype(str)
    m = comp.str.contains("_DryMill_") & comp.str.endswith("_biomass_consumption_edge")
    c = c[m].assign(zone=comp[m].str.split("_").str[0])
    g = c.groupby("zone")[["existing_capacity", "capacity"]].sum().reindex(st["zone_list"]).fillna(0.0)
    t[RETIRE] = (DRYMILL_AVAILABILITY * (g["existing_capacity"] - g["capacity"]).clip(lower=0) * to_ej).where(
        lambda s: s > 1e-4, 0.0)
    line90 = DRYMILL_AVAILABILITY * g["existing_capacity"] * to_ej
    return t, line90


# ---------------------------------------------------------------- LF
def lf_table(st, cdir, res):
    path = st["find_macro_lf_balance_file"](res)
    b = pd.read_csv(path)
    b.columns = b.columns.str.strip()
    b["EJ"] = pd.to_numeric(b["Annual_Flow"], errors="coerce").fillna(0.0) * MWH_TO_EJ
    b["cat"] = b.apply(st["map_macro_lf_category"], axis=1)
    fossil = b.loc[b["cat"] == "Fossil", "EJ"].sum()
    b["Zone"] = b["Edge"].apply(st["extract_zone"])
    keep = b[b["cat"].isin(st["desired_order"])]
    unz = keep.loc[keep["Zone"].isna(), "EJ"].sum()
    if abs(unz) > 1e-4:
        print(f"  WARNING {res}: {unz:.4f} EJ LF unzoned")
    t = (keep.dropna(subset=["Zone"]).groupby(["Zone", "cat"])["EJ"].sum().unstack()
         .reindex(st["zone_list"]).fillna(0.0).reindex(columns=st["desired_order"], fill_value=0.0))
    for cat, zv in st["_load_ethanol_upgrading_by_process_by_zone"](res).items():
        if cat in t.columns:
            for z, v in zv.items():
                if z in t.index:
                    t.at[z, cat] = v * MWH_TO_EJ
    return t, fossil


# ---------------------------------------------------------------- plotting
def plot_fuel(fuel, st, tables, extras, out, xlabel):
    order = list(st["desired_order"]) + ([RETIRE] if fuel == "ethanol" else [])
    if fuel == "ethanol":  # retirement stacks right after the DryMill bars
        last_dm = max(i for i, c in enumerate(st["desired_order"]) if c.startswith("DryMill"))
        order = st["desired_order"][:last_dm + 1] + [RETIRE] + st["desired_order"][last_dm + 1:]
    tables_all = tables
    tables = {k: t for k, t in tables.items() if t is not None}
    active = [c for c in order if any(t[c].abs().sum() > EPS for t in tables.values())]
    left_out = {c: round(max(t[c].abs().sum() for t in tables.values()), 4) for c in order if c not in active}
    print(f"{fuel}: left out (max EJ in any panel):", {k: v for k, v in left_out.items() if v > 0})

    pos = max(t[active].clip(lower=0).sum(axis=1).max() for t in tables.values())
    neg = min(t[active].clip(upper=0).sum(axis=1).min() for t in tables.values())
    if fuel == "ethanol":
        pos = max(pos, max(e.max() for e in extras.values() if e is not None))
    span = pos - neg
    xlim = (neg - 0.05 * span if neg < 0 else 0, pos + 0.08 * span)

    def style(c):
        if c == RETIRE:
            return RETIRE_STYLE["color"], RETIRE_STYLE["hatch"], "#c8c8c8"
        return st["category_colors"].get(c, "#333"), st.get("category_hatch", {}).get(c, ""), "white"

    rows = []
    for v, _, sub in VARIANTS:
        fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
        axes[0, 0].invert_yaxis()
        zones = st["zone_list"]
        y = np.arange(len(zones))
        for ax, (bs, lab) in zip(axes.flat, BS):
            t = tables_all.get((v, bs))
            ax.set_title(lab, fontsize=30, fontweight="bold", loc="left" if fuel == "lf" else "center")
            ax.set_yticks(y, zones)
            ax.set_xlim(*xlim)
            if t is None:
                ax.text(0.5, 0.5, "case not run", transform=ax.transAxes, ha="center", va="center",
                        fontsize=26, color="#888")
                ax.tick_params(labelsize=26)
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
                continue
            lp = np.zeros(len(zones)); ln = np.zeros(len(zones))
            for c in active:
                vals = t[c].to_numpy()
                if np.abs(vals).sum() <= 1e-9:
                    continue
                col, hatch, hc = style(c)
                base = np.where(vals >= 0, lp, ln)
                plt.rcParams["hatch.color"] = hc
                ax.barh(y, vals, left=base, color=col, hatch=hatch, edgecolor=hc if c == RETIRE else "white",
                        linewidth=0, height=0.75)
                lp += np.clip(vals, 0, None); ln += np.clip(vals, None, 0)
                for z, val in zip(zones, vals):
                    if abs(val) > 0:
                        rows.append(dict(fuel=fuel, variant=v, bs=bs, zone=z, category=c, EJ=val))
            if not (lp.any() or ln.any()):
                ax.text(0.5, 0.5, f"no {'ethanol' if fuel == 'ethanol' else 'zonal LF'} produced",
                        transform=ax.transAxes, ha="center", va="center", fontsize=26, color="#888")
            if fuel == "ethanol":
                for yi, x in zip(y, extras[(v, bs)].to_numpy()):
                    if x > 1e-6:
                        ax.plot([x, x], [yi - 0.42, yi + 0.42], color="red", lw=2.5, ls=(0, (1, 1)))
                ax.axvline(0, color="black", lw=1)
            else:
                ax.text(1.0, 1.02, f"fossil (not zonal): {extras[(v, bs)]:.2f} EJ", transform=ax.transAxes,
                        ha="right", va="bottom", fontsize=17, color="#444")
            ax.set_title(lab, fontsize=30, fontweight="bold", loc="left" if fuel == "lf" else "center")
            ax.set_yticks(y, zones)
            ax.set_xlim(*xlim)
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
            ax.tick_params(labelsize=26)
            ax.grid(axis="x", color="#dddddd", linewidth=0.8)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        for ax in axes[1]:
            ax.set_xlabel(xlabel, fontsize=26)
        name = "Ethanol" if fuel == "ethanol" else "Liquid fuel"
        fig.suptitle(f"{name} production by zone{CASESETS[CASESET][2]}: {v}", fontsize=32, fontweight="bold", y=1.09)
        fig.text(0.5, 1.015, sub + ("; + production / − consumption" if fuel == "ethanol" else ""), ha="center", fontsize=22, color="#444")
        handles = []
        for c in active:
            col, hatch, hc = style(c)
            plt.rcParams["hatch.color"] = hc
            handles.append(Patch(facecolor=col, hatch=hatch, edgecolor=hc if c == RETIRE else "white", linewidth=0,
                                 label=LABEL_OVERRIDE.get(c, st["label_map"].get(c, c))))
        if fuel == "ethanol" and any(e is not None and e.max() > 0 for e in extras.values()):
            handles.append(Line2D([], [], color="red", lw=2.5, ls=(0, (1, 1)), label="90% existing dry-mill capacity"))
        leg = fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                         fontsize=21, frameon=True, fancybox=True)
        leg.get_frame().set_edgecolor("#4a4a4a")
        fig.tight_layout()
        base = os.path.join(out, f"{CASESETS[CASESET][3]}{fuel}_by_zone_{v}")
        for ext in ("png", "pdf"):
            fig.savefig(f"{base}.{ext}", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("wrote", base + ".png/.pdf")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--set", default="baseline", choices=list(CASESETS))
    ap.add_argument("--fuels", default="ethanol,lf", help="comma list of ethanol,lf")
    args = ap.parse_args()
    global CASESET
    CASESET = args.set
    fuels = args.fuels.split(",")
    os.makedirs(args.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["hatch.linewidth"] = 1.2

    st_e = template("ETHANOL_Macro_byZone.py")
    st_l = template("LF_Macro_byZone.py")
    te, xe, tl, xl = {}, {}, {}, {}
    for v, suf, _ in VARIANTS:
        for bs, _ in BS:
            cdir, res = case_dir(bs, suf)
            if not os.path.isdir(res):
                print(f"  not run: {cdir}")
                te[(v, bs)] = xe[(v, bs)] = tl[(v, bs)] = xl[(v, bs)] = None
                continue
            te[(v, bs)], xe[(v, bs)] = ethanol_table(st_e, cdir, res)
            tl[(v, bs)], xl[(v, bs)] = lf_table(st_l, cdir, res)

    rows = []
    if "ethanol" in fuels:
        rows += plot_fuel("ethanol", st_e, te, xe, args.out, "Ethanol (EJ/yr)")
    if "lf" in fuels:
        rows += plot_fuel("lf", st_l, tl, xl, args.out, "Liquid fuel production (EJ/yr)")
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(args.out, f"{CASESETS[CASESET][3]}ethanol_lf_by_zone_values.csv"), index=False)
    for fuel in fuels:
        d = df[df.fuel == fuel]
        print(f"\n{fuel} by category (EJ):")
        print(d.groupby(["variant", "category", "bs"])["EJ"].sum().unstack("bs").round(3).fillna(0).to_string())
    if "lf" in fuels:
        print("\nLF fossil (EJ):", {k: round(v, 3) for k, v in xl.items() if v is not None})


if __name__ == "__main__":
    main()
