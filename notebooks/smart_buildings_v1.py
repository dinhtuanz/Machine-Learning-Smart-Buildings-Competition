from pathlib import Path
import sys

roots = [Path('/kaggle/input/competitions/neurips-2026-smart-buildings'),
         Path('/kaggle/input/neurips-2026-smart-buildings')]
data_root = next((p for p in roots if (p / 'kaggle_evaluation/smart_buildings_inference_server.py').is_file()), None)
if data_root is None:
    raise FileNotFoundError('Smart Buildings Competition input is not attached.')
sys.path.insert(0, str(data_root))
sys.path.insert(0, str(data_root / 'kaggle_evaluation'))
from kaggle_evaluation import smart_buildings_inference_server


# Adapted from the official Smart Buildings starter-kit (Apache-2.0).
# Changes: optional schedule preconditioning and per-AHU fan-pressure reset.
import re
from typing import Any
import numpy as np

class PIDPolicy:

    def __init__(self, building_meta_data, action_spec, kp: float=0.5, ki: float=0.02, kd: float=0.1, integral_limit: float=10.0, zone_damper_full_k: float=2.0):
        self.metadata = building_meta_data
        self.action_spec = action_spec
        self.comfort_temp_window = building_meta_data['comfort_temp_window']
        self.eco_temp_window = building_meta_data['eco_temp_window']
        self.morning_start_hour = building_meta_data['morning_start_hour']
        self.evening_start_hour = building_meta_data['evening_start_hour']
        self.n_discrete = building_meta_data['n_discrete_action']
        self.n_continuous = building_meta_data['n_continuous_action']
        self.temp_indices = list(building_meta_data['temp_indices'])
        self.pressure_indices = list(building_meta_data['pressure_indices'])
        self.water_indices = list(building_meta_data['water_indices'])
        self.recirculation_indices = list(building_meta_data['recirculation_indices'])
        self.zone_action_indices = building_meta_data['zone_action_indices']
        self.field_names = building_meta_data['observation_field_names']
        self.ahu_zone_assignments = building_meta_data['ahu_zone_assignments']
        self.observation_normalization_metadata = building_meta_data['observation_normalization_metadata']
        self.zone_air_temperature_sensor_mean = self.observation_normalization_metadata['zone_air_temperature_sensor']['sample_mean']
        self.zone_air_temperature_sensor_std = self.observation_normalization_metadata['zone_air_temperature_sensor']['sample_std']
        self.hod_sin_index = self.field_names.index('hod_sin_000')
        self.hod_cos_index = self.field_names.index('hod_cos_000')
        self.dow_sin_index = self.field_names.index('dow_sin_000')
        self.dow_cos_index = self.field_names.index('dow_cos_000')
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.integral_limit = integral_limit
        self.zone_damper_full_k = zone_damper_full_k
        self._build_ahu_mapping()
        self.reset()

    def _build_ahu_mapping(self) -> None:
        zone_temp_field_index = {name: i for i, name in enumerate(self.field_names) if 'zone_air_temperature' in name}
        ahu_ids = sorted(self.ahu_zone_assignments.keys(), key=self._numeric_suffix)
        self.n_ahu = len(self.temp_indices)
        if len(ahu_ids) != self.n_ahu:
            self.n_ahu = min(self.n_ahu, len(ahu_ids))
            ahu_ids = ahu_ids[:self.n_ahu]
        self.ahu_controllers: list[dict[str, Any]] = []
        for i, ahu_id in enumerate(ahu_ids):
            rooms = self.ahu_zone_assignments[ahu_id]
            zones: list[tuple[str, int, dict[str, int]]] = []
            for room in rooms:
                vav_id = room.replace('room_', 'VAV_')
                vav_field = vav_id + '_zone_air_temperature_sensor'
                if vav_field in zone_temp_field_index:
                    zones.append((vav_id, zone_temp_field_index[vav_field], self.zone_action_indices.get(vav_id, {})))
            self.ahu_controllers.append({'ahu_id': ahu_id, 'temp_idx': self.temp_indices[i], 'pressure_idx': self.pressure_indices[i] if i < len(self.pressure_indices) else None, 'run_discrete_idx': i, 'zones': zones, 'zone_obs_indices': [obs_idx for _, obs_idx, _ in zones]})
        self.water_temp_idx = self.water_indices[0] if self.water_indices else None
        self.water_pressure_idx = self.pressure_indices[-1] if len(self.pressure_indices) > self.n_ahu else None
        self.water_discrete_idx = self.n_discrete - 1

    @staticmethod
    def _numeric_suffix(name: str) -> int:
        match = re.search('(\\d+)', name)
        return int(match.group(1)) if match else 0

    @property
    def name(self) -> str:
        return 'pid'

    def reset(self) -> None:
        self.pid_state = {i: {'integral': 0.0, 'prev_error': 0.0} for i in range(self.n_ahu)}

    def _cyclic_feature_to_index(self, sin_value: float, cos_value: float, period: int) -> int:
        angle = np.arctan2(sin_value, cos_value)
        if angle < 0:
            angle += 2 * np.pi
        return int(np.floor(period * angle / (2 * np.pi)))

    def _get_hour_and_day(self, obs: np.ndarray):
        hour = self._cyclic_feature_to_index(obs[self.hod_sin_index], obs[self.hod_cos_index], period=24)
        day = self._cyclic_feature_to_index(obs[self.dow_sin_index], obs[self.dow_cos_index], period=7)
        return (hour, day)

    def _denormalize_zone_temp(self, normalized_value: float) -> float:
        return normalized_value * self.zone_air_temperature_sensor_std + self.zone_air_temperature_sensor_mean

    def _deadband_error(self, avg_temp: float, low: float, high: float) -> float:
        if avg_temp < low:
            return low - avg_temp
        if avg_temp > high:
            return high - avg_temp
        return 0.0

    def _command_zones(self, continuous: np.ndarray, zones: list[tuple[str, int, dict[str, int]]], obs: np.ndarray, low: float, high: float) -> None:
        for _, obs_idx, action_indices in zones:
            if not action_indices:
                continue
            zone_error = self._deadband_error(self._denormalize_zone_temp(obs[obs_idx]), low, high)
            damper = min(1.0, abs(zone_error) / self.zone_damper_full_k)
            damper_idx = action_indices.get('supply_air_damper_percentage_command')
            if damper_idx is not None:
                continuous[damper_idx] = 2.0 * damper - 1.0
            reheat_idx = action_indices.get('reheat_valve_percentage_command')
            if reheat_idx is not None:
                continuous[reheat_idx] = 1.0 if zone_error > 0 else -1.0

    def get_action(self, obs: np.ndarray) -> dict[str, Any]:
        hour, day = self._get_hour_and_day(obs)
        is_weekday = day < 5
        is_work_hour = self.morning_start_hour <= hour < self.evening_start_hour
        if is_weekday and is_work_hour:
            low_temp, high_temp = self.comfort_temp_window
        else:
            low_temp, high_temp = self.eco_temp_window
        continuous = np.zeros(self.n_continuous, dtype=np.float32)
        discrete = np.zeros(self.n_discrete, dtype=np.int32)
        any_heating = False
        any_active = False
        for i, ctrl in enumerate(self.ahu_controllers):
            zone_obs_indices = ctrl['zone_obs_indices']
            if not zone_obs_indices:
                continue
            normalized_temps = obs[zone_obs_indices]
            avg_temp = float(np.mean([self._denormalize_zone_temp(v) for v in normalized_temps]))
            self._command_zones(continuous, ctrl['zones'], obs, low_temp, high_temp)
            error = self._deadband_error(avg_temp, low_temp, high_temp)
            state = self.pid_state[i]
            if error == 0.0:
                state['integral'] *= 0.5
                state['prev_error'] = 0.0
                continuous[ctrl['temp_idx']] = -1.0
                if ctrl['pressure_idx'] is not None:
                    continuous[ctrl['pressure_idx']] = -1.0
                discrete[ctrl['run_discrete_idx']] = 0
                continue
            state['integral'] = float(np.clip(state['integral'] + error, -self.integral_limit, self.integral_limit))
            derivative = error - state['prev_error']
            state['prev_error'] = error
            u = self.kp * error + self.ki * state['integral'] + self.kd * derivative
            u = float(np.clip(u, -1.0, 1.0))
            pressure = float(np.clip(2.0 * abs(u) - 1.0, -1.0, 1.0))
            continuous[ctrl['temp_idx']] = u
            if ctrl['pressure_idx'] is not None:
                continuous[ctrl['pressure_idx']] = pressure
            discrete[ctrl['run_discrete_idx']] = 1
            any_active = True
            if error > 0:
                any_heating = True
        for i in self.recirculation_indices:
            continuous[i] = 1.0
        if self.water_temp_idx is not None:
            continuous[self.water_temp_idx] = 1.0 if any_heating else -1.0
        if self.water_pressure_idx is not None:
            continuous[self.water_pressure_idx] = 1.0 if any_active else -1.0
        if 0 <= self.water_discrete_idx < self.n_discrete:
            discrete[self.water_discrete_idx] = 1 if any_active else 0
        return {'continuous_action': continuous, 'discrete_action': discrete}

