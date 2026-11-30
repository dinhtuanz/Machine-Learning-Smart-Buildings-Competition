"""Action and episode parity with the starter kit on both smoke layouts."""

import json
from pathlib import Path
import unittest

import gin
import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.evaluate import (
    POLICY_MAP,
    create_building_meta_data,
    load_hybrid_environment,
)


class TransferPolicyTest(unittest.TestCase):
    def assert_action_equal(self, expected, actual, action_spec):
        self.assertEqual(actual.keys(), action_spec.keys())
        for key, spec in action_spec.items():
            self.assertEqual(actual[key].shape, spec.shape)
            self.assertEqual(actual[key].dtype, spec.dtype)
            self.assertTrue(np.isfinite(actual[key]).all())
            np.testing.assert_array_equal(actual[key], expected[key], err_msg=key)

        continuous = actual["continuous_action"]
        self.assertTrue(np.all((-1.0 <= continuous) & (continuous <= 1.0)))
        self.assertTrue(np.isin(actual["discrete_action"], (0, 1)).all())

    def test_baseline_parity_on_smoke_layouts(self):
        repo_dir = Path(__file__).resolve().parents[2]
        manifest_path = repo_dir / "docs/trien-khai/scenarios-v1.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.addCleanup(gin.clear_config)

        for scenario in manifest["smoke"]:
            with self.subTest(scenario=scenario):
                scenario_dir = repo_dir / manifest["scenarios_dir"] / scenario
                env = load_hybrid_environment(scenario_dir / "config.gin")
                env.metrics_path = None
                obs, _ = env.reset()
                metadata = create_building_meta_data(env, scenario_dir)
                self.check_episode(obs, metadata, env.action_spec())

    def check_episode(self, obs, metadata, action_spec):
        reference = PIDWaterResetPolicy(metadata, action_spec)
        default = TransferPolicy(metadata, action_spec)
        explicit = TransferPolicy(metadata, action_spec, preset="baseline")
        self.assertEqual(default.preset, explicit.preset)
        self.assertEqual(reference.RESET_FULL_K, 4.0)
        self.assertEqual(default.RESET_FULL_K, reference.RESET_FULL_K)

        # Use weekday comfort hours and the public normalization metadata so
        # the fixtures exercise the intended demand on each distinct layout.
        obs = obs.copy()
        fields = metadata["observation_field_names"]
        work_hour = (metadata["morning_start_hour"] + metadata["evening_start_hour"]) / 2
        for prefix, phase in (("hod", work_hour / 24), ("dow", 2.5 / 7)):
            obs[fields.index(f"{prefix}_sin_000")] = np.sin(2 * np.pi * phase)
            obs[fields.index(f"{prefix}_cos_000")] = np.cos(2 * np.pi * phase)

        low, high = metadata["comfort_temp_window"]
        normalization = metadata["observation_normalization_metadata"][
            "zone_air_temperature_sensor"
        ]
        temperatures = (low - 0.5, low - 1.0, (low + high) / 2, high + 0.75, high + 1.0)
        water_index = metadata["water_indices"][0]
        first_action = None

        for step, kelvin in enumerate(temperatures):
            with self.subTest(step=step, kelvin=kelvin):
                obs[metadata["zone_temp_indices"]] = (
                    (kelvin - normalization["sample_mean"]) / normalization["sample_std"]
                )
                expected = reference.get_action(obs)
                for policy in (default, explicit):
                    self.assert_action_equal(expected, policy.get_action(obs), action_spec)
                    self.assertEqual(policy.pid_state, reference.pid_state)

                in_band = low <= kelvin <= high
                np.testing.assert_array_equal(expected["discrete_action"], int(not in_band))
                if kelvin < low:
                    self.assertGreater(expected["continuous_action"][water_index], -1.0)
                else:
                    self.assertEqual(expected["continuous_action"][water_index], -1.0)
                if step == 0:
                    first_obs, first_action = obs.copy(), expected

        self.assertTrue(any(state["integral"] != 0.0 for state in default.pid_state.values()))
        fresh = TransferPolicy(metadata, action_spec)
        reference = PIDWaterResetPolicy(metadata, action_spec)
        self.assert_action_equal(first_action, reference.get_action(first_obs), action_spec)
        for policy in (default, explicit):
            policy.reset()
            self.assertEqual(policy.pid_state, fresh.pid_state)
            self.assertEqual(policy._water_integral, fresh._water_integral)
            self.assertEqual(policy._last_efforts, fresh._last_efforts)
            self.assert_action_equal(first_action, policy.get_action(first_obs), action_spec)
            self.assertEqual(policy.pid_state, reference.pid_state)
        self.assert_action_equal(first_action, fresh.get_action(first_obs), action_spec)
        self.assertEqual(fresh.pid_state, reference.pid_state)

    def test_evaluator_registration(self):
        self.assertIs(POLICY_MAP["transfer"], TransferPolicy)
        self.assertIs(POLICY_MAP["pid_water"], PIDWaterResetPolicy)
        self.assertEqual(TransferPolicy.name, "transfer")

    def test_unknown_presets_have_clear_errors(self):
        for preset in ("", "unknown"):
            with self.subTest(preset=preset):
                with self.assertRaisesRegex(ValueError, "Unknown transfer preset.*baseline"):
                    TransferPolicy({}, {}, preset=preset)


if __name__ == "__main__":
    unittest.main()
