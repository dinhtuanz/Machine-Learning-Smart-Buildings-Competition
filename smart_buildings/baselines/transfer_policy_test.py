"""Policy parity, schedule and per-AHU fan-reset regression tests."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.baselines.transfer_policy import TransferPolicy
from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment
from smart_buildings.team_eval import validate_action


class TransferPolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = []
        original = json.loads(Path("notebooks/pid_water_baseline.ipynb").read_text(encoding="utf-8"))
        namespace = {}
        for cell in original["cells"]:
            if cell["id"] in ("original-pid", "original-water-reset"):
                exec("".join(cell["source"]), namespace)
        cls.original_baseline = namespace["PIDWaterResetPolicy"]
        for building, weather in (("building_train_1", "fairbanks_1"), ("building_train_8", "phoenix_4")):
            path = Path("smart_buildings/training_scenarios") / building / weather
            env = load_hybrid_environment(path / "config.gin")
            obs, _ = env.reset()
            cls.fixtures.append((create_building_meta_data(env, path), env.action_spec(), obs))

    def prepared(self, preset="baseline", fixture=0):
        meta, spec, initial = self.fixtures[fixture]
        policy = TransferPolicy(meta, spec, preset=preset)
        return policy, initial.copy(), spec

    def temperatures(self, policy, obs, offset, band=None):
        lo, hi = band or policy._control_band(obs)
        target = lo - offset if offset >= 0 else hi - offset
        for ctrl in policy.ahu_controllers:
            for _, idx, _ in ctrl["zones"]:
                obs[idx] = (target - policy.zone_air_temperature_sensor_mean) / policy.zone_air_temperature_sensor_std
        return obs

    def flags(self, policy, obs, now, soon):
        for key, value in (("comfort_mode_now", now), ("comfort_mode_soon", soon)):
            obs[policy._schedule_indices[key]] = value

    def test_baseline_parity_original_multi_step_and_reset(self):
        for fixture in range(2):
            policy, obs, spec = self.prepared(fixture=fixture)
            meta = self.fixtures[fixture][0]
            original = self.original_baseline(meta, spec)
            explicit = TransferPolicy(meta, spec, preset="baseline")
            default = TransferPolicy(meta, spec)
            self.assertEqual(default.preset, "baseline")
            for offset in (0, .1, 1.5, 3, 0, -1, -4, 0, .2):
                self.temperatures(policy, obs, offset)
                expected = original.get_action(obs)
                for candidate in (policy, explicit, default):
                    actual = candidate.get_action(obs)
                    validate_action(actual, spec)
                    for key in actual:
                        np.testing.assert_array_equal(actual[key], expected[key])
            policy.reset()
            fresh = TransferPolicy(meta, spec, preset="baseline")
            fresh_action = fresh.get_action(obs)
            for key, value in policy.get_action(obs).items():
                np.testing.assert_array_equal(value, fresh_action[key])

    def test_unknown_preset(self):
        meta, spec, _ = self.fixtures[0]
        with self.assertRaises(ValueError):
            TransferPolicy(meta, spec, preset="missing")

    def test_schedule_four_combinations_and_fallback(self):
        for fixture in range(2):
            policy, obs, _ = self.prepared("precondition", fixture)
            for now, soon in ((0,0), (0,1), (1,0), (1,1)):
                self.flags(policy, obs, now, soon)
                expected = policy.comfort_temp_window if now or soon else policy.eco_temp_window
                self.assertEqual(tuple(policy._control_band(obs)), tuple(expected))
            baseline, _, _ = self.prepared(fixture=fixture)
            self.flags(policy, obs, np.nan, 1)
            self.assertEqual(policy._control_band(obs), baseline._control_band(obs))
            policy._schedule_indices["comfort_mode_now"] = None
            self.assertEqual(policy._control_band(obs), baseline._control_band(obs))

    def test_preconditioning_heats_and_cools_before_comfort(self):
        for fixture in range(2):
            for offset in (.5, -.5):
                policy, obs, spec = self.prepared("precondition", fixture)
                self.flags(policy, obs, 0, 0)
                self.temperatures(policy, obs, offset, policy.comfort_temp_window)
                before = policy.get_action(obs)
                self.flags(policy, obs, 0, 1)
                after = policy.get_action(obs)
                validate_action(after, spec)
                self.assertTrue((after["discrete_action"][:-1] == 1).all())
                self.assertTrue((before["discrete_action"][:-1] == 0).all())
                if offset > 0:
                    self.assertGreater(after["continuous_action"][policy.water_temp_idx], -1)

    def test_fan_hysteresis_recovery_and_reset(self):
        for fixture in range(2):
            policy, obs, _ = self.prepared("fan_reset", fixture)
            ctrl = policy.ahu_controllers[0]
            lo, hi = policy._control_band(obs)
            self.temperatures(policy, obs, 1.9)
            def pressure(u=.2):
                return policy._fan_pressure(obs, ctrl, u, lo, hi)
            self.assertAlmostEqual(pressure(), -.8)
            self.assertAlmostEqual(pressure(), -.8)
            self.assertAlmostEqual(pressure(), -.7)
            self.assertAlmostEqual(policy._economizer_pressure_pa(ctrl, .2), 300)
            self.temperatures(policy, obs, .1)
            for _ in range(5):
                self.assertAlmostEqual(pressure(), -.7)
            self.assertAlmostEqual(pressure(), -.75)
            self.temperatures(policy, obs, 3)
            self.assertGreaterEqual(pressure(.9), .8 - 1e-7)
            for _ in range(80): pressure(.9)
            self.assertLessEqual(pressure(.9), 1)
            policy._idle_ahu(ctrl)
            self.assertNotIn(ctrl["ahu_id"], policy._fan_state)
            self.temperatures(policy, obs, .1)
            self.assertAlmostEqual(pressure(), -.8)
            policy.reset()
            self.assertEqual(policy._fan_state, {})
            self.assertEqual(policy._selected_fan, {})

    def test_fan_fallback_hws_and_independent_ahus(self):
        for fixture in range(2):
            baseline, obs, spec = self.prepared(fixture=fixture)
            candidate, _, _ = self.prepared("fan_reset", fixture)
            self.temperatures(candidate, obs, .5)
            expected, actual = baseline.get_action(obs), candidate.get_action(obs)
            validate_action(actual, spec)
            fan_indices = [ctrl["pressure_idx"] for ctrl in candidate.ahu_controllers]
            mask = np.ones(candidate.n_continuous, dtype=bool)
            mask[fan_indices] = False
            np.testing.assert_array_equal(actual["continuous_action"][mask], expected["continuous_action"][mask])
            np.testing.assert_array_equal(actual["discrete_action"], expected["discrete_action"])
            c0, c1 = candidate.ahu_controllers[:2]
            candidate._fan_state[c0["ahu_id"]]["pa"] = 700
            self.assertEqual(candidate._fan_state[c1["ahu_id"]]["pa"], 200)
            candidate._fan_normalizer = None
            self.assertAlmostEqual(candidate._fan_pressure(obs,c0,.3,290,300), -.4)
            self.assertAlmostEqual(candidate._economizer_pressure(c0,.3), -.4)

    def test_all_presets_action_contract(self):
        for fixture in range(2):
            meta, spec, _ = self.fixtures[fixture]
            for preset in TransferPolicy.PRESETS:
                policy=TransferPolicy(meta,spec,preset=preset)
                _, obs, _ = self.prepared(preset,fixture)
                for offset in (0,.5,-.5,4):
                    self.temperatures(policy,obs,offset)
                    validate_action(policy.get_action(obs),spec)

    def test_economizer_uses_selected_pressure_on_multiple_ahus(self):
        for fixture in range(2):
            policy, obs, spec = self.prepared("fan_reset", fixture)
            self.temperatures(policy, obs, -.5)
            # Supply cool outdoor telemetry so pressure pricing is exercised even
            # when the real weather would bypass the economizer.
            for ctrl in policy.ahu_controllers:
                if ctrl["oat_idx"] is None:
                    ctrl["oat_idx"] = policy.hod_sin_index
                obs[ctrl["oat_idx"]] = 0.0
            observed = []
            original = policy._economizer_pressure_pa
            def record(ctrl, u):
                value = original(ctrl, u)
                observed.append((ctrl["ahu_id"], value))
                return value
            with patch.object(policy, "_economizer_pressure_pa", side_effect=record):
                validate_action(policy.get_action(obs), spec)
            self.assertGreaterEqual(len(observed), 2)
            for ahu, pressure in observed:
                normalized = policy._selected_fan[ahu]
                self.assertAlmostEqual(pressure, max(200., (normalized + 1) * 1000))


if __name__ == "__main__":
    unittest.main()
