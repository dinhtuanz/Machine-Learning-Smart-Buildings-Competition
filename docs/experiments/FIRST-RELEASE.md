# First release - screening pilot

- Date: 2026-11-30 (Asia/Saigon).
- Candidate: **`precondition`**.
- Scope: first runnable candidate for a Kaggle trial; not the final validated policy.
- Git: measured from the uncommitted implementation snapshot; now published on `dinhtuanz/first-kaggle-pilot`. Source hashes identify the evaluated code.
- Kaggle target: **UNVERIFIED**. No leaderboard result or submission ID is claimed.

## Deliverables for the three roles

1. Policy: `baseline`, `precondition`, `fan_reset`, `precondition_fan` in `TransferPolicy`.
   Baseline retains the original 4 K water-reset band. Preconditioning shares the effective
   schedule band across AHU, VAV and water control. Fan reset tracks each AHU independently
   and passes selected pressure to the economizer.
2. Evaluation: `smart_buildings.team_eval` supports paired runs, three weighted losses,
   fingerprints, resume, process workers and a strict full-episode gate. The 20-cell
   screening table is complete at 1,152 steps with positive occupancy in every cell.
3. Packaging: deterministic offline source archive, clean notebook and parity preflight
   from the packaged source on both layouts. Only source/license attribution remains in
   notebook prose; no conversation text or assistant instructions are bundled.

## Screening results (lower is better)

| Preset | Mean score over 5 scenarios | Worst-case score |
| --- | ---: | ---: |
| `precondition` | 0.084460998 | 0.237945229 |
| `fan_reset` | 0.092384524 | 0.238589970 |
| `precondition_fan` | 0.098912540 | 0.241562006 |
| `baseline` | 0.100524575 | 0.238889616 |

Selected pilot change relative to baseline: **-15.98%**
on this screening set. This is not a 30-day result or a Kaggle leaderboard improvement.

The pilot is selected by mean score, then worst-case score and preset name. Baseline
is retained if it wins. The next shortlist contains baseline plus at most two variants.
The release default remains `baseline` until full holdout validation is complete;
the notebook selects its pilot preset explicitly.

| Scenario | Preset | Score | Comfort loss | Energy loss | Carbon loss | Occupied steps |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `building_train_1/fairbanks_1` | `baseline` | 0.238889616 | 0.081018766 | 0.061982978 | 0.095887873 | 313 |
| `building_train_1/fairbanks_1` | `fan_reset` | 0.238589970 | 0.071723428 | 0.066781836 | 0.100084706 | 313 |
| `building_train_1/fairbanks_1` | `precondition` | 0.237945229 | 0.075519457 | 0.063701197 | 0.098724576 | 313 |
| `building_train_1/fairbanks_1` | `precondition_fan` | 0.241562006 | 0.066363033 | 0.070279686 | 0.104919287 | 313 |
| `building_train_4/atlanta_5` | `baseline` | 0.029110531 | 0.019592277 | 0.007726494 | 0.001791760 | 469 |
| `building_train_4/atlanta_5` | `fan_reset` | 0.039814919 | 0.031038750 | 0.006875131 | 0.001901038 | 469 |
| `building_train_4/atlanta_5` | `precondition` | 0.029137727 | 0.019586870 | 0.007752953 | 0.001797903 | 469 |
| `building_train_4/atlanta_5` | `precondition_fan` | 0.038390052 | 0.030097003 | 0.006551337 | 0.001741712 | 469 |
| `building_train_4/denver_2` | `baseline` | 0.042991667 | 0.037729346 | 0.002137609 | 0.003124712 | 469 |
| `building_train_4/denver_2` | `fan_reset` | 0.044121685 | 0.036943582 | 0.003273242 | 0.003904861 | 469 |
| `building_train_4/denver_2` | `precondition` | 0.041448704 | 0.034836184 | 0.002700567 | 0.003911954 | 469 |
| `building_train_4/denver_2` | `precondition_fan` | 0.042005837 | 0.033060949 | 0.004046304 | 0.004898584 | 469 |
| `building_train_5/singapore_4` | `baseline` | 0.072913914 | 0.045590770 | 0.019224274 | 0.008098870 | 469 |
| `building_train_5/singapore_4` | `fan_reset` | 0.038259779 | 0.028744405 | 0.007301563 | 0.002213811 | 469 |
| `building_train_5/singapore_4` | `precondition` | 0.033957147 | 0.021494478 | 0.009716371 | 0.002746298 | 469 |
| `building_train_5/singapore_4` | `precondition_fan` | 0.041234747 | 0.029834069 | 0.008590800 | 0.002809878 | 469 |
| `building_train_8/phoenix_4` | `baseline` | 0.118717148 | 0.069638419 | 0.034849038 | 0.014229691 | 469 |
| `building_train_8/phoenix_4` | `fan_reset` | 0.101136267 | 0.062467017 | 0.028167554 | 0.010501695 | 469 |
| `building_train_8/phoenix_4` | `precondition` | 0.079816183 | 0.045444357 | 0.025436250 | 0.008935575 | 469 |
| `building_train_8/phoenix_4` | `precondition_fan` | 0.131370056 | 0.079134284 | 0.037182692 | 0.015053080 | 469 |

