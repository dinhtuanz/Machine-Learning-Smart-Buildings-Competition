param(
    [int]$Workers = 2
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
$pythonPath = Join-Path $repoRoot '.venv\Scripts\python.exe'
$manifestPath = 'docs/trien-khai/scenarios-v1.json'
$shortlistPath = 'results/sb/r01-screen/compare/shortlist.json'
if (-not (Test-Path -LiteralPath $shortlistPath)) {
    throw 'Complete the screening table and shortlist first.'
}
$shortlist = Get-Content -LiteralPath $shortlistPath -Raw | ConvertFrom-Json
$presets = @($shortlist.entries | ForEach-Object { $_.preset })
if ($presets.Count -lt 1) { throw 'No valid presets in shortlist.' }
$env:MPLBACKEND = 'Agg'
$env:MPLCONFIGDIR = Join-Path $repoRoot '.venv\matplotlib-cache'

& $pythonPath -m smart_buildings.team_eval run --manifest $manifestPath --split holdout --presets $presets --steps 8640 --results-dir results/sb/r01-holdout --workers $Workers --resume
if ($LASTEXITCODE -ne 0) { throw 'Holdout run is incomplete. Read per-case logs and resume.' }
& $pythonPath -m smart_buildings.team_eval compare --manifest $manifestPath --split holdout --presets $presets --results-dir results/sb/r01-holdout --reference baseline --require-full --output-dir results/sb/r01-holdout/compare
if ($LASTEXITCODE -ne 0) { throw 'Holdout comparison failed validation.' }

$comparison = Get-Content -LiteralPath 'results/sb/r01-holdout/compare/comparison.json' -Raw | ConvertFrom-Json
$winner = ($comparison.summaries | Sort-Object mean_score, worst_case_score, preset | Select-Object -First 1).preset
if (-not $winner) { throw 'No validated holdout winner.' }
& $pythonPath -m smart_buildings.team_eval run --manifest $manifestPath --split dev --presets $winner --steps 8640 --results-dir results/sb/r01-dev --workers $Workers --resume
if ($LASTEXITCODE -ne 0) { throw 'Development run is incomplete. Read logs and resume.' }
& $pythonPath -m smart_buildings.team_eval compare --manifest $manifestPath --split all --presets $winner --results-dir results/sb/r01-holdout results/sb/r01-dev --require-full --output-dir results/sb/r01-full
if ($LASTEXITCODE -ne 0) { throw 'The final 30-case table is incomplete.' }
Write-Output "Full validation complete. Winner: $winner. Review results/sb/r01-full/comparison.json before selecting the release default."
