#!/bin/bash
# Post-layout simulations on the extracted netlist (magic C extraction from the GDS).
# The simulated file is netlist/tt_um_chua_analog_gf180_pex_sim.spice: the extracted netlist with
# identical parallel MOSFETs merged into m=N instances (exact; scripts/lvs/merge_parallel.py).
# Max time step 100 ns (20/50/100 ns give the same V1 amplitude within 0.05 %).
#   scripts/pex_sims.sh [evidence|corners|equiv|all]
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
cd "$ROOT"
N="$ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice"
STEP="${1:-all}"
J="${JOBS:-14}"
S="an $PY scripts/sim_chua.py"
O="--netlist $N --rst-edge 1e-6 --tmax 100n"
if [ "$STEP" = all ] || [ "$STEP" = evidence ]; then
  $S run $O --code 128 --tstop 10m --keep --tag pex_nom128 &
  $S run $O --code 128 --tstop 5m --keep --kick 1e-9 --tag pex_nom128_kick &
  wait
fi
if [ "$STEP" = all ] || [ "$STEP" = corners ]; then
  # 5 process corners x 3 temperatures, codes 0..248 step 8, 10 ms each (classified over 3.3..10 ms)
  $S corners $O --codes 0:255:8 --corners typical,ff,ss,fs,sf --temps=-40,27,85 --tstop 10m --jobs "$J" \
     --tag pexcor --summary sim/corners_pex.json > sim/corners_pex.log 2>&1
fi
if [ "$STEP" = all ] || [ "$STEP" = equiv ]; then
  # merged vs full extracted netlist at a periodic code (waveforms comparable) and at code 128
  for n in pex pex_sim; do
    $S run --netlist "$ROOT/netlist/tt_um_chua_analog_gf180_$n.spice" --rst-edge 1e-6 --tmax 100n --code 40 --tstop 1m --keep --tag eqp_$n &
  done
  wait
  "$PY" scripts/merge_equiv.py sim/runs/eqp_pex sim/runs/eqp_pex_sim > sim/evidence/pex_merge_equivalence.txt
fi
