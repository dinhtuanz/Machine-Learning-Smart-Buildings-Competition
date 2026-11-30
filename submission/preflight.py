#!/usr/bin/env python3
"""Offline preflight verification for a Kaggle release directory."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pickle
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import zipfile

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from smart_buildings.baselines.transfer_policy import TransferPolicy  # noqa: E402
from smart_buildings.evaluate import (  # noqa: E402
    create_building_meta_data,
    load_hybrid_environment,
)
from smart_buildings.smart_control.utils.scenario_generator import (  # noqa: E402
    SimulationTracker,
)

SCENARIOS_MANIFEST_PATH = PROJECT_ROOT / "docs" / "trien-khai" / "scenarios-v1.json"

HARNESS_FIXTURE_SOURCE = '''"""Local Kaggle inference server fixture for offline preflight."""

from __future__ import annotations

import os
from pathlib import Path
import pickle
import numpy as np


class Policy:
    """Base interface matching kaggle_evaluation.smart_buildings_inference_server.Policy."""

    def __init__(self, building_meta_data, action_spec):
        pass

    def get_action(self, obs):
        raise NotImplementedError


class SmartBuildingsInferenceServer:
    """Replays pre-recorded smoke scenarios from SB_FIXTURE_PATH and writes Parquet."""

    def __init__(self, policy_cls):
        self.policy_cls = policy_cls

    def run(self, competition_data_folder: str) -> None:
        from smart_buildings import evaluate

        simulator_path = Path(competition_data_folder) / "smart_buildings" / "evaluate.py"
        if Path(evaluate.__file__).resolve() != simulator_path.resolve():
            raise RuntimeError(f"Expected the competition simulator from {simulator_path}")

        fixture_path = Path(os.environ["SB_FIXTURE_PATH"])
        actions_out_path = Path(os.environ["SB_ACTIONS_OUT_PATH"])
        submission_path = Path(os.environ["SB_SUBMISSION_OUTPUT_PATH"])

        with fixture_path.open("rb") as f:
            scenarios = pickle.load(f)

        recorded = {}
        rows = []
        for item in scenarios:
            case_name = item["case"]
            policy = self.policy_cls(item["metadata"], item["action_spec"])
            case_actions = []
            for obs in item["observations"]:
                action = policy.get_action(obs)
                case_actions.append(
                    {
                        "continuous_action": np.asarray(
                            action["continuous_action"], dtype=np.float32
                        ),
                        "discrete_action": np.asarray(
                            action["discrete_action"], dtype=np.int32
                        ),
                    }
                )
            recorded[case_name] = case_actions
            rows.append((case_name, float(item["mean_reward"])))

        with actions_out_path.open("wb") as f:
            pickle.dump(recorded, f)

        submission_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq

            table = pa.table(
                {
                    "row_id": pa.array([r[0] for r in rows], type=pa.large_string()),
                    "reward": pa.array([r[1] for r in rows], type=pa.float32()),
                }
            )
            pq.write_table(table, submission_path)
        except ImportError:
            import pandas as pd

            df = pd.DataFrame(
                {
                    "row_id": [r[0] for r in rows],
                    "reward": np.array([r[1] for r in rows], dtype=np.float32),
                }
            )
            df.to_parquet(submission_path, index=False)
'''


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_manifest_and_bundle(release_dir: Path) -> dict[str, Any]:
    manifest_path = release_dir / "release_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing release manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    bundle_info = manifest["artifacts"]["code_bundle"]
    zip_path = release_dir / bundle_info["filename"]
    sha_path = release_dir / manifest["artifacts"]["code_bundle_sha256_file"]
    nb_info = manifest["artifacts"]["notebook"]
    nb_path = release_dir / nb_info["filename"]

    actual_zip_sha = sha256_bytes(zip_path.read_bytes())
    if actual_zip_sha != bundle_info["sha256"]:
        raise ValueError(
            f"Bundle SHA-256 mismatch: {actual_zip_sha} != {bundle_info['sha256']}"
        )

    sha_line = sha_path.read_text(encoding="utf-8").strip()
    expected_sha_line = f"{bundle_info['sha256']}  {bundle_info['filename']}"
    if sha_line != expected_sha_line:
        raise ValueError(
            f"SHA sidecar mismatch: {sha_line!r} != {expected_sha_line!r}"
        )

    actual_nb_sha = sha256_bytes(nb_path.read_bytes())
    if actual_nb_sha != nb_info["sha256"]:
        raise ValueError(
            f"Notebook SHA-256 mismatch: {actual_nb_sha} != {nb_info['sha256']}"
        )

    expected_files = manifest["files"]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        if names != sorted(expected_files):
            raise ValueError(
                f"Zip entries {names} do not match manifest {sorted(expected_files)}"
            )
        for name in names:
            entry_bytes = zf.read(name)
            actual_entry_sha = sha256_bytes(entry_bytes)
            expected_entry_sha = expected_files[name]["sha256"]
            if actual_entry_sha != expected_entry_sha:
                raise ValueError(
                    f"Zip entry {name!r} SHA mismatch: {actual_entry_sha} != {expected_entry_sha}"
                )

    return manifest


def verify_clean_import_and_callable(
    zip_path: Path, expected_preset: str
) -> dict[str, Any]:
    with TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        unpacked_dir = tmp_path / "unpacked"
        work_dir = tmp_path / "clean_cwd"
        work_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(unpacked_dir)

        probe_script = f"""
