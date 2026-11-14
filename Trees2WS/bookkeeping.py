#!/usr/bin/env python3
"""Category bookkeeping of the Trees2WS inputs and outputs: numbers, checks and plots in one go.

  python3 -B bookkeeping.py --inputDir inputs_10Nov --outputDir bookkeeping_10Nov

Reads, for every <sample>_<era>/ folder in --inputDir, the input tree file and the
ws_*_incl / ws_*_in / ws_*_out workspaces, plus Data/*.root (input trees) and Data/ws/*.root.
Writes to --outputDir (--replot: remake the PDF and plots from bookkeeping.csv only):
  bookkeeping.pdf   summary table, consistency checks, negative yields, plots
  bookkeeping.csv   every number: one row per category / sample / era / version (and the data)
  plots/*.png       the plots as separate images
Expected yield = sum of weights x luminosity (commonTools/commonObjects.py lumiMap) x XS x BR (below).
Checks per category: input tree = inclusive workspace and inclusive = in + out (events and sum of
weights) for every sample and era; data input tree = data workspace.
Run after cmsenv and source setup.sh.

Examples:
  python3 -B bookkeeping.py --inputDir inputs_10Nov --outputDir bookkeeping_10Nov --force    # redo everything (~16 min)
  python3 -B bookkeeping.py --inputDir inputs_10Nov --outputDir bookkeeping_10Nov --replot   # PDF + plots from the CSV (~10 s)
  python3 -B bookkeeping.py --inputDir inputs_10Nov --outputDir bk_2024 --eras 2024          # one era only
"""
import argparse, csv, json, math, re, subprocess, sys
from collections import OrderedDict as od
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "commonTools"))
from commonObjects import lumiMap  # noqa: E402

ERAS = ["2022preEE", "2022postEE", "2023preBPix", "2023postBPix", "2024"]
BR_GG = 0.00227
# sample folder prefix -> (dataset prefix, XS x BR in fb, colour)
SAMPLES = od([
    ("ttH",     ("tth",    570.0 * BR_GG,                     "#4477AA")),
    ("tHqLep",  ("tHqLep", 83.26 * 0.3258 * BR_GG,            "#66CCEE")),
    ("tHqHad",  ("tHqHad", 83.26 * (1 - 0.3258) * BR_GG,      "#228833")),
    ("tHW",     ("tHW",    17.2 * BR_GG,                      "#AA3377")),
    ("GluGluH", ("ggh",    52.23e3 * BR_GG,                   "#EE6677")),
    ("VBFH",    ("vbf",    4.078e3 * BR_GG,                   "#CCBB44")),
    ("VH",      ("vh",     2.4009e3 * BR_GG,                  "#BBBBBB")),
    ("bbH",     ("bbh",    526.9 * BR_GG,                     "#555555")),
])
TOP_TH = {"ttH": "ttH", "tHqLep": "tH", "tHqHad": "tH", "tHW": "tH"}
VERSIONS = ["input", "incl", "in", "out"]
REGIONS = [("below", "m < 100"), ("lower", "100-120"), ("blind", "120-130"),
           ("upper", "130-180"), ("above", "m > 180"), ("invalid", "nonfinite")]


# ---------------------------------------------------------------- reading
def regions_np(mass, weight):
    fin = np.isfinite(mass)
    sel = {"invalid": ~fin,
           "below": fin & (mass < 100), "above": fin & (mass > 180),
           "lower": fin & (mass >= 100) & (mass < 120), "blind": fin & (mass >= 120) & (mass <= 130),
           "upper": fin & (mass > 130) & (mass <= 180)}
    return {k: [int(s.sum()), math.fsum(weight[s])] for k, s in sel.items()}


