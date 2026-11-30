"""Select and package a provisional pilot after the complete screening table."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.team_eval import atomic_json, compare, digest
from submission.build_release import SOURCES, build


def main(run_dir):
    run_dir=Path(run_dir)
    manifest=ROOT/'docs/trien-khai/scenarios-v1.json'
    args=argparse.Namespace(manifest=str(manifest),split='screen',presets=list(TransferPolicy.PRESETS),
                            results_dir=[str(run_dir)],reference='baseline',require_full=False,
                            output_dir=str(run_dir/'compare'))
    if compare(args):
        raise RuntimeError('Screening incomplete; no pilot selection was made')
    table=json.loads((run_dir/'compare/comparison.json').read_text())
    if any(row['occupied_steps']<=0 for row in table['rows']):
        raise RuntimeError('Screening has unoccupied scenarios; rerun the entire table at 2016 steps')
    expected_hash=digest([ROOT / p for p in SOURCES])
    if any(row['policy_sha256']!=expected_hash for row in table['rows']):
        raise RuntimeError('Source changed since screening; do not package an unevaluated policy')
    ranking=table['summaries']
    winner=ranking[0]['preset']
    baseline=next(r for r in ranking if r['preset']=='baseline')
    best=ranking[0]
    candidates=[r for r in ranking if r['preset']!='baseline'][:2]
    entries=[baseline]+candidates
    metadata=json.loads((run_dir/'run_manifest.json').read_text())
    shortlist={'schema_version':1,'round':'r01','steps':table['steps'][0],
               'manifest_sha256':metadata['manifest_sha256'],'simulator_sha256':metadata['simulator_sha256'],
               'source_revision':metadata['source_revision'],'comparison_path':str(run_dir/'compare/comparison.json'),
               'ranking':ranking,'entries':[dict(row,config=metadata['configs'][row['preset']],
                                               policy_sha256=metadata['policy_sha256'][row['preset']]) for row in entries]}
    atomic_json(run_dir/'compare/shortlist.json',shortlist)
    selection={'schema_version':1,'round':'r01','status':'provisional-pilot',
               'selection_level':'screen-only; full-episode holdout not performed',
               'winner_preset':winner,'policy_sha256':expected_hash,
               'screen_steps':table['steps'][0],'screen_cases':5,
               'baseline_score':baseline['mean_score'],'candidate_score':best['mean_score'],
               'relative_change_percent':100*(best['mean_score']/baseline['mean_score']-1),
               'comparison_path':str(run_dir/'compare/comparison.json'),
               'holdout_opened':False,'leaderboard_score':None,'target_status':'UNVERIFIED'}
    atomic_json(ROOT/'submission/pilot_selection.json',selection)
    output=ROOT/'artifacts/sb/r01-first'
    release=build(winner,output)
    rebuild=build(winner,ROOT/'artifacts/sb/r01-first-rebuild')
    assert release['code_zip_sha256']==rebuild['code_zip_sha256']
    assert release['notebook_sha256']==rebuild['notebook_sha256']
    shutil.copyfile(output/'smart-buildings.ipynb',ROOT/'notebooks/smart_buildings_v1.ipynb')
    shutil.copyfile(output/'smart-buildings.py',ROOT/'notebooks/smart_buildings_v1.py')
    atomic_json(output/'pilot_selection.json',selection)
    print(json.dumps(selection,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir')
    main(parser.parse_args().run_dir)
