"""Strict policy checks and compact diagnostics on the starter kit evaluator."""

from __future__ import annotations

from importlib import import_module
from math import fsum, isclose, isfinite
from pathlib import Path
from time import perf_counter

ACTION_KEYS = ("continuous_action", "discrete_action")
COMPONENTS = {
    "comfort": ("normalized_productivity_regret", -1),
    "energy": ("normalized_energy_cost", 1),
    "carbon": ("normalized_carbon_emission", 1),
}


class CheckedPolicy:
    def __init__(self, policy, action_spec):
        import numpy as np

        self.policy = policy
        self.seconds = 0.0
        self.max_seconds = 0.0
        self.specs = [
            ("continuous_action", np.dtype("float32"), action_spec["continuous_action"]),
            ("discrete_action", np.dtype("int32"), action_spec["discrete_action"]),
        ]

    def get_action(self, obs):
        import numpy as np

        start = perf_counter()
        action = self.policy.get_action(obs)
        elapsed = perf_counter() - start
        self.seconds += elapsed
        self.max_seconds = max(self.max_seconds, elapsed)
        if not isinstance(action, dict) or action.keys() != set(ACTION_KEYS):
            raise ValueError(f"Expected a dict with exactly {ACTION_KEYS}")

        for name, dtype, spec in self.specs:
            values = action[name]
            if not isinstance(values, np.ndarray) or values.dtype != dtype:
                raise ValueError(f"{name}: expected a NumPy array with dtype {dtype}")
            if values.shape != spec.shape or not np.isfinite(values).all():
                raise ValueError(f"{name}: expected finite values with shape {spec.shape}")
            if (values < spec.low).any() or (values > spec.high).any():
                raise ValueError(f"{name}: command outside the action spec")
        return action


def rollout(scenario: str, entrypoint: str, steps: int, trace_dir: Path | None = None):
    from smart_buildings import evaluate as kit

    scenario_dir = kit.DEFAULT_SCENARIOS_DIR / scenario
    start = perf_counter()
    env = kit.load_hybrid_environment(scenario_dir / "config.gin")
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    tracker = kit.SimulationTracker(env, capture_snapshots=False)
    spec = env.action_spec()
    metadata = kit.create_building_meta_data(env, scenario_dir)
    module, name = entrypoint.split(":")
    policy_class = getattr(import_module(module), name)
    init_start = perf_counter()
    policy = CheckedPolicy(policy_class(metadata, spec), spec)
    init_seconds = perf_counter() - init_start
    summary = kit.run_policy(env, tracker, policy, steps)
    if summary["num_steps"] != steps:
        raise ValueError(f"{scenario}: expected {steps} steps, got {summary['num_steps']}")
    if any(not isfinite(reward) or reward > 0 for reward in tracker.rewards):
        raise ValueError(f"{scenario}: invalid per-step reward")

    weights = dict(
        comfort=tracker.productivity_weight,
        energy=tracker.energy_weight,
        carbon=tracker.carbon_weight,
    )
    losses = {
        key: sign * weights[key] * fsum(row[field] for row in tracker.reward_components)
        / (sum(weights.values()) * steps)
        for key, (field, sign) in COMPONENTS.items()
    }
    score = abs(summary["total_reward"]) / steps
    if not isclose(fsum(losses.values()), score, rel_tol=1e-6, abs_tol=1e-8):
        raise ValueError(f"{scenario}: reward components do not reconstruct the score")

    if trace_dir is not None:
        kit.save_data(tracker, trace_dir, "trace")

    return {
        "scenario": scenario,
        "total_steps": steps,
        "total_reward": summary["total_reward"],
        "score": score,
        "weighted_loss": losses,
        "occupied_steps": sum(value > 0 for value in tracker.occupancy),
        "action_sizes": [metadata["n_discrete_action"], metadata["n_continuous_action"]],
        "policy_init_seconds": init_seconds,
        "policy_mean_step_seconds": policy.seconds / steps,
        "policy_max_step_seconds": policy.max_seconds,
        "simulation_mean_step_seconds": summary["seconds_per_step"],
        "elapsed_seconds": perf_counter() - start,
    }
