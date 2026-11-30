"""Run headless, versioned evaluations with the starter-kit simulator."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import csv
from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
from importlib.metadata import PackageNotFoundError, version
import inspect
import json
import math
import multiprocessing
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter
import tomllib
import traceback
from typing import Any
from uuid import uuid4

import gin
import numpy as np

from smart_buildings import evaluate
from smart_buildings.baselines.pid import PIDPolicy
from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.baselines.transfer_policy import TransferPolicy


ROOT = evaluate.PROJECT_ROOT
SPLITS = ("smoke", "screen", "dev", "holdout", "all")
SCHEMA_VERSION = 1
WEIGHTS = (0.6, 0.2, 0.2)
REL_TOL = 1e-6
ABS_TOL = 1e-8
CASE_NAME = re.compile(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+")
CASE_FILES = ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy")
NORMALIZED_COMPONENTS = (
    "normalized_productivity_regret",
    "normalized_energy_cost",
    "normalized_carbon_emission",
)


def json_text(value: Any) -> str:
    return json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"


def write_summary(path: Path, summary: dict[str, Any]) -> None:
    """Publish a complete JSON summary, including on Windows."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(json_text(summary).encode("utf-8"))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def display_path(path: Path) -> str:
    if path.is_relative_to(ROOT):
        return path.relative_to(ROOT).as_posix()
    return path.as_posix()


