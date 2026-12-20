# Plotting MACRO results: standard workflow

This folder is the reference for how plots are made from MACRO results in this
project. It covers the summary energy balances, captured/emitted CO2, LCOE and
the extra comparison figures. Follow it for any new case.

- **README.md** (this file): the current standard. It covers the pipeline, the
  scripts, how to run them, and the rules every plot must follow.
- **[CHANGELOG.md](CHANGELOG.md)**: a dated record of every change to the plots
  and why it was made. Add an entry whenever a plot, a rule or a script changes,
  and update this README so it always describes the current standard.

> Python: use `~/miniconda3/bin/python`. The system `python3` has no pandas.

---

## 1. Where things live

| What | Location |
|---|---|
| Plot code root (`PC`) | `~/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes/` |
| Step 1 pre-processing | `PC/Step_1_Process_Macro_Flows_and_Balance_Demand.py` |
| Balance plot templates | `PC/Macro Plots Codes/` (`ETHANOL_Macro.py`, `ETHYLENE_Macro.py`, `LF_Macro.py`, `CO2_Capture_Macro.py`, `CO2_Emission_Macro.py`; also `H2_`, `NG_`, `Power_`, `GASOLINE_BLENDING_`, `TOTAL_COST_` and the `*_byZone.py` variants) |
| LCOE scripts | `PC/lcoe/liquid_fuels/`, `PC/lcoe/ethylene/`, `PC/lcoe/ethanol/` |
| Runner: five balance plots for N cases | **`plots/scripts/run_case_plots.py`** (the copy in a 10_31 case folder is older and writes interactive HTML next to itself) |
| Summary sheet builder | **`plots/scripts/build_summary.py`** (also in `10_31_SCENARIO_26w/baseline/plots_1c_.../`) |
| Per-scenario-set drivers + figures | `plots/<scenario set>/`, e.g. `plots/12_12_SCENARIO_26w/` (`step1_annual_flows.py`, `make_summaries.sh`, one subfolder per figure) |
| Liquid fuel by fuel type | `<case>/plots/lf_by_fuel.py` (one copy per case, e.g. `10_31_SCENARIO_26w/baseline/HB_HS/1c_HB_HS_CCfermflue_blend_jet_diesel_gasoline_ethylene/plots/lf_by_fuel.py`) |
| Ethanol-levers analysis + biomass utilization | `macro/10_31_SCENARIO_26w/ethanol_levers_analysis/` (has its own README) |

Results layout on disk. All are supported via `find_results_dir()` (in
`c_lf_lcoe_by_fuel_plot.py`, `biomass_utilization.py`) and `_results_rel()` (in
`run_case_plots.py`). The rule is `$MACRO_RESULTS` if set (e.g.
`MACRO_RESULTS=results_001`). Otherwise it uses the newest `<case>/results_NNN/results`,
and if there is none, `<case>/<case>/results`:

- `10_31_SCENARIO_26w`: `<case>/<case>/results/`
- `12_12_SCENARIO_26w` (downloaded from della): `<case>/results_001/results/`
  (first run) and `<case>/results_002/results/`. The second run comes from della
  `MacroEnergyExamples.jl_12_13`, where it is still named results_001.

---

## 2. Pipeline overview

```
MACRO run ─► results/ (flows.csv, capacity.csv, balance_duals.csv, costs.csv, ...)
              │
              ▼
   Step 1: process_macro_scenario()  ─► results/annual_flow_results/
              │                            all_nonzero_annual_flows_with_categories.csv, ...
              ▼
   run_case_plots.py  ─► 5 balance plots (png + pdf), one bar per case
              │
              ▼
   rename panels  ─►  build_summary.py  ─► summary_all_plots.(png|pdf)

   (independent)  lf_by_fuel.py, LCOE scripts, comparison scripts
```

### Step 1: annual flows (required once per new case)

The balance templates read `results/annual_flow_results/`, which Step 1 writes.
A newly solved case does not have this folder yet.

`Step_1_Process_Macro_Flows_and_Balance_Demand.py` runs its whole processing
loop **at import time**, over the `_scenarios_baseline` list. To process just
one or a few cases, run its definitions only and call
`process_macro_scenario` yourself:

