"""Ethylene balance, 4 biomass/storage cases x 2 options: 8 horizontal bars in 4 pairs.

Usage: ~/miniconda3/bin/python ethylene_balance_pairs.py [--compare diesel|sequestration|sequestration_nodiesel|sequestration_both] [--results results_corrected] [--out DIR]
Cases: 12_12 baseline 4_XX_XX_CCfermflue_blend_ethylene_<suffix>:
  diesel         sequestration vs sequestration_noethanoldiesel
  sequestration  sequestration (ethylene carbon stored) vs nosequestration (ethylene carbon emitted)
  sequestration_nodiesel  the same, both without ethanol-to-diesel (..._noethanoldiesel)
  sequestration_both      the two above side by side: diesel left, no diesel right (16 bars);
                          production only, no demand bars
Colors, hatches, stacking order, units and the 1% legend rule are copied from ETHYLENE_Macro.py
(Macro Plots Codes), so it runs without that folder. Needs Step 1 outputs (annual_flow_results).
"""
import argparse, json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.ticker as mticker
import pandas as pd

plt.rcParams["font.family"] = "Arial"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--compare", choices=["diesel", "sequestration", "sequestration_nodiesel", "sequestration_both"], default="diesel")
ap.add_argument("--results", default="results_corrected")
ap.add_argument("--out", default=None)
a = ap.parse_args()
OUT = a.out or f"{ROOT}/plots/12_12_SCENARIO_26w/{a.results}/figures"
os.makedirs(OUT, exist_ok=True)

EJ_PER_T = 50.3e-9  # 50.3 GJ/t ethylene
DEMAND = "Ethylene Demand"
# category: (color, hatch), in stacking order
STYLE = {
    DEMAND: ("bisque", ""), "Non-Served Demand": ("red", ""),
    "Existing TSC:H2": ("#f5c518", ".."), "Ret-TSC:H2": ("#f5c518", "//"), "Ret-TSC": ("#e8630a", "//"),
    "Ret-TSC+CC90": ("#7a2e0e", "//"), "Ret-TSC+CC90:H2": ("#a07c00", "//"), "Ret-TSC+H2in": ("#3a8fd1", "//"),
    "Ret-TSC+CC90+H2in": ("midnightblue", "//"), "Ret-ESC": ("#808080", "//"), "Ret-TSC+H2in:CH4": ("#1a4f80", "//"),
    "TSC:H2": ("#f5c518", ""), "TSC": ("#e8630a", ""), "TSC+CC90": ("#7a2e0e", ""), "TSC+CC90:H2": ("#a07c00", ""),
    "TSC+H2in": ("#3a8fd1", ""), "TSC+CC90+H2in": ("midnightblue", ""), "TSC+H2in:CH4": ("#1a4f80", ""),
    "ESC": ("#808080", ""),
    "Dehydration NGfuel": ("#57c46a", ""), "Dehydration H2fuel": ("#1a6e30", ""),
    "MS+MTO": ("#9b59b6", ""), "MS+MTO+CC90": ("#4a1a6e", ""),
}
BS = ["HB_HS", "HB_LS", "LB_HS", "LB_LS"]
SEQ = [("Sequestered", "sequestration"), ("Emitted", "nosequestration")]
SEQ_ND = [(lab, suf + "_noethanoldiesel") for lab, suf in SEQ]
# compare: (output name, csv column, label x position, [(panel title, [(bar label, case suffix), ...]), ...])
NAME, COLUMN, LABEL_X, PANELS = {
    "diesel": ("ethylene_balance_diesel_vs_nodiesel", "ethanol_to_diesel", -0.19,
               [("", [("Diesel", "sequestration"), ("No diesel", "sequestration_noethanoldiesel")])]),
    "sequestration": ("ethylene_balance_sequestered_vs_emitted", "ethylene_carbon", -0.235, [("", SEQ)]),
    "sequestration_nodiesel": ("ethylene_balance_sequestered_vs_emitted_nodiesel", "ethylene_carbon", -0.235,
                               [("", SEQ_ND)]),
    "sequestration_both": ("ethylene_balance_sequestered_vs_emitted_diesel_and_nodiesel", "ethylene_carbon", -0.39,
                           [("Diesel", SEQ), ("No diesel", SEQ_ND)]),
}[a.compare]


def case_dir(bs, suffix):
    return f"{ROOT}/macro/12_12_SCENARIO_26w/baseline/{bs}/4_{bs}_CCfermflue_blend_ethylene_{suffix}"


def balance(bs, suffix):
    f = (f"{case_dir(bs, suffix)}/{a.results}/results/annual_flow_results/balance_specific_flows/"
         "annual_flows_balance_Ethylene.csv")
    s = pd.read_csv(f).groupby("Category")["Annual_Flow"].sum() * EJ_PER_T
    s = s.drop("Ethylene Use", errors="ignore")   # demand-side twin of Ethylene Demand, not a supply route
    unknown = [c for c in s.index if c not in STYLE and abs(s[c]) > 1e-6]
    assert not unknown, f"{bs}{suffix}: unmapped categories {unknown}"
    s = s.reindex(STYLE, fill_value=0.0)
    net = s.sum()
    assert abs(net) < 1e-5, f"{bs}{suffix}: supply does not meet demand, net {net:.6f} EJ (non-served demand?)"
    return s