from typing import Any
import numpy as np
SUPPLY_AIR_MIN_K = 285.0
SUPPLY_AIR_MAX_K = 305.0
STATIC_PRESSURE_MAX_PA = 2000.0
MIN_STATIC_PRESSURE_PA = 200.0
ECON_K_PER_PA = 0.00322

class PIDWorstZonePolicy(PIDPolicy):
    USE_SENSOR_BAND = False

    @property
    def name(self) -> str:
        return 'pid_worst'

    def _zone_band(self, obs: np.ndarray, vav_id: str, low: float, high: float):
        if not self.USE_SENSOR_BAND:
            return (low, high)
        idx = self._sensor_band_indices.get(vav_id)
        if idx is None:
            return (low, high)
        lo_idx, hi_idx = idx
        lo = float(obs[lo_idx]) if lo_idx is not None else low
        hi = float(obs[hi_idx]) if hi_idx is not None else high
        if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
            return (low, high)
        return (lo, hi)

    def _build_sensor_band_indices(self) -> None:
        self._sensor_band_indices: dict[str, tuple[int | None, int | None]] = {}
        names = list(self.field_names)

        def find(field: str):
            try:
                return names.index(field)
            except ValueError:
                return None
        for ctrl in self.ahu_controllers:
            for vav_id, _, _ in ctrl['zones']:
                self._sensor_band_indices[vav_id] = (find(f'{vav_id}_zone_air_heating_temperature_setpoint_sensor'), find(f'{vav_id}_zone_air_cooling_temperature_setpoint_sensor'))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._build_sensor_band_indices()
        self._attach_recirculation_and_weather()

    def _attach_recirculation_and_weather(self) -> None:
        names = list(self.field_names)
        for i, ctrl in enumerate(self.ahu_controllers):
            ctrl['recirc_idx'] = self.recirculation_indices[i] if i < len(self.recirculation_indices) else None
            field = f"ahs_{ctrl['ahu_id']}_outside_air_temperature_sensor"
            ctrl['oat_idx'] = names.index(field) if field in names else None

    def _worst_zone_error(self, obs: np.ndarray, ctrl, low: float, high: float) -> float:
        worst = 0.0
        for vav_id, obs_idx, _ in ctrl['zones']:
            lo, hi = self._zone_band(obs, vav_id, low, high)
            err = self._deadband_error(self._denormalize_zone_temp(obs[obs_idx]), lo, hi)
            if abs(err) > abs(worst):
                worst = err
        return worst

    def _command_zones(self, continuous, zones, obs, low, high) -> None:
        if not self.USE_SENSOR_BAND:
            return super()._command_zones(continuous, zones, obs, low, high)
        for vav_id, obs_idx, action_indices in zones:
            if not action_indices:
                continue
            lo, hi = self._zone_band(obs, vav_id, low, high)
            zone_error = self._deadband_error(self._denormalize_zone_temp(obs[obs_idx]), lo, hi)
            damper = min(1.0, abs(zone_error) / self.zone_damper_full_k)
            damper_idx = action_indices.get('supply_air_damper_percentage_command')
            if damper_idx is not None:
                continuous[damper_idx] = 2.0 * damper - 1.0
            reheat_idx = action_indices.get('reheat_valve_percentage_command')
            if reheat_idx is not None:
                continuous[reheat_idx] = 1.0 if zone_error > 0 else -1.0

    def _ahu_error(self, obs: np.ndarray, ctrl, low: float, high: float) -> float:
        return self._worst_zone_error(obs, ctrl, low, high)

    def _control_band(self, obs):
        hour, day = self._get_hour_and_day(obs)
        is_weekday = day < 5
        is_work_hour = self.morning_start_hour <= hour < self.evening_start_hour
        if is_weekday and is_work_hour:
            return self.comfort_temp_window
        return self.eco_temp_window

    def _idle_ahu(self, ctrl):
        pass

    def _fan_pressure(self, obs, ctrl, u, low, high):
        return float(np.clip(2.0 * abs(u) - 1.0, -1.0, 1.0))

    def get_action(self, obs: np.ndarray) -> dict[str, Any]:
        low_temp, high_temp = self._control_band(obs)
        continuous = np.zeros(self.n_continuous, dtype=np.float32)
        discrete = np.zeros(self.n_discrete, dtype=np.int32)
        any_heating = False
        any_active = False
        self._last_efforts: list[float] = []
        for idx in self.recirculation_indices:
            continuous[idx] = 1.0
        for i, ctrl in enumerate(self.ahu_controllers):
            if not ctrl['zone_obs_indices']:
                continue
            self._command_zones(continuous, ctrl['zones'], obs, low_temp, high_temp)
            error = self._ahu_error(obs, ctrl, low_temp, high_temp)
            state = self.pid_state[i]
            if error == 0.0:
                self._idle_ahu(ctrl)
                state['integral'] *= 0.5
                state['prev_error'] = 0.0
                continuous[ctrl['temp_idx']] = -1.0
                if ctrl['pressure_idx'] is not None:
                    continuous[ctrl['pressure_idx']] = -1.0
                if ctrl.get('recirc_idx') is not None:
                    continuous[ctrl['recirc_idx']] = 1.0
                discrete[ctrl['run_discrete_idx']] = 0
                continue
            state['integral'] = float(np.clip(state['integral'] + error, -self.integral_limit, self.integral_limit))
            derivative = error - state['prev_error']
            state['prev_error'] = error
            u = float(np.clip(self.kp * error + self.ki * state['integral'] + self.kd * derivative, -1.0, 1.0))
            continuous[ctrl['temp_idx']] = u
            self._last_efforts.append(u)
            if ctrl['pressure_idx'] is not None:
                continuous[ctrl['pressure_idx']] = self._fan_pressure(obs, ctrl, u, low_temp, high_temp)
            discrete[ctrl['run_discrete_idx']] = 1
            if ctrl.get('recirc_idx') is not None:
                continuous[ctrl['recirc_idx']] = self._recirculation(obs, ctrl, u, low_temp, high_temp)
            any_active = True
            if error > 0:
                any_heating = True
        if self.water_temp_idx is not None:
            continuous[self.water_temp_idx] = 1.0 if any_heating else -1.0
        if self.water_pressure_idx is not None:
            continuous[self.water_pressure_idx] = 1.0 if any_active else -1.0
        if 0 <= self.water_discrete_idx < self.n_discrete:
            discrete[self.water_discrete_idx] = 1 if any_active else 0
        return {'continuous_action': continuous, 'discrete_action': discrete}

    def _recirculation(self, obs, ctrl, u: float, low: float, high: float) -> float:
        return 1.0

