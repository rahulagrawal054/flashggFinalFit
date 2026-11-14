#!/usr/bin/env python3
"""Independent check of the inputs_10Nov POI-grouping workspaces built by build_10Nov_workspaces.sh.

For each Combine/10Nov_DCB/<card>/workspaces/<model>/ it checks, against the grouping definition in
models.py and the card's saved dataframe (true yields):
  * every "Will scale <bin>/<process> by <x>" line of text2workspace gives the expected scaling;
  * the POIs of ModelConfig and their ranges;
  * the expected yield per POI in the workspace (at r = 1, MH = 125.09) equals the card's true yield;
  * 16 pdfindex categories, data_obs size, MH value; no warnings/errors in build.log.
Read-only. Run from the repository top after cmsenv:
  python3 -B Combine/10Nov_DCB/scripts/check_10Nov_workspaces.py
"""
import collections, json, pathlib, re, runpy, sys
import pandas as pd

TOP = pathlib.Path(__file__).resolve().parents[3]  # flashggFinalFit; this file is Combine/10Nov_DCB/scripts/
BASE = TOP / "Combine" / "10Nov_DCB"
CARDS = {"pruned_0p001": TOP / "Datacard/card_statOnly_partialRun3_DCB_prune0p001/Dataframe/Datacard_DCB.pkl",
         "noprune": TOP / "Datacard/card_statOnly_partialRun3_DCB_noprune/Dataframe/Datacard_DCB.pkl"}
ns = runpy.run_path(str(TOP / "Combine" / "models.py"))
GROUPINGS, RANGES = ns["GROUPINGS"], ns["RANGES"]


def expected_scale(model, proc_name):
    """POI name (or '1') expected for card process <proc>_<in|out>_<era>_hgg."""
    if proc_name == "bkg_mass":
        return "1"
    group, kind = model.split("__")
    m = re.match(r"(tth|tHW|tHqLep|tHqHad|ggh|vbf|vh|bbh)_(in|out)_", proc_name)
    poi = GROUPINGS[group].get(m.group(1))
    return "1" if poi is None or (kind == "fiducial" and m.group(2) == "out") else poi


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.RooMsgService.instance().setGlobalKillBelow(ROOT.RooFit.FATAL)
    rows, ok_all = [], True
    for card, pkl in CARDS.items():
        df = pd.read_pickle(pkl)
        sig = df[(df.type == "sig") & (df.prune == 0)].copy()
        sig["ty"] = pd.to_numeric(sig.true_yield)
        for wdir in sorted((BASE / card / "workspaces").glob("G*")):
            if wdir.name.split("__")[0] not in GROUPINGS:
                continue  # model no longer in models.py
            model, problems = wdir.name, []
            log = (wdir / "build.log").read_text()
            if re.search(r"warning|error", log, re.I):
                problems.append("warning/error in build.log")
            # text2workspace prints every "Will scale" line twice; keep unique columns, flag disagreements
            lines = re.findall(r"Will scale\s+(\S+)/(\S+)\s+by\s+(\S+)", log)
            per_col = collections.defaultdict(set)
            for b, p, s in lines:
                per_col[(b, p)].add(s)
            if any(len(v) > 1 for v in per_col.values()):
                problems.append("a column has conflicting Will scale lines")
            scaled = [(b, p, sorted(v)[0]) for (b, p), v in per_col.items()]
            counts = collections.Counter(s for _, _, s in scaled)
            wrong = [(b, p, s) for b, p, s in scaled if s != expected_scale(model, p)]
            if wrong:
                problems.append(f"{len(wrong)} wrong scalings, e.g. {wrong[0]}")
            if len(scaled) != len(sig) + 16:
                problems.append(f"{len(scaled)} scaled columns, card has {len(sig) + 16}")
            # card expectation per POI
            sig["poi"] = [expected_scale(model, p) for p in sig.proc]
            card_y = sig.groupby("poi").ty.sum().to_dict()
            f = ROOT.TFile.Open(str(wdir / "workspace.root"))
            w = f.Get("w")
            w.var("MH").setVal(125.09)
            pois = {p.GetName(): (p.getVal(), p.getMin(), p.getMax()) for p in w.genobj("ModelConfig").GetParametersOfInterest()}
            want = {p for p in card_y if p != "1"}
            if set(pois) != want:
                problems.append(f"POIs {sorted(pois)} != {sorted(want)}")
            for p, (v, lo, hi) in pois.items():
                if f"[{v:g},{lo:g},{hi:g}]" != RANGES.get(p):
                    problems.append(f"{p} range [{v:g},{lo:g},{hi:g}] != {RANGES.get(p)}")
            ws_y = collections.Counter()
            for fn in w.allFunctions():
                m = re.match(r"n_exp_final_bin(.+)_proc_(.+)$", fn.GetName())
                if m and m.group(2) != "bkg_mass":
                    ws_y[expected_scale(model, m.group(2))] += fn.getVal()
            for p in card_y:
                if abs(ws_y[p] - card_y[p]) > 1e-3 * max(1.0, abs(card_y[p])):
                    problems.append(f"yield {p}: workspace {ws_y[p]:.4f} vs card {card_y[p]:.4f}")
            npdf = sum(1 for c in w.allCats() if c.GetName().startswith("pdfindex"))
            nobs = w.data("data_obs").numEntries()
            if npdf != 16 or nobs != 5120:
                problems.append(f"pdfindex {npdf}, data_obs bins {nobs}")
            f.Close()
            ok_all &= not problems
            rows.append(dict(card=card, model=model, ok=not problems, problems=problems,
                             pois={p: list(r) for p, r in pois.items()}, columns=dict(counts),
                             yields={p: round(card_y[p], 4) for p in sorted(card_y)}))
            print(f"{card:13s} {model:27s} {'OK ' if not problems else 'FAIL'} "
                  + "  ".join(f"{p}={card_y[p]:.3f}({counts[p]})" for p in sorted(card_y) if p != "1")
                  + f"  fixed={card_y.get('1', 0):.1f}" + ("" if not problems else "  <- " + "; ".join(problems)))
    (BASE / "workspace_checks.json").write_text(json.dumps(rows, indent=1) + "\n")
    print("written", BASE / "workspace_checks.json")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
