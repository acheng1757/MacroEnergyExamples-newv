"""Table figure: ethanol to ethylene vs ethanol to diesel (EJ of ethanol), 8 scenarios x 4 biomass/storage cases.

Usage: ~/miniconda3/bin/python ethanol_use_table.py [--results results_corrected] [--out DIR]
Rows: corn / no corn x 1x / 1.5x ethylene demand x ethylene carbon sequestered / emitted (12_12 cases,
baseline case 4 and no_corn case 1). Values come from compute_ethanol_balance in ETHANOL_Macro.py.
Cell color = larger use, in the ethanol balance colors; gray = under 0.05 EJ to both (gasoline blending only).
"""
import argparse, os, sys, types
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--results", default="results_corrected")
ap.add_argument("--out", default=None)
a = ap.parse_args()
OUT = a.out or f"{ROOT}/plots/12_12_SCENARIO_26w/{a.results}/figures"
os.makedirs(OUT, exist_ok=True)
NAME = "ethanol_to_ethylene_vs_diesel_table"

BS = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]
CORN = [("Corn", "baseline/{b}/4_{b}_CCfermflue_blend_ethylene_{s}"),
        ("No corn", "no_corn/{b}/1_{b}_CCfermflue_ethylene_nocorn_{s}")]
DEM = [("1x", ""), ("1.5x", "_1.5xethylene")]
SEQ = [("Sequestered", "sequestration"), ("Emitted", "nosequestration")]
paths = {}
for corn, pat in CORN:
    for dem, x in DEM:
        for seq, s in SEQ:
            for b in BS:
                p = f"12_12_SCENARIO_26w/{pat.format(b=b, s=s)}{x}/{a.results}/results"
                f = f"{ROOT}/macro/{p}/annual_flow_results/balance_specific_flows/annual_flows_balance_Ethanol.csv"
                assert os.path.exists(f), f"missing {f} (run Step 1)"
                paths["|".join([corn, dem, seq, b.replace("_", "-")])] = p

# Step_1 and ETHANOL_Macro.py: definitions only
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
df = T["compute_ethanol_balance"](list(paths), paths)
net = df.drop(columns="DryMill Retirement").sum(axis=1)
assert (net.abs() < 0.01).all(), f"balance does not close:\n{net}"
other = df[["Ethanol to Gasoline", "Ethanol to JetFuel", "Ethanol to Gasoline Diesel", "Non-Served Demand"]].abs()
assert (other.max() < 0.005).all(), f"another ethanol use matters:\n{other.max()}"

v = pd.DataFrame({"to_ethylene_EJ": -df["Ethylene"], "to_diesel_EJ": -df["Ethanol to Diesel"],
                  "gasoline_blending_EJ": -df["Gasoline Blending"]})
out = v.copy()
out.insert(0, "case", [k.split("|")[3] for k in v.index])
out.insert(0, "ethylene_carbon", [k.split("|")[2] for k in v.index])
out.insert(0, "ethylene_demand", [k.split("|")[1] for k in v.index])
out.insert(0, "corn", [k.split("|")[0] for k in v.index])
out.to_csv(f"{OUT}/{NAME}_values.csv", index=False, float_format="%.4f")
print(out.round(3).to_string(index=False))

plt.rcParams["font.family"] = "Arial"
C_ETY, C_DSL = T["category_colors"]["Ethylene"], T["category_colors"]["Ethanol to Diesel"]
NONE = "#f2f2f2"
W, HROW, GAP = 1.45, 0.42, 0.22   # cell width, row height, gap between corn and no corn
fig, ax = plt.subplots(figsize=(9.7, 5.0))
y, top = 0.0, {}
for ci, (corn, _) in enumerate(CORN):
    y0 = y
    for dem, _ in DEM:
        yd = y
        for seq, _ in SEQ:
            for j, b in enumerate(BS):
                e, d = v.loc["|".join([corn, dem, seq, b.replace("_", "-")]), ["to_ethylene_EJ", "to_diesel_EJ"]]
                blend = max(e, d) < 0.05
                fc = NONE if blend else (C_ETY if e > d else C_DSL)
                ax.add_patch(plt.Rectangle((j * W, y), W, HROW, facecolor=fc, edgecolor="white", linewidth=1.5))
                ax.text((j + 0.5) * W, y + HROW / 2, "Blending only" if blend else f"{e:.1f} / {d:.1f}",
                        ha="center", va="center", fontsize=11 if blend else 13, color="#4a4a4a" if blend else "white")
            ax.text(-0.12, y + HROW / 2, seq, ha="right", va="center", fontsize=12)
            y += HROW
        ax.text(-1.62, (yd + y) / 2, f"{dem} ethylene\ndemand", ha="right", va="center", fontsize=12)
        if dem == "1x":
            ax.plot([-2.95, 0], [y, y], color="black", lw=0.8, ls="--")
    ax.text(-3.1, (y0 + y) / 2, corn, ha="right", va="center", fontsize=14, fontweight="bold")
    ax.add_patch(plt.Rectangle((0, y0), 4 * W, y - y0, fill=False, edgecolor="black", linewidth=1.0, zorder=3))
    y += GAP
for j, b in enumerate(BS):
    ax.text((j + 0.5) * W, -0.1, b.replace("_", "-"), ha="center", va="bottom", fontsize=14, fontweight="bold")
ax.set_xlim(-4.1, 4 * W + 0.05); ax.set_ylim(y - GAP + 0.05, -0.4); ax.axis("off")
ax.text(2 * W, -0.52, "Ethanol to Ethylene / Ethanol to Diesel (EJ)", ha="center", va="bottom", fontsize=16, fontweight="bold")
leg = ax.legend([plt.Rectangle((0, 0), 1, 1, facecolor=c) for c in (C_ETY, C_DSL, NONE)],
                ["More to ethylene", "More to diesel", "Gasoline blending only"],
                loc="upper center", bbox_to_anchor=(2 * W, y - GAP + 0.12), bbox_transform=ax.transData,
                ncol=3, fontsize=11, frameon=True)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/{NAME}.{ext}", dpi=300, bbox_inches="tight")
