"""Write the pilot handoff from measured results and verified package files."""

import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    selection=json.loads((ROOT/'submission/pilot_selection.json').read_text())
    run=ROOT/'results/sb/r01-screen'
    table=json.loads((run/'compare/comparison.json').read_text())
    package=json.loads((ROOT/'artifacts/sb/r01-first/release_manifest.json').read_text())
    preflight=json.loads((ROOT/'artifacts/sb/r01-first/preflight.json').read_text())
    assert preflight['status']=='passed'
    ranking='\n'.join(f"| `{r['preset']}` | {r['mean_score']:.9f} | {r['worst_case_score']:.9f} |" for r in table['summaries'])
    rows='\n'.join(f"| `{r['case']}` | `{r['policy']}` | {r['score']:.9f} | {r['comfort_loss']:.9f} | {r['energy_loss']:.9f} | {r['carbon_loss']:.9f} | {r['occupied_steps']} |" for r in sorted(table['rows'],key=lambda r:(r['case'],r['policy'])))
    text=f'''# First release - screening pilot

- Date: 2026-11-30 (Asia/Saigon).
- Candidate: **`{selection['winner_preset']}`**.
- Scope: first runnable candidate for a Kaggle trial; not the final validated policy.
- Git: original measurements use the source hashes recorded in each run manifest.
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
{ranking}

Selected pilot change relative to baseline: **{selection['relative_change_percent']:+.2f}%**
on this screening set. This is not a 30-day result or a Kaggle leaderboard improvement.

The pilot is selected by mean score, then worst-case score and preset name. Baseline
is retained if it wins. The next shortlist contains baseline plus at most two variants.
The release default remains `baseline` until full holdout validation is complete;
the notebook selects its pilot preset explicitly.

| Scenario | Preset | Score | Comfort loss | Energy loss | Carbon loss | Occupied steps |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
{rows}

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

Code ZIP SHA-256: `{package['code_zip_sha256']}`.

Notebook SHA-256: `{package['notebook_sha256']}`.

## Reproduce

```powershell
$py = '.\\.venv\\Scripts\\python.exe'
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
'''
    destination=ROOT/'docs/experiments/FIRST-RELEASE.md'
    destination.write_text(text,encoding='utf-8',newline='\n')
    for code in ('SB-E03','SB-K02'):
        path=ROOT/'docs/experiments'/f'{code}.md'
        content=path.read_text(encoding='utf-8').replace('Status: IN_PROGRESS','Status: DONE')
        if code=='SB-E03':
            content=content.replace('Running 5 cases x 4 presets at 1152 steps, 3 workers and components enabled. No holdout results have been inspected. Shortlist and pilot selection will be written only after all 20 results pass the scorer and occupied_steps gate.',
                                    'Completed 5 cases x 4 presets at 1152 steps with 3 workers and components enabled. All 20 results pass metric, fingerprint and positive-occupancy checks. Shortlist and provisional pilot selection are saved. No holdout policy scores were computed.')
        else:
            content=content.replace('Selected pilot preflight will follow screening.',
                                    'Selected pilot also passes offline preflight, including heating/cooling/schedule fixtures. The named-preset notebook and fallback are available; actual online execution belongs to SB-K03.')
        content+='\n## First pilot evidence\n\nSee `docs/experiments/FIRST-RELEASE.md` for the completed measured table, provisional selection and package preflight. Account/remote-harness verification remains pending.\n'
        path.write_text(content,encoding='utf-8')
    (ROOT/'submission/FIRST-RELEASE.md').write_text(
        '# First Kaggle pilot\n\nImport `notebooks/smart_buildings_v1.ipynb`.\n\n'
        +f'Preset: `{selection["winner_preset"]}`. Screening only; no leaderboard score yet.\n\n'
        +'See [measured report](../docs/experiments/FIRST-RELEASE.md) and [upload instructions](README.md).\n',
        encoding='utf-8')
    print(destination)


if __name__=='__main__':
    main()
