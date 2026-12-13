"""Liquid-fuel supply by fuel type: what produces gasoline, diesel and jet fuel.

Usage: python3 lf_by_fuel.py [case_dir] [--out DIR]
  case_dir defaults to the case this script sits in (../). Reads
  <case>/results_001/results (or <case>/<case>/results)/annual_flow_results/
  all_nonzero_annual_flows_with_categories.csv
  (written by Step_1_Process_Macro_Flows_and_Balance_Demand.py).
Writes lf_by_fuel.(png|pdf|csv) to --out (default: this folder).
"""
import os, re, sys
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def find_results_dir(case_dir):
    """MACRO results folder of a case: <case>/results_001/results (della
    download layout, 12_12_SCENARIO_26w on) or <case>/<case>/results (10_31)."""
    case_dir = os.path.normpath(case_dir)
    for cand in (os.path.join(case_dir, "results_001", "results"),
                 os.path.join(case_dir, os.path.basename(case_dir), "results")):
        if os.path.isdir(cand):
            return cand
    raise FileNotFoundError(f"no results_001/results or <case>/results in {case_dir}")

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
out = HERE
if "--out" in args:
    i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
case_dir = os.path.abspath(args[0] if args else os.path.join(HERE, ".."))
case = os.path.basename(case_dir.rstrip("/"))
csv = os.path.join(find_results_dir(case_dir), "annual_flow_results",
                   "all_nonzero_annual_flows_with_categories.csv")
MWH_TO_EJ = 3.6e-9
FUELS = [("Gasoline", "gasoline"), ("Diesel", "diesel"), ("Jet Fuel", "jetfuel")]

# Same labels/colors as LF_Macro.py (keyed by MACRO category code)
PRODUCERS = {
    "B-G":       ("Bio-MTG",              "lightblue"),
    "B-G-CC31":  ("Bio-MTG CC31",         "cornflowerblue"),
    "B-G-CC99":  ("Bio-MTG CC99",         "royalblue"),
    "B-J-CC84":  ("Bio-FT (Jet) CC84",    "chocolate"),
    "B-J-CC99":  ("Bio-FT (Jet) CC99",    "saddlebrown"),
    "B-D-CC53":  ("Bio-FT (Diesel) CC53", "limegreen"),
    "B-D-CC99":  ("Bio-FT (Diesel) CC99", "forestgreen"),
    "B-D":       ("Bio-FT (Diesel)",      "yellowgreen"),
    "S-J":       ("Synfuel",              "plum"),
    "S-J-CC99":  ("Synfuel CC99",         "purple"),
    "Ethanol Upgrading": ("Eth. Upgrading (Diesel)", "gold"),
}
FOSSIL = {"gasoline": "#4d4d4d", "diesel": "#8c8c8c", "jetfuel": "#c2c2c2"}
EXTRA_COLORS = ["purple", "indigo", "#ffd700", "#e8630a", "teal", "olive", "pink"]

df = pd.read_csv(csv)
edge = df["Edge"].astype(str)
el = edge.str.lower()

rows = []  # (fuel, label, color, EJ)
for fuel, key in FUELS:
    # fossil supply (FossilFuelsUpstream "<fuel>_fossil_upstream_fuel_edge", or
    # the older constrained refinery's "global_fossil_petroleum_refinery_<fuel>_edge")
    fossil = el.str.contains(rf"{key}_fossil_upstream_fuel_edge$") | \
             el.str.contains(rf"fossil_petroleum_refinery_{key}_edge$")
    rows.append((fuel, f"Fossil {fuel}", FOSSIL[key], df.loc[fossil, "Annual_Flow"].sum()))
    # every other asset producing this fuel (edge ending "_<fuel>_edge" or "_<fuel>_production_edge", positive flow)
    # "_<fuel>_production_edge" covers the Ethanol_to_Diesel / _Gasoline_Diesel upgraders
    prod = el.str.contains(rf"_{key}(?:_production)?_edge$") & ~fossil & (df["Annual_Flow"] > 0) & \
           ~el.str.contains("blending|_use_|fossil")
    for cat, sub in df[prod].groupby(df.loc[prod, "Category"].fillna("Other")):
        lab, col = PRODUCERS.get(cat, (cat, None))
        rows.append((fuel, lab, col, sub["Annual_Flow"].sum()))
    if key == "gasoline":   # ethanol blended into the gasoline pool
        eth = el.str.contains("gasoline_blending_ethanol_edge")
        rows.append((fuel, "Ethanol (blended)", "#f4a300", -df.loc[eth, "Annual_Flow"].sum()))

