#!/usr/bin/env python3
"""CMS-style plots for the 0.1%-pruned card, three POI groupings, inclusive and fiducial (6 workspaces).

    python3 plot_models_prune0p001.py        (after cmsenv; needs fits, scan1d, scan2d of run_statOnly_partialRun3.sh)

  1) ttHtHW_tHq : r_ttH = ttH + tHW,  r_tHq = tHq (had + lep)
  2) ttH_tH     : r_ttH = ttH,        r_tH  = tHq (had + lep) + tHW
  3) ttH_tHq    : r_ttH = ttH,        r_tHq = tHq (had + lep), tHW fixed at 1
All on the SM Asimov D2, stat-only, the other POI profiled.

Output: plots_prune0p001_models/
  scan1D/   ../Plots/plot1DScan_fiducial.py (CombineHarvester plot1DScan): inclusive vs fiducial per model and POI,
            and model comparisons for r_ttH and r_tHq
  scan2D/   ../Plots/make2DPlot_tri.py: one per model and definition (68%/95% CL, best fit, SM)
  summary/  expected significance and 95% CL expected limits (mplhep CMS style)
  results.json  best fit and 68% intervals (singles), significances and limit quantiles
"""
import glob, json, os, subprocess, sys
import numpy as np, uproot
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep

BASE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(BASE, "..", "Plots")
OUT = os.path.join(BASE, "plots_prune0p001_models")
CARD = "prune0p001"
LUMI_ROOT = "172.4 fb^{-1} (13.6 TeV)"
LUMI = 172.4
SUB = "Private work"
KINDS = ["inclusive", "fiducial"]
# model -> (short title, {POI: (ROOT label, matplotlib label)})
MODELS = {
    "ttHtHW_tHq": ("r_{ttH} = ttH+tHW, r_{tHq} = tHq",
                   {"r_ttH": ("#mu_{t#bar{t}H+tHW}", r"$\mu_{t\bar{t}H+tHW}$"), "r_tHq": ("#mu_{tHq}", r"$\mu_{tHq}$")}),
    "ttH_tH":     ("r_{ttH} = ttH, r_{tH} = tHq+tHW",
                   {"r_ttH": ("#mu_{t#bar{t}H}", r"$\mu_{t\bar{t}H}$"), "r_tH": ("#mu_{tH} (tHq+tHW)", r"$\mu_{tH}$ (tHq+tHW)")}),
    "ttH_tHq":    ("r_{ttH} = ttH, r_{tHq} = tHq, tHW = 1",
                   {"r_ttH": ("#mu_{t#bar{t}H}", r"$\mu_{t\bar{t}H}$"), "r_tHq": ("#mu_{tHq} (tHW = 1)", r"$\mu_{tHq}$ (tHW = 1)")}),
}
MODEL_TXT = {"ttHtHW_tHq": "(1) ttH+tHW / tHq", "ttH_tH": "(2) ttH / tHq+tHW", "ttH_tHq": "(3) ttH / tHq, tHW = 1"}
COL = {"inclusive": "#2a78d6", "fiducial": "#eb6834"}   # validated categorical slots 1-2
MRK = {"inclusive": "o", "fiducial": "s"}


def wsdir(model, kind):
    return os.path.join(BASE, "ws_%s_%s-%s" % (CARD, model, kind))


def one(pattern):
    f = glob.glob(pattern)
    if len(f) != 1:
        raise SystemExit("expected one file for %s, found %d" % (pattern, len(f)))
    return f[0]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode:
        print(p.stdout[-2000:]); raise SystemExit("failed: " + " ".join(cmd))


