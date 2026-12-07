#!/bin/bash
# Local mismatch (PDK sw_stat_mismatch=1, par=m) on the schematic netlist.
#  stage 1: 8 seeds at tt/27 and 8 at ss/-40, codes 128, 152, 176
#  stage 2: for every seed with a non-chaotic code in stage 1, codes 96..240 step 16
#  After each stage, every run that is not in a terminal class after 10 ms runs again for 20 ms
#  (scripts/rerun_20ms.py), and the 20 ms result replaces the 10 ms result in the summary.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_ROOT="${TOOLS_ROOT:-$ROOT/../tools}"   # umbrella toolchain (tools/env.sh, venvs, PDK)
source "$TOOLS_ROOT/env.sh"
PY="$TOOLS_ROOT/venv-gf180-analog/bin/python"
cd "$ROOT"
J="${JOBS:-12}"
RD="${RUNS_DIR:-$ROOT/sim/runs}"; export RUNS_DIR="$RD"
S="an $PY scripts/sim_chua.py mismatch --tstop 10m --jobs $J --outdir $RD"
export -f an; export ANALOG_PDK_ROOT CHUA_TOOLS ANALOG_PKGS
rerun20() {
  "$PY" scripts/rerun_20ms.py jobs "$1" \
     | xargs -r -P "$J" -L 1 bash -c "an $PY scripts/sim_chua.py run --tstop 20m --outdir $RD \$0 \"\$@\" > /dev/null"
  "$PY" scripts/rerun_20ms.py merge "$1" "$1"
}
$S --corners typical --temps 27 --seeds 1,2,3,4,5,6,7,8 --codes 128,152,176 --tag mm --summary sim/mm_tt27.json > sim/mismatch.log 2>&1 &
P1=$!
$S --corners ss --temps=-40 --seeds 11,12,13,14,15,16,17,18 --codes 128,152,176 --tag mm --summary sim/mm_ssm40.json >> sim/mismatch_ss.log 2>&1 &
P2=$!
wait $P1; wait $P2   # with set -e, a failed stage stops the script
rerun20 sim/mm_tt27.json
rerun20 sim/mm_ssm40.json
"$PY" - <<PYEOF > sim/mm_trim_jobs.txt
import json
for f, c, t in (("sim/mm_tt27.json", "typical", "27"), ("sim/mm_ssm40.json", "ss", "-40")):
    bad = sorted({r["seed"] for r in json.load(open(f)) if r["cls"] not in ("double-scroll", "single-scroll")})
    if bad:
        print(c, t, ",".join(map(str, bad)))
PYEOF
while read c t seeds; do
  $S --corners "$c" --temps="$t" --seeds "$seeds" --codes 96:240:16 --tag mmtrim \
     --summary "sim/mm_trim_${c}_${t}.json" >> sim/mismatch_trim.log 2>&1
  rerun20 "sim/mm_trim_${c}_${t}.json"
done < sim/mm_trim_jobs.txt
