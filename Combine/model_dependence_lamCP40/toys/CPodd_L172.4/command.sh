#!/bin/bash
cd /eos/home-r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Combine/model_dependence_lamCP40/toys/CPodd_L172.4
combine -M GenerateOnly /eos/home-r/rkumarag/CMSSW_14_1_0_pre4/src/flashggFinalFit/Combine/model_dependence_lamCP40/ws/CPodd.root -t -1 -m 125.09 --saveToys --setParameters MH=125.09,r_ttH=1,r_tHq=1,lumiscale=1.000000 --freezeParameters MH,lumiscale -n _CPodd_L172.4
