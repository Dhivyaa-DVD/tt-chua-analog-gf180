#!/bin/bash
# Physical verification beyond magic DRC / LVS / precheck:
#   GDS vs .mag XOR, tap distance (20 um), supply connectivity of every tap, free area, matching of the
#   ratioed device groups (match_check.py) and the wiring capacitance of the core nodes (node_caps.py,
#   from the extracted netlist of the lvs step).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
KP="$TOOLS_ROOT/venv-precheck/bin/python"     # python with the klayout module
B="$ROOT/build/xor"; rm -rf "$B"; mkdir -p "$B"
cat > "$B/w.tcl" <<TCL
load $ROOT/mag/tt_um_chua_analog_gf180.mag
gds write $B/from_mag.gds
quit -noprompt
TCL
(cd "$B" && an bash -c 'magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc w.tcl' > "$B/magic.log" 2>&1) || true
"$KP" "$ROOT/scripts/pv/xor.py" "$ROOT/gds/tt_um_chua_analog_gf180.gds" "$B/from_mag.gds" > "$ROOT/reports/xor_gds_vs_mag.txt" || true
"$KP" "$ROOT/scripts/pv/taps.py" "$ROOT/gds/tt_um_chua_analog_gf180.gds" > "$ROOT/reports/taps.txt"
"$KP" "$ROOT/scripts/pv/conn2.py" "$ROOT/gds/tt_um_chua_analog_gf180.gds" > "$ROOT/reports/supply_connectivity.txt"
tail -1 "$ROOT/reports/xor_gds_vs_mag.txt"
head -4 "$ROOT/reports/taps.txt"
sed -n 2,3p "$ROOT/reports/supply_connectivity.txt"
"$KP" "$ROOT/scripts/pv/free_area.py" "$ROOT/gds/tt_um_chua_analog_gf180.gds" "$ROOT/build/layout/blocks.json" > "$ROOT/reports/free_area.txt"
cp "$ROOT/build/layout/blocks.json" "$ROOT/reports/floorplan_blocks.json"
sed -n 3,5p "$ROOT/reports/free_area.txt"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
"$PY" "$ROOT/scripts/pv/match_check.py" "$ROOT/build/layout/devices.json" > "$ROOT/reports/match_check.txt" || true
tail -1 "$ROOT/reports/match_check.txt"
"$PY" "$ROOT/scripts/pv/node_caps.py" "$ROOT/netlist/tt_um_chua_analog_gf180_pex.spice" > "$ROOT/reports/node_caps.txt"
sed -n 2,8p "$ROOT/reports/node_caps.txt"