def read_trees(path, names, data):
    """Input tree file: {category: {events, weight[, regions]}} (uproot, no ROOT)."""
    import uproot
    out = {}
    with uproot.open(path) as f:
        for cat, candidates in names.items():
            tree = None
            for n in candidates:
                try:
                    tree = f[n]
                    break
                except KeyError:
                    continue
            if tree is None:
                raise RuntimeError("%s: missing tree %s" % (path, " / ".join(candidates)))
            w = tree["weight"].array(library="np").astype(np.float64)
            if not np.all(np.isfinite(w)):
                raise RuntimeError("%s: nonfinite weight in %s" % (path, candidates[0]))
            r = {"events": int(tree.num_entries), "weight": math.fsum(w)}
            if data:
                r["regions"] = regions_np(tree["CMS_hgg_mass"].array(library="np").astype(np.float64), w)
            out[cat] = r
    return out


def ws_worker(request):
    """Runs in a subprocess (ROOT memory is released on exit)."""
    import ROOT
    ROOT.gROOT.SetBatch(True)
    f = ROOT.TFile.Open(request["path"], "READ")
    if not f or f.IsZombie():
        raise RuntimeError("cannot open " + request["path"])
    w = f.Get("tagsDumper/cms_hgg_13TeV")
    if not w:
        raise RuntimeError(request["path"] + ": missing tagsDumper/cms_hgg_13TeV")
    out = {}
    for cat, name in request["names"].items():
        d = w.data(name)
        if not d or d.ClassName() != "RooDataSet":
            raise RuntimeError("%s: missing RooDataSet %s" % (request["path"], name))
        r = {"events": int(d.numEntries()), "weight": float(d.sumEntries())}
        if request["data"]:
            cuts = {"below": "CMS_hgg_mass<100", "lower": "CMS_hgg_mass>=100&&CMS_hgg_mass<120",
                    "blind": "CMS_hgg_mass>=120&&CMS_hgg_mass<=130",
                    "upper": "CMS_hgg_mass>130&&CMS_hgg_mass<=180", "above": "CMS_hgg_mass>180"}
            reg = {k: [int(d.reduce(ROOT.RooFit.Cut(c)).numEntries()), float(d.sumEntries(c))]
                   for k, c in cuts.items()}
            reg["invalid"] = [r["events"] - sum(v[0] for v in reg.values()), 0.0]
            r["regions"] = reg
        out[cat] = r
    f.Close()
    return out


def read_ws(path, names, data):
    req = {"path": str(path), "names": names, "data": data}
    p = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--ws-worker", json.dumps(req)],
                       capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError("%s: worker failed\n%s" % (path, p.stderr.strip()[-2000:]))
    for line in p.stdout.splitlines():
        if line.startswith("BOOKKEEPING_JSON "):
            return json.loads(line[len("BOOKKEEPING_JSON "):])
    raise RuntimeError("no worker result for %s" % path)


def unique(directory, pattern):
    files = sorted(directory.glob(pattern))
    if len(files) != 1:
        raise RuntimeError("expected one %s/%s, found %d" % (directory, pattern, len(files)))
    return files[0]


def discover_categories(path):
    import uproot
    with uproot.open(path) as f:
        names = {k.split(";")[0] for k in f["DiphotonTree"].keys()}
    cats = sorted(n[len("Data_13TeV_"):] for n in names if n.startswith("Data_13TeV_") and "sigma" not in n)
    if not cats:
        raise RuntimeError("no Data_13TeV_<category> trees in " + str(path))
    return cats


def cat_key(c):
    order = ["ttH_had", "ttH_lep", "tH_had", "tH_lep", "bkg_had", "bkg_lep"]
    m = re.fullmatch(r"(.+?)_(\d+)", c)
    g, i = (m.group(1), int(m.group(2))) if m else (c, 0)
    return (order.index(g) if g in order else len(order), g, i)


def same(a, b):
    return a["events"] == b["events"] and math.isclose(a["weight"], b["weight"], rel_tol=1e-9, abs_tol=1e-12)


