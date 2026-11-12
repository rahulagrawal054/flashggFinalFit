# Background fTest goodness-of-fit: problem and fix (12 November 2026)

This file records why `test/fTest.cpp::getGoodnessOfFit` was changed for the 2022–2024
(inputs_10Nov) background model, what was changed, and how it was checked.

## 1. Problem seen in the first 2022–2024 run (11 November, `outdir_tth_th_10Nov/`)

Data: `Trees2WS/workspaces_10Nov/Data/allData.root`, 172.356 fb⁻¹, blind window 120–130 GeV,
sideband fit range 100–120 + 130–180 GeV, 320 bins of 0.25 GeV.

Every candidate function in `bkg_lep`, `tH_had_3` and `tH_had_4` got a GOF p-value of 0.99–1.00.
Example: in `bkg_lep`, `bern1` (a straight line, visibly wrong at low mass in
`bkgfTest-Data/multipdf_bkg_lep.png`) had p = 0.994 and was admitted to the envelope.

Sideband events per category decide the method (`N_sideband / 320 < 5` → toys, else asymptotic):

| Category | Sideband events (blind 120–130) | Method in old code |
|---|---:|---|
| bkg_had | 431,630 | asymptotic |
| bkg_lep | 2,046 | asymptotic |
| tH_had_3 | 2,072 | asymptotic |
| tH_had_4 | 5,792 | asymptotic |
| other 12 categories | 14–389 | toys |

With 2022–2023 only (Oct 9 run) `bkg_lep`, `tH_had_3`, `tH_had_4` were below 1600 and used toys;
adding 2024 moved them to the asymptotic branch.

## 2. Causes found

1. **Wrong ndof (sideband fit, full-range bin count).** The old code did
   `TMath::Prob(chi2_red*(320-np), 320-np)`. The official cms-analysis code fits the full range,
   where 320 is correct. Florian's `higgsdnafinalfit` (our base, commit 2506cfa7) fits only the
   sidebands but kept 320. JaLuka98/flashggFinalFit fixed this in commit 7fdddea4
   (11 May 2026, "Use 240 instead of 320 for blinded sb in chi2 calculations (#73)",
   blind window 115–135 there). Florian's branch does not have that fix.
2. **Only the upper sideband entered the χ².** The pdf curve was drawn with `Range("low,high")`;
   `RooCurve::chiSquare` (ROOT v6-30 `RooCurve.cxx:529-569`) only uses histogram points inside the
   curve's x-range, which in practice covered 130–180 only (193 = 200 − 7 empty bins in `bkg_lep`).
   The low sideband, where `bern1` fails, was never tested — in the asymptotic and in the toy branch.
3. **The χ² is ~45 % below the textbook expectation for sparse bins** (χ²/ndof ≈ 0.53 for good
   functions in `bkg_lep`: 129 of 280 sideband bins have < 5 events; `RooCurve::chiSquare` uses
   asymmetric Poisson errors and drops empty bins). The asymptotic χ² distribution therefore does
   not apply, so correcting the ndof alone is not enough: for `bkg_lep bern1`,
   p = 0.994 (old) → 0.990 (correct ndof) → still admitted. Toys calibrate this bias.
4. **Toys were not like the data.** `generateBinned(..., Range("low,high"))` is rejected by this
   ROOT ("unrecognized command: RangeWithName"), so toys covered the full range including the
   blinded window, and their χ² summed blinded bins too. Toy fits used `Strategy(0)` on the
   extended pdf; higher-order fits did not converge, so toy χ² grew with model complexity
   (toy median: bern2 ≈ 167, exp1 ≈ 168, bern5 ≈ 195, exp3 ≈ 212 vs data 142–158), giving p ≈ 1.

## 3. Changes in `test/fTest.cpp`

