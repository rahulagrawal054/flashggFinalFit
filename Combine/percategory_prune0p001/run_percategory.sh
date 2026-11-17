#!/usr/bin/env bash
# Per-category contributions, 0.1% pruned card, model ttHtHW_tHq-fiducial, SM Asimov D2.
#
#   bash run_percategory.sh [--dry]      (after cmsenv; NJOBS=12 parallel combine jobs)
#
# One workspace built with text2workspace --channel-masks (ws_masked.root, ModelConfig nuisances = empty set
# so AsymptoticLimits works in stat-only).  Every fit uses the same D2 Asimov as the main results.
#
#   alone_<cat>   method A: only <cat> unmasked, the OTHER POI FROZEN at 1   (Z_ttH, Z_tHq, limit r_tHq)
#   drop_<cat>    method B: all categories except <cat>, other POI PROFILED  (Z_ttH, Z_tHq, limit r_tHq)
#   grp_<g>_<o>   groups ttH / tH / tHbkg / all, other POI profiled (prof) or frozen at 1 (fixed)
#
# Output: fits/<label>/<what>/ (command.sh, fit.log, exit_status.txt, higgsCombine*.root).
# Jobs with an exit_status.txt are skipped; nothing is overwritten.  Then: python3 summarize_percategory.py
set -eo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
DRY=0; [[ "${1:-}" == "--dry" ]] && DRY=1
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }
NJOBS=${NJOBS:-12}
BASE=$(cd "$HERE/.." && pwd)
CARD=$BASE/ws_prune0p001_ttHtHW_tHq-fiducial/Datacard.txt
D2=$BASE/asimov_D2_prune0p001/3_generate/higgsCombine_D2.GenerateOnly.mH125.09.123456.root
MASS=125.09
TTH=(ttH_had_1 ttH_had_2 ttH_had_3 ttH_had_4 ttH_lep_1 ttH_lep_2 ttH_lep_3 ttH_lep_4)
TH=(tH_had_1 tH_had_2 tH_had_3 tH_had_4 tH_lep_1 tH_lep_2)
BKG=(bkg_had bkg_lep)
ALL=("${TTH[@]}" "${TH[@]}" "${BKG[@]}")
MINI=(--X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants
      --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2
      --cminDefaultMinimizerStrategy 0 --cminDefaultMinimizerTolerance 0.01)

# ---- workspace with channel masks
WS=$HERE/ws_masked.root
if [[ ! -f "$WS" ]]; then
  OPTS=$(python3 -c "import runpy,sys; print(runpy.run_path(sys.argv[1])['models'][sys.argv[2]].strip())" "$BASE/models.py" ttHtHW_tHq-fiducial)
  if (( DRY )); then echo "+ text2workspace.py $CARD -o ws_masked_raw.root -m $MASS --channel-masks $OPTS"
  else
    echo "text2workspace --channel-masks ..."
    eval text2workspace.py "$CARD" -o "$HERE/ws_masked_raw.root" -m $MASS --channel-masks $OPTS > "$HERE/text2workspace.log" 2>&1
    python3 - "$HERE/ws_masked_raw.root" "$WS" <<'PY'
import sys, ROOT
ROOT.gROOT.SetBatch(True)
f = ROOT.TFile.Open(sys.argv[1]); w = f.Get("w"); nuis = w.set("nuisances")
for name in ("ModelConfig", "ModelConfig_bonly"):
    mc = w.genobj(name)
    if mc: mc.SetNuisanceParameters(nuis)
w.writeToFile(sys.argv[2])
PY
  fi
fi

# masks string: mask every category NOT in the given list
masks_except() { local keep=" $* " s=""; for c in "${ALL[@]}"; do [[ "$keep" == *" $c "* ]] || s+=",mask_${c}=1"; done; echo "$s"; }

mkdir -p fits jobs; : > jobs/list.txt
# job <dir> <poi> <other: prof|fixed> <what: sig|lim> <extra setParameters>
job() {
  local dir=fits/$1/$4_$2 poi=$2 other=$3 what=$4 masks=$5
  local o; [[ $poi == r_ttH ]] && o=r_tHq || o=r_ttH
  local frz=MH; [[ $other == fixed ]] && frz+=",$o"
  local head=(-t -1 --toysFile "$D2" -m $MASS --redefineSignalPOIs $poi --setParameters "MH=$MASS,r_ttH=1,r_tHq=1$masks" --freezeParameters "$frz")
  local cmd
  if [[ $what == sig ]]; then cmd="combine -M Significance $WS ${head[*]} ${MINI[*]} -n _$1_$poi"
  else cmd="combine -M AsymptoticLimits $WS ${head[*]} --run expected --rule CLs --cl 0.95 --picky --setParameterRanges $poi=0,50 ${MINI[*]} -n _$1_$poi"; fi
  [[ -f "$dir/exit_status.txt" ]] && return 0
  mkdir -p "$dir"
  printf '#!/bin/bash\ncd %s\n%s\n' "$HERE/$dir" "$cmd" > "$dir/command.sh"
  echo "$dir" >> jobs/list.txt
}
for c in "${ALL[@]}"; do
  m=$(masks_except "$c")
  job alone_$c r_ttH fixed sig "$m"; job alone_$c r_tHq fixed sig "$m"; job alone_$c r_tHq fixed lim "$m"
  m=",mask_${c}=1"
  job drop_$c r_ttH prof sig "$m"; job drop_$c r_tHq prof sig "$m"; job drop_$c r_tHq prof lim "$m"
done
for o in prof fixed; do
  for g in ttH tH tHbkg all; do
    case $g in ttH) m=$(masks_except "${TTH[@]}");; tH) m=$(masks_except "${TH[@]}");;
               tHbkg) m=$(masks_except "${TH[@]}" "${BKG[@]}");; all) m="";; esac
    job grp_${g}_$o r_ttH $o sig "$m"; job grp_${g}_$o r_tHq $o sig "$m"; job grp_${g}_$o r_tHq $o lim "$m"
  done
done
n=$(wc -l < jobs/list.txt); echo "$n jobs to run, $NJOBS in parallel"
if (( DRY )); then head -2 jobs/list.txt | while read -r d; do tail -1 "$d/command.sh" | cut -c1-400; done; exit 0; fi
xargs -a jobs/list.txt -r -P "$NJOBS" -I{} bash -c '( bash {}/command.sh ) > {}/fit.log 2>&1; echo $? > {}/exit_status.txt; echo "  $(cat {}/exit_status.txt) {}"'
