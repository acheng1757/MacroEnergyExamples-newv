#!/usr/bin/env python3
"""
Two 2x2 by-zone figures (one panel per case), same arguments as byzone_grid.py:

    ~/miniconda3/bin/python storage_biomass_grid.py --out DIR --title "..." --sub "..." \
        CASE_REL "Label" [CASE_REL "Label" ...]      (NONE = "case not run" panel)

co2_storage_by_zone   CO2 stored (Mt/yr, sum of <Z>_CO2_Injection_*_co2_captured_edge) over the zone's
                      storage cap. Cap per site = min(injection existing_capacity x 8760 [assets/co2_injection.json],
                      annual CO2StorageConstraint of its co2_storage node [system/nodes.json]), summed per zone.
biomass_to_lf_by_zone cellulosic biomass used (Mt/yr, Step 1 biomass balance; corn excluded) stacked by use: LF routes (Bio-MTG, Bio-FT Jet,
                      Bio-FT Diesel, by CC level, LF_Macro colors), ethanol, other (H2 / power / NG); available
                      (biomass_utilization.py) behind. Label = % of used biomass that goes to LF.
Plus storage_biomass_values.csv. png + pdf, 300 dpi. Results folder = $MACRO_RESULTS or newest results_NNN.
"""
import argparse
import importlib.util
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("byzone_grid", os.path.join(HERE, "byzone_grid.py"))
bz = importlib.util.module_from_spec(spec); spec.loader.exec_module(bz)
ZONES, MB, grid, bu, find_results_dir = bz.ZONES, bz.MB, bz.grid, bz.bu, bz.find_results_dir
ZRE = r"^(" + "|".join(ZONES) + r")_"

# biomass uses: (key, label, color); LF keys are Step 1 category codes, colors as LF_Macro.py
LF_USES = [("B-G", "Bio-MTG", "lightblue"), ("B-G-CC31", "Bio-MTG CC31", "cornflowerblue"),
           ("B-G-CC99", "Bio-MTG CC99", "royalblue"),
           ("B-J-CC75", "Bio-FT (Jet) CC75", "sandybrown"), ("B-J-CC84", "Bio-FT (Jet) CC84", "chocolate"),
           ("B-J-CC99", "Bio-FT (Jet) CC99", "saddlebrown"),
           ("B-D", "Bio-FT (Diesel)", "yellowgreen"), ("B-D-CC53", "Bio-FT (Diesel) CC53", "limegreen"),
           ("B-D-CC99", "Bio-FT (Diesel) CC99", "forestgreen")]
OTHER_USES = [("ETHANOL", "Cellulosic ethanol", "#f4a300"), ("OTHER", "Other (H2, power, NG)", "#7f7f7f")]
USES = LF_USES + OTHER_USES
LF_KEYS = {k for k, _, _ in LF_USES}
AVAIL = "#e3e3e3"; CAPC = "#e3e3e3"; STORED = "#1a4f80"


def co2_storage(cdir, res):
    inj = json.load(open(os.path.join(cdir, "assets", "co2_injection.json")))["CO2Injection"]
    nodes = json.load(open(os.path.join(cdir, "system", "nodes.json")))
    st = {}
    for g in (nodes["nodes"] if isinstance(nodes, dict) else nodes):
        for i in g.get("instance_data", []):
            v = (i.get("rhs_policy") or {}).get("CO2StorageConstraint")
            if v is not None:
                st[i["id"]] = float(v)
    a = pd.read_csv(os.path.join(res, "annual_flow_results/all_nonzero_annual_flows_with_categories.csv"))
    f = a[a["Edge"].str.contains("_CO2_Injection_") & a["Edge"].str.endswith("_co2_captured_edge")] \
        .set_index("Edge")["Annual_Flow"]
    cap = pd.Series(0.0, index=ZONES); stored = pd.Series(0.0, index=ZONES)
    for grp in inj:
        for i in grp["instance_data"]:
            z = i["id"].split("_")[0]
            c = i["existing_capacity"] * 8760
            if i.get("co2_storage") in st:
                c = min(c, st[i["co2_storage"]])
            cap[z] += c / 1e6
            stored[z] += -f.get(i["id"] + "_co2_captured_edge", 0.0) / 1e6
    other = -f.sum() / 1e6 - stored.sum()
    if abs(other) > 0.01:
        print(f"  WARNING: {other:.2f} Mt injected on edges not in co2_injection.json")
    over = stored > cap * 1.001 + 1e-6
    if over.any():
        print("  WARNING: stored above cap in", list(stored[over].index))
    return pd.DataFrame(dict(stored=stored, cap=cap))


