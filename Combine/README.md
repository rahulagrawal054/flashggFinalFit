# Combine — stat-only partial Run 3 (2022preEE–2024, 172 fb⁻¹, DCB)

| File | What |
|---|---|
| `Datacard_statOnly_partialRun3_DCB_noprune.txt` | card copy, only negative-yield rows dropped (1252 columns) |
| `Datacard_statOnly_partialRun3_DCB_prune0p001.txt` | card copy, 0.1 % true-yield pruning (575 columns) |
| `models.py` | physics models: `ttHtHW_tHq` (r_ttH = ttH+tHW, r_tHq) and `ttH_tH` (r_ttH, r_tH = tHW+tHq), each `__inclusive` / `__fiducial` |
| `build_model_workspace.py` | builds one workspace from a card and a model (refuses to overwrite) |
| `RunText2Workspace.py`, `rename.json` | original flashggFinalFit text2workspace driver; POI labels for plots |
| `Checks/` | bias studies |
| `27_June/` | everything of the 2022–2023 (inputs_27June) production: outputs, scripts, `models_27June.py`, notes |

The card copies are `Datacard/card_statOnly_partialRun3_DCB_{noprune,prune0p001}/Datacard_DCB.txt` with only the
signal-package folder in the `shapes` lines changed to `Signal/outdir_package_statOnly_partialRun3_DCB`
(the packages there are identical to the ones the cards were made with).

Build a workspace (after `cmsenv` and `source setup.sh`):

```bash
cd Combine
python3 -B build_model_workspace.py --datacard Datacard_statOnly_partialRun3_DCB_noprune.txt \
  --model ttHtHW_tHq__fiducial --outdir ws_noprune_ttHtHW_tHq__fiducial --mass 125.09 --run
```

MH floats in the workspace: fixed-mass fits need `--setParameters MH=125.09 --freezeParameters MH`.
