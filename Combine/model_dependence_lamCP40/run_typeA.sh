#!/usr/bin/env bash
# Step 3: Type-A model-dependence test (as in F. Mausolf's run_fits_tth_th_BSM.sh, step 2) for our decorrelated setup.
# A fixed Asimov with a non-SM truth is fitted with every signal model; POIs of grouping (1), fiducial:
# r_ttH scales (ttH + tHW)_in, r_tHq scales tHq_in (out fixed at the model's expectation). Stat-only.
#
#   bash run_typeA.sh [--dry]        (after cmsenv and build_cards.py; NJOBS=4)
#
#   ws/<model>.root                              text2workspace of cards/Datacard_<model>.txt
#   toys/<truth>_L<lumi>/higgsCombine*.root      Asimov of the truth model (r = 1), lumiscale = lumi/172.4
#   fits/<truth>_L<lumi>/<model>/singles         MultiDimFit --algo singles + saved fit result (covariance)
# truths: Ktm1Ktt0, CPodd, SM (closure); lumis 172.4, 400, 3000 fb-1. Jobs with exit_status.txt are skipped.
set -eo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
DRY=0; [[ "${1:-}" == "--dry" ]] && DRY=1
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }
NJOBS=${NJOBS:-4}
MASS=125.09
MODELS=(SM CPodd Kt0Kttm1 Kt0p7Ktt0p7 Kt0p7Kttm0p7 Ktm1Ktt0 Kt0Ktt0)
TRUTHS=(${TRUTHS:-Ktm1Ktt0 CPodd SM})
LUMIS=(${LUMIS:-172.4 400 3000})
OPTS=$(python3 -c "import runpy,sys; print(runpy.run_path(sys.argv[1])['models'][sys.argv[2]].strip())" "$HERE/../models.py" ttHtHW_tHq-fiducial)
MINI="--X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 --cminDefaultMinimizerStrategy 0 --cminDefaultMinimizerTolerance 0.01"

mkdir -p ws toys fits jobs
run() {  # run <dir> <command>: skip if done, log, exit status
  local dir=$1; shift
  [[ -f "$dir/exit_status.txt" ]] && return 0
  mkdir -p "$dir"; printf '#!/bin/bash\ncd %s\n%s\n' "$HERE/$dir" "$*" > "$dir/command.sh"
  (( DRY )) && { echo "+ $dir: $(echo "$*" | cut -c1-200)"; return 0; }
  ( bash "$dir/command.sh" ) > "$dir/fit.log" 2>&1; echo $? > "$dir/exit_status.txt"
}

# 1. workspaces
for m in "${MODELS[@]}"; do
  [[ -f ws/$m.root ]] && continue
  if (( DRY )); then echo "+ text2workspace cards/Datacard_$m.txt -> ws/$m.root"; continue; fi
  echo "text2workspace $m"; eval text2workspace.py cards/Datacard_$m.txt -o ws/$m.root -m $MASS $OPTS > ws/$m.log 2>&1
done

# 2. truth Asimov datasets
for t in "${TRUTHS[@]}"; do for L in "${LUMIS[@]}"; do
  s=$(python3 -c "print('%.6f' % ($L/172.4))")
  run toys/${t}_L$L combine -M GenerateOnly $HERE/ws/$t.root -t -1 -m $MASS --saveToys \
      --setParameters MH=$MASS,r_ttH=1,r_tHq=1,lumiscale=$s --freezeParameters MH,lumiscale -n _${t}_L$L
done; done

# 3. fits of every model to every truth Asimov (parallel)
: > jobs/list.txt
for t in "${TRUTHS[@]}"; do for L in "${LUMIS[@]}"; do
  s=$(python3 -c "print('%.6f' % ($L/172.4))")
  toy=$(ls $HERE/toys/${t}_L$L/higgsCombine*.root 2>/dev/null | head -1)
  for m in "${MODELS[@]}"; do
    d=fits/${t}_L$L/$m/singles
    [[ -f $d/exit_status.txt ]] && continue
    mkdir -p $d
    printf '#!/bin/bash\ncd %s\n%s\n' "$HERE/$d" "combine -M MultiDimFit $HERE/ws/$m.root -t -1 --toysFile $toy -m $MASS --algo singles -P r_ttH -P r_tHq --floatOtherPOIs 1 --saveFitResult --setParameters MH=$MASS,r_ttH=1,r_tHq=1,lumiscale=$s --setParameterRanges r_ttH=-5,15:r_tHq=-30,60 --freezeParameters MH,lumiscale $MINI -n _${t}_L${L}_$m" > $d/command.sh
    echo $d >> jobs/list.txt
  done
done; done
echo "$(wc -l < jobs/list.txt) fits, $NJOBS in parallel"
(( DRY )) && { head -1 jobs/list.txt | xargs -I{} tail -1 {}/command.sh | cut -c1-300; exit 0; }
xargs -a jobs/list.txt -r -P "$NJOBS" -I{} bash -c '( bash {}/command.sh ) > {}/fit.log 2>&1; echo $? > {}/exit_status.txt; echo "  $(cat {}/exit_status.txt) {}"'
