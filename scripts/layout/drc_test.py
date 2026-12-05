#!/usr/bin/env python3
"""Draw a test cell from blocks.test_<name>() and run magic DRC on it.  usage: drc_test.py <name> <outdir>"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blocks
name, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
L = getattr(blocks, "test_" + name)()
tcl = L.tcl("t_" + name)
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
