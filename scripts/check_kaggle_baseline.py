"""Validate notebook packaging and baseline parity on the real local simulator.

This checks the notebook's policy code, not Kaggle's remote gateway. The small
Policy base below reproduces the documented constructor/abstract method only.
The full official inference server is supplied by the competition on Kaggle.
"""

from abc import ABC, abstractmethod
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment


class Policy(ABC):
    def __init__(self, building_meta_data, action_spec):
        self.building_meta_data = building_meta_data
        self.action_spec = action_spec

    @abstractmethod
    def get_action(self, obs):
        raise NotImplementedError


def main():
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / "notebooks/pid_water_baseline.ipynb").read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    for relative, expected in notebook["metadata"]["baseline"]["source_sha256"].items():
        assert sha256((root / relative).read_bytes()).hexdigest() == expected
    cells = {cell["id"]: "".join(cell["source"]) for cell in notebook["cells"]}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
            assert cell["outputs"] == [] and cell["execution_count"] is None
    assert "smart_buildings.baselines" not in cells["original-water-reset"]
    namespace = {"smart_buildings_inference_server": SimpleNamespace(Policy=Policy)}
    for name in ("original-pid", "original-water-reset", "kaggle-policy"):
        exec(compile(cells[name], name, "exec"), namespace)
    candidate_class = namespace["TransferPolicy"]
    assert not candidate_class.__abstractmethods__
    for building, weather in (("building_train_1", "fairbanks_1"),
                              ("building_train_8", "singapore_7")):
        scenario = root / "smart_buildings/training_scenarios" / building / weather
        env = load_hybrid_environment(scenario / "config.gin")
        metadata = create_building_meta_data(env, scenario)
        spec = env.action_spec()
        reference = PIDWaterResetPolicy(metadata, spec)
        candidate = candidate_class(metadata, spec)
        assert candidate._baseline.RESET_FULL_K == reference.RESET_FULL_K == 4.0
        obs, _ = env.reset()
        for _ in range(6):
            expected = reference.get_action(obs)
            actual = candidate.get_action(obs)
            for key in ("continuous_action", "discrete_action"):
                np.testing.assert_array_equal(actual[key], expected[key])
                assert np.isfinite(actual[key]).all()
                assert actual[key].shape == spec[key].shape
                assert actual[key].dtype == spec[key].dtype
            assert (np.abs(actual["continuous_action"]) <= 1).all()
            assert np.isin(actual["discrete_action"], [0, 1]).all()
            obs, _, terminated, truncated, _ = env.step(actual)
            assert not terminated and not truncated
        print(f"PASS {building}/{weather}: notebook wrapper equals original pid_water, 6 steps")
    print("PASS notebook structure, source hashes, Python syntax, action shapes/dtypes/bounds")
    print("Kaggle inference server execution remains a separate online check.")


if __name__ == "__main__":
    main()
