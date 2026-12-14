"""
Biomass used vs available, per supply node, for one Macro case.

    python3 biomass_utilization.py <case_dir> [--out DIR]

case_dir is the folder holding assets/ and system/. Writes to --out (default:
case_dir):
  biomass_utilization.csv   per node: hourly cap, available and used (t/yr),
                            % used, share of hours at the cap, average dual,
                            top supply-segment price
  biomass_utilization.png/.pdf
                            residue / energy crops / wood panels, one bar per
                            zone: max available behind, used in front

Available = sum of the node's supply-segment maxima (t/h, an upper bound at
every time step, system/nodes.json) x 8760. Used = sum over the edges that draw
from the node of flow_t x time weight_t (flows.csv, time_weights.csv).
"""
import argparse
import glob
import json
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


def find_results_dir(case_dir):
    """MACRO results folder of a case: $MACRO_RESULTS (e.g. results_001) if set,
    else the newest <case>/results_NNN/results (della download layout,
    12_12_SCENARIO_26w on), else <case>/<case>/results (10_31)."""
    import glob as _glob
    case_dir = os.path.normpath(case_dir)
    pref = os.environ.get("MACRO_RESULTS")
    cands = ([os.path.join(case_dir, pref, "results")] if pref else []) + \
        [os.path.join(p, "results") for p in sorted(_glob.glob(os.path.join(case_dir, "results_[0-9][0-9][0-9]")), reverse=True)] + \
        [os.path.join(case_dir, os.path.basename(case_dir), "results")]
    for cand in cands:
        if os.path.isdir(cand):
            return cand
    raise FileNotFoundError(f"no results_NNN/results or <case>/results in {case_dir}")

PREFIX = {"Biomass_Corn": "biocorn", "Biomass_Agri": "bioagri",
          "Biomass_Herb": "bioherb", "Biomass_Wood": "biowood"}
PANELS = [("agri", "Agricultural residues"), ("herb", "Energy crops (herbaceous)"), ("wood", "Woody biomass")]
AT_CAP_TOL = 1e-2                 # an hour counts as "at the cap" within 1% (barrier, no crossover)
AVAIL_COLOR, USED_COLOR = "#d9d9d9", "#5a9e3a"   # used = the LCOE plots' biomass green


def supply_caps(case):
    nodes = json.load(open(os.path.join(case, "system", "nodes.json")))
    groups = [g for v in nodes.values() if isinstance(v, list) for g in v]
    caps, top = {}, {}
    for g in groups:
        if g.get("type") in PREFIX:
            for inst in g["instance_data"]:
                segs = list(inst.get("supply", {}).values())
                caps[inst["id"]] = sum(s["max"] for s in segs)
                top[inst["id"]] = max((s["price"] for s in segs), default=np.nan)
    return caps, top


def asset_nodes(case):
    """asset id (incl. retrofit ids) -> biomass node it draws from."""
    amap = {}

    def node_of(inst):
        zone = inst.get("location") or inst["id"].removeprefix("Existing_").split("_", 1)[0]
        com = inst.get("biomass_commodity") or inst.get("biomass_consumption_commodity")
        for e in inst.get("edges", {}).values():
            if isinstance(e, dict):
                if str(e.get("start_vertex", "")).startswith("bio"):
                    return e["start_vertex"]
                if e.get("commodity") in PREFIX:
                    com = e["commodity"]
        return f"{PREFIX[com]}_{zone}" if com in PREFIX else None

    for f in glob.glob(os.path.join(case, "assets", "*.json")):
        for v in json.load(open(f)).values():
            for a in v:
                for inst in a.get("instance_data", []):
                    n = node_of(inst)
                    if n:
                        amap[inst["id"]] = n
                        for opt in inst.get("retrofit_options", []):
                            amap[opt["id"]] = n
    return amap