# demand per fuel (end-use demand node) and any non-served demand
dem = {}
for fuel, key in FUELS:
    m = el.str.match(rf"^{key}_mw_global$")
    dem[fuel] = df.loc[m, "Annual_Flow"].sum()

t = pd.DataFrame(rows, columns=["Fuel", "Source", "Color", "MWh"])
t = t[t["MWh"].abs() * MWH_TO_EJ >= 0.005]          # drop slivers too thin to see (<0.005 EJ)
t["EJ"] = t["MWh"] * MWH_TO_EJ
extra = iter(EXTRA_COLORS)
t["Color"] = [c if isinstance(c, str) else next(extra) for c in t["Color"]]

print(f"\n{case}\nLiquid-fuel supply by fuel (EJ):")
for fuel, _ in FUELS:
    s = t[t.Fuel == fuel]
    print(f"  {fuel}: supply {s.EJ.sum():.3f}  demand {dem[fuel]*MWH_TO_EJ:.3f}  "
          f"net {s.EJ.sum() + dem[fuel]*MWH_TO_EJ:+.4f}")
    for _, r in s.sort_values("EJ", ascending=False).iterrows():
        print(f"      {r.Source:24s} {r.EJ:7.3f}  ({100*r.EJ/s.EJ.sum():5.1f}%)")
os.makedirs(out, exist_ok=True)
t.drop(columns="Color").assign(Demand_EJ=t.Fuel.map(dem) * MWH_TO_EJ).to_csv(
    os.path.join(out, "lf_by_fuel.csv"), index=False)

# ---- plot: one horizontal bar per fuel, demand left, producers stacked right
plt.rcParams["font.family"] = "Arial"
fig, ax = plt.subplots(figsize=(10, 5.2))
order = [f for f, _ in FUELS][::-1]                   # gasoline on top
handles = {"Demand": Patch(facecolor="bisque", label="Demand")}
for y, fuel in enumerate(order):
    d = dem[fuel] * MWH_TO_EJ
    ax.barh(y, d, color="bisque", height=0.6)
    left = 0.0
    for _, r in t[t.Fuel == fuel].sort_values("EJ", ascending=False).iterrows():
        ax.barh(y, r.EJ, left=left, color=r.Color, height=0.6)
        if r.EJ >= 0.5:
            ax.text(left + r.EJ / 2, y, f"{r.EJ:.2f}", ha="center", va="center",
                    fontsize=10, color="white" if r.Color in
                    ("#4d4d4d", "royalblue", "chocolate", "saddlebrown", "forestgreen", "purple", "indigo") else "black")
        left += r.EJ
        handles.setdefault(r.Source, Patch(facecolor=r.Color, label=r.Source))
ax.axvline(0, color="black", ls="--", lw=1)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=14)
ax.tick_params(axis="x", labelsize=13)
ax.set_xlabel("EJ", fontsize=13)
ax.set_title("Liquid Fuel Supply by Fuel (EJ)", fontsize=16, fontweight="bold")
leg = ax.legend(handles=list(handles.values()), loc="upper center",
                bbox_to_anchor=(0.5, -0.16), ncol=3, fontsize=11, frameon=True)
leg.get_frame().set_boxstyle("round,pad=0.3"); leg.get_frame().set_edgecolor("#4a4a4a")
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, f"lf_by_fuel.{ext}"), dpi=300, bbox_inches="tight")
print("saved", os.path.join(out, "lf_by_fuel.png"))
