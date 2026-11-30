# SB-E02 - Headless evaluation and paired scorer

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

run/compare implement process isolation, action validation, component reconciliation, atomic summaries, SHA-256 provenance and resume. Smoke produces 10 valid summaries across two layouts, including pid_water/baseline exact score parity. Resume reuses all 10. A second integration check renamed one saved summary: exactly nine results were reused and only the missing case was rerun successfully. The full-episode gate also rejected actual 2-step smoke output. Unit tests reject NaN/wrong shape/bounds, incorrect reward totals, missing/conflicting results and short full-episode comparisons. Windows sandbox requires elevated process permissions for ProcessPool; ordinary user shell is unaffected.

Evidence: `smart_buildings/team_eval.py; smart_buildings/team_eval_test.py; results/sb/r01-evidence/runner-tests.log; results/sb/r01-evidence/resume.log; results/sb/r01-evidence/resume-missing.log; results/sb/r01-evidence/full-gate.log`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python -m unittest smart_buildings.team_eval_test
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.
