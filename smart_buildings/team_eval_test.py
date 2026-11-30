"""Tests for the headless runner and the day-two smoke pair."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from smart_buildings import team_eval
from smart_buildings.smart_control.utils.rl_types import bounded_spec


class TeamEvalTest(unittest.TestCase):

    def setUp(self):
        self.spec = {
            "continuous_action": bounded_spec((2,), np.float32, -1, 1),
            "discrete_action": bounded_spec((1,), np.int32, 0, 1),
        }
        self.action = {
            "continuous_action": np.array([-1, 1], dtype=np.float32),
            "discrete_action": np.array([1], dtype=np.int32),
        }

    def test_action_validation(self):
        team_eval.validate_action(self.action, self.spec)
        for key, value, message in (
            ("continuous_action", np.array([0], np.float32), "shape"),
            ("continuous_action", np.zeros(2, np.float64), "dtype"),
            ("continuous_action", np.array([0, np.nan], np.float32), "non-finite"),
            ("continuous_action", np.array([0, 1.1], np.float32), "bounds"),
            ("discrete_action", np.array([0.5], np.float32), "dtype"),
            ("discrete_action", np.array([2], np.int32), "bounds"),
        ):
            with self.subTest(key=key, message=message):
                with self.assertRaisesRegex(ValueError, message):
                    team_eval.validate_action(self.action | {key: value}, self.spec)

    def test_invalid_action_is_logged_before_environment_steps(self):
        env = Mock()
        env.action_spec.return_value = self.spec
        tracker = Mock()
        policy = Mock()
        policy.get_action.return_value = self.action | {
            "continuous_action": np.array([0, np.nan], np.float32),
        }
        with TemporaryDirectory() as directory:
            job = team_eval.Rollout(
                Path(directory),
                Path(directory),
                "building/weather",
                "baseline",
                2,
                True,
                "case-hash",
                "policy-hash",
                "simulator-hash",
                None,
            )
            with (
                patch.object(
                    team_eval.evaluate, "load_hybrid_environment", return_value=env
                ),
                patch.object(
                    team_eval.evaluate, "SimulationTracker", return_value=tracker
                ),
                patch.object(
                    team_eval.evaluate, "create_building_meta_data", return_value={}
                ),
                patch.object(team_eval, "TransferPolicy", return_value=policy),
                redirect_stderr(StringIO()),
            ):
                self.assertFalse(team_eval.run_case(job))
            tracker.step.assert_not_called()
            case_dir = Path(directory) / job.case / job.preset
            summary = json.loads((case_dir / "summary.json").read_bytes())
            self.assertEqual(summary["status"], "error")
            self.assertEqual(summary["total_steps"], 0)
            self.assertIn("Invalid action at step 1", summary["error"])
            self.assertIn(
                "non-finite", (case_dir / "run.log").read_text(encoding="utf-8")
            )
            self.assertFalse((case_dir / "reward_components.csv").exists())

    def test_nonzero_score_and_component_contract(self):
        components = [
            dict(zip(team_eval.NORMALIZED_COMPONENTS, row, strict=True))
            for row in [(-0.5, 0.25, 0.125), (0.0, 0.125, 0.25)]
        ]
        tracker = SimpleNamespace(
            rewards=[float(np.float32(-0.375)), float(np.float32(-0.075))],
            occupancy=[1.0, 0.0],
            reward_components=components,
            productivity_weight=0.6,
            energy_weight=0.2,
            carbon_weight=0.2,
        )
        metrics = team_eval.rollout_metrics(tracker, 2)
        for key, expected in {
            "total_reward": -0.45,
            "avg_reward": -0.225,
            "score": 0.225,
            "comfort_loss": 0.15,
            "energy_loss": 0.0375,
            "carbon_loss": 0.0375,
        }.items():
            self.assertAlmostEqual(metrics[key], expected)
        self.assertEqual(metrics["occupied_steps"], 1)
        with self.assertRaisesRegex(ValueError, "ended after 2 of 3"):
            team_eval.rollout_metrics(tracker, 3)
        tracker.rewards[0] = -0.25
        with self.assertRaisesRegex(ValueError, "does not match weighted components"):
            team_eval.rollout_metrics(tracker, 2)
        tracker.rewards[0] = 0.375
        with self.assertRaisesRegex(ValueError, "Unexpected sign"):
            team_eval.rollout_metrics(tracker, 2)

    def test_manifest_union_and_empty_split(self):
        manifest = {
            "id": "generated-v2",
            "scenarios_dir": "results/sb/r02-inputs/scenarios",
            "dev": [],
            "holdout": ["building_1800/phoenix_2"],
        }
        folder, cases = team_eval.read_scenarios(manifest, "all")
        self.assertEqual(folder, team_eval.ROOT / manifest["scenarios_dir"])
        self.assertEqual(cases, manifest["holdout"])
        with self.assertRaisesRegex(ValueError, "split 'dev' is empty"):
            team_eval.read_scenarios(manifest, "dev")
        with self.assertRaisesRegex(ValueError, "duplicate pairs"):
            team_eval.read_scenarios(manifest | {"dev": manifest["holdout"]}, "all")

    def test_cli_smoke_on_both_layouts(self):
        original_validate = team_eval.validate_action
        actions = []

        def record_action(action, spec):
            original_validate(action, spec)
            actions.append({key: values.copy() for key, values in action.items()})

        with TemporaryDirectory() as directory:
            output_dir = Path(directory)
            stdout, stderr = StringIO(), StringIO()
            with (
                patch.object(team_eval, "validate_action", side_effect=record_action),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                status = team_eval.main(
                    [
                        "run",
                        "--manifest",
                        "docs/trien-khai/scenarios-v1.json",
                        "--split",
                        "smoke",
                        "--presets",
                        "pid_water",
                        "baseline",
                        "--steps",
                        "2",
                        "--results-dir",
                        directory,
                        "--components",
                    ]
                )
            self.assertEqual(status, 0, stdout.getvalue() + stderr.getvalue())
            self.assertEqual(len(actions), 8)
            manifest = json.loads((output_dir / "run_manifest.json").read_bytes())
            self.assertEqual(manifest["workers"], 1)
            self.assertEqual(len(manifest["cases"]), 2)
            for index, (case, shape) in enumerate(
                zip(manifest["cases"], (92, 71), strict=True)
            ):
                with self.subTest(case=case):
                    result = {}
                    for preset in ("pid_water", "baseline"):
                        case_dir = output_dir / case / preset
                        summary = json.loads((case_dir / "summary.json").read_bytes())
                        self.assertEqual(summary["total_steps"], 2)
                        self.assertEqual(summary["status"], "ok")
                        self.assertEqual(
                            summary["case_sha256"],
                            manifest["inputs"][case]["case_sha256"],
                        )
                        self.assertEqual(
                            summary["policy_sha256"],
                            manifest["presets"][preset]["policy_sha256"],
                        )
                        data = (case_dir / "reward_components.csv").read_bytes()
                        result[preset] = (summary["score"], data)
                    self.assertEqual(result["pid_water"], result["baseline"])
                    for step in range(2):
                        reference = actions[index * 4 + step]
                        candidate = actions[index * 4 + 2 + step]
                        self.assertEqual(reference["continuous_action"].shape, (shape,))
                        for key in reference:
                            np.testing.assert_array_equal(
                                candidate[key], reference[key]
                            )


if __name__ == "__main__":
    unittest.main()
