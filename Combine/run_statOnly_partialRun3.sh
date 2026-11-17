#!/usr/bin/env bash
# Expected results for the stat-only partial Run-3 cards (2022preEE-2024, DCB), all in Combine/.
#
#   bash run_statOnly_partialRun3.sh <step> [--dry]
#
# Steps (in this order; each one needs the previous):
#   d2       SM Asimov "D2" per card, 4 steps:   asimov_D2_<card>/{1_snapshot,2_clean_snapshot,3_generate,4_closure}
#   fits     per workspace: 68% intervals (singles), significance of each POI (other profiled),
#            95% CL expected limit on the tH POI          -> ws_<card>_<model>/fits/<fit>/
#   scan1d   1D likelihood scan of each POI (other profiled) -> ws_<card>_<model>/scans/scan1D_<POI>/
#   scan2d   2D scan r_ttH vs the tH POI, split in jobs      -> ws_<card>_<model>/scans/scan2D/
#   plots    1D and 2D scan plots                            -> plots_statOnly_partialRun3/
#   snapshot postfit snapshot on D2 per card (ttHtHW_tHq-fiducial workspace, --saveWorkspace)
#                                                            -> ws_<card>_ttHtHW_tHq-fiducial/snapshot/
#   yields   yield tables from the workspace (../Plots/make_fiducial_yield_tables.py + compact_yield_tables.py)
#                                                            -> plots_statOnly_partialRun3/yields_<card>/
#   limitplots  expected-limit and significance summary plots -> plots_statOnly_partialRun3/limits/
#   mass     Asimov mass plots (../Plots/plot_fiducial_mass.py) and blinded S+B plots with data sidebands
#            (../Plots/makeSplusBModelPlot.py)               -> plots_statOnly_partialRun3/mass_{asimov,blinded}_<card>/
#   all      everything above
# --dry  : only print the commands.   NJOBS=6 (default) parallel jobs for scan2d.
# RUN_CARDS / RUN_MODELS (space-separated) restrict the cards/models of d2, fits, scan1d and scan2d, e.g.
#   RUN_CARDS=prune0p001 RUN_MODELS="ttH_tHq-inclusive ttH_tHq-fiducial" bash run_statOnly_partialRun3.sh fits
#
# Needs the 8 workspaces ws_<card>_<model>/workspace.root (build_model_workspace.py, see README.md).
# A step folder that finished with exit 0 is skipped; a failed one stops the runner (remove it to redo).
# Every step folder keeps command.sh, fit.log and exit_status.txt.  Run after cmsenv.
set -eo pipefail

usage() { sed -n '2,27p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
[[ $# -ge 1 ]] || usage 1
STEP="$1"; DRY=0; [[ "${2:-}" == "--dry" ]] && DRY=1
case "$STEP" in d2|fits|scan1d|scan2d|plots|snapshot|yields|limitplots|mass|all) ;; -h|--help) usage ;; *) echo "unknown step: $STEP" >&2; usage 1 ;; esac
[[ -n "$CMSSW_BASE" ]] || { echo "Run cmsenv first" >&2; exit 1; }
BASE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$BASE"
NJOBS=${NJOBS:-6}

read -r -a CARDS  <<< "${RUN_CARDS:-noprune prune0p001}"
read -r -a MODELS <<< "${RUN_MODELS:-ttHtHW_tHq-inclusive ttHtHW_tHq-fiducial ttH_tH-inclusive ttH_tH-fiducial}"
MASS=125.09
SEED=123456
IDX=pdfindex_bkg_had_13TeV,pdfindex_bkg_lep_13TeV,pdfindex_tH_had_1_13TeV,pdfindex_tH_had_2_13TeV,pdfindex_tH_had_3_13TeV,pdfindex_tH_had_4_13TeV,pdfindex_tH_lep_1_13TeV,pdfindex_tH_lep_2_13TeV,pdfindex_ttH_had_1_13TeV,pdfindex_ttH_had_2_13TeV,pdfindex_ttH_had_3_13TeV,pdfindex_ttH_had_4_13TeV,pdfindex_ttH_lep_1_13TeV,pdfindex_ttH_lep_2_13TeV,pdfindex_ttH_lep_3_13TeV,pdfindex_ttH_lep_4_13TeV
RTD=(--X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants
     --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2)
MINI=(--cminDefaultMinimizerStrategy 0 --cminDefaultMinimizerTolerance 0.01)
# scan ranges and points
R_TTH=0,2;   N1_TTH=41      # 1D: step 0.05
R_TH=-8,11;  N1_TH=39       # 1D: step 0.5
N2=900;      N2_SPLIT=150   # 2D: 30 x 30 points over R_TTH x R_TH, 150 points per job

