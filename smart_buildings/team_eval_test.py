"""Checks for action rejection, score reconciliation and comparison integrity."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import numpy as np

from smart_buildings.team_eval import ROOT, atomic_json, can_resume, compare, validate_action, validate_summary


def summary(case="b/w", preset="baseline"):
    return {"status": "ok", "case": case, "policy": preset, "total_steps": 2,
            "total_reward": -.6, "avg_reward": -.3, "score": .3,
            "comfort_loss": .1, "energy_loss": .1, "carbon_loss": .1,
            "seconds_per_step": .01, "wall_seconds": 1., "occupied_steps": 1,
            "case_sha256": "input", "policy_sha256": "policy", "simulator_sha256": "sim",
            "config": {}}


class EvaluationTest(unittest.TestCase):
    def test_action_rejects_nan_shape_dtype_bounds(self):
        spec = {key: SimpleNamespace(shape=(2,)) for key in ("continuous_action", "discrete_action")}
        for bad in (np.array([np.nan, 0], np.float32), np.zeros(1, np.float32),
                    np.zeros(2, np.float64), np.array([2,0],np.float32)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_action({"continuous_action": bad, "discrete_action": np.zeros(2,np.int32)}, spec)

    def test_score_and_component_reconciliation(self):
        row = summary()
        validate_summary(row,2)
        for field, value in (("score", .4), ("total_steps",1), ("energy_loss",-1), ("avg_reward",float("nan"))):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_summary({**row, field:value},2)

    def test_resume_requires_fingerprints_and_components(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "results") as folder:
            root=Path(folder)
            atomic_json(root / "summary.json",summary())
            meta={"steps":2,"inputs":{"b/w":"input"},"policy_sha256":{"baseline":"policy"},
                  "simulator_sha256":"sim","configs":{"baseline":{}},"components":False}
            self.assertTrue(can_resume(root,meta,"b/w","baseline"))
            self.assertFalse(can_resume(root,{**meta,"steps":3},"b/w","baseline"))
            self.assertFalse(can_resume(root,{**meta,"components":True},"b/w","baseline"))

    def test_compare_rejects_short_missing_conflicting_and_mixed_runs(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "results") as folder:
            root=Path(folder)
            manifest=root / "cases.json"
            atomic_json(manifest,{"smoke":["b/w"]})
            run=root / "run"
            meta={"steps":2,"inputs":{"b/w":"input"},"policy_sha256":{"baseline":"policy"},
                  "simulator_sha256":"sim","configs":{"baseline":{}},"python":"3.12",
                  "packages":{},"platform":"test"}
            atomic_json(run / "run_manifest.json",meta)
            atomic_json(run / "b/w/baseline/summary.json",summary())
            args=argparse.Namespace(manifest=str(manifest),split="smoke",presets=["baseline"],
                                    results_dir=[str(run)],reference="baseline",require_full=False,
                                    output_dir=str(root / "compare"))
            self.assertEqual(compare(args),0)
            args.require_full=True
            self.assertEqual(compare(args),1)
            args.require_full=False
            args.presets=["baseline","precondition"]
            self.assertEqual(compare(args),1)
            args.presets=["baseline"]
            other=root / "other"
            atomic_json(other / "run_manifest.json",meta)
            atomic_json(other / "b/w/baseline/summary.json",{**summary(),"wall_seconds":2.})
            args.results_dir.append(str(other))
            self.assertEqual(compare(args),1)
            atomic_json(other / "run_manifest.json",{**meta,"simulator_sha256":"other"})
            atomic_json(other / "b/w/baseline/summary.json",{**summary(),"simulator_sha256":"other"})
            self.assertEqual(compare(args),1)


if __name__ == "__main__":
    unittest.main()
