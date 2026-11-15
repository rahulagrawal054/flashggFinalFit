#!/usr/bin/env python3
"""Positivity floor of r_ttH per ttH category (10Nov single-category inputs).

Total expected density in a category (r_tHq = 1, other Higgs fixed at 1):
    lambda(m) = r_ttH * S_ttH(m) + S_fixed(m) + B_k(m)
S_ttH = ttH_in + tHW_in (the processes r_ttH scales in ttHtHW_tHq-fiducial), S_fixed = all other Higgs,
B_k = background function k of the envelope at its workspace (fit-to-data) parameters.
The floor for function k is   r_floor_k = max_m [ -(S_fixed + B_k) / S_ttH ]   (lambda >= 0 everywhere in 100-180 GeV).
The category floor is the most restrictive (largest) r_floor_k. rMin = 0.8 x floor (20% margin, as in the 27June recipe),
because toy fits move the background parameters away from the workspace values.

    python3 rmin_positivity_10Nov.py            (after cmsenv)  -> rmin_positivity_10Nov.json
"""
import json, os, re, sys, numpy as np, ROOT
ROOT.gROOT.SetBatch(True); ROOT.gSystem.Load("libHiggsAnalysisCombinedLimit"); ROOT.gErrorIgnoreLevel = ROOT.kError
HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "..", "inputs_DCB_10Nov")
CATS = ["ttH_had_%d" % i for i in range(1, 5)] + ["ttH_lep_%d" % i for i in range(1, 5)]
SCALED = re.compile(r"^(tth|tHW)_in_")
MARGIN = 0.8
out = {"model": "ttHtHW_tHq-fiducial", "margin": MARGIN, "categories": {}}
for cat in CATS:
    f = ROOT.TFile.Open(os.path.join(INP, "Datacard_%s_ttHtHW_tHq-fiducial.root" % cat)); w = f.Get("w")
    for v in ("r_ttH", "r_tHq"): w.var(v).setVal(1)
    w.var("MH").setVal(125.09)
    x = w.var("CMS_hgg_mass"); obs = ROOT.RooArgSet(x)
    grid = np.arange(100.0, 180.0 + 1e-9, 0.025)
    pre = "shapeSig_"; suf = "_" + cat
    sig = [p for p in w.allPdfs() if p.GetName().startswith(pre) and p.GetName().endswith(suf)]
    def dens(pdfs_norms):
        v = np.zeros_like(grid)
        for i, m in enumerate(grid):
            x.setVal(float(m)); v[i] = sum(n.getVal() * p.getVal(obs) for p, n in pdfs_norms)
        return v
    s_scaled, s_fixed = [], []
    for p in sig:
        proc = p.GetName()[len(pre):-len(suf)]
        n = w.function("n_exp_final_bin%s_proc_%s" % (cat, proc))
        (s_scaled if SCALED.match(proc) else s_fixed).append((p, n))
    S = dens(s_scaled); F = dens(s_fixed)
    bpdf = w.pdf("shapeBkg_bkg_mass_%s" % cat); bnorm = w.function("n_exp_final_bin%s_proc_bkg_mass" % cat)
    idx = w.cat("pdfindex_%s_13TeV" % cat); best = idx.getIndex()
    multi = [p for p in w.allPdfs() if p.InheritsFrom("RooMultiPdf")][0]
    funcs = {}
    for k in range(multi.getNumPdfs()):
        idx.setIndex(k); B = dens([(bpdf, bnorm)])
        ok = S > 1e-6 * S.max()
        ratio = -(F[ok] + B[ok]) / S[ok]; j = int(np.argmax(ratio))
        funcs[multi.getPdf(k).GetName().split("_")[-1]] = {"floor": float(ratio[j]), "at_mass": float(grid[ok][j]),
                                                         "bkg_density_at_peak": float(np.interp(125.09, grid, B))}
    idx.setIndex(best)
    floor = max(v["floor"] for v in funcs.values())
    out["categories"][cat] = {"S_ttH_events": float(np.trapz(S, grid)), "S_fixed_events": float(np.trapz(F, grid)),
                              "best_function": multi.getPdf(best).GetName().split("_")[-1],
                              "floor": floor, "limiting_function": max(funcs, key=lambda k: funcs[k]["floor"]),
                              "rMin": round(MARGIN * floor, 2), "functions": funcs}
    c = out["categories"][cat]
    print("%-10s S_ttH=%5.2f  floor=%7.3f (%s at %.2f GeV)  rMin=%6.2f" % (cat, c["S_ttH_events"], floor, c["limiting_function"],
          funcs[c["limiting_function"]]["at_mass"], c["rMin"]), flush=True)
json.dump(out, open(os.path.join(HERE, "rmin_positivity_10Nov.json"), "w"), indent=1)