```python
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
src = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
marker = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
cases = [  # (label, results path relative to macro/, system folder name)
    ("HB_HS", "12_12_SCENARIO_26w/baseline/HB_HS/<case>/results_001/results", "system"),
]
src = src.replace(marker, f"_scenarios_baseline = {cases!r}\n"
                          "_scenarios_fixed_om = []\n_scenarios_corn_price = []\n" + marker, 1)
src = src[:src.index("all_scenario_tables = []")]   # stop before the loop
g = {"__name__": "step1"}; exec(compile(src, "Step_1", "exec"), g)
for _, path, _ in cases:
    g["process_macro_scenario"](path)
```

Step 1 takes the full results path, so it works with either results layout.

---

## 3. The standard figures

### 3a. Five balance plots + summary sheet

The six balance plots are the **ethanol**, **ethylene**, **liquid fuels**,
**captured CO2**, **CO2 emission** and **H2** balances (`H2_Macro.py`; H2 added 2026-12-17). Each is a horizontal stacked bar
chart (supply +, demand −) with one bar per case.

The easiest route is to copy `plots/12_12_SCENARIO_26w/make_summaries.sh` and
edit its `make` calls. It runs everything below, including the renaming. By
hand:

```bash
cd /Users/abbie/MacroEnergyExamples.jl/plots/scripts
~/miniconda3/bin/python run_case_plots.py \
    <case_rel_1> "<label 1>" [<case_rel_2> "<label 2>" ...] \
    --out <plots folder> [--tag TAG]
# case_rel is relative to macro/, e.g. 10_31_SCENARIO_26w/baseline/HB_HS/<case>
```

