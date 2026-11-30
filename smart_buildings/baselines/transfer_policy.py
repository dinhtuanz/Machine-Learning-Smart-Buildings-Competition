"""HVAC control presets based on the official PID water-reset controller.

The baseline retains the original 4 K reset band. Optional presets add schedule
preconditioning and demand-driven fan static pressure. Select a preset using
the constructor; the evaluator uses the release default.

Run it with:

    python -m smart_buildings.evaluate --policies transfer \\
        --buildings building_train_1 --weathers fairbanks_1

A policy needs exactly two things: ``__init__(building_meta_data, action_spec)``
and ``get_action(obs)``. Nothing else is required, there is no base class to
subclass, and nothing needs registering unless you rename the class -- in which
case update ``POLICY_MAP`` in ``evaluate.py``.

## The action

Hybrid, and its shape depends on the building. For a building with ``K`` air
handlers and ``V`` VAV boxes (one per zone):

    discrete_action    int32,   shape (K + 1,)       on/off per AHU, plus the pump
    continuous_action  float32, shape (3K + 2 + 2V,) three setpoints per AHU, two
                                                     for the hot-water system, and
                                                     two per VAV box

Continuous values are normalised to ``[-1, 1]`` and the environment maps them to
physical units. Discrete values are ``{0, 1}``.

**The continuous layout is interleaved, not grouped.** The plant entries run
``[temp_0, pressure_0, recirculation_0, temp_1, ...]`` with the two water-system
entries appended, and the zone entries follow those. Do not assume the ordering:
read ``building_meta_data["temp_indices"]``, ``["pressure_indices"]``,
``["recirculation_indices"]``, ``["water_indices"]`` and
``["zone_action_indices"]`` and scatter into those positions. A policy that
hardcodes the layout will appear to work and quietly drive the wrong actuator.

The first four are positional lists in AHU order. ``zone_action_indices`` is not:
it maps VAV id (``"VAV_7"``) to setpoint name to index, because a zone decision is
about one particular box and there is no order to count along.
``building_meta_data["ahu_zone_assignments"]`` tells you which zones each AHU
serves, in ``room_N`` form -- the matching box is ``VAV_N``.

## What the continuous setpoints do

Per air handler:

| setpoint | effect |
|---|---|
| supply air temperature | how cold or hot the air arriving at the zones is |
| supply air static pressure | how hard the fan pushes, so how much air moves |
| recirculation | fraction of return air reused instead of drawn from outside |

Per VAV box, so per zone:

| setpoint | effect |
|---|---|
| supply air damper | this zone's share of the air the fan is moving |
| reheat valve | hot water to this zone's coil, to temper air that is too cold |

And for the hot-water system:

| setpoint | effect |
|---|---|
| supply water temperature | how hot the heating loop runs |
| differential pressure | how hard the pump pushes water round the loop |

The air side is what moves zone temperature quickly. The water side sets how much
heating capacity is available for the air side to use. The AHU picks one supply
air temperature for every zone it serves, so the dampers and reheat valves are
the only place a per-zone decision can be made at all -- that is where the
headroom over the shipped baselines mostly is.

**The air handler can only cool. All heat in this building comes from the VAV
reheat coils, fed by the hot-water loop.** The AHU mixes return air with outside
air and then cools that mixture down to your setpoint, so what actually leaves it
is::

    supply air = min(mixed air temperature, your setpoint)

Read that formula before you tune the supply air temperature action, because it
means the action goes dead whenever the mixed air is already colder than the
coldest value you are allowed to command. That is not a rare corner.

Work out when it happens. Mixing gives ``mixed = r*return + (1-r)*outside``
with ``r`` capped at 0.70, the coldest setpoint you can command is 285 K, and
return air from a building in band is about 293 K. So the setpoint is inert
whenever outside air is below **-6.8 C**, whatever you command. Over the scored
window of the shipped strips that works out as:

| station | ambient range | hours the setpoint is inert |
|---|---|---|
| singapore | 22.9 to 34.0 C | 0.0% |
| phoenix | 0.4 to 45.6 C | 0.0% |
| atlanta | -3.9 to 35.0 C | 0.0% |
| denver | -21.1 to 37.2 C | 3.8% |
| fairbanks | -42.0 to 28.9 C | 31.5% |

So in the cold the real levers are the hot-water temperature and the reheat
valves, and the supply air temperature action is mostly along for the ride. In
the heat it is one of the strongest levers you have. This is a property of the
plant, stated here so you do not have to discover it by ablation.

**Ventilation floors are enforced by the simulator, not by you.** A running AHU
holds a minimum static pressure, cannot recirculate more than 70%, and every VAV
damper is floored at 10% open. Commanding below a floor is not an error; you
simply get the floor. Occupied zones have to keep receiving outside air, so
"close everything" is not available as an energy strategy.

## The observation

One flat float vector whose length varies by building: 352 for
``building_train_1``, 271 for ``building_train_8``.
``building_meta_data["observation_field_names"]`` gives a name per element, so
build an index table once in ``__init__`` and slice with it, rather than
assuming offsets.

It contains, per zone: air temperature, current heating and cooling setpoints,
damper position, reheat valve position, airflow setpoint. Per air handler: supply
air temperature and setpoint, static pressure and setpoint, airflow and setpoint,
outside air temperature, recirculation, cooling request count, fan status. Plus
the hot-water system, building occupancy, comfort-schedule flags, and cyclically
encoded time of day and day of week.

The damper and reheat positions are what the boxes actually took, which is not
always what you asked for: a command below the ventilation floor is reported back
at the floor.

**There is no weather label, month, station name or building id.** Which climate
you are in has to be inferred from ``outside_air_temperature_sensor``, building
state and time of day. This is deliberate: hardcoding a reference to a held-out
config or weather seed is disqualifying under the competition rules.

## What you are scored on

Per step, a weighted trade-off: 0.6 occupant comfort, 0.2 energy cost, 0.2
carbon. Comfort is judged against a band that widens outside comfort hours, and
the penalty is **unbounded** -- it grows quadratically once a zone is more than
5 K outside the band, so one badly neglected zone can dominate a whole episode.

Doing nothing is not safe, and the zero action is not "nothing". Zero is the
*middle* of each normalised range, so returning a zero action commands every
damper half open and every valve half shut, not off. Look at the shipped
baselines in this directory for reference points. The four that define the
score are ``bang_bang``, ``fixed_setpoint``, ``pid`` and ``pid_water``, and the
two weak ones fail in opposite climates: ``bang_bang`` is the worst of the four
in the cold, ``fixed_setpoint`` the worst of the four in the heat. So the
bottom of the scale is not one controller's bad day, and a policy that beats
the floor everywhere has to be good in both. ``all_off`` is runnable too, as a
sense of what an actually-off building costs, but it is not one of the four.
"""

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy

