# Plot changelog

A dated record of changes to how MACRO results are plotted. Newest first. Each
entry says **what** changed, **why**, and **where** (script or function). When a
change sets a new standard, update [README.md](README.md) too.

Entry template:

```
## YYYY-MM-DD: <short title>
- What:
- Why:
- Where:
- Cases/figures regenerated:
```

---

## 2026-12-13: LF + ethylene LCOE for the 12_12 B/S ethylene matrix
- What: ran `c_lf_lcoe_by_fuel_plot.py` and `c_ethylene_lcoe_plot.py` on
  `4_XX_XX_CCfermflue_blend_ethylene_{sequestration,nosequestration}` × HB-HS,
  HB-LS, LB-HS, LB-LS. That makes one figure per case per script (16 figures),
  each with `_bars.csv` / `_rows.csv`.
- Fix: commit fe84c62 renamed the bioethanol.json key `variable_om_cost` to
  `biomass_consumption_variable_om_cost` (same values), which made the LCOE
  scripts crash with a KeyError, on the 10_31 cases too. Added
  `bioethanol_vom(inst)` in `c_lf_lcoe_by_fuel_plot.py`, which reads either key.
  `c_ethanol_lcoe_plot.py` now uses it too.
- Where: `plots/12_12_SCENARIO_26w/bs_matrix_ethylene_{sequestration,nosequestration}/`
  `4_<BS>_..._lcoe_by_fuel.(png|pdf)` and `4_<BS>_..._ethylene_lcoe.(png|pdf)`.