def utilization(case):
    res = find_results_dir(case)
    caps, top = supply_caps(case)
    amap = asset_nodes(case)

    flows = pd.read_csv(os.path.join(res, "flows.csv"))
    w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].values
    duals = pd.read_csv(os.path.join(res, "balance_duals.csv"))
    edges = [c for c in flows.columns if c.endswith(("_biomass_edge", "_biomass_consumption_edge"))]
    by_node = {}
    for c in edges:
        aid = re.sub(r"_(biomass_edge|biomass_consumption_edge)$", "", c)
        if aid not in amap:
            raise SystemExit(f"cannot map {c} to a biomass node")
        by_node.setdefault(amap[aid], []).append(c)

    rows = []
    for n, cap in sorted(caps.items()):
        use = flows[by_node.get(n, [])].abs().sum(axis=1).values if n in by_node else np.zeros(len(w))
        used, avail = (use * w).sum(), cap * w.sum()
        rows.append(dict(
            node=n, type=n.split("_")[0].removeprefix("bio"), zone=n.split("_", 1)[1],
            cap_t_per_h=cap, available_t_yr=avail, used_t_yr=used,
            used_pct=100 * used / avail if avail else np.nan,
            hours_at_cap_pct=100 * w[use >= cap * (1 - AT_CAP_TOL)].sum() / w.sum() if cap else np.nan,
            avg_dual=(duals[n].values * w).sum() / w.sum() if n in duals else np.nan,
            top_segment_price=top[n]))
    df = pd.DataFrame(rows)

    # Cross-check against the Step_1 biomass balance when it exists.
    step1 = os.path.join(res, "annual_flow_results", "balance_specific_flows", "annual_flows_balance_Biomass.csv")
    if os.path.exists(step1):
        s1 = -pd.read_csv(step1)["Annual_Flow"].sum()
        if abs(s1 - df["used_t_yr"].sum()) > 1e-6 * s1:
            raise SystemExit(f"used total {df['used_t_yr'].sum():.6g} != Step_1 biomass balance {s1:.6g}")
    return df


def plot(df, title, prefix):
    fig, axes = plt.subplots(1, 3, figsize=(20, 7.5))
    xmax = df.loc[df["type"].isin([p for p, _ in PANELS]), "available_t_yr"].max() / 1e6 * 1.18
    for ax, (typ, label), letter in zip(axes, PANELS, "ABC"):
        d = df[df["type"] == typ].sort_values("available_t_yr")
        y = np.arange(len(d))
        ax.barh(y, d["available_t_yr"] / 1e6, height=0.72, color=AVAIL_COLOR, zorder=2)
        ax.barh(y, d["used_t_yr"] / 1e6, height=0.46, color=USED_COLOR, zorder=3)
        for yi, (a, p) in enumerate(zip(d["available_t_yr"] / 1e6, d["used_pct"])):
            ax.text(a + 0.012 * xmax, yi, f"{p:.1f}%", va="center", fontsize=12, color="#333333")
        ax.set_yticks(y)
        ax.set_yticklabels(d["zone"], fontsize=14)
        ax.set_xlim(0, xmax)
        ax.tick_params(axis="x", labelsize=12, length=0)
        ax.tick_params(axis="y", length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.grid(axis="x", color="#e6e6e6", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        used, avail = d["used_t_yr"].sum() / 1e6, d["available_t_yr"].sum() / 1e6
        ax.set_title(f"{label}\n{used:.1f} of {avail:.1f} Mt/yr used ({100 * used / avail:.1f}%)",
                     fontsize=16, fontweight="bold", pad=12)
        ax.annotate(f"{letter}.", xy=(-0.1, 1), xycoords="axes fraction", xytext=(0, 26),
                    textcoords="offset points", fontsize=20, fontweight="bold", va="bottom")
    axes[1].set_xlabel("Biomass (Mt/yr)", fontsize=14)
    fig.suptitle(title, fontsize=19, fontweight="bold", y=1.01)
    fig.legend(handles=[Patch(color=AVAIL_COLOR, label="Maximum available (supply cap × 8,760 h)"),
                        Patch(color=USED_COLOR, label="Used by the model")],
               loc="lower center", ncol=2, fontsize=13, frameon=True, fancybox=True,
               edgecolor="#bbbbbb", bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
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

    df = utilization(case)
    df.to_csv(os.path.join(out, "biomass_utilization.csv"), index=False)
    label = os.path.basename(os.path.dirname(case))
    plot(df, f"Biomass used vs available — {label}: {os.path.basename(case)}",
         os.path.join(out, "biomass_utilization"))

    t = df.groupby("type")[["available_t_yr", "used_t_yr"]].sum() / 1e6
    t["used_pct"] = 100 * t["used_t_yr"] / t["available_t_yr"]
    print(t.round(1).to_string())
    print(f"Wrote {os.path.join(out, 'biomass_utilization')}.png/.pdf/.csv")


if __name__ == "__main__":
    main()
