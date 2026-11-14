#!/usr/bin/env python3
"""PDF slides of the per-group signal-model plots: one slide per category.

Each slide shows the five group plots made by scripts/plot_signal_by_group.sh (ttH, tHW, tHqLep,
tHqHad fiducial "_in" components and the resonant background) and a table with each group's
expected yield (all eras summed, from the packaged models at the chosen MH) and sigma_eff.

Run from Signal/ after cmsenv, e.g.
  python3 -B scripts/make_signal_slides.py --packages outdir_package_statOnly_partialRun3_DCB \
    --plots outdir_package_statOnly_partialRun3_DCB/plots_by_group --output signal_model_DCB_slides.pdf
Eras and luminosities: commonTools/commonObjects.py (years_to_process, lumiMap), or --years.
Categories: from the CMS-HGG_sigfit_packaged_DCB_<cat>.root files in --packages.
"""
import argparse, glob, json, os, sys

GROUPS = [("ttH", "ttH (in)", ["tth_in"]),
          ("tHW", "tHW (in)", ["tHW_in"]),
          ("tHqLep", "tHq lep (in)", ["tHqLep_in"]),
          ("tHqHad", "tHq had (in)", ["tHqHad_in"]),
          ("resBkg", "Resonant bkg", ["ggh_in", "ggh_out", "vbf_in", "vbf_out", "vh_in", "vh_out", "bbh_in", "bbh_out",
                                       "tth_out", "tHW_out", "tHqLep_out", "tHqHad_out"])]


