#!/usr/bin/env python3
"""Per-category sigma_eff, S and B (Run 2 HIG-19-013 style), from the fitted D2 snapshot (0.1% pruned card).

    python3 catinfo.py        (after cmsenv)  -> catinfo.json, catinfo.md

sigma_eff : half-width of the smallest m_gg interval holding 68.3% of the ttH signal pdf (all eras, in+out) at m_H = 125.09.
S, B      : expected events inside that interval (+-sigma_eff around the peak). B = continuum background (snapshot pdf) + non-ttH Higgs.
Z_simple  : Asimov sqrt(2((s+b)ln(1+s/b)-s)) in the window; categories added in quadrature. A crude
            cross-check of the fit, not a replacement.
Per era   : ttH yield per fb^-1 in the 8 ttH categories and the ttH sigma_eff there.
"""
import json, math, os, re
import numpy as np
import ROOT
ROOT.gROOT.SetBatch(True); ROOT.gSystem.Load("libHiggsAnalysisCombinedLimit"); ROOT.gErrorIgnoreLevel = ROOT.kError
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "..", "asimov_D2_prune0p001", "2_clean_snapshot", "higgsCombine_D2_clean.MultiDimFit.mH125.09.root")
CATS = ["ttH_had_1", "ttH_had_2", "ttH_had_3", "ttH_had_4", "ttH_lep_1", "ttH_lep_2", "ttH_lep_3", "ttH_lep_4",
        "tH_had_1", "tH_had_2", "tH_had_3", "tH_had_4", "tH_lep_1", "tH_lep_2", "bkg_had", "bkg_lep"]
ERAS = {"2022preEE": 7.98, "2022postEE": 26.67, "2023preBPix": 18.063, "2023postBPix": 9.693, "2024": 109.95}
MH = 125.09

f = ROOT.TFile.Open(SNAP); w = f.Get("w"); w.loadSnapshot("MultiDimFit")
w.var("MH").setVal(MH)
for p in ("r_ttH", "r_tHq"):
    w.var(p).setVal(1)
x = w.var("CMS_hgg_mass"); xs = np.arange(100.0, 180.0, 0.02) + 0.01; dx = 0.02
nset = ROOT.RooArgSet(x)


def shape(pdfname):
    pdf = w.pdf(pdfname); v = np.empty(len(xs))
    for i, m in enumerate(xs):
        x.setVal(m); v[i] = pdf.getVal(nset)
    return v / (v.sum() * dx)


def sigma_eff(dens):
    c = np.cumsum(dens) * dx; best = (1e9, 0, 0); j = 0
    for i in range(len(xs)):
        while j < len(xs) and c[j] - (c[i - 1] if i else 0) < 0.683:
            j += 1
        if j >= len(xs): break
        if xs[j] - xs[i] < best[0]: best = (xs[j] - xs[i], xs[i] - dx / 2, xs[j] + dx / 2)
    return (0.5 * (best[0] + dx), best[1], best[2])   # CMS sigma_eff = HALF the narrowest 68.3% interval


def zasimov(s, b):
    return math.sqrt(2 * ((s + b) * math.log(1 + s / b) - s)) if b > 0 and s > 0 else 0.0