# ---------------------------------------------------------------- plots
def summary_rows(cats, mc, data):
    rows = []
    for c in cats:
        y = {v: sum(r["yield"] for r in mc if r["category"] == c and r["version"] == v) for v in ("incl", "in", "out")}
        grp = {"ttH": 0.0, "tH": 0.0, "other": 0.0}
        for r in mc:
            if r["category"] == c and r["version"] == "incl":
                grp[TOP_TH.get(r["sample"], "other")] += r["yield"]
        reg = data[c]["input"]["regions"]
        rows.append(dict(category=c, incl=y["incl"], fin=y["in"], out=y["out"],
                         ttH=grp["ttH"], tH=grp["tH"], other=grp["other"],
                         sb=reg["lower"][0] + reg["upper"][0], blind=reg["blind"][0]))
    return rows


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def page_table(pdf, plt, title, header, rows, note="", fontsize=8, col_widths=None):
    fig = plt.figure(figsize=(11.7, 8.3))
    fig.text(0.04, 0.95, title, fontsize=15, weight="bold")
    if note:
        fig.text(0.04, 0.905, note, fontsize=9, va="top", wrap=True)
    ax = fig.add_axes([0.03, 0.04, 0.94, 0.80])
    ax.axis("off")
    if rows:
        t = ax.table(cellText=rows, colLabels=header, loc="upper center", cellLoc="right", colLoc="center",
                     colWidths=col_widths)
        t.auto_set_font_size(False)
        t.set_fontsize(fontsize)
        t.scale(1, 1.25)
        for (r, _), cell in t.get_celld().items():
            if r == 0:
                cell.set_facecolor("#DDDDDD")
                cell.set_text_props(weight="bold")
    pdf.savefig(fig)
    plt.close(fig)


