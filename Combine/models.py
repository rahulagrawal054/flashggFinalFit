# Physics models for text2workspace (used by build_model_workspace.py: --model <name>).
#
# ttH/tH -> gamma gamma, stat-only partial Run 3 (inputs_10Nov).
# Card process names are <proc>_<in|out>_<era>_hgg. Every process is mapped by exactly
# one anchored rule (no catch-all), so the result does not depend on rule order.
#   -inclusive : the POI scales <proc>_in and <proc>_out
#   -fiducial  : the POI scales <proc>_in only; <proc>_out is fixed at 1
# ggH, VBF, VH and bbH (in and out) are always fixed at 1.
# Profiling or fixing the other POI is a fit option (--freezeParameters), not part of the model.
#
#   ttHtHW_tHq : r_ttH scales ttH + tHW, r_tHq scales tHq (lep + had)
#   ttH_tH     : r_ttH scales ttH,       r_tH  scales tHW + tHq (lep + had)
#   ttH_tHq    : r_ttH scales ttH,       r_tHq scales tHq (lep + had), tHW fixed at 1
#   ttH        : r_ttH scales ttH only; tHq, tHW and all other modes fixed at 1 (Run 2 HIG-19-013 style)

PROCS = ["tth", "tHW", "tHqLep", "tHqHad", "ggh", "vbf", "vh", "bbh"]
RANGES = {"r_ttH": "[1,-1,3]", "r_tHq": "[1,-25,25]", "r_tH": "[1,-25,25]"}
GROUPINGS = {
  "ttHtHW_tHq": {"tth": "r_ttH", "tHW": "r_ttH", "tHqLep": "r_tHq", "tHqHad": "r_tHq"},
  "ttH_tH":     {"tth": "r_ttH", "tHW": "r_tH",  "tHqLep": "r_tH",  "tHqHad": "r_tH"},
  "ttH_tHq":    {"tth": "r_ttH",                   "tHqLep": "r_tHq", "tHqHad": "r_tHq"},
  "ttH":        {"tth": "r_ttH"},
}


def make_model(grouping, fiducial):
  opts = ["-P HiggsAnalysis.CombinedLimit.PhysicsModel:multiSignalModel"]
  for proc in PROCS:
    for part in ("in", "out"):
      poi = grouping.get(proc)
      scale = "1" if poi is None or (fiducial and part == "out") else poi + RANGES[poi]
      opts.append('--PO "map=.*/%s_%s_.*:%s"' % (proc, part, scale))
  return " ".join(opts) + "\n"


models = {}
for _name, _grouping in GROUPINGS.items():
  models[_name + "-inclusive"] = make_model(_grouping, fiducial=False)
  models[_name + "-fiducial"] = make_model(_grouping, fiducial=True)
