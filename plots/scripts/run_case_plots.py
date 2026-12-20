"""Run the six Macro balance plot scripts (ethanol, ethylene, LF, captured CO2, CO2 emission, H2) for one or more cases.

Usage:
  python3 run_case_plots.py <case_rel> <label> [<case_rel2> <label2> ...] [--out DIR] [--tag TAG]
                             [--title T [--sub S]] [--rows-only]
  case_rel is relative to macro/ (e.g. 10_31_SCENARIO_26w/baseline/HB_HS/<case>).
Default output: <first case>/plots/. Each case becomes one bar; a combined
preview PNG (all six plots) is written too. With --title, also writes the two three-panel rows
summary_row_fuels and summary_row_co2_h2 (summary_rows.py); --rows-only writes just those two.
"""
import sys, os, types, traceback
PC = "/Users/abbie/Desktop/Dolphyn_to_Macro/Dolphyn vs. Macro/Python Codes"
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Arial"
wb = types.ModuleType("webbrowser"); wb.open = lambda *a, **k: None; sys.modules["webbrowser"] = wb

args = sys.argv[1:]
def _pop(flag, default):
    if flag in args:
        i = args.index(flag); v = args[i + 1]; del args[i:i + 2]; return v
    return default
MB = "/Users/abbie/MacroEnergyExamples.jl/macro"
outdir_arg = _pop("--out", None); tag = _pop("--tag", "")
row_title = _pop("--title", None); row_sub = _pop("--sub", "")
rows_only = "--rows-only" in args
if rows_only: args.remove("--rows-only")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summary_rows
captured = {}
pairs = list(zip(args[0::2], args[1::2]))          # [(case_rel, label), ...]
case = os.path.basename(pairs[0][0]) + (f"_{tag}" if tag else "")
outdir = outdir_arg or os.path.join(MB, pairs[0][0], "plots"); os.makedirs(outdir, exist_ok=True)
import tempfile
html_dir = os.path.join(tempfile.gettempdir(), "macro_plot_html")   # templates' interactive HTML goes here, not into plots/
os.makedirs(html_dir, exist_ok=True)

# Step_1 definitions only (no processing loop), scenario list overridden to this one case
s1 = open(f"{PC}/Step_1_Process_Macro_Flows_and_Balance_Demand.py").read()
mk = '_scenarios_baseline   = globals().get("_scenarios_baseline"'
def _results_rel(c):
    """Results folder of a case, relative to macro/: $MACRO_RESULTS (e.g. results_001) if set,
    else the newest <case>/results_NNN/results (della layout, 12_12 on), else <case>/<case>/results (10_31)."""
    import glob as _g
    pref = os.environ.get("MACRO_RESULTS")
    cands = ([f"{c}/{pref}/results"] if pref else []) + \
        [os.path.relpath(p, MB) + "/results" for p in sorted(_g.glob(os.path.join(MB, c, "results_[0-9][0-9][0-9]")), reverse=True)] + \
        [f"{c}/{os.path.basename(c)}/results"]
    for r in cands:
        if os.path.isdir(os.path.join(MB, r)):
            print("results:", r); return r
    raise FileNotFoundError(f"no results_NNN/results or <case>/results in {c}")
_scen = ", ".join(f'({l!r}, "{_results_rel(c)}", "system")' for c, l in pairs)
s1 = s1.replace(mk, f'_scenarios_baseline = [{_scen}]\n'
                    '_scenarios_fixed_om = []\n_scenarios_corn_price = []\n' + mk, 1)
s1 = s1[:s1.index("all_scenario_tables = []")]
m = types.ModuleType("Step_1_Process_Macro_Flows_and_Balance_Demand"); m.__file__ = f"{PC}/Step_1.py"
exec(compile(s1, "Step_1", "exec"), m.__dict__)
sys.modules[m.__name__] = m; sys.path.insert(0, PC)

def restyle_and_save(name):
    fig = plt.gcf(); ax = fig.axes[0]
    captured[name] = summary_rows.capture(ax)
    if rows_only: return
    ax.title.set_fontweight("bold")
    import matplotlib.ticker as _t
    ax.xaxis.set_major_locator(_t.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
    leg = ax.get_legend()
    if leg is not None:
        leg.set_frame_on(True); fr = leg.get_frame()
        fr.set_boxstyle("round,pad=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(outdir, f"{case}_{name}.{ext}"), dpi=300, bbox_inches="tight")
    print("saved", name)

scripts = [("ETHANOL_Macro.py", "ethanol_balance"), ("ETHYLENE_Macro.py", "ethylene_balance"),
           ("LF_Macro.py", "lf_balance"), ("CO2_Capture_Macro.py", "captured_co2_balance"),
           ("CO2_Emission_Macro.py", "co2_emission_balance"), ("H2_Macro.py", "h2_balance")]
for script, name in scripts:
    shown = []
    def _show(*a, _n=name, **k):
        if not shown: restyle_and_save(_n); shown.append(1)
    plt.show = _show
    g = {"__file__": os.path.join(html_dir, script), "__name__": "__main__"}
    try:
        exec(compile(open(f"{PC}/Macro Plots Codes/{script}").read(), script, "exec"), g)
    except Exception:
        print(f"!! {script} failed"); traceback.print_exc()
    plt.close("all")

if row_title:
    summary_rows.build(captured, outdir, row_title, row_sub)
if rows_only: sys.exit(0 if len(captured) == len(scripts) else 1)

# Combined preview of all six plots (rows of two)
from PIL import Image
order = [n for _, n in scripts]
ims = [Image.open(os.path.join(outdir, f"{case}_{n}.png")).convert("RGB") for n in order
       if os.path.exists(os.path.join(outdir, f"{case}_{n}.png"))]
W = 2000; ims = [i.resize((W // 2, int(i.height * (W // 2) / i.width))) for i in ims]
rows = [ims[i:i + 2] for i in range(0, len(ims), 2)]
H = sum(max(i.height for i in r) for r in rows)
sheet = Image.new("RGB", (W, H), "white"); y = 0
for r in rows:
    x = 0 if len(r) == 2 else W // 4
    for i in r: sheet.paste(i, (x, y)); x += W // 2
    y += max(i.height for i in r)
prev = os.path.join(outdir, f"all_balances_preview{('_' + tag) if tag else ''}.png")
sheet.save(prev); print("saved", prev)
