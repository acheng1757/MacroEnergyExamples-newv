#!/bin/zsh
# Build the five 12_12 summary energy balance figures into plots/12_12_SCENARIO_26w/<folder>/
set -u
PY=~/miniconda3/bin/python
RUN=${0:A:h}/../scripts
R=12_12_SCENARIO_26w
OUT=/Users/abbie/MacroEnergyExamples.jl/plots/12_12_SCENARIO_26w

make() {  # folder title subtitle case1 label1 [case2 label2 ...]
  local folder=$1 title=$2 sub=$3; shift 3
  local d=$OUT/$folder first=${${1:t}}
  mkdir -p $d
  echo "=== $folder"
  (cd $RUN && $PY run_case_plots.py "$@" --out $d) || return 1
  for n in ethanol_balance ethylene_balance captured_co2_balance co2_emission_balance; do
    for e in png pdf; do mv $d/${first}_$n.$e $d/$n.$e; done
  done
  for e in png pdf; do mv $d/${first}_lf_balance.$e $d/liquid_fuels_balance.$e; done
  $PY $RUN/build_summary.py $d "$title" "$sub"
}

B=$R/baseline; N=$R/no_corn
make hbhs_technology_options "Baseline HB-HS: technology options" \
  "{1,2,3,4}_HB_HS_CCfermflue_blend[_jet][_diesel_gasoline][_ethylene_sequestration]" \
  $B/HB_HS/1_HB_HS_CCfermflue_blend "Blend" \
  $B/HB_HS/2_HB_HS_CCfermflue_blend_jet "+ Jet" \
  $B/HB_HS/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline "+ Diesel + Gasoline" \
  $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_sequestration "+ Ethylene"

for s in sequestration nosequestration; do
  [[ $s == sequestration ]] && t="" || t=", no ethylene sequestration"
  make bs_matrix_ethylene_$s "Baseline: biomass / storage cases$t" "4_XX_XX_CCfermflue_blend_ethylene_$s" \
    $B/HB_HS/4_HB_HS_CCfermflue_blend_ethylene_$s HB-HS $B/HB_LS/4_HB_LS_CCfermflue_blend_ethylene_$s HB-LS \
    $B/LB_HS/4_LB_HS_CCfermflue_blend_ethylene_$s LB-HS $B/LB_LS/4_LB_LS_CCfermflue_blend_ethylene_$s LB-LS
done

make bs_matrix_no_corn_sequestration "No corn: biomass / storage cases" "1_XX_XX_CCfermflue_ethylene_nocorn_sequestration" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_sequestration HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_sequestration HB-LS \
  $N/LB_HS/1_LB_HS_CCfermflue_ethylene_nocorn_sequestration LB-HS $N/LB_LS/1_LB_LS_CCfermflue_ethylene_nocorn_sequestration LB-LS

make bs_matrix_no_corn_nosequestration "No corn: biomass / storage cases, no ethylene sequestration" \
  "1_XX_XX_CCfermflue_ethylene_nocorn_nosequestration (LB cases not run)" \
  $N/HB_HS/1_HB_HS_CCfermflue_ethylene_nocorn_nosequestration HB-HS $N/HB_LS/1_HB_LS_CCfermflue_ethylene_nocorn_nosequestration HB-LS
echo ALL DONE
