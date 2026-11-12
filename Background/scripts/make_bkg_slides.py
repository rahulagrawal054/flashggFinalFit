#!/usr/bin/env python3
"""Make a PDF slide deck of the background multipdf fits: one slide per category.

Each category slide shows the multipdf plot, sideband event counts, fitted and predicted
background, and every envelope function with its GOF p-value and Delta(2NLL+c).
A title slide and a summary table are added. Only sideband counts and model predictions
are shown; observed counts in the blinded window are never used.

Run from Background/ inside the CMSSW environment, e.g. (defaults = the 2022-2024 v2 run):

  python3 -B scripts/make_bkg_slides.py \
    --outdir outdir_tth_th_10Nov_v2 \
    --log logs/run_10Nov_v2/ftest_log_20261112_065824.log \
    --log-previous logs/run_10Nov/ftest_log_20261111_213243.log \
    --data-tree ../Trees2WS/inputs_10Nov/Data/allData.root \
    --output background_model_v2_slides.pdf

Requires PyROOT, uproot, numpy and matplotlib. The output file is not overwritten unless --force.
"""
import argparse
import os
import re
import sys

import numpy as np

MGG_LOW, MGG_HIGH, BLIND_LOW, BLIND_HIGH, NBINS = 100, 180, 120, 130, 320


def parse_envelope(log_text):
    """Category index -> {function: (GOF p, 2NLL+c)} from 'Adding to Envelope' lines (last entry wins)."""
    env = {}
    for m in re.finditer(r"Adding to Envelope env_pdf_(\d+)_13TeV_(\w+) ([\d.e+-]+) 2xNLL \+ c is ([\d.e+-]+)", log_text):
        env.setdefault(int(m.group(1)), {})[m.group(2)] = (float(m.group(3)), float(m.group(4)))
    return env


def collect(args):
    import ROOT
    import uproot
    ROOT.gROOT.SetBatch(True)
    ROOT.RooMsgService.instance().setGlobalKillBelow(ROOT.RooFit.FATAL)

    log = open(args.log).read()
    env = parse_envelope(log)
    best = {int(m.group(1)): m.group(2) for m in re.finditer(r"Best Fit Pdf = \d+, env_pdf_(\d+)_13TeV_(\w+)", log)}
    env_prev = parse_envelope(open(args.log_previous).read()) if args.log_previous else {}
    cats = re.search(r"--> Categories: (\S+)", log)
    if not cats:
        sys.exit("Could not find the category list in the log")
    cats = cats.group(1).split(",")

    tree = uproot.open(args.data_tree)["DiphotonTree"]
    centres = np.linspace(MGG_LOW + 0.125, MGG_HIGH - 0.125, NBINS)
    sb_bin = (centres < BLIND_LOW) | (centres > BLIND_HIGH)
    info = {}
    for i, cat in enumerate(cats):
        f = ROOT.TFile.Open(os.path.join(args.outdir, f"CMS-HGG_multipdf_{cat}.root"))
        w = f.Get("multipdf")
        mp = w.pdf(f"CMS_hgg_{cat}_13TeV_bkgshape")
        names = [mp.getPdf(j).GetName().split("13TeV_")[1] for j in range(mp.getNumPdfs())]
        norm = w.var(f"CMS_hgg_{cat}_13TeV_bkgshape_norm").getVal()
        f.Close()
        m = tree[f"Data_13TeV_{cat}"]["CMS_hgg_mass"].array(library="np")
        lo = int(((m >= MGG_LOW) & (m < BLIND_LOW)).sum())
        hi = int(((m > BLIND_HIGH) & (m <= MGG_HIGH)).sum())
        h, _ = np.histogram(m[(m < BLIND_LOW) | (m > BLIND_HIGH)], bins=NBINS, range=(MGG_LOW, MGG_HIGH))
        e = env.get(i, {})
        info[cat] = dict(names=names, best=best.get(i), norm=norm, lo=lo, hi=hi, sb=lo + hi,
                         nz=int((h[sb_bin] > 0).sum()), low5=int((h[sb_bin] < 5).sum()),
                         env=[(n,) + e[n] for n in names if n in e],
                         prev=sorted(env_prev.get(i, {}).keys()))
    return info