## Verification

- Eight policy test methods pass on two layouts, including exact action parity with
  the original baseline, state reset, four schedule-flag combinations, fallback,
  heating/cooling, fan hysteresis and economizer pressure telemetry.
- Four runner test methods pass: action errors, metric reconciliation, missing/conflicting
  results, resume integrity and full-episode rejection.
- Existing simulator regressions pass: four return-air tests and five boiler tests.
- Original evaluator CLI: `pid_water` and `transfer` both run two steps on each smoke layout
  with matching rewards. The headless runner completes ten smoke cells.
- Resume integration: reuse all ten cells; then retain a saved copy of one summary,
  rerun exactly that missing cell and reuse the other nine.
- Actual 17-step schedule trace crosses `(now, soon) = (0,0), (0,1), (1,1)`.
- Release builds twice with identical archive and notebook hashes. Packaged policy gives
  exactly the local policy actions across eight real simulator steps on each smoke layout.
- Kaggle remote harness has not been rerun in this session. The official interface/runner
  was observed and the earlier original baseline notebook ran its public example successfully.

## Files

- Import into Kaggle: `notebooks/smart_buildings_v1.ipynb`.
- Copy/paste option: `notebooks/smart_buildings_v1.py`.
- Release archive, manifest and checks: `artifacts/sb/r01-first/`.
- Baseline fallback: `artifacts/sb/r01-baseline/smart-buildings.ipynb`.
- Paired results: `results/sb/r01-screen/compare/comparison.json` and `.csv`.
- Shortlist: `results/sb/r01-screen/compare/shortlist.json`.
- Pilot selection: `submission/pilot_selection.json`.
- Test, runtime and regression logs: `results/sb/r01-evidence/`.

Code ZIP SHA-256: `6c85209d696b584bb365157f8fb12b0a7a201cebb2db885eb4eefd45522889f5`.

Notebook SHA-256: `75ee95615922b45704424e248912147dedfce691119989af8b3d1ef44905f53f`.

## Reproduce

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
& $py -m unittest smart_buildings.baselines.transfer_policy_test smart_buildings.team_eval_test
& $py -m smart_buildings.team_eval run --manifest docs/trien-khai/scenarios-v1.json --split screen --presets baseline precondition fan_reset precondition_fan --steps 1152 --results-dir results/sb/r01-screen --workers 3 --components --resume
& $py scripts/finalize_first_release.py results/sb/r01-screen
& $py submission/preflight.py artifacts/sb/r01-first
```

## Remaining validation and Kaggle

No policy scores have been computed or opened on the independent holdout buildings.
Only manifest/layout integrity was checked. SB-E04,
SB-P04, SB-K04 and scored Kaggle tasks remain separate from this provisional pilot.
Run `scripts/run_full_validation.ps1` to evaluate the locked shortlist on ten held-out
cases at 8,640 steps, followed by the twenty dev cases for the winner. Review that
evidence before changing the default or calling a candidate the final release.

Import the notebook into Kaggle, attach the competition input, choose CPU/Internet Off,
run it, then save a fully executed version before submitting. Confirm all three team
members, entry/team deadlines and current quotas on Kaggle. Those account-dependent
checks are pending because current browser access timed out. Save the notebook version,
submission ID and score after Kaggle actually grades it.

## Repository evidence

Compact evidence is tracked in [evidence/r01-first](evidence/r01-first/README.md), including all 20 scenario summaries, the paired comparison, release hashes and preflight. Large rollout data remain local.
