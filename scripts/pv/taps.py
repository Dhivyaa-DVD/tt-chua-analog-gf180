# Tap-distance and guard-ring check (adapted from the design review). usage: taps.py <gds>
import klayout.db as kdb, sys
ly = kdb.Layout(); ly.read(sys.argv[1]); top = ly.top_cell(); dbu = ly.dbu
def R(l, d=0):
    i = ly.find_layer(l, d); return kdb.Region(top.begin_shapes_rec(i)).merged()
comp, poly, nplus, pplus, nwell = R(22), R(30), R(32), R(31), R(21)
ptap = (comp & pplus) - nwell; ntap = (comp & nplus) & nwell
ncomp = (comp & nplus) - nwell; pcomp = (comp & pplus) & nwell
far_n = ncomp - ptap.sized(int(20/dbu)); far_p = pcomp - ntap.sized(int(20/dbu))
print("NCOMP area total %.0f um2; NCOMP area farther than 20 um from any p-tap: %.0f um2 in %d pieces; bbox %s" % (ncomp.area()*dbu*dbu, far_n.area()*dbu*dbu, far_n.count(), far_n.bbox().to_s()))
print("PCOMP area total %.0f um2; PCOMP area farther than 20 um from any n-tap: %.0f um2 in %d pieces; bbox %s" % (pcomp.area()*dbu*dbu, far_p.area()*dbu*dbu, far_p.count(), far_p.bbox().to_s()))
# max distance
for name, dev, tap in (("NCOMP->ptap", ncomp, ptap), ("PCOMP->ntap", pcomp, ntap)):
    for d in (20, 30, 50, 80, 100, 110, 150):
        rem = dev - tap.sized(int(d/dbu))
        if rem.is_empty(): print(name, "all within", d, "um"); break
    else: print(name, "> 150 um")
# guard ring check: any ptap/ntap polygon with a hole?
for name, tap in (("ptap", ptap), ("ntap", ntap)):
    rings = [p for p in tap.each() if p.holes() > 0]
    print(name, "polygons:", tap.count(), "ring-shaped (with holes):", len(rings))
dn = ly.find_layer(12, 0); print("DNWELL layer present:", dn is not None)
print("nwell polygons:", nwell.count(), [ (round(p.bbox().left*dbu,1), round(p.bbox().bottom*dbu,1), round(p.bbox().right*dbu,1), round(p.bbox().top*dbu,1)) for p in nwell.each()][:40])
