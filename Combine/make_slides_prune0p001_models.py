#!/usr/bin/env python3
"""Slides: 0.1%-pruned card, three POI groupings x (inclusive, fiducial), CMS-style plots.

    python3 make_slides_prune0p001_models.py     (after plot_models_prune0p001.py)
    -> plots_prune0p001_models/slides_prune0p001_models.tex / .pdf
"""
import json, os, subprocess
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "plots_prune0p001_models")
R = json.load(open(os.path.join(OUT, "results.json")))
MODELS = ["ttHtHW_tHq", "ttH_tH", "ttH_tHq"]
KINDS = ["inclusive", "fiducial"]
TH = {"ttHtHW_tHq": "r_tHq", "ttH_tH": "r_tH", "ttH_tHq": "r_tHq"}
NAME = {"ttHtHW_tHq": r"(1) $r_{ttH}$ = ttH+tHW, $r_{tHq}$ = tHq",
        "ttH_tH": r"(2) $r_{ttH}$ = ttH, $r_{tH}$ = tHq+tHW",
        "ttH_tHq": r"(3) $r_{ttH}$ = ttH, $r_{tHq}$ = tHq, tHW = 1"}
SHORT = {"ttHtHW_tHq": "(1)", "ttH_tH": "(2)", "ttH_tHq": "(3)"}
THLAB = {"r_tHq": r"$r_{tHq}$", "r_tH": r"$r_{tH}$"}


def pm(d):
    return r"$%.2f^{+%.2f}_{-%.2f}$" % (d["best"], d["hi"] - d["best"], d["best"] - d["lo"])


def img(path, w):
    return r"\includegraphics[width=%s\textwidth]{%s}" % (w, path)


F = [r"""\documentclass[aspectratio=169,9pt]{beamer}
\usetheme{default}\setbeamertemplate{navigation symbols}{}\setbeamertemplate{footline}[frame number]
\usepackage{booktabs}\usepackage{graphicx}
\title{ttH/tH $\to\gamma\gamma$: three POI groupings, inclusive and fiducial}
\subtitle{partial Run 3 (2022preEE--2024, 172.4 fb$^{-1}$), stat-only, DCB signal model, 0.1\% pruned card, SM Asimov}
\date{17 November 2026}
\begin{document}
\frame{\titlepage}
"""]
F.append(r"""\begin{frame}{Setup}
\centering\small
\begin{tabular}{lccccc}\toprule
grouping & ttH & tHW & tHq (had+lep) & ggH, VBF, VH, bbH \\\midrule
(1) \texttt{ttHtHW\_tHq} & $r_{ttH}$ & $r_{ttH}$ & $r_{tHq}$ & 1 \\
(2) \texttt{ttH\_tH} & $r_{ttH}$ & $r_{tH}$ & $r_{tH}$ & 1 \\
(3) \texttt{ttH\_tHq} & $r_{ttH}$ & 1 & $r_{tHq}$ & 1 \\
\bottomrule\end{tabular}
\vspace{3mm}
\begin{itemize}\footnotesize
\item \textbf{Inclusive}: the POI scales the \texttt{\_in} and \texttt{\_out} parts of a process. \textbf{Fiducial}: only \texttt{\_in}; \texttt{\_out} fixed at 1.
\item Card \texttt{Datacard\_statOnly\_partialRun3\_DCB\_prune0p001.txt} (rows below 0.1\% of the true yield dropped, 575 columns), 16 categories, 5 eras.
\item One SM Asimov (all strengths = 1) for every workspace; stat-only; $m_H=125.09$ frozen; discrete profiling of the background functions.
\item Every result has the other POI \textbf{profiled}. Intervals: \texttt{MultiDimFit --algo singles}; scans: \texttt{--algo grid}; $Z$: \texttt{Significance}; limits: \texttt{AsymptoticLimits --run expected} (background-only expected) on the tH POI.
\item Plots: 1D with CombineHarvester \texttt{plot1DScan} (\texttt{Plots/plot1DScan\_fiducial.py}), 2D with \texttt{Plots/make2DPlot\_tri.py}.
\end{itemize}
\end{frame}
""")
rows = []
for m in MODELS:
    for k in KINDS:
        r = R["%s-%s" % (m, k)]; t = TH[m]; q = r["limit_" + t]
        rows.append(r"%s & %s & %s & %.2f & %s %s & %.2f & %.2f\,[%.2f, %.2f] \\" % (SHORT[m], k, pm(r["r_ttH"]), r["r_ttH"]["Z"],
                    THLAB[t], pm(r[t]), r[t]["Z"], q[2], q[1], q[3]))
    rows.append(r"\midrule" if m != MODELS[-1] else "")
F.append(r"""\begin{frame}{Expected results on SM Asimov}
\centering\small
\begin{tabular}{llcc|lcc}\toprule
grouping & definition & $r_{ttH}$ (68\%) & $Z_{ttH}$ & tH POI (68\%) & $Z_{tH}$ & 95\% CL limit, median [$\pm1\sigma$] \\\midrule
""" + "\n".join(rows) + r"""
\bottomrule\end{tabular}
\vspace{2mm}
\begin{itemize}\footnotesize
\item (1) $r_{ttH}$ = ttH+tHW; (2), (3) $r_{ttH}$ = ttH only. (2) tH POI = tHq+tHW; (1), (3) tH POI = tHq only.
\item OBSERVATIONS
\end{itemize}
\end{frame}
""")
P1 = "scan1D/"
for m in MODELS:
    F.append(r"""\begin{frame}{1D scans, %s: inclusive (black) vs fiducial (red)}
\centering %s\hfill%s
\vspace{1mm}\footnotesize\begin{itemize}
\item Left: $r_{ttH}$ (%s), right: %s (%s); the other POI profiled.
\end{itemize}\end{frame}
""" % (NAME[m], img(P1 + "scan1D_%s_r_ttH.pdf" % m, 0.48), img(P1 + "scan1D_%s_%s.pdf" % (m, TH[m]), 0.48),
       "ttH+tHW" if m == "ttHtHW_tHq" else "ttH", THLAB[TH[m]], {"ttHtHW_tHq": "tHq", "ttH_tH": "tHq+tHW", "ttH_tHq": "tHq, tHW = 1"}[m]))
