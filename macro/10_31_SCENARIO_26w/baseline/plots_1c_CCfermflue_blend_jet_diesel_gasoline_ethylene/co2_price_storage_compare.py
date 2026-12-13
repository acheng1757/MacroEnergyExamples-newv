"""CO2 price vs CO2 storage cost across the biomass x storage matrix
(1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene).

CO2 price      = CO2 cap shadow price (results/co2_cap_duals.csv), $/t CO2.
Storage cost   = -(captured-CO2 node balance dual) per zone, time-weighted:
                 sum_t(dual_t * w_t) / sum_t(w_t)   (w from results/time_weights.csv),
                 then the plain mean of the 9 zones. Whiskers = zone min-max.
Writes co2_price_storage_compare.(png|pdf|csv) next to this script.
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
BASE = os.path.dirname(HERE)  # .../baseline
ZONES = ["CA", "NW", "SW", "NCEN", "CEN", "TX", "SE", "MIDAT", "NE"]
CASES = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]

rows = []
for bs in CASES:
    case = f"1c_{bs}_CCfermflue_blend_jet_diesel_gasoline_ethylene"
    res = find_results_dir(os.path.join(BASE, bs, case))
    price = pd.read_csv(os.path.join(res, "co2_cap_duals.csv"))["CO2_Shadow_Price"].iloc[0]
    duals = pd.read_csv(os.path.join(res, "balance_duals.csv"))
    w = pd.read_csv(os.path.join(res, "time_weights.csv"))["weight"].values
    zone_cost = {z: -(duals[f"co2_captured_{z}"].values * w).sum() / w.sum() for z in ZONES}
    zc = pd.Series(zone_cost)
    rows.append({"Case": bs.replace("_", "-"), "CO2 price ($/t)": price, **zc.to_dict(),
                 "Storage cost zone mean ($/t)": zc.mean(),
                 "Storage cost min ($/t)": zc.min(), "Storage cost max ($/t)": zc.max()})

df = pd.DataFrame(rows).set_index("Case")
df.round(2).to_csv(os.path.join(HERE, "co2_price_storage_compare.csv"))

# ---------------------------------------------------------------- plot
PRICE, STORE, INK, WHISK = "#1a4f80", "#b8860b", "#222222", "#555555"
labels = list(df.index)[::-1]          # HB-HS at top
d = df.loc[labels]
y = list(range(len(labels)))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True,
                             gridspec_kw={"wspace": 0.08})

a1.barh(y, d["CO2 price ($/t)"], color=PRICE, height=0.62)
for i, v in enumerate(d["CO2 price ($/t)"]):
    a1.text(v + 6, i, f"${v:,.0f}", va="center", ha="left", fontsize=12, color=INK)
a1.set_xlim(0, d["CO2 price ($/t)"].max() * 1.18)
a1.set_title("CO2 Price ($/t CO2)", fontsize=15, fontweight="bold")
a1.set_xlabel("CO2 cap shadow price ($/t)", fontsize=12)

m = d["Storage cost zone mean ($/t)"]
err = [m - d["Storage cost min ($/t)"], d["Storage cost max ($/t)"] - m]
a2.barh(y, m, color=STORE, height=0.62)
a2.errorbar(m, y, xerr=err, fmt="none", ecolor=WHISK, elinewidth=1.4, capsize=5)
for i, (v, hi) in enumerate(zip(m, d["Storage cost max ($/t)"])):
    a2.text(hi + 4, i, f"${v:,.0f}", va="center", ha="left", fontsize=12, color=INK)
a2.set_xlim(0, d["Storage cost max ($/t)"].max() * 1.2)
a2.set_title("Avg. CO2 Storage Cost ($/t CO2)", fontsize=15, fontweight="bold")
a2.set_xlabel("Time-weighted captured-CO2 price, mean of 9 zones\n(whiskers: zone min–max)",
              fontsize=12)

a1.set_yticks(y); a1.set_yticklabels(labels, fontsize=13)
for ax in (a1, a2):
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.tick_params(axis="x", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

fig.suptitle("Baseline 1c +ethylene: CO2 price and storage cost by biomass / storage case",
             fontsize=16, fontweight="bold", y=1.04)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, f"co2_price_storage_compare.{ext}"), dpi=300, bbox_inches="tight")
print(df[["CO2 price ($/t)", "Storage cost zone mean ($/t)", "Storage cost min ($/t)",
          "Storage cost max ($/t)"]].round(2))
