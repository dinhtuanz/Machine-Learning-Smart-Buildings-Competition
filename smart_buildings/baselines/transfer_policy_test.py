"""Baseline parity and preconditioning checks on the shipped smoke scenarios."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

import gin
import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.evaluate import (
    POLICY_MAP,
    create_building_meta_data,
    load_hybrid_environment,
    validate_action,
)
from smart_buildings.smart_control.environment.hybrid_action_environment import (
    HybridActionEnvironment,
)


REPO_DIR = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_DIR / "docs/trien-khai/scenarios-v1.json"
SCHEDULE_FIELDS = ("comfort_mode_now", "comfort_mode_soon")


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

    def smoke_layouts(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.addCleanup(gin.clear_config)
        for scenario in manifest["smoke"]:
            scenario_dir = REPO_DIR / manifest["scenarios_dir"] / scenario
            env = load_hybrid_environment(scenario_dir / "config.gin")
            env.metrics_path = None
            obs, _ = env.reset()
            metadata = create_building_meta_data(env, scenario_dir)
            action_spec = env.action_spec()
            env.close()
            yield scenario, obs, metadata, action_spec

    def test_baseline_parity_on_smoke_layouts(self):
        for scenario, obs, metadata, action_spec in self.smoke_layouts():
            with self.subTest(scenario=scenario):
                self.check_episode(obs, metadata, action_spec)

    def set_weekday_hour(self, obs, metadata, hour):
        fields = metadata["observation_field_names"]
        for prefix, phase in (("hod", hour / 24), ("dow", 2.5 / 7)):
            obs[fields.index(f"{prefix}_sin_000")] = np.sin(2 * np.pi * phase)
            obs[fields.index(f"{prefix}_cos_000")] = np.cos(2 * np.pi * phase)

    def set_zone_temperature(self, obs, metadata, kelvin):
        normalization = metadata["observation_normalization_metadata"][
            "zone_air_temperature_sensor"
        ]
        obs[metadata["zone_temp_indices"]] = (
            (kelvin - normalization["sample_mean"]) / normalization["sample_std"]
        )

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
        work_hour = (metadata["morning_start_hour"] + metadata["evening_start_hour"]) / 2
        self.set_weekday_hour(obs, metadata, work_hour)

        low, high = metadata["comfort_temp_window"]
        temperatures = (low - 0.5, low - 1.0, (low + high) / 2, high + 0.75, high + 1.0)
        water_index = metadata["water_indices"][0]
        first_action = None

        for step, kelvin in enumerate(temperatures):
            with self.subTest(step=step, kelvin=kelvin):
                self.set_zone_temperature(obs, metadata, kelvin)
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

    def test_precondition_schedule_on_smoke_layouts(self):
        for scenario, obs, metadata, action_spec in self.smoke_layouts():
            with self.subTest(scenario=scenario):
                self.check_schedule(obs, metadata, action_spec)
                self.check_schedule_fallback(obs, metadata, action_spec)

    def check_schedule(self, obs, metadata, action_spec):
        fields = metadata["observation_field_names"]
        flag_indices = [fields.index(field) for field in SCHEDULE_FIELDS]
        morning = metadata["morning_start_hour"]
        before_work, during_work = morning - 0.5, morning + 0.5
        candidate = TransferPolicy(metadata, action_spec, preset="precondition")
        reference = PIDWaterResetPolicy(metadata, action_spec)
        comfort_low, comfort_high = metadata["comfort_temp_window"]
        eco_low, eco_high = metadata["eco_temp_window"]
        # Heat and cooling demand in comfort mode, plus a temperature in both bands.
        temperatures = (
            (eco_low + comfort_low) / 2,
            (comfort_high + eco_high) / 2,
            (comfort_low + comfort_high) / 2,
        )

        schedules = (
            (0, 0, before_work),
            (0, 1, before_work),
            (1, 0, before_work),
            (1, 1, before_work),
            (0, 0, during_work),  # For example, a holiday at a weekday work hour.
        )
        for now, soon, hour in schedules:
            use_comfort = now or soon
            window = (comfort_low, comfort_high) if use_comfort else (eco_low, eco_high)
            self.set_weekday_hour(obs, metadata, hour)
            obs[flag_indices] = (now, soon)
            for kelvin in temperatures:
                with self.subTest(flags=(now, soon), hour=hour, kelvin=kelvin):
                    self.set_zone_temperature(obs, metadata, kelvin)
                    reference_obs = obs.copy()
                    self.set_weekday_hour(
                        reference_obs, metadata, during_work if use_comfort else before_work
                    )
                    candidate.reset()
                    reference.reset()
                    expected = reference.get_action(reference_obs)
                    with patch.object(
                        candidate, "_heating_shortfall", wraps=candidate._heating_shortfall
                    ) as shortfall:
                        actual = candidate.get_action(obs)
                    shortfall.assert_called_once_with(obs, *window)
                    self.assert_action_equal(expected, actual, action_spec)

                    low, high = window
                    heating = kelvin < low
                    outside = heating or kelvin > high
                    np.testing.assert_array_equal(actual["discrete_action"], int(outside))
                    continuous = actual["continuous_action"]
                    self.assertEqual(continuous[candidate.water_temp_idx] > -1.0, heating)
                    for zone in metadata["zone_action_indices"].values():
                        damper = continuous[zone["supply_air_damper_percentage_command"]]
                        reheat = continuous[zone["reheat_valve_percentage_command"]]
                        self.assertEqual(damper > -1.0, outside)
                        self.assertEqual(reheat > -1.0, heating)

    def check_schedule_fallback(self, obs, metadata, action_spec):
        fields = metadata["observation_field_names"]
        morning = metadata["morning_start_hour"]
        self.set_zone_temperature(obs, metadata, metadata["comfort_temp_window"][0] - 0.5)
        flag_indices = [fields.index(field) for field in SCHEDULE_FIELDS]
        for hour in (morning - 0.5, morning + 0.5):
            self.set_weekday_hour(obs, metadata, hour)
            for index in flag_indices:
                for invalid in (np.nan, np.inf, 0.5, -1.0, 2.0):
                    with self.subTest(hour=hour, field=fields[index], invalid=invalid):
                        obs[flag_indices] = 1.0
                        obs[index] = invalid
                        self.assert_fallback(obs, metadata, action_spec)
                with self.subTest(hour=hour, missing=fields[index]):
                    obs[flag_indices] = 1.0
                    reduced = {
                        **metadata,
                        "observation_field_names": fields[:index] + fields[index + 1:],
                    }
                    self.assert_fallback(np.delete(obs, index), reduced, action_spec)
            with self.subTest(hour=hour, truncated=True):
                self.assert_fallback(obs[:max(flag_indices)], metadata, action_spec)

    def assert_fallback(self, obs, metadata, action_spec):
        expected = PIDWaterResetPolicy(metadata, action_spec).get_action(obs)
        candidate = TransferPolicy(metadata, action_spec, preset="precondition")
        self.assert_action_equal(expected, candidate.get_action(obs), action_spec)

    def test_precondition_schedule_transition(self):
        scenario_dir = REPO_DIR / "smart_buildings/training_scenarios/building_train_1/fairbanks_1"
        gin.clear_config()
        self.addCleanup(gin.clear_config)
        with gin.unlock_config():
            gin.parse_config_file(str(scenario_dir / "config.gin"))
            gin.bind_parameter("sim/to_timestamp.date_str", "2023-01-03 04:05")
        env = HybridActionEnvironment()
        self.addCleanup(env.close)
        env.metrics_path = None
        obs, _ = env.reset()
        metadata = create_building_meta_data(env, scenario_dir)
        action_spec = env.action_spec()
        candidate = TransferPolicy(metadata, action_spec, preset="precondition")
        fields = metadata["observation_field_names"]
        flag_indices = [fields.index(field) for field in SCHEDULE_FIELDS]
        zone_id, first_zone = next(iter(metadata["zone_action_indices"].items()))
        damper_idx = first_zone["supply_air_damper_percentage_command"]
        reheat_idx = first_zone["reheat_valve_percentage_command"]
        transitions = []
        for step in range(24):
            flags = tuple(int(obs[i]) for i in flag_indices)
            action = validate_action(candidate.get_action(obs), action_spec)
            if not transitions or flags != transitions[-1]:
                transitions.append(flags)
                band = candidate._temperature_window(obs)
                continuous = action["continuous_action"]
                print(
                    f"step={step} time={env.current_simulation_timestamp} flags={flags} "
                    f"band_K={band} discrete={action['discrete_action'].tolist()} "
                    f"hws={continuous[candidate.water_temp_idx]:.4f} "
                    f"ahu_0_sat={continuous[metadata['temp_indices'][0]]:.4f} "
                    f"{zone_id}_damper={continuous[damper_idx]:.4f} "
                    f"{zone_id}_reheat={continuous[reheat_idx]:.4f}",
                    flush=True,
                )
            obs, reward, terminated, truncated, _ = env.step(action)
            self.assertTrue(np.isfinite(reward))
            self.assertFalse(terminated or truncated)
        self.assertEqual(transitions, [(0, 0), (0, 1), (1, 1)])

    def test_evaluator_registration(self):
        self.assertIs(POLICY_MAP["transfer"], TransferPolicy)
        self.assertIs(POLICY_MAP["pid_water"], PIDWaterResetPolicy)
        self.assertEqual(TransferPolicy.name, "transfer")

    def test_unknown_presets_have_clear_errors(self):
        for preset in ("", "unknown"):
            with self.subTest(preset=preset):
                with self.assertRaisesRegex(
                    ValueError, "Unknown transfer preset.*baseline.*precondition"
                ):
                    TransferPolicy({}, {}, preset=preset)


if __name__ == "__main__":
    unittest.main()
