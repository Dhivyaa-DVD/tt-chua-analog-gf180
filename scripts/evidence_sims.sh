#!/bin/bash
# Transistor-level evidence runs on the schematic netlist (typical, 27 C unless noted).
# Results: sim/runs/<tag>/{result.json,out.npy}; plots and numbers by scripts/plot_evidence.py ev
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
ST="$ROOT/sim/stim"
R() { an "$PY" scripts/sim_chua.py run --keep "$@" > /dev/null; }
# nominal double scroll, and sensitivity to a 25 uV kick at 4 ms on the attractor. The reference
# runs carry the kick source with zero amplitude, so both runs have the same time-step breakpoints.
# Code 40 (periodic, one lobe) is the control: the same kick must not make it diverge.
R --code 128 --tstop 10m --tkick 4e-3 --tag ev_nom128 &
R --code 128 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag ev_nom128_kick &
R --code 40 --tstop 6m --tkick 4e-3 --tag ev_ctl040 &
R --code 40 --tstop 6m --tkick 4e-3 --kick 1e-9 --tag ev_ctl040_kick &
# code changes during chaos (2 ns edges at 2.5 ms)
R --code 128 --code2 160 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag ev_sw128_160 &
R --code 128 --code2 100 --tswitch 2.5e-3 --tstop 5m --tsettle 2.6e-3 --tag ev_sw128_100 &
# glitchy multi-bit transitions through code 0 / 255, and a chattering LSB
R --code 127 --uisrc "$ST/glitch_127to128_via0_1u.txt" --tstop 5m --tsettle 2.6e-3 --tag ev_glitch_via0_1u &
R --code 128 --uisrc "$ST/glitch_128to127_via255_1u.txt" --tstop 5m --tsettle 2.6e-3 --tag ev_glitch_via255_1u &
R --code 127 --uisrc "$ST/glitch_127to128_via0_50n.txt" --tstop 5m --tsettle 2.6e-3 --tag ev_glitch_via0_50n &
R --code 128 --uisrc "$ST/chatter_bit0_1MHz.txt" --tstop 5m --tsettle 2.6e-3 --tag ev_chatter_bit0 &
wait
# start-up: 10 us ramp + reset (= ev_nom128), 1 ms ramp + reset, and no reset at all
R --code 128 --tramp 1e-3 --trst 1.2e-3 --tstop 4m --tsettle 2e-3 --tag ev_start_slowramp &
R --code 128 --no-reset --tstop 3m --tag ev_start_noreset &
R --code 128 --no-reset --corner ss --temp -40 --tstop 3m --tag ev_start_noreset_ss_m40 &
R --code 128 --no-reset --corner ff --temp 85 --tstop 3m --tag ev_start_noreset_ff_85 &
# pad loads behind the 500 ohm TT analog mux: 10x probe (default), 1x probe, 10 kohm
R --code 128 --tstop 3m --load 1Meg,100p --tag ev_load_1M_100p &
R --code 128 --tstop 3m --load 10k,15p --tag ev_load_10k &
wait
