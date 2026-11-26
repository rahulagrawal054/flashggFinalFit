#!/usr/bin/env python3
"""Step 2: one datacard per coupling model, from the no-prune SM card (same signal shapes, model yields).

    python3 build_cards.py      (after effs.py)  -> cards/Datacard_<model>.txt, yields/<model>.csv, cards/summary.json

For every column <proc>_<in|out>_<era>_hgg with proc in {tth, tHqHad, tHqLep, tHW} the rate is multiplied by
    R = sigma_M x eff_M(cat, era, in/out) / (sigma_SM x eff_SM(cat, era, in/out))
sigma from Signal/tools/XSBRMap.py (kappa-dependent cross sections, as in F. Mausolf's framework);
eff from effs.json.  Process names stay SM-like, so the grouping-(1) POI model ttHtHW_tHq-fiducial applies as is
(r = 1 means "model M expectation").  Convention as in F. Mausolf's framework: for Ktm1Ktt0 the SM ttH sample is used
(sigma_ttH and ttH kinematics depend on kappa_t^2 only).
A line "lumiscale rateParam * * 1" is appended (all signal and background), frozen in the fits, for projections.
Yields that cannot be placed (model yield where the SM card has no column, or SM eff = 0) are reported per model.
"""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(BASE, "..", "Signal", "tools"))
import XSBRMap  # noqa: E402
XS = XSBRMap.globalXSBRMap["tth_th_analysis"]
CARD = os.path.join(BASE, "ws_noprune_ttHtHW_tHq-fiducial", "Datacard.txt")
SMYIELDS = os.path.join(BASE, "plots_statOnly_partialRun3", "yields_noprune", "workspace_yields.csv")
MODELS = ["SM", "CPodd", "Kt0Kttm1", "Kt0p7Ktt0p7", "Kt0p7Kttm0p7", "Ktm1Ktt0", "Kt0Ktt0"]
COUPLING = {"SM": (1, 0), "CPodd": (0, 1), "Kt0Kttm1": (0, -1), "Kt0p7Ktt0p7": (0.707, 0.707),
            "Kt0p7Kttm0p7": (0.707, -0.707), "Ktm1Ktt0": (-1, 0), "Kt0Ktt0": (0, 0)}
SIG = ("tth", "tHqHad", "tHqLep", "tHW")
SMKEY = {"tth": "TTH", "tHqHad": "tHqHad", "tHqLep": "tHqLep", "tHW": "tHW"}
E = json.load(open(os.path.join(HERE, "effs.json")))["effs"]
BR_GG = 2.270e-3   # BR(H->gammagamma), only used to quote lost yields in events
ONLY = sys.argv[1:] or MODELS


def xs(model, proc):
    if model == "SM" or (model == "Ktm1Ktt0" and proc == "tth"):
        return XS[SMKEY[proc]]["factor"]
    return XS[proc + model]["factor"]


def eff_model(model, proc):
    return "SM" if (model == "Ktm1Ktt0" and proc == "tth") else model


lines = open(CARD).read().split("\n")
ib = [i for i, l in enumerate(lines) if l.split()[:1] == ["bin"]]
ip = [i for i, l in enumerate(lines) if l.split()[:1] == ["process"]]
ir = [i for i, l in enumerate(lines) if l.split()[:1] == ["rate"]][0]
ibin = ib[-1]; iname = [i for i in ip if not lines[i].split()[1].lstrip("-").isdigit()][0]
bins, names, rates = lines[ibin].split()[1:], lines[iname].split()[1:], lines[ir].split()[1:]
assert len(bins) == len(names) == len(rates)
smy = {}
for row in csv.DictReader(open(SMYIELDS)):
    smy[(row["cat"], row["proc"])] = float(row["yield_events"])

os.makedirs(os.path.join(HERE, "cards"), exist_ok=True); os.makedirs(os.path.join(HERE, "yields"), exist_ok=True)
summary = {}
for model in ONLY:
    newr, lost, ytab, present = [], 0.0, {}, set()
    for b, n, r in zip(bins, names, rates):
        parts = n.split("_")
        proc = parts[0]
        R = 1.0
        if proc in SIG:
            fid, era = parts[1], parts[2]
            present.add((b, proc, fid, era))
            em = eff_model(model, proc)
            e_sm = E.get("SM|%s|%s|%s" % (proc, fid, era), {}).get(b, 0.0)
            e_m = E.get("%s|%s|%s|%s" % (em, proc, fid, era), {}).get(b)
            if e_m is None:
                raise SystemExit("missing efficiency for %s %s %s %s %s: run effs.py when all workspaces exist" % (model, proc, fid, era, b))
            R = (xs(model, proc) * e_m) / (xs("SM", proc) * e_sm) if e_sm > 0 else 0.0
            ysm = smy.get((b, n), 0.0)
            if e_sm <= 0 and e_m > 0:
                lost += xs(model, proc) * e_m * BR_GG * 1e3 * {"2022preEE": 7.98, "2022postEE": 26.67, "2023preBPix": 18.063,
                                                      "2023postBPix": 9.693, "2024": 109.95}[era]
            ytab.setdefault(b, {}).setdefault(proc + "_" + fid, 0.0)
            ytab[b][proc + "_" + fid] += ysm * R
        newr.append("%.6g" % (float(r) * R))
    # model yield where the SM card has no column at all
    for key, vals in E.items():
        m, proc, fid, era = key.split("|")
        if m != eff_model(model, proc) or proc not in SIG:
            continue
        for b, e in vals.items():
            if e > 0 and (b, proc, fid, era) not in present:
                lost += xs(model, proc) * e * BR_GG * 1e3 * {"2022preEE": 7.98, "2022postEE": 26.67, "2023preBPix": 18.063,
                                                    "2023postBPix": 9.693, "2024": 109.95}[era]
    out = list(lines)
    out[ir] = "rate".ljust(len(lines[ir]) - len(" ".join(rates)) - 1) + " " + " ".join(newr)
    out.append("lumiscale rateParam * * 1")
    open(os.path.join(HERE, "cards", "Datacard_%s.txt" % model), "w").write("\n".join(out) + "\n")
    tot = {k: sum(ytab[b].get(k, 0.0) for b in ytab) for k in ("tth_in", "tth_out", "tHW_in", "tHW_out", "tHqHad_in", "tHqHad_out", "tHqLep_in", "tHqLep_out")}
    summary[model] = {"coupling": COUPLING[model], "xs_pb": {p: xs(model, p) for p in SIG}, "yields_total": tot,
                      "lost_yield_events": lost}
    with open(os.path.join(HERE, "yields", "%s.csv" % model), "w") as fo:
        w = csv.writer(fo); keys = ["tth_in", "tth_out", "tHW_in", "tHW_out", "tHqHad_in", "tHqHad_out", "tHqLep_in", "tHqLep_out"]
        w.writerow(["cat"] + keys)
        for b in sorted(ytab):
            w.writerow([b] + ["%.4f" % ytab[b].get(k, 0.0) for k in keys])
    print("%-13s ttH(in+out) %6.2f  tHW %5.2f  tHq %5.2f  lost %.3f events" % (model, tot["tth_in"] + tot["tth_out"],
          tot["tHW_in"] + tot["tHW_out"], tot["tHqHad_in"] + tot["tHqHad_out"] + tot["tHqLep_in"] + tot["tHqLep_out"], lost))
json.dump(summary, open(os.path.join(HERE, "cards", "summary.json"), "w"), indent=1)
