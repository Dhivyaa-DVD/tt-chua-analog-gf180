#!/usr/bin/env python3
"""Render the GDS to a PNG (docs/layout.png) with matplotlib."""
import sys, os
import gdstk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
lib = gdstk.read_gds(os.path.join(ROOT, "gds", "tt_um_chua_analog_gf180.gds"))
top = lib.top_level()[0]
LAY = [((21, 0), "#e6d9a8", "nwell"), ((22, 0), "#4caf50", "comp"), ((30, 0), "#d32f2f", "poly"),
       ((62, 0), "#ff9800", "HRES"), ((34, 0), "#1e88e5", "metal1"), ((36, 0), "#ab47bc", "metal2"),
       ((42, 0), "#26a69a", "metal3"), ((46, 0), "#757575", "metal4")]
fig, ax = plt.subplots(figsize=(11, 10.6))
for ld, col, name in LAY:
    ps = [p.points for p in top.polygons if (p.layer, p.datatype) == ld]
    if ps:
        ax.add_collection(PolyCollection(ps, facecolor=col, edgecolor="none", alpha=0.55 if ld != (46, 0) else 0.35,
                                         label=name))
bb = top.bounding_box()
ax.set_xlim(bb[0][0], bb[1][0]); ax.set_ylim(bb[0][1], bb[1][1]); ax.set_aspect("equal")
ax.legend(loc="upper right", fontsize=8, ncol=8)
ax.set_title("tt_um_chua_analog_gf180 (1x2 tile, 346.64 x 325.36 um)")
for x, y, t in [(95, 95, "MOS caps\nC2 / C1 / CL / CVCM"), (233, 120, "gyrator\nXGL, XGA"),
                (300, 105, "R pair\nXR2, XR1"), (300, 160, "Chua diode\nXDB, XDA"), (232, 200, "reset clamps\n+ rstb inv."),
                (170, 262, "DAC: 383 unit NMOS (W1/L8)"), (245, 229, "MND row"), (290, 312, "digital row"),
                (30, 30, "bias R"), (110, 30, "MREF (40 units)"), (268, 64, "output buffers\n(double guard ring)"),
                (95, 190, "free (top left)"), (60, 222, "p+ guard ring (core)")]:
    ax.text(x, y, t, fontsize=8, ha="center", bbox=dict(fc="white", alpha=0.7, ec="none"))
fig.tight_layout()
fig.savefig(os.path.join(ROOT, "docs", "layout.png"), dpi=90)
print("wrote docs/layout.png")
