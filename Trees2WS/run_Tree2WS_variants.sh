#!/bin/bash
#
# Convert the CP / kappa_t variant signal trees (inputs_lamCP40_variants, copied from
# /eos/cms/store/group/phys_higgs/cmshgg/Run3_ttH_tH_CP/pewissma/outputForFinalFits_01Aug2026_lamCP40/root)
# to workspaces, with exactly the same converter and config as inputs_10Nov (run_Tree2WS_script.sh).
#
#   ./run_Tree2WS_variants.sh                        -> inclusive (ws_<mode>_incl)
#   ./run_Tree2WS_variants.sh --doInOutSplitting     -> fiducial  (ws_<mode>_in / ws_<mode>_out)
#   ONLY="ttH_CPodd_2024 tHW_Ktm1Ktt0_2024" ./run_Tree2WS_variants.sh --doInOutSplitting
#   NJOBS=4 (default) jobs in parallel.
#
# Variant folders: <proc>_<variant>_<era>, proc in {ttH,tHqHad,tHqLep,tHW}, variant in
#   CPodd (0,1)  Kt0Kttm1 (0,-1)  Kt0p7Ktt0p7 (1/sqrt2,1/sqrt2)  Kt0p7Kttm0p7 (1/sqrt2,-1/sqrt2)  Ktm1Ktt0 (-1,0)  Kt0Ktt0 (0,0)
# Production mode = tree-name prefix in the file: tth<variant> | tHqHad<variant> | tHqLep<variant> | tHW<variant>.
# Outputs are written next to each input file (trees2ws default). Existing outputs are skipped.
# Logs: logs_variants/<inclusive|fiducial>_<timestamp>/

set -o pipefail
Tree2WSDIR="/eos/user/r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Trees2WS"
CONFIG_SRC="$Tree2WSDIR/config_ttH_tH_partial_run3.py"
BASE="$Tree2WSDIR/inputs_lamCP40_variants"
NJOBS=${NJOBS:-4}

MODE="inclusive"; TAGS="incl"
[[ " $* " == *" --doInOutSplitting "* ]] && { MODE="fiducial"; TAGS="in out"; }
LOGDIR="$Tree2WSDIR/logs_variants/${MODE}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$LOGDIR" || exit 1
CONFIG="$LOGDIR/config_used.py"; cp "$CONFIG_SRC" "$CONFIG" || exit 1
exec > >(tee -a "$LOGDIR/run.log") 2>&1
echo "Mode: $MODE  extra args: $*  config: $CONFIG_SRC (frozen: $CONFIG)  started: $(date)"

mkdir -p "$LOGDIR/jobs"; : > "$LOGDIR/joblist.txt"
for d in "$BASE"/*_*_20*; do
    [[ -d "$d" ]] || continue
    JOB=$(basename "$d")
    [[ -n "$ONLY" && " $ONLY " != *" $JOB "* ]] && continue
    files=("$d"/output_*.root); INPUT=${files[0]}
    [[ -f "$INPUT" ]] || { echo "WARNING: no input in $d"; continue; }
    proc=${JOB%%_*}; rest=${JOB#*_}; variant=${rest%%_20*}; year=${rest#${variant}_}
    case $proc in ttH) pm="tth${variant}";; *) pm="${proc}${variant}";; esac
    skip=1; for t in $TAGS; do ls "$d/ws_${pm}_${t}/"*.root >/dev/null 2>&1 || skip=0; done
    (( skip )) && { echo "skip (exists): $JOB"; continue; }
    printf '#!/bin/bash\npython3 %s/trees2ws.py --inputConfig %s --inputTreeFile %s --inputMass 125 --productionMode %s --year %s %s\n' \
        "$Tree2WSDIR" "$CONFIG" "$INPUT" "$pm" "$year" "$*" > "$LOGDIR/jobs/$JOB.sh"
    echo "$JOB" >> "$LOGDIR/joblist.txt"
done
echo "$(wc -l < "$LOGDIR/joblist.txt") jobs, $NJOBS in parallel"
xargs -a "$LOGDIR/joblist.txt" -r -P "$NJOBS" -I{} bash -c \
    'bash '"$LOGDIR"'/jobs/{}.sh > '"$LOGDIR"'/{}.log 2>&1; rc=$?; echo "  [$(date +%H:%M:%S)] exit $rc {}"; [[ $rc == 0 ]] || tail -5 '"$LOGDIR"'/{}.log'
echo "Finished: $(date)"
grep -c "exit [1-9]" "$LOGDIR/run.log" && echo "SOME JOBS FAILED" || echo "All jobs completed"