import json
import sys
from pathlib import Path

repo_root = Path({str(PROJECT_ROOT)!r}).resolve()
unpacked_dir = Path({str(unpacked_dir)!r}).resolve()
sys.path = [p for p in sys.path if p and Path(p).resolve() != repo_root]
sys.path.insert(0, str(unpacked_dir))

from smart_buildings.baselines.transfer_policy import TransferPolicy

loaded_from = Path(sys.modules[TransferPolicy.__module__].__file__).resolve()
assert loaded_from.is_relative_to(unpacked_dir), f"Loaded from {{loaded_from}}"
assert {expected_preset!r} in TransferPolicy.PRESETS
assert callable(getattr(TransferPolicy, "get_action", None))
try:
    TransferPolicy({{}}, {{}}, preset="invalid_preset_for_check")
except ValueError:
    pass
else:
    raise AssertionError("Expected ValueError for invalid preset")

print(json.dumps({{
    "loaded_from": str(loaded_from),
    "presets": list(TransferPolicy.PRESETS),
    "default_preset": TransferPolicy.DEFAULT_PRESET,
}}))
"""
        proc = subprocess.run(
            [sys.executable, "-c", probe_script],
            cwd=work_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Clean import probe failed (exit {proc.returncode}):\n{proc.stderr}\n{proc.stdout}"
            )
        return json.loads(proc.stdout.strip().splitlines()[-1])


def collect_smoke_fixtures(
    preset: str, steps: int = 2
) -> list[dict[str, Any]]:
    manifest = json.loads(SCENARIOS_MANIFEST_PATH.read_text(encoding="utf-8"))
    scenarios_dir = PROJECT_ROOT / manifest["scenarios_dir"]
    fixtures: list[dict[str, Any]] = []
    for case in manifest["smoke"]:
        case_dir = scenarios_dir / case
        env = load_hybrid_environment(case_dir / "config.gin")
        try:
            env.metrics_path = None
            env._occupancy_normalization_constant = 125.0
            tracker = SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
            metadata = create_building_meta_data(env, case_dir)
            action_spec = env.action_spec()
            policy = TransferPolicy(metadata, action_spec, preset=preset)

            tracker.reset()
            observations = []
            expected_actions = []
            for _ in range(steps):
                obs = tracker.last_obs.copy()
                action = policy.get_action(obs)
                observations.append(obs)
                expected_actions.append(
                    {
                        "continuous_action": np.asarray(
                            action["continuous_action"], dtype=np.float32
                        ).copy(),
                        "discrete_action": np.asarray(
                            action["discrete_action"], dtype=np.int32
                        ).copy(),
                    }
                )
                _, _, terminated, truncated, _ = tracker.step(action)
                if terminated or truncated:
                    break
            if len(tracker.rewards) != steps:
                raise RuntimeError(
                    f"Scenario {case} terminated after {len(tracker.rewards)} < {steps} steps"
                )
            fixtures.append(
                {
                    "case": case,
                    "metadata": metadata,
                    "action_spec": action_spec,
                    "observations": observations,
                    "expected_actions": expected_actions,
                    "mean_reward": float(np.mean(tracker.rewards)),
                }
            )
        finally:
            env.close()
    return fixtures


def execute_notebook_preflight(
    release_dir: Path,
    manifest: dict[str, Any],
    *,
    steps: int = 2,
    extra_python_path: Path | None = None,
    require_pyarrow: bool = False,
) -> dict[str, Any]:
    preset = manifest["preset"]["name"]
    zip_path = release_dir / manifest["artifacts"]["code_bundle"]["filename"]
    nb_path = release_dir / manifest["artifacts"]["notebook"]["filename"]
    fixtures = collect_smoke_fixtures(preset=preset, steps=steps)

    with TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        kaggle_input = tmp_root / "kaggle" / "input"
        comp_dir = kaggle_input / "competitions" / manifest["contract"]["competition_slug"]
        harness_pkg = comp_dir / "kaggle_evaluation"
        harness_pkg.mkdir(parents=True, exist_ok=True)
        (harness_pkg / "__init__.py").write_text("", encoding="utf-8")
        (harness_pkg / "smart_buildings_inference_server.py").write_text(
            HARNESS_FIXTURE_SOURCE, encoding="utf-8"
        )
        simulator_pkg = comp_dir / "smart_buildings"
        simulator_pkg.mkdir()
        (simulator_pkg / "evaluate.py").write_text(
            '"""Stand-in for the competition simulator imported by the gateway."""\n',
            encoding="utf-8",
        )

        team_bundle_dir = kaggle_input / "team-code"
        team_bundle_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(zip_path, team_bundle_dir / zip_path.name)

        working_dir = tmp_root / "kaggle" / "working"
        working_dir.mkdir(parents=True, exist_ok=True)
        extract_dir = working_dir / "_sb_bundle"
        submission_path = working_dir / "submission.parquet"
        fixture_path = tmp_root / "smoke_fixture.pkl"
        actions_out_path = tmp_root / "recorded_actions.pkl"

        with fixture_path.open("wb") as f:
            pickle.dump(
                [
                    {
                        "case": item["case"],
                        "metadata": item["metadata"],
                        "action_spec": item["action_spec"],
                        "observations": item["observations"],
                        "mean_reward": item["mean_reward"],
                    }
                    for item in fixtures
                ],
                f,
            )

        notebook_json = json.loads(nb_path.read_text(encoding="utf-8"))
        code_cells = [
            "".join(cell.get("source", []))
            for cell in notebook_json["cells"]
            if cell.get("cell_type") == "code"
        ]
        combined_code = "\n\n".join(code_cells)
        runner_path = tmp_root / "run_notebook.py"
        extra_path_str = str(extra_python_path.resolve()) if extra_python_path else ""
        runner_path.write_text(
            f"""import sys