class PIDEconomizerPolicy(PIDWorstZonePolicy):
    USE_WORST_ZONE = False

    @property
    def name(self) -> str:
        return 'pid_econ'

    def _ahu_error(self, obs: np.ndarray, ctrl, low: float, high: float) -> float:
        if self.USE_WORST_ZONE:
            return self._worst_zone_error(obs, ctrl, low, high)
        temps = [self._denormalize_zone_temp(obs[j]) for j in ctrl['zone_obs_indices']]
        return self._deadband_error(float(np.mean(temps)), low, high)

    def _recirculation(self, obs, ctrl, u: float, low: float, high: float) -> float:
        oat_idx = ctrl.get('oat_idx')
        if u >= 0.0 or oat_idx is None:
            return 1.0
        outside = float(obs[oat_idx])
        inside = float(np.mean([self._denormalize_zone_temp(obs[j]) for j in ctrl['zone_obs_indices']]))
        if not np.isfinite(outside) or outside >= inside:
            return 1.0
        pressure_pa = self._economizer_pressure_pa(ctrl, u)
        breakeven_k = pressure_pa * ECON_K_PER_PA
        if inside - outside <= breakeven_k:
            return 1.0
        target = SUPPLY_AIR_MIN_K + (u + 1.0) * 0.5 * (SUPPLY_AIR_MAX_K - SUPPLY_AIR_MIN_K)
        target = max(target, low)
        if inside <= target:
            return 1.0
        f = (inside - target) / (inside - outside)
        recirculation = float(np.clip(1.0 - f, 0.0, 1.0))
        return 2.0 * recirculation - 1.0

    @staticmethod
    def _commanded_pressure(u: float) -> float:
        return float(np.clip(2.0 * abs(u) - 1.0, -1.0, 1.0))

    def _economizer_pressure(self, ctrl, u):
        return self._commanded_pressure(u)

    def _economizer_pressure_pa(self, ctrl, u):
        pressure = (self._economizer_pressure(ctrl, u) + 1.0) * 0.5 * STATIC_PRESSURE_MAX_PA
        return max(pressure, MIN_STATIC_PRESSURE_PA)

