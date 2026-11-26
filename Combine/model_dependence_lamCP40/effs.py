#!/usr/bin/env python3
"""Step 1: selection efficiency x acceptance per (model, process, in/out, era, category), from the input trees.

    python3 effs.py      (after cmsenv)  -> effs.json

eff = sum of the tree branch "weight" over the events of one category tree, split into
    in  : fiducialGeometricFlag == True and GenNBJet > 0
    out : everything else
This is exactly what Trees2WS/trees2ws.py --doInOutSplitting puts in the RooDataSets (weight = tree "weight", no
extra cuts), and HiggsDNA weights are eff x acc, so expected yield = sigma(model) x BR x eff x lumi.
Reading the trees directly (3 branches) avoids the variant workspaces: the CP-odd ttH "in" workspaces are
> 1 GB uncompressed and ROOT cannot read them back.

SM      : Trees2WS/inputs_10Nov/<Dir>_<era>/output_*.root            tree prefix <mode>
variants: Trees2WS/inputs_lamCP40_variants/<Dir>_<var>_<era>/output_*.root  tree prefix <mode><var>
"""
import glob, json, os, sys
import numpy as np, uproot
HERE = os.path.dirname(os.path.abspath(__file__))
T2W = os.path.join(HERE, "..", "..", "Trees2WS")
ERAS = ["2022preEE", "2022postEE", "2023preBPix", "2023postBPix", "2024"]
CATS = ["ttH_had_1", "ttH_had_2", "ttH_had_3", "ttH_had_4", "ttH_lep_1", "ttH_lep_2", "ttH_lep_3", "ttH_lep_4",
        "tH_had_1", "tH_had_2", "tH_had_3", "tH_had_4", "tH_lep_1", "tH_lep_2", "bkg_had", "bkg_lep"]
PROCS = {"tth": "ttH", "tHqHad": "tHqHad", "tHqLep": "tHqLep", "tHW": "tHW"}   # datacard name -> folder prefix
MODELS = ["SM", "CPodd", "Kt0Kttm1", "Kt0p7Ktt0p7", "Kt0p7Kttm0p7", "Ktm1Ktt0", "Kt0Ktt0"]

out = {"effs": {}, "missing": [], "n_events": {}}
for model in MODELS:
    for proc, folder in PROCS.items():
        mode = proc if model == "SM" else proc + model
        for era in ERAS:
            d = os.path.join(T2W, "inputs_10Nov", "%s_%s" % (folder, era)) if model == "SM" else \
                os.path.join(T2W, "inputs_lamCP40_variants", "%s_%s_%s" % (folder, model, era))
            files = glob.glob(os.path.join(d, "output_*.root"))
            if not files:
                out["missing"].append("%s|%s|%s" % (model, proc, era)); continue
            f = uproot.open(files[0])
            vin, vout, nev = {}, {}, 0
            for c in CATS:
                name = "DiphotonTree/%s_125_13TeV_%s" % (mode, c)
                if name not in f:
                    vin[c] = vout[c] = 0.0; continue
                a = f[name].arrays(["weight", "fiducialGeometricFlag", "GenNBJet"], library="np")
                m = (a["fiducialGeometricFlag"] == True) & (a["GenNBJet"] > 0)
                vin[c] = float(a["weight"][m].sum()); vout[c] = float(a["weight"][~m].sum()); nev += len(m)
            out["effs"]["%s|%s|in|%s" % (model, proc, era)] = vin
            out["effs"]["%s|%s|out|%s" % (model, proc, era)] = vout
            out["n_events"]["%s|%s|%s" % (model, proc, era)] = nev
    print("%-13s done" % model, flush=True)
json.dump(out, open(os.path.join(HERE, "effs.json"), "w"), indent=1)
print("missing:", len(out["missing"]), out["missing"][:12])