def make_report(outdir, cats, mc, data, checks, negatives, input_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    plotdir = outdir / "plots"
    plotdir.mkdir(parents=True, exist_ok=True)
    rows = summary_rows(cats, mc, data)
    n = len(cats)
    y = np.arange(n)
    lumi_txt = ", ".join("%s %.3f" % (e, lumiMap[e]) for e in ERAS) + "  (total %.3f fb$^{-1}$)" % sum(lumiMap[e] for e in ERAS)

    def save(fig, name):
        fig.savefig(plotdir / (name + ".png"), dpi=150, bbox_inches="tight")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

    with PdfPages(outdir / "bookkeeping.pdf") as pdf:
        # 1. summary table
        tot = {k: sum(r[k] for r in rows) for k in ("incl", "fin", "out", "ttH", "tH", "other", "sb", "blind")}
        body = [[r["category"], "%.3f" % r["incl"], "%.3f" % r["fin"], "%.3f" % r["out"], "%.1f" % pct(r["fin"], r["incl"]),
                 "%.1f" % pct(r["ttH"], r["incl"]), "%.1f" % pct(r["tH"], r["incl"]), "%.1f" % pct(r["other"], r["incl"]),
                 "{:,}".format(r["sb"]), "{:,}".format(r["blind"])] for r in rows]
        body.append(["all", "%.3f" % tot["incl"], "%.3f" % tot["fin"], "%.3f" % tot["out"], "%.1f" % pct(tot["fin"], tot["incl"]),
                     "%.1f" % pct(tot["ttH"], tot["incl"]), "%.1f" % pct(tot["tH"], tot["incl"]),
                     "%.1f" % pct(tot["other"], tot["incl"]), "{:,}".format(tot["sb"]), "{:,}".format(tot["blind"])])
        npass = sum(c[3] for c in checks)
        page_table(pdf, plt, "Category bookkeeping — " + input_dir.name,
                   ["Category", "MC incl", "MC in", "MC out", "in %", "ttH %", "tH %", "other H %",
                    "Data sidebands", "Data 120–130"], body,
                   note="Expected MC events, all eras summed. ttH = ttH; tH = tHq (lep+had) + tHW; other H = ggH, VBF, VH, bbH. "
                        "Data sidebands = 100–120 and 130–180 GeV (input trees).\n"
                        "Luminosity [fb$^{-1}$]: " + lumi_txt + "\n"
                        "Consistency checks: %d of %d PASS.   Negative MC contributions (incl/in/out): %d." % (npass, len(checks), len(negatives)))

        # 2. checks and negative yields
        bad = [[c[0], c[1], c[2], "DIFFERENCE"] for c in checks if not c[3]]
        page_table(pdf, plt, "Consistency checks",
                   ["Sample / era", "Category", "Check", "Result"], bad[:40],
                   note="%d checks: input tree = inclusive workspace and inclusive = in + out for every sample, era and "
                        "category (events and sum of weights), data input tree = data workspace.\n%s"
                        % (len(checks), "All PASS." if not bad else "%d DIFFERENCE (first 40 listed)." % len(bad)))
        neg = sorted(negatives, key=lambda r: r["yield"])
        for start in range(0, max(len(neg), 1), 40):
            chunk = neg[start:start + 40]
            page_table(pdf, plt, "Negative MC contributions" + (" (cont.)" if start else ""),
                       ["Category", "Sample", "Era", "Version", "Events", "Σ weight", "Yield"],
                       [[r["category"], r["sample"], r["era"], r["version"], "{:,}".format(r["events"]),
                         "%.3e" % r["weight"], "%.3e" % r["yield"]] for r in chunk],
                       note="" if start else "%d negative expected yields (from negative generator weights), "
                                             "most negative first; largest %.3g events." % (len(neg), neg[0]["yield"] if neg else 0),
                       fontsize=7)

        # 3. composition
        fig, ax = plt.subplots(figsize=(11, 0.45 * n + 2))
        left = np.zeros(n)
        for s, (_, _, col) in SAMPLES.items():
            v = np.array([pct(sum(r["yield"] for r in mc if r["category"] == c and r["sample"] == s and r["version"] == "incl"),
                              next(x["incl"] for x in rows if x["category"] == c)) for c in cats])
            v = np.nan_to_num(v)
            ax.barh(y, v, left=left, color=col, label=s, height=0.75)
            left += np.maximum(v, 0)
        for i, r in enumerate(rows):
            ax.text(101, i, "%.2f" % r["incl"], va="center", fontsize=8)
        ax.set_yticks(y, cats)
        ax.invert_yaxis()
        ax.set_xlim(0, 112)
        ax.set_xlabel("Share of the expected Higgs events in the category (%)  —  right: total expected events")
        ax.set_title("Process composition per category (inclusive MC, all eras)")
        ax.legend(ncol=8, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.08 - 0.3 / n), frameon=False)
        save(fig, "composition")

        # 4. expected yields stacked by process
        fig, ax = plt.subplots(figsize=(11, 0.45 * n + 2))
        left = np.zeros(n)
        for s, (_, _, col) in SAMPLES.items():
            v = np.array([max(sum(r["yield"] for r in mc if r["category"] == c and r["sample"] == s and r["version"] == "incl"), 0)
                          for c in cats])
            ax.barh(y, v, left=left, color=col, label=s, height=0.75)
            left += v
        ax.set_xscale("log")
        ax.set_xlim(max(min(left[left > 0]) * 0.3, 1e-3), max(left) * 2)
        ax.set_yticks(y, cats)
        ax.invert_yaxis()
        ax.set_xlabel("Expected events (stacked; negative contributions not drawn)")
        ax.set_title("Expected Higgs events per category and process (inclusive MC, all eras)")
        ax.grid(axis="x", which="both", alpha=0.2)
        ax.legend(ncol=8, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.08 - 0.3 / n), frameon=False)
        save(fig, "yields")

        # 5. fiducial in-fraction heatmap
        mat = np.array([[pct(sum(r["yield"] for r in mc if r["category"] == c and r["sample"] == s and r["version"] == "in"),
                             sum(r["yield"] for r in mc if r["category"] == c and r["sample"] == s and r["version"] == "incl"))
                         for s in SAMPLES] for c in cats])
        fig, ax = plt.subplots(figsize=(10, 0.4 * n + 2))
        im = ax.imshow(np.clip(mat, 0, 100), cmap="viridis", vmin=0, vmax=100, aspect="auto")
        for i in range(n):
            for j in range(len(SAMPLES)):
                ax.text(j, i, "—" if not np.isfinite(mat[i, j]) else "%.0f" % mat[i, j], ha="center", va="center",
                        fontsize=7, color="white" if (np.isfinite(mat[i, j]) and mat[i, j] < 60) else "black")
        ax.set_xticks(range(len(SAMPLES)), list(SAMPLES))
        ax.set_yticks(y, cats)
        fig.colorbar(im, ax=ax, label="in / inclusive expected yield (%)")
        ax.set_title("Fiducial (in) fraction per category and process  (— = no expected events)")
        save(fig, "fiducial_fraction")

        # 6. era consistency: yield per fb^-1 relative to the all-era value
        fig, ax = plt.subplots(figsize=(11, 5.5))
        allera = np.array([r["incl"] / sum(lumiMap[e] for e in ERAS) for r in rows])
        markers = ["o", "s", "^", "v", "D"]
        for k, e in enumerate(ERAS):
            v = np.array([sum(r["yield"] for r in mc if r["category"] == c and r["era"] == e and r["version"] == "incl")
                          / lumiMap[e] for c in cats])
            ax.plot(np.arange(n) + (k - 2) * 0.1, np.where(allera > 0, v / allera, np.nan), markers[k], label=e, ms=6)
        ax.axhline(1, color="grey", lw=0.8)
        ax.set_xticks(range(n), cats, rotation=55, ha="right")
        ax.set_ylabel("(yield / lumi) per era  ÷  (yield / lumi) all eras")
        ax.set_title("Era consistency of the expected yield per fb$^{-1}$ (inclusive MC, all processes)")
        ax.grid(alpha=0.25)
        ax.legend(ncol=5, fontsize=9)
        save(fig, "era_consistency")

        # 7. negative yields: category x process, per version
        samples = list(SAMPLES)
        fig, axes = plt.subplots(1, 3, figsize=(16, 0.42 * n + 2.5), sharey=True)
        for ax, (ver, lab) in zip(axes, [("incl", "inclusive"), ("in", "in (fiducial)"), ("out", "out")]):
            tot_neg = np.zeros((n, len(samples)))
            cnt = np.zeros((n, len(samples)), dtype=int)
            for r in negatives:
                if r["version"] == ver:
                    i, j = cats.index(r["category"]), samples.index(r["sample"])
                    tot_neg[i, j] += r["yield"]
                    cnt[i, j] += 1
            shown = np.where(cnt > 0, -tot_neg, np.nan)
            im = ax.imshow(shown, cmap="Reds", aspect="auto", norm=matplotlib.colors.LogNorm(vmin=1e-6, vmax=2e-2))
            for i in range(n):
                for j in range(len(samples)):
                    if cnt[i, j]:
                        ax.text(j, i, "%.0e\n(%d)" % (tot_neg[i, j], cnt[i, j]), ha="center", va="center", fontsize=6)
            ax.set_xticks(range(len(samples)), samples, rotation=45, ha="right")
            ax.set_title("%s: %d negative" % (lab, int(cnt.sum())))
            ax.set_xticks(np.arange(-0.5, len(samples)), minor=True)
            ax.set_yticks(np.arange(-0.5, n), minor=True)
            ax.grid(which="minor", color="#DDDDDD", lw=0.5)
            ax.tick_params(which="minor", length=0)
        axes[0].set_yticks(y, cats)
        fig.colorbar(im, ax=axes, label="|sum of negative expected yields| (events)", shrink=0.8)
        fig.suptitle("Negative MC yields per category and process — value: summed negative yield over eras, "
                     "(n) = number of eras with a negative yield", fontsize=11)
        save(fig, "negative_yields")

        # 8. data mass regions
        fig, ax = plt.subplots(figsize=(11, 5.5))
        width = 0.27
        for k, (key, lab, col) in enumerate([("lower", "100–120 GeV", "#4477AA"), ("blind", "120–130 GeV", "#CCBB44"),
                                             ("upper", "130–180 GeV", "#66CCEE")]):
            ax.bar(np.arange(n) + (k - 1) * width, [data[c]["input"]["regions"][key][0] for c in cats], width,
                   label=lab, color=col)
        outside = sum(data[c]["input"]["regions"][k][0] for c in cats for k in ("below", "above", "invalid"))
        ax.set_yscale("log")
        ax.set_xticks(range(n), cats, rotation=55, ha="right")
        ax.set_ylabel("Observed events")
        ax.set_title("Data per category and mass region (input trees; %d events outside 100–180 GeV)" % outside)
        ax.grid(axis="y", which="both", alpha=0.2)
        ax.legend(fontsize=9)
        save(fig, "data_regions")


