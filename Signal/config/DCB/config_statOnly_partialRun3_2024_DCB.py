# Signal model, stat-only partial Run 3 (inputs_10Nov), 2024, DCB + Gaussian.
# Run with runner/DCB/run_statOnly_partialRun3_DCB.sh (beamspot widths for this era: data 3.583 cm, MC 3.601 cm).
# No photon systematics (stat-only inputs). ext matches the existing outputs outdir_tth_th_10Nov_v2_2024_DCB/.

signalScriptCfg = {
    'inputWSDir': '/eos/user/r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Trees2WS/workspaces_10Nov/fiducial/2024/ws_signal',
    'procs': 'auto',
    'cats': 'ttH_had_1,ttH_had_2,ttH_had_3,ttH_had_4,ttH_lep_1,ttH_lep_2,ttH_lep_3,ttH_lep_4,tH_had_1,tH_had_2,tH_had_3,tH_had_4,tH_lep_1,tH_lep_2,bkg_had,bkg_lep',
    'ext': 'tth_th_10Nov_v2_2024_DCB',
    'analysis': 'tth_th_analysis_fiducial',
    'year': '2024',
    'massPoints': '125',
    'scales': '',
    'scalesCorr': '',
    'scalesGlobal': '',
    'smears': '',
    'smearsCorr': '',
    'batch': 'local',
    'queue': 'microcentury',
    'jobOpts': '',
}
