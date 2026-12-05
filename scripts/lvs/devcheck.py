#!/usr/bin/env python3
"""Device-by-device size check between the layout extraction and the reference netlist.

Counts the MOSFETs and resistors of each (model, W, L) in both netlists, with m=N expanded to N
devices.  Netgen merges parallel devices before comparing, so this count is the direct check that
the layout uses the same unit devices as the netlist.
usage: devcheck.py <extracted.spice> <reference.spice>"""
import collections
import re
import sys


def num(v):
    v = v.lower().rstrip("m")
    mult = {"u": 1e-6, "n": 1e-9, "p": 1e-12}
    return float(v[:-1]) * mult[v[-1]] if v[-1] in mult else float(v)


def scan(path, top="tt_um_chua_analog_gf180"):
    """Flattened device count of subcircuit `top` (subcircuit instances expanded)."""
    subs, cur = {}, None
    for ln in open(path).read().replace("\n+", " ").splitlines():
        t = ln.split()
        if not t:
            continue
        if t[0].lower() == ".subckt":
            cur = subs.setdefault(t[1], [])
        elif t[0].lower() == ".ends":
            cur = None
        elif cur is not None and t[0][0] in "XxMm":
            cur.append(ln)

    def count(name, mult):
        cnt = collections.Counter()
        for ln in subs[name]:
            t = ln.split()
            p = dict(re.findall(r"(\w+)=([\w.+-]+)", ln))
            m = int(float(p.get("m", 1))) * mult
            model = next((w for w in t if w in ("nfet_03v3", "pfet_03v3", "ppolyf_u_1k")), None)
            if model is None:
                sub = next((w for w in t[1:] if w in subs), None)
                if sub:
                    cnt += count(sub, m)
                continue
            if model == "ppolyf_u_1k":
                w, l = num(p["r_width"]), num(p["r_length"])
            else:
                w, l = num(p["w"]), num(p["l"])
            cnt[(model, round(w * 1e6, 3), round(l * 1e6, 3))] += m
        return cnt
    return count(top, 1)


a, b = scan(sys.argv[1]), scan(sys.argv[2])
ok = True
print(f"{'model':12s} {'W(um)':>7s} {'L(um)':>7s} {'layout':>7s} {'netlist':>7s}")
for k in sorted(set(a) | set(b)):
    flag = "" if a[k] == b[k] else "   <-- MISMATCH"
    ok &= a[k] == b[k]
    print(f"{k[0]:12s} {k[1]:7g} {k[2]:7g} {a[k]:7d} {b[k]:7d}{flag}")
print(f"total devices: layout {sum(a.values())}, netlist {sum(b.values())}")
print("DEVCHECK", "PASS: identical device sizes and counts" if ok else "FAIL")
sys.exit(0 if ok else 1)
