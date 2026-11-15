#!/usr/bin/env bash
# Step 3 of the 10Nov bias study: bias in significance on the full workspace (all 16 categories).
#
#   bash run_full_10Nov.sh [--run] [--poi r_ttH,r_tHq] [--chunks 10] [--toys 100]
#
# Default is a DRY RUN. Workspace: ../../ws_prune0p001_ttHtHW_tHq-fiducial/workspace.root (0.1% pruned card).
# For each tested POI (null: POI = 0) the other strength is generated at 1 (SM) and profiled in the fit.
# Toys are split into CHUNKS independent runs of TOYS toys (seed 12345+k), NJOBS=8 in parallel;
# each chunk does setup (background-only fit to data_obs) -> generate -> fixed -> envelope.
# Output : 10Nov_full_<poi>_c<k>_<poi>_<other>_profiled1_<TOYS>toys/   logs: 10Nov_all_logs/full_<poi>_c<k>.log
# Summary: python3 summarize_full_10Nov.py
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
RUN=0; POIS=r_ttH,r_tHq; NCHUNK=10; NTOYS=100
while [[ $# -gt 0 ]]; do
  case "$1" in --run) RUN=1; shift ;; --poi) POIS="$2"; shift 2 ;; --chunks) NCHUNK="$2"; shift 2 ;; --toys) NTOYS="$2"; shift 2 ;;
               -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; *) echo "unknown option $1"; exit 1 ;; esac
done
NJOBS=${NJOBS:-8}
WS=$(cd "$HERE/../.." && pwd)/ws_prune0p001_ttHtHW_tHq-fiducial/workspace.root
[[ -f "$WS" ]] || { echo "missing $WS"; exit 1; }
LOGDIR="$HERE/10Nov_all_logs"; mkdir -p "$LOGDIR"
jobs=()
for poi in ${POIS//,/ }; do
  for ((k=0; k<NCHUNK; k++)); do
    py="python3 -B -u $HERE/RunBiasInSignificance_twoPOIs.py --inputWSFile $WS --label 10Nov_full_${poi}_c$k --nToys $NTOYS --POI $poi --otherMode profiled --otherValue 1 --dataset data_obs --MH 125.09 --seed $((12345+k)) --outDir $HERE"
    jobs+=("full_${poi}_c$k|$py --mode setup && $py --mode generate && $py --mode fixed && $py --mode envelope")
  done
done
if (( ! RUN )); then printf '+ %s\n' "${jobs[@]:0:2}" | cut -c1-400; echo "... ${#jobs[@]} jobs. DRY RUN: add --run to execute"; exit 0; fi
echo "Starting ${#jobs[@]} jobs, $NJOBS in parallel: $(date -Is)"
printf '%s\n' "${jobs[@]}" | xargs -P "$NJOBS" -I{} bash -c 'j="{}"; name=${j%%|*}; ( eval "${j#*|}" ) > '"$LOGDIR"'/$name.log 2>&1; echo "  $name finished (exit $?) $(date -Is)"'
echo "All done: $(date -Is)"