def build_checks(cats, mc, data):
    """Same checks as during reading, recomputed from the stored numbers."""
    idx = {(r["category"], r["sample"], r["era"], r["version"]): r for r in mc}
    checks = []
    for era in ERAS:
        for s in SAMPLES:
            for c in cats:
                g = {v: idx[(c, s, era, v)] for v in VERSIONS}
                split = {"events": g["in"]["events"] + g["out"]["events"], "weight": g["in"]["weight"] + g["out"]["weight"]}
                checks.append(("%s %s" % (s, era), c, "input = inclusive", same(g["input"], g["incl"])))
                checks.append(("%s %s" % (s, era), c, "inclusive = in + out", same(g["incl"], split)))
    for c in cats:
        checks.append(("Data", c, "input = workspace", same(data[c]["input"], data[c]["ws"])))
    return checks


def replot(outdir, indir):
    mc, data = [], {}
    with open(outdir / "bookkeeping.csv") as fh:
        for r in csv.DictReader(fh):
            if r["sample"] == "Data":
                data.setdefault(r["category"], {})[r["version"]] = {
                    "events": int(r["events"]), "weight": float(r["sum_weight"]),
                    "regions": {k: [int(r["n_" + k]), 0.0] for k, _ in REGIONS}}
            elif r["era"] in ERAS:
                mc.append(dict(category=r["category"], sample=r["sample"], era=r["era"], version=r["version"],
                               events=int(r["events"]), weight=float(r["sum_weight"]), lumi=float(r["lumi_fb"]),
                               xsbr=float(r["xs_br_fb"]), **{"yield": float(r["yield"])}))
    cats = sorted(data, key=cat_key)
    checks = build_checks(cats, mc, data)
    negatives = [r for r in mc if r["version"] != "input" and r["yield"] < 0]
    make_report(outdir, cats, mc, data, checks, negatives, indir)
    npass = sum(c[3] for c in checks)
    print("Replotted from %s: %d / %d checks PASS; %d negative MC contributions"
          % (outdir / "bookkeeping.csv", npass, len(checks), len(negatives)))
    return 0 if npass == len(checks) else 1


