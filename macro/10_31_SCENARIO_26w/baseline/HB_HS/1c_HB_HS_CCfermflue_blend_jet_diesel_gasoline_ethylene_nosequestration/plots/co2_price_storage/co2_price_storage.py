"""CO2 price and CO2 storage cost for
1c_HB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene_nosequestration.

CO2 price    = CO2 cap shadow price (results/co2_cap_duals.csv), $/t CO2.
Storage cost = -(captured-CO2 balance dual) per zone, time-weighted over the full
               represented year: sum_t(dual_t * w_t) / sum_t(w_t)  (sum w = 8760 h),
               then the plain mean of the 9 zones. Whiskers = zone min-max.
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

plt.rcParams["font.family"] = "Arial"
HERE = os.path.dirname(os.path.abspath(__file__))
CASE = "1c_HB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene_nosequestration"
RES = os.path.join(HERE, "..", "..", CASE, "results")
ZONES = ["CA", "NW", "SW", "NCEN", "CEN", "TX", "SE", "MIDAT", "NE"]

price = pd.read_csv(os.path.join(RES, "co2_cap_duals.csv"))["CO2_Shadow_Price"].iloc[0]
duals = pd.read_csv(os.path.join(RES, "balance_duals.csv"))
w = pd.read_csv(os.path.join(RES, "time_weights.csv"))["weight"].values
zc = pd.Series({z: -(duals[f"co2_captured_{z}"].values * w).sum() / w.sum() for z in ZONES})

out = pd.DataFrame({"CO2 price ($/t)": [price], **{z: [v] for z, v in zc.items()},
                    "Storage cost zone mean ($/t)": [zc.mean()],
                    "Storage cost min ($/t)": [zc.min()], "Storage cost max ($/t)": [zc.max()]},
                   index=pd.Index(["HB-HS nosequestration"], name="Case"))
out.round(2).to_csv(os.path.join(HERE, "co2_price_storage.csv"))

PRICE, STORE, INK, WHISK = "#1a4f80", "#b8860b", "#222222", "#555555"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 2.6), sharey=True, gridspec_kw={"wspace": 0.08})
y = [0]
a1.barh(y, [price], color=PRICE, height=0.62)
a1.text(price * 1.015, 0, f"${price:,.0f}", va="center", ha="left", fontsize=12, color=INK)
a1.set_xlim(0, price * 1.18)
a1.set_title("CO2 Price ($/t CO2)", fontsize=15, fontweight="bold")
a1.set_xlabel("CO2 cap shadow price ($/t)", fontsize=12)

m = zc.mean()
a2.barh(y, [m], color=STORE, height=0.62)
a2.errorbar([m], y, xerr=[[m - zc.min()], [zc.max() - m]], fmt="none", ecolor=WHISK,
            elinewidth=1.4, capsize=5)
a2.text(zc.max() * 1.03, 0, f"${m:,.0f}", va="center", ha="left", fontsize=12, color=INK)
a2.set_xlim(0, zc.max() * 1.2)
a2.set_title("Avg. CO2 Storage Cost ($/t CO2)", fontsize=15, fontweight="bold")
a2.set_xlabel("Time-weighted captured-CO2 price, mean of 9 zones\n(whiskers: zone min–max)",
              fontsize=12)

a1.set_yticks(y); a1.set_yticklabels(["HB-HS"], fontsize=13)
a1.set_ylim(-0.6, 0.6)
for ax in (a1, a2):
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.tick_params(axis="x", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

fig.suptitle("Baseline 1c HB-HS +ethylene, no sequestration: CO2 price and storage cost",
             fontsize=16, fontweight="bold", y=1.14)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(HERE, f"co2_price_storage.{ext}"), dpi=300, bbox_inches="tight")
print(out.round(2).T)
