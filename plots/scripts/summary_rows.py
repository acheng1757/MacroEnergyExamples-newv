"""Three-panel row versions of the summary energy balances, one row per figure:

  summary_row_fuels     ethanol | liquid fuels | ethylene
  summary_row_co2_h2    captured CO2 | CO2 emission | H2

Called by run_case_plots.py (needs --title; --rows-only skips the single panels). capture() copies the
bars, reference lines and legend entries of each template figure, so values, colors, hatches and labels are
the templates' own. build() redraws them in equal-width boxes: case names on the left panel only, and every legend
exactly as wide as its plot box (same font in all three; long labels wrap).
"""
import os
import textwrap
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ROWS = {"summary_row_fuels": ["ethanol_balance", "lf_balance", "ethylene_balance"],
        "summary_row_co2_h2": ["captured_co2_balance", "co2_emission_balance", "h2_balance"]}
TITLES = {"ethanol_balance": "Ethanol (EJ)", "lf_balance": "Liquid Fuels (EJ)", "ethylene_balance": "Ethylene (EJ)",
          "captured_co2_balance": "Captured CO$_2$ (Mt)", "co2_emission_balance": "CO$_2$ Emissions (Mt)",
          "h2_balance": "H$_2$ (EJ)"}
BOX_W, GAP = 4.7, 0.32                  # inches: plot box width, space between boxes
BAR_H, LEG_DROP = 0.52, 0.52            # inches: height per case, box bottom to legend top
FS_TICK, FS_TITLE, FS_SUP, FS_SUB = 16, 18, 22, 13
LEG_SIZES = [11, 10.5, 10]        # largest one that fits all three legends is used
WRAPS = [99, 26, 23, 20]                # label wrap widths tried at each size


def capture(ax):
    """Plain copy of one template axes: bars, dashed vertical lines, legend entries, case names."""
    bars = [dict(x=p.get_x(), y=p.get_y(), w=p.get_width(), h=p.get_height(), fc=p.get_facecolor(),
                 ec=p.get_edgecolor(), hatch=p.get_hatch(), lw=p.get_linewidth())
            for p in ax.patches if isinstance(p, Rectangle) and abs(p.get_width()) > 0]
    lines = [dict(x=l.get_xdata()[0], color=l.get_color(), lw=l.get_linewidth(), ls=l.get_linestyle())
             for l in ax.lines if len(set(l.get_xdata())) == 1]
    leg = ax.get_legend()
    entries = []
    for h, t in zip(leg.legend_handles, leg.get_texts()):
        if isinstance(h, Line2D):
            entries.append(dict(kind="line", label=t.get_text().strip(), color=h.get_color(), lw=h.get_linewidth(),
                                ls=h.get_linestyle()))
        else:
            entries.append(dict(kind="patch", label=t.get_text().strip(), fc=h.get_facecolor(), ec=h.get_edgecolor(),
                                hatch=h.get_hatch(), lw=h.get_linewidth()))
    return dict(bars=bars, lines=lines, entries=entries, names=[t.get_text() for t in ax.get_yticklabels()])


def _handles(entries, wrap):
    hs = []
    for e in entries:
        label = "\n".join(textwrap.wrap(e["label"], wrap, break_long_words=False))
        if e["kind"] == "line":
            hs.append(Line2D([], [], color=e["color"], lw=e["lw"], ls=e["ls"], label=label))
        else:
            hs.append(Patch(facecolor=e["fc"], edgecolor=e["ec"], hatch=e["hatch"], linewidth=e["lw"], label=label))
    return hs


def _legend(fig, ax, entries, size, wrap, ncol, expand):
    drop = LEG_DROP / (ax.get_position().height * fig.get_figheight())
    kw = dict(mode="expand", bbox_to_anchor=(0, -drop, 1, 0)) if expand else dict(bbox_to_anchor=(0, -drop))
    leg = ax.legend(handles=_handles(entries, wrap), loc="upper left", ncol=ncol, fontsize=size, borderaxespad=0,
                    handlelength=1.5, handletextpad=0.5, columnspacing=0.9, labelspacing=0.45, borderpad=0.5,
                    frameon=True, **kw)
    leg._legend_handle_box.align = "top"     # line up the column tops when a first label wraps
    fr = leg.get_frame()
    fr.set_boxstyle("round,pad=0,rounding_size=0.3"); fr.set_edgecolor("#4a4a4a"); fr.set_linewidth(1.0)
    return leg


