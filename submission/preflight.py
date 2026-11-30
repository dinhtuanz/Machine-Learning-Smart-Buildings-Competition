"""Validate a release archive and notebook policy offline against local source."""

from abc import ABC, abstractmethod
import argparse
import ast
import hashlib
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


class Policy(ABC):
    def __init__(self,building_meta_data,action_spec):
        self.building_meta_data=building_meta_data
        self.action_spec=action_spec

    @abstractmethod
    def get_action(self,obs):
        raise NotImplementedError


def main(directory):
    from smart_buildings.baselines.transfer_policy import TransferPolicy
    from smart_buildings.evaluate import create_building_meta_data,load_hybrid_environment
    from smart_buildings.team_eval import atomic_json,digest,validate_action
    from submission.build_release import SOURCES
    directory=Path(directory)
    manifest=json.loads((directory / 'release_manifest.json').read_text())
    assert manifest['policy_sha256']==digest([ROOT / p for p in SOURCES])
    assert hashlib.sha256((directory/'code.zip').read_bytes()).hexdigest()==manifest['code_zip_sha256']
    assert hashlib.sha256((directory/'smart-buildings.ipynb').read_bytes()).hexdigest()==manifest['notebook_sha256']
    with zipfile.ZipFile(directory/'code.zip') as z:
        assert set(z.namelist())==set(manifest['files'])
        payload={name:z.read(name) for name in z.namelist()}
    for name,raw in payload.items():
        assert hashlib.sha256(raw).hexdigest()==manifest['files'][name]
    notebook=json.loads((directory/'smart-buildings.ipynb').read_text(encoding='utf-8'))
    assert notebook['nbformat']==4
    cells={c['id']:''.join(c['source']) for c in notebook['cells']}
    for c in notebook['cells']:
        if c['cell_type']=='code':
            ast.parse(''.join(c['source']))
            assert c['execution_count'] is None and c['outputs']==[]
    assert cells['controller'].encode()==payload['controller.py']
    assert 'SmartBuildingsInferenceServer(TransferPolicy).run' in cells['inference']
    assert 'competition_data_folder=str(data_root)' in cells['inference']
    assert not any(word in cells['controller'].lower() for word in ('chatgpt','openai','claude','ai-generated','as an ai','prompt'))
    namespace={'smart_buildings_inference_server':SimpleNamespace(Policy=Policy)}
    original_connect=socket.create_connection
    def network_disabled(*args,**kwargs):
        raise RuntimeError('Network disabled during preflight')
    socket.create_connection=network_disabled
    evidence=[]
    try:
        for cell in ('controller','policy'):
            exec(compile(cells[cell],cell,'exec'),namespace)
        for building,weather in (('building_train_1','fairbanks_1'),('building_train_8','phoenix_4')):
            scenario=ROOT / 'smart_buildings/training_scenarios' / building / weather
            env=load_hybrid_environment(scenario / 'config.gin')
            meta=create_building_meta_data(env,scenario)
            spec=env.action_spec()
            reference=TransferPolicy(meta,spec,preset=manifest['preset'])
            candidate=namespace['TransferPolicy'](meta,spec)
            obs,_=env.reset()
            for step in range(8):
                actual=candidate.get_action(obs)
                expected=reference.get_action(obs)
                validate_action(actual,spec)
                for key in actual:
                    np.testing.assert_array_equal(actual[key],expected[key])
                obs,_,terminated,truncated,_=env.step(actual)
                assert not terminated and not truncated
            for index, offset in enumerate((0.,.5,3.,-.5,-3.,1.9,.1,0.)):
                probe=obs.copy()
                for flag in ('comfort_mode_now','comfort_mode_soon'):
                    field=reference._schedule_indices.get(flag)
                    if field is not None:
                        probe[field]=float(index % 2)
                low,high=reference._control_band(probe)
                target=low-offset if offset>=0 else high-offset
                for ctrl in reference.ahu_controllers:
                    for _,field,_ in ctrl['zones']:
                        probe[field]=(target-reference.zone_air_temperature_sensor_mean)/reference.zone_air_temperature_sensor_std
                actual=candidate.get_action(probe)
                expected=reference.get_action(probe)
                validate_action(actual,spec)
                for key in actual:
                    np.testing.assert_array_equal(actual[key],expected[key])
            evidence.append({'case':building+'/'+weather,'steps':8,'synthetic_heating_cooling_schedule_cases':8,
                             'parity':'exact','contract':'passed'})
    finally:
        socket.create_connection=original_connect
    result={'status':'passed','preset':manifest['preset'],'code_zip_sha256':manifest['code_zip_sha256'],
            'notebook_sha256':manifest['notebook_sha256'],'cases':evidence,
            'network':'no external connection allowed during policy checks',
            'official_remote_server_execution':'not executed locally; test on Kaggle before submit',
            'leaderboard_score':None}
    atomic_json(directory / 'preflight.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    main(parser.parse_args().directory)