- It runs each template, restyles the figure (bold title, x-axis with about 6
  "nice" ticks, legend in a rounded box with a #4a4a4a edge) and saves
  `<firstcase>_<name>.png/.pdf` at 300 dpi. It also writes
  `all_balances_preview.png`.
- The output names are `ethanol_balance`, `ethylene_balance`, `lf_balance`,
  `captured_co2_balance`, `co2_emission_balance` and `h2_balance`.
- **Before building the summary**, rename them to `<name>.png`, and rename
  `lf_balance` to `liquid_fuels_balance.png`.

```bash
~/miniconda3/bin/python build_summary.py <plots folder> "<Title>" "<subtitle>"
```

This writes `summary_all_plots.png/.pdf`. The canvas is 4320 px wide with a
title (Arial Bold 110) and a subtitle (Arial 58, #444). Panels are laid out
2 + 2 + 2 (2 + 2 + 1 if a folder has no `h2_balance.png`), all at one common scale so text sizes match. In each pair, a panel
is centered in its half unless it would run past a margin; then it is shifted
inward.

**Three-panel rows:** `summary_row_fuels` (ethanol, liquid fuels, ethylene) and `summary_row_co2_h2` (captured CO2,
CO2 emission, H2) show the same balances in one row each, with equal-width boxes and legends exactly as wide as
the box. They come from `plots/scripts/summary_rows.py`: pass `--title "<Title>" --sub "<subtitle>"` to
`run_case_plots.py` (add `--rows-only` to skip the single panels), or run `ONLY=rows ./make_results_002.sh`.

**12_12_SCENARIO_26w figures, older results_001 layout (folders deleted 2026-12-14; superseded by results_002/ and results_003/)** (were in `plots/12_12_SCENARIO_26w/`; rebuild with
`step1_annual_flows.py`, then `make_summaries.sh`):

| Folder | Cases (bars) |
|---|---|
| `hbhs_technology_options/` | HB_HS `1_..._blend` "Blend", `2_..._blend_jet` "+ Jet", `3_..._blend_jet_diesel_gasoline` "+ Diesel + Gasoline", `4_..._blend_ethylene_sequestration` "+ Ethylene" |
| `bs_matrix_ethylene_sequestration/` | `4_XX_XX_CCfermflue_blend_ethylene_sequestration` × HB-HS, HB-LS, LB-HS, LB-LS |
| `bs_matrix_ethylene_nosequestration/` | `4_XX_XX_CCfermflue_blend_ethylene_nosequestration` × 4 |
| `bs_matrix_no_corn_sequestration/` | `no_corn/1_XX_XX_CCfermflue_ethylene_nocorn_sequestration` × 4 |
| `bs_matrix_no_corn_nosequestration/` | `no_corn/1_XX_XX_..._nocorn_nosequestration`, **HB-HS and HB-LS only** (the LB cases weren't run) |

The two `bs_matrix_ethylene_*` folders also contain the LF and ethylene LCOE
figures for each B/S case (`4_<BS>_..._lcoe_by_fuel.png`, `..._ethylene_lcoe.png`; see 3c).

**12_12 results_003 figures** (reruns with the synthetic ethylene VOM fix): same layout in
`plots/12_12_SCENARIO_26w/results_003/`; rebuild with `MACRO_RESULTS=results_003` on both
steps below. results_002 still has the VOM bug.

**12_12 results_002 figures** (in `plots/12_12_SCENARIO_26w/results_002/`; rebuild with
`step1_annual_flows.py`, then `make_results_002.sh`). **The local results_002 model outputs were deleted 2026-12-17 to free disk space; these figures are kept but can no longer be rebuilt.** There are six folders:
`tech_options_HB_HS_{sequestration,nosequestration}` (1 Blend, 2 + Jet,
3 + Diesel + Gasoline, 4 + Ethylene with that sequestration setting),
`bs_matrix_ethylene_{sequestration,nosequestration}` and
`bs_matrix_no_corn_{sequestration,nosequestration}` (the LB noseq panels show
"case not run"). Each folder holds:
- the five balance panels and `summary_all_plots`;
- `lf_by_fuel_grid`, from `plots/scripts/lf_by_fuel_grid.py`: 2x2 grid, one panel per case,
  LF balance split into gasoline / diesel / jet fuel (see 3b), plus `lf_by_fuel_grid_values.csv`;
- `by_zone/co2_storage_by_zone` and `by_zone/biomass_to_lf_by_zone`, from `plots/scripts/storage_biomass_grid.py`
  (2x2, one panel per case), plus `by_zone/storage_biomass_values.csv`. CO2: stored (sum of
  `<Z>_CO2_Injection_*_co2_captured_edge`) over the zone cap, where each site's cap = min(injection
  `existing_capacity` × 8760, the `CO2StorageConstraint` of its storage node in `nodes.json`). Biomass:
  cellulosic biomass used, stacked by use (LF routes in LF colors, cellulosic ethanol, other), over the
  available amount; label = % of used that goes to LF;
- `by_zone/`, from `plots/scripts/byzone_grid.py`: 2x2 grids of ethylene (solid red tick =
  existing steam-cracker capacity per zone), ethanol
  (with per-zone DryMill Retirement), LF, biomass utilization, and CO2 storage,
  H2 and electricity price by zone (`price_by_zone_elec`: time-weighted `elec_<zone>` dual, $/MWh),
  plus `byzone_values.csv`;
- `lcoe/`: LF LCOE by fuel, ethanol LCOE (`ethanol_lcoe_matrix`) and ethylene LCOE
  (ethylene cases only);
- `logs/` (in the results_002 root): one log per step.

In 12_12, case 4 (`..._blend_ethylene_*`) includes every liquid-fuel option
plus ethylene, despite its shorter name.

Naming conventions in use:

| Summary type | Bars / labels | Title | Output folder |
|---|---|---|---|
| Technology options (one B/S cell) | `Blend`, `+ Jet`, `+ Diesel + Gasoline`, `+ Ethylene` | `Baseline HB-HS: technology options` | `baseline/HB_HS/plots_1c_HB_HS_CCfermflue/` |
| B/S matrix | `HB-HS`, `HB-LS`, `LB-HS`, `LB-LS` | `Baseline: biomass / storage cases` | `baseline/plots_<case family>/` |
| Single-case variant | one bar, `HB_HS` | `Baseline: HB-HS, <variant>` | `<case>/plots/` |
| No-corn | B/S matrix | | `no_corn/plots_1_CCfermflue_..._no_corn[_nosequestration]/` |

For single-case variants, also rerun `lf_by_fuel.py` (3b).

### 3b. Liquid fuel supply by fuel type

**Multi-case (standard for comparison folders):** `plots/scripts/lf_by_fuel_grid.py`, same
arguments as `byzone_grid.py` (`CASE_REL "Label" ... --out DIR --title --sub`). It draws a 2x2
grid, one panel per case and one bar per fuel (supply +, demand −). Categories, labels and colors
come from `LF_Macro.py`, so the three bars add up to that case's `liquid_fuels_balance` bar. Each
row's fuel comes from the `Balance` column of the LF balance file, so FT plants appear under every
fuel they make. Gasoline demand is the pre-blend gasoline into `Global_Gasoline_Blending`; each
panel notes the ethanol blended in. Non-served demand per fuel comes from
`non_served_demand.csv`. A fuel whose net is above 0.01 EJ is printed as a WARNING in the log.
`make_results_002.sh` runs it for every folder (`ONLY=grids` runs only the case grids: this one,
`co2_storage_by_zone` and `biomass_to_lf_by_zone`).

**Single case (older):**

```bash
~/miniconda3/bin/python <case>/plots/lf_by_fuel.py <case_dir> --out <case>/plots
```

This shows which technologies produce gasoline, diesel and jet fuel. It uses the
same labels and colors as `LF_Macro.py` and writes `lf_by_fuel.(png|pdf|csv)`.

### 3c. LCOE

All LCOE scripts are Python ports of the Excel LCOE templates. They read each
case's asset JSONs and results directly (no Step 1 scenario list) and plot one
horizontal stacked bar per technology category, in $/GJ.

| Script (under `PC/lcoe/`) | What | Args |
|---|---|---|
| `liquid_fuels/c_lf_lcoe_by_fuel_plot.py` | LF LCOE, one panel per fuel, checkmark = deployed | `case_dirs... --out DIR [--no-dmcc]` |
| `liquid_fuels/d_lf_lcoe_values_export.py` | CSV export of the above: `lcoe_values_{bars,inputs,duals}.csv` | same |
| `ethylene/c_ethylene_lcoe_plot.py` | ethylene LCOE by route (Bio / new / retrofit / existing cracker / synthetic) | same |
| `ethanol/c_ethanol_lcoe_plot.py` | ethanol production LCOE: Herb/Wood/Agri × noCC/CC20/CC86 + existing dry mill as-is, Ret-CC Ferm, Ret-CC Ferm+Flue | same |

The shared method follows "method 1" from the Excel templates:

```
capex        = investment_cost / output / (CF · 8760)
fixed O&M    = fixed_om_cost   / output / (CF · 8760)
variable O&M = variable_om_cost / output
inputs       = consumption / output × zone hours-weighted dual
CO2 capture  = −(co2_sink + co2_captured dual) × captured / output
CO2 emitted  = co2_sink × (end-use C + process emitted + captured − biogenic C) / output
```

- Duals are **hours-weighted** using `time_weights.csv`, because a plain mean is
  biased by the unequal week weights.
- Existing plants carry no capex (sunk). Retrofits carry only the retrofit capex.
- A deployed category is the production-weighted average across its rows. A
  category that wasn't deployed shows its cheapest single row.
- The comparison line is the relevant demand dual (e.g. `ethanol_demand_global`).
- Each script's docstring has the full details.

### 3d. Other comparison figures (per analysis folder)

| Script | What |
|---|---|
| `system_cost_compare.py` (`baseline/HB_HS/plots_1c_HB_HS_CCfermflue/`) | discounted fixed/variable/total cost + by type |
| `plots/10_31_SCENARIO_26w/ethylene_by_zone/ethylene_by_zone_grid.py [--out DIR]` | ethylene production by zone and route, 2x2 B/S grid, sequestration + nosequestration (10_31 1c cases) |
| `plots/10_31_SCENARIO_26w/co2_storage_h2_price_by_zone/price_by_zone_grid.py [--out DIR]` | zonal CO2 storage price + H2 price ($/kg), 2x2 B/S grid, seq vs noseq paired bars, CO2 cap price per panel (10_31 1c cases) |
| `plots/10_31_SCENARIO_26w/ethanol_lf_by_zone/ethanol_lf_by_zone_grid.py [--set baseline\|no_corn] [--fuels ethanol,lf] [--out DIR]` | ethanol (+prod/−cons, per-zone DryMill Retirement) and LF production by zone, 2x2 B/S grid, seq + noseq (10_31 1c cases) |
| `plots/10_31_SCENARIO_26w/biomass_by_zone/biomass_by_zone_grid.py [--out DIR]` | biomass used (by feedstock) vs available by zone, 2x2 B/S grid, seq + noseq (10_31 1c cases; reuses `biomass_utilization.utilization`) |
| `plots/scripts/ethylene_balance_pairs.py [--compare diesel\|sequestration\|sequestration_nodiesel\|sequestration_both] [--results DIR] [--out DIR]` | ethylene balance, 8 bars in 4 B/S pairs: with vs without ethanol-to-diesel, or ethylene carbon sequestered vs emitted (with or without ethanol-to-diesel, or `sequestration_both` = both side by side) (12_12 case 4; output in `results_corrected/figures/`) |
| `plots/scripts/ethanol_balance_corn_pairs.py [--results DIR] [--out DIR]` | ethanol balance, 4 B/S ethylene sequestration cases with vs without corn, 8 bars in 4 pairs (12_12 baseline case 4 vs no_corn case 1; output in `results_corrected/figures/`) |
| `plots/scripts/h2_balance_pairs.py [--results DIR] [--out DIR]` | H2 balance, 8 bars in 4 B/S pairs: ethylene carbon sequestered vs emitted (12_12 case 4; output in `results_corrected/figures/`) |
| `plots/scripts/ethanol_use_table.py [--results DIR] [--out DIR]` | table figure: ethanol to ethylene / to diesel (EJ), corn / no corn x 1x / 1.5x ethylene demand x sequestered / emitted x B/S (32 12_12 cases; output in `results_corrected/figures/`) |
| `plots/scripts/lf_production_by_fuel_pair.py [--out DIR]` | liquid fuel production by fuel, HB-HS blend only vs all liquid-fuel options (12_12 cases 1 and 3), two panels; output in `results_corrected/figures/` |
| `plots/scripts/captured_co2_balance_pairs.py [--results DIR] [--out DIR]` | captured CO2 balance, ethylene carbon sequestered vs emitted, two panels (with / without ethanol-to-diesel); 16 12_12 case-4 runs, output in `results_corrected/figures/` |
| `co2_price_storage_compare.py` (`baseline/plots_1c_.../`) | CO2 cap price vs. time-weighted captured-CO2 node dual (zone min–max whiskers) |
| `h2_price_by_zone_LB.py` (`baseline/plots_1c_.../`) | zonal H2 price, time-weighted, $/MWh and $/kg (33.33 MWh/t LHV) |
| `ethanol_levers_analysis/biomass_utilization.py <case_dir> --out DIR` | biomass used vs. available per supply node |

---

## 4. Rules every plot must follow

These are standing requirements. Don't drop them when making a new or one-off
version of a plot.

### General style
- Use Arial and horizontal stacked bars, one bar per case, with supply positive
  and demand negative.
- Use a bold title and put the legend in a rounded box.
- Save PNG + PDF at 300 dpi with `bbox_inches="tight"`.
- **2×2 B/S grid figures** (HB-HS / HB-LS / LB-HS / LB-LS panels): scale fonts
  by about **1.9×** relative to single-panel plots. That means ticks ~26, panel
  titles ~30 bold, suptitle ~32, legend ~21 with `ncol=2`, on a 14×9 in figure.
  Double the x-tick spacing.

### Ethanol balance: DryMill Retirement segment (always)
- Value = **90% × (existing dry-mill capacity − dry-mill capacity deployed in
  the run)**. Deployed = the summed `capacity` of all `DryMill_*`
  biomass-consumption edges in `results/capacity.csv` (existing kept + retrofits
  + new). Existing capacity comes from `assets/existing_drymill.json`.
- Stack it directly after the `DryMill_*` bars. Leave it out of the
  supply/demand balance check.
- Style: fill `#f2f2f2`, `//` hatch in `#c8c8c8`, no outline (linewidth 0).
- It is implemented in `ETHANOL_Macro.py` (`add_drymill_retirement`,
  `deployed_drymill_fraction`, `existing_drymill_capacity_ej`,
  `DRYMILL_AVAILABILITY = 0.9`). `ETHANOL_Macro_byZone.py` doesn't have it yet.

### Biomass utilization plots: cellulosic only (always)
- Biomass "used" and "available" count only cellulosic feedstocks (agri residues, herbaceous energy
  crops, wood). Corn (`biocorn_*` nodes, dry mills) is left out of both. Available = the sum of the
  supply-segment `max` of the `bioagri_/bioherb_/biowood_*` nodes in `system/nodes.json` × 8760.
- Implemented in `byzone_grid.py` (`biomass_by_zone`) and `storage_biomass_grid.py` (`biomass_to_lf_by_zone`,
  which maps each biomass edge to its node via `biomass_utilization.asset_nodes`).

### Captured CO2 balance: ethylene product carbon (always, including `_nosequestration`)
- Embodied CO2 = ethylene delivered (`Global_Ethylene_Use_fuel_demand_edge`, t)
  × 2·44.0095/28.054 ≈ **3.14 t CO2 / t C2H4**.
- The **biogenic** part is ethylene from ethanol dehydration ("Dehydration
  H2fuel" / "Dehydration NGfuel"). The **fossil** part is the remainder.
- Show each on **both sides** so the bar balances: stored (−) = carbon embodied
  in the product, and supply (+) = the same carbon entering as feedstock.
  Biogenic is `#1a6e30` and fossil is `#1a4f80`, both with a `//` hatch, no
  outline, and one legend entry per pair. Both legend entries always appear
  when their value is nonzero.
- Do **not** subtract `Global_Ethylene_Use_co2_edge` in nosequestration cases.
- It is implemented in `CO2_Capture_Macro.py` (`ethylene_embodied_co2_mt`,
  `CO2_PER_T_ETHYLENE`, `ETHYLENE_SOURCE_TWIN`, `category_hatch`).
- Optional: set `CO2_SHOW_INJECTION_CAP=1` to draw a red dashed CO2
  storage-limit line at the smaller of the `co2_injection.json` capacity and
  the `nodes.json` `CO2StorageConstraint`. It's off by default, and whether it
  belongs on every plot hasn't been decided.

---

## 5. Checklist for plotting a new case

1. Results are present locally (e.g. pulled from della with rsync).
2. Run Step 1 on each case so `annual_flow_results/` exists.
3. Run `run_case_plots.py` with the case/label pairs and `--out`.
4. Rename the panels, then run `build_summary.py` with the title and subtitle.
5. If it's a single-case variant, run `lf_by_fuel.py`.
6. Run any LCOE scripts needed (`--out` into the same plots folder).
7. Check the rules in section 4 visually (DryMill Retirement, ethylene carbon,
   fonts).
8. **Log what you made, and any change to the method or style, in
   [CHANGELOG.md](CHANGELOG.md).**

---

## 6. Known gaps / open items

- **Results path (resolved 2026-12-13).** The standard scripts now use
  `find_results_dir(case_dir)`: `$MACRO_RESULTS`, then the newest
  `<case>/results_NNN/results`, then `<case>/<case>/results` (rule changed
  2026-12-13 for results_002). One-off scripts inside individual 10_31
  case folders, and the `ethanol_levers_analysis/` scripts other than
  `biomass_utilization.py`, still only read `<case>/<case>/results` (see the
  CHANGELOG entry for the list).
- The runner and summary scripts are now in `plots/scripts/`. `lf_by_fuel.py`
  is still copied per case, and the older copies of the runner and summary
  scripts in 10_31 case folders are still there.
- Ethanol balance panels with no existing dry mills (no-corn cases have no
  `existing_drymill.json`) have no DryMill Retirement segment and no 90% line.
  That's expected.
- Cases without dry mill CC retrofits (`..._nodrymillcc`, no `drymill_ccs_retrofit_option.json`) show only the
  "DryMill Existing (no CC)" dry mill bar in the ethanol LCOE figure. That's expected.
- The `*_byZone.py` templates don't have the DryMill Retirement segment. `ethanol_lf_by_zone_grid.py` has a per-zone version (zone existing − zone
  deployed DryMill capacity); reuse it for new by-zone ethanol plots.
