# Background modelling for the ttH/tH analysis: inputs_10Nov production (2022preEE-2024)
#
# Data workspace: Trees2WS/workspaces_10Nov/Data/allData.root, regenerated 2026-11-11,
# 16 categories, 519,695 events (100-180 GeV), includes 2024. Validated event-by-event
# against the input tree (see Trees2WS/Analysis_README.md).
# Luminosity = 7.98 + 26.67 + 18.063 + 9.693 (commonObjects lumiMap) + 109.95 (2024) = 172.356 fb^-1.
# v2 (2026-11-12): fTest with sideband-only toy GOF (see GOF_CHANGES.md).
# Uses a new ext so the 2022-2023 results in outdir_tth_th_analysis/ are not overwritten.

backgroundScriptCfg = {

  # Setup
  'inputWS':'/eos/user/r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Trees2WS/workspaces_10Nov/Data/allData.root',
  'cats':'auto', # auto: automatically inferred from input ws
  'catOffset':0, # add offset to category numbers (useful for categories from different allData.root files)
  'ext':'tth_th_10Nov_v2', # output directory: outdir_tth_th_10Nov_v2
  'lumi':172.356, # integrated luminosity in fb^-1 (2022preEE-2024)
  'sqrts':13.6, # collision energy in TeV
  'year':'combined', # Use combined when merging all years in category (for plots)

  # Job submission options
  'batch':'local', # [condor,condor_lxplus,SGE,IC,local]
  'queue':'microcentury' # for condor e.g. microcentury

}
