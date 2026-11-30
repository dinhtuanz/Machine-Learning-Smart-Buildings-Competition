# SB-P01 - Baseline parity and entry point

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

TransferPolicy now supports preset="baseline" and keeps it as the default. RESET_FULL_K stays at 4.0. Two independent controllers match the original pre-refactor baseline embedded in notebooks/pid_water_baseline.ipynb over heating, cooling, in-band and reset test sequences on both layouts. Original evaluator CLI ran pid_water and transfer for 2 steps on both layouts; all four summaries are valid and total rewards match.

Evidence: `smart_buildings/baselines/transfer_policy.py; smart_buildings/baselines/transfer_policy_test.py; results/sb/r01-final-smoke/compare/comparison.json; results/sb/r01-cli-parity/`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python -m unittest smart_buildings.baselines.transfer_policy_test
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.
