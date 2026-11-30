# SB-E03 - First screening round

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

Completed 5 cases x 4 presets at 1152 steps with 3 workers and components enabled. All 20 results pass metric, fingerprint and positive-occupancy checks. Shortlist and provisional pilot selection are saved. No holdout policy scores were computed.

Evidence: `results/sb/r01-screen/; results/sb/r01-evidence/screen.log`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python -m smart_buildings.team_eval run --manifest docs/trien-khai/scenarios-v1.json --split screen --presets baseline precondition fan_reset precondition_fan --steps 1152 --results-dir results/sb/r01-screen --workers 3 --components
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.

## First pilot evidence

See `docs/experiments/FIRST-RELEASE.md` for the completed measured table, provisional selection and package preflight. Account/remote-harness verification remains pending.