pois_of()  { [[ "$1" == ttH_tH-* ]] && echo "r_ttH r_tH" || echo "r_ttH r_tHq"; }   # ttHtHW_tHq-*, ttH_tHq-*: r_tHq
setp_of()  { local s="MH=$MASS"; for p in $(pois_of "$1"); do s+=",$p=1"; done; echo "$s"; }
ws_of()    { echo "$BASE/ws_$1_$2/workspace.root"; }
d2_of()    { echo "$BASE/asimov_D2_$1/3_generate/higgsCombine_D2.GenerateOnly.mH$MASS.$SEED.root"; }

# run_in <folder> <command...>: write command.sh, run it there, record the exit code
run_in() {
  local dir="$1"; shift
  if (( DRY )); then printf '+ (cd %s)\n  ' "${dir#$BASE/}"; printf '%q ' "$@"; echo; return 0; fi
  if [[ -f "$dir/exit_status.txt" ]]; then
    [[ "$(cat "$dir/exit_status.txt")" == 0 ]] && { echo "SKIP (done) ${dir#$BASE/}"; return 0; }
    echo "FAILED earlier: ${dir#$BASE/} -- inspect and remove it to rerun" >&2; exit 1
  fi
  mkdir -p "$dir"
  { echo '#!/bin/bash'; printf 'cd %q\n' "$dir"; printf '%q ' "$@"; echo; } > "$dir/command.sh"
  echo "RUN ${dir#$BASE/}"
  local rc=0; (cd "$dir" && "$@") > "$dir/fit.log" 2>&1 || rc=$?
  echo "$rc" > "$dir/exit_status.txt"
  (( rc == 0 )) || { echo "FAILED (exit $rc): ${dir#$BASE/}/fit.log" >&2; exit 1; }
}

# fit_ok <multidimfit.root> <kind>: status 0, covQual >= 2, edm < 1e-3 (kind=clean) or |r-1| < 0.01 (kind=closure)
fit_ok() {
  (( DRY )) && return 0
  python3 - "$1" "$2" <<'PY'
import sys, ROOT
ROOT.gROOT.SetBatch(True)
f = ROOT.TFile.Open(sys.argv[1]); fr = f.Get("fit_mdf")
pois = {p: fr.floatParsFinal().find(p).getVal() for p in ("r_ttH", "r_tHq")}
print("   status %d covQual %d edm %.2e  r_ttH %.5f r_tHq %.5f" % (fr.status(), fr.covQual(), fr.edm(), pois["r_ttH"], pois["r_tHq"]))
ok = fr.status() == 0 and (fr.covQual() >= 2 and fr.edm() < 1e-3 if sys.argv[2] == "clean" else all(abs(v - 1) < 0.01 for v in pois.values()))
sys.exit(0 if ok else "check failed: " + sys.argv[2])
PY
}

do_d2() {
  for card in "${CARDS[@]}"; do
    local out="$BASE/asimov_D2_$card" ws; ws=$(ws_of "$card" ttHtHW_tHq-fiducial)
    local setp="MH=$MASS,r_ttH=1,r_tHq=1"
    local common=(-m "$MASS" --freezeParameters MH -P r_ttH -P r_tHq --floatOtherPOIs 1 "${RTD[@]}")
    local f1="$out/1_snapshot/higgsCombine_D2_snapshot.MultiDimFit.mH$MASS.$SEED.root"
    local f2="$out/2_clean_snapshot/higgsCombine_D2_clean.MultiDimFit.mH$MASS.root"
    local f3; f3=$(d2_of "$card")
    echo "=== D2 $card"
    run_in "$out/1_snapshot" combine -M MultiDimFit "$ws" -t -1 --algo none --setParameters "$setp" "${common[@]}" \
      --cminDefaultMinimizerStrategy 2 --cminDefaultMinimizerTolerance 0.1 \
      --saveWorkspace --saveFitResult --saveToys --saveSpecifiedIndex "$IDX" -s "$SEED" -n _D2_snapshot
    run_in "$out/2_clean_snapshot" combine -M MultiDimFit "$f1" --snapshotName MultiDimFit -t -1 --toysFile "$f1" --algo none \
      "${common[@]}" --saveWorkspace --saveFitResult --saveSpecifiedIndex "$IDX" -v 2 "${MINI[@]}" --setParameters "$setp" -n _D2_clean
    fit_ok "$out/2_clean_snapshot/multidimfit_D2_clean.root" clean
    run_in "$out/3_generate" combine -M GenerateOnly "$f2" --snapshotName MultiDimFit -m "$MASS" -t -1 \
      --setParameters "$setp" --freezeParameters MH --saveToys -s "$SEED" -n _D2
    run_in "$out/4_closure" combine -M MultiDimFit "$f2" --snapshotName MultiDimFit -t -1 --toysFile "$f3" --algo none \
      "${common[@]}" --saveWorkspace --saveFitResult --saveSpecifiedIndex "$IDX" -v 2 "${MINI[@]}" --setParameters "$setp" -n _D2_closure
    fit_ok "$out/4_closure/multidimfit_D2_closure.root" closure
  done
}