for d in ("scan1D", "scan2D", "summary"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

# ---------------- numbers ----------------
res = {}
for model, (_, pois) in MODELS.items():
    for kind in KINDS:
        key = "%s-%s" % (model, kind); d = wsdir(model, kind); r = {}
        names = list(pois)
        t = uproot.open(one(os.path.join(d, "fits", "singles", "higgsCombine_singles.MultiDimFit.*.root")))["limit"]
        v = {p: t[p].array(library="np") for p in names}
        for i, p in enumerate(names):
            best = float(v[p][0]); lo = float(v[p][1 + 2 * i]); hi = float(v[p][2 + 2 * i])
            r[p] = {"best": best, "lo": lo, "hi": hi}
            z = uproot.open(one(os.path.join(d, "fits", "significance_%s" % p, "higgsCombine_*.Significance.*.root")))["limit"]
            r[p]["Z"] = float(z["limit"].array(library="np")[0])
        tH = names[1]
        lt = uproot.open(one(os.path.join(d, "fits", "limit_%s_nuisfix" % tH, "higgsCombine_*.AsymptoticLimits.*.root")))["limit"]
        r["limit_" + tH] = [float(x) for x in lt["limit"].array(library="np")]
        res[key] = r
json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)

# ---------------- 1D scans (CombineHarvester plot1DScan) ----------------
def scanfile(model, kind, poi):
    return one(os.path.join(wsdir(model, kind), "scans", "scan1D_%s" % poi, "higgsCombine_scan1D_*.root"))


s1 = os.path.join(OUT, "scan1D")
for model, (_, pois) in MODELS.items():
    tr = os.path.join(s1, "translate_%s.json" % model)
    json.dump({p: lab[0] for p, lab in pois.items()}, open(tr, "w"))
    for poi in pois:
        run([sys.executable, os.path.join(PLOTS, "plot1DScan_fiducial.py"), scanfile(model, "inclusive", poi), "--POI", poi,
             "--translate", tr, "--main-label", "Inclusive", "--main-color", "1",
             "--others", "%s:Fiducial:2" % scanfile(model, "fiducial", poi),
             "--logo-sub", SUB, "--logo-pos", "0", "--y-cut", "12", "--y-max", "10", "--lumi", LUMI_ROOT, "-o", "scan1D_%s_%s" % (model, poi)], s1)
# model comparisons (same POI name)
for kind in KINDS:
    tr = os.path.join(s1, "translate_compare.json")
    json.dump({"r_ttH": "#mu_{t#bar{t}H}", "r_tHq": "#mu_{tHq}"}, open(tr, "w"))
    run([sys.executable, os.path.join(PLOTS, "plot1DScan_fiducial.py"), scanfile("ttHtHW_tHq", kind, "r_ttH"), "--POI", "r_ttH",
         "--translate", tr, "--main-label", "(1) r_{ttH} = ttH+tHW", "--main-color", "1",
         "--others", "%s:(2) r_{ttH} = ttH, r_{tH} = tHq+tHW:2" % scanfile("ttH_tH", kind, "r_ttH"),
         "%s:(3) r_{ttH} = ttH, tHW = 1:4" % scanfile("ttH_tHq", kind, "r_ttH"),
         "--logo-sub", SUB, "--logo-pos", "0", "--y-cut", "12", "--y-max", "10", "--lumi", LUMI_ROOT, "-o", "compare_models_%s_r_ttH" % kind], s1)
    run([sys.executable, os.path.join(PLOTS, "plot1DScan_fiducial.py"), scanfile("ttHtHW_tHq", kind, "r_tHq"), "--POI", "r_tHq",
         "--translate", tr, "--main-label", "(1) r_{ttH} = ttH+tHW", "--main-color", "1",
         "--others", "%s:(3) tHW = 1:4" % scanfile("ttH_tHq", kind, "r_tHq"),
         "--logo-sub", SUB, "--logo-pos", "0", "--y-cut", "12", "--y-max", "10", "--lumi", LUMI_ROOT, "-o", "compare_models_%s_r_tHq" % kind], s1)

