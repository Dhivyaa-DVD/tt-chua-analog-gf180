#!/bin/bash
# Post-layout simulations on the extracted netlist (magic C extraction from the GDS, ext2spice scale off).
# The simulated file is netlist/tt_um_chua_analog_gf180_pex_sim.spice: the extracted netlist with
# identical parallel MOSFETs merged into m=N instances (exact; scripts/lvs/merge_parallel.py).
# Integration: gear, largest time step 20 ns, 1 us rst_n edge. The "conv" step checks the step against
# 5 ns (and against trap 20 ns and gear 100 ns) and writes sim/evidence/timestep_convergence.md.
#   scripts/pex_sims.sh [evidence|corners|step5|equiv|conv|all]     (JOBS parallel ngspice runs, default 6)
#     evidence  the evidence runs of scripts/evidence_sims.sh on the extracted netlist (tags px_*)
#     corners   5 corners x -40/27/85 C x the codes in $CODES (default 112,128,144,152,176; CODES=all
#               gives 0..248 step 8), 10 ms; every cell that is not in a terminal class after 10 ms runs
#               again for 20 ms (scripts/rerun_20ms.py). Summary sim/corners_pex.json
#     equiv     merged against full extracted netlist at code 40 (sim/evidence/pex_merge_equivalence.txt)
#     step5     the non-chaotic cells of sim/evidence/corners_pex.json again for 20 ms with gear 5 ns (runs in
#               $RUNS_DIR, default sim/runs; sim/evidence/corners_pex_step5.md)
#     conv      time-step convergence, 11 cases x 4 integration settings, 10 ms (runs in $CONV_DIR,
#               default sim/runs/conv)
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
N="$ROOT/netlist/tt_um_chua_analog_gf180_pex_sim.spice"
STEP="${1:-all}"
J="${JOBS:-6}"
CODES="${CODES:-112,128,144,152,176}"
[ "$CODES" = all ] && CODES="0:255:8"
S="an $PY scripts/sim_chua.py"
X="--rst-edge 1e-6 --method gear --tmax 20n"
O="--netlist $N $X"
export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
if [ "$STEP" = all ] || [ "$STEP" = evidence ]; then
  JOBS="$J" scripts/evidence_sims.sh --netlist pex
fi
if [ "$STEP" = all ] || [ "$STEP" = corners ]; then
  # stage 1: 5 process corners x 3 temperatures x $CODES, 10 ms each (classified over 3.3..10 ms).
  # stage 2: every cell that is not in a terminal class after 10 ms (fixed point, stopped, large
  # cycle, one-lobe periodic) runs again for 20 ms (classified over 6.7..20 ms), and the 20 ms result
  # replaces the 10 ms result.
  RD="${RUNS_DIR:-$ROOT/sim/runs}"
  $S corners $O --codes "$CODES" --corners typical,ff,ss,fs,sf --temps=-40,27,85 --tstop 10m --jobs "$J" \
     --keep --outdir "$RD" --tag pexcor --summary sim/corners_pex_10ms.json > sim/corners_pex.log 2>&1
  RUNS_DIR="$RD" "$PY" scripts/rerun_20ms.py jobs sim/corners_pex_10ms.json \
     | xargs -r -P "$J" -L 1 bash -c "$S run $O --tstop 20m --keep --outdir $RD \$0 \"\$@\" > /dev/null"
  RUNS_DIR="$RD" "$PY" scripts/rerun_20ms.py merge sim/corners_pex_10ms.json sim/corners_pex.json
fi
if [ "$STEP" = all ] || [ "$STEP" = step5 ]; then
  RD="${RUNS_DIR:-$ROOT/sim/runs}"
  "$PY" scripts/report_step5.py jobs sim/evidence/corners_pex.json \
     | xargs -r -P "$J" -L 1 bash -c "$S run --netlist $N --rst-edge 1e-6 --method gear --tmax 5n --tstop 20m --keep --outdir $RD \$0 \"\$@\" > /dev/null"
  "$PY" scripts/report_step5.py report sim/evidence/corners_pex.json "$RD" sim/evidence/corners_pex_step5.md
fi
if [ "$STEP" = all ] || [ "$STEP" = equiv ]; then
  PIDS=""
  # merged vs full extracted netlist at a periodic code (waveforms comparable)
  for n in pex pex_sim; do
    $S run --netlist "$ROOT/netlist/tt_um_chua_analog_gf180_$n.spice" $X \
       --code 40 --tstop 1m --keep --tag eqp_$n &
    PIDS="$PIDS $!"
  done
  for p in $PIDS; do wait $p; done   # with set -e, a failed run stops the script
  "$PY" scripts/merge_equiv.py sim/runs/eqp_pex sim/runs/eqp_pex_sim > sim/evidence/pex_merge_equivalence.txt
fi
if [ "$STEP" = all ] || [ "$STEP" = conv ]; then
  CD="${CONV_DIR:-sim/runs/conv}"
  # time-step convergence: 11 cases. The first 8 include cases that a 100 ns step misclassified on the
  # 2x2 layout; the last 3 are periodic cells of the 1x2 corner table.
  for cc in "typical 27 128" "typical 27 104" "ff -40 128" "fs -40 128" "fs -40 112" "fs -40 176" "sf 85 184" "ff 27 96" \
            "typical 85 176" "ss -40 128" "ss -40 176"; do
    set -- $cc
    for st in "gear 5n" "gear 20n" "trap 20n" "gear 100n"; do
      set -- $cc $st
      echo "--corner $1 --temp=$2 --code $3 --method $4 --tmax $5 --tag conv_${1}_T${2}_c$3_$4_$5"
    done
  done | xargs -r -P "$J" -L 1 bash -c "$S run --netlist $N --rst-edge 1e-6 --tstop 10m --outdir $CD \$0 \"\$@\" > /dev/null"
  "$PY" scripts/report_convergence.py "$CD" > /dev/null
fi
