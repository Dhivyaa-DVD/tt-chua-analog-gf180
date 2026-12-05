#!/usr/bin/env python3
"""Exact parallel reduction of the magic PEX netlist for faster post-layout simulation.

MOSFETs with the same model, the same gate and bulk nets, and the same (net, area, perimeter)
on their two diffusion terminals are electrically identical and connected in parallel.  They are
written as one instance with m = count.  Drain and source are put in a canonical order first
(the device is symmetric).  Every parasitic capacitor and every other line is kept unchanged.
usage: merge_parallel.py <pex.spice> <out.spice>"""
import collections
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src).read().replace("\n+", " ").splitlines()
groups = collections.OrderedDict()
out_head, out_tail, in_top = [], [], False
n_in = 0
for ln in lines:
    t = ln.split()
    if t and t[0].lower() == ".subckt":
        in_top = True
        out_head.append(ln)
        continue
    if t and t[0].lower() == ".ends":
        in_top = False
    if in_top and t and t[0][0] in "Xx" and len(t) > 5 and t[5] in ("nfet_03v3", "pfet_03v3"):
        n_in += 1
        d, g, s, b, model = t[1:6]
        p = dict(re.findall(r"(\w+)=(\S+)", ln))
        m = int(float(p.pop("m", 1)))
        dside = (d, p.get("ad"), p.get("pd"))
        sside = (s, p.get("as"), p.get("ps"))
        a_, b_ = sorted([dside, sside])
        rest = tuple(sorted((k, v) for k, v in p.items() if k not in ("ad", "pd", "as", "ps")))
        key = (model, g, b, a_, b_, rest)
        groups[key] = groups.get(key, 0) + m
        continue
    (out_head if in_top or not out_tail and not any(x.lower().startswith(".ends") for x in out_tail) else out_tail).append(ln)
body = []
for i, (key, m) in enumerate(groups.items()):
    model, g, b, (d, ad, pd), (s, as_, ps), rest = key
    extra = " ".join(f"{k}={v}" for k, v in rest)
    body.append(f"XM{i} {d} {g} {s} {b} {model} ad={ad} pd={pd} as={as_} ps={ps} {extra}" + (f" m={m}" if m > 1 else ""))
# insert the merged devices just before .ends of the top subcircuit
res = []
for ln in out_head:
    if ln.split() and ln.split()[0].lower() == ".ends":
        res += body
    res.append(ln)
res += out_tail
open(dst, "w").write("\n".join(res) + "\n")
print(f"merge_parallel: {n_in} MOSFETs -> {len(groups)} instances; wrote {dst}")
