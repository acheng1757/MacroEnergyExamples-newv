#!/bin/zsh
# All 12_12 figures for the results_002 runs (della MacroEnergyExamples.jl_12_13), six comparison folders in
# plots/12_12_SCENARIO_26w/results_002/<folder>/:
#   energy balance panels + summary_all_plots     (run_case_plots.py, build_summary.py)
#   by-zone grids: ethylene, ethanol, LF, biomass, CO2 storage / H2 price   (byzone_grid.py)
#   lf_by_fuel_grid: LF balance split into gasoline / diesel / jet, 2x2   (lf_by_fuel_grid.py)
#   co2_storage_by_zone, biomass_to_lf_by_zone (cellulosic only), 2x2   (storage_biomass_grid.py)
#   lcoe/: LF LCOE by fuel, ethylene LCOE (ethylene cases), ethanol LCOE   (Python Codes/lcoe)
# Needs Step 1 on each case (step1_annual_flows.py). Results folder: $MACRO_RESULTS, else newest results_NNN.
set -u
export MACRO_RESULTS=${MACRO_RESULTS:-results_002}
PY=~/miniconda3/bin/python
RUN=${0:A:h}/../scripts
LC="/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes/lcoe"
MB=/Users/abbie/MacroEnergyExamples.jl/macro
OUT=/Users/abbie/MacroEnergyExamples.jl/plots/12_12_SCENARIO_26w/$MACRO_RESULTS
LOG=$OUT/logs; mkdir -p $LOG

