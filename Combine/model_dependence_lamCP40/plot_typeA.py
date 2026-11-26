#!/usr/bin/env python3
"""Step 4: collect the Type-A fits and plot them like F. Mausolf / P. Wissmann (slide 7, 19 Nov 2026).

    python3 plot_typeA.py [--fiducial-yaml fiducial_fractions.yaml]     (after run_typeA.sh)
    -> results_typeA.json, figs/typeA_<truth>.{pdf,png}

For each truth Asimov (Ktm1Ktt0, CPodd, SM) and luminosity (172.4, 400, 3000 fb-1): best fit and 68% / 95% CL
contours (Hesse ellipses, 2D: -2 Delta lnL = 2.30 / 5.99) of every signal model.
Axes: r_tHq vs r_ttH (grouping 1, fiducial; r = 1 means "the model's own expectation").
With --fiducial-yaml (F. Mausolf's fiducial_fractions_*.yaml: processes.<proc>.bins[0].in_frac) the axes become
sigma_fid(tHq) and sigma_fid(ttH+tHW) [fb]: sigma_fid,fit = r x sigma_fid(model),
sigma_fid(model) = sum_proc sigma(kappa_t, kappa~_t) x in_frac(proc, model)  (as in build_scaled_inputs_tth_th.py).
"""
import argparse, glob, json, os, sys
import numpy as np
import ROOT
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep
ROOT.gROOT.SetBatch(True); ROOT.gErrorIgnoreLevel = ROOT.kError
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "Signal", "tools"))
import XSBRMap  # noqa: E402
XS = XSBRMap.globalXSBRMap["tth_th_analysis"]
MODELS = ["SM", "CPodd", "Kt0Kttm1", "Kt0p7Ktt0p7", "Kt0p7Kttm0p7", "Ktm1Ktt0"]   # (0,0) has no ttH: r_ttH unconstrained, left out (as in the reference plot)
LABEL = {"SM": r"(1,0) SM", "CPodd": r"(0,1)", "Kt0Kttm1": r"(0,$-$1)", "Kt0p7Ktt0p7": r"(1/$\sqrt{2}$,1/$\sqrt{2}$)",
         "Kt0p7Kttm0p7": r"(1/$\sqrt{2}$,$-$1/$\sqrt{2}$)", "Ktm1Ktt0": r"($-$1,0)", "Kt0Ktt0": r"(0,0)"}
COL = {"SM": "#5790fc", "CPodd": "#f89c20", "Kt0Kttm1": "#e42536", "Kt0p7Ktt0p7": "#964a8b", "Kt0p7Kttm0p7": "#9c9ca1",
       "Ktm1Ktt0": "#7a21dd", "Kt0Ktt0": "#3f9b0b"}
TRUTHS = ["Ktm1Ktt0", "CPodd", "SM"]
LUMIS = ["172.4", "400", "3000"]
p = argparse.ArgumentParser(); p.add_argument("--fiducial-yaml", default=""); a = p.parse_args()

# ---- sigma_fid(model) if fiducial fractions are available
SFID = None
if a.fiducial_yaml:
    import yaml
    fr = {k: v["bins"][0]["in_frac"] for k, v in yaml.safe_load(open(a.fiducial_yaml))["processes"].items()}
    SFID = {}
    for m in MODELS:
        k = lambda proc: proc if m == "SM" else proc + m
        xs = lambda proc: XS[{"tth": "TTH"}.get(proc, proc) if (m == "SM" or (m == "Ktm1Ktt0" and proc == "tth")) else proc + m]["factor"]
        fk = lambda proc: proc if (m == "SM" or (m == "Ktm1Ktt0" and proc == "tth")) else proc + m
        SFID[m] = {"ttH+tHW": 1e3 * (xs("tth") * fr[fk("tth")] + xs("tHW") * fr[fk("tHW")]),
                   "tHq": 1e3 * (xs("tHqHad") * fr[fk("tHqHad")] + xs("tHqLep") * fr[fk("tHqLep")])}

