"""Run Step 1 (annual flows) on the 12_12 cases used by the summary plots."""
import os, sys, time
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
R = "12_12_SCENARIO_26w"
CASES = [
    "baseline/HB_HS/1_HB_HS_CCfermflue_blend",
    "baseline/HB_HS/2_HB_HS_CCfermflue_blend_jet",
    "baseline/HB_HS/3_HB_HS_CCfermflue_blend_jet_diesel_gasoline",
] + [f"baseline/{bs}/4_{bs}_CCfermflue_blend_ethylene_{s}"
     for s in ("sequestration", "nosequestration") for bs in ("HB_HS", "HB_LS", "LB_HS", "LB_LS")] \
  + [f"no_corn/{bs}/1_{bs}_CCfermflue_ethylene_nocorn_sequestration" for bs in ("HB_HS", "HB_LS", "LB_HS", "LB_LS")] \
  + [f"no_corn/{bs}/1_{bs}_CCfermflue_ethylene_nocorn_nosequestration" for bs in ("HB_HS", "HB_LS")]

scen = [(os.path.basename(c), f"{R}/{c}/results_001/results", "system") for c in CASES]
src = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
mk = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
assert src.count(mk) == 1
src = src.replace(mk, f"_scenarios_baseline = {scen!r}\n_scenarios_fixed_om = []\n_scenarios_corn_price = []\n" + mk, 1)
src = src[:src.index("all_scenario_tables = []")]
g = {"__name__": "step1", "__file__": f"{PC}/Step_1.py"}
sys.path.insert(0, PC)
exec(compile(src, "Step_1", "exec"), g)
for _, path, _ in scen:
    t = time.time()
    g["process_macro_scenario"](path)
    print(f"DONE {path}  ({time.time() - t:.0f}s)", flush=True)
print("ALL DONE")