| Change | Where |
|---|---|
| `nBinsSidebands` (280) and `alwaysUseGofToys = true` | constants near the top |
| New `computeSidebandGoF()`: the `RooCurve::chiSquare` pull formula restricted to sideband bins, ndof = non-empty sideband bins − np (JaLuka98's idea; we count non-empty bins because `RooCurve` skips empty ones) | helper before `computeSidebandScaledYield` |
| GOF curves drawn over 100–180 with `NormRange("low,high")` and the sideband event count, so both sidebands enter the χ² | `getGoodnessOfFit`, `plot` |
| Toys always run (500); asymptotic kept only as a fallback if `alwaysUseGofToys=false` (then with the corrected ndof and `N/280 < 5`) | `getGoodnessOfFit` |
| Toys generated over the full range with the full-range expectation `N_sideband × Σ_all f / Σ_sideband f` (pdf at bin centres, no side effects); toy χ² uses only sideband bins; toy curve normalised to the toy's sideband count | `getGoodnessOfFit` |
| Toy refit like the data fit: non-extended pdf, Minuit2, Strategy 1 (retry Strategy 2), sideband range; non-converged toy fits are counted in the log | toy loop |
| p-value = fraction of 500 toys with χ²/ndof ≥ data (denominator kept at 500, as before); median of the toy histogram now from sorted values | toy loop |
| Plot label χ² uses the same sideband χ² | `plot` |

Unchanged: function families, order selection (`p_order` thresholds 0.05 / 0.10), GOF admission
threshold 0.01 and Florian's reference-order exception, sideband fit, normalisation extrapolation,
blind window 120–130.

## 4. Check on `bkg_lep` (same data, same functions)

| Function | Old p (asymptotic) | New p (toys, both sidebands) |
|---|---:|---:|
| bern1 | 0.994 (admitted) | **0.000 (rejected)** |
| bern2 | 1.000 | 0.722 |
| bern3 | 1.000 | 0.922 |
| exp1 | 1.000 | 0.804 |
| pow1 | 1.000 | 0.934 |
| lau1 | 1.000 | 0.924 |
| bern4 / bern5 / exp3 | 1.000 / 1.000 / 1.000 | 0.96 / 0.948 / 0.974 |

Old values from `logs/run_10Nov/pvalues_20261111_213243.txt`; new values from a single-category test run with the final code (scratch output, not kept). All 273 non-empty sideband bins used (was 193). Non-converged toy fits occur mainly for exp5 / pow3,
which the order test rejects.

## 5. Builds, runs and logs

- Previous binary: `bin/fTest.bak_20261009` (Oct 9 results). Run of 11 Nov (old GOF):
  `outdir_tth_th_10Nov/`, logs `logs/run_10Nov/ftest_log_20261111_213243.log`, `pvalues_/summary_20261111_213243.txt`.
- New build log: `logs/run_10Nov/make_v2_20261112.log`.
- New run: `config_ttH_tH_10Nov_v2.py` → `outdir_tth_th_10Nov_v2/`, wrapper output
  `logs/run_10Nov_v2/wrapper_stdout.txt`; wrapper logs `ftest_log_20261112_065824.log`, `clean_*`, `pvalues_*`, `summary_*` moved to `logs/run_10Nov_v2/`.

## 6. Open points

- χ²/ndof ≈ 0.5 for good fits in sparse categories is a property of this χ² definition; the toys
  calibrate it, but a likelihood-based (Poisson deviance) GOF would be cleaner. Not changed here.
- `RangeWithName` messages remain for data `plotOn` calls (harmless: the data are already reduced
  to the sidebands).
- Runtime is longer because all categories now run 500 toys per candidate.

## 7. Result of the full v2 run (12 November 2026, 06:58–07:09, 647 s)

`outdir_tth_th_10Nov_v2/`, log `logs/run_10Nov_v2/ftest_log_20261112_065824.log`: runner exit 0, 16/16 `Created MultiPdf`,
`IntLumi = 172356 pb⁻¹`. The wrapper still reports `[FAIL]`: 145 `Minuit2 VariableMetricBuilder Initial matrix
not pos.def.` messages from toy refits (retried and counted) and 608 `RangeWithName` messages (was 208,612).

| Category | v1 PDFs → v2 PDFs | Starting PDF (unchanged) | Change | v2 GOF range |
|---|---|---|---|---|
| bkg_had | 8 → 8 | exp3 | pow3 now has a measured GOF (0.938) instead of a skipped one | 0.23–0.96 |
| bkg_lep | 9 → 8 | exp3 | **bern1 removed** | 0.72–0.97 |
| tH_had_1 | 5 → 5 | bern2 | — | 0.51–0.58 |
| tH_had_2 | 5 → 5 | lau1 | — | 0.09–0.46 |
| tH_had_3 | 9 → 8 | bern4 | **bern1 removed** | 0.28–0.65 |
| tH_had_4 | 6 → 6 | pow1 | — | 0.20–0.61 |
| tH_lep_1 | 4 → 4 | pow1 | — | 0.45–0.51 |
| tH_lep_2 | 5 → 5 | pow1 | — | 0.43–0.64 |
| ttH_had_1 | 5 → 5 | lau1 | — | 0.89–0.92 |
| ttH_had_2 | 5 → 5 | pow1 | — | 0.71–0.88 |
| ttH_had_3 | 6 → 6 | pow1 | — | 0.12–0.26 |
| ttH_had_4 | 5 → 5 | pow1 | — | 0.45–0.72 |
| ttH_lep_1 | 5 → 5 | exp1 | — | 0.48–0.61 |
| ttH_lep_2 | 5 → 5 | bern1 | — | 0.61–0.86 |
| ttH_lep_3 | 5 → 5 | exp1 | — | 0.73–0.86 |
| ttH_lep_4 | 4 → 4 | pow1 | — | 0.73–0.80 |
| **Total** | **91 → 89** | | | |

Initial background normalisations are identical to v1 (the GOF does not enter the sideband
extrapolation). Use `outdir_tth_th_10Nov_v2/` for the 2022–2024 background model.