F.append(r"""\begin{frame}{1D scans of $r_{ttH}$: grouping comparison}
\centering %s\hfill%s
\vspace{1mm}\footnotesize\begin{itemize}
\item Left: inclusive, right: fiducial. Black (1) $r_{ttH}$ = ttH+tHW; red (2) ttH with $r_{tH}$ = tHq+tHW profiled; blue (3) ttH with tHW = 1.
\end{itemize}\end{frame}
""" % (img(P1 + "compare_models_inclusive_r_ttH.pdf", 0.48), img(P1 + "compare_models_fiducial_r_ttH.pdf", 0.48)))
F.append(r"""\begin{frame}{1D scans of $r_{tHq}$: grouping (1) vs (3)}
\centering %s\hfill%s
\vspace{1mm}\footnotesize\begin{itemize}
\item Left: inclusive, right: fiducial. Black (1) tHW in $r_{ttH}$; blue (3) tHW = 1. The curves coincide.
\end{itemize}\end{frame}
""" % (img(P1 + "compare_models_inclusive_r_tHq.pdf", 0.48), img(P1 + "compare_models_fiducial_r_tHq.pdf", 0.48)))
for m in MODELS:
    F.append(r"""\begin{frame}{2D scan, %s}
\centering %s\hfill%s
\vspace{1mm}\footnotesize\begin{itemize}
\item Left: inclusive, right: fiducial. 68\%% (solid) and 95\%% (dashed) CL; best fit and SM coincide on the Asimov.
\end{itemize}\end{frame}
""" % (NAME[m], img("scan2D/scan2D_tri_%s_vs_r_ttH_%s-inclusive.pdf" % (TH[m], m), 0.40), img("scan2D/scan2D_tri_%s_vs_r_ttH_%s-fiducial.pdf" % (TH[m], m), 0.40)))
F.append(r"""\begin{frame}{Expected significance}
\centering \includegraphics[width=0.92\textwidth]{summary/expected_significance.png}
\end{frame}
""")
F.append(r"""\begin{frame}{95\% CL expected upper limits on the tH signal strength}
\centering \includegraphics[height=0.82\textheight]{summary/expected_limits_tH.png}
\end{frame}
""")
# ---------------- per-category contributions (percategory_prune0p001/, grouping (1) fiducial) ----------------
PC = os.path.join(BASE, "percategory_prune0p001", "percategory.json")
if os.path.exists(PC):
    PCR = json.load(open(PC)); PF = "../percategory_prune0p001/figs/"
    F.append(r"""\begin{frame}{Is it correct to use all 16 categories for $Z$ and limits?}
\centering\small
\begin{tabular}{lccc}\toprule
categories (0.1\% pruned card, expected yields) & ttH & tHq & bkg / GeV at $m_H$ \\\midrule
ttH\_had\_1--4, ttH\_lep\_1--4 & 48.3 & 0.62 & 0.2--6.8 \\
tH\_had\_1--4, tH\_lep\_1--2 & 18.2 & 5.74 & 0.7--101 \\
bkg\_had, bkg\_lep & 8.2 & 0.35 & 33--7200 \\
\bottomrule\end{tabular}
\vspace{2mm}
\begin{itemize}\footnotesize
\item \textbf{Yes}: one simultaneous likelihood over all 16 categories, with one $r_{ttH}$ and one $r_{tHq}$ common to all, is the standard method; each category enters with its own $S/B$, no hand weighting.
\item The tH categories contain $\approx3\times$ more ttH than tHq. To read $r_{tHq}$ there, the fit must know how much ttH to subtract; that information comes from the ttH categories, which pin $r_{ttH}$.
\item Categories without sensitivity only add background, which is fitted from the sidebands: no bias, no dilution.
\item Per-category numbers are a \textbf{diagnostic} of where the sensitivity comes from, not a replacement. Two methods (model (1) fiducial, same SM Asimov D2, one workspace built with \texttt{text2workspace --channel-masks}):
\begin{itemize}\footnotesize
\item[A] \textbf{category alone}: all other channels masked, the \emph{other POI fixed at 1} (profiling it inside one category gives $Z\approx0$: the two signals share one peak).
\item[B] \textbf{leave one out}: mask only that category, other POI \emph{profiled}, compare with the full fit.
\end{itemize}
\end{itemize}
\end{frame}
""")
    g = PCR["groups"]; rows = []
    GN = {"ttH": "ttH categories (8)", "tH": "tH categories (6)", "tHbkg": "tH + bkg categories (8)", "all": "all 16 categories"}
    for gg in ("ttH", "tH", "tHbkg", "all"):
        for o in ("prof", "fixed"):
            e = g["%s_%s" % (gg, o)]; l = e["lim_tHq"]
            rows.append(r"%s & %s & %.2f & %.2f & %.2f\,[%.2f, %.2f] \\" % (GN[gg] if o == "prof" else "", "profiled" if o == "prof" else "fixed at 1",
                        e["Z_ttH"], e["Z_tHq"], l[2], l[1], l[3]))
        rows.append(r"\midrule" if gg != "all" else "")
    F.append(r"""\begin{frame}{Groups of categories: ttH-only, tH-only, all}
\centering\small
\begin{tabular}{llccc}\toprule
categories used & other POI & $Z_{ttH}$ & $Z_{tHq}$ & 95\% CL limit $r_{tHq}$, median [$\pm1\sigma$] \\\midrule
""" + "\n".join(rows) + r"""
\bottomrule\end{tabular}
\vspace{2mm}
\begin{itemize}\footnotesize
PCGROUPS
\end{itemize}
\end{frame}
""")
    F.append(r"""\begin{frame}{A: each category alone (other POI fixed at 1)}
\centering \includegraphics[width=0.86\textwidth]{%salone_significance.png}
\vspace{-1mm}\begin{itemize}\footnotesize
PCALONE
\end{itemize}\end{frame}
""" % PF)
    F.append(r"""\begin{frame}{A: expected limit on $r_{tHq}$, each category alone ($r_{ttH}$ fixed at 1)}
\centering \includegraphics[height=0.70\textheight]{%salone_limit_tHq.png}
\vspace{-1mm}\begin{itemize}\footnotesize
PCLIMIT
\end{itemize}\end{frame}
""" % PF)
    F.append(r"""\begin{frame}{B: leave one category out of the full fit (other POI profiled)}
\centering \includegraphics[width=0.92\textwidth]{%sdrop_one.png}
\vspace{-1mm}\begin{itemize}\footnotesize
PCDROP
\end{itemize}\end{frame}
""" % PF)
# ---------------- comparison with Run 2 HIG-19-013 (run2compare_prune0p001/) ----------------
CI = os.path.join(BASE, "run2compare_prune0p001", "catinfo.json")
if os.path.exists(CI):
    import glob, uproot
    C = json.load(open(CI)); RC = os.path.join(BASE, "run2compare_prune0p001", "fits")

    def z4(tag):
        f = glob.glob(os.path.join(RC, tag, "sig", "higgsCombine*.root"))
        return float(uproot.open(f[0])["limit"]["limit"].array()[0]) if f else float("nan")

    def iv4(tag):
        f = glob.glob(os.path.join(RC, tag, "singles", "higgsCombine*.root"))
        r = uproot.open(f[0])["limit"]["r_ttH"].array(library="np")
        return r"$^{+%.2f}_{-%.2f}$" % (r[2] - r[0], r[0] - r[1])
    F.append(r"""\begin{frame}{Comparison with Run 2: approach of HIG-19-013 (PRL 125, 061801)}
\centering\scriptsize
\begin{tabular}{p{0.20\textwidth}p{0.40\textwidth}p{0.32\textwidth}}\toprule
 & Run 2 HIG-19-013 & this analysis (10Nov) \\\midrule
data & 137 fb$^{-1}$, 13 TeV & 172.4 fb$^{-1}$, 13.6 TeV (2022--2024) \\
categories & 8: Had1--4, Lep1--4 (one BDT-bkg per channel), worst events rejected & 16: 8 ttH, 6 tH, 2 bkg \\
classifier & BDT-bkg (XGBoost): top tagger, photon ID, 2 LSTM DNNs; $\gamma$+jets from data & multiclass ttH / tH / background \\
POI & $\mu_{ttH}$ (ttH only) & two POIs (groupings 1--3); Group 4 = Run 2 style \\
tH and other modes & fixed at SM (tH = 7.4\% of the H yield) & tHq floats (1--3); fixed in Group 4 \\
signal model & DCB + Gaussian & DCB + Gaussian \\
background & discrete profiling & discrete profiling \\
$m_H$ & profiled & frozen at 125.09 (profiled tested) \\
uncertainties & stat + syst & \textbf{stat-only} \\
$\sigma_\mathrm{eff}$ & 1.2--1.6\% & 1.46--1.83\% (ttH categories) \\
ttH events in the ttH categories & 43.8 (0.32/fb$^{-1}$; $\approx$0.36/fb$^{-1}$ at 13.6 TeV) & 48.3 (0.28/fb$^{-1}$) \\
expected $Z_{ttH}$ & \textbf{4.7$\sigma$} & see next page \\
\bottomrule\end{tabular}
\end{frame}
""")
    rows4 = []
    for kind in ("inclusive", "fiducial"):
        for cats, cl in (("all16", "all 16"), ("ttHcats", "8 ttH")):
            zf, zp = z4("%s_%s_frozen" % (kind, cats)), z4("%s_%s_profiled" % (kind, cats))
            rows4.append(r"%s & %s & %.2f & %.2f & %s & %.2f \\" % (kind, cl, zf, zp, iv4("%s_%s_frozen" % (kind, cats)), zf * (137 / 172.4) ** 0.5))
    F.append(r"""\begin{frame}{Group 4 (Run 2 style): $r_{ttH}$ = ttH only, tHq, tHW and all other modes fixed at 1}
\centering\small\renewcommand{\arraystretch}{1.5}
\begin{tabular}{llcccc}\toprule
definition & categories & $Z$ ($m_H$ frozen) & $Z$ ($m_H$ profiled) & $r_{ttH}$ (68\%) & $Z$ scaled to 137 fb$^{-1}$ \\\midrule
""" + "\n".join(rows4) + r"""
\bottomrule\end{tabular}
\vspace{2mm}
\begin{itemize}\footnotesize
\item Like for like with Run 2 (inclusive, ttH only, tH fixed): \textbf{4.3$\sigma$ at 137 fb$^{-1}$, stat-only}, vs 4.7$\sigma$ (stat+syst) in Run 2. Our systematics will widen the gap; the ttH cross section is $\approx$12\% higher at 13.6 TeV.
\item Profiling $m_H$ (range 120--130) does not change the expected $Z$ on the Asimov ($m_H$ interval $\pm0.38$ GeV): keeping $m_H$ frozen costs nothing.
\item With tHq fixed, the 6 tH + 2 bkg categories add only 0.09$\sigma$ (4.75 $\to$ 4.84). (With $r_{tHq}$ floating they add $\approx$0.6$\sigma$, because they then also constrain tHq.)
\item Fiducial costs $\approx$0.3$\sigma$ with respect to inclusive.
\end{itemize}
\end{frame}
""")
    rowsC = []
    for c, d in C["categories"].items():
        rowsC.append(r"%s & %.2f & %.2f & %.2f & %.2f & %.2f & %.1f & %.2f \\" % (c.replace("_", r"\_"), d["N_ttH"], d["sigma_eff"], d["sigma_eff_rel_pct"],
                     d["S_ttH"], d["S_otherH"], d["B_cont"], d["Z_simple_ttH"]))
        if c in ("ttH_lep_4", "tH_lep_2"): rowsC.append(r"\midrule")
    t = C["totals"]
    F.append(r"""\begin{frame}{Per-category $\sigma_\mathrm{eff}$, $S$, $B$ (Run 2 style, $\pm\sigma_\mathrm{eff}$ window, fitted D2 snapshot)}
\centering\tiny
\begin{tabular}{lccccccc}\toprule
category & $N_{ttH}$ & $\sigma_\mathrm{eff}$ [GeV] & $\sigma_\mathrm{eff}$ [\%%] & $S_{ttH}$ (win) & $S$ other H (win) & $B$ cont. (win) & $Z_\mathrm{simple}$ ttH \\\midrule
""".replace("%%", "%") + "\n".join(rowsC) + r"""
\bottomrule\end{tabular}
\vspace{1mm}
\begin{itemize}\scriptsize
\item $\sigma_\mathrm{eff}$ = half-width of the narrowest interval with 68.3\%% of the ttH signal (CMS definition). $Z_\mathrm{simple}=\sqrt{2((s+b)\ln(1+s/b)-s)}$ in the window, categories in quadrature.
\item Check: $Z_\mathrm{simple}$ = %.2f (all 16) vs %.2f from the Group 4 fit; tHq %.2f vs 0.35. The table describes the fit well.
\end{itemize}
\end{frame}
""".replace("%%", "%%") % (t["Z_simple_ttH_all16"], z4("inclusive_all16_frozen"), t["Z_simple_tHq_all16"]))
    rowsE = [r"%s & %.2f & %.2f & %.3f & %.2f \\" % (e, d["lumi"], d["N_ttH_ttHcats"], d["N_per_fb"], d["sigma_eff_rel_pct"]) for e, d in C["eras"].items()]
    F.append(r"""\begin{frame}{Where does the sensitivity gap with Run 2 come from?}
\centering\small
\begin{tabular}{lcccc}\toprule
era & lumi [fb$^{-1}$] & ttH in the 8 ttH categories & ttH per fb$^{-1}$ & $\sigma_\mathrm{eff}$ [\%] \\\midrule
""" + "\n".join(rowsE) + r"""
\midrule
Run 2 (13 TeV) & 137 & 43.8 & 0.320 & 1.2--1.6 \\
Run 2 scaled to 13.6 TeV & & & $\approx$0.36 & \\
\bottomrule\end{tabular}
\vspace{2mm}
\begin{itemize}\footnotesize
\item \textbf{Signal yield (main effect)}: 0.28 ttH events per fb$^{-1}$ in the ttH categories vs $\approx$0.36 for Run 2 at 13.6 TeV: $\approx$22\% fewer, \emph{the same in every era} $\to$ preselection / categorisation, not a bad data period. $\approx$6--12\% in $Z$.
\item \textbf{Mass resolution (smaller effect)}: $\sigma_\mathrm{eff}$ 1.46--1.83\% vs 1.2--1.6\%, worsening with time (1.36\% in 2022preEE $\to$ 1.61\% in 2024, which is 64\% of the luminosity). $\approx$3--8\% in $Z$.
\item Together these explain the gap (they slightly over-explain it, so the background rejection per category is, if anything, better than in Run 2).
\item Next: compare preselection and per-step tagger efficiency with the Run 2 selection (had: $\ge$3 jets, $\ge$1 b tag; lep: $\ge$1 jet, $\ge$1 lepton); check the 2024 photon energy resolution.
\end{itemize}
\end{frame}
""")
    z4i, z4f = z4("inclusive_all16_frozen"), z4("fiducial_all16_frozen")
    zr2 = 4.7 * (172.4 / 137) ** 0.5
    F.append(r"""\begin{frame}{Run 2 expected significance extrapolated to 172.4 fb$^{-1}$ and 13.6 TeV}
\small
\textbf{Scaling} (background-dominated categories, $Z\approx S/\sqrt{B}$; $S\to k_S S$, $B\to k_B B$):
\[ Z_2 = Z_1\,\sqrt{L_2/L_1}\;\frac{k_S}{\sqrt{k_B}} \]
\vspace{-3mm}
\begin{itemize}\footnotesize
\item Luminosity: $S, B \propto L \Rightarrow Z\propto\sqrt{L}$. \quad Signal-dominated categories ($S\gtrsim B$) grow more slowly, $Z\propto\sqrt{S}$.
\item Energy: $k_S=\sigma_{ttH}(13.6)/\sigma_{ttH}(13)\approx0.570/0.507\approx1.12$; background ($\gamma\gamma$+jets, $t\bar{t}\gamma\gamma$) assumed $k_B\approx1.05$--1.12 $\Rightarrow k_S/\sqrt{k_B}\approx1.06$--1.10.
\end{itemize}
\centering
\begin{tabular}{lc}\toprule
 & expected $Z_{ttH}$ at 172.4 fb$^{-1}$ \\\midrule
Run 2 HIG-19-013, $\sqrt{L}$ only (13 TeV): $4.7\times\sqrt{172.4/137}$ & \textbf{%.1f$\sigma$} \\
Run 2, also scaled to 13.6 TeV ($\times$1.06--1.10, rough) & %.1f--%.1f$\sigma$ \\\midrule
This analysis, Group 4 (ttH only, inclusive, stat-only) & \textbf{%.2f$\sigma$} \\
This analysis, Group 4 fiducial (stat-only) & %.2f$\sigma$ \\
This analysis, grouping (1) fiducial (stat-only) & %.2f$\sigma$ \\
\bottomrule\end{tabular}
\begin{itemize}\footnotesize
\item Like for like (Group 4 inclusive) we are $\approx$%.1f$\sigma$ below the $\sqrt{L}$ extrapolation, $\approx$%.1f--%.1f$\sigma$ below once the energy increase is included; systematics will lower our numbers further. Same gap as at 137 fb$^{-1}$: %.1f vs 4.7$\sigma$.
\end{itemize}
\end{frame}
""" % (zr2, zr2 * 1.06, zr2 * 1.10, z4i, z4f, R["ttHtHW_tHq-fiducial"]["r_ttH"]["Z"],
       zr2 - z4i, zr2 * 1.06 - z4i, zr2 * 1.10 - z4i, z4i * (137 / 172.4) ** 0.5))
