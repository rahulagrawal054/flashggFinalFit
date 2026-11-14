#!/usr/bin/env bash
# Build the inputs_10Nov POI-grouping workspaces (models G1-G4 x inclusive/fiducial in models.py)
# for both stat-only DCB cards in Combine/10Nov_DCB:
#   pruned_0p001/Datacard_DCB_pruned_0p001.txt  (0.1 % true-yield pruning)
#   noprune/Datacard_DCB_noprune.txt            (only negative-yield rows dropped)
# Output: Combine/10Nov_DCB/<card>/workspaces/<model>/{workspace.root,Datacard.txt,build.log,...}
#
#   bash Combine/10Nov_DCB/scripts/build_10Nov_workspaces.sh [model ...]     # default: all eight models
#
# Uses build_model_workspace.py --run, which refuses to overwrite an existing output folder.
# No fits are run.
set -eo pipefail
BASE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)       # Combine/10Nov_DCB
COMBINE_DIR=$(cd "$BASE/.." && pwd)                         # Combine
source "$COMBINE_DIR/../setup.sh" >/dev/null
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
MODELS=("$@")
(( ${#MODELS[@]} )) || MODELS=(G1_top__inclusive G1_top__fiducial G2_ttHtHW_tHq__inclusive G2_ttHtHW_tHq__fiducial
                               G3_ttH_tH__inclusive G3_ttH_tH__fiducial G4_ttH_tHW_tHq__inclusive G4_ttH_tHW_tHq__fiducial)
for card in pruned_0p001/Datacard_DCB_pruned_0p001.txt noprune/Datacard_DCB_noprune.txt; do
  dir="$BASE/$(dirname "$card")"; mkdir -p "$dir/workspaces"
  for model in "${MODELS[@]}"; do
    out="$dir/workspaces/$model"
    echo "[$(date +%H:%M:%S)] $(dirname "$card") / $model"
    python3 -B "$COMBINE_DIR/build_model_workspace.py" --datacard "$BASE/$card" --model "$model" \
      --outdir "$out" --mass 125.09 --run > "$dir/workspaces/build_$model.log" 2>&1 \
      || { echo "FAILED: see $dir/workspaces/build_$model.log"; exit 1; }
    tail -2 "$dir/workspaces/build_$model.log" | head -1
  done
done
