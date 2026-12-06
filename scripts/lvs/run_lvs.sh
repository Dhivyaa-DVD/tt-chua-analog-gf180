#!/bin/bash
# LVS and parasitic extraction from the delivered GDS (gds/tt_um_chua_analog_gf180.gds).
#  1. magic reads the GDS, extracts it, writes the LVS netlist.
#  2. netgen compares it with netlist/tt_um_chua_analog_gf180.spice, with MOS width as a critical
#     parallel property (netgen_strict.tcl), so wide fingers cannot stand in for unit devices.
#  3. devcheck.py counts devices per (model, W, L) on both sides (m expanded).
#  4. A fresh magic session extracts C (substrate + coupling) for post-layout simulation.
# Both netlists are written with "ext2spice scale off" (W, L, AD, PD in real units).
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
GDS="$ROOT/gds/tt_um_chua_analog_gf180.gds"
B="$ROOT/build/lvs"
rm -rf "$B"; mkdir -p "$B"
cat > "$B/extract.tcl" <<TCL
gds read $GDS
load tt_um_chua_analog_gf180
select top cell
cd $B
extract no all
extract do local
extract path .
extract all
ext2spice lvs
ext2spice scale off
ext2spice -o $B/tt_um_chua_analog_gf180_lvs.spice
quit -noprompt
TCL
# parasitic capacitance extraction (C to substrate + coupling) in a separate, fresh magic session:
# re-extracting in the LVS session (after "extract no all"/"ext2spice lvs") gave caps ~1000x too large.
# "ext2spice scale off" writes W, L, AD, PD and the resistor r_width/r_length in real units. With the
# default ".option scale" output, ngspice does not scale subcircuit parameters, so the ppolyf_u_1k
# model computed the resistance without its end correction (-3.4 %) and the MOS AD/PD were wrong.
P="$ROOT/build/pex"
rm -rf "$P"; mkdir -p "$P"
cat > "$P/pex.tcl" <<TCL
gds read $GDS
load tt_um_chua_analog_gf180
select top cell
cd $P
extract do capacitance
extract do coupling
extract path .
extract all
ext2spice cthresh 0.01
ext2spice rthresh 0
ext2spice extresist off
ext2spice subcircuit top on
ext2spice scale off
ext2spice -o $ROOT/netlist/tt_um_chua_analog_gf180_pex.spice
quit -noprompt
TCL
cd "$B"
an bash -c 'magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc extract.tcl' > "$B/extract.log" 2>&1 || true
grep -i "error" "$B/extract.log" | head -10 || true
(cd "$P" && an bash -c 'magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc pex.tcl' > "$P/pex.log" 2>&1) || true
an bash -c "netgen -batch lvs \"$B/tt_um_chua_analog_gf180_lvs.spice tt_um_chua_analog_gf180\" \"$ROOT/netlist/tt_um_chua_analog_gf180.spice tt_um_chua_analog_gf180\" $HERE/netgen_strict.tcl $B/lvs_report.txt" > "$B/netgen.log" 2>&1 || true
"$PY" "$HERE/devcheck.py" "$B/tt_um_chua_analog_gf180_lvs.spice" "$ROOT/netlist/tt_um_chua_analog_gf180.spice" > "$B/devcheck.txt" || true
# negative test: the reference with MREF drawn as 4 x W10/L8 (wrong MREF geometry) must be rejected
N="$ROOT/build/lvs_neg"; mkdir -p "$N"
sed 's/^XMREF \(.*\) w=1u l=8u m=40/XMREF \1 w=10u l=8u m=4/' "$ROOT/netlist/tt_um_chua_analog_gf180.spice" > "$N/ref_mref_w10.spice"
an bash -c "netgen -batch lvs \"$B/tt_um_chua_analog_gf180_lvs.spice tt_um_chua_analog_gf180\" \"$N/ref_mref_w10.spice tt_um_chua_analog_gf180\" $HERE/netgen_strict.tcl $N/strict.txt" > "$N/netgen.log" 2>&1 || true
"$PY" "$HERE/devcheck.py" "$B/tt_um_chua_analog_gf180_lvs.spice" "$N/ref_mref_w10.spice" > "$N/devcheck.txt" || true
{
  echo "LVS source: gds/tt_um_chua_analog_gf180.gds (magic gds read + extract), reference: netlist/tt_um_chua_analog_gf180.spice"
  grep -E "^Final result" "$B/lvs_report.txt" || echo "Final result: (missing)"
  if grep -q "Property errors were found" "$B/lvs_report.txt"; then echo "PROPERTY ERRORS FOUND"; else echo "No property errors (strict W)"; fi
  tail -2 "$B/devcheck.txt"
  echo "Negative test (reference with MREF = 4 x W10/L8 instead of 40 x W1/L8):"
  echo "  netgen: $(grep -E '^Final result' $N/strict.txt) / $(grep -c 'Property errors were found' $N/strict.txt) property-error report(s)"
  echo "  devcheck: $(tail -1 $N/devcheck.txt)"
} > "$B/lvs_summary.txt"
cat "$B/lvs_summary.txt"
"$PY" "$HERE/fix_pex_ports.py" "$ROOT/netlist/tt_um_chua_analog_gf180_pex.spice"
"$PY" "$HERE/merge_parallel.py" "$ROOT/netlist/tt_um_chua_analog_gf180_pex.spice" "$ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice"
