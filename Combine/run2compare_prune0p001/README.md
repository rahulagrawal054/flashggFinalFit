# Comparison with Run 2 HIG-19-013 (PRL 125, 061801; 137 fb-1, 13 TeV, expected 4.7 sigma, stat+syst, m_H profiled)

0.1% pruned card, SM Asimov D2, **stat-only**, 172.4 fb-1 at 13.6 TeV.

## Group 4 (Run 2 style): r_ttH = ttH only; tHq, tHW and all other modes fixed at 1  (`run_run2like.sh`)

| definition | categories | Z (m_H frozen) | Z (m_H profiled) | r_ttH 68% | Z scaled to 137 fb-1 |
|---|---|---|---|---|---|
| inclusive | all 16 | 4.84 | 4.84 | +0.25/-0.24 | 4.31 |
| inclusive | 8 ttH | 4.75 | 4.75 | +0.26/-0.24 | 4.23 |
| fiducial | all 16 | 4.55 | 4.55 | +0.27/-0.25 | 4.06 |
| fiducial | 8 ttH | 4.47 | 4.47 | +0.28/-0.25 | 3.98 |

Profiling m_H (range 120-130) does not change the expected Z on the Asimov; m_H interval 125.09 +-0.38 (all 16).

## Per-category sigma_eff, S, B: `catinfo.md` (`catinfo.py`)

- sigma_eff (half-width of the narrowest 68.3% interval, CMS definition): 1.46-1.83% in the ttH categories (Run 2: 1.2-1.6%).
  Per era: 2022preEE 1.36%, 2022postEE 1.48%, 2023preBPix 1.46%, 2023postBPix 1.59%, 2024 1.61%.
- ttH yield in the 8 ttH categories: 0.28 per fb-1, the same in every era (no broken era).
  Run 2: 43.8 ttH events / 137 fb-1 = 0.32 per fb-1 at 13 TeV, ~0.36 per fb-1 scaled to 13.6 TeV (sigma_ttH x ~1.12).
- Simple +-sigma_eff window estimate: Z_ttH = 4.95 (all 16) vs 4.84 from the fit; Z_tHq = 0.36 vs 0.35.