# Stat-only workspaces leave ModelConfig's nuisance set NULL and AsymptoticLimits then segfaults:
# make a copy whose ModelConfig(_bonly) point to the (empty) 'nuisances' set.
make_limitfix() {
  (( DRY )) && { echo "+ make $2 (copy of $1 with ModelConfig nuisances = empty set)"; return 0; }
  [[ -f "$2" ]] && return 0
  mkdir -p "$(dirname "$2")"
  python3 - "$1" "$2" <<'PY'
import sys, ROOT
ROOT.gROOT.SetBatch(True)
f = ROOT.TFile.Open(sys.argv[1]); w = f.Get("w"); nuis = w.set("nuisances")
for name in ("ModelConfig", "ModelConfig_bonly"):
    mc = w.genobj(name)
    if mc: mc.SetNuisanceParameters(nuis)
w.writeToFile(sys.argv[2])
PY
}

do_fits() {
  for card in "${CARDS[@]}"; do
    local d2; d2=$(d2_of "$card"); [[ -f "$d2" ]] || (( DRY )) || { echo "D2 missing for $card: run the d2 step" >&2; exit 1; }
    for model in "${MODELS[@]}"; do
      local ws fits setp pois tH; ws=$(ws_of "$card" "$model"); fits="$BASE/ws_${card}_${model}/fits"
      setp=$(setp_of "$model"); read -r -a pois <<< "$(pois_of "$model")"; tH=${pois[1]}
      local head=(-t -1 --toysFile "$d2" -m "$MASS")
      echo "=== fits $card $model"
      run_in "$fits/singles" combine -M MultiDimFit "$ws" "${head[@]}" --algo singles -P "${pois[0]}" -P "${pois[1]}" \
        --floatOtherPOIs 1 --setParameters "$setp" --freezeParameters MH "${RTD[@]}" "${MINI[@]}" \
        --saveFitResult --saveSpecifiedIndex "$IDX" -n _singles
      for poi in "${pois[@]}"; do
        run_in "$fits/significance_$poi" combine -M Significance "$ws" "${head[@]}" --redefineSignalPOIs "$poi" \
          --setParameters "$setp" --freezeParameters MH "${RTD[@]}" "${MINI[@]}" -n "_$poi"
      done
      local ldir="$fits/limit_${tH}_nuisfix"
      [[ -f "$ldir/exit_status.txt" ]] || make_limitfix "$ws" "$ldir/workspace_limitfix.root"
      run_in "$ldir" combine -M AsymptoticLimits "$ldir/workspace_limitfix.root" "${head[@]}" --run expected --rule CLs \
        --cl 0.95 --picky --redefineSignalPOIs "$tH" --setParameterRanges "$tH=0,50" --setParameters "$setp" \
        --freezeParameters MH "${RTD[@]}" "${MINI[@]}" -n "_$tH"
    done
  done
}

do_scan1d() {
  for card in "${CARDS[@]}"; do
    local d2; d2=$(d2_of "$card")
    for model in "${MODELS[@]}"; do
      local ws setp; ws=$(ws_of "$card" "$model"); setp=$(setp_of "$model")
      for poi in $(pois_of "$model"); do
        local range=$R_TTH n=$N1_TTH; [[ $poi != r_ttH ]] && { range=$R_TH; n=$N1_TH; }
        run_in "$BASE/ws_${card}_${model}/scans/scan1D_$poi" combine -M MultiDimFit "$ws" -t -1 --toysFile "$d2" -m "$MASS" \
          --algo grid --points "$n" --alignEdges 1 -P "$poi" --floatOtherPOIs 1 --setParameterRanges "$poi=$range" \
          --setParameters "$setp" --freezeParameters MH "${RTD[@]}" "${MINI[@]}" -n "_scan1D_$poi"
      done
    done
  done
}

