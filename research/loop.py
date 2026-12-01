"""Run, compare and close Smart Buildings research rounds from the repo root."""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from math import isfinite
from pathlib import Path
import os
import platform
import sys
from tempfile import NamedTemporaryFile
from statistics import mean
from time import perf_counter
import tomllib

from research.evaluation import COMPONENTS, rollout
from score_leaderboard import BASELINE_STEPS

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
STATE = RESEARCH / "state.json"
RESULTS = ROOT / "results" / "research"
SIM = ROOT / "smart_buildings"
STAGES = ("smoke", "screen", "dev", "holdout", "full")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_text(
            json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def source_hash(paths, identity):
    digest = sha256(json.dumps(identity, sort_keys=True).encode("utf-8"))
    for path in sorted(set(paths)):
        data = path.read_bytes()
        if path.suffix in {".py", ".json", ".yaml", ".gin", ".toml", ".csv"}:
            data = data.replace(b"\r\n", b"\n")
        digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(sha256(data).digest())
    return digest.hexdigest()


def environment():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    versions = {}
    for pin in project["project"]["dependencies"]:
        name, _, expected = pin.partition("==")
        installed = version(name)
        if expected and installed != expected:
            raise ValueError(f"{name}: installed {installed}, expected {expected}")
        versions[name] = installed
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "dependencies": versions,
    }


