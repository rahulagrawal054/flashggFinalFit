#!/usr/bin/env bash
# Per-category signal-model plots, all eras summed, for selected process groups.
#
#   bash scripts/plot_signal_by_group.sh <run_dir> <packages_dir> <output_dir> [MH]
#
# run_dir      : hybrid run folder holding run_config.json (eras/luminosities), e.g. hybrid_runs/tth_th_10Nov_v2
# packages_dir : packaged signal models CMS-HGG_sigfit_packaged_DCB_<cat>.root
# output_dir   : new folder; one subfolder per group (each group writes its own effSigma_<cat>.json)
#
# Groups (fiducial analysis convention, decided 13 Nov 2026):
#   ttH, tHW, tHqLep, tHqHad : the fiducial "_in" component only
#   resBkg                   : ggH, VBF, VH, bbH (in + out) plus the "_out" parts of the four signals
# Run from Signal/ after cmsenv. Refuses to write into an existing output folder.
set -eo pipefail
RUN_DIR=$(realpath "$1"); PKG=$(realpath "$2"); OUT="$3"; MH="${4:-125.09}"
[[ -e "$OUT" ]] && { echo "Output exists: $OUT" >&2; exit 1; }
mkdir -p "$OUT"; OUT=$(realpath "$OUT")
export FINALFIT_RUN_CONFIG="$RUN_DIR/run_config.json"
SIGNAL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export ANALYSIS_PATH="$SIGNAL_DIR/.." PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH="$SIGNAL_DIR/../commonTools:${PYTHONPATH:-}"
source "$SIGNAL_DIR/../setup.sh"
cd "$SIGNAL_DIR"

YEARS=$(python3 -c "import json,sys; print(','.join(json.load(open(sys.argv[1]))['lumi_fb']))" "$FINALFIT_RUN_CONFIG")
CATS=$(python3 -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['categories']))" "$FINALFIT_RUN_CONFIG")
declare -A PROCS LABEL
PROCS[ttH]="tth_in";       LABEL[ttH]="ttH (in)"
PROCS[tHW]="tHW_in";       LABEL[tHW]="tHW (in)"
PROCS[tHqLep]="tHqLep_in"; LABEL[tHqLep]="tHq lep (in)"
PROCS[tHqHad]="tHqHad_in"; LABEL[tHqHad]="tHq had (in)"
PROCS[resBkg]="ggh_in,ggh_out,vbf_in,vbf_out,vh_in,vh_out,bbh_in,bbh_out,tth_out,tHW_out,tHqLep_out,tHqHad_out"
LABEL[resBkg]="Resonant bkg"

echo "Years: $YEARS"; echo "Categories: $CATS"; echo "Started: $(date -Is)"
for group in ttH tHW tHqLep tHqHad resBkg; do
  mkdir -p "$OUT/$group"
  for cat in $CATS; do
    echo "[$(date +%H:%M:%S)] $group / $cat"
    python3 -B RunPlotter.py --inputDir "$PKG" --outputDir "$OUT/$group" --ext packaged_DCB \
      --cats "$cat" --years "$YEARS" --mass 125 --MH "$MH" \
      --procs "${PROCS[$group]}" --procLabel "${LABEL[$group]}" > "$OUT/$group/log_$cat.txt" 2>&1 \
      || { echo "FAILED: $group / $cat (see $OUT/$group/log_$cat.txt)"; exit 1; }
  done
done
echo "Finished: $(date -Is)"
