# Expected results — inputs_10Nov, DCB, stat-only

Fits run 13 November 2026; this page written 14 November 2026. Every number below is copied by script
from the summary JSONs in this folder, which `scripts/run_10Nov_fits.py --summary` rebuilds
(identically) from the fit outputs.

## What was fitted

| | |
|---|---|
| Data | 2022preEE, 2022postEE, 2023preBPix, 2023postBPix, 2024; 172.356 fb⁻¹ |
| Signal / background | DCB + Gaussian signal (`Models/signal`), multipdf envelope (`Models/background`) |
| **Main card** | **`noprune/Datacard_DCB_noprune.txt`** (only the 44 negative-yield rows dropped, 1252 columns) |
| Cross-check card | `pruned_0p001/Datacard_DCB_pruned_0p001.txt` (0.1 % true-yield pruning, 575 columns) |
| Pseudo-data | SM Asimov **D2**: `<card>/asimov_D2/3_generate/higgsCombine_D2.GenerateOnly.mH125.09.123456.root` (see README) |
| Uncertainties | **statistical only** — no systematics in these cards |
| Settings | MH frozen at 125.09; Strategy 0, tol 0.01; asymptotic formulas |
| Models | G1–G4 × inclusive/fiducial from `Combine/models.py` (definitions in README) |

All 56 fits finished with exit 0; every singles fit has status 0, covQual 3, edm < 5e-5.

## Expected significance (`-M Significance`)

| Model | POI | Other POIs | incl · noprune | incl · pruned | fid · noprune | fid · pruned |
|---|---|---|---|---|---|---|
| G1 | r_top | — | 5.10σ | 5.09σ | 4.79σ | 4.79σ |
| G2 | r_ttH | r_tHq profiled | 4.73σ | 4.79σ | 4.45σ | 4.50σ |
| G2 | r_tHq | r_ttH profiled | 0.36σ | 0.36σ | 0.35σ | 0.35σ |
| G3 | r_ttH | r_tH profiled | 3.98σ | 4.12σ | 3.78σ | 3.89σ |
| G3 | r_tH | r_ttH profiled | 0.37σ | 0.37σ | 0.36σ | 0.36σ |
| **G4** | **r_ttH** | r_tHq profiled, r_tHW = 1 fixed | 4.61σ | 4.67σ | **4.33σ** | 4.39σ |
| **G4** | **r_tHq** | r_ttH profiled, r_tHW = 1 fixed | 0.36σ | 0.36σ | **0.35σ** | 0.35σ |

File: `<card>/fits/<model>/significance_<POI>/higgsCombine_<POI>.Significance.mH125.09.root`

## Expected 95 % CLs upper limit on the tH strength (`-M AsymptoticLimits`, background-only)

| Model | POI | Def. | Median | 68 % band | 95 % band | Pruned median |
|---|---|---|---|---|---|---|
| G2 | r_tHq | incl | 6.07 | 4.24 – 8.71 | 3.10 – 12.03 | 6.11 |
| G2 | r_tHq | fid | 6.27 | 4.39 – 9.04 | 3.21 – 12.45 | 6.27 |
| G3 | r_tH | incl | 5.76 | 4.04 – 8.31 | 2.96 – 11.44 | 5.84 |
| G3 | r_tH | fid | 6.00 | 4.20 – 8.65 | 3.07 – 11.91 | 6.00 |
| G4 (r_tHW = 1) | r_tHq | incl | 6.04 | 4.24 – 8.71 | 3.10 – 11.98 | 6.11 |
| **G4 (r_tHW = 1)** | **r_tHq** | **fid** | **6.27** | 4.38 – 9.04 | 3.20 – 12.45 | 6.27 |

Median and bands from the noprune card; the other strength profiled; r_tH(q) range [0, 50]. These are
strengths (× SM), not fb. File: `<card>/fits/<model>/limit_<POI>_nuisfix/higgsCombine_<POI>.AsymptoticLimits.mH125.09.root`.
`_nuisfix`: run on `workspace_limitfix.root` (same folder) because the stat-only workspace makes
AsymptoticLimits segfault; the crashed first attempts are in `<card>/fits/<model>/_failed/`.

## 68 % intervals (`--algo singles`, all POIs of the model floating)

| Model | POI | incl · noprune | incl · pruned | fid · noprune | fid · pruned |
|---|---|---|---|---|---|
| G1 | r_top | 1.000 −0.226/+0.241 | 1.000 −0.226/+0.242 | 1.000 −0.237/+0.254 | 1.000 −0.238/+0.255 |
| G2 | r_ttH | 1.000 −0.244/+0.263 | 1.000 −0.242/+0.261 | 1.000 −0.256/+0.276 | 1.000 −0.254/+0.274 |
| G2 | r_tHq | 0.998 −2.675/+2.967 | 0.999 −2.692/+2.991 | 0.999 −2.769/+3.075 | 0.999 −2.762/+3.069 |
| G3 | r_ttH | 1.000 −0.273/+0.292 | 1.000 −0.266/+0.286 | 1.000 −0.286/+0.306 | 1.000 −0.280/+0.301 |
| G3 | r_tH | 1.000 −2.563/+2.834 | 0.999 −2.591/+2.874 | 0.999 −2.656/+2.943 | 0.999 −2.655/+2.945 |
| G4 | r_ttH | 1.000 −0.944/+0.787 | 1.003 −0.827/+0.721 | 1.000 −1.020/+0.801 | 1.000 −0.871/+0.758 |
| G4 | r_tHW | 1.004 −26.0/+42.6 | 0.843 −25.8/+41.1 | 1.020 −26.0/+46.7 | 1.014 −26.0/+41.7 |
| G4 | r_tHq | 0.999 −3.201/+3.448 | 1.005 −3.080/+3.324 | 0.999 −3.350/+3.607 | 0.999 −3.177/+3.445 |

G4 here has r_tHW **floating**: it runs into its lower bound (−25) and absorbs ttH, so the G4 r_ttH
interval is meaningless in this configuration. G4 intervals with r_tHW = 1 have **not been run yet**.
File: `<card>/fits/<model>/singles/higgsCombine_singles.MultiDimFit.mH125.09.root`, `multidimfit_singles.root`.

## Reading the numbers

1. **Pruning does not matter**: noprune and pruned agree within 1–3 %. Use noprune (complete model).
2. **Fiducial costs ≈ 6 %** in sensitivity: the out-of-acceptance part becomes fixed SM background.
3. **tHW cannot be measured** on its own (G4 with r_tHW free) → fix it at SM.
4. **Where tHW goes changes ttH**: fixed at SM (G4) 4.33σ fid; inside ttH (G2) 4.45σ; floating inside
   r_tH (G3) 3.78σ.
5. **tH is a limit measurement**: ≈ 0.35σ, expected limit ≈ 6 × SM in every model.

**Recommended main result** for σ_fid(ttH) and σ_fid(tH): **G4 fiducial, r_tHW = 1, noprune card** —
ttH 4.33σ expected, tHq 95 % CL limit 6.27 × SM. Alternative if tH must mean tHq + tHW: G3 fiducial.

A one-off test (not kept on disk) with the other POI *fixed* at 1 instead of profiled, G2 fiducial
noprune: r_ttH 4.66σ (vs 4.45σ profiled), r_tHq 0.364σ (vs 0.346σ).

## Not done yet

G4 (r_tHW = 1) intervals and 1D scans · 2D r_ttH–r_tHq scan · background-envelope bias study ·
systematics card · conversion of strengths to fb with σ_fid(SM).
