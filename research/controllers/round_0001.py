import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy


class EcoHeatingPressurePolicy(PIDWaterResetPolicy):
    """Cap AHU pressure during off-schedule heating."""

    # Midpoint of the 0–2000 Pa command range.
    ECO_HEATING_PRESSURE_CAP = 0.0

    def __init__(self, building_meta_data, action_spec):
        super().__init__(building_meta_data, action_spec)
        field_indices = {name: idx for idx, name in enumerate(self.field_names)}
        self._comfort_now_idx = field_indices.get("comfort_mode_now")
        self._comfort_soon_idx = field_indices.get("comfort_mode_soon")
        self._ahu_actions = [
            (ctrl["run_discrete_idx"], ctrl["temp_idx"], ctrl["pressure_idx"])
            for ctrl in self.ahu_controllers
            if ctrl["pressure_idx"] is not None
        ]

    @property
    def name(self) -> str:
        return "r0001"

    def get_action(self, obs: np.ndarray) -> dict[str, np.ndarray]:
        action = super().get_action(obs)
        if self._comfort_now_idx is None or self._comfort_soon_idx is None:
            return action
        if obs[self._comfort_now_idx] != 0 or obs[self._comfort_soon_idx] != 0:
            return action

        continuous = action["continuous_action"]
        discrete = action["discrete_action"]
        for run_idx, temp_idx, pressure_idx in self._ahu_actions:
            if discrete[run_idx] and continuous[temp_idx] > 0.0:
                continuous[pressure_idx] = min(
                    continuous[pressure_idx], self.ECO_HEATING_PRESSURE_CAP
                )
        return action
