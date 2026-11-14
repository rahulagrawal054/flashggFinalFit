#!/usr/bin/env bash
# Yields and stat-only datacards for the partial Run-3 production (inputs_10Nov), DCB signal model.
#
#   bash runner/run_statOnly_partialRun3_DCB.sh <step> [--dry] [--outbase DIR]
#
# Steps (calls run_makeYields.sh / run_makeDatacard.sh with the settings below):
#   yields        yields per category              -> yields_statOnly_partialRun3_DCB/
#   card          datacard, 0.1 % true-yield pruning -> card_statOnly_partialRun3_DCB_prune0p001/Datacard_DCB.txt
#   card_noprune  datacard, only negative-yield rows dropped
#                                                  -> card_statOnly_partialRun3_DCB_noprune/Datacard_DCB.txt
#   all           yields, card, card_noprune
# --dry          : only print the commands
# --outbase DIR  : write the output folders into DIR instead of Datacard/ (e.g. for a test)
#
# Inputs: Trees2WS/workspaces_10Nov/fiducial, Signal/outdir_package_statOnly_partialRun3_DCB,
#         Background/outdir_tth_th_10Nov_v2. Eras and luminosities: commonTools/commonObjects.py.
# Every step refuses to overwrite an existing output folder. Run after cmsenv.
set -eo pipefail

usage() { sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
[[ $# -ge 1 ]] || usage 1
STEP="$1"; shift
DRY=(); OUTBASE=
while (( $# )); do
  case "$1" in
    --dry) DRY=(--dry-run); shift ;;
    --outbase) OUTBASE="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "unknown option: $1" >&2; usage 1 ;;
  esac
done
case "$STEP" in yields|card|card_noprune|all) ;; -h|--help) usage ;; *) echo "unknown step: $STEP" >&2; usage 1 ;; esac
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }

DC=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
TOP=$(cd "$DC/.." && pwd)
OUTBASE=$(realpath -m "${OUTBASE:-$DC}")
NAME=statOnly_partialRun3
YEARS=$(cd "$TOP/commonTools" && python3 -c "from commonObjects import years_to_process as y; print(','.join(y))")
SIGNAL="$TOP/Signal/outdir_package_${NAME}_DCB"
BACKGROUND="$TOP/Background/outdir_tth_th_10Nov_v2"
WSBASE="$TOP/Trees2WS/workspaces_10Nov/fiducial"
YIELDS="$OUTBASE/yields_${NAME}_DCB"
ANALYSIS=tth_th_analysis_fiducial

run() { echo "+ $*"; "$@"; }
do_yields() {
  run bash "$DC/run_makeYields.sh" --model DCB --outdir "$YIELDS" --signal-dir "$SIGNAL" \
      --background-dir "$BACKGROUND" --ws-base "$WSBASE" --years "$YEARS" --stat-only "${DRY[@]}"
}
do_card() {   # $1 = output folder suffix, $2 = prune threshold
  if (( ${#DRY[@]} )) && [[ ! -e "$YIELDS" ]]; then
    echo "+ bash $DC/run_makeDatacard.sh --model DCB --yields $YIELDS --outdir $OUTBASE/card_${NAME}_DCB_$1 --years $YEARS --analysis $ANALYSIS --stat-only --prune-threshold $2 --dry-run   (yields not made yet)"
    return
  fi
  run bash "$DC/run_makeDatacard.sh" --model DCB --yields "$YIELDS" --outdir "$OUTBASE/card_${NAME}_DCB_$1" \
      --years "$YEARS" --analysis "$ANALYSIS" --stat-only --prune-threshold "$2" "${DRY[@]}"
}

echo "Step: $STEP   eras: $YEARS   output: $OUTBASE   $(date -Is)"
case "$STEP" in
  yields) do_yields ;;
  card) do_card prune0p001 0.001 ;;
  card_noprune) do_card noprune 0 ;;
  all) do_yields; do_card prune0p001 0.001; do_card noprune 0 ;;
esac
echo "Done: $STEP $(date -Is)"
