#!/usr/bin/env bash
# Step 2 of the 10Nov bias study: bias in significance of r_tHq in the 6 tH categories (HIG-22-012 method).
#
#   bash run_all_10Nov.sh [--run] [--only tH_had_1,tH_lep_2] [--stage all|setup|generate|fixed|envelope|plots] [--toys N] [--other profiled|fixed]
#
# Default is a DRY RUN. NJOBS=6 categories in parallel (each runs its stages one after the other).
# Inputs : ../inputs_DCB_10Nov/Datacard_<cat>_ttHtHW_tHq-fiducial.root   (inputs_DCB_10Nov/make_inputs.sh)
# Test   : r_tHq (null: r_tHq = 0); r_ttH generated at the SM value 1 and, with --other profiled (default), floating in the
#          fit, or with --other fixed, fixed at 1 (in one category tHq and ttH share the peak, so a floating r_ttH absorbs it).
# Setup  : background-only fit (both strengths frozen) to data_obs, as in the earlier allCats study -> best-fit pdfindex.
# Toys   : 1000, generated with the best-fit function; significance with pdfindex fixed vs floating (envelope).
# Output : 10Nov_<cat>_r_tHq_r_ttH_<other>1_<N>toys/   logs: 10Nov_all_logs/<cat>[_fixed].log
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
RUN=0; ONLY=""; STAGE=all; NTOYS=1000; OTHER=profiled
while [[ $# -gt 0 ]]; do
  case "$1" in --run) RUN=1; shift ;; --only) ONLY="$2"; shift 2 ;; --stage) STAGE="$2"; shift 2 ;; --toys) NTOYS="$2"; shift 2 ;; --other) OTHER="$2"; shift 2 ;;
               -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; *) echo "unknown option $1"; exit 1 ;; esac
done
NJOBS=${NJOBS:-6}
LOGDIR="$HERE/10Nov_all_logs"; mkdir -p "$LOGDIR"
CATS=(tH_had_1 tH_had_2 tH_had_3 tH_had_4 tH_lep_1 tH_lep_2)
[[ -n "$ONLY" ]] && IFS=, read -ra CATS <<< "$ONLY"
jobs=()
for cat in "${CATS[@]}"; do
  ws="$HERE/../inputs_DCB_10Nov/Datacard_${cat}_ttHtHW_tHq-fiducial.root"
  [[ -f "$ws" ]] || { echo "missing $ws"; exit 1; }
  if [[ $OTHER == profiled ]]; then
    jobs+=("bash $HERE/run_bias_study_local.sh -w $ws -l 10Nov_$cat -n $NTOYS -c tHq -v 1 -D data_obs -S $STAGE -m 125.09 -s 12345")
  else  # run_bias_study_local.sh always profiles the other strength for -c tHq, so call the stages directly
    py="python3 -B -u $HERE/RunBiasInSignificance_twoPOIs.py --inputWSFile $ws --label 10Nov_$cat --nToys $NTOYS --POI r_tHq --otherMode fixed --otherValue 1 --dataset data_obs --MH 125.09 --seed 12345 --outDir $HERE"
    steps=$STAGE; [[ $STAGE == all ]] && steps="setup generate fixed envelope plots"
    cmd=""; for st in $steps; do
      if [[ $st == plots ]]; then cmd+="python3 -B $HERE/SummaryBiasSignificance.py -i $HERE/10Nov_${cat}_r_tHq_r_ttH_fixed1_${NTOYS}toys --expectedToys $NTOYS && "
      else cmd+="$py --mode $st && "; fi
    done
    jobs+=("${cmd% && }")
  fi
done
if (( ! RUN )); then
  for j in "${jobs[@]}"; do echo "+ $j"; done
  echo "DRY RUN: add --run to execute"; exit 0
fi
echo "Starting ${#jobs[@]} categories, $NJOBS in parallel: $(date -Is)"
printf '%s\n' "${jobs[@]}" | xargs -P "$NJOBS" -I{} bash -c 'cat=$(echo "{}" | sed "s/.*-\(l\|-label\) 10Nov_\([^ ]*\).*/\2/"); [[ "{}" == *"otherMode fixed"* ]] && cat+=_fixed; ( {} ) > '"$LOGDIR"'/$cat.log 2>&1; echo "  $cat finished (exit $?) $(date -Is)"'
echo "All done: $(date -Is)"
