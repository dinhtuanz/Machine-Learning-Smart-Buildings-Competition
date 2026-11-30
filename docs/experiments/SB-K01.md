# SB-K01 - Kaggle contract and account checks

- Status: BLOCKED
- Date: 2026-11-30 (Asia/Saigon)
- Round: r01
- Owner: implementation session for the three team roles
- Git: implementation originally measured without commits; now versioned on `dinhtuanz/first-kaggle-pilot`
- Target score status: UNVERIFIED

## Work and evidence

Policy interface and official runner were observed in the previous Kaggle session on 2026-11-29 and the baseline notebook successfully ran its public example. Current browser access timed out. Team membership, exact current deadlines, quota and current template version remain unverified. No account changes or submissions have been made.

Evidence: `submission/kaggle_contract.json`.

## Reproduce

Use `.venv/Scripts/python.exe` from the repository root.

```text
See submission/kaggle_contract.json
```

## Limits

This record does not claim a 30-scenario full-episode evaluation or a Kaggle leaderboard result. Source fingerprints and raw outcomes are stored in each run manifest.

## Account-dependent work

Current Kaggle browser access timed out. Complete the account/team/deadline checks and actual submission from an authenticated Kaggle session; local package preparation can continue independently.

## Day 1 acceptance recheck

`BLOCKED` at revision `238315293f38793da8105c5f8b5ef31600c6bcce`. The public Overview lists a nine-hour CPU notebook limit and Internet disabled. Its entry and merger date is 3 January 2027 at 23:59 UTC (4 January at 06:59 in Vietnam). The 29 November platform snapshot records 3 December 2026 at 23:59:59 UTC (4 December at 06:59:59 in Vietnam). Use the earlier date for planning while the discrepancy is open. The same snapshot records 5 daily submissions, 2 scored submissions, a maximum team size of 5 and `submission.parquet` as the expected filename. [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) · [Local platform snapshot](../../results/public-leaderboard-2026-11-29T054444Z.json)

The browser connection was unavailable during the recheck and no authenticated Kaggle Team view was verified. A team member with an authenticated session needs to open Team and confirm the three members, verify the deadlines and submission limits in the current competition settings, and capture the official notebook version and harness output path and schema. Update the pending fields in the contract with sources and verification time. [Kaggle Team](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/team) · [Contract](../../submission/kaggle_contract.json)
