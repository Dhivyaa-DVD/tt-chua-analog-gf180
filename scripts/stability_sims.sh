#!/bin/bash
# Stability evidence for tt_um_chua_analog_gf180 (schematic netlist).  Results go to
# sim/evidence/stability/<tag>_*.json; scripts/report_stability.py writes the tables.
#
#   scripts/stability_sims.sh <stage> [netlist] [tag]
#
# Stages (each one writes its own JSON summary):
#   corner128   code 128, 15 corners x VDPWR 3.0/3.3/3.6 V, 10 ms
#   window      codes 64..224 step 8, 15 corners at 3.3 V, 5 ms (window width and common code)
#   basin       code 128, 14 initial states, at typical 27, ss -40 and ff 85, 5 ms
#   noreset     power-up without reset, codes 96..160 step 8, 15 corners, 5 ms
#   excursion   code excursions 128->0->255->128 and a walk through every code, then 128
#   mismatch    sw_stat_mismatch: 32 seeds typical 27, 16 seeds ss -40, 16 seeds ff 85 at code 128,
#               10 ms; then a code sweep (96..176 step 16) for every seed that is not chaotic
#   persist     40 ms at code 128, typical 27; sensitivity: 1 nA kick at 4 ms on the attractor and
#               on a periodic control run
#   dac         DAC monotonicity under mismatch, 64 seeds at typical 27
# Simulation settings: gear, largest time step 20 ns, reltol 1e-4 (scripts/sim_chua.py defaults).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# outside an "an" shell, load the launchers; inside one keep its PDK_ROOT (env.sh would reset it)
command -v ngspice > /dev/null || source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
cd "$ROOT"
STAGE="$1"
NL="${2:-$ROOT/netlist/tt_um_chua_analog_gf180.spice}"
TAG="${3:-new}"
J="${JOBS:-6}"
E="$ROOT/sim/evidence/stability"
mkdir -p "$E"
# inside an "an" shell (ngspice on PATH) call python directly: parallel "an" launches can race
if command -v ngspice > /dev/null; then AN=""; else AN="an"; fi
S="$AN $PY scripts/sim_chua.py"
O="--netlist $NL --jobs $J"
ICS="0.01,0,0;-0.01,0,0;0.9,0.4,-0.6;-0.9,-0.4,0.6;-0.5,0.3,0.6;0.5,-0.3,-0.6;0.05,-0.45,0.7;-0.05,0.45,-0.7;0.5,0.1,0.2;-0.5,-0.1,-0.2;-0.9,-0.4,-0.5;0.9,0.4,0.5;0.3,0.3,0.9;-0.3,-0.3,-0.9"

case "$STAGE" in
corner128)
  $S corners $O --codes 128 --vdds 3.0,3.3,3.6 --tstop 10m --tag ${TAG}c128 --summary "$E/${TAG}_corner128.json" ;;
window)
  $S corners $O --codes 64:224:8 --tstop 5m --tag ${TAG}win --summary "$E/${TAG}_window.json" ;;
basin)
  for ct in "typical 27" "ss -40" "ff 85"; do set -- $ct
    $S basin $O --codes 128 --corner $1 --temp=$2 --ics "$ICS" --tstop 5m --tag ${TAG}bas \
       --summary "$E/${TAG}_basin_$1_$2.json"
  done ;;
noreset)
  $S corners $O --codes 96:160:8 --no-reset --tstop 5m --tag ${TAG}nr --summary "$E/${TAG}_noreset.json" ;;
excursion)
  W="$(cat sim/stim/walk_0_255_then_128.txt)"
  for ct in "typical 27" "ss -40" "ff 85"; do set -- $ct
    $S run $O --corner $1 --temp=$2 --code 128 --codesched "2m:0,4m:255,6m:128" --tstop 11m --tsettle 7e-3 \
       --tag ${TAG}exc_$1_$2 --summary "$E/${TAG}_exc_0_255_128_$1_$2.json" > /dev/null &
    $S run $O --corner $1 --temp=$2 --code 128 --codesched "$W" --tstop 17m --tsettle 13e-3 \
       --tag ${TAG}walk_$1_$2 --summary "$E/${TAG}_walk_$1_$2.json" > /dev/null &
    sleep 5
  done
  wait ;;