class PIDProportionalReheatPolicy(PIDEconomizerPolicy):
    REHEAT_FULL_K = 2.0

    @property
    def name(self) -> str:
        return 'pid_prop'

    def _command_zones(self, continuous, zones, obs, low, high) -> None:
        for vav_id, obs_idx, action_indices in zones:
            if not action_indices:
                continue
            lo, hi = self._zone_band(obs, vav_id, low, high)
            zone_error = self._deadband_error(self._denormalize_zone_temp(obs[obs_idx]), lo, hi)
            damper = min(1.0, abs(zone_error) / self.zone_damper_full_k)
            damper_idx = action_indices.get('supply_air_damper_percentage_command')
            if damper_idx is not None:
                continuous[damper_idx] = 2.0 * damper - 1.0
            reheat_idx = action_indices.get('reheat_valve_percentage_command')
            if reheat_idx is not None:
                opening = min(1.0, max(0.0, zone_error) / self.REHEAT_FULL_K)
                continuous[reheat_idx] = 2.0 * opening - 1.0

class PIDWaterResetPolicy(PIDProportionalReheatPolicy):
    RESET_FULL_K = 4.0
    RESET_EFFORT_WEIGHT = 1.0
    RESET_EFFORT_QUANTILE = 0.25
    RESET_DEADBAND_K = 0.25
    RESET_INTEGRAL_GAIN = 0.0
    RESET_INTEGRAL_DECAY = 0.99

    @property
    def name(self) -> str:
        return 'pid_water'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._water_integral = 0.0

    def _heating_shortfall(self, obs, low: float, high: float) -> float:
        shortfalls = []
        for ctrl in self.ahu_controllers:
            for vav_id, obs_idx, _ in ctrl['zones']:
                lo, _hi = self._zone_band(obs, vav_id, low, high)
                shortfalls.append(max(0.0, lo - self._denormalize_zone_temp(obs[obs_idx])))
        return float(np.mean(shortfalls)) if shortfalls else 0.0

    def get_action(self, obs):
        action = super().get_action(obs)
        if self.water_temp_idx is None:
            return action
        low, high = self._control_band(obs)
        shortfall = self._heating_shortfall(obs, low, high)
        if shortfall > self.RESET_DEADBAND_K:
            self._water_integral += self.RESET_INTEGRAL_GAIN * (shortfall - self.RESET_DEADBAND_K)
        else:
            self._water_integral *= self.RESET_INTEGRAL_DECAY
        self._water_integral = float(np.clip(self._water_integral, 0.0, 1.0))
        cont = action['continuous_action']
        if cont[self.water_temp_idx] <= 0.0:
            return action
        frac = self._water_fraction(shortfall)
        cont[self.water_temp_idx] = np.float32(2.0 * frac - 1.0)
        return action

    def _water_fraction(self, shortfall: float) -> float:
        demand = shortfall / self.RESET_FULL_K
        efforts = getattr(self, '_last_efforts', None)
        saturation = 0.0
        if efforts and self.RESET_EFFORT_WEIGHT:
            heating = [max(0.0, u) for u in efforts]
            saturation = self.RESET_EFFORT_WEIGHT * float(np.quantile(heating, self.RESET_EFFORT_QUANTILE))
        return float(np.clip(max(demand, saturation) + self._water_integral, 0.0, 1.0))