do_scan2d() {
  local jobs=()
  for card in "${CARDS[@]}"; do
    local d2; d2=$(d2_of "$card")
    for model in "${MODELS[@]}"; do
      local ws setp pois; ws=$(ws_of "$card" "$model"); setp=$(setp_of "$model"); read -r -a pois <<< "$(pois_of "$model")"
      local sdir="$BASE/ws_${card}_${model}/scans/scan2D"
      for (( first = 0; first < N2; first += N2_SPLIT )); do
        local last=$(( first + N2_SPLIT - 1 )) jdir="$sdir/part_$(printf %03d $(( first / N2_SPLIT )))"
        local cmd=(combine -M MultiDimFit "$ws" -t -1 --toysFile "$d2" -m "$MASS" --algo grid --points "$N2" --alignEdges 1
                   --firstPoint "$first" --lastPoint "$last" -P "${pois[0]}" -P "${pois[1]}"
                   --setParameterRanges "${pois[0]}=$R_TTH:${pois[1]}=$R_TH" --setParameters "$setp"
                   --freezeParameters MH "${RTD[@]}" "${MINI[@]}" -n "_scan2D")
        if (( DRY )); then printf '+ (cd %s)\n  ' "${jdir#$BASE/}"; printf '%q ' "${cmd[@]}"; echo; continue; fi
        if [[ -f "$jdir/exit_status.txt" && "$(cat "$jdir/exit_status.txt")" == 0 ]]; then continue; fi
        [[ -e "$jdir" ]] && { echo "FAILED earlier: ${jdir#$BASE/} -- inspect and remove it to rerun" >&2; exit 1; }
        mkdir -p "$jdir"
        { echo '#!/bin/bash'; printf 'cd %q\n' "$jdir"; printf '%q ' "${cmd[@]}"; echo; } > "$jdir/command.sh"
        jobs+=("$jdir")
      done
    done
  done
  (( DRY )) && return 0
  echo "=== scan2d: ${#jobs[@]} jobs, $NJOBS in parallel"
  printf '%s\n' "${jobs[@]}" | xargs -r -P "$NJOBS" -I{} bash -c \
    'bash "{}/command.sh" > "{}/fit.log" 2>&1; rc=$?; echo $rc > "{}/exit_status.txt"; echo "  done (exit $rc) ${0#'"$BASE"'/}" "{}"' {} || true
  local bad; bad=$(grep -Lx 0 "$BASE"/ws_*/scans/scan2D/part_*/exit_status.txt || true)
  [[ -z "$bad" ]] || { echo "FAILED 2D jobs:"; echo "$bad"; exit 1; }
  for card in "${CARDS[@]}"; do for model in "${MODELS[@]}"; do
    local sdir="$BASE/ws_${card}_${model}/scans/scan2D"
    hadd -f "$sdir/scan2D.root" "$sdir"/part_*/higgsCombine_scan2D.MultiDimFit.mH$MASS.root > "$sdir/hadd.log" 2>&1
  done; done
}

do_plots() {
  (( DRY )) && { echo "+ python3 plotting block -> plots_statOnly_partialRun3/{scan1D,scan2D}/"; return 0; }
  python3 - "$BASE" <<'PY'
import sys, os, glob, numpy as np, ROOT, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d, griddata
ROOT.gROOT.SetBatch(True)
base = sys.argv[1]; out = os.path.join(base, "plots_statOnly_partialRun3")
for d in ("scan1D", "scan2D"): os.makedirs(os.path.join(out, d), exist_ok=True)
CARDS = ["noprune", "prune0p001"]; MODELS = ["ttHtHW_tHq-inclusive", "ttHtHW_tHq-fiducial", "ttH_tH-inclusive", "ttH_tH-fiducial"]
LABEL = {("ttHtHW_tHq", "r_ttH"): r"$r_{t\bar{t}H+tHW}$", ("ttHtHW_tHq", "r_tHq"): r"$r_{tHq}$",
         ("ttH_tH", "r_ttH"): r"$r_{t\bar{t}H}$", ("ttH_tH", "r_tH"): r"$r_{tH}$ (tHq+tHW)"}
CARD_TXT = {"noprune": "no pruning", "prune0p001": "0.1% pruning"}
HEAD = "CMS Internal   stat-only, SM Asimov, 2022-2024 (172.4 fb$^{-1}$, 13.6 TeV)"

def tree(path, cols):
    f = ROOT.TFile.Open(path); t = f.Get("limit"); rows = []
    for e in t: rows.append([getattr(e, c) for c in cols])
    f.Close(); return np.array(rows)

def crossings(x, y, level):
    xs = []
    for i in range(len(x) - 1):
        if (y[i] - level) * (y[i + 1] - level) < 0:
            xs.append(x[i] + (level - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i]))
    return xs

def scan1d(card, model, poi):
    f = glob.glob(os.path.join(base, "ws_%s_%s" % (card, model), "scans", "scan1D_%s" % poi, "higgsCombine_scan1D_*.root"))
    a = tree(f[0], [poi, "deltaNLL", "quantileExpected"]); a = a[a[:, 2] > -1.5]
    x, y = a[:, 0], 2 * a[:, 1]; o = np.argsort(x); x, y = x[o], y[o]; y = y - y.min()
    return x, y

