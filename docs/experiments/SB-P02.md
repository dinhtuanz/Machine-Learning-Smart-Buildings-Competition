# SB-P02 - Schedule preconditioning

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

The precondition preset selects comfort whenever comfort_mode_now or comfort_mode_soon is one; otherwise eco. Invalid or missing flags fall back to baseline. AHU/VAV and water reset use the same effective band. Four flag combinations and heating/cooling actions pass fixture tests on both layouts. An actual 17-step simulator trace from 04:55 through 06:15 on a working day covers flags (0,0), (0,1), (1,1), with the active band recorded at each step.

Evidence: `results/sb/r01-precondition-trace/trace.json`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python scripts/trace_precondition.py
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.