def yields(run_cfg, pkg_dir, mh):
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.RooMsgService.instance().setGlobalKillBelow(ROOT.RooFit.FATAL)
    lumi = run_cfg["lumi_fb"]
    out = {}
    for cat in run_cfg["categories"]:
        f = ROOT.TFile.Open(os.path.join(pkg_dir, f"CMS-HGG_sigfit_packaged_DCB_{cat}.root"))
        w = f.Get("wsig_13TeV")
        w.var("MH").setVal(mh)
        out[cat] = {}
        for g, _, procs in GROUPS:
            tot = 0.
            for era, l in lumi.items():
                w.var("IntLumi").setVal(1000. * l)
                for p in procs:
                    fn = w.function(f"hggpdfsmrel_{p}_{era}_{cat}_13TeV_normThisLumi")
                    if fn: tot += fn.getVal()
            out[cat][g] = tot
        f.Close()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", default=None, help="comma-separated eras (default: commonObjects.years_to_process)")
    ap.add_argument("--packages", required=True)
    ap.add_argument("--plots", required=True, help="output folder of plot_signal_by_group.sh")
    ap.add_argument("--MH", type=float, default=125.09)
    ap.add_argument("--subtitle", default="DCB + Gaussian · stat-only · 2022preEE – 2024, 172.4 fb⁻¹ · MH = 125.09 GeV")
    ap.add_argument("--output", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.output) and not a.force:
        sys.exit(f"{a.output} exists; use --force")
    from commonObjects import lumiMap, years_to_process
    years = a.years.split(",") if a.years else list(years_to_process)
    order = ["ttH_had", "ttH_lep", "tH_had", "tH_lep", "bkg_had", "bkg_lep"]
    def cat_key(c):
        g, _, i = c.rpartition("_")
        return (order.index(g) if g in order else len(order), c) if i.isdigit() else (order.index(c) if c in order else len(order), c)
    cats = sorted((os.path.basename(f)[len("CMS-HGG_sigfit_packaged_DCB_"):-len(".root")]
                   for f in glob.glob(os.path.join(a.packages, "CMS-HGG_sigfit_packaged_DCB_*.root"))), key=cat_key)
    if not cats:
        sys.exit("no CMS-HGG_sigfit_packaged_DCB_<cat>.root in " + a.packages)
    run_cfg = {"lumi_fb": {y: lumiMap[y] for y in years}, "categories": cats}
    Y = yields(run_cfg, a.packages, a.MH)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    from matplotlib.backends.backend_pdf import PdfPages
    NAVY, CREAM, ORANGE, BLUE, GREY, LIGHT = "#14213D", "#F7F6F2", "#C2621C", "#2F6DB5", "#4A5568", "#EFEBE0"
    plt.rcParams.update({"font.family": "DejaVu Sans"})

    def plot_file(g, cat):
        hits = glob.glob(os.path.join(a.plots, g, "Plots", f"smodel_{cat}_*.png"))
        return hits[0] if hits else None

    def effsig(g, cat):
        try:
            return json.load(open(os.path.join(a.plots, g, "Plots", f"effSigma_{cat}.json")))
        except OSError:
            return {}

    with PdfPages(a.output) as pdf:
        fig = plt.figure(figsize=(13.333, 7.5)); fig.patch.set_facecolor(NAVY)
        fig.text(0.06, 0.82, "ttH / tH → γγ  ·  SIGNAL MODEL", fontsize=16, color="#F2A65A", weight="bold")
        fig.text(0.06, 0.62, "Signal shapes per category", fontsize=44, color="#F4F1EA", weight="bold")
        fig.text(0.06, 0.53, a.subtitle, fontsize=18, color="#C9D3E3")
        lines = ["Groups: ttH, tHW, tHq lep, tHq had = fiducial “in” components only",
                 "Resonant bkg = ggH, VBF, VH, bbH (in + out) + the “out” parts of the four signals",
                 "All eras summed; per-era beamspot widths; low-statistics components use the ttH (in) shape of the same category",
                 "Yields from the packaged models (σ × BR × ε·A × L); σ_eff = narrowest window holding 68.3 % of the shape",
                 f"Files: {os.path.normpath(a.plots)}  ·  record: Signal/Analysis_README.md"]
        for k, l in enumerate(lines):
            fig.text(0.06, 0.38 - k * 0.055, "•  " + l, fontsize=14, color="#F4F1EA")
        pdf.savefig(fig, facecolor=fig.get_facecolor()); plt.close(fig)

        for cat in run_cfg["categories"]:
            fig = plt.figure(figsize=(13.333, 7.5)); fig.patch.set_facecolor(CREAM)
            fig.text(0.03, 0.93, cat, fontsize=28, color=NAVY, weight="bold")
            sig = sum(Y[cat][g] for g in ("ttH", "tHW", "tHqLep", "tHqHad"))
            fig.text(0.03, 0.885, f"Signal (in) yield {sig:.2f}   ·   resonant bkg {Y[cat]['resBkg']:.2f}   ·   all eras, MH = {a.MH} GeV",
                     fontsize=13, color=ORANGE, weight="bold")
            boxes = [(0.01, 0.46), (0.25, 0.46), (0.49, 0.46), (0.01, 0.04), (0.25, 0.04)]
            for (g, label, _), (x, y) in zip(GROUPS, boxes):
                ax = fig.add_axes([x, y, 0.235, 0.41]); ax.axis("off")
                pf = plot_file(g, cat)
                if pf: ax.imshow(mpimg.imread(pf))
                else: ax.text(0.5, 0.5, "no plot", ha="center")
            # table
            x0, ty = 0.75, 0.80
            fig.text(x0, ty, "GROUP", fontsize=11, color=GREY, weight="bold")
            fig.text(0.885, ty, "Yield", fontsize=11, color=GREY, weight="bold", ha="right")
            fig.text(0.975, ty, "σ_eff", fontsize=11, color=GREY, weight="bold", ha="right")
            for k, (g, label, _) in enumerate(GROUPS):
                yy = ty - 0.045 * (k + 1)
                es = effsig(g, cat).get("combined")
                col = BLUE if g != "resBkg" else NAVY
                fig.text(x0, yy, label, fontsize=12, color=col)
                fig.text(0.885, yy, f"{Y[cat][g]:.3f}", fontsize=12, color=col, ha="right")
                fig.text(0.975, yy, f"{es:.2f}" if es else "-", fontsize=12, color=col, ha="right")
            nulls = [g for g, _, _ in GROUPS if any(v is None for v in effsig(g, cat).values())]
            note = ("σ_eff in GeV. Some eras dropped (zero/negative yield) for: " + ", ".join(nulls)) if nulls else "σ_eff in GeV."
            fig.text(x0, ty - 0.045 * 7, note, fontsize=10, color=GREY, wrap=True)
            pdf.savefig(fig, facecolor=fig.get_facecolor()); plt.close(fig)

        # summary
        fig = plt.figure(figsize=(13.333, 7.5)); fig.patch.set_facecolor(CREAM)
        fig.text(0.04, 0.92, "Summary: expected yield / σ_eff (GeV) per category", fontsize=24, color=NAVY, weight="bold")
        xs = [0.05, 0.30, 0.43, 0.56, 0.69, 0.82]
        heads = ["Category"] + [l for _, l, _ in GROUPS]
        for x, h in zip(xs, heads):
            fig.text(x, 0.85, h, fontsize=11, color=GREY, weight="bold")
        for k, cat in enumerate(run_cfg["categories"]):
            y = 0.85 - 0.045 * (k + 1)
            if k % 2 == 0:
                fig.patches.append(plt.Rectangle((0.04, y - 0.012), 0.92, 0.04, transform=fig.transFigure, color=LIGHT, zorder=0))
            fig.text(xs[0], y, cat, fontsize=11, color=NAVY)
            for x, (g, _, _) in zip(xs[1:], GROUPS):
                es = effsig(g, cat).get("combined")
                fig.text(x, y, f"{Y[cat][g]:.3f} / {es:.2f}" if es else f"{Y[cat][g]:.3f} / -", fontsize=11, color=NAVY)
        pdf.savefig(fig, facecolor=fig.get_facecolor()); plt.close(fig)
    print("written", a.output)


if __name__ == "__main__":
    main()
