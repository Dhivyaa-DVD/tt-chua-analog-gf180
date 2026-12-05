#!/usr/bin/env python3
"""Reorder the .subckt port list of the magic PEX netlist to the reference order
(VGND VDPWR ui_in uo_out uio_in uio_out uio_oe ua ena clk rst_n) so it drops into the testbench."""
import sys
p = sys.argv[1]
PORTS = (["VGND", "VDPWR"] + [f"ui_in[{i}]" for i in range(8)] + [f"uo_out[{i}]" for i in range(8)]
         + [f"uio_in[{i}]" for i in range(8)] + [f"uio_out[{i}]" for i in range(8)]
         + [f"uio_oe[{i}]" for i in range(8)] + [f"ua[{i}]" for i in range(8)] + ["ena", "clk", "rst_n"])
lines = open(p).read().splitlines()
i = next(k for k, l in enumerate(lines) if l.lower().startswith(".subckt"))
j = i + 1
while j < len(lines) and lines[j].startswith("+"):
    j += 1
hdr = " ".join([lines[i]] + [l[1:] for l in lines[i + 1:j]]).split()
name, ports = hdr[1], hdr[2:]
assert sorted(ports) == sorted(PORTS), (set(ports) ^ set(PORTS))
new = [f".subckt {name} " + " ".join(PORTS[:10])]
for k in range(10, len(PORTS), 10):
    new.append("+ " + " ".join(PORTS[k:k + 10]))
# magic tags substrate caps with " **FLOATING", which ngspice parses as a parameter: strip it
body = [l.replace(" **FLOATING", "") for l in lines[j:]]
open(p, "w").write("\n".join(lines[:i] + new + body) + "\n")
print("fix_pex_ports: reordered", len(PORTS), "ports in", p)
