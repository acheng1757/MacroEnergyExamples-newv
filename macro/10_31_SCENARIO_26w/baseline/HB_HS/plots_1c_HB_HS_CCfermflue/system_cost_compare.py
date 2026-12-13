"""System-wide cost comparison for the HB-HS technology-option cases.

Reads <case>/results_001/results (or <case>/<case>/results)/costs.csv (DiscountedFixedCost, DiscountedVariableCost,
DiscountedTotalCost) and costs_by_type.csv. Writes system_cost_compare.(png|pdf|csv)
and system_cost_by_type.csv next to this script.
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def find_results_dir(case_dir):
    """MACRO results folder of a case: <case>/results_001/results (della
    download layout, 12_12_SCENARIO_26w on) or <case>/<case>/results (10_31)."""
    case_dir = os.path.normpath(case_dir)
    for cand in (os.path.join(case_dir, "results_001", "results"),
                 os.path.join(case_dir, os.path.basename(case_dir), "results")):
        if os.path.isdir(cand):
            return cand
    raise FileNotFoundError(f"no results_001/results or <case>/results in {case_dir}")

plt.rcParams["font.family"] = "Arial"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # .../baseline/HB_HS

CASES = [
    ("1c_HB_HS_CCfermflue_blend", "Blend"),
    ("1c_HB_HS_CCfermflue_blend_jet", "+ Jet"),
    ("1c_HB_HS_CCfermflue_blend_jet_diesel_gasoline", "+ Diesel + Gasoline"),
    ("1c_HB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene", "+ Ethylene"),
]
B = 1e9

rows, by_type = [], {}
for case, label in CASES:
    res = find_results_dir(os.path.join(ROOT, case))
    c = pd.read_csv(os.path.join(res, "costs.csv")).iloc[0]
    rows.append({"Case": label, "Scenario": case,
                 "Fixed ($B)": c["DiscountedFixedCost"] / B,
                 "Variable ($B)": c["DiscountedVariableCost"] / B,
                 "Total ($B)": c["DiscountedTotalCost"] / B})
    t = pd.read_csv(os.path.join(res, "costs_by_type.csv")).set_index("type")["Total"] / B
    by_type[label] = t.drop("Total", errors="ignore")

df = pd.DataFrame(rows).set_index("Case")
base = df["Total ($B)"].iloc[0]
df["Change vs Blend ($B)"] = df["Total ($B)"] - base
df["Change vs Blend (%)"] = 100 * df["Change vs Blend ($B)"] / base
df.round(3).to_csv(os.path.join(HERE, "system_cost_compare.csv"))

bt = pd.DataFrame(by_type).fillna(0.0)
for lab in bt.columns[1:]:
    bt[f"{lab} - Blend"] = bt[lab] - bt["Blend"]
bt.sort_values(bt.columns[-1]).round(3).to_csv(os.path.join(HERE, "system_cost_by_type.csv"))

# ---------------------------------------------------------------- plot
FIXED, VAR, DELTA, INK, MUTED = "#1a4f80", "#8fb8de", "#5a6b7d", "#222222", "#666666"
labels = list(df.index)[::-1]          # Blend at top
d = df.loc[labels]
y = range(len(labels))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.6),
                             gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.08})

# (a) total cost, fixed + variable
a1.barh(y, d["Fixed ($B)"], color=FIXED, height=0.62, label="Fixed (investment + FOM)",
        edgecolor="white", linewidth=2)
a1.barh(y, d["Variable ($B)"], left=d["Fixed ($B)"], color=VAR, height=0.62,
        label="Variable (fuel + VOM)", edgecolor="white", linewidth=2)
for i, v in enumerate(d["Total ($B)"]):
    a1.text(v + 6, i, f"${v:,.1f}B", va="center", ha="left", fontsize=12, color=INK)
a1.set_yticks(list(y)); a1.set_yticklabels(labels, fontsize=13)
a1.set_xlim(0, d["Total ($B)"].max() * 1.17)
a1.xaxis.set_major_locator(MaxNLocator(nbins=6))
a1.set_xlabel("Discounted system cost ($B)", fontsize=12)
a1.set_title("Total System Cost ($B)", fontsize=15, fontweight="bold")
leg = a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=11,
                frameon=True)
leg.get_frame().set_boxstyle("round,pad=0.3"); leg.get_frame().set_edgecolor("#4a4a4a")

# (b) change vs Blend
dv = d["Change vs Blend ($B)"]
a2.barh(y, dv, color=DELTA, height=0.62, edgecolor="white", linewidth=2)
a2.axvline(0, color="black", linestyle="--", linewidth=1)
lo = min(dv.min(), 0)
for i, (v, p) in enumerate(zip(dv, d["Change vs Blend (%)"])):
    txt = "reference" if labels[i] == "Blend" else f"{v:+.2f}B ({p:+.2f}%)"
    a2.text(v - 0.12 if v < 0 else 0.12, i, txt, va="center",
            ha="right" if v < 0 else "left", fontsize=12,
            color=MUTED if labels[i] == "Blend" else INK)
a2.set_xlim(lo * 1.9 - 0.5, 1.5)
a2.set_yticks(list(y)); a2.set_yticklabels([])
a2.xaxis.set_major_locator(MaxNLocator(nbins=5))
a2.set_xlabel("Change vs Blend ($B)", fontsize=12)
a2.set_title("Change vs Blend ($B)", fontsize=15, fontweight="bold")

for ax in (a1, a2):
    ax.tick_params(axis="x", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

fig.suptitle("Baseline HB-HS: system cost by technology option", fontsize=17,
             fontweight="bold", y=1.03)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, f"system_cost_compare.{ext}"), dpi=300, bbox_inches="tight")
print(df.round(2))
