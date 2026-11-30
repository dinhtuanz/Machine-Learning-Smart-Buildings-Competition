"""Record an actual simulator transition into the 60-minute preconditioning window."""

import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.evaluate import create_building_meta_data,load_hybrid_environment
from smart_buildings.team_eval import atomic_json,validate_action


def main():
    scenario=ROOT/'smart_buildings/training_scenarios/building_train_1/fairbanks_1'
    config=(scenario/'config.gin').read_text()
    original="start_timestamp = '2023-01-01 06:00'"
    assert original in config
    config=config.replace(original,"start_timestamp = '2023-01-03 04:55:00-08:00'",1)
    output=ROOT/'results/sb/r01-precondition-trace'
    output.mkdir(parents=True,exist_ok=True)
    path=output/'config.gin'
    path.write_text(config)
    env=load_hybrid_environment(path)
    env.metrics_path=None
    metadata=create_building_meta_data(env,scenario)
    spec=env.action_spec()
    policy=TransferPolicy(metadata,spec,preset='precondition')
    obs,_=env.reset()
    rows=[]
    for step in range(17):
        action=policy.get_action(obs)
        validate_action(action,spec)
        rows.append({'step':step,'timestamp':str(env.building.current_timestamp),
                     'now':float(obs[policy._schedule_indices['comfort_mode_now']]),
                     'soon':float(obs[policy._schedule_indices['comfort_mode_soon']]),
                     'band':list(policy._control_band(obs)),
                     'ahu_run':action['discrete_action'][:-1].tolist(),
                     'water_temperature_action':float(action['continuous_action'][policy.water_temp_idx])})
        obs,_,terminated,truncated,_=env.step(action)
        assert not terminated and not truncated
    flags={(row['now'],row['soon']) for row in rows}
    assert {(0.,0.),(0.,1.),(1.,1.)} <= flags, flags
    atomic_json(output/'trace.json',{'preset':'precondition','steps':17,'rows':rows,
                                    'purpose':'schedule transition check, not a score benchmark'})
    print(json.dumps({'flags':sorted(flags),'steps':len(rows),'path':str(output/'trace.json')}))


if __name__=='__main__':
    main()
