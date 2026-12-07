#!/bin/bash
# Stability evidence for tt_um_chua_analog_gf180 (schematic netlist with the back-annotated node
# capacitances, netlist/tt_um_chua_analog_gf180_cpar.spice).  Each stage writes one JSON summary to
# sim/evidence/stability/<stage>.json; scripts/report_stability.py writes the tables (report.md).
#
#   scripts/stability_sims.sh <stage> [netlist]        JOBS parallel ngspice runs (default 6)
#
# Transient stages (job lists from scripts/stability_jobs.py; gear, largest step 20 ns, every run 20 ms
# or 20 ms after the last disturbance, rule RL):
#   corner128   code 128, 15 corners x VDPWR 3.0/3.3/3.6 V                                  (C1, C2)
#   window      codes 64..224 step 8 and 112..144 step 4, 15 corners at 3.3 V          (C3, C4, C5)
#   windowx     codes 0, 16, 32, 48 / 232..255 for corners still functional at 64 / 224
#   edges       bisection to one code of every edge within 40 codes of 128 (C4)
#   c3          codes 120..136 at 3.0/3.6 V for corners not chaotic at 128                     (C3)
#   basin       14 initial states x typical 27, ss -40, ff 85                                  (P2)
#   noreset     power-up without reset, codes 96..160 step 8, 15 corners                       (P2)
#   excursion   code 128 -> 0 -> 255 -> 128 and a walk through every code, then 20 ms at 128
#   mismatch    PDK mismatch at code 128: 32 dice typical 27, 16 ss -40, 16 ff 85 at 3.3 V, plus 16
#               supplementary dice (fs, sf at 27 C, 3.0 and 3.6 V)                             (MM)
#   mmsweep     codes 96..176 step 4 for every die that is not double scroll at 128      (M1, M2, M3)
#   persist     40 ms at typical 27 and at the 2 corners and 2 dice nearest a window edge     (P3)
#   long        100 ms at typical 27 (background run)                                          (P3)
#   kick        1 nA x 100 ns kick into v1 at 4 ms, at 128 and at a periodic control code
#   tstep       gear 20 ns, gear 5 ns and trap 20 ns on 8 cases
#   confirm     gear 5 ns rerun of every non-chaotic cell that counts against acceptance (C2, C4 edge
#               cells, M1, P2, P3, excursion, RB); the report uses the 5 ns class and lists both
#   xcorner     MOS ss/ff x resistor ff/ss x -40/85 C, VH with fast and VL with slow resistors  (RB)
#   ramp        supply ramps of 1 ms and 10 ms, rst_n tied to the supply, 15 corners           (RB)
#   biaspin     ua[3] with 10 MOhm, 1 MOhm, +-100 nA, 10 mV 100 kHz tone; 3 corners            (RB)
#   supply      100 mV step up and down, 50 mV 100 kHz ripple; typical 27 and ss -40           (RB)
# DC stages (scripts/dc_stages.py, scripts/dac_mc.py):
#   equil       equilibria and their stability, 15 corners x 3 supplies                        (P1)
#   equilmm     the same for every mismatch die at code 128                                     (P1)
#   dcmc        DC Monte Carlo, 1000 dice; gcode: G of the R OTA against the code
#   dac         DAC monotonicity under mismatch, 64 seeds at typical 27
#   limcorners  nominal DC parameters (limiter threshold) per corner; mmparams: the same per mismatch die
#   map         dcmc -> edge margins and sensitivity ranking (needs dcmc, gcode and the code sweep)
# Bookkeeping: area (gate area by block, new and legacy core), pick (cases for persist, kick, tstep),
#   report (scripts/report_stability.py: report.md, acceptance.json)
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
# outside an "an" shell, load the launchers; inside one keep its PDK_ROOT (env.sh would reset it)
command -v ngspice > /dev/null || source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
STAGE="$1"
NL="${2:-$ROOT/netlist/tt_um_chua_analog_gf180_cpar.spice}"
J="${JOBS:-6}"
E="$ROOT/sim/evidence/stability"
R="$ROOT/sim/runs"
mkdir -p "$E" "$R"
# inside an "an" shell (ngspice on PATH) call python directly: parallel "an" launches can race
if command -v ngspice > /dev/null; then AN=""; else AN="an"; fi
S="$AN $PY scripts/sim_chua.py"
NOPT=""; [ -n "$2" ] && NOPT="--netlist $NL"

run_jobs() {   # run_jobs <stage> <summary.json>: job list from stability_jobs.py, then sim_chua.py jobs
  local jf="$R/jobs_$1.jsonl"
  "$PY" scripts/stability_jobs.py "$1" --evidence "$E" $NOPT > "$jf"
  if [ ! -s "$jf" ]; then echo "[]" > "$2"; return; fi
  $S jobs --jobfile "$jf" --jobs "$J" --summary "$2"
}

merge() {      # merge <into.json> <new.json>: append the runs of new.json to into.json
  "$PY" - "$1" "$2" <<'PYEOF'
import json, os, sys
a = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else []
a += json.load(open(sys.argv[2]))
json.dump(a, open(sys.argv[1], "w"), indent=1)
PYEOF
}

COND() {       # corner:temp:vdd list for the equil stage
  for c in typical ff ss fs sf; do for t in -40 27 85; do for v in 3.0 3.3 3.6; do printf "%s:%s:%s," $c $t $v; done; done; done
}

