"""Headless, versioned evaluation and paired comparison of team presets."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import redirect_stderr, redirect_stdout
import csv
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import time
import traceback

for thread_var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(thread_var, "1")

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
POLICY_FILES = ["smart_buildings/baselines/pid.py", "smart_buildings/baselines/pid_plus.py",
                "smart_buildings/baselines/transfer_policy.py"]


def digest(paths):
    result = hashlib.sha256()
    for path in sorted(set(Path(p).resolve() for p in paths)):
        relative = path.relative_to(ROOT).as_posix()
        result.update(relative.encode() + b"\0" + path.read_bytes() + b"\0")
    return result.hexdigest()


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def cases_for(manifest, split):
    cases = manifest["dev"] + manifest["holdout"] if split == "all" else manifest[split]
    if not cases or len(cases) != len(set(cases)):
        raise ValueError("Scenario split is empty or contains duplicates")
    for case in cases:
        if len(Path(case).parts) != 2 or ".." in Path(case).parts:
            raise ValueError(f"Invalid scenario: {case}")
    return cases


def validate_action(action, spec):
    if set(action) != {"continuous_action", "discrete_action"}:
        raise ValueError("Action keys do not match the hybrid contract")
    for key, dtype, low, high in (("continuous_action", np.float32, -1, 1),
                                  ("discrete_action", np.int32, 0, 1)):
        value = np.asarray(action[key])
        if value.dtype != dtype or value.shape != spec[key].shape:
            raise ValueError(f"Invalid dtype/shape for {key}")
        if not np.isfinite(value).all() or np.any(value < low) or np.any(value > high):
            raise ValueError(f"Invalid action values for {key}")


def validate_summary(row, steps):
    if row.get("status") != "ok" or row.get("total_steps") != steps:
        raise ValueError("Incomplete or failed episode")
    keys = ("score", "total_reward", "avg_reward", "comfort_loss", "energy_loss",
            "carbon_loss", "seconds_per_step", "wall_seconds", "occupied_steps")
    if not all(isinstance(row.get(k), (float, int)) and math.isfinite(row[k]) for k in keys):
        raise ValueError("Missing or nonfinite summary")
    score = abs(row["total_reward"] / steps)
    if row["total_reward"] > 1e-8 or any(row[k] < -1e-8 for k in ("comfort_loss", "energy_loss", "carbon_loss")):
        raise ValueError("Reward component signs violate the scoring contract")
    for value in (row["score"], -row["avg_reward"], sum(row[k] for k in ("comfort_loss", "energy_loss", "carbon_loss"))):
        if not math.isclose(value, score, rel_tol=1e-6, abs_tol=1e-8):
            raise ValueError("Score or weighted components do not reconcile")


def provenance(manifest_path, cases, steps, presets, components):
    from smart_buildings.baselines.transfer_policy import TransferPolicy
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    scenario_root = ROOT / manifest["scenarios_dir"]
    inputs = {}
    for case in cases:
        directory = scenario_root / case
        files = [directory / name for name in ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy")]
        config = files[0].read_text(encoding="utf-8")
        for relative in re.findall(r"['\"]([^'\"\n]+\.csv)['\"]", config):
            files.append(ROOT / relative)
        inputs[case] = digest(files)
    simulator_files = list((ROOT / "smart_buildings/smart_control").rglob("*.py")) + [ROOT / "smart_buildings/evaluate.py"]
    packages = {name: version(name) for name in (
        "numpy", "numba", "pandas", "gymnasium", "gin-config", "scipy", "protobuf")}
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    policy_hashes = {
        preset: digest([ROOT / path for path in POLICY_FILES[:2 if preset == "pid_water" else 3]])
        for preset in presets
    }
    configs = {preset: {"RESET_FULL_K": 4.0, **(TransferPolicy.PRESETS[preset] if preset != "pid_water" else {})}
               for preset in presets}
    return {"schema_version": 1, "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "simulator_sha256": digest(simulator_files), "policy_sha256": policy_hashes,
            "inputs": inputs, "steps": steps, "presets": presets, "configs": configs,
            "components": components, "python": platform.python_version(), "packages": packages,
            "platform": platform.platform(), "runner_sha256": digest([Path(__file__)]), "source_revision": revision, "dirty_files": dirty,
            "scenarios_dir": manifest["scenarios_dir"], "cases": cases}


def run_case(job):
    case, preset, run_dir, metadata = job
    os.chdir(ROOT)
    os.environ.setdefault("MPLBACKEND", "Agg")
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".venv/matplotlib-cache"))
    directory = Path(run_dir) / case / preset
    directory.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    fingerprints = {"case": case, "policy": preset, "case_sha256": metadata["inputs"][case],
                    "policy_sha256": metadata["policy_sha256"][preset],
                    "simulator_sha256": metadata["simulator_sha256"], "config": metadata["configs"][preset]}
    with (directory / "run.log").open("w", encoding="utf-8", buffering=1) as log, redirect_stdout(log), redirect_stderr(log):
        try:
            from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
            from smart_buildings.baselines.transfer_policy import TransferPolicy
            from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment
            from smart_buildings.smart_control.utils.scenario_generator import SimulationTracker
            scenario = ROOT / metadata["scenarios_dir"] / case
            env = load_hybrid_environment(scenario / "config.gin")
            env.metrics_path = None
            env._occupancy_normalization_constant = 125.0
            building = create_building_meta_data(env, scenario)
            spec = env.action_spec()
            policy = PIDWaterResetPolicy(building, spec) if preset == "pid_water" else TransferPolicy(building, spec, preset=preset)
            tracker = SimulationTracker(env, capture_snapshots=False)
            tracker.reset()
            step_time = 0.0
            for step in range(metadata["steps"]):
                action = policy.get_action(tracker.last_obs)
                validate_action(action, spec)
                t0 = time.perf_counter()
                _, _, terminated, truncated, _ = tracker.step(action)
                step_time += time.perf_counter() - t0
                if (step + 1) % 288 == 0:
                    print(f"step={step+1}/{metadata['steps']} reward={sum(tracker.rewards):.9f}", flush=True)
                if (terminated or truncated) and step + 1 < metadata["steps"]:
                    raise ValueError(f"Episode ended early at {step+1}")
            n = len(tracker.rewards)
            total = float(np.sum(tracker.rewards))
            result = {**fingerprints, "status": "ok", "total_steps": n, "total_reward": total,
                      "avg_reward": total / n, "score": abs(total / n),
                      "occupied_steps": sum(x > 0 for x in tracker.occupancy),
                      "seconds_per_step": step_time / n, "wall_seconds": time.perf_counter() - started}
            for key, field, weight in (
                ("comfort_loss", "normalized_productivity_regret", -tracker.productivity_weight),
                ("energy_loss", "normalized_energy_cost", tracker.energy_weight),
                ("carbon_loss", "normalized_carbon_emission", tracker.carbon_weight)):
                result[key] = weight * sum(float(r[field]) for r in tracker.reward_components) / n
            validate_summary(result, metadata["steps"])
            if metadata["components"]:
                output = directory / "reward_components.csv"
                with output.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=tracker.reward_components[0].keys())
                    writer.writeheader()
                    writer.writerows(tracker.reward_components)
                result["components_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
            atomic_json(directory / "summary.json", result)
            print(json.dumps(result), flush=True)
            return result
        except Exception:
            error = traceback.format_exc()
            print(error, flush=True)
            result = {**fingerprints, "status": "error", "error": error}
            atomic_json(directory / "summary.json", result)
            return result


def can_resume(directory, metadata, case, preset):
    try:
        row = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
        validate_summary(row, metadata["steps"])
        for field, expected in (("case_sha256", metadata["inputs"][case]),
                                ("policy_sha256", metadata["policy_sha256"][preset]),
                                ("simulator_sha256", metadata["simulator_sha256"]),
                                ("config", metadata["configs"][preset])):
            if row[field] != expected:
                return False
        if metadata["components"]:
            raw = (directory / "reward_components.csv").read_bytes()
            if hashlib.sha256(raw).hexdigest() != row.get("components_sha256"):
                return False
        return True
    except (OSError, ValueError, KeyError):
        return False


def run(args):
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    cases = cases_for(manifest, args.split)
    metadata = provenance(args.manifest, cases, args.steps, args.presets, args.components)
    run_dir = Path(args.results_dir[0]).resolve()
    target = run_dir / "run_manifest.json"
    if target.exists():
        previous = json.loads(target.read_text(encoding="utf-8"))
        ignored = {"created_at_utc", "source_revision", "dirty_files"}
        if {k:v for k,v in previous.items() if k not in ignored} != {k:v for k,v in metadata.items() if k not in ignored}:
            raise ValueError("Run fingerprint changed; choose a new results directory")
        if not args.resume:
            raise ValueError("Run exists; use --resume or a new directory")
    else:
        metadata["created_at_utc"] = datetime.now(timezone.utc).isoformat()
        atomic_json(target, metadata)
    jobs = []
    for case in cases:
        for preset in args.presets:
            directory = run_dir / case / preset
            if args.resume and can_resume(directory, metadata, case, preset):
                print(f"REUSE {case} {preset}", flush=True)
                continue
            if (directory / "run.log").exists():
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                (directory / "run.log").rename(directory / f"run-{stamp}.log")
            jobs.append((case, preset, str(run_dir), metadata))
    failed = 0
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(run_case, job): job for job in jobs}
        for future in as_completed(futures):
            row = future.result()
            failed += row["status"] != "ok"
            print(f"{row['status'].upper()} {row['case']} {row['policy']} score={row.get('score')} ({row.get('wall_seconds',0):.1f}s)", flush=True)
    return int(failed > 0)


def compare(args):
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    cases = cases_for(manifest, args.split)
    rows, issues, fingerprints, steps_set, simulators, input_hashes, policy_hashes, environments = [], [], [], set(), set(), {}, {}, set()
    keyed = {}
    for location in args.results_dir:
        root = Path(location)
        metadata = json.loads((root / "run_manifest.json").read_text(encoding="utf-8"))
        environments.add(json.dumps({k:metadata[k] for k in ("python", "packages", "platform")}, sort_keys=True))
        fingerprints.append({"path": str(root), "sha256": hashlib.sha256((root / 'run_manifest.json').read_bytes()).hexdigest()})
        for case in cases:
            for preset in args.presets:
                path = root / case / preset / "summary.json"
                if not path.exists():
                    continue
                row = json.loads(path.read_text(encoding="utf-8"))
                try:
                    validate_summary(row, metadata["steps"])
                    for field, expected in (("case", case), ("policy", preset),
                                            ("case_sha256", metadata["inputs"][case]),
                                            ("simulator_sha256", metadata["simulator_sha256"]),
                                            ("policy_sha256", metadata["policy_sha256"][preset]),
                                            ("config", metadata["configs"][preset])):
                        if row[field] != expected:
                            raise ValueError(f"Fingerprint mismatch: {field}")
                    if args.require_full and row["total_steps"] != 8640:
                        raise ValueError("Full comparison requires 8640 steps")
                    key = (case, preset)
                    if key in keyed:
                        a, b = dict(keyed[key]), dict(row)
                        a.pop("summary_path", None)
                        if a != b:
                            raise ValueError("Conflicting duplicate result")
                        continue
                    steps_set.add(row["total_steps"])
                    simulators.add(row["simulator_sha256"])
                    if case in input_hashes and input_hashes[case] != row["case_sha256"]:
                        raise ValueError("Input hash differs across presets")
                    if preset in policy_hashes and policy_hashes[preset] != row["policy_sha256"]:
                        raise ValueError("Policy hash differs across runs")
                    input_hashes[case], policy_hashes[preset] = row["case_sha256"], row["policy_sha256"]
                    row["summary_path"] = str(path)
                    keyed[key] = row
                except (ValueError, KeyError) as exc:
                    issues.append(f"{path}: {exc}")
    for case in cases:
        for preset in args.presets:
            if (case, preset) not in keyed:
                issues.append(f"Missing valid result: {case}/{preset}")
    if len(steps_set) != 1 or len(simulators) != 1 or len(environments) != 1:
        issues.append("Mixed steps, simulator or environment fingerprints")
    summaries = []
    for preset in args.presets:
        values = [keyed[(case, preset)] for case in cases if (case, preset) in keyed]
        if len(values) == len(cases):
            worst = max(values, key=lambda x:x["score"])
            summaries.append({"preset": preset, "n_cases": len(values),
                              "mean_score": sum(x["score"] for x in values) / len(values),
                              "worst_case": worst["case"], "worst_case_score": worst["score"]})
    for (case, preset), row in keyed.items():
        row["delta"] = row["score"] - keyed[(case, args.reference)]["score"] if args.reference and (case, args.reference) in keyed else None
        rows.append(row)
    data = {"schema_version": 1, "status": "error" if issues else "ok", "steps": sorted(steps_set),
            "runs": fingerprints, "rows": rows, "issues": issues,
            "summaries": sorted(summaries, key=lambda x:(x["mean_score"], x["worst_case_score"], x["preset"]))}
    output = Path(args.output_dir)
    atomic_json(output / "comparison.json", data)
    fields = ["case", "policy", "total_steps", "occupied_steps", "score", "comfort_loss", "energy_loss", "carbon_loss", "delta", "wall_seconds", "status", "summary_path"]
    with (output / "comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"summaries":data["summaries"], "issues":issues}, indent=2))
    return int(bool(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "compare"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--manifest", required=True)
        cmd.add_argument("--split", choices=["smoke", "screen", "dev", "holdout", "all"], required=True)
        cmd.add_argument("--presets", nargs="+", required=True)
        cmd.add_argument("--results-dir", nargs="+", required=True)
        if name == "run":
            cmd.add_argument("--steps", type=int, default=8640)
            cmd.add_argument("--workers", type=int, default=1)
            cmd.add_argument("--components", action="store_true")
            cmd.add_argument("--resume", action="store_true")
        else:
            cmd.add_argument("--reference")
            cmd.add_argument("--require-full", action="store_true")
            cmd.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    if args.command == "run" and (args.steps <= 0 or args.workers <= 0 or len(args.results_dir) != 1):
        parser.error("run requires positive steps/workers and exactly one results directory")
    os.chdir(ROOT)
    try:
        return run(args) if args.command == "run" else compare(args)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