def existing_capacity():
    c = json.load(open(f"{case_dir('HB_HS', 'sequestration')}/assets/existing_steam_crackers.json"))
    mwh_h = sum(i["edges"]["ethane_consumption_edge"]["existing_capacity"]
                for x in c["steamcracker_existing"] for i in x["instance_data"])
    return mwh_h / 14.41666667 / 1.4277269 * 8760 * EJ_PER_T   # MWh/t ethane, t ethane/t ethylene


SUPPLY_ONLY = a.compare == "sequestration_both"   # leave out the demand bars, x-axis from 0
TITLE = "Ethylene Production (EJ)" if SUPPLY_ONLY else "Ethylene Balance (EJ)"
H, STEP, GAP = 0.72, 0.86, 0.62   # bar height, spacing inside a pair, extra space between pairs
y = [g * (2 * STEP + GAP) + k * STEP for g in range(len(BS)) for k in range(2)]
cap = existing_capacity()


def panel_table(options):
    df = pd.DataFrame({(bs.replace("_", "-"), lab): balance(bs, suf) for bs in BS for lab, suf in options}).T
    df.index.names = ["case", COLUMN]
    return df


def draw(ax, df, case_labels):
    for sign in ((1,) if SUPPLY_ONLY else (-1, 1)):
        left = [0.0] * len(df)
        for cat, (color, hatch) in STYLE.items():
            v = df[cat].where(df[cat] * sign > 0, 0.0).tolist()
            if max(map(abs, v)) <= EJ_PER_T:
                continue
            ax.barh(y, v, left=left, height=H, color=color, hatch=hatch, edgecolor="white" if hatch else "none")
            left = [l + x for l, x in zip(left, v)]
    if not SUPPLY_ONLY:
        ax.axvline(0, color="black", lw=1, ls="--")
    line = ax.axvline(cap, color="red", lw=1.5, ls="--")
    ax.set_yticks(y, [lab for _, lab in df.index] if case_labels else [], fontsize=12)
    if case_labels:
        for g, bs in enumerate(BS):
            ax.text(LABEL_X, (y[2 * g] + y[2 * g + 1]) / 2, bs.replace("_", "-"),
                    transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=14, fontweight="bold")
    ax.set_ylim(y[-1] + 0.65, y[0] - 0.65)
    d = -df[DEMAND].min()
    ax.set_xlim(0 if SUPPLY_ONLY else -1.1 * d, 1.04 * d)
    ax.xaxis.set_major_locator(mticker.MultipleLocator(1))
    ax.tick_params(axis="x", labelsize=14)
    return line


tables = [panel_table(opts) for _, opts in PANELS]
n = len(PANELS)
df = tables[0] if n == 1 else pd.concat(dict(zip([t for t, _ in PANELS], tables)), names=["panel"])
df.loc[:, df.abs().sum() > EJ_PER_T].to_csv(f"{OUT}/{NAME}_values.csv", float_format="%.6f")

fig, axes = plt.subplots(1, n, figsize=(6.2 if n == 1 else 7.8, 5.0), squeeze=False, gridspec_kw={"wspace": 0.08})
for k, (ax, t) in enumerate(zip(axes[0], tables)):
    cap_line = draw(ax, t, case_labels=k == 0)
    ax.set_title(PANELS[k][0] or TITLE, fontsize=16, fontweight="bold")

if SUPPLY_ONLY:
    df = df.drop(columns=DEMAND)
share = df.abs().div(df.abs().sum(axis=1), axis=0)
keep = [c for c in df.columns if (share[c] >= 0.01).any()]
handles = [plt.Rectangle((0, 0), 1, 1, facecolor=STYLE[c][0], hatch=STYLE[c][1],
                         edgecolor="white" if STYLE[c][1] else "none") for c in keep] + [cap_line]
kw = dict(fontsize=11, frameon=True, loc="upper center")
if n == 1:
    leg = axes[0][0].legend(handles, keep + ["Total Existing Capacity"], bbox_to_anchor=(0.38, -0.11), ncol=2, **kw)
else:   # one shared title and legend, centered on the two panels
    mid = (axes[0][0].get_position().x0 + axes[0][-1].get_position().x1) / 2
    fig.suptitle(TITLE, x=mid, y=1.0, fontsize=18, fontweight="bold")
    leg = fig.legend(handles, keep + ["Total Existing Capacity"], bbox_to_anchor=(mid - 0.06, 0.03), ncol=3, **kw)
fr = leg.get_frame(); fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/{NAME}.{ext}", dpi=300, bbox_inches="tight")
print(df[keep].round(3).to_string()); print("existing capacity EJ", round(cap, 3))