make() {  # folder title subtitle case1 label1 [case2 label2 ...]   (case NONE = not run)
  local folder=$1 title=$2 sub=$3; shift 3
  [[ -n ${FOLDERS:-} && $folder != ${~FOLDERS} ]] && return  # FOLDERS='ethylene_1.5x*' -> only matching folders
  local d=$OUT/$folder; mkdir -p $d/lcoe
  echo "=== $folder"
  local -a run=() dirs=() eth=() lfd=()
  local first=""
  for c l in "$@"; do
    [[ $c == NONE ]] && continue
    run+=($c $l); dirs+=($MB/$c)
    [[ $c == *ethylene* ]] && eth+=($MB/$c)
    [[ -f $MB/$c/assets/ethanol_upgrade.json ]] && lfd+=($MB/$c)  # LF LCOE needs ethanol upgrading
    [[ -z $first ]] && first=${c:t}
  done
  grids() {  # 2x2 case grids: LF by fuel (folder root); CO2 storage + cellulosic biomass to LF by zone (by_zone/)
    $PY $RUN/lf_by_fuel_grid.py "$@" --out $d --title "$title" --sub "$sub" > $LOG/${folder}_lf_by_fuel.log 2>&1 \
      || echo "  LF by fuel FAILED (see log)"
    $PY $RUN/storage_biomass_grid.py "$@" --out $d/by_zone --title "$title" --sub "$sub" > $LOG/${folder}_storage_biomass.log 2>&1 \
      || echo "  CO2 storage / biomass-to-LF FAILED (see log)"
  }
  if [[ ${ONLY:-} == grids ]]; then  # ONLY=grids ./make_results_002.sh  -> just the case grids above
    grids "$@"; return
  fi
  if [[ ${ONLY:-} == byzone ]]; then  # ONLY=byzone ./make_results_002.sh  -> just the by-zone grids
    $PY $RUN/byzone_grid.py "$@" --out $d/by_zone --title "$title" --sub "$sub" > $LOG/${folder}_byzone.log 2>&1 \
      || echo "  by-zone FAILED (see log)"
    return
  fi
  # energy balance
  # nosequestration folders: no ethylene product carbon in the captured-CO2 panel
  [[ $folder == *nosequestration* ]] && export CO2_ETHYLENE_NOT_STORED=1 || export CO2_ETHYLENE_NOT_STORED=0
  if [[ ${ONLY:-} == rows ]]; then  # ONLY=rows ./make_results_002.sh  -> just summary_row_fuels + summary_row_co2_h2
    (cd $RUN && $PY run_case_plots.py "${run[@]}" --out $d --title "$title" --sub "$sub" --rows-only) > $LOG/${folder}_rows.log 2>&1 \
      || echo "  summary rows FAILED (see log)"
    return
  fi
  (cd $RUN && $PY run_case_plots.py "${run[@]}" --out $d --title "$title" --sub "$sub") > $LOG/${folder}_balance.log 2>&1 || echo "  balance FAILED (see log)"
  for n in ethanol_balance ethylene_balance captured_co2_balance co2_emission_balance h2_balance; do
    for e in png pdf; do [[ -f $d/${first}_$n.$e ]] && mv $d/${first}_$n.$e $d/$n.$e; done
  done
  for e in png pdf; do [[ -f $d/${first}_lf_balance.$e ]] && mv $d/${first}_lf_balance.$e $d/liquid_fuels_balance.$e; done
  $PY $RUN/build_summary.py $d "$title" "$sub" >> $LOG/${folder}_balance.log 2>&1 || echo "  summary FAILED"
  [[ ${ONLY:-} == balance ]] && return  # ONLY=balance ./make_results_002.sh  -> just balance panels + summary
  # 2x2 case grids: LF by fuel, CO2 storage, cellulosic biomass to LF
  grids "$@"
  # by zone
  $PY $RUN/byzone_grid.py "$@" --out $d/by_zone --title "$title" --sub "$sub" > $LOG/${folder}_byzone.log 2>&1 \
    || echo "  by-zone FAILED (see log)"
  # LCOE
  $PY "$LC/liquid_fuels/c_lf_lcoe_by_fuel_plot.py" "${lfd[@]}" --out $d/lcoe > $LOG/${folder}_lcoe_lf.log 2>&1 \
    || echo "  LF LCOE FAILED (see log)"
  $PY "$LC/ethanol/c_ethanol_lcoe_plot.py" "${dirs[@]}" --out $d/lcoe > $LOG/${folder}_lcoe_ethanol.log 2>&1 \
    || echo "  ethanol LCOE FAILED (see log)"
  if (( ${#eth} )); then
    $PY "$LC/ethylene/c_ethylene_lcoe_plot.py" "${eth[@]}" --out $d/lcoe > $LOG/${folder}_lcoe_ethylene.log 2>&1 \
      || echo "  ethylene LCOE FAILED (see log)"
  fi
}

R=12_12_SCENARIO_26w; B=$R/baseline; N=$R/no_corn
for s in sequestration nosequestration; do
  [[ $s == sequestration ]] && t="" || t=", no ethylene sequestration"
  make tech_options_HB_HS_$s "HB-HS technology options$t" \
    "1 blend, 2 + jet, 3 + diesel/gasoline, 4 + ethylene ($s)" \
    $B/HB_HS/1_HB_HS_CCfermflue_blend "Blend" \
    $B/HB_HS/2_HB_HS_CCfermflue_blend_jet "+ Jet" \
    $B/HB_HS/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline "+ Diesel + Gasoline" \
    $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_$s "+ Ethylene"

  make ethylene_bs_matrix_$s "Biomass / storage cases$t" "4_XX_XX_CCfermflue_blend_ethylene_$s" \
    $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_$s HB-HS $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_$s HB-LS \
    $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_$s LB-HS $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_$s LB-LS
done

make no_corn_bs_matrix_sequestration "No corn: biomass / storage cases" "1_XX_XX_CCfermflue_ethylene_nocorn_sequestration" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_sequestration HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_sequestration HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_sequestration LB-HS $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_sequestration LB-LS

make no_corn_bs_matrix_nosequestration "No corn: biomass / storage cases, no ethylene sequestration" \
  "1_XX_XX_CCfermflue_ethylene_nocorn_nosequestration" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_nosequestration HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_nosequestration HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_nosequestration LB-HS $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_nosequestration LB-LS

# 1.5x ethylene demand cases (della 12_13 + 12_16; local results_corrected). All 8 baseline 1.5x cases;
# no-corn 1.5x: 4 seq + 4 noseq (LB noseq from della 12_16a).
X=_1.5xethylene
make ethylene_1.5x_HB_HS "HB-HS: 1x vs 1.5x ethylene demand" "4_HB_HS_CCfermflue_blend_ethylene, sequestration and nosequestration" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_sequestration "Seq 1x" $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_sequestration$X "Seq 1.5x" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_nosequestration "No-seq 1x" $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_nosequestration$X "No-seq 1.5x"

for s in sequestration nosequestration; do
  [[ $s == sequestration ]] && t="" || t=", no ethylene sequestration"
  make ethylene_1.5x_bs_matrix_$s "Biomass / storage cases, 1.5x ethylene demand$t" \
    "4_XX_XX_CCfermflue_blend_ethylene_${s}_1.5xethylene" \
    $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_$s$X HB-HS $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_$s$X HB-LS \
    $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_$s$X LB-HS $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_$s$X LB-LS
done

make no_corn_1.5x_bs_matrix_sequestration "No corn: biomass / storage cases, 1.5x ethylene demand" \
  "1_XX_XX_CCfermflue_ethylene_nocorn_sequestration_1.5xethylene" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_sequestration$X HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_sequestration$X HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_sequestration$X LB-HS $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_sequestration$X LB-LS

make no_corn_1.5x_bs_matrix_nosequestration "No corn, 1.5x ethylene demand, no ethylene sequestration" \
  "1_XX_XX_CCfermflue_ethylene_nocorn_nosequestration_1.5xethylene" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_nosequestration$X HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_nosequestration$X HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_nosequestration$X LB-HS $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_nosequestration$X LB-LS

make ethylene_1.5x_LB_nosequestration "Low biomass: 1x vs 1.5x ethylene demand, no ethylene sequestration" \
  "4_LB_XX_CCfermflue_blend_ethylene_nosequestration" \
  $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_nosequestration "LB-HS 1x" $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_nosequestration$X "LB-HS 1.5x" \
  $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_nosequestration "LB-LS 1x" $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_nosequestration$X "LB-LS 1.5x"
# Ethylene sequestration cases without ethanol-to-diesel (della 12_17 results_001 -> local results_corrected)
make ethylene_bs_matrix_sequestration_noethanoldiesel "Biomass / storage cases, no ethanol-to-diesel" \
  "4_XX_XX_CCfermflue_blend_ethylene_sequestration_noethanoldiesel" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_sequestration_noethanoldiesel HB-HS \
  $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_sequestration_noethanoldiesel HB-LS \
  $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_sequestration_noethanoldiesel LB-HS \
  $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_sequestration_noethanoldiesel LB-LS
make ethylene_bs_matrix_nosequestration_noethanoldiesel "Biomass / storage cases, no ethylene sequestration, no ethanol-to-diesel" \
  "4_XX_XX_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel HB-HS \
  $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel HB-LS \
  $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel LB-HS \
  $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_nosequestration_noethanoldiesel LB-LS
# Single case: HB-HS case 3 (blend + jet + diesel/gasoline) without ethanol-to-diesel (della 12_17 results_001)
make HB_HS_3_jet_diesel_gasoline_noethanoldiesel "Baseline: HB-HS, + jet + diesel/gasoline, no ethanol-to-diesel" \
  "3_HB_HS_CCfermflue_blend_jet_diesel_gasoline_noethanoldiesel" \
  $B/HB_HS/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline_noethanoldiesel HB_HS
# Ethylene sequestration cases where existing dry mills can't be retrofitted with CC (della 12_20 results_001 -> local results_corrected)
make ethylene_bs_matrix_sequestration_nodrymillcc "Biomass / storage cases, no dry mill CC retrofits" \
  "4_XX_XX_CCfermflue_blend_ethylene_sequestration_nodrymillcc" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_sequestration_nodrymillcc HB-HS \
  $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_sequestration_nodrymillcc HB-LS \
  $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_sequestration_nodrymillcc LB-HS \
  $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_sequestration_nodrymillcc LB-LS
# No-corn ethylene sequestration cases with FT diesel-only selectivity: FT jet + gasoline yield moved to diesel
# (della 12_20a results_001 -> local results_corrected)
make no_corn_bs_matrix_sequestration_dieselnocoproduct "No corn: biomass / storage cases, FT diesel only (no jet/gasoline co-product)" \
  "1_XX_XX_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct HB-HS \
  $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct LB-HS \
  $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_sequestration_dieselnocoproduct LB-LS
echo ALL DONE
