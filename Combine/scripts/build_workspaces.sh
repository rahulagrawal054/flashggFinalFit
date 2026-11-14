#!/usr/bin/env bash
# Build the workspaces of every model in Combine/models.py for both stat-only DCB cards:
#   prune0p001 : Datacard/card_statOnly_partialRun3_DCB_prune0p001/Datacard_DCB.txt (0.1 % true-yield pruning)
#   noprune    : Datacard/card_statOnly_partialRun3_DCB_noprune/Datacard_DCB.txt    (only negative-yield rows dropped)
# Output: Combine/statOnly_partialRun3/<card>/workspaces/<model>/{workspace.root,Datacard.txt,build.log,...}
#
#   bash Combine/scripts/build_workspaces.sh [model ...]     # default: all models in models.py
#
# Uses build_model_workspace.py --run, which refuses to overwrite an existing output folder.
# No fits are run.
set -eo pipefail
COMBINE_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)   # Combine
TOP=$(cd "$COMBINE_DIR/.." && pwd)
BASE="$COMBINE_DIR/statOnly_partialRun3"
source "$COMBINE_DIR/../setup.sh" >/dev/null
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
MODELS=("$@")
(( ${#MODELS[@]} )) || MODELS=($(python3 -c "import runpy,sys; print(' '.join(runpy.run_path(sys.argv[1])['models']))" "$COMBINE_DIR/models.py"))
for name in prune0p001 noprune; do
  card="$TOP/Datacard/card_statOnly_partialRun3_DCB_$name/Datacard_DCB.txt"
  [[ -f "$card" ]] || { echo "missing card $card" >&2; exit 1; }
  dir="$BASE/$name"; mkdir -p "$dir/workspaces"
  for model in "${MODELS[@]}"; do
    out="$dir/workspaces/$model"
    echo "[$(date +%H:%M:%S)] $name / $model"
    python3 -B "$COMBINE_DIR/build_model_workspace.py" --datacard "$card" --model "$model" \
      --outdir "$out" --mass 125.09 --run > "$dir/workspaces/build_$model.log" 2>&1 \
      || { echo "FAILED: see $dir/workspaces/build_$model.log"; exit 1; }
    tail -2 "$dir/workspaces/build_$model.log" | head -1
  done
done