def biomass_use(cdir, res):
    """Cellulosic biomass only (agri / herb / wood nodes); corn is left out of used and available."""
    b = pd.read_csv(os.path.join(res, "annual_flow_results/balance_specific_flows/annual_flows_balance_Biomass.csv"))
    b = b[b["Annual_Flow"] < 0].copy()
    amap = bu.asset_nodes(cdir)
    b["node"] = b["Edge"].str.replace(r"_(biomass_edge|biomass_consumption_edge)$", "", regex=True).map(amap)
    if b["node"].isna().any():
        raise SystemExit(f"cannot map biomass edges to nodes: {b.loc[b.node.isna(), 'Edge'].tolist()[:5]}")
    b = b[~b["node"].str.startswith("biocorn")]
    b["zone"] = b["node"].str.split("_", n=1).str[1]
    cat = b["Category"].astype(str)
    b["use"] = np.where(cat.isin(LF_KEYS), cat, np.where(b["Sector"] == "Ethanol", "ETHANOL", "OTHER"))
    unk = cat[cat.str.match(r"B-[GJD]") & ~cat.isin(LF_KEYS)].unique()
    if len(unk):
        print("  WARNING: LF biomass categories without a color, counted as OTHER:", list(unk))
    t = (-b.groupby(["zone", "use"])["Annual_Flow"].sum() / 1e6).unstack() \
        .reindex(index=ZONES, columns=[k for k, _, _ in USES]).fillna(0.0)
    u = bu.utilization(cdir)
    avail = u[u["type"] != "corn"].groupby("zone")["available_t_yr"].sum().reindex(ZONES).fillna(0.0) / 1e6
    return t, avail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"
    T = (a.title + ": ") if a.title else ""
    S = (a.sub + "; ") if a.sub else ""

    data, rows = [], []
    for rel, lab in zip(a.pairs[0::2], a.pairs[1::2]):
        if rel == "NONE":
            data.append((lab, None)); continue
        cdir = os.path.join(MB, rel); res = find_results_dir(cdir)
        print(lab, "->", os.path.relpath(res, MB))
        d = dict(co2=co2_storage(cdir, res), bio=biomass_use(cdir, res))
        c = d["co2"]; t, av = d["bio"]
        print(f"  CO2 stored {c.stored.sum():.1f} of {c.cap.sum():.1f} Mt cap;  biomass used {t.values.sum():.1f} Mt, "
              f"to LF {t[list(LF_KEYS & set(t.columns))].values.sum():.1f} Mt, available {av.sum():.1f} Mt")
        for z in ZONES:
            rows += [dict(figure="co2_storage", case=lab, zone=z, category=k, value=c.at[z, k], unit="Mt/yr")
                     for k in ("stored", "cap")]
            rows += [dict(figure="biomass_use", case=lab, zone=z, category=k, value=t.at[z, k], unit="Mt/yr")
                     for k in t.columns if t.at[z, k]]
            rows.append(dict(figure="biomass_available", case=lab, zone=z, category="", value=av[z], unit="Mt/yr"))
        data.append((lab, d))
    live = [d for _, d in data if d is not None]

    # ---- CO2 storage
    cmax = max(d["co2"].cap.max() for d in live)
    def draw_c(ax, d, y):
        c = d["co2"]
        ax.barh(y, c.cap, height=0.8, color=CAPC, zorder=2)
        ax.barh(y, c.stored, height=0.5, color=STORED, zorder=3, linewidth=0)
        for yi, cp, s in zip(y, c.cap, c.stored):
            if cp > 0:
                ax.text(cp + cmax * 0.015, yi, f"{100 * s / cp:.0f}%", va="center", fontsize=16, color="#333")
            else:
                ax.text(cmax * 0.015, yi, "no sites", va="center", fontsize=15, color="#888")
        ax.text(1.0, 1.02, f"{c.stored.sum():.0f} of {c.cap.sum():.0f} Mt ({100 * c.stored.sum() / c.cap.sum():.0f}%)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=17, color="#444")
    grid(data, f"{T}CO$_2$ storage utilization by zone",
         S + "cap per site = min(injection capacity, annual storage limit); label = % of cap used",
         r"CO$_2$ (Mt/yr)", a.out, "co2_storage_by_zone", draw_c,
         [Patch(facecolor=CAPC, label="Storage cap"), Patch(facecolor=STORED, label=r"CO$_2$ stored")],
         (0, cmax * 1.22))

    # ---- biomass to LF
    keys = [k for k, _, _ in USES if any(d["bio"][0][k].sum() > 0.5 for d in live)]  # Mt
    sty = {k: (l, c) for k, l, c in USES}
    amax = max(max(d["bio"][1].max(), d["bio"][0].sum(axis=1).max()) for d in live)
    def draw_b(ax, d, y):
        t, av = d["bio"]
        ax.barh(y, av, height=0.8, color=AVAIL, zorder=2)
        left = np.zeros(len(ZONES))
        for k in keys:
            v = t[k].to_numpy()
            ax.barh(y, v, left=left, height=0.5, color=sty[k][1], zorder=3, linewidth=0)
            left += v
        lf = t[[k for k in keys if k in LF_KEYS]].sum(axis=1).to_numpy()
        for yi, u, l, A in zip(y, left, lf, av):
            if u > 1e-3:
                ax.text(max(A, u) + amax * 0.015, yi, f"{100 * l / u:.0f}%", va="center", fontsize=16, color="#333")
        U, L = left.sum(), lf.sum()
        ax.text(1.0, 1.02, f"LF: {L:.0f} of {U:.0f} Mt used ({100 * L / U:.0f}%)" if U else "no biomass used",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=17, color="#444")
    grid(data, f"{T}cellulosic biomass allocated to liquid fuels by zone",
         S + "excludes corn; label = % of cellulosic biomass used that goes to LF", "Biomass (Mt/yr)", a.out, "biomass_to_lf_by_zone", draw_b,
         [Patch(facecolor=AVAIL, label="Available")] + [Patch(facecolor=sty[k][1], label=sty[k][0]) for k in keys],
         (0, amax * 1.2))

    pd.DataFrame(rows).to_csv(os.path.join(a.out, "storage_biomass_values.csv"), index=False)
    print("wrote storage_biomass_values.csv")


if __name__ == "__main__":
    main()
