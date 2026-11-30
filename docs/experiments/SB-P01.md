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

## Day 1 acceptance recheck

The local audit ran on `238315293f38793da8105c5f8b5ef31600c6bcce`. The repository's [official starter-kit](https://github.com/smart-buildings-2026/starter-kit) import is `3bb6c3265d8c361e3aad518525773b3db0da8dbe`. The baseline implementation uses `PIDWaterResetPolicy` and a 4.0 K reset band.

| Criterion | Result | Evidence |
| --- | --- | --- |
| Original `transfer` CLI, default and explicit baseline actions, fresh episode state | Passed | [Policy test log](../../results/sb/r01-day1-audit/tests.log) |
| Exact action parity with the original `pid_water` on both layouts | Passed for the heating, cooling, in-band and reset sequences | [Parity test](../../smart_buildings/baselines/transfer_policy_test.py) |
| Two steps in each CLI run and all four summaries | Passed with finite, matching rewards within each pair. Continuous and discrete sizes were 92 and 5 for Fairbanks, and 71 and 4 for Phoenix. | [Summary index](../../results/sb/r01-day1-audit/cli-parity.json) |

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
& $py -m unittest smart_buildings.baselines.transfer_policy_test
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir results/sb/r01-day1-audit
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir results/sb/r01-day1-audit
```
