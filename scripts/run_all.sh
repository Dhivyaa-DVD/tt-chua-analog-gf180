#!/bin/bash
# Full flow for tt_um_chua_analog_gf180 (open-source tools only, via tools/env.sh launchers).
#   scripts/run_all.sh [all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|corners]
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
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
  cp build/lvs_neg2/strict.txt reports/lvs_negative_test2_report.txt
fi
if run pv; then        # GDS vs .mag XOR, tap distance, supply connectivity of the taps
  scripts/pv/run_pv.sh
fi
if run precheck; then  # Tiny Tapeout precheck (includes KLayout gf180mcu.drc full deck + antenna)
  W="$ROOT/build/precheck"
  rm -rf "$W"; mkdir -p "$W"
  cp -r "$TOOLS_ROOT/build/tt-chua-gf/tt/precheck" "$W/precheck"
  ln -sfn "$TOOLS_ROOT/build/tt-chua-gf/tt/tech" "$W/tech"
  rm -rf "$W/precheck/reports"; mkdir -p "$W/precheck/reports"
  cp src/project.v gds/tt_um_chua_analog_gf180.v
  pc "cd $W/precheck && python precheck.py --gds $ROOT/gds/tt_um_chua_analog_gf180.gds --tech gf180mcuD" \
     > "$W/precheck.log" 2>&1 || echo "PRECHECK FAILED (see $W/precheck.log)"
  mkdir -p reports/precheck
  cp "$W"/precheck/reports/* "$W/precheck.log" reports/precheck/
  # keep the copied reports free of local absolute paths: design paths relative to the design root
  sed -i -e "s#$ROOT/##g" -e "s#$(cd "$TOOLS_ROOT" && pwd)/pdk-precheck#\$PDK_ROOT#g" reports/precheck/*
  tail -25 reports/precheck/results.md
fi
if run sims; then      # schematic evidence (typical, 27 C) + typical code sweep, 20 ms runs
  scripts/evidence_sims.sh > sim/evidence.log 2>&1
  "$PY" scripts/plot_evidence.py ev > /dev/null
  an "$PY" scripts/sim_chua.py sweep --codes 0:255:8 --tstop 20m --jobs 6 --tag sw --summary sim/sweep_typical_27.json > sim/sweep.log 2>&1
  "$PY" scripts/report_sweep.py sim/sweep_typical_27.json sim/sweep_typical_27 "Schematic netlist, typical 27 °C, 20 ms runs"
  cp sim/sweep_typical_27.json sim/sweep_typical_27.md sim/sweep_typical_27.png sim/evidence/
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
  cp sim/mismatch*.md sim/mismatch*.png sim/mm_stage1.json sim/mm_trim.json sim/evidence/ 2>/dev/null || true
fi
if run pex; then       # post-layout evidence, merge equivalence and time-step convergence (extracted netlist)
  scripts/pex_sims.sh evidence > sim/pex.log 2>&1
  scripts/pex_sims.sh equiv >> sim/pex.log 2>&1
  scripts/pex_sims.sh conv >> sim/pex.log 2>&1
  "$PY" scripts/plot_evidence.py pex > /dev/null
fi
if run corners; then   # extracted netlist: 5 corners x -40/27/85 C, codes 0..248 step 8, 10 ms, 20 ms for non-terminal cells
  scripts/pex_sims.sh corners
  "$PY" scripts/report_sweep.py sim/corners_pex.json sim/corners_pex "Extracted netlist, 15 corners, 10 ms runs, 20 ms for every cell that is not a fixed point, stopped, a large cycle or one-lobe periodic after 10 ms"
  cp sim/corners_pex.json sim/corners_pex.md sim/corners_pex.png sim/evidence/
fi
