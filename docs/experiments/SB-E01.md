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

## Day 1 acceptance recheck

| Criterion | Result | Evidence |
| --- | --- | --- |
| Intended runtime and dependency checks | Python 3.12.16, all 22 direct dependency pins matched and `uv pip check` passed for 82 installed packages. | [Environment report](../../results/sb/r01-day1-audit/environment-and-manifest.json) |
| Manifest counts, input integrity and held-out buildings | Confirmed 20 `dev`, 10 `holdout`, 5 `screen` and 2 `smoke`. All 30 shipped pairs matched `training_set.yaml`, with readable inputs and finite arrays. `building_train_2` and `building_train_7` are held out. The Git manifest hash matched the previous evidence. The Windows working copy uses CRLF and has a different raw hash. | [Manifest report](../../results/sb/r01-day1-audit/environment-and-manifest.json) |
| Two smoke runs, two regression suites and reference score | Both CPU smoke runs completed two steps with finite rewards. All four return-air and five boiler tests passed. The shipped `pid_water` reference recomputed to `0.05414129648076271`. | [Smoke summaries](../../results/sb/r01-day1-audit/cli-parity.json) · [Test log](../../results/sb/r01-day1-audit/tests.log) |

The audit ran on `238315293f38793da8105c5f8b5ef31600c6bcce`. Use the [environment setup](../trien-khai/PHUONG-PHAP-DANH-GIA.md#moi-truong) on a second machine and the [SB-P01 recheck commands](SB-P01.md#day-1-acceptance-recheck) for smoke. The CLI smoke used a single process per layout. Run the regressions with `python -m unittest smart_buildings.smart_control.simulator.return_air_mixing_test smart_buildings.smart_control.simulator.boiler_energy_balance_test`. This workspace used `uv --no-cache pip check --python .\.venv\Scripts\python.exe`.
