# SB-P03 - Demand-driven fan pressure

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

fan_reset and precondition_fan use 200 Pa start, +100 Pa after 3 demand steps, -50 Pa after 6 low-demand steps, recovery at >=2 K and per-AHU state. Native pressure ranges come from each AHU normalizer; missing maps fall back to baseline. Economizer reads the chosen pressure. Tests cover hysteresis, reset, bounds, independent AHUs and HWS parity.

Evidence: `smart_buildings/baselines/transfer_policy.py; results/sb/r01-final-smoke/`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python -m unittest smart_buildings.baselines.transfer_policy_test
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.