# ---------------- 2D scans (make2DPlot_tri) ----------------
s2 = os.path.join(OUT, "scan2D")
for model, (_, pois) in MODELS.items():
    tH = list(pois)[1]
    for kind in KINDS:
        f = one(os.path.join(wsdir(model, kind), "scans", "scan2D", "scan2D.root"))
        run([sys.executable, os.path.join(PLOTS, "make2DPlot_tri.py"), "--inputTreeFile", f, "--xparam", "%s:-8,11" % tH,
             "--yparam", "r_ttH:0,2", "--doShift", "--doBestFit", "--doSM", "--ext", "_%s-%s" % (model, kind),
             "--lumi", r"%g fb$^{-1}$ (13.6 TeV)" % LUMI, "--cms-sub", SUB, "--xlabel", pois[tH][1], "--ylabel", pois["r_ttH"][1],
             "--outdir", s2], s2)

# ---------------- significance and limits (mplhep CMS style) ----------------
plt.style.use(hep.style.CMS)
rows = list(MODELS)
fig, axs = plt.subplots(1, 2, figsize=(15, 6.5), sharey=True)
for ax, which in zip(axs, ("ttH", "tH")):
    for j, kind in enumerate(KINDS):
        ys, zs = [], []
        for i, model in enumerate(rows):
            poi = "r_ttH" if which == "ttH" else list(MODELS[model][1])[1]
            ys.append(len(rows) - 1 - i + (0.12 if j == 0 else -0.12)); zs.append(res["%s-%s" % (model, kind)][poi]["Z"])
        ax.plot(zs, ys, MRK[kind], color=COL[kind], ms=11, mec="white", mew=1.2, label=kind.capitalize(), ls="none")
        for z, y in zip(zs, ys):
            ax.annotate("%.2f" % z, (z, y), xytext=(9, 0), textcoords="offset points", va="center", fontsize=14)
    ax.set_xlabel(r"expected significance $Z$ [$\sigma$] (" + (r"$\mu_{t\bar{t}H}$" if which == "ttH" else r"tH POI") + ")")
    ax.set_xlim(0, 6.2 if which == "ttH" else 0.6); ax.grid(axis="x", color="#e4e3de", lw=0.8)
    hep.cms.label(SUB, data=True, lumi=LUMI, com=13.6, ax=ax, fontsize=18)
axs[0].set_yticks(range(len(rows))); axs[0].set_yticklabels([MODEL_TXT[m] for m in reversed(rows)], fontsize=15)
axs[0].set_ylim(-0.6, len(rows) - 0.4); axs[1].legend(loc="lower right", fontsize=15)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, "summary", "expected_significance.%s" % ext), dpi=150)
plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 7.5))
labels = []
for i, (model, kind) in enumerate([(m, k) for m in rows for k in KINDS]):
    y = len(rows) * 2 - 1 - i; tH = list(MODELS[model][1])[1]
    q = res["%s-%s" % (model, kind)]["limit_" + tH]
    ax.barh(y, q[4] - q[0], left=q[0], height=0.6, color="#f5bb00", edgecolor="none")
    ax.barh(y, q[3] - q[1], left=q[1], height=0.6, color="#00a63e", edgecolor="none")
    ax.plot([q[2], q[2]], [y - 0.3, y + 0.3], color="black", ls="--", lw=2)
    ax.text(q[4] + 0.2, y, "%.2f" % q[2], va="center", fontsize=14)
    labels.append((y, "%s, %s" % (MODEL_TXT[model], kind)))
ax.set_yticks([y for y, _ in labels]); ax.set_yticklabels([l for _, l in labels], fontsize=13)
ax.axvline(1, color="#6b6a64", ls=":", lw=1.2)
ax.set_xlabel(r"95% CL expected upper limit on the tH signal strength"); ax.set_xlim(0, 15)
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ax.legend([Line2D([0], [0], color="black", ls="--", lw=2), Patch(color="#00a63e"), Patch(color="#f5bb00")],
          ["Median expected", r"68% expected", r"95% expected"], loc="upper center", ncol=3, fontsize=14, frameon=False)
ax.set_ylim(-0.6, len(rows) * 2 + 0.4)
hep.cms.label(SUB, data=True, lumi=LUMI, com=13.6, ax=ax, fontsize=18)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, "summary", "expected_limits_tH.%s" % ext), dpi=150)
plt.close(fig)
print("plots in", OUT)
