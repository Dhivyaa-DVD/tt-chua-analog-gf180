#!/bin/bash
# Local mismatch (PDK sw_stat_mismatch=1, par=m) on the schematic netlist, 10 ms runs.
#  stage 1: 8 seeds at tt/27 and 8 at ss/-40, codes 128, 152, 176
#  stage 2: for every seed with a non-chaotic code in stage 1, codes 96..240 step 16
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/../tools/env.sh"
PY="$ROOT/../tools/venv-gf180-analog/bin/python"
cd "$ROOT"
J="${JOBS:-12}"
S="an $PY scripts/sim_chua.py mismatch --tstop 10m --jobs $J"
$S --corners typical --temps 27 --seeds 1,2,3,4,5,6,7,8 --codes 128,152,176 --tag mm --summary sim/mm_tt27.json > sim/mismatch.log 2>&1 &
$S --corners ss --temps=-40 --seeds 11,12,13,14,15,16,17,18 --codes 128,152,176 --tag mm --summary sim/mm_ssm40.json >> sim/mismatch_ss.log 2>&1 &
wait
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
done < sim/mm_trim_jobs.txt
