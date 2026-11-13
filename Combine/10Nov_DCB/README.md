# Combine inputs and workspaces for the inputs_10Nov production (DCB, stat-only)

Created 13 November 2026. 2022preEE–2024, 172.356 fb⁻¹, DCB+Gaussian signal, background
`Background/outdir_tth_th_10Nov_v2`. Record of the earlier stages: `Signal/SIGNAL_10Nov_PRODUCTION.md`.

## Layout

| Path | Content |
|---|---|
| `Models/signal/` | 16 copies of `hybrid_runs/tth_th_10Nov_v2/packages/DCB/CMS-HGG_sigfit_packaged_DCB_<cat>.root` (`SHA256SUMS`, verified) |
| `Models/background/` | 16 copies of `Background/outdir_tth_th_10Nov_v2/CMS-HGG_multipdf_<cat>.root` (`SHA256SUMS`, verified) |
| `pruned_0p001/Datacard_DCB_pruned_0p001.txt` | copy of `hybrid_runs/tth_th_10Nov_v2/card_DCB/Datacard_DCB.txt` (0.1 % true-yield pruning, 575 columns) |
| `noprune/Datacard_DCB_noprune.txt` | copy of `hybrid_runs/tth_th_10Nov_v2/card_DCB_noprune/Datacard_DCB.txt` (only the 44 negative-yield rows dropped, 1252 columns) |
| `<card>/workspaces/<model>/` | `workspace.root`, the card copy used, `build.log`, `build.json`, `models_at_build.py` |
| `workspace_checks.json` | output of `check_10Nov_workspaces.py` |

In the two card copies only the `shapes` paths differ from the originals (→ `../Models/...`); all other
lines are identical.

## Models (`Combine/models.py`, `_10NOV_GROUPINGS`)

| Model | POIs | Grouping |
|---|---|---|
| `G1_top` | `r_top` [−1, 3] | ttH + tHW + tHq |
| `G2_ttHtHW_tHq` | `r_ttH` [−1, 3], `r_tHq` [−25, 25] | (ttH + tHW), tHq — previous baseline |
| `G3_ttH_tH` | `r_ttH` [−1, 3], `r_tH` [−25, 25] | ttH, (tHW + tHq) |
| `G4_ttH_tHW_tHq` | `r_ttH` [−1, 3], `r_tHW` [−25, 100], `r_tHq` [−25, 25] | all three separate |

`__inclusive`: the POI scales `<proc>_in` and `<proc>_out`. `__fiducial`: only `<proc>_in`; `<proc>_out`
is fixed at 1. ggH, VBF, VH, bbH are always fixed at 1. Profiled / fixed-at-SM choices are fit options
(e.g. `--freezeParameters r_tHW --setParameters r_tHW=1`), so e.g. "ttH with tHW = 1, tHq profiled" uses `G4`.
MH floats in every workspace: fixed-mass fits need `--setParameters MH=125.09 --freezeParameters MH`.

## Build and check

```bash
bash Combine/build_10Nov_workspaces.sh                 # 16 workspaces, ~20 s each, no fits
python3 -B Combine/check_10Nov_workspaces.py           # read-only checks, writes workspace_checks.json
```

The check compares each workspace with the model definition and the card's saved dataframe: every
"Will scale" line (text2workspace prints each twice, identically), POIs and ranges, expected yield per POI
at r = 1 and MH = 125.09 against the card's true yield, 16 `pdfindex` categories, `data_obs` 5,120 bins,
no warnings/errors in `build.log`. All 16 passed (13 Nov 2026).

Expected yields at r = 1 (all categories and eras):

| Model | pruned_0p001 | noprune |
|---|---|---|
| G1 incl / fid | r_top 83.13 / 77.96 | 90.63 / 82.92 |
| G2 incl | r_ttH 76.42, r_tHq 6.71 | 81.28, 9.35 |
| G2 fid | r_ttH 71.47, r_tHq 6.48 | 74.50, 8.43 |
| G3 incl | r_ttH 74.71, r_tH 8.43 | 78.88, 11.76 |
| G3 fid | r_ttH 69.80, r_tH 8.16 | 72.36, 10.56 |
| G4 incl | r_ttH 74.71, r_tHW 1.71, r_tHq 6.71 | 78.88, 2.41, 9.35 |
| G4 fid | r_ttH 69.80, r_tHW 1.68, r_tHq 6.48 | 72.36, 2.14, 8.43 |

No fits have been run yet.