summary = []
# 1D: one plot per card, model and POI, and comparisons
for card in CARDS:
    for model in MODELS:
        group, kind = model.split("-")
        for poi in (["r_ttH", "r_tHq"] if group == "ttHtHW_tHq" else ["r_ttH", "r_tH"]):
            x, y = scan1d(card, model, poi)
            c1, c2 = crossings(x, y, 1), crossings(x, y, 4)
            lo1, hi1 = (min(c1), max(c1)) if len(c1) >= 2 else (np.nan, np.nan)
            best = x[np.argmin(y)]
            summary.append((card, model, poi, best, lo1, hi1, c2))
            fig, ax = plt.subplots(figsize=(6.4, 4.8))
            ax.plot(x, y, "o-", ms=3, color="black")
            for lv, lab in ((1, r"68%"), (4, r"95%")): ax.axhline(lv, color="red", ls="--", lw=0.8); ax.text(x.max(), lv + 0.1, lab, ha="right", color="red", fontsize=8)
            ax.set_ylim(0, 8); ax.set_xlim(x.min(), x.max())
            ax.set_xlabel(LABEL[(group, poi)]); ax.set_ylabel(r"$-2\Delta\ln L$")
            ax.set_title("%s, %s, %s" % (group, kind, CARD_TXT[card]), fontsize=10)
            ax.text(0.03, 0.95, r"%s = %.2f $^{+%.2f}_{-%.2f}$" % (LABEL[(group, poi)], best, hi1 - best, best - lo1) + "\n(other POI profiled)",
                    transform=ax.transAxes, va="top", fontsize=9)
            fig.text(0.01, 0.005, HEAD, fontsize=7)
            fig.savefig(os.path.join(out, "scan1D", "scan1D_%s_%s_%s.png" % (card, model, poi)), dpi=150, bbox_inches="tight")
            fig.savefig(os.path.join(out, "scan1D", "scan1D_%s_%s_%s.pdf" % (card, model, poi)), bbox_inches="tight"); plt.close(fig)
# 1D comparisons: inclusive vs fiducial, and both models for r_ttH (noprune); noprune vs pruned
cols = {"ttHtHW_tHq-inclusive": "#1f77b4", "ttHtHW_tHq-fiducial": "#1f77b4", "ttH_tH-inclusive": "#d62728", "ttH_tH-fiducial": "#d62728"}
for card in CARDS:
    for poi_set, name in (([("ttHtHW_tHq", "r_ttH"), ("ttH_tH", "r_ttH")], "r_ttH"), ([("ttHtHW_tHq", "r_tHq"), ("ttH_tH", "r_tH")], "rtH")):
        fig, ax = plt.subplots(figsize=(6.4, 4.8))
        for group, poi in poi_set:
            for kind, ls in (("inclusive", "-"), ("fiducial", "--")):
                x, y = scan1d(card, group + "-" + kind, poi)
                ax.plot(x, y, ls, color=cols[group + "-" + kind], label="%s, %s: %s" % (group, kind, LABEL[(group, poi)]))
        for lv in (1, 4): ax.axhline(lv, color="grey", ls=":", lw=0.8)
        ax.set_ylim(0, 8); ax.set_ylabel(r"$-2\Delta\ln L$"); ax.set_xlabel("signal strength")
        ax.set_title("Model comparison, %s" % CARD_TXT[card], fontsize=10); ax.legend(fontsize=8, loc="upper center")
        fig.text(0.01, 0.005, HEAD, fontsize=7)
        fig.savefig(os.path.join(out, "scan1D", "compare_models_%s_%s.png" % (card, name)), dpi=150, bbox_inches="tight")
        fig.savefig(os.path.join(out, "scan1D", "compare_models_%s_%s.pdf" % (card, name)), bbox_inches="tight"); plt.close(fig)
for model in MODELS:
    group, kind = model.split("-")
    for poi in (["r_ttH", "r_tHq"] if group == "ttHtHW_tHq" else ["r_ttH", "r_tH"]):
        fig, ax = plt.subplots(figsize=(6.4, 4.8))
        for card, ls in (("noprune", "-"), ("prune0p001", "--")):
            x, y = scan1d(card, model, poi); ax.plot(x, y, ls, label=CARD_TXT[card])
        for lv in (1, 4): ax.axhline(lv, color="grey", ls=":", lw=0.8)
        ax.set_ylim(0, 8); ax.set_xlabel(LABEL[(group, poi)]); ax.set_ylabel(r"$-2\Delta\ln L$")
        ax.set_title("Pruning comparison: %s, %s" % (group, kind), fontsize=10); ax.legend(fontsize=9)
        fig.text(0.01, 0.005, HEAD, fontsize=7)
        fig.savefig(os.path.join(out, "scan1D", "compare_pruning_%s_%s.png" % (model, poi)), dpi=150, bbox_inches="tight")
        fig.savefig(os.path.join(out, "scan1D", "compare_pruning_%s_%s.pdf" % (model, poi)), bbox_inches="tight"); plt.close(fig)
with open(os.path.join(out, "scan1D", "intervals_from_scans.txt"), "w") as fh:
    fh.write("# card model POI best lo68 hi68 crossings(2dNLL=4)\n")
    for card, model, poi, best, lo, hi, c2 in summary:
        fh.write("%-10s %-22s %-6s %.3f %.3f %.3f %s\n" % (card, model, poi, best, lo, hi, " ".join("%.3f" % v for v in c2)))
