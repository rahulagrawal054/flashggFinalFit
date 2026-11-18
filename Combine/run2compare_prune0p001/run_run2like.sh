#!/usr/bin/env bash
# Group 4 (Run 2 HIG-19-013 style): r_ttH scales ttH only; tHq, tHW, ggH, VBF, VH, bbH fixed at 1.
# 0.1% pruned card, SM Asimov D2, stat-only.
#
#   bash run_run2like.sh [--dry]      (after cmsenv; NJOBS=8)
#
# Workspaces (text2workspace --channel-masks, model "ttH-<kind>" from Combine/models.py):
#   ws_ttH-inclusive.root, ws_ttH-fiducial.root
# Fits for kind in {inclusive, fiducial} x categories in {all16, ttHcats} x m_H in {frozen, profiled}:
#   fits/<kind>_<cats>_<mh>/sig    Significance on r_ttH
#   fits/<kind>_<cats>_<mh>/singles MultiDimFit --algo singles (68% interval of r_ttH; m_H interval when profiled)
# m_H profiled: floating in [120, 130] (as Run 2 did).  Jobs with exit_status.txt are skipped.
set -eo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
DRY=0; [[ "${1:-}" == "--dry" ]] && DRY=1
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }
NJOBS=${NJOBS:-8}
BASE=$(cd "$HERE/.." && pwd)
CARD=$BASE/ws_prune0p001_ttHtHW_tHq-fiducial/Datacard.txt
D2=$BASE/asimov_D2_prune0p001/3_generate/higgsCombine_D2.GenerateOnly.mH125.09.123456.root
MASS=125.09
NONTTH=(tH_had_1 tH_had_2 tH_had_3 tH_had_4 tH_lep_1 tH_lep_2 bkg_had bkg_lep)
MINI=(--X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants
      --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2
      --cminDefaultMinimizerStrategy 0 --cminDefaultMinimizerTolerance 0.01)

for kind in inclusive fiducial; do
  ws=$HERE/ws_ttH-$kind.root
  [[ -f "$ws" ]] && continue
  OPTS=$(python3 -c "import runpy,sys; print(runpy.run_path(sys.argv[1])['models'][sys.argv[2]].strip())" "$BASE/models.py" "ttH-$kind")
  if (( DRY )); then echo "+ text2workspace.py $CARD -o $ws -m $MASS --channel-masks $OPTS"; continue; fi
  echo "text2workspace ttH-$kind ..."
  eval text2workspace.py "$CARD" -o "$ws" -m $MASS --channel-masks $OPTS > "$HERE/text2workspace_ttH-$kind.log" 2>&1
done

mkdir -p fits jobs; : > jobs/list.txt
add() {  # add <dir> <command...>
  local dir=$1; shift
  [[ -f "$dir/exit_status.txt" ]] && return 0
  mkdir -p "$dir"; printf '#!/bin/bash\ncd %s\n%s\n' "$HERE/$dir" "$*" > "$dir/command.sh"; echo "$dir" >> jobs/list.txt
}
for kind in inclusive fiducial; do
  ws=$HERE/ws_ttH-$kind.root
  for cats in all16 ttHcats; do
    masks=""; [[ $cats == ttHcats ]] && for c in "${NONTTH[@]}"; do masks+=",mask_${c}=1"; done
    for mh in frozen profiled; do
      if [[ $mh == frozen ]]; then mhopt="--freezeParameters MH"; pois="-P r_ttH"
      else mhopt="--setParameterRanges MH=120,130"; pois="-P r_ttH -P MH"; fi
      head="-t -1 --toysFile $D2 -m $MASS --setParameters MH=$MASS,r_ttH=1$masks $mhopt"
      d=fits/${kind}_${cats}_${mh}
      add $d/sig "combine -M Significance $ws $head --redefineSignalPOIs r_ttH ${MINI[*]} -n _${kind}_${cats}_${mh}"
      add $d/singles "combine -M MultiDimFit $ws $head --algo singles $pois --floatOtherPOIs 1 ${MINI[*]} -n _${kind}_${cats}_${mh}"
    done
  done
done
n=$(wc -l < jobs/list.txt); echo "$n jobs, $NJOBS in parallel"
if (( DRY )); then head -2 jobs/list.txt | while read -r d; do tail -1 "$d/command.sh" | cut -c1-400; done; exit 0; fi
xargs -a jobs/list.txt -r -P "$NJOBS" -I{} bash -c '( bash {}/command.sh ) > {}/fit.log 2>&1; echo $? > {}/exit_status.txt; echo "  $(cat {}/exit_status.txt) {}"'
