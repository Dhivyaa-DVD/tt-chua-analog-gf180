#!/bin/bash
# Transistor-level evidence runs (typical, 27 C unless noted), on the schematic netlist (default, tags
# ev_*) or on the extracted netlist (--netlist pex: netlist/tt_um_chua_analog_gf180_pex_sim.spice,
# gear, largest time step 20 ns, 1 us rst_n edge, tags px_*).
# Results: sim/runs/<tag>/{result.json,out.npy}; plots and numbers by scripts/plot_evidence.py ev|px.
#   scripts/evidence_sims.sh [--netlist sch|pex]     (JOBS parallel ngspice runs, default 6)
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
ST="$ROOT/sim/stim"
J="${JOBS:-6}"
P=ev; O="--keep"
if [ "$1" = --netlist ] && [ "$2" = pex ]; then
  P=px; O="--netlist $ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice --rst-edge 1e-6 --method gear --tmax 20n --keep"
elif [ -n "$1" ] && ! { [ "$1" = --netlist ] && [ "$2" = sch ]; }; then
  echo "usage: scripts/evidence_sims.sh [--netlist sch|pex]" >&2; exit 2
fi
export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
{
# bias point (rst_n low) and nominal double scroll; sensitivity to a 1 nA x 100 ns kick into v1 at 4 ms,
# on the attractor. The reference runs carry the kick source with zero amplitude, so both runs have the
# same time-step breakpoints. Code 40 (periodic, one lobe) is the control: the same kick must not make
# it diverge.
echo "--op --code 128 --tag ${P}_op128"
echo "--code 128 --tstop 10m --tkick 4e-3 --tag ${P}_nom128"
echo "--code 128 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag ${P}_nom128_kick"
echo "--code 40 --tstop 6m --tkick 4e-3 --tag ${P}_ctl040"
echo "--code 40 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag ${P}_ctl040_kick"
# code changes during chaos (2 ns edges at 2.5 ms)
echo "--code 128 --code2 160 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag ${P}_sw128_160"
echo "--code 128 --code2 100 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag ${P}_sw128_100"
# glitchy multi-bit transitions through code 0 / 255, and a chattering LSB
echo "--code 127 --uisrc $ST/glitch_127to128_via0_1u.txt --tstop 5m --tsettle 2.6e-3 --tag ${P}_glitch_via0_1u"
echo "--code 128 --uisrc $ST/glitch_128to127_via255_1u.txt --tstop 5m --tsettle 2.6e-3 --tag ${P}_glitch_via255_1u"
echo "--code 127 --uisrc $ST/glitch_127to128_via0_50n.txt --tstop 5m --tsettle 2.6e-3 --tag ${P}_glitch_via0_50n"
echo "--code 128 --uisrc $ST/chatter_bit0_1MHz.txt --tstop 5m --tsettle 2.6e-3 --tag ${P}_chatter_bit0"
# start-up: 10 us ramp + reset (= the nominal run), 1 ms ramp + reset, and no reset at all
echo "--code 128 --tramp 1e-3 --trst 1.2e-3 --tstop 4m --tsettle 2e-3 --tag ${P}_start_slowramp"
echo "--code 128 --no-reset --tstop 3m --tag ${P}_start_noreset"
echo "--code 128 --no-reset --corner ss --temp=-40 --tstop 3m --tag ${P}_start_noreset_ss_m40"
echo "--code 128 --no-reset --corner ff --temp 85 --tstop 3m --tag ${P}_start_noreset_ff_85"
# pad loads behind the 500 ohm TT analog mux: 10x probe (default, = the nominal run), 1x probe, 10 kohm
echo "--code 128 --tstop 3m --load 1Meg,100p --tag ${P}_load_1M_100p"
echo "--code 128 --tstop 3m --load 10k,15p --tag ${P}_load_10k"
} | xargs -r -P "$J" -L 1 bash -c "an $PY scripts/sim_chua.py run $O \$0 \"\$@\" > /dev/null"