def lf_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def file_sha256(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix in {".py", ".gin", ".yaml", ".json", ".csv"}:
        data = lf_bytes(data)
    return hashlib.sha256(data).hexdigest()


def fingerprint(data: Any) -> str:
    return hashlib.sha256(json_text(data).encode("utf-8")).hexdigest()


def file_hashes(paths: Sequence[Path]) -> dict[str, str]:
    hashes = {}
    for path in paths:
        path = path.resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError(f"Input must be inside the repository: {path}")
        hashes[display_path(path)] = file_sha256(path)
    return hashes


def read_scenarios(data: dict[str, Any], split: str) -> tuple[Path, list[str]]:
    if data.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
        raise ValueError("Unsupported scenario manifest schema_version")
    for key in ("id", "scenarios_dir"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Scenario manifest requires a non-empty {key!r}")
    scenario_dir = Path(data["scenarios_dir"])
    resolved = (ROOT / scenario_dir).resolve()
    if scenario_dir.is_absolute() or not resolved.is_relative_to(ROOT):
        raise ValueError("scenarios_dir must be relative to the repository root")
    cases = []
    for key in ("dev", "holdout") if split == "all" else (split,):
        group = data.get(key)
        if not isinstance(group, list) or any(
            not isinstance(case, str) or not CASE_NAME.fullmatch(case) for case in group
        ):
            raise ValueError(f"Invalid {key!r} list; expected building/weather pairs")
        cases.extend(group)
    if not cases:
        raise ValueError(f"Scenario split {split!r} is empty")
    if len(set(case.casefold() for case in cases)) != len(cases):
        raise ValueError(f"Scenario split {split!r} contains duplicate pairs")
    return resolved, cases


def gin_files(config) -> Iterator[Path]:
    yield ROOT / config.filename
    for included in config.includes:
        yield from gin_files(included)


def case_input_hashes(directory: Path) -> dict[str, str]:
    """Fingerprint the case files and the paths resolved by the generated Gin."""
    files = [directory / name for name in CASE_FILES]
    gin.clear_config()
    try:
        config = gin.parse_config_file(str(files[0]))
        files.extend(gin_files(config))
        layout = gin.get_bindings(
            "sim/FloorPlanBasedBuilding", resolve_references=False
        )
        for name in ("floor_plan_filepath", "zone_map_filepath"):
            files.append(ROOT / deepcopy(layout[name]))
        weather = gin.get_bindings("sim/ReplayWeatherController").get(
            "local_weather_path"
        )
        if weather is not None:
            files.append(ROOT / weather)
        return file_hashes(files)
    finally:
        gin.clear_config()


def policy_details(preset: str) -> dict[str, Any]:
    directory = ROOT / "smart_buildings" / "baselines"
    paths = [directory / name for name in ("pid.py", "pid_plus.py")]
    policy_class = PIDWaterResetPolicy
    kwargs = {}
    if preset != "pid_water":
        policy_class = TransferPolicy
        paths.append(directory / "transfer_policy.py")
        kwargs = {"preset": preset}
    config = {
        "class": f"{policy_class.__module__}.{policy_class.__qualname__}",
        "kwargs": kwargs,
        "pid_defaults": {
            name: parameter.default
            for name, parameter in inspect.signature(PIDPolicy).parameters.items()
            if parameter.default is not inspect.Parameter.empty
        },
        "class_parameters": {
            name: getattr(policy_class, name)
            for name in dir(policy_class)
            if name.isupper() and isinstance(getattr(policy_class, name), (int, float))
        },
    }
    return {
        "config": config,
        "policy_sha256": fingerprint({"config": config, "files": file_hashes(paths)}),
    }


def source_details() -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.check_output(
            ("git", *args), cwd=ROOT, text=True, encoding="utf-8"
        ).strip()

    simulator_files = [Path(evaluate.__file__)]
    simulator_files.extend(
        path
        for path in (ROOT / "smart_buildings" / "smart_control").rglob("*.py")
        if not path.name.endswith("_test.py")
    )
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    packages = [pin.split("==", 1)[0] for pin in project["project"]["dependencies"]]
    status = git("status", "--porcelain")
    return {
        "source_revision": git("rev-parse", "HEAD"),
        "source_dirty": bool(status),
        "source_status": status.splitlines(),
        "runner_sha256": file_sha256(Path(__file__)),
        "simulator_sha256": fingerprint(file_hashes(simulator_files)),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": {name: version(name) for name in packages},
    }


def validate_action(action, action_spec) -> None:
    """Check the action sent to env without coercion or clipping."""
    if not isinstance(action, dict) or action.keys() != action_spec.keys():
        raise ValueError(
            f"Action must have exactly these keys: {', '.join(action_spec)}"
        )
    for name, spec in action_spec.items():
        values = action[name]
        if not isinstance(values, np.ndarray):
            raise ValueError(f"{name} must be a numpy array")
        if values.shape != spec.shape:
            raise ValueError(f"{name} shape {values.shape} does not match {spec.shape}")
        if values.dtype != spec.dtype:
            raise ValueError(f"{name} dtype {values.dtype} does not match {spec.dtype}")
        if not np.isfinite(values).all():
            raise ValueError(f"{name} contains a non-finite value")
        if (values < spec.low).any() or (values > spec.high).any():
            raise ValueError(f"{name} contains a value outside the action bounds")


def rollout_metrics(tracker, steps: int) -> dict[str, Any]:
    """Check the scored horizon and derive penalties from the same rollout."""
    if len(tracker.rewards) != steps:
        raise ValueError(f"Episode ended after {len(tracker.rewards)} of {steps} steps")
    weights = (
        tracker.productivity_weight,
        tracker.energy_weight,
        tracker.carbon_weight,
    )
    if weights != WEIGHTS:
        raise ValueError(f"Unexpected reward weights {weights}; expected {WEIGHTS}")
    if len(tracker.reward_components) != steps or len(tracker.occupancy) != steps:
        raise ValueError("Tracker is missing reward components or occupancy for a step")

    comfort, energy, carbon = [], [], []
    for step, (reward, component, occupancy) in enumerate(
        zip(tracker.rewards, tracker.reward_components, tracker.occupancy, strict=True),
        1,
    ):
        productivity, cost, emission = (component[key] for key in NORMALIZED_COMPONENTS)
        if not all(
            math.isfinite(value)
            for value in (reward, productivity, cost, emission, occupancy)
        ):
            raise ValueError(
                f"Non-finite reward, component or occupancy at step {step}"
            )
        if reward > 0 or productivity > 0 or cost < 0 or emission < 0 or occupancy < 0:
            raise ValueError(
                f"Unexpected sign for reward, component or occupancy at step {step}"
            )
        penalties = (
            -weights[0] * productivity,
            weights[1] * cost,
            weights[2] * emission,
        )
        if not math.isclose(-reward, sum(penalties), rel_tol=REL_TOL, abs_tol=ABS_TOL):
            raise ValueError(
                f"Reward does not match weighted components at step {step}"
            )
        comfort.append(penalties[0])
        energy.append(penalties[1])
        carbon.append(penalties[2])
    total_reward = math.fsum(tracker.rewards)
    score = abs(total_reward / steps)
    losses = [math.fsum(values) / steps for values in (comfort, energy, carbon)]
    if not math.isclose(score, sum(losses), rel_tol=REL_TOL, abs_tol=ABS_TOL):
        raise ValueError("Score does not match the sum of weighted losses")
    return {
        "total_reward": total_reward,
        "avg_reward": total_reward / steps,
        "score": score,
        "comfort_loss": losses[0],
        "energy_loss": losses[1],
        "carbon_loss": losses[2],
        "occupied_steps": sum(value > 0 for value in tracker.occupancy),
    }


@dataclass(frozen=True)
class Rollout:
    output_dir: Path
    scenarios_dir: Path
    case: str
    preset: str
    steps: int
    components: bool
    case_sha256: str | None
    policy_sha256: str
    simulator_sha256: str
    input_error: str | None


def run_case(job: Rollout) -> bool:
    case_dir = job.output_dir / job.case / job.preset
    case_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "case": job.case,
        "policy": job.preset,
        "case_sha256": job.case_sha256,
        "policy_sha256": job.policy_sha256,
        "simulator_sha256": job.simulator_sha256,
        "total_steps": 0,
    }
    started = perf_counter()
    with (case_dir / "run.log").open("w", encoding="utf-8") as log:
        print(f"{job.case} / {job.preset}: requesting {job.steps} steps", file=log)
        try:
            with redirect_stdout(log), redirect_stderr(log):
                if job.input_error:
                    raise ValueError(job.input_error)
                input_dir = job.scenarios_dir / job.case
                env = evaluate.load_hybrid_environment(input_dir / "config.gin")
                env.metrics_path = None
                tracker = evaluate.SimulationTracker(env, capture_snapshots=False)
                metadata = evaluate.create_building_meta_data(env, input_dir)
                action_spec = env.action_spec()
                policy = (
                    PIDWaterResetPolicy(metadata, action_spec)
                    if job.preset == "pid_water"
                    else TransferPolicy(metadata, action_spec, preset=job.preset)
                )
                print("Actions:", {key: str(spec) for key, spec in action_spec.items()})
                tracker.reset()
                elapsed_steps = 0.0
                for step in range(1, job.steps + 1):
                    action = evaluate.get_policy_action(policy, tracker.last_obs)
                    try:
                        validate_action(action, action_spec)
                    except ValueError as exc:
                        raise ValueError(
                            f"Invalid action at step {step}: {exc}"
                        ) from exc
                    step_started = perf_counter()
                    _, _, terminated, truncated, _ = tracker.step(action)
                    elapsed_steps += perf_counter() - step_started
                    summary["total_steps"] = step
                    if terminated or truncated:
                        break
                summary.update(rollout_metrics(tracker, job.steps))
                summary["seconds_per_step"] = elapsed_steps / job.steps
                if job.components:
                    components_path = case_dir / "reward_components.csv"
                    with components_path.open("w", encoding="utf-8", newline="") as out:
                        writer = csv.DictWriter(
                            out,
                            fieldnames=list(tracker.reward_components[0]),
                            lineterminator="\n",
                        )
                        writer.writeheader()
                        writer.writerows(
                            row | {"timestamp": row["timestamp"].isoformat()}
                            for row in tracker.reward_components
                        )
                    summary["components_sha256"] = file_sha256(components_path)
                summary["status"] = "ok"
        except Exception as exc:
            summary.update(status="error", error=f"{type(exc).__name__}: {exc}")
            traceback.print_exc(file=log)
        summary["wall_seconds"] = perf_counter() - started
        print(
            f"{summary['status']}: {summary['total_steps']} completed steps", file=log
        )
    write_summary(case_dir / "summary.json", summary)
    if summary["status"] == "error":
        print(
            f"{job.case} / {job.preset}: {summary['error']}",
            file=sys.stderr,
            flush=True,
        )
        return False
    print(f"{job.case} / {job.preset}: ok", flush=True)
    return True


def run(args: argparse.Namespace) -> int:
    output_dir = args.results_dir.resolve()
    manifest_path = output_dir / "run_manifest.json"
    if manifest_path.exists():
        raise ValueError(
            f"Run already exists: {manifest_path}. Choose a new results directory."
        )
    if len(set(args.presets)) != len(args.presets):
        raise ValueError("Presets must be unique")
    raw_manifest = args.manifest.read_bytes()
    data = json.loads(raw_manifest)
    if not isinstance(data, dict):
        raise ValueError("Scenario manifest must be a JSON object")
    scenarios_dir, cases = read_scenarios(data, args.split)
    source = source_details()
    presets = {preset: policy_details(preset) for preset in args.presets}
    inputs: dict[str, dict[str, Any]] = {}
    for case in cases:
        try:
            files = case_input_hashes(scenarios_dir / case)
            inputs[case] = {"case_sha256": fingerprint(files), "files": files}
        except Exception as exc:
            inputs[case] = {
                "case_sha256": None,
                "error": f"{type(exc).__name__}: {exc}",
            }
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "run_id": uuid4().hex,
        "created_at": datetime.now(UTC).isoformat(),
        **source,
        "manifest_id": data["id"],
        "manifest_path": display_path(args.manifest.resolve()),
        "manifest_sha256": hashlib.sha256(lf_bytes(raw_manifest)).hexdigest(),
        "manifest_file_sha256": hashlib.sha256(raw_manifest).hexdigest(),
        "scenarios_dir": display_path(scenarios_dir),
        "split": args.split,
        "cases": cases,
        "inputs": inputs,
        "presets": presets,
        "steps": args.steps,
        "workers": args.workers,
        "components": args.components,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json_text(manifest))
    jobs = [
        Rollout(
            output_dir,
            scenarios_dir,
            case,
            preset,
            args.steps,
            args.components,
            inputs[case]["case_sha256"],
            presets[preset]["policy_sha256"],
            source["simulator_sha256"],
            inputs[case].get("error"),
        )
        for case in cases
        for preset in args.presets
    ]
    if args.workers == 1:
        results = [run_case(job) for job in jobs]
    else:
        with ProcessPoolExecutor(
            max_workers=min(args.workers, len(jobs)),
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            pending = {pool.submit(run_case, job): job for job in jobs}
            results = []
            for future in as_completed(pending):
                try:
                    results.append(future.result())
                except Exception as exc:
                    job = pending[future]
                    print(
                        f"{job.case} / {job.preset}: worker failed: {exc}",
                        file=sys.stderr,
                    )
                    results.append(False)
    print(f"{sum(results)}/{len(jobs)} rollouts completed. Manifest: {manifest_path}")
    return 0 if all(results) else 1


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    runner = commands.add_parser("run", help="Evaluate selected presets headlessly")
    runner.add_argument("--manifest", type=Path, required=True)
    runner.add_argument("--split", choices=SPLITS, required=True)
    runner.add_argument(
        "--presets",
        choices=("pid_water", *TransferPolicy.PRESETS),
        nargs="+",
        required=True,
    )
    runner.add_argument("--steps", type=positive_int, required=True)
    runner.add_argument("--results-dir", type=Path, required=True)
    runner.add_argument("--workers", type=positive_int, default=1)
    runner.add_argument("--components", action="store_true")
    runner.set_defaults(command=run)
    args = parser.parse_args(argv)
    if Path.cwd() != ROOT:
        parser.error(f"Run from the repository root: {ROOT}")
    try:
        return args.command(args)
    except (
        OSError,
        ValueError,
        PackageNotFoundError,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"team_eval: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
