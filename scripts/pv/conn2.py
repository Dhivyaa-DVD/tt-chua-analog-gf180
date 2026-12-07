# Metal-only connectivity check (no substrate / well conduction): every p-tap and n-tap island
# must reach a Metal4 power stripe through contacts/vias/metal.  Poly resistor bodies (under the
# HRES marker 62/0) are cut out, so the vcm/vbn dividers do not join VDPWR and VGND.
# usage: conn2.py <gds>
import klayout.db as kdb, sys, collections
ly = kdb.Layout(); ly.read(sys.argv[1]); top = ly.top_cell(); dbu = ly.dbu
def R(l, d=0):
    i = ly.find_layer(l, d)
    return kdb.Region(top.begin_shapes_rec(i)).merged() if i is not None else kdb.Region()
comp, poly, nplus, pplus, nwell = R(22), R(30), R(32), R(31), R(21)
cont, m1, v1, m2, v2, m3, v3, m4 = R(33), R(34), R(35), R(36), R(38), R(42), R(40), R(46)
sab = R(49)
ptap = (comp & pplus) - nwell
ntap = (comp & nplus) & nwell
sd = (comp - poly) - ptap - ntap          # source/drain diffusions
gatepoly = poly - R(62)
l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(ly, top, []))
layers = {}
for name, reg in [("ptap", ptap), ("ntap", ntap), ("sd", sd), ("poly", gatepoly), ("cont", cont), ("m1", m1), ("v1", v1),
                  ("m2", m2), ("v2", v2), ("m3", m3), ("v3", v3), ("m4", m4)]:
    layers[name] = reg
# simple union-find over polygons
polys = []; lay_of = []
for name, reg in layers.items():
    for p in reg.each():
        polys.append(p); lay_of.append(name)
idx = collections.defaultdict(list)
for i, n in enumerate(lay_of): idx[n].append(i)
parent = list(range(len(polys)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    a, b = find(a), find(b)
    if a != b: parent[a] = b
pairs = [("ptap", "cont"), ("ntap", "cont"), ("sd", "cont"), ("poly", "cont"), ("cont", "m1"), ("m1", "v1"), ("v1", "m2"),
         ("m2", "v2"), ("v2", "m3"), ("m3", "v3"), ("v3", "m4")]
# spatial join by brute force with bbox prefilter using RTree-free sweep (sizes are small enough)
import bisect
def join(a, b):
    A = idx[a]; B = sorted(idx[b], key=lambda i: polys[i].bbox().left)
    lefts = [polys[i].bbox().left for i in B]
    maxw = max((polys[i].bbox().width() for i in B), default=0)
    for i in A:
        ba = polys[i].bbox()
        lo = bisect.bisect_left(lefts, ba.left - maxw); hi = bisect.bisect_right(lefts, ba.right)
        ra = None
        for j in B[lo:hi]:
            bb = polys[j].bbox()
            if bb.right < ba.left or bb.top < ba.bottom or bb.bottom > ba.top: continue
            if ra is None: ra = kdb.Region(polys[i])
            if not (ra & kdb.Region(polys[j])).is_empty(): union(i, j)
for a, b in pairs: join(a, b)
# stripes: m4 polygons taller than 300 um
stripe_root = {}
for i in idx["m4"]:
    b = polys[i].bbox()
    if b.height() * dbu > 300:
        stripe_root.setdefault(find(i), []).append(round(b.left * dbu, 1))
print("M4 stripes by net root:", sorted(stripe_root.values()))
for kind in ("ptap", "ntap"):
    tot = 0; bad = []
    by = collections.Counter()
    for i in idx[kind]:
        tot += 1; r = find(i)
        if r in stripe_root: by[tuple(stripe_root[r])] += 1
        else:
            b = polys[i].bbox(); bad.append((round(b.left*dbu,2), round(b.bottom*dbu,2), round(b.right*dbu,2), round(b.top*dbu,2)))
    print(kind, "islands:", tot, "by stripe x:", dict(by), "NOT metal-connected to a stripe:", len(bad), bad[:15])

import collections as C
reg = {"cap array (x15-176,y30-164)":(15,30,176,164), "OTA column 1 + clamps (x205-253,y70-196)":(205,70,253,196),
       "OTA column 2 (x271-320,y70-208)":(271,70,320,208),
       "output buffers (x205-330,y9-58)":(205,9,330,58), "digital row inverters/switches (x255-330,y285-310)":(255,285,330,310),
       "tie cells (x28-205,y299-310)":(28,299,205,310), "DAC unit array (x24-318,y235-283)":(24,235,318,283),
       "DAC row 0: MND + 16 fixed units (x24-318,y231-235)":(24,231,318,235.4), "DAC pmos mirror (x143-212,y290-300)":(143,290,212,300),
       "MREF unit array (x56-167,y8-24)":(56,8,167,24), "V2 limiter (x8-178,y165-219)":(8,165,178,219)}
for name,(x0,y0,x1,y1) in reg.items():
    cnt = C.Counter()
    for i in idx["sd"]:
        b = polys[i].bbox()
        if b.left*dbu>=x0 and b.right*dbu<=x1 and b.bottom*dbu>=y0 and b.top*dbu<=y1:
            r = find(i)
            if r in stripe_root: cnt[tuple(stripe_root[r])] += 1
    print(name, "-> S/D diffusions tied directly to power stripes at x:", dict(cnt))
