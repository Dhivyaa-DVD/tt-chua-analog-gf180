#!/bin/bash
# Post-layout simulations on the extracted netlist (magic C extraction from the GDS, ext2spice scale off).
# The simulated file is netlist/tt_um_chua_analog_gf180_pex_sim.spice: the extracted netlist with
# identical parallel MOSFETs merged into m=N instances (exact; scripts/lvs/merge_parallel.py).
# Gear integration, largest time step 20 ns, 1 us rst_n edge (the settings of every 1x2 evidence run).
#   scripts/pex_sims.sh [evidence|corners|equiv|all]
#     evidence  the 1x2 evidence runs (scripts/pex_evidence_1x2.sh, tags px_*)
#     corners   5 corners x -40/27/85 C x codes 112,128,144,152,176, 10 ms (scripts/corner_pool_1x2.py)
#     equiv     merged against full extracted netlist at code 40 (sim/evidence/pex_merge_equivalence.txt)
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
cd "$ROOT"
STEP="${1:-all}"
S="an $PY scripts/sim_chua.py"
if [ "$STEP" = all ] || [ "$STEP" = evidence ]; then
  scripts/pex_evidence_1x2.sh
fi
if [ "$STEP" = all ] || [ "$STEP" = corners ]; then
  "$PY" scripts/corner_pool_1x2.py
fi
if [ "$STEP" = all ] || [ "$STEP" = equiv ]; then
  for n in pex pex_sim; do
    $S run --netlist "$ROOT/netlist/tt_um_chua_analog_gf180_$n.spice" --rst-edge 1e-6 --method gear --tmax 20n \
       --code 40 --tstop 1m --keep --tag eqp_$n &
  done
  wait
  "$PY" scripts/merge_equiv.py sim/runs/eqp_pex sim/runs/eqp_pex_sim > sim/evidence/pex_merge_equivalence.txt
fi
