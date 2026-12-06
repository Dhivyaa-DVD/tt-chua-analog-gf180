#!/bin/bash
# Evidence runs of the 1x2 layout on the extracted netlist (netlist/tt_um_chua_analog_gf180_pex_sim.spice,
# magic extraction with "ext2spice scale off"), typical 27 C unless noted. Same stimuli as the schematic
# evidence (scripts/evidence_sims.sh), with the extracted-netlist settings of scripts/pex_sims.sh:
# gear, largest time step 20 ns, 1 us rst_n edge. Tags start with "px_".
#   scripts/pex_evidence_1x2.sh            (JOBS parallel ngspice runs, default 3)
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
cd "$ROOT"
ST="$ROOT/sim/stim"
N="$ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice"
J="${JOBS:-3}"
export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
O="--netlist $N --rst-edge 1e-6 --method gear --tmax 20n --keep"
{
# bias point (rst_n low) and nominal run; sensitivity: 1 nA x 100 ns kick into v1 at 4 ms, on the attractor,
# against a reference run with the same (zero-amplitude) kick source; code 40 (periodic) is the control
echo "--op --code 128 --tag px_op128"
echo "--code 128 --tstop 10m --tkick 4e-3 --tag px_nom128"
echo "--code 128 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag px_nom128_kick"
echo "--code 40 --tstop 6m --tkick 4e-3 --tag px_ctl040"
echo "--code 40 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag px_ctl040_kick"
# code changes during chaos (2 ns edges at 2.5 ms)
echo "--code 128 --code2 160 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag px_sw128_160"
echo "--code 128 --code2 100 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag px_sw128_100"
# glitchy multi-bit transitions through code 0 / 255, and a chattering LSB
echo "--code 127 --uisrc $ST/glitch_127to128_via0_1u.txt --tstop 5m --tsettle 2.6e-3 --tag px_glitch_via0_1u"
echo "--code 128 --uisrc $ST/glitch_128to127_via255_1u.txt --tstop 5m --tsettle 2.6e-3 --tag px_glitch_via255_1u"
echo "--code 127 --uisrc $ST/glitch_127to128_via0_50n.txt --tstop 5m --tsettle 2.6e-3 --tag px_glitch_via0_50n"
echo "--code 128 --uisrc $ST/chatter_bit0_1MHz.txt --tstop 5m --tsettle 2.6e-3 --tag px_chatter_bit0"
# start-up: 10 us ramp + reset (= px_nom128), 1 ms ramp + reset, and no reset at all
echo "--code 128 --tramp 1e-3 --trst 1.2e-3 --tstop 4m --tsettle 2e-3 --tag px_start_slowramp"
echo "--code 128 --no-reset --tstop 3m --tag px_start_noreset"
echo "--code 128 --no-reset --corner ss --temp=-40 --tstop 3m --tag px_start_noreset_ss_m40"
echo "--code 128 --no-reset --corner ff --temp 85 --tstop 3m --tag px_start_noreset_ff_85"
# pad loads behind the 500 ohm TT analog mux: 10x probe (default, = px_nom128), 1x probe, 10 kohm
echo "--code 128 --tstop 3m --load 1Meg,100p --tag px_load_1M_100p"
echo "--code 128 --tstop 3m --load 10k,15p --tag px_load_10k"
} | xargs -P "$J" -L 1 bash -c "an $PY scripts/sim_chua.py run $O \$0 \"\$@\" > /dev/null"
