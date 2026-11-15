#!/usr/bin/env bash
# Single-category inputs for the bias studies (10Nov, stat-only, DCB, 0.1% pruned card).
#
#   bash make_inputs.sh [--dry]          (after cmsenv; NJOBS=6 parallel text2workspace)
#
# For each of the 16 categories:
#   1. combineCards.py .=<card> --ic '^<cat>$'   -> Datacard_<cat>.txt  (".=" keeps the category name)
#   2. keep only this category's pdfindex line   (official Checks README: remove the others)
#   3. text2workspace with model ttHtHW_tHq-fiducial from Combine/models.py, MH=125.09
#                                                -> Datacard_<cat>_ttHtHW_tHq-fiducial.root
# Then checks every workspace (one RooMultiPdf, one pdfindex, POIs r_ttH and r_tHq) -> workspace_validation.json
# Existing outputs are skipped, never overwritten.
set -eo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
DRY=0; [[ "${1:-}" == "--dry" ]] && DRY=1
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }
NJOBS=${NJOBS:-6}
CARD=$(cd "$HERE/../.." && pwd)/Datacard_statOnly_partialRun3_DCB_prune0p001.txt
MODEL=ttHtHW_tHq-fiducial
MASS=125.09
CATS=(ttH_had_1 ttH_had_2 ttH_had_3 ttH_had_4 ttH_lep_1 ttH_lep_2 ttH_lep_3 ttH_lep_4
      tH_had_1 tH_had_2 tH_had_3 tH_had_4 tH_lep_1 tH_lep_2 bkg_had bkg_lep)
OPTS=$(python3 -c "import runpy,sys; print(runpy.run_path(sys.argv[1])['models'][sys.argv[2]].strip())" "$HERE/../../models.py" "$MODEL")

mkdir -p t2w_jobs
for cat in "${CATS[@]}"; do
  txt="Datacard_${cat}.txt"
  if (( DRY )); then echo "combineCards.py .=$CARD --ic '^${cat}\$' > $txt   (then keep only pdfindex_${cat}_13TeV)"
  elif [[ ! -f "$txt" ]]; then
    combineCards.py ".=$CARD" --ic "^${cat}\$" > "$txt.tmp"
    grep -v -E "^pdfindex_.*_13TeV[[:space:]]+discrete" "$txt.tmp" > "$txt"
    grep -E "^pdfindex_${cat}_13TeV[[:space:]]+discrete" "$txt.tmp" >> "$txt"
    rm "$txt.tmp"
  fi
  echo "#!/bin/bash
cd $HERE
text2workspace.py Datacard_${cat}.txt -o Datacard_${cat}_${MODEL}.root -m $MASS $OPTS > text2workspace_${cat}.log 2>&1" > "t2w_jobs/t2w_${cat}.sh"
done
(( DRY )) && { echo "+ text2workspace: $(tail -1 t2w_jobs/t2w_ttH_had_1.sh | cut -c1-200) ..."; exit 0; }

todo=(); for cat in "${CATS[@]}"; do [[ -f "Datacard_${cat}_${MODEL}.root" ]] || todo+=("t2w_jobs/t2w_${cat}.sh"); done
echo "text2workspace: ${#todo[@]} categories, $NJOBS in parallel"
printf '%s\n' "${todo[@]}" | xargs -r -P "$NJOBS" -I{} bash -c 'bash {}; echo "  done (exit $?) {}"'

python3 - "$MODEL" "${CATS[@]}" <<'PY'
import sys, json, ROOT
ROOT.gROOT.SetBatch(True); ROOT.gSystem.Load("libHiggsAnalysisCombinedLimit"); ROOT.gErrorIgnoreLevel = ROOT.kError
model, cats = sys.argv[1], sys.argv[2:]
out = {"model": model, "mass": 125.09, "categories": []}
for cat in cats:
    r = {"category": cat}
    try:
        f = ROOT.TFile.Open("Datacard_%s_%s.root" % (cat, model)); w = f.Get("w"); mc = w.obj("ModelConfig")
        multi = [p for p in w.allPdfs() if p.InheritsFrom("RooMultiPdf")]
        idx = [c.GetName() for c in w.allCats() if c.GetName().startswith("pdfindex")]
        r["pois"] = sorted(p.GetName() for p in mc.GetParametersOfInterest())
        r["index"] = idx
        r["background_functions"] = [multi[0].getPdf(i).GetName() for i in range(multi[0].getNumPdfs())] if multi else []
        r["best_index"] = w.cat(idx[0]).getIndex() if len(idx) == 1 else None
        r["valid"] = len(multi) == 1 and idx == ["pdfindex_%s_13TeV" % cat] and r["pois"] == ["r_tHq", "r_ttH"]
    except Exception as e:
        r["valid"] = False; r["error"] = str(e)
    out["categories"].append(r)
    print("%-10s valid=%-5s POIs=%s index=%s nfunc=%d best=%s" % (cat, r["valid"], r.get("pois"), r.get("index"),
          len(r.get("background_functions", [])), r.get("best_index")))
out["all_valid"] = all(c["valid"] for c in out["categories"])
json.dump(out, open("workspace_validation.json", "w"), indent=1)
print("all_valid:", out["all_valid"])
PY
