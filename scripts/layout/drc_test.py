#!/usr/bin/env python3
"""Draw one block as a test cell and run magic DRC on it (run under the `an` launcher).
usage: drc_test.py <name> <outdir>     name: ota_<cfg ota name> | ua"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import blocks
from lay import Lay
from gen_netlist import CFG


def test(name):
    L, U = Lay(), CFG["unit_n"]
    if name.startswith("ota_"):
        o = CFG["otas"][name]
        p = dict(pw=o["pw"], pl=o["pl"], lw=o["lw"], ll=o["ll"], units=o["tail"])
        blocks.ota(L, 0, 0, p, U, xl=(-10, -12), xr=(45, 47))
    elif name == "ua":
        rows = blocks.unit_rows(7, "T", 1) + [[["G", "b1", "G", "b0"], ["G", "b2", "G", "b2", "G"]]]
        blocks.unit_array(L, 0, 2, rows, U)
    else:
        sys.exit(f"unknown test {name}")
    return L


name, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
tcl = test(name).tcl("t_" + name)
tcl += f"""select top cell
drc catchup
drc check
drc catchup
set n [drc listall count total]
puts "DRCCOUNT $n"
set why [drc listall why]
foreach {{msg boxes}} $why {{ puts "DRCERR [llength $boxes] :: $msg :: [lindex $boxes 0]" }}
save {outdir}/t_{name}.mag
gds write {outdir}/t_{name}.gds
quit -noprompt
"""
open(f"{outdir}/t_{name}.tcl", "w").write(tcl)
rc = os.environ["PDK_ROOT"] + "/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
p = subprocess.run(["magic", "-dnull", "-noconsole", "-rcfile", rc, f"{outdir}/t_{name}.tcl"], capture_output=True, text=True, cwd=outdir)
for l in p.stdout.splitlines():
    if l.startswith("DRC") or "rror" in l:
        print(l)
