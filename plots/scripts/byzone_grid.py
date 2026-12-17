#!/usr/bin/env python3
"""
By-zone comparison figures for up to 4 cases, laid out as a 2x2 grid (one panel per case).

    ~/miniconda3/bin/python byzone_grid.py --out DIR --title "Baseline: biomass / storage" \
        --sub "4_XX_XX_..._sequestration" \
        CASE_REL "Label" [CASE_REL "Label" ...]
    (CASE_REL relative to macro/; use NONE as CASE_REL for a "case not run" panel)

Writes into --out:
  ethylene_by_zone   production by route (ETHYLENE_Macro_byZone.py styles); solid red tick =
                     existing steam-cracker capacity per zone (eth.existing_capacity)
  ethanol_by_zone    production (+) / consumption (-) by route, per-zone DryMill Retirement
                     segment and red 90%-existing-capacity tick (ETHANOL_Macro_byZone.py styles)
  lf_by_zone         liquid-fuel production by route; fossil total (not zonal) per panel
  biomass_by_zone    cellulosic (agri/herb/wood) used by feedstock vs available, % used; corn excluded
  price_by_zone_co2_storage, price_by_zone_h2, price_by_zone_elec
                     time-weighted zonal CO2 storage price (-co2_captured dual, $/t),
                     H2 price ($/kg, 33.33 MWh/t) and electricity price (elec_<zone> dual,
                     $/MWh); CO2 cap price per panel
  byzone_values.csv  every plotted number
All as png + pdf (300 dpi). Data functions are reused from the 10_31 by-zone scripts and
biomass_utilization.py; results folder = $MACRO_RESULTS or newest results_NNN.
Needs Step 1 (annual_flow_results) for each case.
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
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

MB = "/Users/abbie/MacroEnergyExamples.jl/macro"
PL = "/Users/abbie/MacroEnergyExamples.jl/plots/10_31_SCENARIO_26w"
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
ZONES = ["CA", "NW", "SW", "TX", "NCEN", "CEN", "SE", "MIDAT", "NE"]
EPS = 0.005  # EJ: routes below this in every panel are left out
MWH_PER_T_H2 = 33.33


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


eth = _load("ethylene_by_zone_grid", f"{PL}/ethylene_by_zone/ethylene_by_zone_grid.py")
elf = _load("ethanol_lf_by_zone_grid", f"{PL}/ethanol_lf_by_zone/ethanol_lf_by_zone_grid.py")
sys.path.insert(0, f"{MB}/10_31_SCENARIO_26w/ethanol_levers_analysis")
sys.path.insert(0, f"{PC}/lcoe/liquid_fuels")
import biomass_utilization as bu  # noqa: E402
from c_lf_lcoe_by_fuel_plot import find_results_dir  # noqa: E402


# ------------------------------------------------------------------ generic grid
def grid(panels, title, sub, xlabel, out, name, draw, legend_handles, xlim):
    """panels: [(label, payload-or-None)]; draw(ax, payload) plots one panel."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
    axes[0, 0].invert_yaxis()
    y = np.arange(len(ZONES))
    for ax, (lab, payload) in zip(axes.flat, panels + [(None, None)] * (4 - len(panels))):
        ax.set_yticks(y, ZONES)
        ax.set_xlim(*xlim)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
        ax.tick_params(labelsize=26)
        ax.grid(axis="x", color="#dddddd", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        if lab is None:
            ax.set_visible(False)
            continue
        ax.set_title(lab, fontsize=30, fontweight="bold", loc="left")
        if payload is None:
            ax.text(0.5, 0.5, "case not run", transform=ax.transAxes, ha="center", va="center",
                    fontsize=26, color="#888")
            continue
        draw(ax, payload, y)
    for ax in axes[1]:
        ax.set_xlabel(xlabel, fontsize=26)
    fig.suptitle(title, fontsize=32, fontweight="bold", y=1.085)
    fig.text(0.5, 1.005, sub, ha="center", fontsize=22, color="#444")
    leg = fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                     fontsize=21, frameon=True, fancybox=True)
    leg.get_frame().set_edgecolor("#4a4a4a")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(out, f"{name}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def stacked(ax, t, cols, y, style, note_empty):
    lp = np.zeros(len(ZONES)); ln = np.zeros(len(ZONES))
    for c in cols:
        v = t[c].to_numpy()
        if np.abs(v).sum() <= 1e-9:
            continue
        col, hatch, hc = style(c)
        plt.rcParams["hatch.color"] = hc
        ax.barh(y, v, left=np.where(v >= 0, lp, ln), color=col, hatch=hatch, linewidth=0, height=0.75,
                edgecolor=hc, zorder=3)
        lp += np.clip(v, 0, None); ln += np.clip(v, None, 0)
    if not (lp.any() or ln.any()):
        ax.text(0.5, 0.5, note_empty, transform=ax.transAxes, ha="center", va="center", fontsize=26, color="#888")
    return lp, ln


def patches(cols, style, label):
    out = []
    for c in cols:
        col, hatch, hc = style(c)
        plt.rcParams["hatch.color"] = hc
        out.append(Patch(facecolor=col, hatch=hatch, edgecolor=hc, linewidth=0, label=label(c)))
    return out


def span(tables, cols, extra_pos=0.0):
    tl = [t for t in tables if t is not None]
    pos = max([t[cols].clip(lower=0).sum(axis=1).max() for t in tl] + [extra_pos, 1e-9])
    neg = min([t[cols].clip(upper=0).sum(axis=1).min() for t in tl] + [0.0])
    s = pos - neg
    return (neg - 0.05 * s if neg < 0 else 0, pos + 0.08 * s)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["hatch.linewidth"] = 1.2
    cases = list(zip(a.pairs[0::2], a.pairs[1::2]))
    T = (a.title + ": ") if a.title else ""
    rows = []

    st_y = eth.load_template_style()
    st_e = elf.template("ETHANOL_Macro_byZone.py")
    st_l = elf.template("LF_Macro_byZone.py")

    data = []
    for rel, lab in cases:
        if rel == "NONE":
            data.append((lab, None)); continue
        cdir = os.path.join(MB, rel)
        res = find_results_dir(cdir)
        print(lab, "->", os.path.relpath(res, MB))
        bal = os.path.join(res, "annual_flow_results/balance_specific_flows/annual_flows_balance_Ethylene.csv")
        d = dict(
            ethylene=eth.zone_table(bal, st_y) if os.path.exists(bal) else None,
            ethylene_existing=eth.existing_capacity(cdir, st_y),
            ethanol=elf.ethanol_table(st_e, cdir, res),
            lf=elf.lf_table(st_l, cdir, res),
            biomass=bu.utilization(cdir),
        )
        du = pd.read_csv(os.path.join(res, "balance_duals.csv"))
        w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].to_numpy()
        tw = lambda c: float((du[c].to_numpy() * w).sum() / w.sum())
        d["co2_storage"] = pd.Series({z: -tw(f"co2_captured_{z}") for z in ZONES})
        d["h2"] = pd.Series({z: tw(f"h2_{z}") * MWH_PER_T_H2 / 1000 for z in ZONES})
        d["elec"] = pd.Series({z: tw(f"elec_{z}") for z in ZONES})
        d["co2_cap"] = float(pd.read_csv(os.path.join(res, "co2_cap_duals.csv"))["CO2_Shadow_Price"].iloc[0])
        data.append((lab, d))
    live = [d for _, d in data if d is not None]

    # ---- ethylene
    tabs = [d["ethylene"] for d in live if d["ethylene"] is not None]
    if tabs:
        cols = [c for c in st_y["desired_order"] if any(t[c].abs().sum() > EPS for t in tabs)]
        sty = lambda c: (st_y["category_colors"].get(c, "#333"), st_y["category_hatch"].get(c, ""), "white")
        def draw_y(ax, d, y):
            t = d["ethylene"]
            if t is None:
                ax.text(0.5, 0.5, "no ethylene in this case", transform=ax.transAxes, ha="center",
                        va="center", fontsize=26, color="#888"); return
            stacked(ax, t, cols, y, sty, "no ethylene produced")
            for yi, x in zip(y, d["ethylene_existing"].reindex(ZONES).to_numpy()):
                if x > 1e-6:
                    ax.plot([x, x], [yi - 0.42, yi + 0.42], color="red", lw=2.5, zorder=4)
        hy = patches(cols, sty, lambda c: st_y["label_map"].get(c, c))
        ex_max = max(d["ethylene_existing"].max() for d in live)
        if ex_max > 0:
            hy.append(Line2D([], [], color="red", lw=2.5, label="Existing steam cracker capacity"))
        grid(data, f"{T}ethylene production by zone", a.sub, "Ethylene production (EJ/yr)", a.out,
             "ethylene_by_zone", draw_y, hy, span(tabs, cols, ex_max))
        for (lab, d) in data:
            if d is not None and d["ethylene"] is not None:
                for z in ZONES:
                    for c in cols:
                        if d["ethylene"].at[z, c]:
                            rows.append(dict(figure="ethylene", case=lab, zone=z, category=c, value=d["ethylene"].at[z, c], unit="EJ"))
                    rows.append(dict(figure="ethylene_existing_capacity", case=lab, zone=z, category="SteamCracker",
                                     value=d["ethylene_existing"][z], unit="EJ"))

    # ---- ethanol
    R = elf.RETIRE
    last_dm = max(i for i, c in enumerate(st_e["desired_order"]) if c.startswith("DryMill"))
    order = st_e["desired_order"][:last_dm + 1] + [R] + st_e["desired_order"][last_dm + 1:]
    tabs = [d["ethanol"][0] for d in live]
    cols = [c for c in order if any(t[c].abs().sum() > EPS for t in tabs)]
    sty_e = lambda c: ("#f2f2f2", "//", "#c8c8c8") if c == R else \
        (st_e["category_colors"].get(c, "#333"), st_e.get("category_hatch", {}).get(c, ""), "white")
    lines = [d["ethanol"][1] for d in live]
    def draw_e(ax, d, y):
        t, l90 = d["ethanol"]
        stacked(ax, t, cols, y, sty_e, "no ethanol produced")
        for yi, x in zip(y, l90.to_numpy()):
            if x > 1e-6:
                ax.plot([x, x], [yi - 0.42, yi + 0.42], color="red", lw=2.5, ls=(0, (1, 1)), zorder=4)
        ax.axvline(0, color="black", lw=1, zorder=4)
    h = patches(cols, sty_e, lambda c: elf.LABEL_OVERRIDE.get(c, st_e["label_map"].get(c, c)))
    if any(l.max() > 0 for l in lines):
        h.append(Line2D([], [], color="red", lw=2.5, ls=(0, (1, 1)), label="90% existing dry-mill capacity"))
    grid(data, f"{T}ethanol by zone", (a.sub + "; " if a.sub else "") + "+ production / − consumption",
         "Ethanol (EJ/yr)", a.out, "ethanol_by_zone", draw_e, h,
         span(tabs, cols, max(l.max() for l in lines)))
    for (lab, d) in data:
        if d is not None:
            for z in ZONES:
                for c in cols:
                    if d["ethanol"][0].at[z, c]:
                        rows.append(dict(figure="ethanol", case=lab, zone=z, category=c, value=d["ethanol"][0].at[z, c], unit="EJ"))

    # ---- LF
    tabs = [d["lf"][0] for d in live]
    cols = [c for c in st_l["desired_order"] if any(t[c].abs().sum() > EPS for t in tabs)]
    sty_l = lambda c: (st_l["category_colors"].get(c, "#333"), st_l.get("category_hatch", {}).get(c, ""), "white")
    def draw_l(ax, d, y):
        t, fossil = d["lf"]
        stacked(ax, t, cols, y, sty_l, "no zonal LF produced")
        ax.text(1.0, 1.02, f"fossil (not zonal): {fossil:.2f} EJ", transform=ax.transAxes,
                ha="right", va="bottom", fontsize=17, color="#444")
    grid(data, f"{T}liquid fuel production by zone", a.sub, "Liquid fuel production (EJ/yr)", a.out,
         "lf_by_zone", draw_l, patches(cols, sty_l, lambda c: st_l["label_map"].get(c, c)), span(tabs, cols))
    for (lab, d) in data:
        if d is not None:
            rows.append(dict(figure="lf", case=lab, zone="(global)", category="Fossil", value=d["lf"][1], unit="EJ"))
            for z in ZONES:
                for c in cols:
                    if d["lf"][0].at[z, c]:
                        rows.append(dict(figure="lf", case=lab, zone=z, category=c, value=d["lf"][0].at[z, c], unit="EJ"))

    # ---- biomass
    # cellulosic only (corn excluded from both used and available; caps = nodes.json supply segments)
    TYPES = [("agri", "Agricultural residues", "#5a9e3a"),
             ("herb", "Energy crops (herbaceous)", "#a6d96a"), ("wood", "Woody biomass", "#8c5a2b")]
    CELL = [t for t, _, _ in TYPES]
    amax = max(d["biomass"][d["biomass"].type.isin(CELL)].groupby("zone")["available_t_yr"].sum().max()
               for d in live) / 1e6
    def draw_b(ax, d, y):
        b = d["biomass"][d["biomass"].type.isin(CELL)]
        avail = b.groupby("zone")["available_t_yr"].sum().reindex(ZONES).fillna(0) / 1e6
        used = b.pivot_table(index="zone", columns="type", values="used_t_yr", aggfunc="sum").reindex(ZONES).fillna(0) / 1e6
        ax.barh(y, avail, height=0.8, color="#e3e3e3", zorder=2)
        left = np.zeros(len(ZONES))
        for t, _, col in TYPES:
            if t in used:
                ax.barh(y, used[t], left=left, height=0.5, color=col, zorder=3, linewidth=0)
                left += used[t].to_numpy()
        for yi, av, u in zip(y, avail, left):
            if av > 0:
                ax.text(av + amax * 0.015, yi, f"{100 * u / av:.0f}%", va="center", fontsize=16, color="#333")
        ax.text(1.0, 1.02, f"{left.sum():.0f} of {avail.sum():.0f} Mt ({100 * left.sum() / avail.sum():.0f}%)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=17, color="#444")
    hb = [Patch(facecolor="#e3e3e3", label="Available (supply cap × 8,760 h)")] + \
         [Patch(facecolor=c, label=f"Used: {l}") for t, l, c in TYPES
          if any(d["biomass"].loc[d["biomass"].type == t, "available_t_yr"].sum() > 0 for d in live)]
    grid(data, f"{T}cellulosic biomass utilization by zone",
         (a.sub + "; " if a.sub else "") + "excludes corn; label = % of available used",
         "Biomass (Mt/yr)", a.out, "biomass_by_zone", draw_b, hb, (0, amax * 1.2))
    for (lab, d) in data:
        if d is not None:
            for _, r in d["biomass"].iterrows():
                rows.append(dict(figure="biomass_used", case=lab, zone=r.zone, category=r.type, value=r.used_t_yr / 1e6, unit="Mt"))
                rows.append(dict(figure="biomass_available", case=lab, zone=r.zone, category=r.type, value=r.available_t_yr / 1e6, unit="Mt"))

    # ---- prices
    for key, ttl, xl, col, fmt in [("co2_storage", "CO$_2$ storage price by zone", r"CO$_2$ storage price (\$/t CO$_2$)", "#1a4f80", "{:.0f}"),
                                   ("h2", "H$_2$ price by zone", r"H$_2$ price (\$/kg, LHV)", "#2e8b57", "{:.2f}"),
                                   ("elec", "Electricity price by zone", r"Electricity price (\$/MWh)", "#d98c00", "{:.0f}")]:
        vals = np.concatenate([d[key].to_numpy() for d in live])
        lo, hi = min(0, vals.min()), vals.max()
        def draw_p(ax, d, y, key=key, col=col, fmt=fmt, lo=lo, hi=hi):
            v = d[key].reindex(ZONES).to_numpy()
            ax.barh(y, v, height=0.7, color=col, zorder=3)
            for yi, x in zip(y, v):
                ax.text(x + (hi - lo) * 0.015, yi, fmt.format(x), va="center", fontsize=16, color="#333")
            ax.text(1.0, 1.02, "CO$_2$ cap \\$" + f"{d['co2_cap']:.0f}/t", transform=ax.transAxes,
                    ha="right", va="bottom", fontsize=17, color="#444")
        grid(data, f"{T}{ttl}", (a.sub + "; " if a.sub else "") + "time-weighted annual mean of hourly prices",
             xl, a.out, f"price_by_zone_{key}", draw_p, [Patch(facecolor=col, label=xl)], (lo, hi + 0.2 * (hi - lo)))
        for (lab, d) in data:
            if d is not None:
                for z in ZONES:
                    rows.append(dict(figure=key, case=lab, zone=z, category="", value=d[key][z],
                                     unit={"co2_storage": "$/t", "h2": "$/kg", "elec": "$/MWh"}[key]))
                if key == "co2_storage":
                    rows.append(dict(figure="co2_cap", case=lab, zone="(global)", category="", value=d["co2_cap"], unit="$/t"))

    pd.DataFrame(rows).to_csv(os.path.join(a.out, "byzone_values.csv"), index=False)
    print("wrote byzone_values.csv")


if __name__ == "__main__":
    main()