# ---------------- ATLAS Run 3 H->gammagamma comparison (arXiv:2606.04855) ----------------
g2i, g2f = R["ttH_tH-inclusive"], R["ttH_tH-fiducial"]
CORR = json.load(open(os.path.join(OUT, "correlations.json")))   # rho(r_ttH, tH POI) from fit_mdf of the singles fits
F.append(r"""\begin{frame}{ATLAS Run 3 ttH + tH, $H\to\gamma\gamma$ (arXiv:2606.04855) vs this analysis}
\scriptsize
ATLAS: same channel ($H\to\gamma\gamma$), same energy (13.6 TeV), almost the same data (164 fb$^{-1}$ vs our 172.4 fb$^{-1}$). Fit to $m_{\gamma\gamma}$ in 32 categories, POIs $\mu_{ttH}$ and $\mu_{tH}$ (tH = tHq + tWH) both floating, all other modes fixed to SM = our grouping (2). Expected numbers compared (ATLAS observed: ttH 5.0$\sigma$, tH limit 6.2).
\vspace{1mm}

\centering
\begin{tabular}{p{0.20\textwidth}p{0.36\textwidth}p{0.17\textwidth}p{0.17\textwidth}}\toprule
 & ATLAS Run 3 $\gamma\gamma$ (stat+syst) & ours, grp.\ (2) \textbf{inclusive} & ours, grp.\ (2) \textbf{fiducial} \\\midrule
POIs & $\mu_{ttH}$, $\mu_{tH}$ (tHq+tWH) both floating, others SM & \multicolumn{2}{l}{$r_{ttH}$, $r_{tH}$ (tHq+tHW) both floating; stat-only} \\
expected $Z_{ttH}$ & \textbf{4.7$\sigma$} ($\approx$4.8 scaled to 172.4 fb$^{-1}$) & %.2f$\sigma$ & %.2f$\sigma$ \\
expected $Z_{tH}$ & 0.54$\sigma$ & %.2f$\sigma$ & %.2f$\sigma$ \\
expected tH limit (95\%% CL) & \textbf{4.4} ($\approx$4.3 scaled) & %.2f & %.2f \\
ttH--tH correlation & $-28\%%$ (Run 2: $-44\%%$) & %+.0f\%% & %+.0f\%% \\
preselection & $2\gamma$ + $\ge$1 b tag (GN2 85\%%); Had: $\ge$3 jets, 0 $\ell$; Lep: $\ge$1 $\ell$ & \multicolumn{2}{l}{to check} \\
classifier & multiclass GNN, 5 outputs: ttH, \textbf{tWH}, tHjb, resonant H, continuum & \multicolumn{2}{l}{multiclass ttH / tH / bkg} \\
categories & Had/Lep $\to$ argmax (ttH, tWH, tHjb) $\to$ 3 CP bins $\to$ bkg-score split: \textbf{32} & \multicolumn{2}{l}{16} \\
continuum in training & \textbf{data} control sample (photon failing ID/isolation) & \multicolumn{2}{l}{to check} \\
background model & power law or exponential + spurious signal & \multicolumn{2}{l}{discrete profiling} \\
\bottomrule\end{tabular}
\vspace{1mm}
\begin{itemize}\scriptsize
\item ATLAS: $\approx$30\%% better tH sensitivity than its Run 2, \emph{mainly from the new categorisation and the GN2 b tagger}. We are behind in both ttH and tH.
\item Correlation: from the post-fit covariance (HESSE) of the MultiDimFit on the SM Asimov, $\rho=\mathrm{cov}(r_{ttH},r_{tH})/(\sigma_{ttH}\sigma_{tH})$. Ours ($-45\%%$) is like ATLAS Run 2, not Run 3 ($-28\%%$, with a tWH class).
\end{itemize}
\end{frame}
""" % (g2i["r_ttH"]["Z"], g2f["r_ttH"]["Z"], g2i["r_tH"]["Z"], g2f["r_tH"]["Z"], g2i["limit_r_tH"][2], g2f["limit_r_tH"][2], 100 * CORR["ttH_tH-inclusive"], 100 * CORR["ttH_tH-fiducial"]))
F.append(r"""\begin{frame}{Points for the reply to the conveners}
\footnotesize
\textbf{POI choice}
\begin{enumerate}\footnotesize
\item tHW always belongs to \textbf{tH}: ATLAS Run 3 $\gamma\gamma$ fits $\mu_{ttH}$ (ttH) and $\mu_{tH}$ (tHq + tWH) = our grouping (2); CMS Run 2 quoted tH = tHq + tHW (HIG-19-015 limit). The CMS Run 2 ttH measurement (HIG-19-013) used $\mu_{ttH}$ only, tH fixed = our Group 4.
\item ttH+tHW is motivated by the ttH--tWH interference at NLO, but neither experiment does it. Proposal: grouping (2) as the \textbf{main} result, ttH+tHW as an additional result.
\item Cost of grouping (2): $Z_{ttH}$ 4.12 vs 4.79$\sigma$ (inclusive), since tHW lands in our ttH categories. ATLAS reduces this with a dedicated \textbf{tWH-enriched class}: correlation $-28\%$ vs our $-45\%$.
\end{enumerate}
\textbf{Sensitivity}
\begin{enumerate}\setcounter{enumi}{3}\footnotesize
\item Same luminosity and energy: ATLAS Run 3 expects 4.7$\sigma$ ttH and tH limit 4.4 (stat+syst); we have 4.1$\sigma$ and 5.8 (grouping (2), stat-only). CMS Run 2 extrapolated to 172.4 fb$^{-1}$: $\approx$5.3$\sigma$.
\item Diagnostics: $\approx$22\% fewer ttH events per fb$^{-1}$ in the ttH categories (all eras); $\sigma_\mathrm{eff}$ 1.46--1.83\% (worst in 2024); 26 of 75 ttH events in tH / bkg categories with high background.
\item ATLAS attributes its $\approx$30\% tH gain over Run 2 mainly to the new categorisation and the GN2 b tagger $\to$ categorisation is the first thing to revisit.
\end{enumerate}
\end{frame}
""")
F.append(r"""\begin{frame}{Categorisation checks to do}
\footnotesize
\begin{enumerate}\footnotesize
\item \textbf{Preselection}: $\ge$1 b tag required? Which tagger and working point? (ATLAS: $\ge$1 b tag, GN2 85\%; CMS Run 2: $\ge$1 b tag in hadronic.)
\item \textbf{Signal acceptance per step}: ttH efficiency after preselection, after the tagger, per category; compare with Run 2 (0.32 ttH/fb$^{-1}$ in 8 categories) to locate the 22\% loss.
\item \textbf{Class assignment}: argmax or thresholds? Fraction of true ttH events sent to tH and bkg categories.
\item \textbf{tWH class}: our tHW goes mainly into ttH categories; a tWH-enriched class (as ATLAS) would decorrelate ttH and tH in grouping (2).
\item \textbf{Background-score splitting} inside each signal class: number of bins, and the optimisation target of the boundaries (ttH $Z$, tH $Z$, or both).
\item \textbf{Continuum background in training}: simulation or data sideband with failing photon ID? (CMS Run 2 and ATLAS both use data.)
\item \textbf{bkg categories}: bkg\_had / bkg\_lep add nothing but hold 8 ttH events; check whether moving the boundary recovers them into ttH categories.
\item \textbf{Classifier inputs}: b-tag scores, top reconstruction, photon ID, full jet four-vectors (Run 2: top tagger + LSTM DNNs; ATLAS: GNN with object graph).
\item \textbf{Resolution}: photon energy regression and smearing in 2024 ($\sigma_\mathrm{eff}$ 1.61\% vs 1.36\% in 2022preEE).
\item \textbf{ttH--tH correlation}: ours $-45\%$ in grouping (2) (ATLAS Run 3 $-28\%$) $\to$ a tWH / tH class that better separates ttH-like events would reduce it.
\end{enumerate}
\end{frame}
""")
# ---------------- SM-only benchmark (P. Wissmann, 19 Nov 2026) vs our decorrelated setup ----------------
g1i, g1f = R["ttHtHW_tHq-inclusive"], R["ttHtHW_tHq-fiducial"]
iv = lambda d: r"$^{+%.2f}_{-%.2f}$" % (d["hi"] - d["best"], d["best"] - d["lo"])
F.append(r"""\begin{frame}{SM-only benchmark (P.~Wissmann, 19 Nov) vs our hybrid, decorrelated setup}
\scriptsize
\textbf{SM-only setup}: classifier trained on SM samples only, categories optimised for SM only, \emph{no CP penalty} (no decorrelation); MC-based background model, N-Gaussian signal model, 172.2 fb$^{-1}$, stat-only. POIs $\sigma_\mathrm{fid}$(ttH+tHW) and $\sigma_\mathrm{fid}$(tHq) = \textbf{our grouping (1)}.
\vspace{1mm}

\centering\renewcommand{\arraystretch}{1.35}
\begin{tabular}{lcccc}\toprule
setup (grouping (1), stat-only, $\approx$172 fb$^{-1}$) & $Z_{ttH}$ & $r_{ttH}$ (68\%%) & $r_{tHq}$ (68\%%) & tHq limit \\\midrule
P.~Wissmann, \textbf{SM-only} (no decorrelation) & \textbf{5.19$\sigma$} & $^{+0.254}_{-0.235}$ & $^{+2.02}_{-1.59}$ & \textbf{4.02} \\
``Tessa'', decorrelated (his reference) & 4.49$\sigma$ & $^{+0.287}_{-0.264}$ & $^{+3.44}_{-3.19}$ & 6.95 \\\midrule
\textbf{ours}, hybrid + decorrelated, \textbf{fiducial} & \textbf{%.2f$\sigma$} & %s & %s & \textbf{%.2f} \\
ours, hybrid + decorrelated, inclusive & %.2f$\sigma$ & %s & %s & %.2f \\
\bottomrule\end{tabular}
\vspace{1mm}

\raggedright
\begin{itemize}\scriptsize
\item Decorrelation costs $\approx$15\%% in ttH significance and $\approx$40\%% in the tHq limit (Peter); our numbers sit on the decorrelated side (%.2f$\sigma$ vs Tessa's 4.49$\sigma$).
\item SM-only 5.19$\sigma$ $\approx$ CMS Run 2 $\sqrt{L}$ extrapolation (5.3$\sigma$) and ATLAS Run 3 scaled ($\approx$4.8$\sigma$, with syst.) $\Rightarrow$ \textbf{our gap to Run 2 is mostly a deliberate choice}: categories built to be robust against CP / $\kappa_t$, not to maximise SM significance.
\item It also explains the ``22\%% fewer ttH events per fb$^{-1}$ in the ttH categories, the same in every era'': a design effect of the decorrelated classifier, not a broken era.
\item Caveats: MC-based background (his) vs data-sideband discrete profiling (ours); N-Gaussian vs DCB+Gaussian; 172.2 vs 172.4 fb$^{-1}$; $m_H$ 125.08 vs 125.09. Confirm what ``Tessa's result'' is (setup, background model).
\end{itemize}
\end{frame}
""" % (g1f["r_ttH"]["Z"], iv(g1f["r_ttH"]), iv(g1f["r_tHq"]), g1f["limit_r_tHq"][2],
       g1i["r_ttH"]["Z"], iv(g1i["r_ttH"]), iv(g1i["r_tHq"]), g1i["limit_r_tHq"][2], g1f["r_ttH"]["Z"]))
