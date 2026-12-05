#!/usr/bin/env python3
"""XOR the delivered GDS against a GDS written from the .mag by magic.
The only intended difference is the HRES marker (62/0) that add_hres.py adds after magic.
usage: xor.py <delivered.gds> <from_mag.gds>"""
import sys
import klayout.db as kdb

ALLOWED = {(62, 0)}
a = kdb.Layout(); a.read(sys.argv[1])
b = kdb.Layout(); b.read(sys.argv[2])
ta, tb = a.top_cell(), b.top_cell()
print("dbu", a.dbu, b.dbu, "tops", ta.name, tb.name)
layers = set()
for ly in (a, b):
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        layers.add((info.layer, info.datatype))
bad = []
for (l, d) in sorted(layers):
    ia, ib = a.find_layer(l, d), b.find_layer(l, d)
    ra = kdb.Region(ta.begin_shapes_rec(ia)) if ia is not None else kdb.Region()
    rb = kdb.Region(tb.begin_shapes_rec(ib)) if ib is not None else kdb.Region()
    x = ra ^ rb
    tag = ""
    if not x.is_empty():
        tag = "  (intended: HRES marker)" if (l, d) in ALLOWED else "  <-- UNEXPECTED"
        if (l, d) not in ALLOWED:
            bad.append((l, d))
    print(f"layer {l}/{d}: delivered {ra.count()} polys {ra.area()*a.dbu**2:.3f} um2, from .mag {rb.count()} polys "
          f"{rb.area()*b.dbu**2:.3f} um2, XOR {x.count()} polys {x.area()*a.dbu**2:.4f} um2{tag}")
print("XOR", "PASS: only the intended 62/0 HRES shapes differ" if not bad else f"FAIL: {bad}")
sys.exit(1 if bad else 0)
