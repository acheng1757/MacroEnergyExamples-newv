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

## 2026-12-20: New folder no_corn_bs_matrix_sequestration_dieselnocoproduct
- What: full plot set (balance panels + summary + summary rows, LF-by-fuel grid, by_zone/, lcoe/) for the 4 B/S cases
  `no_corn/XX_XX/1_XX_XX_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct`. Same as
  `..._nocorn_sequestration`, but the three Bio-FT (High Diesel) entries in `beccs_liquid_fuels.json` make diesel only
  (jet and gasoline yields set to 0 and added to diesel, so the total liquid yield is unchanged). No method or style changes.
- Why: new della runs on FT diesel selectivity.
- Where: della `MacroEnergyExamples.jl_12_20a` results_001 (all 4 OPTIMAL), copied to local `results_corrected/`
  (local inputs checked identical); Step 1 run on all 4; added to `step1_annual_flows.py` and `make_results_002.sh`.
  Build: `MACRO_RESULTS=results_corrected FOLDERS=no_corn_bs_matrix_sequestration_dieselnocoproduct ./make_results_002.sh`.
- Cases/figures regenerated: the new folder in `12_12_SCENARIO_26w/results_corrected/` (all figures).

## 2026-12-20: Summary balances as two three-panel rows (new figures)
- What: new `summary_row_fuels` (ethanol, liquid fuels, ethylene) and `summary_row_co2_h2` (captured CO2, CO2 emission,
  H2), .png/.pdf, in every comparison folder. Equal-width plot boxes side by side, case names on the left panel only,
  each legend exactly as wide as its box (11 pt, long labels wrap). Bars, colors, hatches and labels are copied from
  the template figures. `summary_all_plots` is unchanged.
- Why: user request, for neater versions than the 2 + 2 + 2 sheet.
- Where: `plots/scripts/summary_rows.py`, called by `run_case_plots.py` (`--title`, `--sub`, `--rows-only`);
  `make_results_002.sh` now builds them by default, or alone with `ONLY=rows`.
- Cases/figures regenerated: the rows in all 16 folders of `12_12_SCENARIO_26w/results_corrected/`
  (`MACRO_RESULTS=results_corrected ONLY=rows ./make_results_002.sh`). Not made for results_002 (model outputs deleted).

