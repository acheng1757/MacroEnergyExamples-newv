"""Rebuild summary_all_plots.(png|pdf) from the panel PNGs in a plots folder."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]
title = sys.argv[2] if len(sys.argv) > 2 else "Baseline: biomass / storage cases"
sub = sys.argv[3] if len(sys.argv) > 3 else "1c_XX_XX_CCfermflue_blend_jet_diesel_gasoline_ethylene"
F = "/System/Library/Fonts/Supplemental/"
W, M = 4320, 120                      # canvas width, side margin
col_w = (W - 3 * M) // 2
panels = ["ethanol_balance.png", "ethylene_balance.png", "liquid_fuels_balance.png",
          "captured_co2_balance.png", "co2_emission_balance.png", "h2_balance.png"]
panels = [p for p in panels if p != "h2_balance.png" or os.path.exists(os.path.join(D, p))]  # H2 optional (older folders)
raw = [Image.open(os.path.join(D, p)).convert("RGB") for p in panels]
# One common scale for every panel (all saved at the same dpi), so text size is consistent.
rows_raw = [raw[i:i + 2] for i in range(0, len(raw), 2)]
widest_pair = max(sum(i.width for i in r) for r in rows_raw if len(r) == 2)
k = min(1.15, (W - 3 * M) / widest_pair)
ims = [im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) for im in raw]
head_h = 400
rows = [ims[i:i + 2] for i in range(0, len(ims), 2)]; gap = 80  # 2 + 2 + 2 (2 + 2 + 1 without H2)
H = head_h + sum(max(i.height for i in r) for r in rows) + gap * len(rows) + M
c = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(c)
ft = ImageFont.truetype(F + "Arial Bold.ttf", 110); fs = ImageFont.truetype(F + "Arial.ttf", 58)
d.text((W / 2, 160), title, font=ft, fill="black", anchor="mm")
d.text((W / 2, 285), sub, font=fs, fill="#444444", anchor="mm")
d.line([(M, 390), (W - M, 390)], fill="#222222", width=4)
y = head_h + gap // 2
for r in rows:
    h = max(i.height for i in r)
    if len(r) == 2:
        # Center each panel in its half, but keep it inside the margins: a panel
        # with a wide legend would otherwise be pushed off the canvas edge.
        a, b = r
        xa = max(M, W // 4 - a.width // 2)
        xb = max(xa + a.width + M, 3 * W // 4 - b.width // 2)
        xb = min(xb, W - M - b.width)
        for im, x in ((a, xa), (b, xb)):
            c.paste(im, (x, y + (h - im.height) // 2))
    else:
        c.paste(r[0], ((W - r[0].width) // 2, y))
    y += h + gap
c.save(os.path.join(D, "summary_all_plots.png"), dpi=(300, 300))
c.save(os.path.join(D, "summary_all_plots.pdf"), resolution=300)
print("saved", c.size)
