#!/usr/bin/env bash
# Step 1 of the 10Nov bias study: nominal bias of r_ttH in the 8 ttH categories (r_tHq fixed at 1).
#
#   bash run_all_10Nov.sh [--run] [--only ttH_had_1,ttH_lep_2] [--step all|toys|fits|plots|summary]
#
# Default is a DRY RUN. NJOBS=6 categories in parallel (each category runs its fits one after the other).
# Inputs : ../inputs_DCB_10Nov/Datacard_<cat>_ttHtHW_tHq-fiducial.root   (inputs_DCB_10Nov/make_inputs.sh)
# rMin   : rmin_positivity_10Nov.json (0.8 x positivity floor, rmin_positivity_10Nov.py)
# Grid   : r_ttH = 1,2,3; also 0 for ttH_had_3 and ttH_had_4 (floor >= 2.9 sigma below 0)
# All envelope functions, 1000 toys each, seed 12345, MH 125.09.
# Output : BiasStudy_10Nov_<cat>/full_rMin<..>_rMax15_n1000_seed12345/   logs: BiasStudy_10Nov_all_logs/<cat>.log
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
RUN=(); ONLY=""; STEP=all
while [[ $# -gt 0 ]]; do
  case "$1" in --run) RUN=(--run); shift ;; --only) ONLY="$2"; shift 2 ;; --step) STEP="$2"; shift 2 ;;
               -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; *) echo "unknown option $1"; exit 1 ;; esac
done
NJOBS=${NJOBS:-6}
LOGDIR="$HERE/BiasStudy_10Nov_all_logs"; mkdir -p "$LOGDIR"
CATS=(ttH_had_1 ttH_had_2 ttH_had_3 ttH_had_4 ttH_lep_1 ttH_lep_2 ttH_lep_3 ttH_lep_4)
[[ -n "$ONLY" ]] && IFS=, read -ra CATS <<< "$ONLY"
jobs=()
for cat in "${CATS[@]}"; do
  rmin=$(python3 -c "import json,sys; print(json.load(open('rmin_positivity_10Nov.json'))['categories'][sys.argv[1]]['rMin'])" "$cat") || exit 1
  grid=1,2,3; [[ $cat == ttH_had_3 || $cat == ttH_had_4 ]] && grid=0,1,2,3
  jobs+=("bash $HERE/run_bias_ttH_enriched.sh --category $cat --stage full --step $STEP --grid $grid --rmin $rmin --inputs ../inputs_DCB_10Nov:ttHtHW_tHq-fiducial --tag _10Nov --mH 125.09 --seed 12345 ${RUN[*]-}")
done
if (( ${#RUN[@]} == 0 )); then
  for j in "${jobs[@]}"; do eval "$j" | sed -n '/Category/,/Mode/p'; done; echo "DRY RUN: add --run to execute"; exit 0
fi
echo "Starting ${#jobs[@]} categories, $NJOBS in parallel: $(date -Is)"
printf '%s\n' "${jobs[@]}" | xargs -P "$NJOBS" -I{} bash -c 'cat=$(echo "{}" | sed "s/.*--category \([^ ]*\).*/\1/"); {} > '"$LOGDIR"'/$cat.log 2>&1; echo "  $cat finished (exit $?) $(date -Is)"'
echo "All done: $(date -Is)"