F.append(r"""\begin{frame}{Why decorrelate: model dependence of $\sigma_\mathrm{fid}$ with the SM-only setup (P.~Wissmann, slide 7)}
\begin{columns}[T]
\begin{column}{0.40\textwidth}\scriptsize
\textbf{Test}: Asimov with a \emph{non-SM truth}, $\kappa_t=-1$ (top) and CP-odd (bottom), fitted with six signal models $(\kappa_t,\tilde\kappa_t)$; plane $\sigma_\mathrm{fid}$(tH) vs $\sigma_\mathrm{fid}$(ttH+tHW); 62.4 fb$^{-1}$, projected to 400 and 3000 fb$^{-1}$ (stat-only).
\vspace{1mm}

\textbf{How to read}: a fiducial cross section should be \emph{model independent} $\Rightarrow$ all crosses on one point. They are not: the category acceptance depends on the CP / $\kappa_t$ kinematics.
\begin{itemize}\scriptsize
\item $\kappa_t=-1$ truth: SM-model fit already $>1\sigma$ from the $\kappa_t=-1$ fit at 62.4 fb$^{-1}$; at full Run 3 ($\approx$400 fb$^{-1}$) outside $2\sigma$; at 3000 fb$^{-1}$ fully separated (SM $\approx$(280, 395) fb vs $\kappa_t=-1$ $\approx$(460, 325) fb).
\item CP-odd truth: smaller spread, acceptable now; separates at 3000 fb$^{-1}$.
\end{itemize}
\textbf{Message}: SM-only $\Rightarrow$ model-dependent $\sigma_\mathrm{fid}$. Decorrelation (hybrid training, CP penalty) is meant to fix this; the price is the 15\% / 40\% on the previous page.
\end{column}
\begin{column}{0.59\textwidth}
\centering
{\scriptsize top: $\kappa_t=-1$ Asimov \quad bottom: CP-odd Asimov}\\
\includegraphics[width=\textwidth]{ext/pw1911_asimov_model_dependence.png}\\
{\tiny Figure from P.~Wissmann, 19 Nov 2026 (SM-only setup).}
\end{column}
\end{columns}
\end{frame}
""")
F.append(r"""\begin{frame}{SM-only vs decorrelated: what to tell and what to check}
\footnotesize
\textbf{Trade-off}
\begin{center}\renewcommand{\arraystretch}{1.2}
\begin{tabular}{lcc}\toprule
 & SM-only & decorrelated (ours) \\\midrule
ttH significance & 5.19$\sigma$ & $\approx$4.5$\sigma$ \\
tHq limit & 4.0 & $\approx$6.3 \\
$\sigma_\mathrm{fid}$ model independent? & \textbf{no}: bias $>2\sigma$ for $\kappa_t=-1$ at full Run 3 & purpose of the method (to be shown) \\
\bottomrule\end{tabular}
\end{center}
\textbf{To check}
\begin{enumerate}\footnotesize
\item \textbf{Same $\kappa_t=-1$ / CP-odd Asimov test with our decorrelated setup}: shows what the 15\% / 40\% buys (needs the reweighted signal; the lamCP40 production may carry the LHE weights).
\item \textbf{VH $\times3$ bug} (W$^-$H, W$^+$H, ZH merged without reweighting): is the fix in our 10Nov inputs? VH is large in some categories (tH\_lep\_2 35\%, tH\_had\_3 11\%, bkg\_lep 45\%) $\to$ affects mainly the tH limit.
\item \textbf{tHW 2024 LHE weight bug}: check our 2024 tHW uses the corrected sample.
\item Confirm ``Tessa's result'' (setup, background model) before quoting it next to ours.
\end{enumerate}
\textbf{For the conveners}: the gap to Run 2 / ATLAS is mostly the price of the CP decorrelation (SM-only recovers 5.19$\sigma$); ttH+tHW vs tH is the plane in which the model (in)dependence is tested, since $\kappa_t$ changes the ttH--tHW interference.
\end{frame}
""")
# ---------------- model-dependence test with our decorrelated setup (model_dependence_lamCP40/) ----------------
MD = os.path.join(BASE, "model_dependence_lamCP40")
if os.path.exists(os.path.join(MD, "results_typeA.json")):
    import yaml
    MS = json.load(open(os.path.join(MD, "cards", "summary.json")))
    MJ = json.load(open(os.path.join(MD, "results_typeA.json"))); MR = MJ["fits"]; SF = MJ.get("sigma_fid_model_fb")
    ME = json.load(open(os.path.join(MD, "effs.json")))["effs"]
    FR = {k: v["bins"][0]["in_frac"] for k, v in yaml.safe_load(open(os.path.join(MD, "fiducial_fractions_2022postEE.yaml")))["processes"].items()}
    MLAB = {"SM": r"(1,0) SM", "CPodd": r"(0,1) CP-odd", "Kt0Kttm1": r"(0,$-$1)", "Kt0p7Ktt0p7": r"(1/$\sqrt2$,1/$\sqrt2$)",
            "Kt0p7Kttm0p7": r"(1/$\sqrt2$,$-$1/$\sqrt2$)", "Ktm1Ktt0": r"($-$1,0) $\kappa_t=-1$", "Kt0Ktt0": r"(0,0)"}
    MORD = ["SM", "CPodd", "Kt0Kttm1", "Kt0p7Ktt0p7", "Kt0p7Kttm0p7", "Ktm1Ktt0"]
    ERAS5 = ["2022preEE", "2022postEE", "2023preBPix", "2023postBPix", "2024"]
    fid = lambda t, L, m: (MR["%s|%s|%s" % (t, L, m)]["r_tHq"] * SF[m]["tHq"], MR["%s|%s|%s" % (t, L, m)]["e_tHq"] * SF[m]["tHq"],
                           MR["%s|%s|%s" % (t, L, m)]["r_ttH"] * SF[m]["ttH+tHW"], MR["%s|%s|%s" % (t, L, m)]["e_ttH"] * SF[m]["ttH+tHW"])

    F.append(r"""\begin{frame}{Model-dependence test (our decorrelated setup): the idea}
\small
A fiducial cross section is meant to be a \emph{model-independent} number: it is defined at particle level inside a
volume close to the detector acceptance, so that whatever the true couplings are, the measured value should not depend
on which signal model was assumed in the fit. In practice it can still depend on the model, because the categories do
not select all models with the same efficiency: if, e.g., CP-odd events land more often in high-purity categories than
SM events, a fit that assumes the SM template converts the observed yields into the wrong $\sigma_\mathrm{fid}$.
\vspace{2mm}

\textbf{The test} (P.~Wissmann's slide 7, F.~Mausolf's ``Type A''): make a pseudo-dataset (Asimov) with a \emph{non-SM
truth}, $\kappa_t=-1$ or CP-odd, and fit it several times, each time with a different signal model
$(\kappa_t,\tilde\kappa_t)$. Convert each fit to $\sigma_\mathrm{fid}$(tHq) and $\sigma_\mathrm{fid}$(ttH+tHW).
If the measurement is model independent, all fits give the same point. The spread of the points, compared with the
statistical error, measures the model dependence; it is scaled to 400 and 3000 fb$^{-1}$ to see when it would matter.
\vspace{2mm}

Peter did this for the \emph{SM-only} setup (classifier and categories tuned on SM samples only) and found a large spread.
Here I repeat it for \emph{our} setup: the lamCP40 samples, where the classifier is decorrelated from the CP
kinematics (CP penalty $\lambda=40$), grouping (1), fiducial, stat-only.
\end{frame}
""")

    F.append(r"""\begin{frame}{How it is done}
\small
\textbf{Samples.} For every model the analysis production has its own ttH, tHq (had, lep) and tHW samples: CP-odd,
$(0,-1)$, $(1/\sqrt2,\pm1/\sqrt2)$, $\kappa_t=-1$, $(0,0)$. I copied the trees (120 folders, 57 GB) into
\texttt{Trees2WS/inputs\_lamCP40\_variants/}.
\vspace{1mm}

\textbf{Yields of each model.} The trees only hold selected events, with weights equal to efficiency $\times$ acceptance.
Summing the weights per category, era and in/out (same weight and in/out split as \texttt{trees2ws.py}; checked to
reproduce our SM workspaces exactly) gives the efficiency $\varepsilon_M$. The expected yield is
$\sigma_M\times\mathcal{B}\times\varepsilon_M\times L$, with $\sigma_M(\kappa_t,\tilde\kappa_t)$ from \texttt{XSBRMap.py}
(Florian's parametrisation). Each model gets its own datacard: the no-prune card with the ttH, tHq, tHW rates multiplied by
$\sigma_M\varepsilon_M/(\sigma_\mathrm{SM}\varepsilon_\mathrm{SM})$.
\vspace{1mm}

\textbf{Signal shapes.} The SM DCB+Gaussian shapes are kept: the coupling changes \emph{how many} events go into each
category, not the shape of the $m_{\gamma\gamma}$ peak, which is set by the photon resolution.
\vspace{1mm}

\textbf{Fits.} Asimov of the truth model with $r=1$, fitted with each model's card (POIs $r_{ttH}$ for ttH+tHW and
$r_{tHq}$, fiducial: only the ``in'' part is scaled). A \texttt{lumiscale} parameter scales everything to 400 and 3000 fb$^{-1}$.
63 fits, all converged; each truth fitted with its own model gives $r=1$.
\vspace{1mm}

\textbf{From $r$ to $\sigma_\mathrm{fid}$.} $r=1$ means ``that model's own expectation'', so
$\sigma_\mathrm{fid}^\mathrm{fit}=r\times\sigma_\mathrm{fid}(M)$ with
$\sigma_\mathrm{fid}(M)=\sigma_M\times\mathrm{in\_frac}(M)$, where in\_frac = fraction of \emph{all generated} events inside the
fiducial volume. That needs generator-level samples, which we do not have; Peter provided the fractions
(\texttt{fiducial\_fractions\_2022postEE.yaml}, made with the calculator in our repo).
\end{frame}
""")

    rowsF = []
    for m, p in (("SM", "tth"), ("CPodd", "tth"), ("SM", "tHqHad"), ("CPodd", "tHqHad"), ("Ktm1Ktt0", "tHqHad"), ("SM", "tHqLep"),
                 ("Ktm1Ktt0", "tHqLep"), ("SM", "tHW"), ("Ktm1Ktt0", "tHW")):
        fk = p if m == "SM" else p + m
        r = [sum(ME["%s|%s|in|%s" % (m, p, e)].values()) / FR[fk] for e in ERAS5]
        rowsF.append(r"\texttt{%s} & %.3f & " % (fk, FR[fk]) + " & ".join("%.2f" % x for x in r) + r" \\")
    F.append(r"""\begin{frame}{Check of the fiducial fractions}
\small
in\_frac = $\sum w$(in) / $\sum w$(all generated), in = \texttt{fiducialGeometricFlag} and $\ge$1 generator b jet
($p_T>20$ GeV): the same definition as our in/out split. Dividing our selected ``in'' efficiency (summed over the 16
categories) by in\_frac gives $\varepsilon_\mathrm{sel}$, the fraction of fiducial events that are selected. It must be below 1:
\vspace{1mm}

\centering\scriptsize
\begin{tabular}{lcccccc}\toprule
process & in\_frac & \multicolumn{5}{c}{$\varepsilon_\mathrm{sel}$: 2022preEE, 2022postEE, 2023preBPix, 2023postBPix, 2024} \\\midrule
""" + "\n".join(rowsF) + r"""
\bottomrule\end{tabular}
\vspace{1mm}

\raggedright\small
All 32 processes $\times$ models are in the file; $\varepsilon_\mathrm{sel}$ = 0.59--0.75 for all of them, never above 1.
It changes by only $\pm5\%$ between eras, so using the 2022postEE fractions for every era (as Florian does) is fine.
It is also almost the same for every model (ttH 0.70 SM vs 0.71 CP-odd): a first sign that our categories select
fiducial events of different models at the same rate, which is what model independence needs.
\end{frame}
""")

    rowsS = [r"%s & %.0f & %.0f \\" % (MLAB[m], SF[m]["ttH+tHW"], SF[m]["tHq"]) for m in MORD]
    F.append(r"""\begin{frame}{Fiducial cross sections of the models}
\begin{columns}[T]
\begin{column}{0.42\textwidth}
\centering\small
\begin{tabular}{lcc}\toprule
model & ttH+tHW & tHq \\
 & [fb] & [fb] \\\midrule
""" + "\n".join(rowsS) + r"""
\bottomrule\end{tabular}
\end{column}
\begin{column}{0.56\textwidth}\small
$\sigma_\mathrm{fid}(M)=\sigma_M\times$ in\_frac, before the $\gamma\gamma$ branching ratio.
\vspace{1mm}

These are the values each signal model \emph{predicts}. They differ a lot: $\kappa_t=-1$ predicts 14 times more tHq than
the SM (the W--top interference in tHq turns from destructive to constructive), CP-odd about 5 times more, while
ttH+tHW goes down for CP-odd (ttH is halved) and up for $\kappa_t=-1$ (more tHW).
\vspace{1mm}

So in units of $r$ the fits of different models cannot be compared directly: $r=1$ means a different cross section for
every model. Only after multiplying by these numbers do all fits sit on the same axis.
\end{column}
\end{columns}
\end{frame}
""")

    for t, tl, txt in (
        ("Ktm1Ktt0", r"$\kappa_t=-1$",
         r"The truth is $\kappa_t=-1$, with $\sigma_\mathrm{fid}\approx$ (460 fb tHq, 330 fb ttH+tHW). Every model, even the SM one, finds the right point within its statistical error: at 172.4 fb$^{-1}$ the crosses are much closer to each other than the size of the contours, and even at 3000 fb$^{-1}$ all six crosses lie inside each other's 68\% contours. The largest shift is the CP-odd model in tHq (442 vs 459 fb, about 0.5--1$\sigma$)."),
        ("CPodd", "CP-odd",
         r"The truth is CP-odd ($\approx$ 173 fb tHq, 160 fb ttH+tHW). Again all models agree within errors; the SM model gives slightly more tHq (192 fb) and less ttH+tHW (147 fb) at 3000 fb$^{-1}$, about 0.8$\sigma$ away."),
        ("SM", "SM (closure)",
         r"The truth is the SM. The SM model returns its own input (closure). The CP-odd-like models give $\sigma_\mathrm{fid}$(ttH+tHW) about 9\% higher (292 vs 268 fb) and tHq lower: at 3000 fb$^{-1}$ this is about 1.3$\sigma$, the largest model dependence seen. At our luminosity it is a small fraction of the error.")):
        F.append(r"""\begin{frame}{Result: %s Asimov fitted with every signal model}
\centering \includegraphics[width=\textwidth]{../model_dependence_lamCP40/figs/typeA_%s_sigmafid.png}
\vspace{-1mm}

\raggedright\small %s
\vspace{1mm}

{\scriptsize 68\%% (solid) / 95\%% (dashed) CL from the fit covariance (Hesse ellipses). The oversized dashed (0,$-$1) ellipse at 3000 fb$^{-1}$ is a Hesse artefact, not physics; 2D scans would refine the contours.}
\end{frame}
""" % (tl, t, txt))

    rowsC = []
    for m in ["SM", "CPodd", "Kt0p7Ktt0p7", "Ktm1Ktt0"]:
        a, ea, b, eb = fid("Ktm1Ktt0", "3000", m)
        rowsC.append(r"%s & $%.0f\pm%.0f$ & $%.0f\pm%.0f$ \\" % (MLAB[m], a, ea, b, eb))
    F.append(r"""\begin{frame}{Comparison with the SM-only setup ($\kappa_t=-1$ truth)}
\begin{columns}[T]
\begin{column}{0.50\textwidth}
\centering {\scriptsize \textbf{SM-only setup} (P.~Wissmann, top row of his slide 7)}\\
\includegraphics[width=\textwidth]{ext/pw1911_asimov_model_dependence.png}\\
{\scriptsize (top: $\kappa_t=-1$ truth; right panel: 3000 fb$^{-1}$)}
\end{column}
\begin{column}{0.49\textwidth}
\centering {\scriptsize \textbf{Our decorrelated setup}, 3000 fb$^{-1}$, fitted $\sigma_\mathrm{fid}$ [fb]}\\[1mm]
\scriptsize
\begin{tabular}{lcc}\toprule
model & tHq & ttH+tHW \\\midrule
""" + "\n".join(rowsC) + r"""
\bottomrule\end{tabular}
\end{column}
\end{columns}
\vspace{1mm}
\small
With the SM-only setup the SM model and the $\kappa_t=-1$ model give very different answers for the same data
($\approx$280 vs 460 fb in tHq at 3000 fb$^{-1}$; already $>2\sigma$ apart at full Run 3). With our decorrelated setup the
same two models give 481 and 459 fb: within one standard deviation even at 3000 fb$^{-1}$. The decorrelation removes the
model dependence that Peter's test exposed.
\end{frame}
""")

    F.append(r"""\begin{frame}{What it means}
\small
\textbf{The trade-off is now measured on both sides.}
\vspace{1mm}

\centering
\begin{tabular}{lcc}\toprule
 & SM-only setup & decorrelated (ours) \\\midrule
expected $Z_{ttH}$ (172 fb$^{-1}$, stat-only) & 5.19$\sigma$ & 4.50$\sigma$ \\
expected tHq limit & 4.0 & 6.3 \\
$\sigma_\mathrm{fid}$ model dependence, $\kappa_t=-1$ truth & $>2\sigma$ at full Run 3 & $<1\sigma$ even at 3000 fb$^{-1}$ \\
\bottomrule\end{tabular}
\vspace{2mm}

\raggedright
Decorrelating the classifier from the CP kinematics costs about 15\% of the ttH significance and about 40\% of the tHq limit,
because the categories can no longer use the kinematic features that separate SM signal best. In exchange, the fiducial
cross sections we quote stay valid whatever the true couplings are: if nature had $\kappa_t=-1$ or a CP-odd admixture,
our numbers would still be right, while the SM-only setup would be biased by more than its statistical error.
\vspace{1mm}

This is also the answer to the conveners: most of our gap to Run 2 / ATLAS in SM sensitivity is the price of a
model-independent fiducial measurement, and it is a deliberate choice.
\vspace{1mm}

\textbf{Still open}: VH $\times3$ fix in the inputs; signal-shape check ($\sigma_\mathrm{eff}$ SM vs CP-odd);
2D likelihood scans instead of Hesse ellipses; the 0.1\% pruning, which removes 28\% of tHq in the main results.
\end{frame}
""")
F.append(r"""\begin{frame}{Summary}
\footnotesize
\begin{itemize}\footnotesize
SUMMARY
\end{itemize}
\end{frame}
\end{document}
""")
tex = "\n".join(F)
notes = json.load(open(os.path.join(OUT, "notes.json"))) if os.path.exists(os.path.join(OUT, "notes.json")) else {}
tex = tex.replace(r"\item OBSERVATIONS", "\n".join(r"\item " + s for s in notes.get("observations", [])))
for key in ("PCGROUPS", "PCALONE", "PCLIMIT", "PCDROP"):
    tex = tex.replace(key, "\n".join(r"\item " + s for s in notes.get(key.lower(), ["(to be filled)"])))
tex = tex.replace("SUMMARY", "\n".join(r"\item " + s for s in notes.get("summary", ["(summary to be filled)"])))
open(os.path.join(OUT, "slides_prune0p001_models.tex"), "w").write(tex)
for _ in range(2):
    p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "slides_prune0p001_models.tex"], cwd=OUT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode:
        print(p.stdout[-3000:]); raise SystemExit("pdflatex failed")
print("wrote", os.path.join(OUT, "slides_prune0p001_models.pdf"))
