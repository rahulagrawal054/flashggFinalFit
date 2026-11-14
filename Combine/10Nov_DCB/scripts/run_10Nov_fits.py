#!/usr/bin/env python3
"""Expected-result fits on the SM Asimov D2 for the inputs_10Nov workspaces (stat-only, DCB).

For every card (noprune, pruned_0p001) and model (G1-G4 x inclusive/fiducial) it runs
  singles       MultiDimFit --algo singles, all POIs of the model floating      -> fits/<model>/singles/
  significance  Significance per POI, the other POIs profiled                   -> fits/<model>/significance_<POI>/
  limit         95 % CLs expected AsymptoticLimits on the tH POI                -> fits/<model>/limit_<POI>_nuisfix/
G4: r_tHW floats in `singles` (it is unconstrained, hits its bound) and is frozen at 1 for
significance and limit. G1 has no limit (r_top is not a tH strength).

All fits: -t -1 --toysFile <card>/asimov_D2/3_generate/...GenerateOnly...root (D2), MH frozen at 125.09,
Strategy 0, tolerance 0.01, the four MINIMIZER_* --X-rtd options.

Limits: stat-only workspaces leave ModelConfig's nuisance set NULL, and AsymptoticLimits then
segfaults (exit 139). Each limit folder gets workspace_limitfix.root, a copy of the workspace in which
ModelConfig and ModelConfig_bonly point to the (empty) `nuisances` set; it reproduces the D2 fit.
The original crashed runs are kept in fits/<model>/_failed/.

Each run folder holds command.sh, fit.log, exit_status.txt and the combine outputs. A folder that
finished with exit 0 is skipped; a failed one must be inspected and removed by hand before a rerun.

  python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py --card noprune               # run everything
  python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py --card noprune --model G4_ttH_tHW_tHq__fiducial --kind limit
  python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py --verify      # read-only: commands == saved command.sh
  python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py --summary     # read-only: rebuild *_summary.json
Run after cmsenv (source setup.sh). Rebuilt on 14 Nov 2026 from the saved command.sh of every run.
"""
import argparse, json, pathlib, re, shlex, subprocess, sys

BASE = pathlib.Path(__file__).resolve().parent.parent  # Combine/10Nov_DCB (this file is in its scripts/)
MASS = "125.09"
CARDS = ["noprune", "pruned_0p001"]
CATS = ["bkg_had", "bkg_lep", "tH_had_1", "tH_had_2", "tH_had_3", "tH_had_4", "tH_lep_1", "tH_lep_2",
        "ttH_had_1", "ttH_had_2", "ttH_had_3", "ttH_had_4", "ttH_lep_1", "ttH_lep_2", "ttH_lep_3", "ttH_lep_4"]
INDICES = ",".join("pdfindex_%s_13TeV" % c for c in CATS)
RTD = sum((["--X-rtd", x] for x in ["MINIMIZER_freezeDisassociatedParams", "MINIMIZER_multiMin_hideConstants",
                                    "MINIMIZER_multiMin_maskConstraints", "MINIMIZER_multiMin_maskChannels=2"]), [])
MINI = ["--cminDefaultMinimizerStrategy", "0", "--cminDefaultMinimizerTolerance", "0.01"]
# POIs in models.py order; `fixed`: frozen at 1 for significance and limit (not for singles)
GROUPS = {
    "G1_top":         dict(pois=["r_top"],                   signif=["r_top"],          limit=None,    fixed=[]),
    "G2_ttHtHW_tHq":  dict(pois=["r_ttH", "r_tHq"],          signif=["r_ttH", "r_tHq"], limit="r_tHq", fixed=[]),
    "G3_ttH_tH":      dict(pois=["r_ttH", "r_tH"],           signif=["r_ttH", "r_tH"],  limit="r_tH",  fixed=[]),
    "G4_ttH_tHW_tHq": dict(pois=["r_ttH", "r_tHW", "r_tHq"], signif=["r_ttH", "r_tHq"], limit="r_tHq", fixed=["r_tHW"]),
}
MODELS = ["%s__%s" % (g, k) for g in GROUPS for k in ("inclusive", "fiducial")]
QUANTILES = ["0.025", "0.160", "0.500", "0.840", "0.975"]


def d2(card):
    return BASE / card / "asimov_D2" / "3_generate" / ("higgsCombine_D2.GenerateOnly.mH%s.123456.root" % MASS)


