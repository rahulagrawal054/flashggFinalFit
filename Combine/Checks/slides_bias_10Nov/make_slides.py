#!/usr/bin/env python3
"""Slides for the 10Nov bias study (Steps 1-3).

    python3 make_slides.py        (after cmsenv; needs the summaries below) -> slides_bias_10Nov.tex/.pdf
Reads   ../Bias_nominal/BiasStudy_10Nov_summary.csv            (Step 1, Bias_nominal/summarize_10Nov.py)
        ../Bias_in_significance/10Nov_summary.csv              (Step 2, Bias_in_significance/summarize_10Nov.py)
        ../Bias_in_significance/10Nov_full_summary.csv         (Step 3, summarize_full_10Nov.py; pages skipped if missing)
        ../Bias_nominal/rmin_positivity_10Nov.json
Makes   figs/step1_bias_<had|lep>.png and the .tex; compiles with pdflatex (twice).
"""
import csv, glob, json, os, subprocess
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
NOM = os.path.join(HERE, "..", "Bias_nominal"); SIG = os.path.join(HERE, "..", "Bias_in_significance")
rel = lambda p: os.path.relpath(p, HERE)
s1 = list(csv.DictReader(open(os.path.join(NOM, "BiasStudy_10Nov_summary.csv"))))
s2 = list(csv.DictReader(open(os.path.join(SIG, "10Nov_summary.csv"))))
f3 = os.path.join(SIG, "10Nov_full_summary.csv"); s3 = list(csv.DictReader(open(f3))) if os.path.exists(f3) else []
rmin = json.load(open(os.path.join(NOM, "rmin_positivity_10Nov.json")))["categories"]
ASYM = {"1": 0.1587, "2": 0.0228, "3": 0.00135}

