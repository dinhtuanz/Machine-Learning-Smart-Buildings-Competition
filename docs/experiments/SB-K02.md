# SB-K02 - Offline notebook and deterministic release

- Status: DONE
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

Baseline archive builds twice with identical hashes. Compact policy source has no conversation text or assistant instructions; technical implementation and source/license attribution are retained. Notebook wrapper uses the official Policy interface and named preset. Baseline preflight passes real local simulator parity on both layouts. Selected pilot also passes offline preflight, including heating/cooling/schedule fixtures. The named-preset notebook and fallback are available; actual online execution belongs to SB-K03. Full official gateway remains an online Kaggle check.

Evidence: `artifacts/sb/r01-baseline/release_manifest.json; artifacts/sb/r01-baseline/preflight.json`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
python submission/build_release.py --preset baseline --output-dir artifacts/sb/r01-baseline
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.

## First pilot evidence

See `docs/experiments/FIRST-RELEASE.md` for the completed measured table, provisional selection and package preflight. Account/remote-harness verification remains pending.
