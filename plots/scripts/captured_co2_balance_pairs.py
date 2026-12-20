"""Captured CO2 balance (storage and use vs. capture), ethylene carbon sequestered / emitted, two panels:
with ethanol-to-diesel (left) and without (right). Same 16 cases and layout as
ethylene_balance_pairs.py --compare sequestration_both.

Usage: ~/miniconda3/bin/python captured_co2_balance_pairs.py [--results results_corrected] [--out DIR]
The balance table, colors, hatches, order and labels come straight from CO2_Capture_Macro.py, including the stored
ethylene product carbon (shown on both sides; zero in the emitted cases because it is released at end use).
"""
import argparse, os, sys, types
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.ticker as mticker
import pandas as pd

os.environ["CO2_ETHYLENE_NOT_STORED"] = "0"   # let each run's own end-use emission decide
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--results", default="results_corrected")
ap.add_argument("--out", default=None)
a = ap.parse_args()
OUT = a.out or f"{ROOT}/plots/12_12_SCENARIO_26w/{a.results}/figures"
os.makedirs(OUT, exist_ok=True)
NAME = "captured_co2_balance_sequestered_vs_emitted_diesel_and_nodiesel"

BS = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]
PANELS = [("Diesel", ""), ("No diesel", "_noethanoldiesel")]
SEQ = [("Sequestered", "sequestration"), ("Emitted", "nosequestration")]
paths = {}   # "Diesel|HB-HS|Sequestered" -> results folder relative to macro/
for pan, nd in PANELS:
    for bs in BS:
        for lab, s in SEQ:
            p = f"12_12_SCENARIO_26w/baseline/{bs}/4_{bs}_CCfermflue_blend_ethylene_{s}{nd}/{a.results}/results"
            f = f"{ROOT}/macro/{p}/annual_flow_results/balance_specific_flows/annual_flows_balance_Captured_CO2.csv"
            assert os.path.exists(f), f"missing {f} (run Step 1)"
            paths[f"{pan}|{bs.replace('_', '-')}|{lab}"] = p

# Step_1 definitions only, then CO2_Capture_Macro.py up to (not including) its own figure
s1 = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
mk = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
assert mk in s1
scen = ", ".join(f'({k!r}, "{p}", "system")' for k, p in paths.items())
s1 = s1.replace(mk, f"_scenarios_baseline = [{scen}]\n_scenarios_fixed_om = []\n_scenarios_corn_price = []\n" + mk, 1)
m = types.ModuleType("Step_1_Process_Macro_Flows_and_Balance_Demand"); m.__file__ = f"{PC}/Step_1.py"
exec(compile(s1[:s1.index("all_scenario_tables = []")], "Step_1", "exec"), m.__dict__)
sys.modules[m.__name__] = m
tp = f"{PC}/Macro Plots Codes/CO2_Capture_Macro.py"
src = open(tp).read()
T = {"__file__": tp, "__name__": "co2_template"}
exec(compile(src[:src.index("# Plot MACRO-only captured CO2 balance")], tp, "exec"), T)

names = list(paths)
df = T["macro_combined_data"].loc[names]
net = df.sum(axis=1)
assert (net.abs() < 0.01).all(), f"balance does not close:\n{net}"
order, color, hatches, twin = T["desired_order"], T["category_colors"], T["category_hatch"], T["ETHYLENE_SOURCE_TWIN"]
out = df.copy()
for i, c in enumerate(["panel", "case", "ethylene_carbon"]):
    out.insert(i, c, [n.split("|")[i] for n in names])
out.to_csv(f"{OUT}/{NAME}_values.csv", index=False, float_format="%.4f")


def style(c):
    h = hatches.get(c, "")
    return dict(facecolor=color[c], hatch=h, edgecolor="white" if h else "none", linewidth=0)


H, STEP, GAP = 0.72, 0.86, 0.62   # same spacing as ethylene_balance_pairs.py
y = [g * (2 * STEP + GAP) + k * STEP for g in range(len(BS)) for k in range(2)]
half = 1.06 * df.clip(lower=0).sum(axis=1).max()
fig, axes = plt.subplots(1, 2, figsize=(7.8, 5.0), gridspec_kw={"wspace": 0.08})
for k, (ax, (pan, _)) in enumerate(zip(axes, PANELS)):
    t = df.loc[[n for n in names if n.startswith(pan + "|")]]
    for sign in (-1, 1):
        left = [0.0] * len(t)
        for c in order:
            v = t[c].where(t[c] * sign > 0, 0.0).tolist()
            if max(map(abs, v)) > 1e-3:
                ax.barh(y, v, left=left, height=H, **style(c))
                left = [l + x for l, x in zip(left, v)]
    ax.axvline(0, color="black", lw=1, ls="--")
    ax.set_yticks(y, [n.split("|")[2] for n in t.index] if k == 0 else [], fontsize=12)
    if k == 0:
        for g, bs in enumerate(BS):
            ax.text(-0.39, (y[2 * g] + y[2 * g + 1]) / 2, bs.replace("_", "-"), transform=ax.get_yaxis_transform(),
                    ha="right", va="center", fontsize=14, fontweight="bold")
    ax.set_ylim(y[-1] + 0.65, y[0] - 0.65)
    ax.set_xlim(-half, half)
    ax.xaxis.set_major_locator(mticker.MultipleLocator(1000))
    ax.xaxis.set_minor_locator(mticker.MultipleLocator(500))
    ax.tick_params(axis="x", labelsize=14)
    ax.set_title(pan, fontsize=16, fontweight="bold")

# Legend rule as in the template: >= 1% of a bar, plus the ethylene entries whenever nonzero
sig = set(T["significant_legend_cols"](df, order))
sig |= {c for c in ("Ethylene CCS", "Synthetic Ethylene", "Ethylene Carbon Biogenic", "Ethylene Carbon Fossil")
        if df[c].abs().sum() > 1e-6}
keep = [c for c in order if c in sig and c not in twin]
mid = (axes[0].get_position().x0 + axes[1].get_position().x1) / 2
fig.suptitle("Captured CO2 Balance (Mt)", x=mid, y=1.0, fontsize=18, fontweight="bold")
leg = fig.legend([plt.Rectangle((0, 0), 1, 1, **style(c)) for c in keep], [T["category_names"][c] for c in keep],
                 loc="upper center", bbox_to_anchor=(mid - 0.06, 0.03), ncol=2, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/{NAME}.{ext}", dpi=300, bbox_inches="tight")
print(df.round(0).astype(int).T.to_string()); print("max |net|", net.abs().max())
