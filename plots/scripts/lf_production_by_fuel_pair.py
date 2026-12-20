"""Liquid fuel production by fuel (gasoline / diesel / jet), two HB-HS technology cases side by side.

Usage: MACRO_RESULTS=results_corrected ~/miniconda3/bin/python lf_production_by_fuel_pair.py [--out DIR]
Left: 1_..._blend ("Blend only"). Right: 3_..._blend_jet_diesel_gasoline ("+ All liquid fuels"), before ethylene is added.
Values, colors and labels come from lf_by_fuel_grid.py (LF_Macro.py categories); production only, no demand bars.
"""
import argparse, os, sys
os.environ.setdefault("MACRO_RESULTS", "results_corrected")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lf_by_fuel_grid as G   # sets the Agg backend
import matplotlib.pyplot as plt, matplotlib.ticker as mticker
import pandas as pd

RES = os.environ["MACRO_RESULTS"]
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=f"/Users/abbie/MacroEnergyExamples.jl/plots/12_12_SCENARIO_26w/{RES}/figures")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
NAME = "lf_production_by_fuel_blend_vs_all_lf"
B = "12_12_SCENARIO_26w/baseline/HB_HS"
CASES = [("Blend only", f"{B}/1_HB_HS_CCfermflue_blend"),
         ("+ All liquid fuels", f"{B}/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline")]
DEMAND = ["Demand", "Gasoline Blending"]
color = G.ST["category_colors"]
label = {c: G.ST["label_map"].get(c, c) for c in G.ST["desired_order"]}

data, rows = [], []
for lab, rel in CASES:
    res = G.find_results_dir(os.path.join(G.MB, rel))
    assert f"/{RES}/" in res + "/", res
    t, blended = G.fuel_table(res)
    assert (t.sum(axis=1).abs() < 0.01).all(), f"{lab}: balance does not close\n{t.sum(axis=1)}"
    s = t.drop(columns=DEMAND).rename(index={k: n for n, k in G.FUELS})
    data.append((lab, s, blended))
    rows += [dict(case=lab, fuel=f, category=c, label=label[c], EJ=s.at[f, c]) for f in s.index for c in s if s.at[f, c] > 1e-9]
    rows.append(dict(case=lab, fuel="Gasoline", category="Ethanol blended (note)", label="Ethanol blended", EJ=blended))
pd.DataFrame(rows).to_csv(f"{a.out}/{NAME}_values.csv", index=False, float_format="%.6f")

cols = [c for c in data[0][1].columns if any(s[c].max() > G.EPS for _, s, _ in data)]
xmax = 1.04 * max(s.sum(axis=1).max() for _, s, _ in data)
plt.rcParams["font.family"] = "Arial"
fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.2), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, (lab, s, blended) in zip(axes, data):
    left = [0.0] * len(s)
    for c in cols:
        ax.barh(range(len(s)), s[c], left=left, height=0.72, color=color[c])
        left = [l + x for l, x in zip(left, s[c])]
    ax.set_xlim(0, xmax)
    ax.xaxis.set_major_locator(mticker.MultipleLocator(1))
    ax.tick_params(labelsize=14)
    ax.set_title(lab, fontsize=16, fontweight="bold")
axes[0].set_yticks(range(len(s)), s.index)
axes[0].invert_yaxis()
mid = (axes[0].get_position().x0 + axes[1].get_position().x1) / 2
fig.suptitle("Liquid Fuel Production (EJ)", x=mid, y=1.07, fontsize=18, fontweight="bold")
leg = fig.legend([plt.Rectangle((0, 0), 1, 1, facecolor=color[c]) for c in cols], [label[c] for c in cols],
                 loc="upper center", bbox_to_anchor=(mid, 0.0), ncol=3, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{a.out}/{NAME}.{ext}", dpi=300, bbox_inches="tight")
for lab, s, b in data:
    print(lab, round(b, 3)); print(s[cols].round(3).to_string())