import numpy as np

class TeamController(PIDWaterResetPolicy):
    DEFAULT_PRESET = 'baseline'
    PRESETS = {'baseline': {'precondition': False, 'fan_reset': False}, 'precondition': {'precondition': True, 'fan_reset': False}, 'fan_reset': {'precondition': False, 'fan_reset': True}, 'precondition_fan': {'precondition': True, 'fan_reset': True}}
    RESET_FULL_K = 4.0
    FAN_FLOOR_PA = 200.0
    FAN_RAISE_PA = 100.0
    FAN_LOWER_PA = 50.0
    FAN_RAISE_STEPS = 3
    FAN_LOWER_STEPS = 6

    def __init__(self, building_meta_data, action_spec, *, preset=None):
        self.preset = preset if preset is not None else self.DEFAULT_PRESET
        if self.preset not in self.PRESETS:
            raise ValueError(f'Unknown preset {self.preset!r}; choose from {tuple(self.PRESETS)}')
        self.config = dict(self.PRESETS[self.preset])
        super().__init__(building_meta_data, action_spec)
        self._schedule_indices = {}
        for flag in ('comfort_mode_now', 'comfort_mode_soon'):
            matches = [i for i, name in enumerate(self.field_names) if name == flag or name.startswith(flag + '_')]
            self._schedule_indices[flag] = matches[0] if len(matches) == 1 else None
        normalizers = building_meta_data.get('action_normalization_metadata', {})
        self._fan_normalizer = {ctrl['ahu_id']: normalizers.get(f"{ctrl['ahu_id']}_supply_air_static_pressure_setpoint", normalizers.get('supply_air_static_pressure_setpoint')) for ctrl in self.ahu_controllers}

    @property
    def name(self):
        return 'transfer'

    def reset(self):
        super().reset()
        self._water_integral = 0.0
        self._last_efforts = []
        self._fan_state = {}
        self._selected_fan = {}

    def _control_band(self, obs):
        fallback = super()._control_band(obs)
        if not self.config['precondition']:
            return fallback
        values = []
        for flag in ('comfort_mode_now', 'comfort_mode_soon'):
            idx = self._schedule_indices.get(flag)
            if idx is None or not np.isfinite(obs[idx]) or float(obs[idx]) not in (0.0, 1.0):
                return fallback
            values.append(bool(obs[idx]))
        return self.comfort_temp_window if any(values) else self.eco_temp_window

    def _idle_ahu(self, ctrl):
        self._fan_state.pop(ctrl['ahu_id'], None)
        self._selected_fan.pop(ctrl['ahu_id'], None)

    def _fan_range(self, ctrl):
        meta = self._fan_normalizer.get(ctrl['ahu_id']) if isinstance(self._fan_normalizer, dict) else None
        if not isinstance(meta, dict):
            return None
        try:
            values = tuple((float(meta[k]) for k in ('min_native_value', 'max_native_value', 'min_normalized_value', 'max_normalized_value')))
        except (KeyError, TypeError, ValueError):
            return None
        lo, hi, nlo, nhi = values
        if not all(np.isfinite(values)) or hi <= lo or nhi <= nlo:
            return None
        return values

    def _fan_pressure(self, obs, ctrl, u, low, high):
        baseline = super()._fan_pressure(obs, ctrl, u, low, high)
        self._selected_fan[ctrl['ahu_id']] = baseline
        ranges = self._fan_range(ctrl)
        if not self.config['fan_reset'] or ranges is None or ctrl['pressure_idx'] is None:
            return baseline
        zones = []
        for vav, obs_idx, actions in ctrl['zones']:
            if 'supply_air_damper_percentage_command' not in actions:
                return baseline
            temp = self._denormalize_zone_temp(obs[obs_idx])
            if not np.isfinite(temp):
                continue
            lo, hi = self._zone_band(obs, vav, low, high)
            error = abs(self._deadband_error(temp, lo, hi))
            opening = min(1.0, error / self.zone_damper_full_k)
            zones.append((error, opening))
        if not zones:
            return baseline
        lo, hi, nlo, nhi = ranges
        floor = float(np.clip(self.FAN_FLOOR_PA, lo, hi))
        state = self._fan_state.setdefault(ctrl['ahu_id'], {'pa': floor, 'up': 0, 'down': 0})
        increase = any((opening >= 0.9 and err > 0.2 for err, opening in zones))
        decrease = all((opening <= 0.55 for _, opening in zones)) or all((err < 0.1 for err, _ in zones))
        state['up'] = state['up'] + 1 if increase else 0
        state['down'] = state['down'] + 1 if decrease and (not increase) else 0
        if state['up'] >= self.FAN_RAISE_STEPS:
            state['pa'] += self.FAN_RAISE_PA
            state['up'] = 0
        elif state['down'] >= self.FAN_LOWER_STEPS:
            state['pa'] -= self.FAN_LOWER_PA
            state['down'] = 0
        baseline_pa = lo + (baseline - nlo) / (nhi - nlo) * (hi - lo)
        if any((err >= 2.0 for err, _ in zones)):
            state['pa'] = max(state['pa'], baseline_pa)
        state['pa'] = float(np.clip(state['pa'], floor, hi))
        normalized = nlo + (state['pa'] - lo) / (hi - lo) * (nhi - nlo)
        self._selected_fan[ctrl['ahu_id']] = float(normalized)
        return float(normalized)

    def _economizer_pressure(self, ctrl, u):
        return self._selected_fan.get(ctrl['ahu_id'], super()._economizer_pressure(ctrl, u))

    def _economizer_pressure_pa(self, ctrl, u):
        ranges = self._fan_range(ctrl)
        if not self.config['fan_reset'] or ranges is None:
            return super()._economizer_pressure_pa(ctrl, u)
        lo, hi, nlo, nhi = ranges
        pressure = lo + (self._economizer_pressure(ctrl, u) - nlo) / (nhi - nlo) * (hi - lo)
        return max(pressure, float(np.clip(self.FAN_FLOOR_PA, lo, hi)))


class TransferPolicy(smart_buildings_inference_server.Policy):
    def __init__(self, building_meta_data, action_spec):
        super().__init__(building_meta_data, action_spec)
        self.controller = TeamController(building_meta_data, action_spec, preset='precondition')

    def get_action(self, obs):
        return self.controller.get_action(obs)


smart_buildings_inference_server.SmartBuildingsInferenceServer(TransferPolicy).run(
    competition_data_folder=str(data_root),
)