class Research:
    def __init__(self):
        import yaml

        self.protocol = read_json(RESEARCH / "protocol.json")
        self.protocol_hash = source_hash([RESEARCH / "protocol.json"], None)
        self.policies = read_json(RESEARCH / "policies.json")
        self.state = read_json(STATE)
        self.round = f"{len(self.state['rounds']) + 1:04}"
        self.incumbent = self.state["incumbent"]
        self.runtime = environment()
        training = yaml.safe_load((SIM / "training_set.yaml").read_text(encoding="utf-8"))
        scenarios = sorted(f"{r['building']}/{r['weather']}" for r in training["scenarios"])
        holdout = self.protocol["holdout_building"]
        held = [case for case in scenarios if case.split("/")[0] == holdout]
        smoke = self.protocol["smoke_scenarios"]
        screen = self.protocol["screen_scenarios"]
        full_steps = self.protocol["full_steps"]
        if full_steps != BASELINE_STEPS:
            raise ValueError(f"Full episodes must use {BASELINE_STEPS} steps")
        if len(set(scenarios)) != 30 or len(scenarios) != 30 or len(held) != 5:
            raise ValueError("Expected 30 distinct training scenarios and a five-case holdout")
        if set(smoke + screen) - (set(scenarios) - set(held)):
            raise ValueError("Smoke and screen must use development scenarios")
        for cases in (smoke, screen):
            if not cases or len(cases) != len(set(cases)):
                raise ValueError("Smoke and screen must contain distinct cases")
        if not 0 < self.protocol["smoke_steps"] < self.protocol["screen_steps"] < full_steps:
            raise ValueError("Expected increasing smoke, screen and full step counts")
        self.stages = {
            "smoke": (self.protocol["smoke_steps"], smoke),
            "screen": (self.protocol["screen_steps"], screen),
            "dev": (full_steps, screen),
            "holdout": (full_steps, held),
            "full": (full_steps, scenarios),
        }
        source = [
            RESEARCH / "evaluation.py",
            SIM / "evaluate.py",
            SIM / "training_set.yaml",
            *SIM.joinpath("smart_control").rglob("*.py"),
            *SIM.joinpath("weather", "csv").glob("*.csv"),
        ]
        for case in scenarios:
            case_dir = SIM / "training_scenarios" / case
            source.extend(case_dir / name for name in (
                "config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy"
            ))
        self.benchmark = source_hash(source, self.runtime)
        expected = self.state["incumbent_source"]
        if expected and self.policy_hash(self.incumbent) != expected:
            raise ValueError("Incumbent source changed since it was recorded")

    def policy_hash(self, policy):
        if policy not in self.policies:
            raise ValueError(f"Unknown policy {policy!r}. Register it in research/policies.json.")
        entry = self.policies[policy]
        module, _ = entry["entrypoint"].split(":")
        main_file = module.replace(".", "/") + ".py"
        if main_file not in entry["files"]:
            raise ValueError(f"{policy}: manifest must include {main_file}")
        return source_hash([ROOT / file for file in entry["files"]], entry["entrypoint"])

    def result_path(self, policy, policy_hash, steps, case):
        key = f"{policy}-{policy_hash[:12]}"
        return RESULTS / "cache" / self.benchmark[:12] / str(steps) / case / key / "summary.json"

    def load_result(self, policy, policy_hash, steps, case):
        path = self.result_path(policy, policy_hash, steps, case)
        if not path.is_file():
            return None
        row = read_json(path)
        expected = (policy, policy_hash, self.benchmark, steps, case)
        actual = tuple(row[k] for k in (
            "policy", "policy_source", "benchmark", "total_steps", "scenario"
        ))
        if (
            actual != expected
            or not isfinite(row["score"])
            or row["score"] != abs(row["total_reward"]) / steps
        ):
            raise ValueError(f"Invalid cached result at {path}")
        return row

    def run(self, stage, policies, jobs):
        steps, cases = self.stages[stage]
        tasks = {}
        for policy in dict.fromkeys(policies):
            policy_hash = self.policy_hash(policy)
            for case in cases:
                row = self.load_result(policy, policy_hash, steps, case)
                if row is None:
                    tasks[policy, case] = policy_hash
                else:
                    print(f"cached {policy:12s} {case:32s} {row['score']:.8f}", flush=True)
        if not tasks:
            return

        start = perf_counter()
        failures = []
        print(f"{stage}: {len(tasks)} rollouts × {steps} steps, {jobs} worker(s)", flush=True)
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            submitted = {
                pool.submit(rollout, case, self.policies[policy]["entrypoint"], steps):
                (policy, case, policy_hash)
                for (policy, case), policy_hash in tasks.items()
            }
            for future in as_completed(submitted):
                policy, case, policy_hash = submitted[future]
                try:
                    row = future.result()
                    if self.policy_hash(policy) != policy_hash:
                        raise ValueError("Policy source changed during evaluation")
                except Exception as exc:
                    failures.append(f"{policy}/{case}: {exc}")
                    print(f"failed {failures[-1]}", file=sys.stderr, flush=True)
                    continue
                row.update(policy=policy, policy_source=policy_hash, benchmark=self.benchmark)
                write_json(self.result_path(policy, policy_hash, steps, case), row)
                print(
                    f"ran    {policy:12s} {case:32s} {row['score']:.8f} "
                    f"({row['elapsed_seconds']:.1f}s)", flush=True
                )
        print(f"{stage}: elapsed {perf_counter() - start:.1f}s", flush=True)
        if failures:
            raise ValueError(f"{len(failures)} rollout(s) failed. Re-run after fixing the cause.")

    def compare(self, stage, candidate):
        if candidate == self.incumbent:
            raise ValueError("Candidate ID must differ from the incumbent")
        steps, cases = self.stages[stage]
        incumbent_hash = self.policy_hash(self.incumbent)
        candidate_hash = self.policy_hash(candidate)
        pairs = []
        missing = []
        for case in cases:
            before = self.load_result(self.incumbent, incumbent_hash, steps, case)
            after = self.load_result(candidate, candidate_hash, steps, case)
            if before is None or after is None:
                missing.append(case)
                continue
            pairs.append({
                "scenario": case,
                "incumbent": before["score"],
                "candidate": after["score"],
                "delta": after["score"] - before["score"],
                "weighted_loss_delta": {
                    key: after["weighted_loss"][key] - before["weighted_loss"][key]
                    for key in COMPONENTS
                },
            })
        if missing:
            raise ValueError(f"{stage}: missing paired results for {', '.join(missing)}")
        by_station = defaultdict(list)
        for row in pairs:
            station = row["scenario"].split("/")[1].rsplit("_", 1)[0]
            by_station[station].append(row["delta"])
        return {
            "stage": stage,
            "steps": steps,
            "scenarios": len(pairs),
            "benchmark": self.benchmark,
            "protocol": self.protocol_hash,
            "incumbent_policy": self.incumbent,
            "incumbent_source": incumbent_hash,
            "candidate_policy": candidate,
            "candidate_source": candidate_hash,
            "incumbent_score": mean(row["incumbent"] for row in pairs),
            "candidate_score": mean(row["candidate"] for row in pairs),
            "delta": mean(row["delta"] for row in pairs),
            "wins": sum(row["delta"] < 0 for row in pairs),
            "ties": sum(row["delta"] == 0 for row in pairs),
            "losses": sum(row["delta"] > 0 for row in pairs),
            "weighted_loss_delta": {
                key: mean(row["weighted_loss_delta"][key] for row in pairs)
                for key in COMPONENTS
            },
            "station_delta": {station: mean(values) for station, values in by_station.items()},
            "pairs": sorted(pairs, key=lambda row: row["delta"], reverse=True),
        }

    def diagnose(self, stage, policy):
        steps, cases = self.stages[stage]
        policy_hash = self.policy_hash(policy)
        rows, missing = [], []
        for case in cases:
            row = self.load_result(policy, policy_hash, steps, case)
            if row is None:
                missing.append(case)
            else:
                rows.append(row)
        rows.sort(key=lambda row: row["score"], reverse=True)
        summary = {
            "stage": stage,
            "policy": policy,
            "policy_source": policy_hash,
            "benchmark": self.benchmark,
            "steps": steps,
            "completed": len(rows),
            "expected": len(cases),
            "missing": missing,
            "score": mean(row["score"] for row in rows) if rows and not missing else None,
            "cases": rows,
        }
        print(json.dumps(summary, indent=2))

    def close(self, args):
        lock = RESULTS / "closing"
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            lock.mkdir()
        except FileExistsError as exc:
            raise ValueError(f"Another close is in progress or left {lock} behind") from exc
        try:
            if args.round != self.round or read_json(STATE) != self.state:
                raise ValueError("Round or incumbent changed. Reload status before closing.")
            round_dir = RESEARCH / "rounds" / self.round
            for file in ("plan.md", "report.md"):
                if not (round_dir / file).read_text(encoding="utf-8").strip():
                    raise ValueError(f"{round_dir / file} is empty")
            candidate_hash = self.policy_hash(args.candidate)
            incumbent_hash = self.policy_hash(self.incumbent)
            if args.candidate == self.incumbent or not args.reason.strip():
                raise ValueError("Closing requires a distinct candidate and a reason")
            evidence = {}
            for stage in STAGES:
                steps, cases = self.stages[stage]
                complete = all(
                    self.load_result(policy, digest, steps, case) is not None
                    for policy, digest in (
                        (self.incumbent, incumbent_hash), (args.candidate, candidate_hash)
                    )
                    for case in cases
                )
                if complete or args.decision == "accepted":
                    result = self.compare(stage, args.candidate)
                    write_json(RESULTS / self.round / f"{stage}.json", result)
                    evidence[stage] = {
                        key: result[key] for key in (
                            "scenarios", "steps", "incumbent_score", "candidate_score", "delta"
                        )
                    }

            receipt = {
                "round": self.round,
                "date_utc": datetime.now(timezone.utc).isoformat(),
                "incumbent_before": self.incumbent,
                "incumbent_source_before": incumbent_hash,
                "candidate": args.candidate,
                "candidate_source": candidate_hash,
                "benchmark": self.benchmark,
                "protocol": self.protocol_hash,
                "decision": args.decision,
                "reason": args.reason,
                "evidence": evidence,
                "report": (round_dir / "report.md").relative_to(ROOT).as_posix(),
            }
            if args.decision == "accepted":
                self.check_promotion(evidence)
                self.state.update(
                    incumbent=args.candidate,
                    incumbent_source=candidate_hash,
                    local_full_score=evidence["full"]["candidate_score"],
                    local_full_benchmark=self.benchmark,
                )
            self.state["rounds"].append(receipt)
            write_json(STATE, self.state)
            print(json.dumps(receipt, indent=2, ensure_ascii=False))
        finally:
            lock.rmdir()

    def check_promotion(self, evidence):
        full = evidence["full"]
        held = evidence["holdout"]
        tolerance = max(
            self.protocol["holdout_absolute_tolerance"],
            self.protocol["holdout_relative_tolerance"] * held["incumbent_score"],
        )
        if -full["delta"] < self.protocol["minimum_full_improvement"]:
            raise ValueError("Full local improvement is below the promotion threshold")
        if held["delta"] > tolerance:
            raise ValueError(f"Holdout regression exceeds {tolerance:.8f}")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="Verify the environment and display research state")
    run = commands.add_parser("run", help="Run missing rollouts for an evaluation stage")
    run.add_argument("--stage", choices=STAGES, required=True)
    run.add_argument("--policies", nargs="+", required=True)
    run.add_argument("--jobs", type=int, default=2)
    compare = commands.add_parser("compare", help="Compare complete paired results")
    compare.add_argument("--stage", choices=STAGES, required=True)
    compare.add_argument("--candidate", required=True)
    diagnose = commands.add_parser("diagnose", help="Inspect scored and missing cases for a policy")
    diagnose.add_argument("--stage", choices=STAGES, required=True)
    diagnose.add_argument("--policy", help="Defaults to the current incumbent")
    trace = commands.add_parser("trace", help="Save CSV diagnostics for one rollout")
    trace.add_argument("--policy", required=True)
    trace.add_argument("--scenario", required=True)
    trace.add_argument("--steps", type=int, required=True)
    close = commands.add_parser("close", help="Record the reviewed decision and advance the round")
    close.add_argument("--round", required=True)
    close.add_argument("--candidate", required=True)
    close.add_argument("--decision", choices=("accepted", "rejected"), required=True)
    close.add_argument("--reason", required=True)
    return cli


