#!/usr/bin/env python3
"""Collect the Step 1 (10Nov) nominal bias results of the 8 ttH categories into one table.

    python3 summarize_10Nov.py   -> BiasStudy_10Nov_summary.csv and BiasStudy_10Nov_summary.md
Gaussian-fit pull mean per (category, truth function, injected r_ttH); pass if |bias| < 0.14.
wall% = best fits at the lower r_ttH limit (rMin).
"""
import csv, glob, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ["ttH_had_%d" % i for i in range(1, 5)] + ["ttH_lep_%d" % i for i in range(1, 5)]
rows = []
for cat in CATS:
    js = glob.glob(os.path.join(HERE, "BiasStudy_10Nov_%s" % cat, "full_*", "BiasPlots", "BiasResults_r_ttH_seed12345.json"))
    if len(js) != 1:
        print("missing/ambiguous results for", cat); continue
    d = json.load(open(js[0]))
    for k, e in d.items():
        lo = e["metadata"]["fitRanges"]["r_ttH"][0]; tol = e["boundaryTolerance"]
        bf = [t["values"]["bestFit"] for t in e["toyDiagnostics"] if "values" in t and t["values"].get("bestFit") is not None
              and math.isfinite(t["values"]["bestFit"])]
        wall = 100.0 * sum(abs(x - lo) <= tol for x in bf) / len(bf) if bf else float("nan")
        b = e["bias"]; status = "pass" if abs(b) < 0.14 else ("warn" if abs(b) < 0.20 else "fail")
        rows.append({"category": cat, "rMin": lo, "truth": e["function"], "r_ttH": e["truth_r_ttH"],
                     "fits_ok": e["completeTriplets"], "requested": e["completeTriplets"] + e.get("missingToyResults", 0),
                     "wall_pct": round(wall, 1), "bias": round(b, 3), "bias_err": round(e["gaussianFit"]["biasError"], 3),
                     "sigma": round(e["sigma"], 3), "status": status})
with open(os.path.join(HERE, "BiasStudy_10Nov_summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, "BiasStudy_10Nov_summary.md"), "w") as f:
    f.write("# 10Nov nominal bias of r_ttH (prune0p001 card, ttHtHW_tHq-fiducial, r_tHq = 1, 1000 toys)\n\n")
    f.write("| category | pass | warn (0.14-0.20) | fail (>0.20) | max wall% | min fits ok |\n|---|---|---|---|---|---|\n")
    for cat in CATS:
        rc = [r for r in rows if r["category"] == cat]
        if not rc: continue
        f.write("| %s | %d/%d | %d | %d | %.1f | %d |\n" % (cat, sum(r["status"] == "pass" for r in rc), len(rc),
                sum(r["status"] == "warn" for r in rc), sum(r["status"] == "fail" for r in rc),
                max(r["wall_pct"] for r in rc), min(r["fits_ok"] for r in rc)))
    f.write("\n| category | truth | r_ttH | bias | err | sigma | wall% | fits | status |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        f.write("| %s | %s | %g | %+.3f | %.3f | %.2f | %.1f | %d/%d | %s |\n" % (r["category"], r["truth"], r["r_ttH"], r["bias"],
                r["bias_err"], r["sigma"], r["wall_pct"], r["fits_ok"], r["requested"], r["status"]))
n = len(rows); print("%d points: pass %d, warn %d, fail %d" % (n, sum(r["status"] == "pass" for r in rows),
      sum(r["status"] == "warn" for r in rows), sum(r["status"] == "fail" for r in rows)))
