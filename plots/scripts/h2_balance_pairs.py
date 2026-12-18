"""H2 balance, 4 biomass/storage cases x ethylene carbon sequestered / emitted: 8 horizontal bars in 4 pairs.

Usage: ~/miniconda3/bin/python h2_balance_pairs.py [--results results_corrected] [--out DIR]
Cases: 12_12 baseline 4_XX_XX_CCfermflue_blend_ethylene_{sequestration,nosequestration}.
The balance table, colors, order and labels come straight from H2_Macro.py.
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
NAME = "h2_balance_sequestered_vs_emitted"

BS = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]
paths = {}   # "HB-HS|Sequestered" -> results folder relative to macro/
for bs in BS:
    for lab, suf in [("Sequestered", "sequestration"), ("Emitted", "nosequestration")]:
        p = f"12_12_SCENARIO_26w/baseline/{bs}/4_{bs}_CCfermflue_blend_ethylene_{suf}/{a.results}/results"
        f = f"{ROOT}/macro/{p}/annual_flow_results/balance_specific_flows/annual_flows_balance_H2.csv"
        assert os.path.exists(f), f"missing {f} (run Step 1)"
        paths[f"{bs.replace('_', '-')}|{lab}"] = p

# Step_1 definitions only, then H2_Macro.py up to (not including) its own figure
s1 = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
mk = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
assert mk in s1
scen = ", ".join(f'({k!r}, "{p}", "system")' for k, p in paths.items())
s1 = s1.replace(mk, f"_scenarios_baseline = [{scen}]\n_scenarios_fixed_om = []\n_scenarios_corn_price = []\n" + mk, 1)
m = types.ModuleType("Step_1_Process_Macro_Flows_and_Balance_Demand"); m.__file__ = f"{PC}/Step_1.py"
exec(compile(s1[:s1.index("all_scenario_tables = []")], "Step_1", "exec"), m.__dict__)
sys.modules[m.__name__] = m
tp = f"{PC}/Macro Plots Codes/H2_Macro.py"
src = open(tp).read()
T = {"__file__": tp, "__name__": "h2_template"}
exec(compile(src[:src.index("# Plot MACRO-only H2 balance")], tp, "exec"), T)

names = list(paths)
df = T["macro_combined_data"].loc[names]
net = df.sum(axis=1)
assert (net.abs() < 0.01).all(), f"balance does not close:\n{net}"
cols = [c for c in T["desired_order"] if df[c].abs().sum() > 1e-6]
df = df[cols]
out = df.copy()
out.insert(0, "ethylene_carbon", [n.split("|")[1] for n in names]); out.insert(0, "case", [n.split("|")[0] for n in names])
out.to_csv(f"{OUT}/{NAME}_values.csv", index=False, float_format="%.6f")

H, STEP, GAP = 0.72, 0.86, 0.62   # same spacing as ethylene_balance_pairs.py
y = [g * (2 * STEP + GAP) + k * STEP for g in range(len(BS)) for k in range(2)]
fig, ax = plt.subplots(figsize=(6.2, 5.0))
for sign in (-1, 1):
    left = [0.0] * len(df)
    for c in cols:
        v = df[c].where(df[c] * sign > 0, 0.0).tolist()
        ax.barh(y, v, left=left, height=H, color=T["category_colors"][c])
        left = [l + x for l, x in zip(left, v)]
ax.axvline(0, color="black", lw=1, ls="--")
ax.set_yticks(y, [n.split("|")[1] for n in names], fontsize=12)
for g, bs in enumerate(BS):
    ax.text(-0.235, (y[2 * g] + y[2 * g + 1]) / 2, bs.replace("_", "-"), transform=ax.get_yaxis_transform(),
            ha="right", va="center", fontsize=14, fontweight="bold")
ax.set_ylim(y[-1] + 0.65, y[0] - 0.65)
half = 1.08 * df.clip(lower=0).sum(axis=1).max()
ax.set_xlim(-half, half)
ax.xaxis.set_major_locator(mticker.MultipleLocator(5))
ax.tick_params(axis="x", labelsize=14)
ax.set_title("H2 Balance (EJ)", fontsize=16, fontweight="bold")
keep = T["significant_legend_cols"](df, cols)
leg = ax.legend([plt.Rectangle((0, 0), 1, 1, facecolor=T["category_colors"][c]) for c in keep],
                [T["category_names"][c] for c in keep],
                loc="upper center", bbox_to_anchor=(0.38, -0.11), ncol=2, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/{NAME}.{ext}", dpi=300, bbox_inches="tight")
print(out.round(3).to_string()); print("max |net|", net.abs().max())