import numpy as np


class TransferPolicy(PIDWaterResetPolicy):
    """Preset-based HVAC policy with optional preconditioning and fan reset."""

    DEFAULT_PRESET = "baseline"
    PRESETS = {
        "baseline": {"precondition": False, "fan_reset": False},
        "precondition": {"precondition": True, "fan_reset": False},
        "fan_reset": {"precondition": False, "fan_reset": True},
        "precondition_fan": {"precondition": True, "fan_reset": True},
    }
    RESET_FULL_K = 4.0
    FAN_FLOOR_PA = 200.0
    FAN_RAISE_PA = 100.0
    FAN_LOWER_PA = 50.0
    FAN_RAISE_STEPS = 3
    FAN_LOWER_STEPS = 6

    def __init__(self, building_meta_data, action_spec, *, preset=None):
        self.preset = preset if preset is not None else self.DEFAULT_PRESET
        if self.preset not in self.PRESETS:
            raise ValueError(f"Unknown preset {self.preset!r}; choose from {tuple(self.PRESETS)}")
        self.config = dict(self.PRESETS[self.preset])
        super().__init__(building_meta_data, action_spec)
        self._schedule_indices = {}
        for flag in ("comfort_mode_now", "comfort_mode_soon"):
            matches = [i for i, name in enumerate(self.field_names)
                       if name == flag or name.startswith(flag + "_")]
            self._schedule_indices[flag] = matches[0] if len(matches) == 1 else None
        normalizers = building_meta_data.get("action_normalization_metadata", {})
        self._fan_normalizer = {
            ctrl["ahu_id"]: normalizers.get(
                f"{ctrl['ahu_id']}_supply_air_static_pressure_setpoint",
                normalizers.get("supply_air_static_pressure_setpoint"))
            for ctrl in self.ahu_controllers
        }

    @property
    def name(self):
        return "transfer"

    def reset(self):
        super().reset()
        self._water_integral = 0.0
        self._last_efforts = []
        self._fan_state = {}
        self._selected_fan = {}

    def _control_band(self, obs):
        fallback = super()._control_band(obs)
        if not self.config["precondition"]:
            return fallback
        values = []
        for flag in ("comfort_mode_now", "comfort_mode_soon"):
            idx = self._schedule_indices.get(flag)
            if idx is None or not np.isfinite(obs[idx]) or float(obs[idx]) not in (0.0, 1.0):
                return fallback
            values.append(bool(obs[idx]))
        return self.comfort_temp_window if any(values) else self.eco_temp_window

    def _idle_ahu(self, ctrl):
        self._fan_state.pop(ctrl["ahu_id"], None)
        self._selected_fan.pop(ctrl["ahu_id"], None)

    def _fan_range(self, ctrl):
        meta = self._fan_normalizer.get(ctrl["ahu_id"]) if isinstance(self._fan_normalizer, dict) else None
        if not isinstance(meta, dict):
            return None
        try:
            values = tuple(float(meta[k]) for k in (
                "min_native_value", "max_native_value",
                "min_normalized_value", "max_normalized_value"))
        except (KeyError, TypeError, ValueError):
            return None
        lo, hi, nlo, nhi = values
        if not all(np.isfinite(values)) or hi <= lo or nhi <= nlo:
            return None
        return values

    def _fan_pressure(self, obs, ctrl, u, low, high):
        baseline = super()._fan_pressure(obs, ctrl, u, low, high)
        self._selected_fan[ctrl["ahu_id"]] = baseline
        ranges = self._fan_range(ctrl)
        if not self.config["fan_reset"] or ranges is None or ctrl["pressure_idx"] is None:
            return baseline
        zones = []
        for vav, obs_idx, actions in ctrl["zones"]:
            if "supply_air_damper_percentage_command" not in actions:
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
        state = self._fan_state.setdefault(ctrl["ahu_id"], {"pa": floor, "up": 0, "down": 0})
        increase = any(opening >= 0.90 and err > 0.20 for err, opening in zones)
        decrease = all(opening <= 0.55 for _, opening in zones) or all(err < 0.10 for err, _ in zones)
        state["up"] = state["up"] + 1 if increase else 0
        state["down"] = state["down"] + 1 if decrease and not increase else 0
        if state["up"] >= self.FAN_RAISE_STEPS:
            state["pa"] += self.FAN_RAISE_PA
            state["up"] = 0
        elif state["down"] >= self.FAN_LOWER_STEPS:
            state["pa"] -= self.FAN_LOWER_PA
            state["down"] = 0
        baseline_pa = lo + (baseline - nlo) / (nhi - nlo) * (hi - lo)
        if any(err >= 2.0 for err, _ in zones):
            state["pa"] = max(state["pa"], baseline_pa)
        state["pa"] = float(np.clip(state["pa"], floor, hi))
        normalized = nlo + (state["pa"] - lo) / (hi - lo) * (nhi - nlo)
        self._selected_fan[ctrl["ahu_id"]] = float(normalized)
        return float(normalized)

    def _economizer_pressure(self, ctrl, u):
        return self._selected_fan.get(ctrl["ahu_id"], super()._economizer_pressure(ctrl, u))

    def _economizer_pressure_pa(self, ctrl, u):
        ranges = self._fan_range(ctrl)
        if not self.config["fan_reset"] or ranges is None:
            return super()._economizer_pressure_pa(ctrl, u)
        lo, hi, nlo, nhi = ranges
        pressure = lo + (self._economizer_pressure(ctrl, u) - nlo) / (nhi - nlo) * (hi - lo)
        return max(pressure, float(np.clip(self.FAN_FLOOR_PA, lo, hi)))