# ---- collect
R = {}
for t in TRUTHS:
    for L in LUMIS:
        for m in MODELS:
            f = glob.glob(os.path.join(HERE, "fits", "%s_L%s" % (t, L), m, "singles", "multidimfit*.root"))
            if not f:
                continue
            tf = ROOT.TFile.Open(f[0]); fr_ = tf.Get("fit_mdf")
            if not fr_:
                continue
            pars = fr_.floatParsFinal()
            x, y = pars.find("r_tHq"), pars.find("r_ttH")
            R["%s|%s|%s" % (t, L, m)] = {"r_tHq": x.getVal(), "r_ttH": y.getVal(), "e_tHq": x.getError(), "e_ttH": y.getError(),
                                         "rho": fr_.correlation("r_tHq", "r_ttH"), "status": fr_.status(), "covQual": fr_.covQual()}
            tf.Close()
json.dump({"fits": R, "sigma_fid_model_fb": SFID}, open(os.path.join(HERE, "results_typeA.json"), "w"), indent=1)
print("collected %d fits" % len(R))


def ellipse(cx, cy, sx, sy, rho, q):
    th = np.linspace(0, 2 * np.pi, 200)
    cov = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
    w, v = np.linalg.eigh(cov)
    pts = (v @ np.diag(np.sqrt(np.maximum(w, 0) * q)) @ np.vstack([np.cos(th), np.sin(th)]))
    return cx + pts[0], cy + pts[1]


plt.style.use(hep.style.CMS)
os.makedirs(os.path.join(HERE, "figs"), exist_ok=True)
for t in TRUTHS:
    fig, axs = plt.subplots(1, 3, figsize=(21, 7))
    for ax, L in zip(axs, LUMIS):
        for m in MODELS:
            d = R.get("%s|%s|%s" % (t, L, m))
            if not d:
                continue
            sx_, sy_ = (SFID[m]["tHq"], SFID[m]["ttH+tHW"]) if SFID else (1.0, 1.0)
            cx, cy = d["r_tHq"] * sx_, d["r_ttH"] * sy_
            ex, ey = d["e_tHq"] * sx_, d["e_ttH"] * sy_
            for q, ls in ((2.30, "-"), (5.99, "--")):
                X, Y = ellipse(cx, cy, ex, ey, d["rho"], q)
                ax.plot(X, Y, ls, color=COL[m], lw=2.5 if m == "SM" else 1.5)
            ax.plot(cx, cy, "x", color=COL[m], ms=14, mew=3, label=LABEL[m] if L == LUMIS[0] else None)
        ax.set_xlabel(r"$\sigma_\mathrm{fid}$(tHq) [fb]" if SFID else r"$r_{tHq}$", fontsize=20)
        ax.set_ylabel(r"$\sigma_\mathrm{fid}$(ttH+tHW) [fb]" if SFID else r"$r_{ttH}$ (ttH+tHW)", fontsize=20)
        ax.text(0.97, 0.95, ("%s fb$^{-1}$" % L) + ("" if L == "172.4" else " (stat.-only projection)"), transform=ax.transAxes,
                ha="right", va="top", fontsize=15)
        hep.cms.label("Private work", data=False, com=13.6, ax=ax, fontsize=16, loc=0)
    fig.legend(loc="upper center", ncol=7, fontsize=15, title=r"signal model $(\kappa_t,\tilde\kappa_t)$ fitted to the %s Asimov" %
               {"Ktm1Ktt0": r"$\kappa_t=-1$", "CPodd": "CP-odd", "SM": "SM"}[t], title_fontsize=16, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, "figs", "typeA_%s%s.%s" % (t, "_sigmafid" if SFID else "", ext)), dpi=130)
    plt.close(fig)
    print("wrote figs/typeA_%s" % t)
