#!/usr/bin/env python3
"""Type-1 error table for the Step 2 (10Nov) bias in significance of r_tHq in the 6 tH categories.

    python3 summarize_10Nov.py   (after cmsenv)  -> 10Nov_summary.csv and 10Nov_summary.md
For each category: fraction of background-only toys (r_tHq = 0, r_ttH = 1 generated, profiled in the fit) with
significance Z above 1, 2, 3 (r_ttH profiled or fixed at 1 in the fit), for the generating function fixed and for the floating envelope, next to the
asymptotic expectation 1 - Phi(Z). Errors are binomial. A large fixed-vs-envelope difference means the envelope
biases the significance; a difference from the asymptotic value means asymptotic p-values are not accurate.
"""
import csv, glob, json, math, os
import numpy as np, uproot
HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ["tH_had_%d" % i for i in range(1, 5)] + ["tH_lep_%d" % i for i in range(1, 3)]
THR = (1.0, 2.0, 3.0)
asym = {t: 0.5 * math.erfc(t / math.sqrt(2)) for t in THR}
rows = []
def zvals(folder, mode):
    f = glob.glob(os.path.join(folder, "higgsCombine_%s_r_tHq_*.Significance.mH*.root" % mode))
    if len(f) != 1: return None
    z = uproot.open(f[0])["limit"]["limit"].array(library="np")
    return z[np.isfinite(z)], len(z)
for other, cat in [(o, c) for o in ("profiled", "fixed") for c in CATS]:
    folders = glob.glob(os.path.join(HERE, "10Nov_%s_r_tHq_r_ttH_%s1_*toys" % (cat, other)))
    if len(folders) != 1: print("missing", other, cat); continue
    fo = folders[0]; idx = json.load(open(os.path.join(fo, "pdfindex.json")))
    for mode in ("fixed", "envelope"):
        r = zvals(fo, mode)
        if r is None: print("missing", mode, cat); continue
        z, nraw = r; n = len(z)
        row = {"r_ttH": other, "category": cat, "best_index": list(idx.values())[0], "mode": mode, "toys": n, "non_finite": nraw - n,
               "median_Z": round(float(np.median(z)), 3)}
        for t in THR:
            p = float(np.mean(z > t)); e = math.sqrt(max(p * (1 - p), 1.0 / n) / n)
            row["P(Z>%g)" % t] = round(p, 4); row["err(Z>%g)" % t] = round(e, 4)
        rows.append(row)
with open(os.path.join(HERE, "10Nov_summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, "10Nov_summary.md"), "w") as f:
    f.write("# 10Nov bias in significance of r_tHq (tH categories, generated r_tHq=0, r_ttH=1; r_ttH profiled or fixed at 1 in the fit)\n\n")
    f.write("Asymptotic: P(Z>1)=%.4f, P(Z>2)=%.4f, P(Z>3)=%.5f\n\n" % tuple(asym[t] for t in THR))
    f.write("| r_ttH in fit | category | best index | mode | toys | median Z | P(Z>1) | P(Z>2) | P(Z>3) |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        f.write("| %s | %s | %d | %s | %d | %.2f | %s |\n" % (r["r_ttH"], r["category"], r["best_index"], r["mode"], r["toys"], r["median_Z"],
                " | ".join("%.3f ± %.3f" % (r["P(Z>%g)" % t], r["err(Z>%g)" % t]) for t in THR)))
for r in rows:
    print("%-8s %-9s %-8s n=%4d medZ=%5.2f  " % (r["r_ttH"], r["category"], r["mode"], r["toys"], r["median_Z"]) +
          "  ".join("P(Z>%g)=%.3f±%.3f" % (t, r["P(Z>%g)" % t], r["err(Z>%g)" % t]) for t in THR))