def main():
    cli = parser()
    args = cli.parse_args()
    os.chdir(ROOT)
    os.environ.setdefault("MPLBACKEND", "Agg")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        research = Research()
        match args.command:
            case "status":
                print(json.dumps({
                    "round": research.round,
                    "incumbent_source_now": research.policy_hash(research.incumbent),
                    "benchmark": research.benchmark,
                    "protocol": research.protocol_hash,
                    "environment": research.runtime,
                    "stages": {
                        name: {"steps": steps, "scenarios": cases}
                        for name, (steps, cases) in research.stages.items()
                    },
                    "state": research.state,
                }, indent=2, ensure_ascii=False))
            case "run":
                if args.jobs < 1:
                    raise ValueError("--jobs must be at least 1")
                research.run(args.stage, args.policies, args.jobs)
            case "compare":
                result = research.compare(args.stage, args.candidate)
                write_json(RESULTS / research.round / f"{args.stage}.json", result)
                print(json.dumps(result, indent=2, ensure_ascii=False))
            case "diagnose":
                research.diagnose(args.stage, args.policy or research.incumbent)
            case "trace":
                full_steps, scenarios = research.stages["full"]
                if args.scenario not in scenarios or not 1 <= args.steps <= full_steps:
                    raise ValueError("Trace requires a standard scenario and 1 to 8640 steps")
                policy_hash = research.policy_hash(args.policy)
                dest = RESULTS / research.round / "traces" / args.scenario
                dest /= f"{args.policy}-{policy_hash[:12]}-{args.steps}"
                result = rollout(
                    args.scenario, research.policies[args.policy]["entrypoint"], args.steps, dest
                )
                result.update(
                    policy=args.policy, policy_source=policy_hash, benchmark=research.benchmark
                )
                write_json(dest / "trace.json", result)
                print(f"{dest / 'trace.json'}\n{json.dumps(result, indent=2)}")
            case "close":
                research.close(args)
    except (KeyError, OSError, ValueError) as exc:
        cli.exit(1, f"error: {exc}\n")


if __name__ == "__main__":
    main()