def _fit(fig, axes, specs):
    """Largest common font at which every legend fits its box; per legend the wrap giving the shortest legend."""
    r = fig.canvas.get_renderer()
    for size in LEG_SIZES:
        picks = []
        for ax, s in zip(axes, specs):
            box = ax.get_window_extent(r).width
            ok = []
            for ncol in (2, 1):
                for wrap in WRAPS:
                    e = _legend(fig, ax, s["entries"], size, wrap, ncol, False).get_window_extent(r)
                    if e.width <= box:
                        ok.append((e.height, wrap, ncol))
            if not ok:
                break
            picks.append(min(ok, key=lambda o: (round(o[0]), -o[1])))
        else:
            return size, picks
    raise RuntimeError("legend labels do not fit the plot box; add a smaller size to LEG_SIZES")


def build(captured, outdir, title, sub=""):
    for name, keys in ROWS.items():
        if any(k not in captured for k in keys):
            print(f"!! {name} skipped, missing:", [k for k in keys if k not in captured]); continue
        specs = [captured[k] for k in keys]
        names = specs[0]["names"]
        assert all(s["names"] == names for s in specs), "panels have different cases"
        box_h = max(1.1, BAR_H * len(names) + 0.15)
        left, top, bottom = 2.6, 1.35, 4.5                       # generous; saving crops to the content
        W, H = left + 3 * BOX_W + 2 * GAP + 0.3, top + box_h + bottom
        fig = plt.figure(figsize=(W, H))
        axes = []
        for i, (k, s) in enumerate(zip(keys, specs)):
            ax = fig.add_axes([(left + i * (BOX_W + GAP)) / W, bottom / H, BOX_W / W, box_h / H]); axes.append(ax)
            for b in s["bars"]:
                ax.add_patch(Rectangle((b["x"], b["y"]), b["w"], b["h"], facecolor=b["fc"], edgecolor=b["ec"],
                                       hatch=b["hatch"], linewidth=b["lw"]))
            for l in s["lines"]:
                ax.axvline(l["x"], color=l["color"], lw=l["lw"], ls=l["ls"])
            xs = [v for b in s["bars"] for v in (b["x"], b["x"] + b["w"])] + [l["x"] for l in s["lines"]]
            pad = 0.05 * (max(xs) - min(xs))
            ax.set_xlim(min(xs) - pad, max(xs) + pad)
            ax.set_ylim(len(names) - 0.5, -0.5)
            ax.set_yticks(range(len(names)), names if i == 0 else [""] * len(names))
            ax.tick_params(axis="both", labelsize=FS_TICK)
            if i:
                ax.tick_params(axis="y", length=0)
            ax.xaxis.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
            ax.set_title(TITLES[k], fontsize=FS_TITLE, fontweight="bold", pad=8)
        fig.canvas.draw()
        size, picks = _fit(fig, axes, specs)
        for ax, s, (_, wrap, ncol) in zip(axes, specs, picks):
            _legend(fig, ax, s["entries"], size, wrap, ncol, True)
        fig.canvas.draw(); r = fig.canvas.get_renderer()
        for ax, k in zip(axes, keys):
            a, b = ax.get_window_extent(r), ax.get_legend().get_window_extent(r)
            assert b.x0 >= a.x0 - 2 and b.x1 <= a.x1 + 2, f"{k}: legend wider than its box"
        cx = (left + 1.5 * BOX_W + GAP) / W
        y0 = (bottom + box_h) / H
        fig.text(cx, y0 + 0.95 / H, title, ha="center", va="center", fontsize=FS_SUP, fontweight="bold")
        if sub:
            fig.text(cx, y0 + 0.62 / H, sub, ha="center", va="center", fontsize=FS_SUB, color="#444444")
        for ext in ("png", "pdf"):
            fig.savefig(os.path.join(outdir, f"{name}.{ext}"), dpi=300, bbox_inches="tight", pad_inches=0.12)
        plt.close(fig)
        print(f"saved {name}  (legend font {size}, columns {[p[2] for p in picks]}, wrap {[p[1] for p in picks]})")