def draw(info, args):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    from matplotlib.backends.backend_pdf import PdfPages

    NAVY, CREAM, ORANGE, BLUE, GREY, LIGHT = "#14213D", "#F7F6F2", "#C2621C", "#2F6DB5", "#4A5568", "#EFEBE0"
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    plot_dir = os.path.join(args.outdir, "bkgfTest-Data")
    nsb_bins = 4 * ((MGG_HIGH - MGG_LOW) - (BLIND_HIGH - BLIND_LOW))

    def page(bg=CREAM):
        fig = plt.figure(figsize=(13.333, 7.5))
        fig.patch.set_facecolor(bg)
        return fig

    def footer(fig, text, color=GREY):
        fig.text(0.04, 0.03, text, fontsize=9, color=color, ha="left", va="bottom")

    with PdfPages(args.output) as pdf:
        # title
        fig = page(NAVY)
        fig.text(0.06, 0.82, "ttH / tH → γγ  ·  BACKGROUND MODEL", fontsize=16, color="#F2A65A", weight="bold")
        fig.text(0.06, 0.62, "Multipdf fits per category", fontsize=44, color="#F4F1EA", weight="bold")
        fig.text(0.06, 0.53, args.subtitle, fontsize=18, color="#C9D3E3")
        lines = [f"Fit range: sidebands {MGG_LOW}–{BLIND_LOW} and {BLIND_HIGH}–{MGG_HIGH} GeV (blind window {BLIND_LOW}–{BLIND_HIGH} GeV excluded)",
                 "Envelope admission: order test (p < 0.10) and GOF p > 0.01 from 500 toys",
                 "Starting function: lowest 2·NLL + (number of free parameters)",
                 f"Pred. {BLIND_LOW}–{BLIND_HIGH} GeV = fitted N({MGG_LOW}–{MGG_HIGH}) − N(sidebands), before the Combine fit",
                 f"Output: Background/{os.path.normpath(args.outdir)}/  ·  details: Background/GOF_CHANGES.md"]
        for k, l in enumerate(lines):
            fig.text(0.06, 0.38 - k * 0.055, "•  " + l, fontsize=14, color="#F4F1EA")
        footer(fig, f"Data: {args.data_tree}  ·  log: {args.log}", "#C9D3E3")
        pdf.savefig(fig, facecolor=fig.get_facecolor())
        plt.close(fig)

        # one slide per category
        for cat, v in info.items():
            fig = page()
            fig.text(0.04, 0.92, cat, fontsize=30, color=NAVY, weight="bold")
            fig.text(0.04, 0.875, f"Starting function: {v['best']}   ·   {len(v['names'])} functions in the envelope",
                     fontsize=14, color=ORANGE, weight="bold")
            ax = fig.add_axes([0.02, 0.07, 0.50, 0.78])
            ax.imshow(mpimg.imread(os.path.join(plot_dir, f"multipdf_{cat}.png")))
            ax.axis("off")

            sb, nfull = v["sb"], v["norm"]
            rows = [("Sideband events", f"{sb:,}"),
                    (f"   {MGG_LOW}–{BLIND_LOW} / {BLIND_HIGH}–{MGG_HIGH} GeV", f"{v['lo']:,} / {v['hi']:,}"),
                    ("Non-empty sideband bins", f"{v['nz']} of {nsb_bins}"),
                    ("Sideband bins with < 5 events", f"{v['low5']}"),
                    (f"Fitted N({MGG_LOW}–{MGG_HIGH} GeV)", f"{nfull:,.1f}"),
                    ("Sideband fraction r_SB", f"{sb / nfull:.3f}" if nfull > 0 else "-"),
                    (f"Pred. background {BLIND_LOW}–{BLIND_HIGH} GeV", f"{nfull - sb:,.1f}")]
            x0, y = 0.55, 0.80
            fig.text(x0, y + 0.02, "KEY NUMBERS", fontsize=12, color=ORANGE, weight="bold")
            for k, (lab, val) in enumerate(rows):
                yy = y - 0.035 - k * 0.036
                fig.text(x0, yy, lab, fontsize=12, color=GREY)
                fig.text(0.96, yy, val, fontsize=12, color=NAVY, weight="bold", ha="right")

            ty = y - 0.035 - len(rows) * 0.036 - 0.05
            fig.text(x0, ty, "ENVELOPE FUNCTIONS", fontsize=12, color=ORANGE, weight="bold")
            nll_min = min(n for _, _, n in v["env"]) if v["env"] else 0.
            hy = ty - 0.04
            fig.text(x0, hy, "Function", fontsize=11, color=GREY, weight="bold")
            fig.text(0.80, hy, "GOF p", fontsize=11, color=GREY, weight="bold", ha="right")
            fig.text(0.96, hy, "Δ(2NLL+c)", fontsize=11, color=GREY, weight="bold", ha="right")
            for k, (name, p, nll) in enumerate(v["env"]):
                yy = hy - 0.033 * (k + 1)
                is_best = name == v["best"]
                col = BLUE if is_best else NAVY
                fig.text(x0, yy, name + ("  (start)" if is_best else ""), fontsize=11, color=col,
                         weight="bold" if is_best else "normal")
                fig.text(0.80, yy, f"{p:.3f}", fontsize=11, color=col, ha="right")
                fig.text(0.96, yy, f"{nll - nll_min:.1f}", fontsize=11, color=col, ha="right")
            if nll_min > 1e5:
                fig.text(x0, hy - 0.033 * (len(v["env"]) + 1) - 0.01,
                         "Δ(2NLL+c) rounded to ±10: the log prints 2NLL ≈ %.4g with 6 digits" % nll_min,
                         fontsize=10, color=GREY, style="italic")

            if v["prev"]:
                removed = sorted(set(v["prev"]) - set(v["names"]))
                added = sorted(set(v["names"]) - set(v["prev"]))
                parts = ([", ".join(removed) + " removed"] if removed else []) + ([", ".join(added) + " added"] if added else [])
                change = "vs previous run: " + ("; ".join(parts) if parts else "envelope unchanged")
            else:
                change = "no previous run given"
            footer(fig, f"{change}   ·   GOF: 500 toys, sideband χ²/ndof   ·   Δ(2NLL+c) relative to the lowest in the envelope\n"
                        f"Background/{os.path.normpath(args.outdir)}/CMS-HGG_multipdf_{cat}.root")
            pdf.savefig(fig, facecolor=fig.get_facecolor())
            plt.close(fig)

        # summary
        fig = page()
        fig.text(0.04, 0.92, "Summary of all categories", fontsize=28, color=NAVY, weight="bold")
        cols = [("Category", 0.05, "left"), ("Sideband ev.", 0.32, "right"), ("PDFs", 0.40, "right"), ("Start", 0.43, "left"),
                (f"Pred. {BLIND_LOW}–{BLIND_HIGH}", 0.62, "right"), ("GOF p range", 0.80, "right"), ("vs previous", 0.83, "left")]
        y0 = 0.84
        for name, x, ha in cols:
            fig.text(x, y0, name, fontsize=12, color=GREY, weight="bold", ha=ha)
        total, total_prev = 0, 0
        for k, (cat, v) in enumerate(info.items()):
            y = y0 - 0.045 * (k + 1)
            if k % 2 == 0:
                fig.patches.append(plt.Rectangle((0.04, y - 0.012), 0.92, 0.04, transform=fig.transFigure, color=LIGHT, zorder=0))
            ps = [p for _, p, _ in v["env"]]
            removed = sorted(set(v["prev"]) - set(v["names"])) if v["prev"] else []
            total += len(v["names"])
            total_prev += len(v["prev"])
            vals = [cat, f"{v['sb']:,}", str(len(v["names"])), v["best"], f"{v['norm'] - v['sb']:,.1f}",
                    f"{min(ps):.2f}–{max(ps):.2f}" if ps else "-",
                    ("−" + ",".join(removed)) if removed else ("same" if v["prev"] else "-")]
            for (name, x, ha), val in zip(cols, vals):
                fig.text(x, y, val, fontsize=12, color=NAVY, ha=ha)
        prev_txt = f" (previous run: {total_prev})" if total_prev else ""
        footer(fig, f"Total {total} functions{prev_txt}. Observed {BLIND_LOW}–{BLIND_HIGH} GeV counts are not used.")
        pdf.savefig(fig, facecolor=fig.get_facecolor())
        plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--outdir", default="outdir_tth_th_10Nov_v2", help="fTest output folder with CMS-HGG_multipdf_<cat>.root and bkgfTest-Data/")
    p.add_argument("--log", default="logs/run_10Nov_v2/ftest_log_20261112_065824.log", help="fTest wrapper log of that run")
    p.add_argument("--log-previous", default="logs/run_10Nov/ftest_log_20261111_213243.log",
                   help="optional log of a previous run to list envelope changes ('' to skip)")
    p.add_argument("--data-tree", default="../Trees2WS/inputs_10Nov/Data/allData.root", help="data input tree file (sideband counts)")
    p.add_argument("--subtitle", default="2022preEE – 2024, 172.4 fb⁻¹, 13.6 TeV  ·  fTest v2 (sideband χ², 500-toy GOF)")
    p.add_argument("--output", default="background_model_v2_slides.pdf")
    p.add_argument("--force", action="store_true", help="overwrite an existing output file")
    args = p.parse_args()
    if os.path.exists(args.output) and not args.force:
        sys.exit(f"{args.output} exists; use --force to overwrite")
    info = collect(args)
    draw(info, args)
    print("written", args.output)


if __name__ == "__main__":
    main()
