#!/bin/bash
# Full flow for tt_um_chua_analog_gf180 (open-source tools only, via tools/env.sh launchers).
#   scripts/run_all.sh [all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|reset1x2|corners]
# The extracted-netlist steps (pex, reset1x2, corners) use the 1x2 evidence scripts:
#   pex       scripts/pex_evidence_1x2.sh, merge equivalence, plots (sim/evidence/px_*)
#   reset1x2  scripts/reset_pex_1x2.py hold, pulse, reclass, report (sim/evidence/reset_pex_1x2.*)
#   corners   scripts/corner_pool_1x2.py (75 runs, 10 ms), the 20 ms runs of the two cells that collapse
#             late, and scripts/compare_corners_1x2.py against sim/evidence/corners_pex_2x2_ref.json
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
STEP="${1:-all}"
cd "$ROOT"
run() { [ "$STEP" = all ] || [ "$STEP" = "$1" ]; }

if run netlist; then   # schematic netlist (simulation + LVS reference)
  python3 scripts/gen_netlist.py
fi
if run layout; then    # python -> magic: .mag/.gds/.lef + magic DRC (build/layout/magic_drc.txt)
  scripts/layout/build.sh
  cp build/layout/magic_drc.txt reports/
fi
if run lvs; then       # LVS from the GDS (strict W, device count check), PEX netlists
  scripts/lvs/run_lvs.sh
  cp build/lvs/lvs_report.txt build/lvs/lvs_summary.txt build/lvs/devcheck.txt reports/
  cp build/lvs_neg/strict.txt reports/lvs_negative_test_report.txt
fi
if run pv; then        # GDS vs .mag XOR, tap distance, supply connectivity of the taps
  scripts/pv/run_pv.sh
fi
if run precheck; then  # Tiny Tapeout precheck (includes KLayout gf180mcu.drc full deck + antenna)
  W="$ROOT/build/precheck"
  rm -rf "$W"; mkdir -p "$W"
  cp -r "$ROOT/../tools/build/tt-chua-gf/tt/precheck" "$W/precheck"
  ln -sfn "$ROOT/../tools/build/tt-chua-gf/tt/tech" "$W/tech"
  rm -rf "$W/precheck/reports"; mkdir -p "$W/precheck/reports"
  cp src/project.v gds/tt_um_chua_analog_gf180.v
  pc "cd $W/precheck && python precheck.py --gds $ROOT/gds/tt_um_chua_analog_gf180.gds --tech gf180mcuD" \
     > "$W/precheck.log" 2>&1 || echo "PRECHECK FAILED (see $W/precheck.log)"
  mkdir -p reports/precheck
  cp "$W"/precheck/reports/* "$W/precheck.log" reports/precheck/
  # keep the copied reports free of local absolute paths: design paths relative to the design root
  sed -i -e "s#$ROOT/##g" -e "s#$(cd "$ROOT/.." && pwd)/tools/pdk-precheck#\$PDK_ROOT#g" reports/precheck/*
  tail -25 reports/precheck/results.md
fi
if run sims; then      # schematic evidence (typical, 27 C) + typical code sweep, 10 ms runs
  scripts/evidence_sims.sh > sim/evidence.log 2>&1
  "$PY" scripts/plot_evidence.py ev > /dev/null
  an "$PY" scripts/sim_chua.py sweep --codes 0:255:8 --tstop 10m --jobs 16 --tag sw --summary sim/sweep_typical_27.json > sim/sweep.log 2>&1
  "$PY" scripts/report_sweep.py sim/sweep_typical_27.json sim/sweep_typical_27 "Schematic netlist, typical 27 °C, 10 ms runs"
  cp sim/sweep_typical_27.md sim/sweep_typical_27.png sim/evidence/
fi
if run reset; then     # reset hold (45 corners) and minimum rst_n pulse width
  an "$PY" scripts/reset_tests.py hold
  an "$PY" scripts/reset_tests.py pulse
  an "$PY" scripts/reset_tests.py report > /dev/null
  cp sim/reset_tests.md sim/reset_hold.json sim/reset_pulse.json sim/evidence/
fi
if run mismatch; then  # local mismatch, 8 seeds at tt/27 and 8 at ss/-40
  scripts/mismatch_sims.sh
  "$PY" scripts/report_mismatch.py
  cp sim/mismatch*.md sim/mismatch*.png sim/evidence/ 2>/dev/null || true
fi
if run pex; then       # post-layout evidence of the 1x2 layout and merge equivalence (extracted netlist)
  scripts/pex_sims.sh evidence > sim/pex.log 2>&1
  scripts/pex_sims.sh equiv >> sim/pex.log 2>&1
  "$PY" scripts/plot_evidence.py px > /dev/null
fi
if run reset1x2; then  # reset hold (45 conditions) and pulse width on the extracted 1x2 netlist
  for m in hold pulse reclass report; do an "$PY" scripts/reset_pex_1x2.py $m > /dev/null; done
fi
if run corners; then   # extracted 1x2 netlist: 5 corners x -40/27/85 C x 5 codes, 10 ms (20 ms where extended)
  "$PY" scripts/corner_pool_1x2.py > build/corner_pool.log 2>&1
  for p in "ss -40" "typical 85"; do
    set -- $p
    an "$PY" scripts/sim_chua.py run --netlist netlist/tt_um_chua_analog_gf180_pex_sim.spice --rst-edge 1e-6 \
       --method gear --tmax 20n --corner $1 --temp=$2 --code 176 --tstop 20m --keep --outdir build/cor1x2_20ms \
       --tag pexcor_$1_T$2_c176_20ms > /dev/null
  done
  "$PY" scripts/compare_corners_1x2.py cmp build/cor1x2 build/cor1x2_20ms sim/evidence/corners_pex_2x2_ref.json \
     sim/evidence/corners_pex_1x2_vs_2x2.md sim/evidence/corners_pex_1x2.json > /dev/null
fi