out = {"categories": {}, "eras": {}}
era_tth = {e: {"N": 0.0, "dens": np.zeros(len(xs))} for e in ERAS}
for cat in CATS:
    procs = {}
    for fn in list(w.allFunctions()) + list(w.allVars()):   # processes fixed at 1 store n_exp as a RooRealVar
        n = fn.GetName(); m = re.match(r"n_exp_bin%s_proc_(.+)$" % cat, n)
        if m:
            pr = m.group(1)
            norm = w.function("shapeSig_%s_%s__norm" % (pr, cat)) if pr != "bkg_mass" else w.function("shapeBkg_bkg_mass_%s__norm" % cat)
            procs[pr] = fn.getVal() * (norm.getVal() if norm else 1.0)
    sig = {p: N for p, N in procs.items() if p != "bkg_mass" and N > 0}
    dens = {p: shape("shapeSig_%s_%s" % (p, cat)) for p in sig}
    tth = sum(sig[p] * dens[p] for p in sig if p.startswith("tth_"))
    ntth = sum(sig[p] for p in sig if p.startswith("tth_"))
    se, lo, hi = sigma_eff(tth / ntth)
    win = (xs >= lo) & (xs <= hi)
    inwin = lambda keys: sum(sig[p] * dens[p][win].sum() * dx for p in keys)
    S_tth = inwin([p for p in sig if p.startswith("tth_")])
    S_thq = inwin([p for p in sig if p.startswith("tHq")])
    S_thw = inwin([p for p in sig if p.startswith("tHW")])
    S_oth = inwin([p for p in sig if not p.startswith(("tth_", "tHq", "tHW"))])
    bkgN = w.function("shapeBkg_bkg_mass_%s__norm" % cat).getVal(); bd = shape("shapeBkg_bkg_mass_%s" % cat)
    B = bkgN * bd[win].sum() * dx
    out["categories"][cat] = {"N_ttH": ntth, "N_tHq": sum(sig[p] for p in sig if p.startswith("tHq")),
                              "sigma_eff": se, "sigma_eff_rel_pct": 100 * se / MH, "window": [lo, hi],
                              "S_ttH": S_tth, "S_tHq": S_thq, "S_tHW": S_thw, "S_otherH": S_oth, "B_cont": B,
                              "Z_simple_ttH": zasimov(S_tth, B + S_oth + S_thq + S_thw),
                              "Z_simple_ttH_tHW": zasimov(S_tth + S_thw, B + S_oth + S_thq),
                              "Z_simple_tHq": zasimov(S_thq, B + S_oth + S_tth + S_thw)}
    if cat.startswith("ttH_"):
        for e in ERAS:
            ks = [p for p in sig if p.startswith("tth_") and ("_%s_" % e) in p]
            n = sum(sig[p] for p in ks); era_tth[e]["N"] += n
            era_tth[e]["dens"] += sum(sig[p] * dens[p] for p in ks) if ks else 0
    print("%-10s sigma_eff %.2f GeV (%.2f%%)  S_ttH %.2f  B %.1f  Z %.2f" % (cat, se, 100 * se / MH, S_tth, B, out["categories"][cat]["Z_simple_ttH"]))

for e, d in era_tth.items():
    se = sigma_eff(d["dens"] / d["N"])[0] if d["N"] > 0 else float("nan")
    out["eras"][e] = {"lumi": ERAS[e], "N_ttH_ttHcats": d["N"], "N_per_fb": d["N"] / ERAS[e], "sigma_eff": se, "sigma_eff_rel_pct": 100 * se / MH}
C = out["categories"]
q = lambda key, cats: math.sqrt(sum(C[c][key] ** 2 for c in cats))
ttHc = [c for c in CATS if c.startswith("ttH_")]
out["totals"] = {"Z_simple_ttH_all16": q("Z_simple_ttH", CATS), "Z_simple_ttH_ttHcats": q("Z_simple_ttH", ttHc),
                 "Z_simple_tHq_all16": q("Z_simple_tHq", CATS)}
json.dump(out, open(os.path.join(HERE, "catinfo.json"), "w"), indent=1)

with open(os.path.join(HERE, "catinfo.md"), "w") as md:
    md.write("# Per-category sigma_eff, S, B (0.1%% pruned card, fitted D2 snapshot, m_H = %.2f)\n\n" % MH)
    md.write("| category | N ttH | sigma_eff [GeV] | sigma_eff [%] | S ttH (win) | S tHq (win) | S other H (win) | B cont. (win) | S/sqrt(B) | Z_simple ttH |\n|---|---|---|---|---|---|---|---|---|---|\n")
    for c in CATS:
        d = C[c]
        md.write("| %s | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.1f | %.2f | %.2f |\n" % (c, d["N_ttH"], d["sigma_eff"], d["sigma_eff_rel_pct"],
                 d["S_ttH"], d["S_tHq"], d["S_otherH"], d["B_cont"], d["S_ttH"] / math.sqrt(d["B_cont"]) if d["B_cont"] > 0 else 0, d["Z_simple_ttH"]))
    t = out["totals"]
    md.write("\nZ_simple (quadrature): ttH all 16 = %.2f, ttH categories only = %.2f; tHq all 16 = %.2f\n\n" % (t["Z_simple_ttH_all16"], t["Z_simple_ttH_ttHcats"], t["Z_simple_tHq_all16"]))
    md.write("| era | lumi [fb-1] | ttH in ttH cats | ttH per fb-1 | sigma_eff [GeV] | sigma_eff [%] |\n|---|---|---|---|---|---|\n")
    for e, d in out["eras"].items():
        md.write("| %s | %.2f | %.2f | %.3f | %.2f | %.2f |\n" % (e, d["lumi"], d["N_ttH_ttHcats"], d["N_per_fb"], d["sigma_eff"], d["sigma_eff_rel_pct"]))
print(open(os.path.join(HERE, "catinfo.md")).read())