mismatch)
  $S mismatch $O --corners typical --temps 27 --seeds "$(seq -s, 1 32)" --codes 128 --tstop 10m \
     --tag ${TAG}mm --summary "$E/${TAG}_mm_typical_27.json"
  $S mismatch $O --corners ss --temps=-40 --seeds "$(seq -s, 101 116)" --codes 128 --tstop 10m \
     --tag ${TAG}mm --summary "$E/${TAG}_mm_ss_-40.json"
  $S mismatch $O --corners ff --temps 85 --seeds "$(seq -s, 201 216)" --codes 128 --tstop 10m \
     --tag ${TAG}mm --summary "$E/${TAG}_mm_ff_85.json"
  # window of every seed that is not chaotic at code 128
  "$PY" - "$E" "$TAG" > "$E/${TAG}_mm_trim_jobs.txt" <<'PYEOF'
import json, sys
E, T = sys.argv[1], sys.argv[2]
for c, t in (("typical", "27"), ("ss", "-40"), ("ff", "85")):
    bad = sorted({r["seed"] for r in json.load(open(f"{E}/{T}_mm_{c}_{t}.json")) if r["cls"] not in ("double-scroll", "single-scroll")})
    if bad:
        print(c, t, ",".join(map(str, bad)))
PYEOF
  while read c t seeds; do
    $S mismatch $O --corners "$c" --temps="$t" --seeds "$seeds" --codes 96:176:16 --tstop 10m --tag ${TAG}mmtrim \
       --summary "$E/${TAG}_mm_trim_${c}_${t}.json"
  done < "$E/${TAG}_mm_trim_jobs.txt" ;;
persist)
  $S run $O --code 128 --tstop 40m --tsettle 1e-3 --keep --tag ${TAG}persist40 --summary "$E/${TAG}_persist40.json" > /dev/null &
  sleep 5
  $S run $O --code 128 --tstop 8m --keep --tag ${TAG}ref8 --summary "$E/${TAG}_kick_ref.json" > /dev/null &
  sleep 5
  $S run $O --code 128 --tstop 8m --keep --kick 1e-9 --tkick 4e-3 --tag ${TAG}kick8 --summary "$E/${TAG}_kick.json" > /dev/null &
  sleep 5
  $S run $O --code "${PERIODIC_CODE:-200}" --tstop 8m --keep --tag ${TAG}pref8 --summary "$E/${TAG}_pkick_ref.json" > /dev/null &
  sleep 5
  $S run $O --code "${PERIODIC_CODE:-200}" --tstop 8m --keep --kick 1e-9 --tkick 4e-3 --tag ${TAG}pkick8 \
     --summary "$E/${TAG}_pkick.json" > /dev/null &
  wait
  # V1 difference between each kicked run and its reference (same time grid)
  "$PY" - "$ROOT/sim/runs" "$TAG" "${PERIODIC_CODE:-200}" > "$E/${TAG}_kick_divergence.json" <<'PYEOF'
import json, sys, numpy as np
R, T, P = sys.argv[1:4]
out = {}
for name, ref, kick in (("code 128", "ref8", "kick8"), (f"code {P} (periodic control)", "pref8", "pkick8")):
    a, b = np.load(f"{R}/{T}{ref}/out.npy"), np.load(f"{R}/{T}{kick}/out.npy")
    n = min(len(a), len(b)); t = a[:n, 0]
    d = np.abs((a[:n, 1] - a[:n, 4]) - (b[:n, 1] - b[:n, 4]))
    w = t > 4.1e-3
    out[name] = dict(max_dv1=float(d[w].max()), end_dv1=float(d[t > t[-1] - 0.5e-3].max()))
print(json.dumps(out, indent=1))
PYEOF
  ;;
dac)
  $AN "$PY" scripts/dac_mc.py --netlist "$NL" --seeds 1:64 --jobs "$J" --out "$E/${TAG}_dac_mc.json" ;;
*)
  echo "unknown stage $STAGE"; exit 1 ;;
esac