from pathlib import Path

repo_root = Path({str(PROJECT_ROOT)!r}).resolve()
sys.path = [p for p in sys.path if p and Path(p).resolve() != repo_root]
extra = {extra_path_str!r}
if extra:
    sys.path.insert(0, extra)

namespace = {{"__name__": "__main__"}}
exec(compile({combined_code!r}, {str(nb_path)!r}, "exec"), namespace)
""",
            encoding="utf-8",
        )

        env = os.environ.copy()
        env["SB_CODE_BUNDLE_DIR"] = str(team_bundle_dir)
        env["SB_COMPETITION_DATA_DIR"] = str(comp_dir)
        env["SB_BUNDLE_EXTRACT_DIR"] = str(extract_dir)
        env["SB_SUBMISSION_OUTPUT_PATH"] = str(submission_path)
        env["SB_FIXTURE_PATH"] = str(fixture_path)
        env["SB_ACTIONS_OUT_PATH"] = str(actions_out_path)
        env["MPLBACKEND"] = "Agg"

        proc = subprocess.run(
            [sys.executable, str(runner_path)],
            cwd=working_dir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Notebook preflight execution failed (exit {proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )

        with actions_out_path.open("rb") as f:
            recorded = pickle.load(f)

        layout_results = []
        for item in fixtures:
            case = item["case"]
            actual_list = recorded[case]
            expected_list = item["expected_actions"]
            if len(actual_list) != len(expected_list):
                raise AssertionError(
                    f"Action count mismatch for {case}: {len(actual_list)} != {len(expected_list)}"
                )
            for step_idx, (actual, expected) in enumerate(
                zip(actual_list, expected_list, strict=True)
            ):
                np.testing.assert_array_equal(
                    actual["continuous_action"],
                    expected["continuous_action"],
                    err_msg=f"{case} step {step_idx} continuous_action",
                )
                np.testing.assert_array_equal(
                    actual["discrete_action"],
                    expected["discrete_action"],
                    err_msg=f"{case} step {step_idx} discrete_action",
                )
            layout_results.append(
                {
                    "case": case,
                    "steps": len(actual_list),
                    "continuous_shape": list(expected_list[0]["continuous_action"].shape),
                    "discrete_shape": list(expected_list[0]["discrete_action"].shape),
                    "action_parity": "exact",
                }
            )

        matches = list(re.finditer(r"(?m)^\{", proc.stdout))
        if not matches:
            raise ValueError(
                f"No JSON validation summary found in notebook stdout:\n{proc.stdout}"
            )
        validation_summary, _ = json.JSONDecoder().raw_decode(
            proc.stdout[matches[-1].start() :]
        )
        if require_pyarrow and validation_summary.get("schema_backend") != "pyarrow":
            raise RuntimeError(
                f"Expected pyarrow backend for Parquet validation, got {validation_summary.get('schema_backend')!r}"
            )

        return {
            "notebook_stdout": proc.stdout,
            "layouts": layout_results,
            "parquet_validation": validation_summary,
        }


def run_preflight(
    release_dir: Path,
    *,
    steps: int = 2,
    extra_python_path: Path | None = None,
    require_pyarrow: bool = False,
) -> dict[str, Any]:
    if extra_python_path is None and importlib.util.find_spec("pyarrow") is None:
        default_pyarrow = PROJECT_ROOT / "artifacts" / "setup" / "pyarrow"
        if (default_pyarrow / "pyarrow").is_dir():
            extra_python_path = default_pyarrow
    manifest = verify_manifest_and_bundle(release_dir)
    zip_path = release_dir / manifest["artifacts"]["code_bundle"]["filename"]
    import_info = verify_clean_import_and_callable(
        zip_path, expected_preset=manifest["preset"]["name"]
    )
    notebook_info = execute_notebook_preflight(
        release_dir,
        manifest,
        steps=steps,
        extra_python_path=extra_python_path,
        require_pyarrow=require_pyarrow,
    )
    report = {
        "schema_version": 1,
        "checked_at_utc": datetime.now(UTC).isoformat(),
        "release_dir": str(release_dir),
        "preset": manifest["preset"]["name"],
        "code_bundle_sha256": manifest["artifacts"]["code_bundle"]["sha256"],
        "notebook_sha256": manifest["artifacts"]["notebook"]["sha256"],
        "clean_import": import_info,
        "layouts": notebook_info["layouts"],
        "parquet_validation": notebook_info["parquet_validation"],
        "status": "ok",
    }
    report_path = release_dir / "preflight_report.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return report


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run clean-environment offline preflight checks on a release bundle."
    )
    parser.add_argument(
        "--release-dir",
        required=True,
        type=Path,
        help="Directory produced by submission/build_release.py",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=2,
        help="Smoke rollout steps per layout (default: 2)",
    )
    parser.add_argument(
        "--extra-python-path",
        type=Path,
        default=None,
        help="Optional directory containing extra preflight wheels (e.g. pyarrow)",
    )
    parser.add_argument(
        "--require-pyarrow",
        action="store_true",
        help="Fail unless Parquet schema validation runs with pyarrow",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    report = run_preflight(
        args.release_dir,
        steps=args.steps,
        extra_python_path=args.extra_python_path,
        require_pyarrow=args.require_pyarrow,
    )
    print(
        f"Preflight OK preset={report['preset']} "
        f"layouts={len(report['layouts'])} "
        f"parquet_backend={report['parquet_validation']['schema_backend']} "
        f"rows={report['parquet_validation']['rows']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
