#!/bin/bash
cd /eos/home-r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Combine/10Nov_DCB/pruned_0p001/asimov_D2/3_generate
combine -M GenerateOnly /eos/home-r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Combine/10Nov_DCB/pruned_0p001/asimov_D2/2_clean_snapshot/higgsCombine_D2_clean.MultiDimFit.mH125.09.root --snapshotName MultiDimFit -m 125.09 -t -1 --setParameters MH=125.09,r_ttH=1,r_tHq=1 --freezeParameters MH --saveToys -s 123456 -n _D2
