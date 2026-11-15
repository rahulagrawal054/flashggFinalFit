#!/usr/bin/env python3
"""Merge the Step 3 (10Nov, full workspace) chunks and make the Type-1 error table and plots.

    python3 summarize_full_10Nov.py   (after cmsenv)
For each tested POI: links every chunk's fixed/envelope Significance file into
10Nov_full_<poi>_merged_<N>toys/ (symbolic links, nothing copied), runs SummaryBiasSignificance.py on it,
checks that all chunks found the same best-fit pdfindex, and writes 10Nov_full_summary.{csv,md}.
"""
import csv, glob, json, math, os, subprocess, sys
import numpy as np, uproot
HERE = os.path.dirname(os.path.abspath(__file__))
THR = (1.0, 2.0, 3.0)
asym = {t: 0.5 * math.erfc(t / math.sqrt(2)) for t in THR}
rows = []
for poi, other in (("r_ttH", "r_tHq"), ("r_tHq", "r_ttH")):
    chunks = sorted(glob.glob(os.path.join(HERE, "10Nov_full_%s_c*_%s_%s_profiled1_*toys" % (poi, poi, other))))
    if not chunks: print("no chunks for", poi); continue
    idx = [json.load(open(os.path.join(c, "pdfindex.json"))) for c in chunks if os.path.exists(os.path.join(c, "pdfindex.json"))]
    same_index = len(idx) == len(chunks) and all(i == idx[0] for i in idx)
    files = {m: sorted(f for c in chunks for f in glob.glob(os.path.join(c, "higgsCombine_%s_%s_test_*.Significance.*.root" % (m, poi))))
             for m in ("fixed", "envelope")}
    z = {m: np.concatenate([uproot.open(f)["limit"]["limit"].array(library="np") for f in fl]) if fl else np.array([])
         for m, fl in files.items()}
    n_exp = sum(int(c.rsplit("_", 1)[1][:-4]) for c in chunks)
    merged = os.path.join(HERE, "10Nov_full_%s_merged_%dtoys" % (poi, n_exp)); os.makedirs(merged, exist_ok=True)
    for fl in files.values():
        for f in fl:
            dst = os.path.join(merged, os.path.basename(f))
            if not os.path.lexists(dst): os.symlink(os.path.relpath(f, merged), dst)
    subprocess.run([sys.executable, "-B", os.path.join(HERE, "SummaryBiasSignificance.py"), "-i", merged,
                    "--expectedToys", str(n_exp)], check=False, stdout=subprocess.DEVNULL)
    for m in ("fixed", "envelope"):
        zz = z[m][np.isfinite(z[m])]; n = len(zz)
        if not n: print("no results", poi, m); continue
        row = {"poi": poi, "profiled": other, "mode": m, "chunks": len(files[m]), "toys": n, "expected": n_exp,
               "non_finite": len(z[m]) - n, "same_pdfindex_all_chunks": same_index, "median_Z": round(float(np.median(zz)), 3)}
        for t in THR:
            p = float(np.mean(zz > t)); row["P(Z>%g)" % t] = round(p, 4); row["err(Z>%g)" % t] = round(math.sqrt(max(p * (1 - p), 1.0 / n) / n), 4)
        rows.append(row)
if rows:
    with open(os.path.join(HERE, "10Nov_full_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(HERE, "10Nov_full_summary.md"), "w") as f:
        f.write("# 10Nov bias in significance, full workspace (prune0p001, ttHtHW_tHq-fiducial); other POI generated at 1, profiled\n\n")
        f.write("Asymptotic: P(Z>1)=%.4f, P(Z>2)=%.4f, P(Z>3)=%.5f\n\n" % tuple(asym[t] for t in THR))
        f.write("| test POI | mode | toys | median Z | P(Z>1) | P(Z>2) | P(Z>3) |\n|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write("| %s | %s | %d/%d | %.2f | %s |\n" % (r["poi"], r["mode"], r["toys"], r["expected"], r["median_Z"],
                    " | ".join("%.3f ± %.3f" % (r["P(Z>%g)" % t], r["err(Z>%g)" % t]) for t in THR)))
    for r in rows:
        print("%-6s %-8s n=%4d/%d medZ=%5.2f same_idx=%s  " % (r["poi"], r["mode"], r["toys"], r["expected"], r["median_Z"], r["same_pdfindex_all_chunks"]) +
              "  ".join("P(Z>%g)=%.3f±%.3f" % (t, r["P(Z>%g)" % t], r["err(Z>%g)" % t]) for t in THR))
