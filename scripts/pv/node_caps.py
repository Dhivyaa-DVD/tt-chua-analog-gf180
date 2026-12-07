#!/usr/bin/env python3
"""Wiring capacitances of the core nodes from an extracted netlist (magic, C to substrate +
coupling), in the form of CFG "parasitics" of gen_netlist.py, and the comparison with CFG.

  gnd[n]       = total C of net n minus its coupling to the other listed nets (C to VGND, VDPWR,
                 ua[3] and all small nets is lumped to ground)
  coupling[ab] = C between nets a and b
Only the capacitors of the netlist count (no MOS junction or gate capacitance: those are in the
device models, with the AD/AS/PD/PS of the extracted devices).

usage: node_caps.py <pex.spice> [--json out.json]
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gen_netlist import CFG  # noqa: E402

NETS = ["v1", "v2", "vl", "vcm", "vbr"]
ap = argparse.ArgumentParser()
ap.add_argument("pex")
ap.add_argument("--json", default=None)
a = ap.parse_args()


def val(s):
    m = re.match(r"([\d.eE+-]+)([fpn]?)", s)
    return float(m.group(1)) * {"f": 1.0, "p": 1e3, "n": 1e6, "": 1e15}[m.group(2)]


tot = collections.Counter()
cpl = collections.Counter()
for ln in open(a.pex):
    t = ln.split()
    if not t or not t[0].upper().startswith("C") or len(t) < 4:
        continue
    n1, n2, c = t[1], t[2], val(t[3])
    for n in (n1, n2):
        if n in NETS:
            tot[n] += c
    if n1 in NETS and n2 in NETS and n1 != n2:
        cpl[" ".join(sorted((n1, n2), key=NETS.index))] += c
gnd = {n: tot[n] - sum(c for k, c in cpl.items() if n in k.split()) for n in NETS}
ref = CFG["parasitics"]
print(f"Wiring capacitance of the core nodes, {os.path.basename(a.pex)} (fF)")
print(f"{'net':6s} {'total':>8s} {'to gnd':>8s} {'assumed':>8s} {'change':>8s}")
for n in NETS:
    r = ref["gnd"][n]
    print(f"{n:6s} {tot[n]:8.1f} {gnd[n]:8.1f} {r:8.1f} {100 * (gnd[n] - r) / r:+7.1f}%")
print("coupling (fF): pair, extracted, assumed")
for k in sorted(set(cpl) | set(ref["coupling"]), key=lambda k: [NETS.index(x) for x in k.split()]):
    print(f"  {k:8s} {cpl.get(k, 0.0):7.2f} {ref['coupling'].get(k, 0.0):7.2f}")
if a.json:
    json.dump(dict(gnd={n: round(gnd[n], 1) for n in NETS},
                   coupling={k: round(v, 1) for k, v in sorted(cpl.items()) if v >= 1.0}),
              open(a.json, "w"), indent=1)
