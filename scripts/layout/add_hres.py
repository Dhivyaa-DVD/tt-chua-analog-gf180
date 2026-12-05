#!/usr/bin/env python3
"""Add the HRES marker (GDS 62/0) around the ppolyf_u_1k resistors.

The gf180mcuD magic tech defines `layer HRES  bloat-all hires *poly; grow 400; calma 62 0`, but
magic 8.3 writes no 62/0 shapes for our nhighres devices (verified with `cif write`).  Without
HRES the KLayout deck treats the resistors as plain P+ poly resistors (PRES.*/PP.9 errors).
This adds exactly what the tech file asks for: the bounding box of every poly shape touching a
salicide-block (49/0) region, grown by 0.4 um.
usage: add_hres.py <gds>
"""
import sys
import gdstk

gds = sys.argv[1]
lib = gdstk.read_gds(gds)
top = lib.top_level()[0]
POLY, SAB, HRES = (30, 0), (49, 0), (62, 0)
polys = [p for p in top.polygons if (p.layer, p.datatype) == POLY]
sabs = [p for p in top.polygons if (p.layer, p.datatype) == SAB]
old = [p for p in top.polygons if (p.layer, p.datatype) == HRES]
for p in old:
    top.remove(p)


def ovl(a, b):
    (ax0, ay0), (ax1, ay1) = a
    (bx0, by0), (bx1, by1) = b
    return ax0 <= bx1 and bx0 <= ax1 and ay0 <= by1 and by0 <= ay1


n = 0
boxes = []
for s in sabs:
    sb = s.bounding_box()
    hit = [p.bounding_box() for p in polys if ovl(p.bounding_box(), sb)]
    if not hit:
        continue
    x0 = min(b[0][0] for b in hit) - 0.4
    y0 = min(b[0][1] for b in hit) - 0.4
    x1 = max(b[1][0] for b in hit) + 0.4
    y1 = max(b[1][1] for b in hit) + 0.4
    boxes.append(gdstk.rectangle((x0, y0), (x1, y1)))
# HRES.1: shapes closer than 0.4 um must be merged -> close the gaps (offset +0.25 / -0.25)
merged = gdstk.offset(gdstk.offset(boxes, 0.25, join="miter"), -0.25, join="miter",
                      layer=HRES[0], datatype=HRES[1])
for m in merged:
    top.add(m)
    n += 1
lib.write_gds(gds)
print(f"add_hres: {n} HRES shapes added to {gds}")