# 2D
for card in CARDS:
    for model in MODELS:
        group, kind = model.split("-"); py = "r_tHq" if group == "ttHtHW_tHq" else "r_tH"
        f = os.path.join(base, "ws_%s_%s" % (card, model), "scans", "scan2D", "scan2D.root")
        if not os.path.exists(f): continue
        a = tree(f, ["r_ttH", py, "deltaNLL", "quantileExpected"]); a = a[a[:, 3] > -1.5]
        x, y, z = a[:, 1], a[:, 0], 2 * a[:, 2]; ok = np.isfinite(z); x, y, z = x[ok], y[ok], z[ok] - z[ok].min()
        gx, gy = np.meshgrid(np.linspace(x.min(), x.max(), 200), np.linspace(y.min(), y.max(), 200))
        gz = griddata((x, y), z, (gx, gy), method="linear")
        fig, ax = plt.subplots(figsize=(6.4, 5.2))
        im = ax.pcolormesh(gx, gy, np.clip(gz, 0, 12), cmap="viridis_r", shading="auto")
        cs = ax.contour(gx, gy, gz, levels=[2.30, 5.99], colors=["white", "white"], linestyles=["-", "--"])
        fig.colorbar(im, ax=ax, label=r"$-2\Delta\ln L$")
        ax.plot([1], [1], "P", color="red", ms=9, label="SM (best fit on Asimov)")
        ax.plot([], [], "w-", label="68% CL"); ax.plot([], [], "w--", label="95% CL")
        ax.set_xlabel(LABEL[(group, py)]); ax.set_ylabel(LABEL[(group, "r_ttH")])
        ax.set_title("%s, %s, %s" % (group, kind, CARD_TXT[card]), fontsize=10)
        leg = ax.legend(fontsize=8, loc="upper right", facecolor="grey", framealpha=0.6)
        fig.text(0.01, 0.005, HEAD, fontsize=7)
        fig.savefig(os.path.join(out, "scan2D", "scan2D_%s_%s.png" % (card, model)), dpi=150, bbox_inches="tight")
        fig.savefig(os.path.join(out, "scan2D", "scan2D_%s_%s.pdf" % (card, model)), bbox_inches="tight"); plt.close(fig)
print("plots written to", out)
PY
}

PLOTDIR="$BASE/plots_statOnly_partialRun3"
PLOTS_CODE="$BASE/../Plots"
ERAS_LABEL="Five eras (2022-2024)"
LUMI_LABEL="172.4 fb^{-1} (13.6 TeV)"
snap_dir()  { echo "$BASE/ws_$1_ttHtHW_tHq-fiducial/snapshot"; }
snap_file() { echo "$(snap_dir "$1")/higgsCombine_Fiducial_AsimovPostfit.MultiDimFit.mH$MASS.$SEED.root"; }

do_snapshot() {
  for card in "${CARDS[@]}"; do
    local d; d=$(snap_dir "$card")
    run_in "$d" combine -M MultiDimFit "$(ws_of "$card" ttHtHW_tHq-fiducial)" -m "$MASS" -t -1 --toysFile "$(d2_of "$card")" \
      --algo none -P r_ttH -P r_tHq --floatOtherPOIs 1 --setParameters "$(setp_of ttHtHW_tHq-fiducial)" --freezeParameters MH \
      "${RTD[@]}" "${MINI[@]}" --saveWorkspace --saveFitResult --saveToys --saveSpecifiedIndex "$IDX" -s "$SEED" -n _Fiducial_AsimovPostfit
    (( DRY )) && continue
    [[ -f "$d/validation.json" ]] || python3 - "$d" "$(snap_file "$card")" <<'PY'
import sys, json, ROOT
ROOT.gROOT.SetBatch(True)
d, snap = sys.argv[1], sys.argv[2]
fr = ROOT.TFile.Open(d + "/multidimfit_Fiducial_AsimovPostfit.root").Get("fit_mdf")
f = ROOT.TFile.Open(snap); w = f.Get("w"); toy = f.Get("toys/toy_asimov")
assert w and w.getSnapshot("MultiDimFit") and toy, "snapshot file incomplete"
v = {"fit_status": fr.status(), "covariance_quality": fr.covQual(), "edm": fr.edm(),
     "parameters": {p: fr.floatParsFinal().find(p).getVal() for p in ("r_ttH", "r_tHq")},
     "asimov_entries": toy.numEntries(), "asimov_sum_weights": toy.sumEntries(), "saved_workspace": snap}
json.dump(v, open(d + "/validation.json", "w"), indent=2); print("  ", v)
PY
  done
}

