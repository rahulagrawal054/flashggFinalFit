#!/usr/bin/env python3
"""Generate the clean postfit-conditioned SM Asimov dataset ("D2") for one 10Nov card.

Same 4-step chain as the 2022-2023 production (Combine/27_June/DCB/snapshot and
Combine/27_June/DCB/checks/validated_closure_20261024T050616Z); no real data are fitted.
  1_snapshot        MultiDimFit -t -1 on the workspace (prefit SM Asimov), Strategy 2, tol 0.1,
                    --saveWorkspace --saveToys -s 123456
  2_clean_snapshot  refit of that Asimov from the step-1 snapshot (--toysFile), Strategy 0, tol 0.01;
                    must have status 0, covQual >= 2, edm < 1e-3
  3_generate        GenerateOnly -t -1 --saveToys from the clean snapshot with all r = 1
                    -> toys/toy_asimov = D2
  4_closure         fit of D2 from the clean snapshot; must have status 0 and |r - 1| < 0.01

Output: Combine/10Nov_DCB/<card>/asimov_D2/<step>/{command.sh,fit.log,exit_status.txt,validation.json}
A finished step (exit 0, validation passed) is skipped on rerun; a failed step folder must be
removed by the analyst before a rerun.

  python3 -B Combine/10Nov_DCB/scripts/make_10Nov_asimov_D2.py --card noprune
  python3 -B Combine/10Nov_DCB/scripts/make_10Nov_asimov_D2.py --card pruned_0p001
Default workspace: G2_ttHtHW_tHq__fiducial (POIs r_ttH, r_tHq). Run after cmsenv.
"""
import argparse, json, pathlib, shlex, subprocess, sys

BASE = pathlib.Path(__file__).resolve().parent.parent  # Combine/10Nov_DCB (this file is in its scripts/)
SEED, MASS = 123456, "125.09"
CATS = ["bkg_had", "bkg_lep", "tH_had_1", "tH_had_2", "tH_had_3", "tH_had_4", "tH_lep_1", "tH_lep_2",
        "ttH_had_1", "ttH_had_2", "ttH_had_3", "ttH_had_4", "ttH_lep_1", "ttH_lep_2", "ttH_lep_3", "ttH_lep_4"]
INDICES = ["pdfindex_%s_13TeV" % c for c in CATS]
RTD = sum((["--X-rtd", x] for x in ["MINIMIZER_freezeDisassociatedParams", "MINIMIZER_multiMin_hideConstants",
                                    "MINIMIZER_multiMin_maskConstraints", "MINIMIZER_multiMin_maskChannels=2"]), [])


def fit_summary(stage, name, pois):
    import ROOT
    ROOT.gROOT.SetBatch(True)
    f = ROOT.TFile.Open(str(stage / ("multidimfit%s.root" % name)))
    fr = f.Get("fit_mdf")
    out = dict(status=fr.status(), covQual=fr.covQual(), edm=fr.edm(), minNll=fr.minNll(), poi={}, indices={})
    for p in pois:
        v = fr.floatParsFinal().find(p)
        out["poi"][p] = v.getVal() if v else None
    f.Close()
    # with -s the file name carries the seed, otherwise not
    hits = sorted(stage.glob("higgsCombine%s.MultiDimFit.mH%s*.root" % (name, MASS)))
    assert len(hits) == 1, hits
    g = ROOT.TFile.Open(str(hits[0]))
    t = g.Get("limit")
    t.GetEntry(0)
    for idx in INDICES:
        if t.GetBranch(idx):
            out["indices"][idx] = int(getattr(t, idx))
    g.Close()
    return out


def toy_summary(path):
    import ROOT
    f = ROOT.TFile.Open(str(path))
    d = f.Get("toys/toy_asimov")
    out = dict(entries=d.numEntries(), sum_weights=d.sumEntries()) if d else dict(entries=0, sum_weights=0)
    f.Close()
    return out