case "$STAGE" in
corner128|window|basin|noreset|excursion|mismatch|mmsweep|persist|long|tstep|xcorner|ramp|biaspin|supply|c3)
  run_jobs "$STAGE" "$E/$STAGE.json" ;;
confirm)
  run_jobs confirm "$R/confirm_new.json"; merge "$E/confirm5n.json" "$R/confirm_new.json" ;;
kick)
  run_jobs kick "$E/kick.json"
  # V1 difference between each kicked run and its reference (same time grid)
  "$PY" - "$R" "$E" > "$E/kick_divergence.json" <<'PYEOF'
import json, sys, numpy as np
R, E = sys.argv[1:3]
out = {}
for r in json.load(open(f"{E}/kick.json")):
    if not r["tag"].startswith("stkick_"):
        continue
    c = r["code"]
    a, b = np.load(f"{R}/stkref_c{c:03d}/out.npy"), np.load(f"{R}/stkick_c{c:03d}/out.npy")
    n = min(len(a), len(b)); t = a[:n, 0]
    d = np.abs((a[:n, 1] - a[:n, 4]) - (b[:n, 1] - b[:n, 4]))
    out[str(c)] = dict(max_dv1_after_kick=float(d[t > 4.1e-3].max()), dv1_last_1ms=float(d[t > t[-1] - 1e-3].max()),
                       dv1_before_kick=float(d[t < 4e-3].max()))
print(json.dumps(out, indent=1))
PYEOF
  ;;
windowx)
  run_jobs windowx "$R/windowx.json"; merge "$E/window.json" "$R/windowx.json" ;;
edges)
  # bisection rounds until both edges of every corner are known to one code
  [ -f "$E/edges.json" ] || echo "[]" > "$E/edges.json"
  for round in 1 2 3 4 5 6; do
    run_jobs edges "$R/edges_round.json"
    [ "$(cat "$R/edges_round.json")" = "[]" ] && break
    merge "$E/edges.json" "$R/edges_round.json"
  done ;;
equil)
  C="$(COND)"; $AN "$PY" scripts/dc_stages.py equil --conds "${C%,}" --netlist "$NL" --jobs "$J" --tmp "$R/dc" \
     --out "$E/equil.json" ;;
equilmm)
  C="$("$PY" -c "import json; print(','.join(f\"{r['corner']}:{r['temp']}:{r['vdd']}:{r['seed']}\" for r in json.load(open('$E/mismatch.json'))))")"
  $AN "$PY" scripts/dc_stages.py equil --conds "$C" --netlist "$NL" --jobs "$J" --tmp "$R/dc" --out "$E/equil_mismatch.json" ;;
dcmc)
  $AN "$PY" scripts/dc_stages.py dcmc --seeds 1:1000 --netlist "$NL" --jobs "$J" --tmp "$R/dc" --out "$E/dcmc.json"
  $AN "$PY" scripts/dc_stages.py gcode --netlist "$NL" --tmp "$R/dc" --out "$E/gcode.json" ;;
limcorners)
  # nominal limiter threshold and DC parameters per corner (3.3 V)
  C="$(for c in typical ff ss fs sf; do for t in -40 27 85; do printf "%s:%s:3.3," $c $t; done; done)"
  $AN "$PY" scripts/dc_stages.py params --conds "${C%,}" --netlist "$NL" --jobs "$J" --tmp "$R/dc" --out "$E/limiter_corners.json" ;;
mmparams)
  # DC parameters of every mismatch die (for the persist pick and the check of the dcmc mapping)
  C="$("$PY" -c "import json; print(','.join(f\"{r['corner']}:{r['temp']}:{r['vdd']}:{r['seed']}\" for r in json.load(open('$E/mismatch.json'))))")"
  $AN "$PY" scripts/dc_stages.py params --conds "$C" --netlist "$NL" --jobs "$J" --tmp "$R/dc" --out "$E/mm_params.json" ;;
map)
  # dcmc -> edge margins; nominal edges at typical 27 C from the code sweep
  EDG="$("$PY" -c "
import sys; sys.path.insert(0, 'scripts')
import report_stability as rs
e = rs.edges_of(rs.runs_vn(rs.Ev('$E')), 'typical', 27); print(f\"{e['lo']['edge']},{e['hi']['edge']}\")")"
  "$PY" scripts/dc_stages.py map --dcmc "$E/dcmc.json" --gcode "$E/gcode.json" --edges "$EDG" --out "$E/dcmc_map.json" ;;
area)
  "$PY" scripts/gen_netlist.py --area --json "$E/area.json"
  git show "${LEGACY_REF:-main}:netlist/tt_um_chua_analog_gf180.spice" > "$R/legacy.spice"
  "$PY" scripts/gen_netlist.py --area-of "$R/legacy.spice" --json "$E/area_legacy.json" ;;
pick)
  "$PY" scripts/report_stability.py --dir "$E" --pick ;;
report)
  "$PY" scripts/report_stability.py --dir "$E" ;;
dac)
  $AN "$PY" scripts/dac_mc.py --netlist "$NL" --seeds 1:64 --jobs "$J" --tmp "$R" --out "$E/dac_mc.json" ;;
*)
  echo "unknown stage $STAGE"; exit 1 ;;
esac
