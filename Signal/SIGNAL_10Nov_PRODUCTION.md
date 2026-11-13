# Signal model for the inputs_10Nov production (2022preEE–2024, stat-only)

Started 12 November 2026. Companion of `Background/GOF_CHANGES.md` (background model
`Background/outdir_tth_th_10Nov_v2/`) and `HYBRID_2022_2024.md` (workflow).

## Decisions

| Item | Choice | Reason / source |
|---|---|---|
| Model | **DCB + Gaussian only** (no SoG) | Analyst choice, 12 Nov 2026 |
| Systematics | **None** (`--skipSystematics`, no `calcPhotonSyst`) | inputs_10Nov has no photon variation trees (stat-only production) |
| Eras / luminosity | 2022preEE 7.98, 2022postEE 26.67, 2023preBPix 18.063, 2023postBPix 9.693, 2024 109.95 fb⁻¹ | `commonObjects.py` lumiMap + approved 2024 value |
| Input | `Trees2WS/workspaces_10Nov/fiducial/<era>/ws_signal/` (16 files per era) | validated 11 Nov (`Trees2WS/logs_10Nov/validation_20261111.txt`) |
| Categories | the 16 names of the background model | same as data workspace |
| Shape donor | `tth_in`, same category and era, for every category; WV donor `tth_in` / `tH_lep_2` (unused) | unchanged 2022–2023 prescription; `tth_in` has ≥ 3,954 MC events and positive Σw in every category/era |
| Fit options | `--skipVertexScenarioSplit --MHPolyOrder 0 --doPlots --useDCB`, replacement threshold 100 (default) | unchanged from 2022–2023 |
| Tag | `tth_th_10Nov_v2` | matches `Background/outdir_tth_th_10Nov_v2`, so the generated Datacard stage finds it |

### Beamspot reweighting widths (data / MC, cm)

The 2022–2023 production used the code defaults 3.5 / 3.7 cm for all eras (the same default in
cms-analysis `higgsdnafinalfit`, `dev_run3hggstxs_main`, FloMau and JaLuka98 `signalFit.py`).
The H→γγ 2022–2024 configurations in JaLuka98/flashggFinalFit (`config/2022_2023_2024_*.yml` on
`Hzz_Hyy_222324_combination` (commit efc1b46b, 29 Oct 2026), `Zmmg_SaS_222324`,
`partial_Run3_lumi_corr_scheme`) set era-specific values, which are used here:

| Era | Data | MC | Previous production |
|---|---:|---:|---|
| 2022preEE | 3.2 | 3.732 | 3.5 / 3.7 |
| 2022postEE | 3.5 | 3.732 | 3.5 / 3.7 |
| 2023preBPix | 3.703 | 3.597 | 3.5 / 3.7 |
| 2023postBPix | 3.737 | 3.597 | 3.5 / 3.7 |
| 2024 | 3.583 | 3.601 | — |

The reweighting changes relative MC event weights as a function of dZ (preserving the total), i.e.
mainly the wrong-vertex fraction of the peak; it does not change yields.

## How it was prepared and run

```bash
# local, gitignored run config (copied to hybrid_runs/tth_th_10Nov_v2/run_config.json)
python3 -B prepare_hybrid.py --config config/hybrid_2022_2024.local.json          # validate
python3 -B prepare_hybrid.py --config config/hybrid_2022_2024.local.json --write  # write scripts
# DCB only, the five eras one after another, detached:
nohup setsid bash hybrid_runs/tth_th_10Nov_v2/run_signal_DCB_all_eras.sh \
  > hybrid_runs/tth_th_10Nov_v2/run_signal_DCB_all_eras.log 2>&1 &
```

Outputs: `Signal/outdir_tth_th_10Nov_v2_<era>_DCB/signalFit/{output,Plots,jobs}`; per-era logs
`hybrid_runs/tth_th_10Nov_v2/signal_DCB_<era>.log` and `.done` markers. Expected ~2–3 h per era
(2022–2023 DCB runs took 1h55–3h00 each). Next generated stages: `package_DCB.sh`, `plot_DCB.sh`,
`yields_DCB.sh`, `datacard_DCB.sh` (stat-only). The SoG scripts are generated but not used.

## Status

- 12 Nov 2026 08:16: DCB fits started (2022preEE first).
- 13 Nov 2026 01:51: all five eras finished (2022preEE 3h53, 2022postEE 3h47, 2023preBPix 2h42,
  2023postBPix 2h48, 2024 4h25); 256 fits saved per era (16 processes × 16 categories), 1,280 total.

### Fit check (13 Nov 2026, from `hybrid_runs/tth_th_10Nov_v2/signal_DCB_<era>.log`)

| Era | Optimizer success | "Linear search failed" (TNC status 4) | Donor shape (`tth_in`, same cat.) |
|---|---:|---:|---:|
| 2022preEE | 200 | 56 | 115 |
| 2022postEE | 230 | 26 | 98 |
| 2023preBPix | 203 | 53 | 109 |
| 2023postBPix | 215 | 41 | 117 |
| 2024 | 214 | 42 | 77 |

- The 2022–2023 production (`outdir_2022_2023_v001`) had the same pattern: 29–61 status-4 fits per era
  and `a1_dcb_p0` at its lower bound (1) in 154–182 fits per era.
- Status-4 fits have χ² comparable to converged ones (median 8.4 vs 6.4, 90th percentile 27 vs 23):
  the optimizer stops at the minimum without satisfying its convergence criterion.
- Visual check of the dominant 2024 components flagged status 4: `tth_in` in `ttH_had_1`
  (χ²/ndof 0.86) and `ttH_lep_1` (χ²/ndof 0.18) describe the MC well.
- Most common parameters at a bound: `a1_dcb_p0` at 1 (802 fits), `sigma_gaus_p0` (189), `frac_p0` (66).
- 14 of the 91 components holding ≥ 30 % of their category's yield are status 4 (all `tth_in` or
  `tHqHad_in`/`ggh_out` in their own categories); all have χ² ≤ 26.

### Packaging (13 Nov 2026)

`bash hybrid_runs/tth_th_10Nov_v2/package_DCB.sh` → `hybrid_runs/tth_th_10Nov_v2/packages/DCB/CMS-HGG_sigfit_packaged_DCB_<cat>.root`,
16 files, each with all 16 processes × 5 eras (log `package_DCB.log`, no errors).