def run(stage, cmd, check):
    """Run one step; skip if already done and valid."""
    if (stage / "exit_status.txt").exists():
        done = (stage / "exit_status.txt").read_text().strip() == "0"
        if done and (stage / "validation.json").exists():
            val = json.loads((stage / "validation.json").read_text())
            if val.get("passed"):
                print("SKIP (done)", stage.name)
                return val
        elif done:
            # combine finished but validation did not run (e.g. interrupted): validate the existing output
            print("VALIDATE existing", stage.name, flush=True)
            val = check()
            (stage / "validation.json").write_text(json.dumps(val, indent=2) + "\n")
            print("  ", json.dumps({k: v for k, v in val.items() if k != "indices"}), flush=True)
            if not val["passed"]:
                sys.exit("Validation FAILED for %s" % stage.name)
            return val
        sys.exit("Step folder %s exists from a failed/unvalidated run; inspect and remove it first" % stage)
    stage.mkdir(parents=True)
    (stage / "command.sh").write_text("#!/bin/bash\ncd %s\n%s\n" % (shlex.quote(str(stage)), shlex.join(cmd)))
    print("RUN", stage.name, flush=True)
    with open(stage / "fit.log", "w") as log:
        rc = subprocess.call(cmd, cwd=stage, stdout=log, stderr=subprocess.STDOUT)
    (stage / "exit_status.txt").write_text("%d\n" % rc)
    if rc:
        sys.exit("FAILED %s (exit %d), see %s" % (stage.name, rc, stage / "fit.log"))
    val = check()
    (stage / "validation.json").write_text(json.dumps(val, indent=2) + "\n")
    print("  ", json.dumps({k: v for k, v in val.items() if k != "indices"}), flush=True)
    if not val["passed"]:
        sys.exit("Validation FAILED for %s" % stage.name)
    return val


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--card", required=True, choices=["noprune", "pruned_0p001"])
    ap.add_argument("--model", default="G2_ttHtHW_tHq__fiducial")
    a = ap.parse_args()
    ws = BASE / a.card / "workspaces" / a.model / "workspace.root"
    assert ws.is_file(), ws
    out = BASE / a.card / "asimov_D2"
    pois = ["r_ttH", "r_tHq"]
    setp = "MH=%s,r_ttH=1,r_tHq=1" % MASS
    common = ["-m", MASS, "--freezeParameters", "MH", "-P", "r_ttH", "-P", "r_tHq", "--floatOtherPOIs", "1"] + RTD

    s1 = out / "1_snapshot"
    n1 = "_D2_snapshot"
    f1 = s1 / ("higgsCombine%s.MultiDimFit.mH%s.%d.root" % (n1, MASS, SEED))
    run(s1, ["combine", "-M", "MultiDimFit", str(ws), "-t", "-1", "--algo", "none", "--setParameters", setp] + common
        + ["--cminDefaultMinimizerStrategy", "2", "--cminDefaultMinimizerTolerance", "0.1",
           "--saveWorkspace", "--saveFitResult", "--saveToys", "--saveSpecifiedIndex", ",".join(INDICES),
           "-s", str(SEED), "-n", n1],
        lambda: dict(fit_summary(s1, n1, pois), asimov=toy_summary(f1),
                     passed=f1.is_file() and toy_summary(f1)["entries"] == 5120))

    s2 = out / "2_clean_snapshot"
    n2 = "_D2_clean"
    def check2():
        v = fit_summary(s2, n2, pois)
        v["passed"] = v["status"] == 0 and v["covQual"] >= 2 and v["edm"] < 1e-3
        return v
    run(s2, ["combine", "-M", "MultiDimFit", str(f1), "--snapshotName", "MultiDimFit", "-t", "-1", "--toysFile", str(f1),
             "--algo", "none"] + common
        + ["--saveWorkspace", "--saveFitResult", "--saveSpecifiedIndex", ",".join(INDICES), "-v", "2",
           "--cminDefaultMinimizerStrategy", "0", "--cminDefaultMinimizerTolerance", "0.01",
           "--setParameters", setp, "-n", n2], check2)
    f2 = s2 / ("higgsCombine%s.MultiDimFit.mH%s.root" % (n2, MASS))

    s3 = out / "3_generate"
    n3 = "_D2"
    f3 = s3 / ("higgsCombine%s.GenerateOnly.mH%s.%d.root" % (n3, MASS, SEED))
    def check3():
        t = toy_summary(f3)
        return dict(file=str(f3), **t, passed=t["entries"] == 5120 and t["sum_weights"] > 0)
    run(s3, ["combine", "-M", "GenerateOnly", str(f2), "--snapshotName", "MultiDimFit", "-m", MASS, "-t", "-1",
             "--setParameters", setp, "--freezeParameters", "MH", "--saveToys", "-s", str(SEED), "-n", n3], check3)

    s4 = out / "4_closure"
    n4 = "_D2_closure"
    def check4():
        v = fit_summary(s4, n4, pois)
        v["passed"] = v["status"] == 0 and all(x is not None and abs(x - 1) < 0.01 for x in v["poi"].values())
        return v
    run(s4, ["combine", "-M", "MultiDimFit", str(f2), "--snapshotName", "MultiDimFit", "-t", "-1", "--toysFile", str(f3),
             "--algo", "none"] + common
        + ["--saveWorkspace", "--saveFitResult", "--saveSpecifiedIndex", ",".join(INDICES), "-v", "2",
           "--cminDefaultMinimizerStrategy", "0", "--cminDefaultMinimizerTolerance", "0.01",
           "--setParameters", setp, "-n", n4], check4)
    print("D2 ready:", f3)


if __name__ == "__main__":
    main()
