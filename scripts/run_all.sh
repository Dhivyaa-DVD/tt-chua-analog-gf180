#!/bin/bash
# Full flow for tt_um_chua_analog_gf180 (open-source tools only, via the tools/env.sh launchers).
#   scripts/run_all.sh [all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|corners|conv] [--netlist sch|pex]
# --netlist selects the netlist of the sims and reset steps: sch (schematic netlist) or pex (extracted
# netlist netlist/tt_um_chua_analog_gf180_pex_sim.spice, gear, largest time step 20 ns). Without it,
# "all" runs both, and a single sims or reset step runs the schematic netlist.
#   sims      evidence runs (scripts/evidence_sims.sh, plots by plot_evidence.py ev|px); schematic: also
#             the typical code sweep
#   reset     reset hold (45 conditions) and minimum rst_n pulse width (scripts/reset_tests.py)
#   mismatch  local mismatch on the schematic netlist
#   pex       the extracted-netlist evidence (= sims --netlist pex) and the merge equivalence
#   corners   extracted netlist: 5 corners x -40/27/85 C x $CODES (scripts/pex_sims.sh corners)
#             and its non-chaotic cells again with gear 5 ns (scripts/pex_sims.sh step5)
#   conv      time-step convergence on the extracted netlist (scripts/pex_sims.sh conv)
# The layout step rewrites gds/, mag/ and lef/, and the lvs step rewrites both extracted netlists in
# netlist/ (capacitor order can change; magic also writes new timestamps into the GDS and .mag). For a
# frozen layout, run them on a copy, or restore those files with git afterwards. The pv step needs
# build/layout/blocks.json from a layout build.
# Curated results are copied to sim/evidence/; working copies in sim/ are not tracked.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
STEP="${1:-all}"
NL=""
if [ "$2" = --netlist ]; then NL="$3"; elif [ "$1" = --netlist ]; then STEP=all; NL="$2"; fi
case "$NL" in ""|sch|pex) ;; *) echo "unknown netlist '$NL' (sch or pex)" >&2; exit 2 ;; esac
case "$STEP" in all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|corners|conv) ;;
  *) echo "unknown step '$STEP'" >&2; exit 2 ;; esac
cd "$ROOT"
run() { [ "$STEP" = all ] || [ "$STEP" = "$1" ]; }
# netlists of the sims and reset steps
nets() { if [ -n "$NL" ]; then echo "$NL"; elif [ "$STEP" = all ]; then echo "sch pex"; else echo sch; fi; }

if run netlist; then   # schematic netlist (simulation + LVS reference)
  "$PY" scripts/gen_netlist.py
fi
if run layout; then    # python -> magic: .mag/.gds/.lef + magic DRC (build/layout/magic_drc.txt)
  scripts/layout/build.sh
  cp build/layout/magic_drc.txt reports/
fi
if run lvs; then       # LVS from the GDS (strict W, device count check), both negative tests, PEX netlists
  scripts/lvs/run_lvs.sh
  cp build/lvs/lvs_report.txt build/lvs/lvs_summary.txt build/lvs/devcheck.txt reports/
  cp build/lvs_neg/strict.txt reports/lvs_negative_test_report.txt
  cp build/lvs_neg/devcheck.txt reports/lvs_negative_test_devcheck.txt
  cp build/lvs_neg2/strict.txt reports/lvs_negative_test2_report.txt
fi
if run pv; then        # GDS vs .mag XOR, tap distance, supply connectivity of the taps, free area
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
  cp "$W"/precheck/reports/* reports/precheck/
  # keep the copied reports free of local absolute paths: design paths relative to the design root
  sed -i -e "s#$ROOT/##g" -e "s#$(cd "$TOOLS_ROOT" && pwd)/pdk-precheck#\$PDK_ROOT#g" reports/precheck/*
  tail -25 reports/precheck/results.md
fi
if run sims; then
  for n in $(nets); do
    if [ "$n" = sch ]; then  # schematic evidence (typical, 27 C) + typical code sweep, 20 ms runs
      scripts/evidence_sims.sh > sim/evidence.log 2>&1
      "$PY" scripts/plot_evidence.py ev > /dev/null
      an "$PY" scripts/sim_chua.py sweep --codes 0:255:8 --tstop 20m --jobs "${JOBS:-6}" --tag sw \
         --summary sim/sweep_typical_27.json > sim/sweep.log 2>&1
      "$PY" scripts/report_sweep.py sim/sweep_typical_27.json sim/sweep_typical_27 "Schematic netlist, typical 27 °C, 20 ms runs"
      cp sim/sweep_typical_27.json sim/sweep_typical_27.md sim/sweep_typical_27.png sim/evidence/
    else                     # the same evidence runs on the extracted netlist (tags px_*)
      scripts/pex_sims.sh evidence > sim/pex.log 2>&1
      "$PY" scripts/plot_evidence.py px > /dev/null
    fi
  done
fi
if run reset; then     # reset hold (45 conditions) and minimum rst_n pulse width
  for n in $(nets); do
    an "$PY" scripts/reset_tests.py hold --netlist "$n"
    an "$PY" scripts/reset_tests.py pulse --netlist "$n"
    an "$PY" scripts/reset_tests.py report --netlist "$n" > /dev/null
    if [ "$n" = sch ]; then
      cp sim/reset_tests.md sim/reset_hold.json sim/reset_pulse.json sim/evidence/
    else
      cp sim/reset_pex.md sim/reset_pex_hold.json sim/reset_pex_pulse.json sim/evidence/
    fi
  done
fi
if run mismatch; then  # local mismatch, 8 seeds at tt/27 and 8 at ss/-40 (schematic netlist)
  scripts/mismatch_sims.sh
  "$PY" scripts/report_mismatch.py
  cp sim/mismatch.md sim/mismatch_stage1.md sim/mismatch_stage1.png sim/mm_stage1.json sim/evidence/
  if [ -f sim/mm_trim.json ]; then cp sim/mismatch_trim.md sim/mismatch_trim.png sim/mm_trim.json sim/evidence/; fi
fi
if [ "$STEP" = pex ]; then  # extracted-netlist evidence (in "all", the sims step runs it)
  scripts/pex_sims.sh evidence > sim/pex.log 2>&1
  "$PY" scripts/plot_evidence.py px > /dev/null
fi
if run pex; then       # merged against full extracted netlist (sim/evidence/pex_merge_equivalence.txt)
  scripts/pex_sims.sh equiv >> sim/pex.log 2>&1
fi
if run corners; then   # extracted netlist: 5 corners x -40/27/85 C x $CODES, 10 ms, 20 ms for non-terminal cells
  scripts/pex_sims.sh corners
  "$PY" scripts/report_sweep.py sim/corners_pex.json sim/corners_pex "Extracted netlist of the 1x2 layout, 15 corners, 10 ms runs, 20 ms for every cell that is not a fixed point, stopped, a large cycle or one-lobe periodic after 10 ms"
  cp sim/corners_pex.json sim/corners_pex.md sim/corners_pex.png sim/evidence/
  scripts/pex_sims.sh step5   # non-chaotic cells again with gear 5 ns (sim/evidence/corners_pex_step5.md)
fi
if run conv; then      # time-step convergence on the extracted netlist (sim/evidence/timestep_convergence.md)
  scripts/pex_sims.sh conv >> sim/pex.log 2>&1
fi
