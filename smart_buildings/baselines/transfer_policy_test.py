"""Check that the transfer experiment changes only the water-temperature reset."""

from pathlib import Path
import unittest

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment


class TransferPolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = []
        for building, weather in (
            ("building_train_1", "fairbanks_1"),
            ("building_train_8", "singapore_7"),
        ):
            path = Path("smart_buildings/training_scenarios") / building / weather
            env = load_hybrid_environment(path / "config.gin")
            obs, _ = env.reset()
            cls.scenarios.append(
                (building, create_building_meta_data(env, path), env.action_spec(), obs)
            )

    @staticmethod
    def observation_with_shortfalls(policy, observation, shortfalls):
        obs = observation.copy()
        hour, day = policy._get_hour_and_day(obs)
        is_work = day < 5 and policy.morning_start_hour <= hour < policy.evening_start_hour
        low, high = policy.comfort_temp_window if is_work else policy.eco_temp_window
        for ctrl, shortfall in zip(policy.ahu_controllers, shortfalls, strict=True):
            for vav_id, index, _ in ctrl["zones"]:
                zone_low, _ = policy._zone_band(obs, vav_id, low, high)
                obs[index] = (
                    zone_low - shortfall - policy.zone_air_temperature_sensor_mean
                ) / policy.zone_air_temperature_sensor_std
        return obs

    def test_mixed_heating_demand_changes_only_water_temperature(self):
        for building, metadata, spec, initial_obs in self.scenarios:
            with self.subTest(building=building):
                reference = PIDWaterResetPolicy(metadata, spec)
                candidate = TransferPolicy(metadata, spec)
                shortfalls = [0.05] * len(candidate.ahu_controllers)
                shortfalls[-1] = 3.0
                obs = self.observation_with_shortfalls(candidate, initial_obs, shortfalls)
                expected = reference.get_action(obs)
                actual = candidate.get_action(obs)
                water = candidate.water_temp_idx
                mask = np.arange(candidate.n_continuous) != water
                np.testing.assert_array_equal(
                    actual["continuous_action"][mask], expected["continuous_action"][mask]
                )
                np.testing.assert_array_equal(
                    actual["discrete_action"], expected["discrete_action"]
                )
                self.assertGreater(
                    actual["continuous_action"][water], expected["continuous_action"][water]
                )
                self.assertEqual(candidate.name, "transfer")
                for key, dtype in (
                    ("continuous_action", np.float32), ("discrete_action", np.int32)
                ):
                    self.assertEqual(actual[key].shape, spec[key].shape)
                    self.assertEqual(actual[key].dtype, dtype)
                    self.assertTrue(np.isfinite(actual[key]).all())
                self.assertTrue((np.abs(actual["continuous_action"]) <= 1).all())
                self.assertTrue(np.isin(actual["discrete_action"], [0, 1]).all())

    def test_no_heat_and_saturation_preserve_reference_water_command(self):
        for building, metadata, spec, initial_obs in self.scenarios:
            for shortfall in (-1.0, 20.0):
                with self.subTest(building=building, shortfall=shortfall):
                    reference = PIDWaterResetPolicy(metadata, spec)
                    candidate = TransferPolicy(metadata, spec)
                    obs = self.observation_with_shortfalls(
                        candidate, initial_obs,
                        [shortfall] * len(candidate.ahu_controllers),
                    )
                    expected = reference.get_action(obs)
                    actual = candidate.get_action(obs)
                    for key in ("continuous_action", "discrete_action"):
                        np.testing.assert_array_equal(actual[key], expected[key])


if __name__ == "__main__":
    unittest.main()
