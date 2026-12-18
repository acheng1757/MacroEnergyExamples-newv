"""Ethanol balance, 4 biomass/storage cases x with / without corn: 8 horizontal bars in 4 pairs.

Usage: ~/miniconda3/bin/python ethanol_balance_corn_pairs.py [--results results_corrected] [--out DIR]
Cases (12_12, ethylene sequestration, all end uses):
  Corn     baseline/<BS>/4_<BS>_CCfermflue_blend_ethylene_sequestration
  No corn  no_corn/<BS>/1_<BS>_CCfermflue_ethylene_nocorn_sequestration
The balance table (incl. DryMill Retirement), colors, hatches and labels come straight from ETHANOL_Macro.py.
No-corn cases have no existing dry mills, so the existing-capacity line is drawn on the corn bars only.
"""
import argparse, os, sys, types
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.ticker as mticker

PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--results", default="results_corrected")
ap.add_argument("--out", default=None)
a = ap.parse_args()
OUT = a.out or f"{ROOT}/plots/12_12_SCENARIO_26w/{a.results}/figures"
os.makedirs(OUT, exist_ok=True)

BS = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]
R = "12_12_SCENARIO_26w"
paths = {}   # "HB-HS|Corn" -> results folder relative to macro/
for bs in BS:
    paths[f"{bs.replace('_', '-')}|Corn"] = f"{R}/baseline/{bs}/4_{bs}_CCfermflue_blend_ethylene_sequestration/{a.results}/results"
    paths[f"{bs.replace('_', '-')}|No corn"] = f"{R}/no_corn/{bs}/1_{bs}_CCfermflue_ethylene_nocorn_sequestration/{a.results}/results"
for p in paths.values():
    f = f"{ROOT}/macro/{p}/annual_flow_results/balance_specific_flows/annual_flows_balance_Ethanol.csv"
    assert os.path.exists(f), f"missing {f} (run Step 1)"

# Step_1 and ETHANOL_Macro.py: definitions only, no processing and no template figure
s1 = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
mk = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
assert mk in s1
scen = ", ".join(f'({k!r}, "{p}", "system")' for k, p in paths.items())
s1 = s1.replace(mk, f"_scenarios_baseline = [{scen}]\n_scenarios_fixed_om = []\n_scenarios_corn_price = []\n" + mk, 1)
m = types.ModuleType("Step_1_Process_Macro_Flows_and_Balance_Demand"); m.__file__ = f"{PC}/Step_1.py"
exec(compile(s1[:s1.index("all_scenario_tables = []")], "Step_1", "exec"), m.__dict__)
sys.modules[m.__name__] = m
tp = f"{PC}/Macro Plots Codes/ETHANOL_Macro.py"
src = open(tp).read()
T = {"__file__": tp, "__name__": "ethanol_template"}
exec(compile(src[:src.index('if not baseline_scenarios["names"]:')], tp, "exec"), T)

names = list(paths)
df = T["compute_ethanol_balance"](names, paths)
net = df.drop(columns="DryMill Retirement").sum(axis=1)
assert (net.abs() < 0.01).all(), f"balance does not close:\n{net}"
cols = [c for c in T["desired_order"] if df[c].abs().sum() > 1e-6]
df = df[cols]
out = df.copy()
out.insert(0, "corn", [n.split("|")[1] for n in names]); out.insert(0, "case", [n.split("|")[0] for n in names])
out.to_csv(f"{OUT}/ethanol_balance_corn_vs_nocorn_values.csv", index=False, float_format="%.6f")
color, hatches, edge = T["category_colors"], T["category_hatch"], T["HATCH_EDGE_COLOR"]


def style(c):
    h = hatches.get(c, "")
    s = dict(facecolor=color[c], hatch=h, edgecolor=edge.get(c, "white") if h else "none")
    return {**s, "linewidth": 0} if c in edge else s


H, STEP, GAP = 0.72, 0.86, 0.62   # same spacing as ethylene_balance_pairs.py
y = [g * (2 * STEP + GAP) + k * STEP for g in range(len(BS)) for k in range(2)]
fig, ax = plt.subplots(figsize=(6.2, 5.0))
for sign in (-1, 1):
    left = [0.0] * len(df)
    for c in cols:
        v = df[c].where(df[c] * sign > 0, 0.0).tolist()
        if max(map(abs, v)) > 1e-6:
            ax.barh(y, v, left=left, height=H, **style(c))
            left = [l + x for l, x in zip(left, v)]
ax.axvline(0, color="black", lw=1, ls="--")
for i, n in enumerate(names):
    cap = T["existing_drymill_capacity_ej"](T["strip_results_suffix"](paths[n]))
    assert (cap is not None) == n.endswith("|Corn"), f"{n}: unexpected existing_drymill.json"
    if cap is not None:
        x = T["DRYMILL_AVAILABILITY"] * cap
        cap_line, = ax.plot([x, x], [y[i] - 0.5, y[i] + 0.43], color="red", lw=1.5, ls="--")
ax.set_yticks(y, [n.split("|")[1] for n in names], fontsize=12)
for g, bs in enumerate(BS):
    ax.text(-0.17, (y[2 * g] + y[2 * g + 1]) / 2, bs.replace("_", "-"), transform=ax.get_yaxis_transform(),
            ha="right", va="center", fontsize=14, fontweight="bold")
ax.set_ylim(y[-1] + 0.65, y[0] - 0.65)
half = 1.08 * max(df.clip(lower=0).sum(axis=1).max(), -df.clip(upper=0).sum(axis=1).min())
ax.set_xlim(-half, half)
ax.xaxis.set_major_locator(mticker.MultipleLocator(1))
ax.tick_params(axis="x", labelsize=14)
ax.set_title("Ethanol Balance (EJ)", fontsize=16, fontweight="bold")

keep = T["significant_legend_cols"](df, cols)
leg = ax.legend([plt.Rectangle((0, 0), 1, 1, **style(c)) for c in keep] + [cap_line],
                [T["label_map"][c] for c in keep] + ["Existing Capacity 2025"],
                loc="upper center", bbox_to_anchor=(0.42, -0.11), ncol=2, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/ethanol_balance_corn_vs_nocorn.{ext}", dpi=300, bbox_inches="tight")
print(df[keep].round(3).to_string()); print("net", net.round(5).tolist(), "line", round(x, 3))
