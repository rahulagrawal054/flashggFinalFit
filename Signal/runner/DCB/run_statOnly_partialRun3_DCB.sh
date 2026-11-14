#!/usr/bin/env bash
# Signal model for the stat-only partial Run-3 production (inputs_10Nov), DCB + Gaussian.
#
#   bash runner/DCB/run_statOnly_partialRun3_DCB.sh <step> [--dry] [era ...]
#
# Steps (everything runs inside Signal/):
#   fit       signal fit per era, configs config/DCB/config_statOnly_partialRun3_<era>_DCB.py -> outdir_<ext>/
#   package   merge the eras, one file per category    -> outdir_package_statOnly_partialRun3_DCB/
#   plot      signal-model plot per category            -> outdir_package_statOnly_partialRun3_DCB/plots/
#   groups    plots per group: ttH, tHW, tHqLep, tHqHad (in) and resonant bkg
#                                                       -> outdir_package_statOnly_partialRun3_DCB/plots_by_group/
#   all       fit, package, plot, groups
# era : default all five (2022preEE 2022postEE 2023preBPix 2023postBPix 2024)
# --dry : only print the commands
#
# Every step refuses to overwrite an existing output folder. Logs: logs_statOnly_partialRun3/.
# Run after cmsenv, e.g.  cd Signal && bash runner/DCB/run_statOnly_partialRun3_DCB.sh fit 2024
set -eo pipefail

usage() { sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
[[ $# -ge 1 ]] || usage 1
STEP="$1"; shift
DRY=0; ERAS=()
for a in "$@"; do
  case "$a" in --dry) DRY=1 ;; -h|--help) usage ;; *) ERAS+=("$a") ;; esac
done
(( ${#ERAS[@]} )) || ERAS=(2022preEE 2022postEE 2023preBPix 2023postBPix 2024)
case "$STEP" in fit|package|plot|groups|all) ;; -h|--help) usage ;; *) echo "unknown step: $STEP" >&2; usage 1 ;; esac
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }

SIGNAL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$SIGNAL_DIR"
source ../setup.sh
export ANALYSIS_PATH=$(cd .. && pwd) PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

NAME=statOnly_partialRun3
PKG="outdir_package_${NAME}_DCB"
MH=125.09
LOGDIR="logs_${NAME}"
# Beamspot width per era, cm: "data mc"
declare -A BEAMSPOT=([2022preEE]="3.2 3.732" [2022postEE]="3.5 3.732" [2023preBPix]="3.703 3.597"
                     [2023postBPix]="3.737 3.597" [2024]="3.583 3.601")

config() { echo "config/DCB/config_${NAME}_$1_DCB.py"; }
cfgval() { python3 -c "import runpy,sys; print(runpy.run_path(sys.argv[1])['signalScriptCfg'][sys.argv[2]])" "$(config "$1")" "$2"; }
for era in "${ERAS[@]}"; do
  [[ -f $(config "$era") && -n ${BEAMSPOT[$era]} ]] || { echo "no config or beamspot for era $era" >&2; exit 1; }
done
YEARS=$(IFS=,; echo "${ERAS[*]}")
EXTS=$(for era in "${ERAS[@]}"; do cfgval "$era" ext; done | paste -sd,)
CATS=$(cfgval "${ERAS[0]}" cats | tr ',' ' ')

run() { echo "+ $*"; (( DRY )) || "$@"; }
refuse_existing() { if [[ -e "$1" ]] && (( ! DRY )); then echo "Output exists, not overwriting: $SIGNAL_DIR/$1" >&2; exit 1; fi; }
start_log() {
  (( DRY )) && return 0
  mkdir -p "$LOGDIR"
  local log="$LOGDIR/$1_$(date +%Y%m%d_%H%M%S).log"
  echo "Log: $SIGNAL_DIR/$log"
  exec > >(tee -a "$log") 2>&1
}

do_fit() {
  for era in "${ERAS[@]}"; do
    local ext; ext=$(cfgval "$era" ext)
    refuse_existing "outdir_$ext"
    read -r bs_data bs_mc <<< "${BEAMSPOT[$era]}"
    echo "=== fit $era ($ext) $(date -Is)"
    run python3 -B -u RunSignalScripts.py --inputConfig "$(config "$era")" --mode signalFit --printOnly \
        --modeOpts "--skipVertexScenarioSplit --MHPolyOrder 0 --doPlots --beamspotWidthData $bs_data --beamspotWidthMC $bs_mc --skipSystematics --useDCB" \
        --groupSignalFitJobsByCat
    if (( DRY )); then echo "+ bash outdir_$ext/signalFit/jobs/*.sh   (one job per category)"; continue; fi
    for job in "outdir_$ext"/signalFit/jobs/*.sh; do run bash "$job"; done
  done
}

do_package() {
  refuse_existing "$PKG"
  echo "=== package $YEARS -> $PKG $(date -Is)"
  for cat in $CATS; do
    run python3 -B scripts/packageSignal.py --cat "$cat" --exts "$EXTS" --outputExt DCB --inputDir "$SIGNAL_DIR" \
        --outputDir "$SIGNAL_DIR/$PKG" --massPoints 125 --mergeYears
  done
}

do_plot() {
  refuse_existing "$PKG/plots"
  echo "=== plot -> $PKG/plots $(date -Is)"
  for cat in $CATS; do
    run python3 -B RunPlotter.py --inputDir "$SIGNAL_DIR/$PKG" --outputDir "$SIGNAL_DIR/$PKG/plots" --ext packaged_DCB \
        --cats "$cat" --years "$YEARS" --mass 125 --MH "$MH"
  done
}

do_groups() {
  echo "=== group plots -> $PKG/plots_by_group $(date -Is)"
  run bash scripts/plot_signal_by_group.sh "$PKG" "$PKG/plots_by_group" "$MH" "$YEARS"
}

start_log "$STEP"
echo "Step: $STEP   eras: $YEARS   $(date -Is)"
case "$STEP" in
  fit) do_fit ;;
  package) do_package ;;
  plot) do_plot ;;
  groups) do_groups ;;
  all) do_fit; do_package; do_plot; do_groups ;;
esac
echo "Done: $STEP $(date -Is)"
