# Combine inputs and workspaces for the inputs_10Nov production (DCB, stat-only)

Created 13 November 2026. 2022preEE–2024, 172.356 fb⁻¹, DCB+Gaussian signal, background
`Background/outdir_tth_th_10Nov_v2`. Signal model: `Signal/Analysis_README.md` (runner `Signal/runner/DCB/run_statOnly_partialRun3_DCB.sh`).

## Start here

| I want… | Go to |
|---|---|
| the numbers (significance, limits, intervals) | **`RESULTS.md`** |
| the datacard used | **`noprune/Datacard_DCB_noprune.txt`** (main); `pruned_0p001/Datacard_DCB_pruned_0p001.txt` (cross-check) |
| the workspace of a model | `<card>/workspaces/<model>/workspace.root` |
| the pseudo-data | `<card>/asimov_D2/3_generate/higgsCombine_D2.GenerateOnly.mH125.09.123456.root` |
| one fit's output and exact command | `<card>/fits/<model>/<fit>/` → `command.sh`, `fit.log`, `higgsCombine*.root` |
| to rerun anything | `scripts/` (order below) |

Rerun order, from the repository top after `source setup.sh`:

```bash
bash    Combine/10Nov_DCB/scripts/build_10Nov_workspaces.sh          # 1. 16 workspaces
python3 -B Combine/10Nov_DCB/scripts/check_10Nov_workspaces.py       # 2. read-only checks
python3 -B Combine/10Nov_DCB/scripts/make_10Nov_asimov_D2.py --card noprune   # 3. D2 (and --card pruned_0p001)
python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py               # 4. singles, significance, limits
python3 -B Combine/10Nov_DCB/scripts/run_10Nov_fits.py --summary     # 5. rebuild the *_summary.json
```

Every step skips work that already finished successfully and refuses to overwrite a failed folder.
`run_10Nov_fits.py --verify` checks (read-only) that its commands equal the saved `command.sh` of
every run: 56 of 56 identical (14 Nov 2026). The script was rebuilt on 14 Nov from those saved
commands, after the original driver scripts (kept outside the project) were lost; its `--summary`
reproduces the three summary JSONs exactly.

## Layout

| Path | Content |
|---|---|
| `RESULTS.md` | all expected results with the card, model and file each comes from |
| `scripts/` | the five steps above |
| `singles_summary.json`, `significance_summary.json`, `limit_summary_nuisfix.json` | fit summaries (from `run_10Nov_fits.py --summary`) |
| `<card>/fits/<model>/` | `singles/`, `significance_<POI>/`, `limit_<POI>_nuisfix/` (G2–G4) |
| `<card>/fits/<model>/_failed/` | first limit attempts, segfault (exit 139) on the stat-only workspace — superseded by `_nuisfix` |
| `noprune/fits/G2_ttHtHW_tHq__fiducial/_test/limit_r_tHq_S0` | test that the `workspace_limitfix.root` fix works |
| `_failed/limit_summary.json` | summary of those crashed attempts |
| `Models/signal/` | 16 copies of `Signal/outdir_package_statOnly_partialRun3_DCB/CMS-HGG_sigfit_packaged_DCB_<cat>.root` (`SHA256SUMS`, verified) |
| `Models/background/` | 16 copies of `Background/outdir_tth_th_10Nov_v2/CMS-HGG_multipdf_<cat>.root` (`SHA256SUMS`, verified) |
| `pruned_0p001/Datacard_DCB_pruned_0p001.txt` | copy of `Datacard/card_statOnly_partialRun3_DCB_prune0p001/Datacard_DCB.txt` (0.1 % true-yield pruning, 575 columns) |
| `noprune/Datacard_DCB_noprune.txt` | copy of `Datacard/card_statOnly_partialRun3_DCB_noprune/Datacard_DCB.txt` (only the 44 negative-yield rows dropped, 1252 columns) |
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
bash Combine/10Nov_DCB/scripts/build_10Nov_workspaces.sh          # 16 workspaces, ~20 s each, no fits
python3 -B Combine/10Nov_DCB/scripts/check_10Nov_workspaces.py    # read-only checks, writes workspace_checks.json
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

## SM Asimov dataset D2 (13 Nov 2026)

`python3 -B Combine/10Nov_DCB/scripts/make_10Nov_asimov_D2.py --card <card>` repeats the 2022–2023 D2 chain
(`Combine/27_June/DCB/snapshot`, `Combine/27_June/DCB/checks/validated_closure_20261024T050616Z`) on
`G2_ttHtHW_tHq__fiducial`; no real data are fitted. Output `<card>/asimov_D2/<step>/` with
`command.sh`, `fit.log`, `exit_status.txt`, `validation.json`; driver log `<card>/asimov_D2.log`.

| Step | noprune | pruned_0p001 |
|---|---|---|
| 1 snapshot: prefit SM Asimov fitted (Strategy 2, tol 0.1) | status 0, covQual 3; r_ttH 0.994, r_tHq 1.301 | status 0, covQual 3; 0.995, 1.302 |
| 2 clean snapshot (Strategy 0, tol 0.01; needs status 0, covQual ≥ 2, edm < 1e-3) | status 0, covQual 3, edm 1.5e-7 | status 0, covQual 3, edm 1.2e-7 |
| 3 GenerateOnly from the clean snapshot, all r = 1 → D2 | 5,120 bins, 519,182 events | 5,120 bins, 519,168 events |
| 4 closure fit of D2 (needs status 0, \|r − 1\| < 0.01) | r_ttH 0.99999, r_tHq 0.99935 | 0.99999, 0.99973 |

D2 files: `<card>/asimov_D2/3_generate/higgsCombine_D2.GenerateOnly.mH125.09.123456.root` (`toys/toy_asimov`).
Each step ran in seconds (stat-only: no constrained nuisances).

Why D2 is needed: in step 1 the fit of the plain Asimov moves `pdfindex_tH_had_1` from its default
(index 1) to index 2, the only index change, and r_tHq comes out at 1.30 instead of 1. D2 is generated
from that fitted minimum (indices identical in steps 1 and 2), so it closes at r = 1.
The same D2 file is used for all eight models of its card (at r = 1 all models predict the same data).
