# SB-E01 - Evaluation environment and scenario manifest

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

Python 3.12.15 and pinned runtime dependencies pass pip check. Manifest has 20 dev, 10 holdout, 5 screen and 2 smoke cases. The split exactly matches training_set.yaml and holdout buildings are disjoint. Two simulator regressions pass (4 return-air and 5 boiler tests). Shipped pid_water reference score recomputed as 0.05414129648076271, not a new simulator measurement.

Evidence: `results/sb/r01-evidence/environment.json; results/sb/r01-evidence/return-air-tests.log; results/sb/r01-evidence/boiler-tests.log; results/sb/r01-final-smoke/`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python -m pip check
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.
