"""Liquid-fuel supply by fuel type, several cases side by side.

Usage: python3 lf_by_fuel_compare.py <case_dir> <label> [<case_dir> <label> ...] [--out DIR]
Same edge logic, labels and colors as ../lf_by_fuel.py (imported from there).
Per fuel, one horizontal bar per case: demand to the left, producers stacked right.
Writes lf_by_fuel_compare.(png|pdf|csv) to --out (default: this folder).
"""
import os, sys, re, types
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
out = HERE
if "--out" in args:
    i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
pairs = list(zip(args[0::2], args[1::2]))

# Pull constants (FUELS, PRODUCERS, FOSSIL, ...) and the per-case computation
# block out of the single-case script so both stay in sync.
src = open(os.path.join(HERE, "..", "lf_by_fuel.py")).read()
consts = src[src.index("MWH_TO_EJ ="):src.index("df = pd.read_csv(csv)")]
calc = src[src.index("df = pd.read_csv(csv)"):src.index('t["Color"] = [c if')]
g = {"pd": pd, "re": re}
exec(consts, g)
MWH_TO_EJ, FUELS = g["MWH_TO_EJ"], g["FUELS"]

frames, demand = [], {}
for case_dir, label in pairs:
    case_dir = os.path.abspath(case_dir); case = os.path.basename(case_dir.rstrip("/"))
    csv = os.path.join(case_dir, case, "results", "annual_flow_results",
                       "all_nonzero_annual_flows_with_categories.csv")
    loc = dict(g); loc["csv"] = csv
    exec(calc, loc)
    t = loc["t"].assign(Case=label)
    frames.append(t); demand[label] = {f: loc["dem"][f] * MWH_TO_EJ for f, _ in FUELS}
t = pd.concat(frames, ignore_index=True)
extra = iter(g["EXTRA_COLORS"]); cmap = {}
for s, c in zip(t.Source, t.Color):
    if s not in cmap:
        cmap[s] = c if isinstance(c, str) else next(extra)
t["Color"] = t.Source.map(cmap)

os.makedirs(out, exist_ok=True)
t.drop(columns="Color").assign(
    Demand_EJ=[demand[c][f] for c, f in zip(t.Case, t.Fuel)]).to_csv(
    os.path.join(out, "lf_by_fuel_compare.csv"), index=False)
for (c, f), s in t.groupby(["Case", "Fuel"], sort=False):
    print(f"{c:>14s} {f:9s} supply {s.EJ.sum():.3f} demand {demand[c][f]:.3f}  " +
          ", ".join(f"{r.Source} {r.EJ:.2f}" for _, r in s.sort_values("EJ", ascending=False).iterrows()))

# ---- plot
plt.rcParams["font.family"] = "Arial"
labels = [l for _, l in pairs]
n = len(labels); h = 0.8 / n
fig, ax = plt.subplots(figsize=(11, 2.0 + 1.6 * len(FUELS) * n / 2))
handles = {"Demand": Patch(facecolor="bisque", label="Demand")}
yt, yl = [], []
fuels = [f for f, _ in FUELS][::-1]                     # gasoline on top
dark = ("#4d4d4d", "royalblue", "chocolate", "saddlebrown", "forestgreen", "purple", "indigo")
for i, fuel in enumerate(fuels):
    for j, lab in enumerate(labels[::-1]):             # first case on top within each fuel
        y = i + (j - (n - 1) / 2) * h
        ax.barh(y, demand[lab][fuel], color="bisque", height=h * 0.9)   # demand is stored negative
        yt.append(y); yl.append(lab)
        left = 0.0
        for _, r in t[(t.Fuel == fuel) & (t.Case == lab)].sort_values("EJ", ascending=False).iterrows():
            ax.barh(y, r.EJ, left=left, color=r.Color, height=h * 0.9)
            if r.EJ >= 0.5:
                ax.text(left + r.EJ / 2, y, f"{r.EJ:.2f}", ha="center", va="center", fontsize=9,
                        color="white" if r.Color in dark else "black")
            left += r.EJ
            handles.setdefault(r.Source, Patch(facecolor=r.Color, label=r.Source))
    ax.text(-0.17, i, fuel, transform=ax.get_yaxis_transform(), ha="right", va="center",
            fontsize=14, fontweight="bold")
ax.axvline(0, color="black", ls="--", lw=1)
for i in range(len(fuels) - 1):
    ax.axhline(i + 0.5, color="#bbbbbb", lw=0.8)
ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=11)
xmax = max(abs(v) for d in demand.values() for v in d.values())
ax.set_xlim(-xmax * 1.05, xmax * 1.05)
ax.tick_params(axis="x", labelsize=13); ax.set_xlabel("EJ", fontsize=13)
ax.set_title("Liquid Fuel Supply by Fuel (EJ)", fontsize=16, fontweight="bold")
leg = ax.legend(handles=list(handles.values()), loc="upper center",
                bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=11, frameon=True)
leg.get_frame().set_boxstyle("round,pad=0.3"); leg.get_frame().set_edgecolor("#4a4a4a")
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, f"lf_by_fuel_compare.{ext}"), dpi=300, bbox_inches="tight")
print("saved", os.path.join(out, "lf_by_fuel_compare.png"))