do_yields() {
  for card in "${CARDS[@]}"; do
    local out="$PLOTDIR/yields_$card" n lab
    if [[ $card == noprune ]]; then n=1236; lab="no pruning (only negative-yield rows dropped)"; else n=559; lab="after 0.1% true-yield card pruning"; fi
    local cmd=(python3 -B "$PLOTS_CODE/make_fiducial_yield_tables.py" --workspace "$(ws_of "$card" ttHtHW_tHq-fiducial)" --outdir "$out"
               --mass "$MASS" --expected-rows "$n" --eras-label "$ERAS_LABEL" --pruning-label "$lab")
    local cmd2=(python3 -B "$PLOTS_CODE/compact_yield_tables.py" --input-dir "$out" --eras-label "$ERAS_LABEL")
    if (( DRY )); then printf '%q ' "${cmd[@]}"; echo; printf '%q ' "${cmd2[@]}"; echo; continue; fi
    [[ -d "$out" ]] && { echo "SKIP (exists) ${out#$BASE/}"; continue; }
    echo "RUN yields $card"; "${cmd[@]}" > "$PLOTDIR/yields_$card.log" 2>&1; "${cmd2[@]}" >> "$PLOTDIR/yields_$card.log" 2>&1
  done
}

do_limitplots() {
  (( DRY )) && { echo "+ python3 plotting block -> plots_statOnly_partialRun3/limits/"; return 0; }
  python3 - "$BASE" <<'PY'
import sys, os, json, ROOT, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
ROOT.gROOT.SetBatch(True); ROOT.gErrorIgnoreLevel = ROOT.kError
base = sys.argv[1]; out = os.path.join(base, "plots_statOnly_partialRun3", "limits"); os.makedirs(out, exist_ok=True)
CARDS = ["noprune", "prune0p001"]; MODELS = ["ttHtHW_tHq-inclusive", "ttHtHW_tHq-fiducial", "ttH_tH-inclusive", "ttH_tH-fiducial"]
CARD_TXT = {"noprune": "no pruning", "prune0p001": "0.1% pruning"}
TH_LABEL = {"r_tHq": r"$\mu_{tHq}$", "r_tH": r"$\mu_{tH}$ (tHq+tHW)"}
TTH_LABEL = {"ttHtHW_tHq": r"$\mu_{t\bar{t}H+tHW}$", "ttH_tH": r"$\mu_{t\bar{t}H}$"}
HEAD = "CMS Private work   stat-only, SM Asimov, 2022-2024 (172.4 fb$^{-1}$, 13.6 TeV)"
def first(path, col="limit"):
    f = ROOT.TFile.Open(path); t = f.Get("limit"); vals = []
    for i in range(t.GetEntries()):
        t.GetEntry(i); vals.append((round(t.quantileExpected, 3), getattr(t, col)))
    return vals
res = []
for card in CARDS:
    for model in MODELS:
        group = model.split("-")[0]; th = "r_tHq" if group == "ttHtHW_tHq" else "r_tH"
        d = os.path.join(base, "ws_%s_%s" % (card, model), "fits")
        lim = dict(first(os.path.join(d, "limit_%s_nuisfix" % th, "higgsCombine_%s.AsymptoticLimits.mH125.09.root" % th)))
        q = [lim[k] for k in (0.025, 0.16, 0.5, 0.84, 0.975)]
        z = {p: first(os.path.join(d, "significance_" + p, "higgsCombine_%s.Significance.mH125.09.root" % p))[0][1] for p in ("r_ttH", th)}
        res.append(dict(card=card, model=model, group=group, th=th, limit_quantiles=q, Z_ttH=z["r_ttH"], Z_tH=z[th]))
json.dump({"rows": res, "limit_meaning": "AsymptoticLimits --run expected on the D2 SM Asimov: background-only (tH POI = 0) expected limit, r_ttH profiled; quantiles 2.5,16,50,84,97.5%.",
           "significance_meaning": "Significance on the D2 SM Asimov, other POI profiled."}, open(os.path.join(out, "limits_significance.json"), "w"), indent=2)
legend = [Line2D([0], [0], color="black", lw=2, ls="--", label="Median expected"), Patch(facecolor="#68c13f", label=r"Expected $\pm1\sigma$"),
          Patch(facecolor="#f5cf29", label=r"Expected $\pm2\sigma$"), Line2D([0], [0], color="0.45", lw=1.2, ls=":", label="SM strength = 1")]
def ylabel(r): return "%s, %s\n%s" % (r["model"], CARD_TXT[r["card"]], TH_LABEL[r["th"]])
def limit_plot(rows, name, title):
    fig, ax = plt.subplots(figsize=(8.6, 0.75 * len(rows) + 2.2))
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i; q0, q1, m, q3, q4 = r["limit_quantiles"]
        ax.add_patch(Rectangle((q0, y - .3), q4 - q0, .6, facecolor="#f5cf29", edgecolor="none"))
        ax.add_patch(Rectangle((q1, y - .3), q3 - q1, .6, facecolor="#68c13f", edgecolor="none"))
        ax.vlines(m, y - .36, y + .36, color="black", lw=2, ls="--"); ax.text(q4 + 0.3, y, "%.2f" % m, va="center", fontsize=10)
    ax.set_yticks(range(len(rows))[::-1], [ylabel(r) for r in rows], fontsize=9); ax.set_ylim(-.7, len(rows) - .3)
    ax.axvline(1, color=".45", ls=":", lw=1.2, zorder=0); ax.set_xlim(0, max(r["limit_quantiles"][4] for r in rows) * 1.18)
    ax.set_xlabel(r"95% CL$_s$ expected upper limit on the tH signal strength", fontsize=11); ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="0.92", lw=.6, zorder=0); fig.suptitle(title, fontsize=11, x=0.02, ha="left")
    ax.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=8, frameon=False, ncol=4)
    fig.text(0.01, 0.005, HEAD + ";  background-only expected (tH POI = 0), r_ttH profiled", fontsize=7)
    fig.tight_layout(rect=[0, .03, 1, 1])
    for ext in ("png", "pdf"): fig.savefig(os.path.join(out, name + "." + ext), dpi=170)
    plt.close(fig)