## 2026-12-13: 12_12 summary energy balance figures
- What: built five summary figures (five balance panels + `summary_all_plots`)
  for 12_12_SCENARIO_26w, each in its own folder under
  `plots/12_12_SCENARIO_26w/`: `hbhs_technology_options`,
  `bs_matrix_ethylene_sequestration`, `bs_matrix_ethylene_nosequestration`,
  `bs_matrix_no_corn_sequestration`, and `bs_matrix_no_corn_nosequestration`
  (HB-HS and HB-LS only; the LB no-corn nosequestration cases weren't run).
- How: `step1_annual_flows.py` ran Step 1 on the 17 cases, then
  `make_summaries.sh` ran `run_case_plots.py` and `build_summary.py`. Both are
  saved in that folder.
- Checked: DryMill Retirement appears in HB-HS Blend / + Jet (unused existing
  capacity), and is absent in no-corn, which has no existing dry mills. Both
  ethylene-carbon entries appear on every captured CO2 panel, including
  nosequestration.

## 2026-12-13: `build_summary.py` keeps wide panels on the canvas
- What: each panel of a pair was centered at a fixed W/4 or 3W/4, so a wide
  panel was pushed off the canvas edge. That happened to the ethanol panel in
  the 12_12 B/S matrix, because of its long
  `DryMill_CCS_Fermentation_Exhaust_RETROFIT` legend label. Panels are still
  centered in their half, but are now shifted inward when they would cross a
  margin.
- Where: `plots/scripts/build_summary.py` and
  `10_31_SCENARIO_26w/baseline/plots_1c_.../build_summary.py`.

## 2026-12-13: Runner and summary scripts moved to `plots/scripts/`
- What: copied `run_case_plots.py` and `build_summary.py` into
  `plots/scripts/`. The runner now writes the templates' interactive HTML to a
  temp folder (`$TMPDIR/macro_plot_html`) instead of next to itself. Plot
  output is unchanged.

## 2026-12-13: Scripts read `results_001` (12_12 della layout)
- What: added `find_results_dir(case_dir)`. It returns
  `<case>/results_001/results` if that exists, otherwise `<case>/<case>/results`,
  and raises an error naming the case if neither exists. There are no changes
  to plot content or style.
- Why: the 12_12_SCENARIO_26w runs downloaded from della store results in
  `results_001/`, but the scripts hard-coded the 10_31 layout.
- Where:
  - `PC/lcoe/liquid_fuels/c_lf_lcoe_by_fuel_plot.py` (defines the helper, used
    by `Case.load`, so `c_ethanol_lcoe_plot.py` gets it too),
    `d_lf_lcoe_values_export.py`, `PC/lcoe/ethylene/c_ethylene_lcoe_plot.py`
  - `run_case_plots.py` (`_results_rel`), every copy of `lf_by_fuel.py` (8, kept
    identical), `system_cost_compare.py`, `co2_price_storage_compare.py`,
    `h2_price_by_zone_LB.py`, `ethanol_levers_analysis/biomass_utilization.py`
  - No change was needed in Step 1 or the balance templates: Step 1 takes the
    results path and finds the case root two levels up, which works for both
    layouts.
- Not updated (one-off, 10_31-only): `*/plots/ethylene_balance_by_zone.py`,
  `co2_storage_by_zone.py`, `co2_price_storage/co2_price_storage.py`,
  `compare_*/lf_by_fuel_compare.py`, and `ethanol_levers_analysis/`
  `{sweep_levers,ethanol_levers,refinery_slate,lf_demand_balance}.py`.
- Checked: the helper resolves both layouts, and `Case.load` on 10_31 HB_HS
  1c +ethylene still loads (co2_sink dual 121.64).

## 2026-12-13: Documentation created
- What: Wrote down the existing plotting workflow and rules in `plots/README.md`
  and started this changelog. Entries below 2026-12-13 are reconstructed from
  earlier work sessions.
- Why: to have one written standard for plotting any MACRO result, so later
  changes have a record to refer back to.
- Open: the 12_12 results path (`<case>/results_001/results`) is not yet
  supported by the plot scripts (see README §6).

## 2026-12-12: Ethanol production LCOE; optional CO2 storage-limit line
- What: Added `lcoe/ethanol/c_ethanol_lcoe_plot.py`, a Python port of
  LCOE_BIOETHANOL_TEMPLATE. It covers bio-ethanol Herb/Wood/Agri × noCC/CC20/CC86
  plus the existing dry mill as-is / Ret-CC Ferm / Ret-CC Ferm+Flue, and
  compares against the `ethanol_demand_global` dual.
- What: Added an opt-in red dashed CO2 storage-limit line to
  `CO2_Capture_Macro.py`, enabled with env `CO2_SHOW_INJECTION_CAP=1`. It plots
  the smaller of the `co2_injection.json` capacity and the `nodes.json`
  `CO2StorageConstraint`.
- Why: requested for the HB_HS `_nocellulosicnoncc` case. Whether every
  captured CO2 plot should have the line hasn't been decided.
- Figures: `baseline/plots_1c_CCfermflue_blend_jet_diesel_gasoline_ethylene/ethanol_lcoe_matrix.png`;
  single-case summary in `<..._nocellulosicnoncc>/plots/`.

## 2026-12-04: Captured CO2 legend always shows both ethylene entries
- What: The legend significance filter was dropping the thin biogenic ethylene
  entry (~9 Mt in HB-LS no-corn nosequestration). Both ethylene-carbon entries
  are now always added when nonzero.
- Where: `CO2_Capture_Macro.py`.

## 2026-12-02: DryMill Retirement switched to a capacity basis
- What: Retirement = 90% × (existing dry-mill capacity − deployed dry-mill
  capacity from `capacity.csv`). This replaces the earlier output-based
  definition (90% existing − DryMill output). It falls back to output-based
  only if `capacity.csv` is missing.
- Where: `ETHANOL_Macro.py` `deployed_drymill_fraction()`,
  `add_drymill_retirement()`.

## 2026-12-02: Ethylene carbon restored in nosequestration cases
- What: Removed the 2026-11-29 subtraction of `Global_Ethylene_Use_co2_edge`,
  which had set the ethylene carbon to 0 in `_nosequestration` cases. Both
  biogenic and fossil ethylene carbon now appear in **every** captured CO2
  plot.
- Where: `CO2_Capture_Macro.py`.

## 2026-11-28: Ethylene product carbon added to captured CO2 plots
- What: Embodied CO2 = ethylene delivered × 3.14 t/t, split into biogenic
  (dehydration) and fossil parts and shown on both sides with a `//` hatch
  (#1a6e30 / #1a4f80). Example: HB_HS 1c +ethylene has 38.6 + 118.3 =
  156.9 Mt.
- Why: MACRO's `Global_Ethylene_Use` has emission_rate 0, and "Ethylene CCS"
  is flue-gas capture only, so the product carbon was invisible.
- Where: `CO2_Capture_Macro.py` `ethylene_embodied_co2_mt()`,
  `CO2_PER_T_ETHYLENE`, `ETHYLENE_SOURCE_TWIN`, `category_hatch`.

## 2026-11-28: DryMill Retirement segment added to ethanol balance
- What: A light-gray segment stacked after the `DryMill_*` bars, so that dry
  mill + retirement reaches the red "90% Existing Capacity" line. The style is
  `#f2f2f2` with a `#c8c8c8` `//` hatch and no outline. An earlier
  `#d9d9d9` `xx` version with an outline was rejected as too heavy.
- Why: to show unused existing ethanol capacity (e.g. ~0.86 EJ in the 1c blend
  / blend_jet cases).
- Where: `ETHANOL_Macro.py` `add_drymill_retirement()`.

## 2026-11-14: LF LCOE CSV export
- What: `lcoe/liquid_fuels/d_lf_lcoe_values_export.py` writes
  `lcoe_values_{bars,inputs,duals}.csv`, and checks that it reproduces the plot
  script's numbers to within 1e-9.

## 2026-11-01: 2×2 grid font scaling
- What: B/S grid figures use about 1.9× fonts (ticks 26, panel titles 30 bold,
  suptitle 32, legend 21 with ncol=2, 14×9 in) and double the x-tick spacing.
- Why: at template sizes, the text in the grid looked about half as big as in
  the single-panel plots.