## 2026-12-20: New folder ethylene_bs_matrix_sequestration_nodrymillcc
- What: full plot set (balance panels + summary, LF-by-fuel grid, by_zone/, lcoe/) for the 4 B/S cases
  `4_XX_XX_CCfermflue_blend_ethylene_sequestration_nodrymillcc` (same as `..._ethylene_sequestration`, but existing dry
  mills can't be retrofitted with CC). DryMill Retirement is computed but is ~0 in all 4 cases.
  The ethanol LCOE script now accepts cases without `drymill_ccs_retrofit_option.json` and shows only the as-is dry mill
  bar; values for cases that have the file are unchanged (checked on HB-HS `..._ethylene_sequestration`).
- Why: new della runs without dry mill CC retrofits.
- Where: della `MacroEnergyExamples.jl_12_20` results_001, copied to local `results_corrected/`; Step 1 run on all 4;
  added to `step1_annual_flows.py` and `make_results_002.sh`; `drymill_rows()` in `PC/lcoe/ethanol/c_ethanol_lcoe_plot.py`.
  Build: `MACRO_RESULTS=results_corrected FOLDERS=ethylene_bs_matrix_sequestration_nodrymillcc ./make_results_002.sh`.
- Cases/figures regenerated: the new folder in `12_12_SCENARIO_26w/results_corrected/` (all figures).

## 2026-12-18: Captured CO2 balance, sequestered vs. emitted, diesel and no diesel side by side (new figure)
- What: new `captured_co2_balance_sequestered_vs_emitted_diesel_and_nodiesel` (.png/.pdf + `_values.csv`): CO2 storage
  and use (-) vs. capture (+) for the same 16 cases and layout as the ethylene figure of that name. Stored ethylene
  product carbon appears in the sequestered bars only (2026-12-14 rule).
- Why: user request, to show the CO2 side of the same comparison.
- Where: `plots/scripts/captured_co2_balance_pairs.py` (table, colors and labels come from `CO2_Capture_Macro.py`, needs `PC`).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Liquid fuel production by fuel, blend only vs. all liquid fuels (new figure)
- What: new `lf_production_by_fuel_blend_vs_all_lf` (.png/.pdf + `_values.csv`): HB-HS case 1 (blend) next to case 3
  (blend + jet + diesel + gasoline), one bar per fuel, production only. Same values, colors and labels as `lf_by_fuel_grid`.
- Why: user request, to compare the first and last liquid-fuel steps of the technology options directly.
- Where: `plots/scripts/lf_production_by_fuel_pair.py` (imports `lf_by_fuel_grid.py`, needs `PC`).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Table of ethanol to ethylene vs. diesel (new figure)
- What: new `ethanol_to_ethylene_vs_diesel_table` (.png/.pdf + `_values.csv`): EJ of ethanol to ethylene / to diesel for
  32 cases (corn / no corn x 1x / 1.5x ethylene demand x sequestered / emitted x 4 B/S). Cell color = larger use, in the
  ethanol balance colors; gray = under 0.05 EJ to both.
- Why: user request, to replace a table read off the figures with one computed from the model results. One cell changed:
  corn, 1.5x, emitted, HB-HS is 1.8 / 0.8 (was 1.7 / 0.8).
- Where: `plots/scripts/ethanol_use_table.py` (values from `compute_ethanol_balance` in `ETHANOL_Macro.py`, needs `PC`).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Ethylene balance, sequestered vs. emitted, diesel and no diesel side by side (new figure)
- What: new `ethylene_balance_sequestered_vs_emitted_diesel_and_nodiesel` (.png/.pdf + `_values.csv`): two panels with
  shared case labels, x-axis range and legend; with ethanol-to-diesel on the left, without on the right (16 bars).
  Production only: the demand bars are left out (demand is 2.515 EJ in every case) and the x-axis starts at 0.
- Why: user request, to compare the two figures directly.
- Where: `plots/scripts/ethylene_balance_pairs.py --compare sequestration_both`.
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only; the single-panel figures are unchanged.

## 2026-12-18: Ethylene balance, sequestered vs. emitted, no ethanol-to-diesel (new figure)
- What: new `ethylene_balance_sequestered_vs_emitted_nodiesel` (.png/.pdf + `_values.csv`): same as
  `ethylene_balance_sequestered_vs_emitted`, for the `..._{sequestration,nosequestration}_noethanoldiesel` cases.
- Why: user request, to see the same comparison when ethanol can't be upgraded to diesel.
- Where: `plots/scripts/ethylene_balance_pairs.py --compare sequestration_nodiesel`.
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: H2 balance, sequestered vs. emitted (new figure)
- What: new `h2_balance_sequestered_vs_emitted` (.png/.pdf + `_values.csv`): the H2 balance for the same 8 cases and
  layout as `ethylene_balance_sequestered_vs_emitted`.
- Why: user request, to show the H2 side of the same comparison.
- Where: `plots/scripts/h2_balance_pairs.py` (table, colors and labels come from `H2_Macro.py`, so it needs `PC`).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Ethylene balance, sequestered vs. emitted (new figure)
- What: new `ethylene_balance_sequestered_vs_emitted` (.png/.pdf + `_values.csv`): the ethylene balance for the 4 B/S
  baseline cases, each as a pair of bars: ethylene carbon sequestered (`..._sequestration`, ethylene `emission_rate` 0)
  vs emitted (`..._nosequestration`, 3.143 t CO2/t). Same layout as `ethylene_balance_diesel_vs_nodiesel`.
- Why: user request, to compare the two case sets in one chart.
- Where: `plots/scripts/ethylene_balance_pairs.py --compare sequestration` (renamed from `ethylene_balance_diesel_pairs.py`
  the same day; the default `--compare diesel` gives the diesel figure, values unchanged).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Ethanol balance, corn vs. no corn (new figure)
- What: new `ethanol_balance_corn_vs_nocorn` (.png/.pdf + `_values.csv`): the ethanol balance for the 4 B/S ethylene
  sequestration cases, each as a pair of bars (baseline case 4 vs `no_corn` case 1), laid out like
  `ethylene_balance_diesel_vs_nodiesel`. The existing-capacity line is drawn on the corn bars only, because the
  no-corn cases have no existing dry mills. DryMill Retirement is computed but is 0 in all 8 cases.
- Why: user request, to compare the two case sets in one chart.
- Where: `plots/scripts/ethanol_balance_corn_pairs.py` (table, colors and labels come from `ETHANOL_Macro.py`, so it needs `PC`).
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-18: Ethylene balance, diesel vs. no diesel (new figure)
- What: new `ethylene_balance_diesel_vs_nodiesel` (.png/.pdf + `_values.csv`): the ethylene balance for the 4 B/S
  sequestration cases, each as a pair of bars (with / without `Ethanol_to_Diesel`), with a gap between pairs.
  Same colors, hatches, order, 1% legend rule and existing-capacity line as `ethylene_balance`.
- Why: user request, to compare the two case sets in one chart.
- Where: `plots/scripts/ethylene_balance_pairs.py`. The styles are copied from `ETHYLENE_Macro.py`, so it runs
  without the `PC` folder; keep the two in sync if the ethylene colors change.
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/figures/` only.

## 2026-12-17: Local results_002 model outputs deleted
- What: removed the 30 `<case>/results_002/` folders under `macro/12_12_SCENARIO_26w/` (~11 GB) to free disk space. Case inputs, results_001, results_corrected and the figures in `plots/12_12_SCENARIO_26w/results_002/` are kept.
- Why: disk was 99% full.
- Cases/figures regenerated: none; the results_002 figures can no longer be rebuilt locally.

## 2026-12-17: New folders ethylene_bs_matrix_nosequestration_noethanoldiesel and HB_HS_3_jet_diesel_gasoline_noethanoldiesel
- What: full plot sets (balance panels + summary, LF-by-fuel grid, by_zone/, lcoe/) for
  (a) the 4 B/S cases `4_XX_XX_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel` and
  (b) the single case `HB_HS/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline_noethanoldiesel` (one bar, `HB_HS`).
  Case 3 has ethylene `emission_rate` 0 (stored), so its captured-CO2 panel shows the fossil ethylene carbon.
- Why: new della runs without `Ethanol_to_Diesel`.
- Where: della `MacroEnergyExamples.jl_12_17` results_001, copied to local `results_corrected/`; Step 1 run on all 5;
  added to `step1_annual_flows.py` and `make_results_002.sh`. Build:
  `MACRO_RESULTS=results_corrected FOLDERS='(ethylene_bs_matrix_nosequestration_noethanoldiesel|HB_HS_3_jet_diesel_gasoline_noethanoldiesel)' ./make_results_002.sh`.
- Cases/figures regenerated: the 2 new folders in `12_12_SCENARIO_26w/results_corrected/` (all figures).

## 2026-12-17: Electricity price by zone (new figure)
- What: new `by_zone/price_by_zone_elec` 2x2 grid in every comparison folder, styled like
  `price_by_zone_h2`: time-weighted annual mean of the hourly `elec_<zone>` balance dual ($/MWh),
  one bar per zone (#d98c00), value labels, CO2 cap price per panel. Values also in `byzone_values.csv`
  (`figure=elec`, unit $/MWh).
- Why: user request, to compare zonal power prices across cases like the H2 price figure.
- Where: `plots/scripts/byzone_grid.py` (price section).
- Cases/figures regenerated: `by_zone/` in all 13 folders of `12_12_SCENARIO_26w/results_corrected/`
  (`MACRO_RESULTS=results_corrected ONLY=byzone ./make_results_002.sh`). results_002 not regenerated.

## 2026-12-17: New folder ethylene_bs_matrix_sequestration_noethanoldiesel
- What: the 4 B/S cases `4_XX_XX_CCfermflue_blend_ethylene_sequestration_noethanoldiesel` (same as
  `..._ethylene_sequestration` but with no `Ethanol_to_Diesel` in `ethanol_upgrade.json`) get a full plot folder.
- Where: della `MacroEnergyExamples.jl_12_17` results_001, copied to local `results_corrected/`; added to
  `step1_annual_flows.py` and `make_results_002.sh`.
- Cases/figures regenerated: `12_12_SCENARIO_26w/results_corrected/ethylene_bs_matrix_sequestration_noethanoldiesel/` (all figures).

## 2026-12-17: Existing steam-cracker capacity on ethylene-by-zone plots; storage/biomass grids moved to by_zone/
- What: every `ethylene_by_zone` figure now has a solid red tick per zone at existing steam-cracker
  ethylene capacity = ethane_consumption_edge `existing_capacity` (MWh/h) × `ethylene_production`
  (0.0486 t/MWh) × 8760 h (availability = 1), read from `<case>/assets/existing_steam_crackers.json`.
  US total ≈ 37.7 Mt/yr (TX 22.6, CEN 10.8, NCEN 2.2, SE 1.1, MIDAT 1.1). The x-axis span includes the tick.
  The value is also written to `byzone_values.csv` (`ethylene_existing_capacity`) and to
  `ethylene_by_zone_values.csv` (10_31). `co2_storage_by_zone`, `biomass_to_lf_by_zone` and
  `storage_biomass_values.csv` now go into each folder's `by_zone/` instead of the folder root.
- Why: shows how much production fits within existing crackers vs new capacity, and puts all by-zone figures together.
- Where: `existing_capacity()` in `10_31_SCENARIO_26w/ethylene_by_zone/ethylene_by_zone_grid.py` (used by
  `scripts/byzone_grid.py`); `--out $d/by_zone` for `storage_biomass_grid.py` in `12_12_SCENARIO_26w/make_results_002.sh`.
- Cases/figures regenerated: 12_12 results_corrected by_zone/ (all 12 folders); 10_31 ethylene_by_zone
  (seq + noseq). The 12_12 results_corrected storage/biomass files were moved, not regenerated. results_002 was not regenerated.

## 2026-12-17: H2 balance added to the energy balance summary
- What: a sixth balance panel, `h2_balance` (H2_Macro.py, unchanged), is now made with the other five
  and placed next to the CO2 emission balance in `summary_all_plots` and `all_balances_preview`
  (layout 2 + 2 + 2).
- Why: user request.
- Where: `plots/scripts/run_case_plots.py` (scripts list, preview rows), `build_summary.py` (panel list;
  H2 optional so older folders still build with 2 + 2 + 1), `make_results_002.sh` (rename h2_balance).
- Cases/figures regenerated: balance panels + summaries in all 10 folders of `results_corrected/`.
  The H2 balance closes (net < 0.01 EJ) in every case.

## 2026-12-17: CO2 storage and biomass-to-LF grids; biomass plots are cellulosic only
- What: (1) new 2x2 figures `co2_storage_by_zone` (CO2 stored vs. zone storage cap, % used) and
  `biomass_to_lf_by_zone` (cellulosic biomass used by zone, stacked by LF route / cellulosic ethanol /
  other, over the available amount; label = % going to LF) in each comparison folder. (2) `biomass_by_zone`
  now excludes corn: used and available cover only agri/herb/wood, and the caps come from the cellulosic
  supply nodes in nodes.json.
- Why: user asked for CO2 storage utilization and biomass allocated to LF in the array style, and said
  corn should not count as biomass used or toward the cap.
- Where: new `plots/scripts/storage_biomass_grid.py`; `byzone_grid.py` (biomass section);
  `make_results_002.sh` (`grids` step; `ONLY=grids` replaces `ONLY=lffuel`).
- Cases/figures regenerated: the 2 new figures + `by_zone/` in all 10 folders of `results_corrected/`.

## 2026-12-17: LF balance split by fuel, 2x2 grid (results_corrected)
- What: new figure `lf_by_fuel_grid.(png|pdf)` + `lf_by_fuel_grid_values.csv` in each comparison
  folder. It is a 2x2 grid, one panel per case, with one bar each for gasoline, diesel and jet fuel
  (supply +, demand −), using LF_Macro.py categories and colors. Demand legend entries are relabelled
  "Demand (diesel, jet fuel)" and "Gasoline demand (pre-blend)" for this figure only. Each panel
  notes the ethanol blended into gasoline.
- Why: user asked for the LF production of the 4 cases split by gasoline, diesel and jet fuel.
- Where: new `plots/scripts/lf_by_fuel_grid.py`; `12_12_SCENARIO_26w/make_results_002.sh` runs it
  after the balance panels (now `ONLY=grids`, see entry above). Every fuel balances (net < 0.01 EJ)
  in all cases.
- Cases/figures regenerated: all 10 folders in `12_12_SCENARIO_26w/results_corrected/` (new figure only).
  `ethylene_1.5x_HB_HS` and `ethylene_1.5x_LB_nosequestration` are still in the build script but are
  not in results_corrected, so they were not built.

## 2026-12-17: No-corn nosequestration matrices completed with LB cases (results_corrected)
- What: `no_corn_bs_matrix_nosequestration` and `no_corn_1.5x_bs_matrix_nosequestration` now have
  all four B/S cases (LB-HS, LB-LS added); "(LB cases not run)" dropped from subtitles. Summary,
  by-zone grids and LCOE regenerated in both.
- Why: the 4 LB no-corn nosequestration runs (1x and 1.5x) finished on della
  (MacroEnergyExamples.jl_12_16a results_001) and were downloaded as `results_corrected`.
- Where: `12_12_SCENARIO_26w/make_results_002.sh` (LB cases replace `NONE`; folder names updated to
  the renamed `ethylene_bs_matrix_*` / `no_corn_bs_matrix_*`). Step 1 run on the 4 new cases.
  Build: `MACRO_RESULTS=results_corrected FOLDERS='no_corn*bs_matrix_nosequestration' ./make_results_002.sh`.
- Cases/figures regenerated: the 2 folders above in `12_12_SCENARIO_26w/results_corrected/`.

## 2026-12-16: Full 1.5x ethylene B/S matrices (results_corrected)
- What: `ethylene_1.5x_bs_matrix_sequestration` and `_nosequestration` now have all four B/S cases;
  new `no_corn_1.5x_bs_matrix_sequestration` (4 cases) and `no_corn_1.5x_bs_matrix_nosequestration`
  (HB-HS, HB-LS; LB not run). Summary, by-zone grids and LCOE in each.
- Why: user asked for the full 1.5x matrices. 10 new 1.5x runs (della MacroEnergyExamples.jl_12_16
  results_001) were downloaded locally as `results_corrected`; the user renamed results_003 ->
  `results_corrected` (macro and plots folders).
- Where: `12_12_SCENARIO_26w/make_results_002.sh`; build with `MACRO_RESULTS=results_corrected`.
- Cases/figures regenerated: the 4 folders above in `12_12_SCENARIO_26w/results_corrected/`.

## 2026-12-14: 1.5x ethylene demand folders (results_003)
- What: three new comparison folders in `12_12_SCENARIO_26w/results_003/`:
  `ethylene_1.5x_HB_HS` (seq/noseq x 1x/1.5x), `ethylene_1.5x_bs_matrix_nosequestration`
  (HB-LS not run), `ethylene_1.5x_LB_nosequestration` (LB-HS/LB-LS x 1x/1.5x). Each has the
  summary, by-zone grids and LCOE plots.
- Why: user asked for 1.5x ethylene case plots. Only 4 1.5x cases exist (HB-HS seq + noseq,
  LB-HS noseq, LB-LS noseq), all OPTIMAL on della 12_13 (downloaded results_002 -> local results_003).
- Where: `make_results_002.sh` (new `make` calls; `FOLDERS=<glob>` env to build only matching folders).
- Cases/figures regenerated: the 3 new folders only.

## 2026-12-14: No ethylene product carbon in nosequestration captured-CO2 panels
- What: every "nosequestration" comparison folder now shows no ethylene-carbon segments in the
  captured CO2 balance, for all cases. That includes cases 1-3 (blend, + jet, + diesel/gasoline),
  whose runs have ethylene_end_use emission_rate 0 and so previously counted as stored.
- Why: ethylene carbon in those comparisons is not actually captured.
- Where: `CO2_Capture_Macro.py` `ethylene_embodied_co2_mt()` returns (0, 0) when env
  `CO2_ETHYLENE_NOT_STORED=1`; `make_results_002.sh` sets it for folders matching `*nosequestration*`.
  Real capture flows (Ethylene CCS (crackers), Syn. Ethylene feedstock use) are unchanged.
- Cases/figures regenerated: balance panels + summaries in results_002 and results_003 (all 6 folders).

## 2026-12-14: Ethylene balance: bio-ethylene stacked left of synthetic
- What: in `desired_order`, "Dehydration NGfuel" and "Dehydration H2fuel" now come before
  "MS+MTO" and "MS+MTO+CC90", so ethanol-dehydration bars sit to the left of the
  synthetic ones (and come first in the legend). Crackers are unchanged and stay leftmost.
- Why: user request.
- Where: `Macro Plots Codes/ETHYLENE_Macro.py`, `ETHYLENE_Macro_byZone.py`.
- Cases/figures regenerated: balance + summary and by_zone in `plots/12_12_SCENARIO_26w/results_00{2,3}/`.

## 2026-12-14: Ethylene product carbon: stored only when actually stored; end-use emission split out
- What: (1) Captured CO2: the hatched "Ethylene carbon: biogenic / fossil" segments now
  show only the stored part, i.e. embodied product carbon minus the run's
  `Global_Ethylene_Use_co2_edge` emission. Nosequestration cases (ethylene_end_use
  emission_rate 22/7) show none; sequestration cases (rate 0) are unchanged. This
  reverses the 2026-12-02 "always show, nosequestration included" rule, at the user's
  request. (2) CO2 emission balance: `Global_Ethylene_Use_co2_edge` is its own category,
  "Ethylene carbon: emitted at end use" (#a33c00). The rest of the old "Ethylene"
  category is now labelled "Ethylene Process". In the summary table the end-use part
  counts as combustion.
- Why: in nosequestration cases the captured-CO2 panel showed ethylene carbon as stored
  even though the model emits it (157 Mt in HB-HS 4 noseq).
- Note: cases 1-3 (blend, +jet, +diesel/gasoline) have ethylene_end_use emission_rate 0,
  so their ethylene carbon is treated as sequestered, including in the
  `tech_options_*_nosequestration` comparison.
- Where: `Macro Plots Codes/CO2_Capture_Macro.py` (`ethylene_embodied_co2_mt`),
  `CO2_Emission_Macro.py` (desired_order, colors, names, `map_macro_direct_co2_category`, `_COMBUSTION`).
- Cases/figures regenerated: balance + summary in `plots/12_12_SCENARIO_26w/results_00{2,3}/<6 folders>/`.

## 2026-12-14: Removed the old top-level 12_12 figure folders
- What: deleted `plots/12_12_SCENARIO_26w/{hbhs_technology_options, bs_matrix_ethylene_*, bs_matrix_no_corn_*}`.
  They were built from local results_001, which is byte-identical to results_002
  (same della runs) and has the synthetic ethylene VOM bug. `results_002/` was
  rebuilt with the current styling, as the pre-fix comparison. `results_003/` (fixed)
  is the current set. The committed versions are still in git history.
- Where: `plots/12_12_SCENARIO_26w/`. `make_summaries.sh` still writes to the old
  top-level folder names if run.

## 2026-12-14: 12_12 results_003 figure set (reruns with the synthetic ethylene VOM fix)
- What: the same six folders as results_002 (balance + summary, by_zone, lcoe),
  built from the della reruns with MacroEnergy-Abbie.jl-12-13b (commit 1cd370bf,
  syntheticethylene.jl fix). On della these were written to `results_002`;
  locally they are in `results_003`. Every case was checked: synthetic-ethylene
  VariableOM in costs_by_type.csv equals VOM × CO2-captured flow, so there is no
  3-edge leak any more.
- Where: `MACRO_RESULTS=results_003 step1_annual_flows.py`, then
  `MACRO_RESULTS=results_003 ./make_results_002.sh` (writes to
  `plots/12_12_SCENARIO_26w/results_003/`). Downloads used
  `scratchpad/sync_r003.sh` (della results_002 -> local results_003).
- Cases/figures regenerated: all of `plots/12_12_SCENARIO_26w/results_003/<6 folders>/`.

## 2026-12-13: Captured CO2: synthetic ethylene split from Ethylene CCS; Bio Ethanol CCS 86 restyled
- What: (1) In the captured-CO2 balance, Ethylene-sector edges whose tech id starts
  with `S-` (MS+MTO: `S-H2in`, `S-CC90-H2in`) are now the new category "Synthetic
  Ethylene" (label "Syn. Ethylene", color #9b59b6, the same as MS+MTO in the
  ethylene balance). The rest (steam crackers with CC, `F-CC90-...`) stay "Ethylene
  CCS", now labelled "Ethylene CCS (crackers)". Both always appear in the legend
  when present. (2) In the ethanol balance and by-zone template, `Bio_Ethanol_CCS_86`
  is labelled "Bio Ethanol CCS 86" and its color changed from #8b6500 (brown) to
  #e89b1a (golden orange).
- Why: before this, "Ethylene CCS" mixed cracker capture (+) with MS+MTO's
  captured-CO2 feedstock (−). In LS cases nearly all of it was synthetic ethylene.
  The color/label change was a user request.
- Where: `Macro Plots Codes/CO2_Capture_Macro.py` (desired_order, colors, names,
  `map_macro_captured_co2_category`, legend), `ETHANOL_Macro.py`,
  `ETHANOL_Macro_byZone.py`.
- Cases/figures regenerated: balance + summary and by_zone in
  `plots/12_12_SCENARIO_26w/results_002/<6 folders>/`. The results_001 and 10_31
  figures were not redone.

## 2026-12-13: Ethanol balance: capacity line labelled "Existing Capacity 2025"
- Update: the label is now "Existing Capacity 2025" (user request, same day).
- What: the red dashed line's legend label changed from "90% Existing Capacity"
  to "Existing Capacity". The line itself is unchanged: it is still drawn at
  0.9 × nameplate existing dry-mill capacity (DRYMILL_AVAILABILITY), which is the
  most the existing mills can produce. The by-zone grids keep their own
  "90% existing dry-mill capacity" tick label.
- Why: user request.
- Where: `Python Codes/Macro Plots Codes/ETHANOL_Macro.py` (axvline label + legend lookup).
  `make_results_002.sh` gains `ONLY=balance`.
- Cases/figures regenerated: balance panels + summary_all_plots in
  `plots/12_12_SCENARIO_26w/results_002/<6 folders>/`. The results_001 folders in
  `plots/12_12_SCENARIO_26w/` and the 10_31 summaries still have the old label.

## 2026-12-13: Ethylene LCOE: synthetic (MS+MTO) VOM now per t-ethylene
- What: `synthetic_rows()` divides `variable_om_cost` by `ethylene_production`,
  like every other synthetic term. All `synthetic_ethylene.json` values are per
  t-CO2 captured. Before this fix the VOM was used as if it were per t-ethylene,
  so the MS+MTO credit showed as about -$43/t-ethylene instead of -$378/t (about
  -$6.7/GJ too high a cost). The script shows the intended value. The model runs
  (results_001 and results_002, della MacroEnergy without the
  syntheticethylene.jl fix) apply about 1.27x that (about -$480/t), because the
  VOM leaks onto the natgas and ethylene edges. This was confirmed against
  `costs_by_type.csv`.
- Why: the user pointed out that the JSON values are normalized per t-CO2 captured.
- Where: `Python Codes/lcoe/ethylene/c_ethylene_lcoe_plot.py` (docstring and `synthetic_rows`).
- Cases/figures regenerated: every `*_ethylene_lcoe.*` in
  `plots/12_12_SCENARIO_26w/bs_matrix_ethylene_*` (results_001) and
  `plots/12_12_SCENARIO_26w/results_002/*/lcoe/`. The 10_31 ethylene LCOE
  figures were not regenerated.

## 2026-12-13: 12_12 results_002 figure set; results resolver picks newest run
- What: (1) The results-folder resolvers now use `$MACRO_RESULTS` if set, else
  the newest `<case>/results_NNN/results`, else `<case>/<case>/results`. Before,
  they always used results_001 first. (2) `step1_annual_flows.py` uses the same
  resolver. (3) New `plots/scripts/byzone_grid.py`: generic 2x2 by-zone grids
  (ethylene, ethanol with DryMill Retirement, LF, biomass, CO2 storage price,
  H2 price) for any 4 cases. It reuses the data functions of the 10_31 by-zone
  scripts. (4) New driver `plots/12_12_SCENARIO_26w/make_results_002.sh`.
- Why: the 12_12 cases were rerun on della (MacroEnergyExamples.jl_12_13) and
  downloaded as `results_002`. The user wanted balance, by-zone and LCOE plots
  for six comparisons.
- Where: `plots/scripts/run_case_plots.py` (`_results_rel`);
  `Python Codes/lcoe/liquid_fuels/c_lf_lcoe_by_fuel_plot.py` and
  `ethanol_levers_analysis/biomass_utilization.py` (`find_results_dir`);
  `plots/12_12_SCENARIO_26w/step1_annual_flows.py`; `plots/scripts/byzone_grid.py`;
  `plots/12_12_SCENARIO_26w/make_results_002.sh`.
- Cases/figures regenerated: Step 1 on the 17 results_002 cases; all figures in
  `plots/12_12_SCENARIO_26w/results_002/<6 folders>/`. The results_001 figures in
  `plots/12_12_SCENARIO_26w/<folder>/` are untouched. To rebuild them, run with
  `MACRO_RESULTS=results_001`.
- Also: `lcoe/ethanol/c_ethanol_lcoe_plot.py` `drymill_rows()` now returns no
  rows when the case has no `existing_drymill.json` (no-corn cases), instead of
  crashing. The driver runs the LF LCOE only on cases with
  `assets/ethanol_upgrade.json`, so case 1 (blend only) gets no LF LCOE figure.
  `ONLY=byzone ./make_results_002.sh` rebuilds just the by-zone grids.

## 2026-12-13: Ethanol production by zone, 10_31 no-corn B/S grid (new figures)
- What: `ethanol_lf_by_zone_grid.py` gains `--set {baseline,no_corn}` and
  `--fuels ethanol,lf`. no_corn reads
  `no_corn/XX_XX/1_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene_no_corn[_nosequestration]`.
  Cases that weren't run (LB-HS and LB-LS nosequestration) get a "case not
  run" panel. Panels with zero output say so. If there is no
  existing_drymill.json, there is no DryMill Retirement and no 90% tick.
  Output files get a `no_corn_` prefix.
- Why: the user wanted ethanol by zone for the no-corn B/S matrix.
- Where: `plots/10_31_SCENARIO_26w/ethanol_lf_by_zone/ethanol_lf_by_zone_grid.py`.
  Baseline output was checked as unchanged (values CSV is byte-identical).
- Cases/figures regenerated: `no_corn_ethanol_by_zone_{sequestration,nosequestration}.(png|pdf)`,
  `no_corn_ethanol_lf_by_zone_values.csv`.

## 2026-12-13: Biomass utilization by zone, 10_31 B/S grid, seq vs noseq (new figure)
- What: 2x2 B/S grid per variant (1c `..._ethylene` / `..._nosequestration`).
  Each zone shows a gray bar for total available (supply caps x 8760 h, all
  feedstocks) with used biomass stacked by feedstock (corn #e6b422, agri
  #5a9e3a, herb #a6d96a, wood #8c5a2b) and a % used label. Each panel's total
  (used of available) is at its top right. Numbers come from
  `utilization()` in `ethanol_levers_analysis/biomass_utilization.py`
  (imported, so the Step 1 cross-check runs). One x-axis is shared across both
  figures.
- Why: the user wanted zonal biomass use across the B/S matrix, with and
  without ethylene carbon sequestration.
- Where: `plots/10_31_SCENARIO_26w/biomass_by_zone/biomass_by_zone_grid.py`.
- Cases/figures regenerated: `biomass_by_zone_{sequestration,nosequestration}.(png|pdf)`,
  `biomass_by_zone_values.csv`.

## 2026-12-13: Ethanol + LF production by zone, 10_31 B/S grid, seq vs noseq (new figures)
- What: 2x2 B/S grids of zonal ethanol and liquid-fuel production, one figure
  per fuel per variant (1c `..._ethylene` vs `..._ethylene_nosequestration`).
  Categories, colors, hatches and labels are read from `ETHANOL_Macro_byZone.py`
  and `LF_Macro_byZone.py`.
  - Ethanol: production (+), with dehydration to ethylene and ethanol
    upgrading shown as consumption (−). It carries the **per-zone DryMill
    Retirement** segment = 90% x (zone existing − zone deployed DryMill_*
    biomass_consumption capacity from capacity.csv) x the existing_drymill.json
    ethanol_production ratio x 8760, floored at 0 (it is 0 in all 8 cases;
    everything is retrofitted). There is a red dotted tick at 90% of each
    zone's existing dry-mill capacity. "Ethylene" is relabeled "Dehydration to
    ethylene (consumption)".
  - LF: fossil supply is one global node, so its total is printed on each
    panel. All five ethanol-upgrading routes are merged by zone; the template
    left out Gasoline+Diesel.
  - Routes under 0.005 EJ in every panel are left out. Each fuel shares one
    x-axis across both variants.
- Why: the user wanted to compare where ethanol and LF are produced across the
  B/S matrix, with and without ethylene carbon sequestration.
- Where: `plots/10_31_SCENARIO_26w/ethanol_lf_by_zone/ethanol_lf_by_zone_grid.py`.
- Cases/figures regenerated: `{ethanol,lf}_by_zone_{sequestration,nosequestration}.(png|pdf)`,
  `ethanol_lf_by_zone_values.csv`.

## 2026-12-13: CO2 storage and H2 price by zone, 10_31 B/S grid, seq vs noseq (new figure)
- What: two 2x2 B/S grids, one for CO2 storage price (-co2_captured_<zone> dual,
  $/t) and one for H2 price (h2_<zone> dual x 33.33/1000, $/kg LHV). Each zone
  gets paired bars, sequestration (#1a4f80) vs nosequestration (#9cc3e6). Prices
  are time-weighted annual means, as in `co2_price_storage_compare.py`. The CO2
  cap price (seq / noseq) is shown at the top right of each panel. A
  side-by-side summary is built with PIL. Grid fonts follow the 1.9x rule.
- Why: the user wanted zonal CO2 storage and H2 prices across the B/S matrix,
  with and without ethylene carbon sequestration.
- Where: `plots/10_31_SCENARIO_26w/co2_storage_h2_price_by_zone/price_by_zone_grid.py`.
- Cases/figures regenerated: `price_by_zone_{co2_storage,h2,summary}.(png|pdf)`,
  `price_by_zone_values.csv` (also has $/MWh H2 and the cap price).

## 2026-12-13: Ethylene production by zone, 10_31 B/S grid (new figure)
- What: new 2x2 B/S grid (HB-HS, HB-LS, LB-HS, LB-LS) of ethylene production by
  zone, with horizontal bars stacked by route, in EJ/yr. One figure for
  `1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene` (sequestration:
  ethylene end-use emission_rate 0) and one for `..._nosequestration` (3.14 t
  CO2/t). Both figures share one x-axis. Categories, colors and hatches are
  read from `ETHYLENE_Macro_byZone.py`. Routes under 0.005 EJ in every panel
  are left out (printed when the script runs). The legend is the union across
  both figures. Grid fonts follow the 1.9x rule.
- Why: the user wanted to see where ethylene is made in each B/S case, and
  whether sequestration changes it.
- Where: `plots/10_31_SCENARIO_26w/ethylene_by_zone/ethylene_by_zone_grid.py`.
- Cases/figures regenerated: `ethylene_by_zone_{sequestration,nosequestration}.(png|pdf)`,
  `ethylene_by_zone_values.csv`.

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
