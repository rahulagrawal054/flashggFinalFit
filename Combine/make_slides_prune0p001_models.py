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
# ---------------- ATLAS comparison (arXiv:2607.27708 and arXiv:2606.04855) ----------------
g2i, g2f = R["ttH_tH-inclusive"], R["ttH_tH-fiducial"]
CORR = json.load(open(os.path.join(OUT, "correlations.json")))   # rho(r_ttH, tH POI) from fit_mdf of the singles fits
F.append(r"""\begin{frame}{ATLAS: POI definition and Run 3 $H\to\gamma\gamma$ result}
\scriptsize
\textbf{[1] arXiv:2607.27708} (the reference in the conveners' mail): tH in $H\to\tau\tau$ (Run 2, 140 fb$^{-1}$) + combination with bb, multilepton, $\gamma\gamma$ (Run 2 + Run 3).
\begin{itemize}\scriptsize
\item Signal \textbf{tH = tHq + tWH}, one POI $\mu_{tH}$; tWH generated with the \textbf{DR2 scheme} to remove the overlap with ttH (tWH belongs to tH, not to ttH).
\item Main result with $\mu_{ttH}$ fixed to SM: $\mu_{tH}=3.3^{+1.7}_{-1.5}$, 2.3$\sigma$ obs.\ (0.8 exp.), limit 6.1 (2.7 exp.). With $\mu_{ttH}$ floating: $\mu_{ttH}=0.97$, tH result unchanged ($\gamma\gamma$ ttH categories constrain ttH).
\end{itemize}
\textbf{[7] arXiv:2606.04855}: ATLAS ttH + tH, $H\to\gamma\gamma$, \textbf{164 fb$^{-1}$ at 13.6 TeV} (almost our data set).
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
\item CMS Run 2 (HIG-19-013) and ATLAS Run 3 $\gamma\gamma$ both use $\mu_{ttH}$ (ttH) and $\mu_{tH}$ (tHq + tWH; tWH in DR2 belongs to tH) = our grouping (2).
\item ttH+tHW is motivated by the ttH--tWH interference at NLO, but neither experiment does it. Proposal: grouping (2) as the \textbf{main} result, ttH+tHW as an additional result.
\item For combinations ATLAS fixes $\mu_{ttH}$ to SM and fits $\mu_{tH}$ only: we have both configurations (tH POI with ttH fixed or floating).
\item Cost of grouping (2): $Z_{ttH}$ 4.12 vs 4.79$\sigma$ (inclusive), since tHW lands in our ttH categories. ATLAS reduces this with a dedicated \textbf{tWH-enriched class}: correlation $-28\%$ vs our $-45\%$.
\end{enumerate}
\textbf{Sensitivity}
\begin{enumerate}\setcounter{enumi}{4}\footnotesize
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
F.append(r"""\begin{frame}{Summary}
\begin{itemize}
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