def jobs(card, model):
    """Yield (kind, poi, run_dir, workspace, command) for one card/model."""
    g = GROUPS[model.split("__")[0]]
    ws = BASE / card / "workspaces" / model / "workspace.root"
    fits = BASE / card / "fits" / model
    setp = ",".join(["MH=%s" % MASS] + ["%s=1" % p for p in g["pois"]])
    head = ["-t", "-1", "--toysFile", str(d2(card)), "-m", MASS]
    freeze = ",".join(["MH"] + g["fixed"])

    run = fits / "singles"
    yield ("singles", None, run, ws,
           ["combine", "-M", "MultiDimFit", str(ws)] + head + ["--algo", "singles"]
           + sum((["-P", p] for p in g["pois"]), []) + ["--floatOtherPOIs", "1", "--setParameters", setp,
           "--freezeParameters", "MH"] + RTD + MINI + ["--saveFitResult", "--saveSpecifiedIndex", INDICES, "-n", "_singles"])
    for poi in g["signif"]:
        run = fits / ("significance_%s" % poi)
        yield ("significance", poi, run, ws,
               ["combine", "-M", "Significance", str(ws)] + head + ["--redefineSignalPOIs", poi, "--setParameters", setp,
               "--freezeParameters", freeze] + RTD + MINI + ["-n", "_%s" % poi])
    if g["limit"]:
        poi = g["limit"]
        run = fits / ("limit_%s_nuisfix" % poi)
        wsfix = run / "workspace_limitfix.root"
        yield ("limit", poi, run, ws,
               ["combine", "-M", "AsymptoticLimits", str(wsfix)] + head + ["--run", "expected", "--rule", "CLs",
               "--cl", "0.95", "--picky", "--redefineSignalPOIs", poi, "--setParameterRanges", "%s=0,50" % poi,
               "--setParameters", setp, "--freezeParameters", freeze] + RTD + MINI + ["-n", "_%s" % poi])


def command_text(run, cmd):
    return "#!/bin/bash\ncd %s\n%s\n" % (shlex.quote(str(run)), shlex.join(cmd))


def make_limitfix(src, dst):
    """Copy of the workspace with ModelConfig(_bonly) nuisance set linked to the empty `nuisances` set."""
    import ROOT
    ROOT.gROOT.SetBatch(True)
    f = ROOT.TFile.Open(str(src))
    w = f.Get("w")
    nuis = w.set("nuisances")
    if nuis is None:
        sys.exit("no 'nuisances' set in %s" % src)
    for name in ("ModelConfig", "ModelConfig_bonly"):
        mc = w.genobj(name)
        if mc:
            mc.SetNuisanceParameters(nuis)
    w.writeToFile(str(dst))
    f.Close()


def run_job(kind, run, ws, cmd):
    status = run / "exit_status.txt"
    if status.exists():
        if status.read_text().strip() == "0":
            print("SKIP (done)", run.relative_to(BASE))
            return 0
        sys.exit("%s exists from a failed run; inspect and remove it first" % run)
    if not ws.is_file():
        sys.exit("missing workspace %s" % ws)
    run.mkdir(parents=True)
    if kind == "limit":
        make_limitfix(ws, run / "workspace_limitfix.root")
    (run / "command.sh").write_text(command_text(run, cmd))
    print("RUN", run.relative_to(BASE), flush=True)
    with open(run / "fit.log", "w") as log:
        rc = subprocess.call(cmd, cwd=run, stdout=log, stderr=subprocess.STDOUT)
    status.write_text("%d\n" % rc)
    if rc:
        print("  FAILED (exit %d), see %s" % (rc, run / "fit.log"), flush=True)
    return rc


def tree_rows(path):
    import ROOT
    f = ROOT.TFile.Open(str(path))
    t = f.Get("limit")
    rows = []
    for i in range(t.GetEntries()):
        t.GetEntry(i)
        rows.append({b.GetName(): getattr(t, b.GetName()) for b in t.GetListOfBranches()})
    f.Close()
    return rows


def rc_of(run):
    s = run / "exit_status.txt"
    return int(s.read_text().strip()) if s.exists() else None