# ---------------------------------------------------------------- main
def main():
    global ERAS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputDir", type=Path, required=True, help="e.g. inputs_10Nov")
    ap.add_argument("--outputDir", type=Path, required=True, help="e.g. bookkeeping_10Nov")
    ap.add_argument("--eras", nargs="+", default=ERAS, choices=ERAS, metavar="ERA",
                    help="eras to include (default: all five: %(default)s)")
    ap.add_argument("--force", action="store_true", help="replace an existing bookkeeping.pdf/csv")
    ap.add_argument("--replot", action="store_true",
                    help="only remake bookkeeping.pdf and plots/ from <outputDir>/bookkeeping.csv (seconds, no ROOT)")
    a = ap.parse_args()
    ERAS = a.eras
    indir, outdir = a.inputDir.resolve(), a.outputDir
    if a.replot:
        return replot(outdir, indir)
    for f in ("bookkeeping.pdf", "bookkeeping.csv"):
        if (outdir / f).exists() and not a.force:
            ap.error("%s exists; use --force or another --outputDir" % (outdir / f))
    outdir.mkdir(parents=True, exist_ok=True)

    data_in, data_ws = unique(indir / "Data", "*.root"), unique(indir / "Data" / "ws", "*.root")
    cats = sorted(discover_categories(data_in), key=cat_key)
    print("Categories (%d): %s" % (len(cats), ", ".join(cats)), flush=True)

    mc, checks = [], []
    for era in ERAS:
        for s, (prefix, xsbr, _) in SAMPLES.items():
            d = indir / ("%s_%s" % (s, era))
            print("Reading %s %s" % (s, era), flush=True)
            res = {"input": read_trees(unique(d, "*.root"),
                                       {c: ["DiphotonTree/%s_125_13TeV_%s" % (prefix, c)]
                                           + (["DiphotonTree/ttH_125_13TeV_%s" % c] if s == "ttH" else []) for c in cats},
                                       False)}
            for v in ("incl", "in", "out"):
                res[v] = read_ws(unique(d, "ws_*_%s/*.root" % v),
                                 {c: "%s_%s_125_13TeV_%s" % (prefix, v, c) for c in cats}, False)
            for c in cats:
                for v in VERSIONS:
                    r = res[v][c]
                    mc.append(dict(category=c, sample=s, era=era, version=v, events=r["events"], weight=r["weight"],
                                   lumi=lumiMap[era], xsbr=xsbr, **{"yield": r["weight"] * lumiMap[era] * xsbr}))
                split = {"events": res["in"][c]["events"] + res["out"][c]["events"],
                         "weight": res["in"][c]["weight"] + res["out"][c]["weight"]}
                checks.append(("%s %s" % (s, era), c, "input = inclusive", same(res["input"][c], res["incl"][c])))
                checks.append(("%s %s" % (s, era), c, "inclusive = in + out", same(res["incl"][c], split)))

    print("Reading data", flush=True)
    din = read_trees(data_in, {c: ["DiphotonTree/Data_13TeV_%s" % c] for c in cats}, True)
    dws = read_ws(data_ws, {c: "Data_13TeV_%s" % c for c in cats}, True)
    data = {c: {"input": din[c], "ws": dws[c]} for c in cats}
    for c in cats:
        checks.append(("Data", c, "input = workspace", same(din[c], dws[c])))
    negatives = [r for r in mc if r["version"] != "input" and r["yield"] < 0]

    with open(outdir / "bookkeeping.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["category", "sample", "era", "version", "events", "sum_weight", "lumi_fb", "xs_br_fb", "yield"]
                    + ["n_" + k for k, _ in REGIONS])
        for r in mc:
            wr.writerow([r["category"], r["sample"], r["era"], r["version"], r["events"], repr(r["weight"]),
                         r["lumi"], repr(r["xsbr"]), repr(r["yield"])] + [""] * len(REGIONS))
        for c in cats:
            for v in ("input", "ws"):
                r = data[c][v]
                wr.writerow([c, "Data", "all", v, r["events"], repr(r["weight"]), "", "", ""]
                            + [r["regions"][k][0] for k, _ in REGIONS])

    make_report(outdir, cats, mc, data, checks, negatives, indir)
    npass = sum(c[3] for c in checks)
    print("Checks: %d / %d PASS;  negative MC contributions: %d" % (npass, len(checks), len(negatives)))
    print("Written: %s, %s, %s/*.png" % (outdir / "bookkeeping.pdf", outdir / "bookkeeping.csv", outdir / "plots"))
    return 0 if npass == len(checks) else 1


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--ws-worker":
            print("BOOKKEEPING_JSON " + json.dumps(ws_worker(json.loads(sys.argv[2])), allow_nan=False))
        else:
            sys.exit(main())
    except (RuntimeError, OSError, ValueError) as err:
        print("ERROR: " + str(err), file=sys.stderr)
        sys.exit(1)