# ---- Step 1 figure: bias vs injected r_ttH, one panel per category -------------------------------------
FUNCS = ["bern1", "bern2", "exp1", "pow1", "lau1", "lau2"]           # fixed order -> fixed colour + marker
COL = dict(zip(FUNCS, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]))
MRK = dict(zip(FUNCS, ["o", "s", "^", "D", "v", "P"]))
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
for fam in ("had", "lep"):
    cats = ["ttH_%s_%d" % (fam, i) for i in range(1, 5)]
    fig, axs = plt.subplots(1, 4, figsize=(14, 4.2), sharey=True)
    for ax, cat in zip(axs, cats):
        rows = [r for r in s1 if r["category"] == cat]
        ax.axhspan(-0.14, 0.14, color="#f1f0ec", zorder=0)
        for y, ls in ((0.14, "-"), (-0.14, "-"), (0.2, ":"), (-0.2, ":")):
            ax.axhline(y, color=MUTED, lw=0.8, ls=ls, zorder=1)
        ax.axhline(0, color=GRID, lw=0.8, zorder=1)
        present = [f for f in FUNCS if any(r["truth"] == f for r in rows)]
        for j, f in enumerate(present):
            rr = sorted((r for r in rows if r["truth"] == f), key=lambda r: float(r["r_ttH"]))
            x = [float(r["r_ttH"]) + (j - (len(present) - 1) / 2) * 0.09 for r in rr]
            ax.errorbar(x, [float(r["bias"]) for r in rr], yerr=[float(r["bias_err"]) for r in rr], fmt=MRK[f], ms=6,
                        color=COL[f], mec="white", mew=0.8, elinewidth=1.2, capsize=0, label=f, zorder=3)
        ax.set_title(cat.replace("_", "\\_") if False else cat, color=INK, fontsize=12)
        ax.set_xticks(sorted({float(r["r_ttH"]) for r in rows})); ax.set_xlabel(r"injected $r_{ttH}$")
        ax.set_ylim(-0.32, 0.22)
    axs[0].set_ylabel("pull mean (Gaussian fit)")
    h = {}
    for ax in axs:
        for hh, ll in zip(*ax.get_legend_handles_labels()): h.setdefault(ll, hh)
    fig.legend([h[f] for f in FUNCS if f in h], [f for f in FUNCS if f in h], ncol=6, loc="upper center",
               bbox_to_anchor=(0.5, 0.995), frameon=False, title="truth function", title_fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    fig.savefig(os.path.join(HERE, "figs", "step1_bias_%s.png" % fam), dpi=160); plt.close(fig)

# ---- LaTeX ---------------------------------------------------------------------------------------------
tt = lambda s: "\\texttt{%s}" % s.replace("_", "\\_")
F = []
F.append(r"""\documentclass[aspectratio=169,9pt]{beamer}
\usetheme{default}\setbeamertemplate{navigation symbols}{}\setbeamertemplate{footline}[frame number]
\usepackage{booktabs}\usepackage{graphicx}
\title{ttH/tH $\to\gamma\gamma$: background-function bias study}
\subtitle{partial Run 3 (172.4 fb$^{-1}$), stat-only, DCB, 0.1\% pruned card, model \texttt{ttHtHW\_tHq-fiducial}}
\date{15 November 2026}
\begin{document}
\frame{\titlepage}
""")
F.append(r"""\begin{frame}{Method and plan}
\begin{itemize}
\item Background in each category: discrete profiling over an envelope of functions (\texttt{pdfindex}). Question: does the envelope bias $r$ or the significance?
\item Inputs (\texttt{Checks/inputs\_DCB\_10Nov/}): one workspace per category from the 0.1\% pruned card (\texttt{combineCards.py --ic}, own \texttt{pdfindex} only), $m_H=125.09$, stat-only.
\item \textbf{Step 1, nominal bias} (\texttt{Bias\_nominal}): 8 ttH categories. Toys from each envelope function at injected $r_{ttH}$, fit with the envelope; pull of $r_{ttH}$; criterion $|\mathrm{mean\ pull}|<0.14$. $r_{tHq}$ fixed at 1.
\item \textbf{Step 2, bias in significance} (HIG-22-012 method, \texttt{Bias\_in\_significance}): 6 tH categories. Background-only toys ($r_{tHq}=0$) from the best-fit function; Type-1 error rate with \texttt{pdfindex} fixed vs floating.
\item \textbf{Step 3}: same significance test on the full 16-category workspace, for $r_{ttH}$ and $r_{tHq}$ (other POI profiled); also covers bkg\_had, bkg\_lep.
\item All toys: 1000 per point, seed 12345.
\end{itemize}
\end{frame}
""")
# rMin table
rm = "\n".join("%s & %.2f & %.2f & %s \\\\" % (tt(c), v["floor"], v["rMin"], tt(v["limiting_function"])) for c, v in rmin.items())
F.append(r"""\begin{frame}{Step 1: lower edge of the $r_{ttH}$ range}
\begin{columns}\begin{column}{0.48\textwidth}\centering\small
\begin{tabular}{lccl}\toprule category & floor & $r_{\min}$ & limiting function \\\midrule
""" + rm + r"""
\bottomrule\end{tabular}\end{column}
\begin{column}{0.5\textwidth}\footnotesize
\begin{itemize}
\item Floor: lowest $r_{ttH}$ for which $r\,S_{ttH}+S_\mathrm{other}+B_k\geq 0$ everywhere in 100--180 GeV, for every envelope function $k$ (\texttt{rmin\_positivity\_10Nov.py}).
\item Fit range $r_{ttH}\in[0.8\times\mathrm{floor},\,15]$: avoids a negative PDF while leaving room for downward fluctuations.
\item Injected $r_{ttH}=1,2,3$; also $r_{ttH}=0$ for ttH\_had\_3/4 (floor $\geq 2.9\sigma$ below 0).
\end{itemize}\end{column}\end{columns}
\end{frame}
""")
# Step 1 summary table
CATS1 = ["ttH_had_%d" % i for i in range(1, 5)] + ["ttH_lep_%d" % i for i in range(1, 5)]
lines = []
for c in CATS1:
    rc = [r for r in s1 if r["category"] == c]
    bad = sorted((r for r in rc if r["status"] != "pass"), key=lambda r: float(r["bias"]))
    worst = ", ".join("%s $r$=%g: %+.2f" % (r["truth"], float(r["r_ttH"]), float(r["bias"])) for r in bad[:3]) + (" \\dots" if len(bad) > 3 else "")
    lines.append("%s & %d/%d & %d & %d & %.1f & %d & %s \\\\" % (tt(c), sum(r["status"] == "pass" for r in rc), len(rc),
                 sum(r["status"] == "warn" for r in rc), sum(r["status"] == "fail" for r in rc),
                 max(float(r["wall_pct"]) for r in rc), min(int(r["fits_ok"]) for r in rc), worst or "--"))
npass = sum(r["status"] == "pass" for r in s1); nw = sum(r["status"] == "warn" for r in s1); nf = sum(r["status"] == "fail" for r in s1)
F.append(r"""\begin{frame}{Step 1: nominal bias of $r_{ttH}$ -- summary}
\centering\scriptsize
\begin{tabular}{lccccc l}\toprule
category & pass & 0.14--0.20 & $>0.20$ & max wall [\%] & min fits & largest biases \\\midrule
""" + "\n".join(lines) + r"""
\midrule \textbf{total} & \textbf{%d/%d} & %d & %d & & & \\
\bottomrule\end{tabular}
\vspace{2mm}\begin{itemize}\footnotesize
\item Pull mean from a Gaussian fit, uncertainty $\approx\pm0.03$. Wall = best fits at $r_{\min}$ (all $<5\%%$). Pull widths 0.88--1.06.
\item No fit failures except ttH\_had\_4 (1--5 per 1000 in 8 of 20 jobs); no negative-PDF messages in any log.
\item All biases above 0.14 are negative and come from power-law or Laurent truth (one bern1 case); Bernstein/exponential truth passes.
\end{itemize}
\end{frame}
""" % (npass, len(s1), nw, nf))
for fam in ("had", "lep"):
    F.append(r"""\begin{frame}{Step 1: pull mean per truth function -- ttH\_%s}
\centering\includegraphics[width=\textwidth]{figs/step1_bias_%s.png}
\vspace{1mm}\footnotesize\begin{itemize}
\item Shaded: $|\mathrm{bias}|<0.14$; dotted: $\pm0.20$. Error bars: Gaussian-fit uncertainty on the pull mean.
\end{itemize}\end{frame}
""" % (fam, fam))
pulls = [("ttH_lep_2", "lau2", 2.0), ("ttH_had_4", "pow1", 1.0), ("ttH_had_3", "lau1", 3.0)]
imgs = []
for c, f, r in pulls:
    g = glob.glob(os.path.join(NOM, "BiasStudy_10Nov_%s" % c, "full_*", "BiasPlots", "biasStudy_%s_ttH%.1f_tHq1.0_seed12345_r_ttH_pulls.png" % (f, r)))
    if g: imgs.append(r"\includegraphics[width=0.32\textwidth]{%s}" % rel(g[0]))
F.append(r"""\begin{frame}{Step 1: largest biases -- pull distributions}
\centering """ + "\\hfill".join(imgs) + r"""
\vspace{2mm}\footnotesize\begin{itemize}
\item Left to right: ttH\_lep\_2 lau2 $r=2$ ($-0.21$), ttH\_had\_4 pow1 $r=1$ ($-0.22$), ttH\_had\_3 lau1 $r=3$ ($-0.23$).
\item Distributions are Gaussian with width $\approx1$; the shift is a small offset, not a tail from failed fits.
\item ttH\_had\_4 (largest background, smallest $S/B$) is the weakest category: pow1 and lau1 at $-0.19$ to $-0.22$ for every injected $r$.
\end{itemize}\end{frame}
""")
# Step 2
def s2row(other, cat):
    d = {r["mode"]: r for r in s2 if r["r_ttH"] == other and r["category"] == cat}
    return d.get("fixed"), d.get("envelope")
CATS2 = ["tH_had_%d" % i for i in range(1, 5)] + ["tH_lep_%d" % i for i in range(1, 3)]
pl = []
for c in CATS2:
    a, b = s2row("profiled", c)
    pl.append("%s & %s & %s & %s \\\\" % (tt(c), a["P(Z>1)"], b["P(Z>1)"], a["median_Z"]))
F.append(r"""\begin{frame}{Step 2: why $r_{ttH}$ cannot be profiled in a single tH category}
\begin{columns}\begin{column}{0.44\textwidth}\centering\scriptsize
\begin{tabular}{lccc}\toprule & \multicolumn{2}{c}{$P(Z>1)$} & median \\ category & fixed & envelope & $Z$ \\\midrule
""" + "\n".join(pl) + r"""
\midrule asymptotic & 0.159 & 0.159 & \\ \bottomrule\end{tabular}\end{column}
\begin{column}{0.53\textwidth}\footnotesize\begin{itemize}
\item Planned test: $r_{tHq}$ with $r_{ttH}$ floating (as in the earlier \texttt{archive/} runs).
\item In one category tHq and ttH give the same peak at 125 GeV, so a floating $r_{ttH}$ absorbs any excess: almost no background-only toy reaches $Z>1$.
\item Fixed and envelope agree, but there is nothing at $Z>1$--3 to compare: the test has no power.
\item Per category we therefore fix $r_{ttH}=1$ (SM), as $r_{tHq}=1$ was fixed in Step 1. The profiled case is tested on the full workspace (Step 3), where the ttH categories constrain $r_{ttH}$.
\end{itemize}\end{column}\end{columns}
\end{frame}
""")
fl = []
for c in CATS2:
    a, b = s2row("fixed", c)
    cell = lambda r, t: "%.3f" % float(r["P(Z>%s)" % t])
    d1 = float(b["P(Z>1)"]) - float(a["P(Z>1)"])
    verdict = "envelope higher" if d1 > 0.03 else ("envelope lower (conservative)" if d1 < -0.03 else "agree")
    fl.append("%s & %d & %s & %s & %s & %s & %s & %s & %s \\\\" % (tt(c), json.load(open(glob.glob(os.path.join(SIG, "10Nov_%s_r_tHq_r_ttH_fixed1_*toys" % c))[0] + "/pdfindex.json")).popitem()[1],
              cell(a, 1), cell(b, 1), cell(a, 2), cell(b, 2), cell(a, 3), cell(b, 3), verdict))
F.append(r"""\begin{frame}{Step 2: bias in significance of $r_{tHq}$, tH categories ($r_{ttH}=1$ fixed)}
\centering\scriptsize
\begin{tabular}{lc cc cc cc l}\toprule
 & best & \multicolumn{2}{c}{$P(Z>1)$} & \multicolumn{2}{c}{$P(Z>2)$} & \multicolumn{2}{c}{$P(Z>3)$} & \\
category & index & fixed & envelope & fixed & envelope & fixed & envelope & \\\midrule
asymptotic & & 0.159 & 0.159 & 0.023 & 0.023 & 0.001 & 0.001 & \\\midrule
""" + "\n".join(fl) + r"""
\bottomrule\end{tabular}
\vspace{2mm}\begin{itemize}\footnotesize
\item 1000 background-only toys ($r_{tHq}=0$) per category from the best-fit function (background-only fit to \texttt{data\_obs}). Uncertainty $\pm0.011$ at $Z>1$, $\pm0.004$ at $Z>2$.
\item Fixed index matches the asymptotic rate everywhere: asymptotic significances are fine (no HybridNew needed).
\item \textbf{tH\_had\_1}: envelope inflates the false-positive rate by $\approx35\%$ (54 toys cross $Z>1$ only with the envelope, none the other way).
\item tH\_had\_2, tH\_lep\_2: envelope lower, i.e.\ conservative. Others agree.
\end{itemize}\end{frame}
""")
def s2plot(c, other="fixed"):
    g = glob.glob(os.path.join(SIG, "10Nov_%s_r_tHq_r_ttH_%s1_*toys" % (c, other), "plots", "*.png"))
    return rel(g[0]) if g else None
F.append(r"""\begin{frame}{Step 2: Type-1 error rate vs $Z$ -- tH\_had\_1 (envelope high) and tH\_had\_3 (agree)}
\centering\includegraphics[height=0.78\textheight]{%s}\hfill\includegraphics[height=0.78\textheight]{%s}
\end{frame}
""" % (s2plot("tH_had_1"), s2plot("tH_had_3")))
F.append(r"""\begin{frame}{Step 2: all tH categories ($r_{ttH}=1$ fixed)}
\centering
""" + "\n".join(r"\includegraphics[height=0.42\textheight]{%s}%s" % (s2plot(c), "\\\\" if i == 2 else "") for i, c in enumerate(CATS2)) + r"""
\end{frame}
""")
# Step 3
if s3:
    t3 = []
    for poi in ("r_ttH", "r_tHq"):
        d = {r["mode"]: r for r in s3 if r["poi"] == poi}
        if len(d) < 2: continue
        a, b = d["fixed"], d["envelope"]
        c = lambda r, t: "%.3f" % float(r["P(Z>%s)" % t])
        t3.append("$%s$ & %s & %s/%s & %s & %s & %s & %s & %s & %s \\\\" % (poi.replace("r_", "r_{") + "}", "$r_{tHq}$" if poi == "r_ttH" else "$r_{ttH}$",
                  min(a["toys"], b["toys"]), a["expected"], c(a, 1), c(b, 1), c(a, 2), c(b, 2), c(a, 3), c(b, 3)))
    same = all(r["same_pdfindex_all_chunks"] == "True" for r in s3)
    F.append(r"""\begin{frame}{Step 3: bias in significance on the full workspace (16 categories)}
\centering\scriptsize
\begin{tabular}{llc cc cc cc}\toprule
 & profiled & & \multicolumn{2}{c}{$P(Z>1)$} & \multicolumn{2}{c}{$P(Z>2)$} & \multicolumn{2}{c}{$P(Z>3)$} \\
test POI & (gen.\ at 1) & toys & fixed & envelope & fixed & envelope & fixed & envelope \\\midrule
asymptotic & & & 0.159 & 0.159 & 0.023 & 0.023 & 0.001 & 0.001 \\\midrule
""" + "\n".join(t3) + r"""
\bottomrule\end{tabular}
\vspace{2mm}\begin{itemize}\footnotesize
\item Workspace \texttt{ws\_prune0p001\_ttHtHW\_tHq-fiducial}; background-only toys for the tested POI, other POI generated at 1 and profiled.
\item 10 chunks of 100 toys (seeds 12345--12354), each with its own background-only setup fit; """ + ("all chunks found the same best-fit indices." if same else "\\textbf{chunks found different best-fit indices -- check}.") + r"""
\item STEP3_COMMENT
\end{itemize}\end{frame}
""")
    ims = []
    for poi, other in (("r_ttH", "r_tHq"), ("r_tHq", "r_ttH")):
        g = glob.glob(os.path.join(SIG, "10Nov_full_%s_merged_*toys" % poi, "plots", "*.png"))
        if g: ims.append(r"\includegraphics[height=0.78\textheight]{%s}" % rel(g[0]))
    F.append(r"""\begin{frame}{Step 3: Type-1 error rate vs $Z$ -- full workspace, $r_{ttH}$ (left) and $r_{tHq}$ (right)}
\centering """ + "\\hfill".join(ims) + r"""
\end{frame}
""")
F.append(r"""\begin{frame}{Problems found}
\scriptsize
\begin{tabular}{p{0.03\textwidth}p{0.30\textwidth}p{0.58\textwidth}}\toprule
 & issue & details \\\midrule
1 & Step 1: $r_{ttH}$ bias above 0.14 & 26/131 points (21 in 0.14--0.20, 5 above 0.20, max $-0.23$). All negative (fit underestimates $r_{ttH}$). By truth function: lau1 12/26, lau2 6/10, pow1 7/26, bern1 1/26, bern2 0/17, exp1 0/26. \\
2 & Step 1: ttH\_had\_4 weakest & 7/20 points fail: pow1 and lau1 at $-0.15$ to $-0.22$ for every injected $r$ (also $r=0$). Largest background, smallest $S/B$. \\
3 & Step 1: failed toy fits & Only ttH\_had\_4: 1--5 per 1000 in 8/20 jobs (bern2 all $r$, exp1 $r=0$, pow1 $r=0,1,3$). Small, but not understood. \\
4 & Step 1: boundary & Best fits at $r_{\min}$ up to 4.2\% (ttH\_lep\_4 pow1 $r=1$); below 5\%, but the pull mean is less reliable there. \\
5 & Step 2: profiled $r_{ttH}$ has no power per category & tHq and ttH share the 125 GeV peak, so a floating $r_{ttH}$ absorbs any excess: $P(Z>1)\leq0.5\%$ vs 15.9\%. The earlier \texttt{archive/} per-category runs used the same setup. \\
6 & Step 2: tH\_had\_1 envelope inflation & With $r_{ttH}=1$ fixed: $P(Z>1)$ 0.190 envelope vs 0.136 fixed (+35\%), $P(Z>2)$ 0.029 vs 0.017. 54 toys cross $Z>1$ only with the envelope, none the other way. Generated with bern2 (best fit to data); 86 events. \\
7 & Step 2: envelope conservative & tH\_had\_2 (truth lau1) and tH\_lep\_2 (truth pow1): envelope rate 20--45\% below fixed, i.e.\ some sensitivity loss. \\
8 & Step 3: $r_{ttH}$ rate below asymptotic & Fixed index 20--40\% below the asymptotic curve (envelope 10--20\% above fixed, still $\leq$ asymptotic): asymptotic $Z_{ttH}$ is conservative, not optimal. \\
9 & Scope of the study & Stat-only (no systematics yet); one seed; 1000 toys (precision $\pm0.03$ on pull mean, $\pm0.011$ / $\pm0.004$ on $P(Z>1)$ / $P(Z>2)$). Setup fits use \texttt{data\_obs} (background-only, POIs frozen). tH and bkg categories only in Steps 2--3. \\
\bottomrule\end{tabular}
\end{frame}
""")
F.append(r"""\begin{frame}{Diagnostics to understand the problems}
\footnotesize
\begin{itemize}
\item \textbf{Which function does the envelope pick?} Rerun the failing Step 1 points and the tH\_had\_1 envelope fits with \texttt{--saveSpecifiedIndex pdfindex\_<cat>\_13TeV}; histogram the chosen index per toy. Bias from lau/pow truth while bern/exp is always picked means the penalty favours the wrong family. (Issues 1, 2, 6)
\item \textbf{Closure with the truth function fixed}: fit the same toys with \texttt{pdfindex} frozen to the generating function. Bias should vanish; if not, the problem is not the envelope (e.g.\ range, positivity). (Issues 1, 2)
\item \textbf{Borderline points}: rerun the 0.14--0.20 points with a second seed / 3000 toys; most are within 1--2$\sigma$ of 0.14. (Issue 1)
\item \textbf{Goodness of fit of each envelope function to data} (fTest output, \texttt{Background/outdir\_tth\_th\_10Nov\_v2}): check the $\chi^2$ p-value of lau1/lau2/pow1 in ttH\_had\_2--4, ttH\_lep\_2 and of all functions in tH\_had\_1. (Issues 1, 2, 6)
\item \textbf{Failed fits in ttH\_had\_4}: read the failing toys' log lines (toy ID in \texttt{BiasResults\_*.json} toyDiagnostics); retry with \texttt{--cminDefaultMinimizerStrategy 1}. (Issue 3)
\item \textbf{tH\_had\_1}: compare the $Z$ of each toy with fixed vs envelope; plot the toys with largest gain together with the chosen function. Repeat with each envelope function as generator. (Issue 6)
\item \textbf{Step 3 $r_{ttH}$}: rerun with $r_{tHq}$ fixed at 1 and with its lower bound at $-5$, and plot the best-fit $r_{tHq}$ per toy, to confirm that the profiled $r_{tHq}$ absorbs the fluctuations. (Issue 8)
\item \textbf{Repeat all three steps with systematics} once the systematics datacard exists. (Issue 9)
\end{itemize}
\end{frame}
""")
F.append(r"""\begin{frame}{Possible solutions}
\footnotesize
\begin{tabular}{p{0.26\textwidth}p{0.36\textwidth}p{0.30\textwidth}}\toprule
option & what & when \\\midrule
\textbf{A. Accept as is} & Step 3 (the configuration used for results) shows no inflation beyond asymptotic for either POI; Step 1 biases $\leq0.23\sigma$. Document in the AN. & Default, if the diagnostics show nothing pathological. \\
\textbf{B. Bias uncertainty} & Add a per-category nuisance on the signal yield (spurious-signal-like), size = largest $|\mathrm{bias}|\times\sigma_{r}$ in that category (ttH\_had\_2/3/4, ttH\_lep\_1--4, tH\_had\_1). & If a conservative treatment is required; costs little sensitivity. \\
\textbf{C. Prune the envelope} & Remove lau1/lau2/pow1 from categories where they cause $|\mathrm{bias}|>0.2$ and fit data poorly; for tH\_had\_1 check which function drives the excess. Rerun Steps 1--3. & If GoF of those functions is poor or the envelope always picks the wrong family. \\
\textbf{D. Change envelope settings} & Different penalty per extra parameter, higher GoF threshold in the fTest, or a narrower fit range. & If the index diagnostics show a penalty problem. \\
\textbf{E. Category changes} & Merge tH\_had\_1 with a neighbouring tH category (86 events); revisit ttH\_had\_4 boundaries. & Last resort; changes the analysis. \\
\textbf{F. Method for Step 2} & Keep $r_{ttH}=1$ fixed per category; quote the profiled test only on the full workspace. & Already applied here. \\
\bottomrule\end{tabular}
\vspace{2mm}

Recommended order: diagnostics (index histograms, fixed-truth closure, GoF) $\rightarrow$ A or B; C/D only if a function is shown to be bad.
\end{frame}
""")
F.append(r"""\begin{frame}{Summary}
\begin{itemize}
\item \textbf{Step 1} (nominal $r_{ttH}$ bias, 8 ttH categories, 131 points): %d pass $|\mathrm{bias}|<0.14$, %d in 0.14--0.20, %d above 0.20 (max 0.23). All negative, from power-law/Laurent truth; ttH\_had\_4 weakest. No fit or positivity problems.
\item \textbf{Step 2} (significance of $r_{tHq}$, 6 tH categories, $r_{ttH}=1$): asymptotic rates hold with fixed index. Envelope agrees or is conservative except \textbf{tH\_had\_1} ($\approx35\%%$ more false positives at $Z>1$--2). Profiling $r_{ttH}$ per category has no power (shared peak).
\item SUMMARY_STEP3
\item Next: decide on a bias treatment for ttH\_had\_4 / power-law--Laurent truths and tH\_had\_1 (e.g.\ extra uncertainty, or drop the offending functions from those envelopes and rerun).
\end{itemize}
\end{frame}
\end{document}
""" % (npass, nw, nf))
tex = "\n".join(F)
STEP3_COMMENT = ("$r_{tHq}$: fixed, envelope and asymptotic agree within $\\approx10\\%$ at all $Z$; the tH\\_had\\_1 effect of Step 2 is diluted in the combination. "
    "$r_{ttH}$: envelope $\\approx10$--20\\% above fixed but at or below the asymptotic rate everywhere; fixed is 20--40\\% below asymptotic "
    "(the profiled $r_{tHq}\\geq0$ absorbs part of upward fluctuations), so asymptotic $Z_{ttH}$ is conservative.") if s3 else ""
SUMMARY_STEP3 = ("\\textbf{Step 3} (full workspace, other POI profiled): no envelope-induced excess beyond the asymptotic rate for $r_{ttH}$ or $r_{tHq}$ "
    "(envelope/fixed within 10--20\\%, envelope $\\leq$ asymptotic within errors). Asymptotic significances can be used; no HybridNew needed.") if s3 else "\\textbf{Step 3} (full workspace): running."
tex = tex.replace("\\item STEP3_COMMENT\n", ("\\item " + STEP3_COMMENT + "\n") if STEP3_COMMENT else "")
tex = tex.replace("SUMMARY_STEP3", SUMMARY_STEP3)
open(os.path.join(HERE, "slides_bias_10Nov.tex"), "w").write(tex)
for _ in range(2):
    p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "slides_bias_10Nov.tex"], cwd=HERE,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode: print(p.stdout[-3000:]); raise SystemExit("pdflatex failed")
print("wrote", os.path.join(HERE, "slides_bias_10Nov.pdf"))
