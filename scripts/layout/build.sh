#!/bin/bash
# Build the layout: python -> draw.tcl -> magic (.mag/.gds/.lef) -> magic DRC (extraction: scripts/lvs/run_lvs.sh).
# Usage: scripts/layout/build.sh [--cfg file.json]   (from anywhere; TOOLS_ROOT selects the toolchain,
# default ../tools; --cfg: JSON merged into CFG of scripts/gen_netlist.py, e.g. scripts/cfg/legacy_core.json)
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
B="$ROOT/build/layout"
mkdir -p "$B" "$ROOT/gds" "$ROOT/lef" "$ROOT/mag" "$ROOT/netlist"
cp "$TOOLS_ROOT/build/tt-chua-gf/tt/tech/gf180mcuD/def/analog/tt_analog_1x2.def" "$B/"
"${PY:-$TOOLS_ROOT/venv-gf180-analog/bin/python}" "$HERE/build_top.py" "$B" "$@"
cat > "$B/run.tcl" <<TCL
source $B/draw.tcl
select top cell
cellname rename tt_um_chua_analog_gf180 tt_um_chua_analog_gf180
cd $ROOT/mag
save tt_um_chua_analog_gf180
cellname list top
gds write $ROOT/gds/tt_um_chua_analog_gf180.gds
lef write $ROOT/lef/tt_um_chua_analog_gf180.lef -hide -pinonly
drc euclidean on
drc style drc(full)
drc check
drc catchup
set n [drc listall count total]
puts "DRCCOUNT \$n"
set fo [open $B/magic_drc.txt w]
puts \$fo "magic DRC (drc(full)) total: \$n"
foreach {msg boxes} [drc listall why] { puts \$fo "[llength \$boxes] :: \$msg :: [lrange \$boxes 0 2]" }
close \$fo
quit -noprompt
TCL
cd "$B"
an bash -c 'magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc run.tcl' > "$B/magic_build.log" 2>&1 || true
"$TOOLS_ROOT/venv-gf180-analog/bin/python" "$HERE/add_hres.py" "$ROOT/gds/tt_um_chua_analog_gf180.gds"
grep -E "DRCCOUNT|rror" "$B/magic_build.log" | head -20
cat "$B/magic_drc.txt" | head -40