def summarize(card, model, kind, poi, run):
    import ROOT
    g = GROUPS[model.split("__")[0]]
    rc = rc_of(run)
    out = dict(rc=rc)
    if kind == "singles":
        f = ROOT.TFile.Open(str(run / "multidimfit_singles.root"))
        fr = f.Get("fit_mdf")
        out.update(status=fr.status(), covQual=fr.covQual(), edm=fr.edm())
        f.Close()
        rows = tree_rows(run / ("higgsCombine_singles.MultiDimFit.mH%s.root" % MASS))
        out["poi"] = {}
        # row 0: best fit (quantileExpected -1); then per POI, in -P order, a row at -0.32 (lower
        # edge) and one at +0.32 (upper edge), in which only that POI is moved
        for i, p in enumerate(g["pois"]):
            best, lo_row, hi_row = rows[0][p], rows[1 + 2 * i], rows[2 + 2 * i]
            assert abs(lo_row["quantileExpected"] + 0.32) < 1e-3 and abs(hi_row["quantileExpected"] - 0.32) < 1e-3
            out["poi"][p] = dict(best=best, lo=lo_row[p] - best, hi=hi_row[p] - best)
    elif kind == "significance":
        rows = tree_rows(run / ("higgsCombine_%s.Significance.mH%s.root" % (poi, MASS)))
        out["Z"] = rows[0]["limit"]
        out["profiled"] = [p for p in g["pois"] if p != poi and p not in g["fixed"]]
        out["frozen"] = list(g["fixed"])
    else:
        rows = tree_rows(run / ("higgsCombine_%s.AsymptoticLimits.mH%s.root" % (poi, MASS)))
        out["quantiles"] = {"%.3f" % r["quantileExpected"]: r["limit"] for r in rows if r["quantileExpected"] > 0}
        log = (run / "fit.log").read_text(errors="replace")
        out["asimov_warnings"] = len(re.findall(r"(?im)^.*warning.*asimov.*$", log))
        out["failure_lines"] = len(re.findall(r"(?im)^.*(fail|segmentation|abort).*$", log))
        out["xrootd_open_errors"] = log.count("TNetXNGFile::Open")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--card", choices=CARDS, action="append", help="default: both")
    ap.add_argument("--model", choices=MODELS, action="append", help="default: all eight")
    ap.add_argument("--kind", choices=["singles", "significance", "limit"], action="append", help="default: all")
    ap.add_argument("--verify", action="store_true", help="only compare generated commands with saved command.sh")
    ap.add_argument("--summary", action="store_true", help="only rebuild the summary JSONs from existing outputs")
    ap.add_argument("--summary-dir", default=str(BASE), help="where --summary writes (default: %(default)s)")
    a = ap.parse_args()
    cards, models, kinds = a.card or CARDS, a.model or MODELS, a.kind or ["singles", "significance", "limit"]
    todo = [(c, m) + j for c in cards for m in models for j in jobs(c, m) if j[0] in kinds]

    if a.verify:
        bad = 0
        for card, model, kind, poi, run, ws, cmd in todo:
            saved = run / "command.sh"
            same = saved.is_file() and saved.read_text() == command_text(run, cmd)
            bad += not same
            print("%-4s %s" % ("OK" if same else "DIFF", run.relative_to(BASE)))
        print("%d of %d commands identical to the saved command.sh" % (len(todo) - bad, len(todo)))
        sys.exit(1 if bad else 0)

    if a.summary:
        sums = {"singles": {}, "significance": {}, "limit": {}}
        for card, model, kind, poi, run, ws, cmd in todo:
            key = "%s/%s" % (card, model) + ("/%s" % poi if poi else "")
            sums[kind][key] = summarize(card, model, kind, poi, run)
        names = {"singles": "singles_summary.json", "significance": "significance_summary.json",
                 "limit": "limit_summary_nuisfix.json"}
        outdir = pathlib.Path(a.summary_dir)
        outdir.mkdir(parents=True, exist_ok=True)
        for kind in kinds:
            (outdir / names[kind]).write_text(json.dumps(sums[kind], indent=1) + "\n")
            print("written", outdir / names[kind])
        return

    failed = 0
    for card in cards:
        if not d2(card).is_file():
            sys.exit("D2 missing for %s: run make_10Nov_asimov_D2.py --card %s first" % (card, card))
    for card, model, kind, poi, run, ws, cmd in todo:
        failed += bool(run_job(kind, run, ws, cmd))
    print("done, %d failed" % failed)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
