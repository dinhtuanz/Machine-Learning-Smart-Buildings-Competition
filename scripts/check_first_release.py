"""Final source, evidence and notebook consistency checks for the first pilot."""

import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    for relative in ('smart_buildings/baselines/transfer_policy.py','smart_buildings/baselines/pid_plus.py',
                     'smart_buildings/team_eval.py','smart_buildings/team_eval_test.py',
                     'submission/build_release.py','submission/preflight.py'):
        ast.parse((ROOT/relative).read_text(encoding='utf-8'))
    selection=json.loads((ROOT/'submission/pilot_selection.json').read_text())
    output=ROOT/'artifacts/sb/r01-first'
    release=json.loads((output/'release_manifest.json').read_text())
    preflight=json.loads((output/'preflight.json').read_text())
    assert selection['winner_preset']==release['preset']==preflight['preset']
    assert preflight['status']=='passed'
    assert preflight['code_zip_sha256']==release['code_zip_sha256']
    assert preflight['notebook_sha256']==release['notebook_sha256']
    assert selection['policy_sha256']==release['policy_sha256']
    assert release['notebook_sha256']==hashlib.sha256((ROOT/'notebooks/smart_buildings_v1.ipynb').read_bytes()).hexdigest()
    assert release['code_zip_sha256']==json.loads((ROOT/'artifacts/sb/r01-first-rebuild/release_manifest.json').read_text())['code_zip_sha256']
    assert selection['leaderboard_score'] is None
    assert selection['holdout_opened'] is False
    report=ROOT/'docs/experiments/FIRST-RELEASE.md'
    assert report.is_file()
    print('PASS source syntax, selected preset, preflight, notebook copy, deterministic archive and score provenance')


if __name__=='__main__':
    main()
