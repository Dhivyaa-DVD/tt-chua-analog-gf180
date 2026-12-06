#!/bin/bash
# Post-layout simulations on the extracted netlist (magic C extraction from the GDS, real units).
# The simulated file is netlist/tt_um_chua_analog_gf180_pex_sim.spice: the extracted netlist with
# identical parallel MOSFETs merged into m=N instances (exact; scripts/lvs/merge_parallel.py).
# Integration: gear, largest time step 20 ns. The "conv" step checks this against 5 ns (and against
# trap 20 ns and gear 100 ns) and writes sim/evidence/timestep_convergence.md. A 100 ns step is not
# accurate enough: it makes some periodic windows look chaotic, and it can stop the trajectory on an
# unstable equilibrium.
#   scripts/pex_sims.sh [evidence|corners|equiv|conv|all]
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
N="$ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice"
STEP="${1:-all}"
J="${JOBS:-6}"
S="an $PY scripts/sim_chua.py"
O="--netlist $N --rst-edge 1e-6 --method gear --tmax 20n"
if [ "$STEP" = all ] || [ "$STEP" = evidence ]; then
  # nominal run and sensitivity: 1 nA x 100 ns kick into v1 at 4 ms, on the attractor. The reference
  # runs have the kick source with zero amplitude (same time-step breakpoints). Code 40 is periodic:
  # the control that must not diverge.
  $S run $O --code 128 --tstop 10m --keep --tkick 4e-3 --tag pex_nom128 &
  $S run $O --code 128 --tstop 6m --keep --tkick 4e-3 --kick 1e-9 --tag pex_nom128_kick &
  $S run $O --code 40 --tstop 6m --keep --tkick 4e-3 --tag pex_ctl040 &
  $S run $O --code 40 --tstop 6m --keep --tkick 4e-3 --kick 1e-9 --tag pex_ctl040_kick &
  wait
fi
if [ "$STEP" = all ] || [ "$STEP" = corners ]; then
  # stage 1: 5 process corners x 3 temperatures, codes 0..248 step 8, 10 ms each (classified over
  # 3.3..10 ms). stage 2: every cell that is not in a terminal class after 10 ms (fixed point,
  # stopped, large cycle, one-lobe periodic) runs again for 20 ms (classified over 6.7..20 ms), and
  # the 20 ms result replaces the 10 ms result.
  $S corners $O --codes 0:255:8 --corners typical,ff,ss,fs,sf --temps=-40,27,85 --tstop 10m --jobs "$J" \
     --tag pexcor --summary sim/corners_pex_10ms.json > sim/corners_pex.log 2>&1
  export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
  "$PY" scripts/rerun_20ms.py jobs sim/corners_pex_10ms.json \
     | xargs -P "$J" -L 1 bash -c "$S run $O --tstop 20m \$0 \"\$@\" > /dev/null"
  "$PY" scripts/rerun_20ms.py merge sim/corners_pex_10ms.json sim/corners_pex.json
fi
if [ "$STEP" = all ] || [ "$STEP" = equiv ]; then
  # merged vs full extracted netlist at a periodic code (waveforms comparable)
  for n in pex pex_sim; do
    $S run --netlist "$ROOT/netlist/tt_um_chua_analog_gf180_$n.spice" --rst-edge 1e-6 --method gear --tmax 20n \
       --code 40 --tstop 1m --keep --tag eqp_$n &
  done
  wait
  "$PY" scripts/merge_equiv.py sim/runs/eqp_pex sim/runs/eqp_pex_sim > sim/evidence/pex_merge_equivalence.txt
fi
if [ "$STEP" = all ] || [ "$STEP" = conv ]; then
  # time-step convergence: 8 cases, including the cases that a 100 ns step misclassified
  export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
  for cc in "typical 27 128" "typical 27 104" "ff -40 128" "fs -40 128" "fs -40 112" "fs -40 176" "sf 85 184" "ff 27 96"; do
    set -- $cc
    for st in "gear 5n" "gear 20n" "trap 20n" "gear 100n"; do
      set -- $cc $st
      echo "--corner $1 --temp=$2 --code $3 --method $4 --tmax $5 --tag conv_${1}_T${2}_c$3_$4_$5"
    done
  done | xargs -P "$J" -L 1 bash -c "$S run --netlist $N --rst-edge 1e-6 --tstop 10m --outdir sim/runs/conv \$0 \"\$@\" > /dev/null"
  "$PY" scripts/report_convergence.py > /dev/null
fi
