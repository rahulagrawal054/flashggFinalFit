import os

# Paths and directory
if 'ANALYSIS_PATH' in os.environ:
    cwd__ = os.environ['ANALYSIS_PATH']
else:
    cwd__ = os.environ['CMSSW_BASE']+"/src/flashggFinalFit"
swd__ = "%s/Signal"%cwd__
bwd__ = "%s/Background"%cwd__
dwd__ = "%s/Datacard"%cwd__
twd__ = "%s/Trees2WS"%cwd__

# Centre of mass energy string
sqrts__ = "13TeV"

# Luminosity map in fb^-1 (Run 3)
# 'combined' = sum of the five eras; Background/RunBackgroundScripts.py looks it up for year 'combined'
# (a background config's own 'lumi' entry takes precedence)
lumiMap = {
    'combined': 172.356,
    '2022preEE':7.98,
    '2022postEE':26.67,
    '2022': 34.65,
    '2023preBPix': 18.063,
    '2023postBPix': 9.693,
    '2023': 27.756,
    '2024': 109.95
}
lumiScaleFactor = 1000. # Converting from pb to fb
# Reference for 2022: https://twiki.cern.ch/twiki/bin/view/CMS/PdmVRun3Analysis#DATA_AN2

# List of years
years_to_process = ['2022preEE','2022postEE','2023preBPix','2023postBPix','2024']
# Production modes and decay channel: for extract XS from combine
productionModes = ['ggH','qqH','ttH','tHq','tHW','ggZH', 'WH','ZH','bbH']
decayMode = 'hgg'

# flashgg input WS objects
inputWSName__ = "tagsDumper/cms_hgg_13TeV"
inputNuisanceExtMap = {'scales':'','scalesCorr':'','smears':'','smearsCorr':''}
# Signal output WS objects
outputWSName__ = "wsig"
outputWSObjectTitle__ = "hggpdfsmrel"
outputWSNuisanceTitle__ = "CMS_hgg_nuisance"
#outputNuisanceExtMap = {'scales':'%sscale'%sqrts__,'scalesCorr':'%sscaleCorr'%sqrts__,'smears':'%ssmear'%sqrts__,'smearsCorr':'%ssmearCorr'%sqrts__,'scalesGlobal':'%sscale'%sqrts__}
outputNuisanceExtMap = {'scales':'','scalesCorr':'','smears':'','smearsCorr':'','scalesGlobal':''}
# Bkg output WS objects
bkgWSName__ = "multipdf"
