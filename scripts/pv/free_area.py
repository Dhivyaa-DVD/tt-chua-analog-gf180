# Free area inside the analog core guard ring, and block bounding boxes.
# Obstructions: nwell, COMP, poly, metal1, metal2, metal3 (metal4 stripes are not counted: new blocks
# route under them), each grown by 1 um.  "Usable" free area: pockets at least 10 um wide (the free
# region opened by 5 um).  usage: free_area.py <gds> <blocks.json>
import json, sys
import klayout.db as kdb
ly = kdb.Layout(); ly.read(sys.argv[1]); top = ly.top_cell(); dbu = ly.dbu
info = json.load(open(sys.argv[2]))
u = lambda v: int(round(v / dbu))
def R(l):
    i = ly.find_layer(l, 0)
    return kdb.Region(top.begin_shapes_rec(i)).merged() if i is not None else kdb.Region()
obst = kdb.Region()
for l in (21, 22, 30, 34, 36, 42):
    obst += R(l)
obst = obst.merged().sized(u(1.0))
dev = (R(21) + R(22) + R(30)).merged().sized(u(1.0))
die = info["die"]; die_a = die[2] * die[3]
ring = kdb.Region(kdb.Polygon([kdb.Point(u(x), u(y)) for x, y in info["core_ring"]])).sized(-u(0.6))
core_a = ring.area() * dbu ** 2
free = ring - obst
usable = free.sized(-u(5)).sized(u(5)) & ring
devfree = (ring - dev).sized(-u(5)).sized(u(5)) & ring
print("die %.2f x %.2f um = %.0f um2" % (die[2], die[3], die_a))
print("core ring interior %.0f um2 (%.1f %% of the die)" % (core_a, 100 * core_a / die_a))
print("free inside the core, no device or metal1-3 within 1 um: %.0f um2 (%.1f %% of the die)" % (free.area() * dbu ** 2, 100 * free.area() * dbu ** 2 / die_a))
print("  of which in pockets at least 10 um wide (usable): %.0f um2 (%.1f %% of the die)" % (usable.area() * dbu ** 2, 100 * usable.area() * dbu ** 2 / die_a))
print("free of devices only (metal1-3 may cross), pockets >= 10 um: %.0f um2 (%.1f %% of the die)" % (devfree.area() * dbu ** 2, 100 * devfree.area() * dbu ** 2 / die_a))
print("usable free pockets (> 200 um2):")
for p in sorted(usable.each(), key=lambda p: -p.area()):
    if p.area() * dbu ** 2 < 200: break
    b = p.bbox()
    print("  %6.0f um2  bbox x %.1f-%.1f, y %.1f-%.1f" % (p.area() * dbu ** 2, b.left * dbu, b.right * dbu, b.bottom * dbu, b.top * dbu))
print("block bounding boxes (x0, y0, x1, y1, um):")
for n, b in info["blocks"].items():
    print("  %-13s %7.2f %7.2f %7.2f %7.2f   %6.0f um2" % (n, *b, (b[2] - b[0]) * (b[3] - b[1])))