limit_plot(res, "expected_limits_tH_all", "Expected limits on the tH strength, all 8 workspaces")
for card in CARDS: limit_plot([r for r in res if r["card"] == card], "expected_limits_tH_" + card, "Expected limits on the tH strength, " + CARD_TXT[card])
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
labels = ["%s\n%s" % (m.replace("-", ", "), "") for m in MODELS]
import numpy as np
x = np.arange(len(MODELS)); wbar = 0.38
for ax, key, title in [(axes[0], "Z_ttH", r"$\mu_{t\bar{t}H(+tHW)}$"), (axes[1], "Z_tH", r"$\mu_{tHq}$ / $\mu_{tH}$")]:
    for k, (card, col) in enumerate([("noprune", "#2458a6"), ("prune0p001", "#e08214")]):
        v = [next(r[key] for r in res if r["card"] == card and r["model"] == m) for m in MODELS]
        b = ax.bar(x + (k - .5) * wbar, v, wbar, color=col, label=CARD_TXT[card])
        for xi, vi in zip(x + (k - .5) * wbar, v): ax.text(xi, vi + .05, "%.2f" % vi, ha="center", fontsize=8)
    ax.set_xticks(x, [m.replace("-", "\n") for m in MODELS], fontsize=9); ax.set_title("Expected significance of " + title, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="0.92")
axes[0].set_ylabel(r"expected significance [$\sigma$]"); axes[0].legend(fontsize=9, loc="upper right")
axes[0].set_ylim(0, 5.6)
fig.text(0.01, 0.005, HEAD + ";  other POI profiled", fontsize=7); fig.tight_layout(rect=[0, .03, 1, 1])
for ext in ("png", "pdf"): fig.savefig(os.path.join(out, "expected_significance." + ext), dpi=170)
plt.close(fig); print("limit/significance plots written to", out)
PY
}

do_mass() {
  for card in "${CARDS[@]}"; do
    local run; run=$(dirname "$(snap_dir "$card")")
    local out="$PLOTDIR/mass_asimov_$card"
    local cmd=(python3 -B "$PLOTS_CODE/plot_fiducial_mass.py" --run-dir "$run" --output-dir "$out")
    if (( DRY )); then printf '%q ' "${cmd[@]}"; echo; elif [[ -d "$out" ]]; then echo "SKIP (exists) ${out#$BASE/}"
    else echo "RUN mass_asimov $card"; "${cmd[@]}" > "$PLOTDIR/mass_asimov_$card.log" 2>&1; fi
    local bdir="$PLOTDIR/mass_blinded_$card"
    for blind in 116,134 120,130; do
      local ext="_${card}_blinded${blind/,/_}"
      local cmdb=(python3 -B "$PLOTS_CODE/makeSplusBModelPlot.py" --inputWSFile "$(snap_file "$card")" --loadSnapshot MultiDimFit
                  --cats all --doSumCategories --mass "$MASS" --blindingRegion "$blind" --nBins 80 --pdfNBins 3200 --ext "$ext" --lumi "$LUMI_LABEL")
      if (( DRY )); then printf '+ (cd %s)\n  ' "${bdir#$BASE/}"; printf '%q ' "${cmdb[@]}"; echo; continue; fi
      [[ -d "$bdir/SplusBModels$ext" ]] && { echo "SKIP (exists) ${bdir#$BASE/}/SplusBModels$ext"; continue; }
      mkdir -p "$bdir"; echo "RUN mass_blinded $card $blind"
      (cd "$bdir" && "${cmdb[@]}") > "$bdir/plot$ext.log" 2>&1
    done
  done
}

echo "Step: $STEP   $(date -Is)"
case "$STEP" in
  d2) do_d2 ;; fits) do_fits ;; scan1d) do_scan1d ;; scan2d) do_scan2d ;; plots) do_plots ;;
  snapshot) do_snapshot ;; yields) do_yields ;; limitplots) do_limitplots ;; mass) do_mass ;;
  all) do_d2; do_fits; do_scan1d; do_scan2d; do_plots; do_snapshot; do_yields; do_limitplots; do_mass ;;
esac
echo "Done: $STEP $(date -Is)"
