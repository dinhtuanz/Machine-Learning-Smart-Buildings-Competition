"""Tests for reproducible release packaging, preflight, and schema checks."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
import pandas as pd

from submission import build_release, preflight


REPO_DIR = Path(__file__).resolve().parents[1]
DEFAULT_EXTRA_PYARROW = REPO_DIR / "artifacts" / "setup" / "pyarrow"


def _load_notebook_namespace(notebook_path: Path) -> dict:
    """Compile and execute only the helper definitions from the validation cell."""
    nb = json.loads(notebook_path.read_text(encoding="utf-8"))
    cell_source = "".join(nb["cells"][3]["source"])
    # Execute up to the server invocation so validate_submission_parquet is bound.
    prefix = cell_source.split("started = time.perf_counter()", 1)[0]
    namespace = {"np": np, "pd": pd, "Path": Path, "re": __import__("re")}
    exec(compile(prefix, str(notebook_path), "exec"), namespace)
    return namespace


class BuildReleaseTest(unittest.TestCase):
    def test_reproducible_build_identical_hash_and_manifest(self):
        with TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "build_a"
            out_b = Path(tmp) / "build_b"
            manifest_a = build_release.build_release(
                preset="baseline", output_dir=out_a
            )
            manifest_b = build_release.build_release(
                preset="baseline", output_dir=out_b
            )

            zip_a = out_a / build_release.CODE_BUNDLE_FILENAME
            zip_b = out_b / build_release.CODE_BUNDLE_FILENAME
            nb_a = out_a / build_release.NOTEBOOK_FILENAME
            nb_b = out_b / build_release.NOTEBOOK_FILENAME
            sha_a = (out_a / f"{build_release.CODE_BUNDLE_FILENAME}.sha256").read_text(
                encoding="utf-8"
            )
            sha_b = (out_b / f"{build_release.CODE_BUNDLE_FILENAME}.sha256").read_text(
                encoding="utf-8"
            )

            self.assertEqual(zip_a.read_bytes(), zip_b.read_bytes())
            self.assertEqual(nb_a.read_bytes(), nb_b.read_bytes())
            self.assertEqual(sha_a, sha_b)
            self.assertEqual(
                manifest_a["artifacts"]["code_bundle"]["sha256"],
                manifest_b["artifacts"]["code_bundle"]["sha256"],
            )
            self.assertEqual(
                manifest_a["artifacts"]["notebook"]["sha256"],
                manifest_b["artifacts"]["notebook"]["sha256"],
            )
            self.assertEqual(manifest_a["preset"]["name"], "baseline")
            self.assertEqual(manifest_a["kaggle_runtime"]["status"], "pending_sb_k03")
            self.assertIsNone(manifest_a["kaggle_runtime"]["measured_wall_seconds"])

            with zipfile.ZipFile(zip_a, "r") as zf:
                names = zf.namelist()
                self.assertEqual(names, sorted(names))
                for required in (
                    "LICENSE",
                    "NOTICE",
                    "kaggle_contract.json",
                    "pyproject.toml",
                    "release_config.json",
                    "smart-buildings.ipynb",
                    "smart_buildings/__init__.py",
                    "smart_buildings/baselines/pid.py",
                    "smart_buildings/baselines/pid_plus.py",
                    "smart_buildings/baselines/transfer_policy.py",
                ):
                    self.assertIn(required, names)
                for info in zf.infolist():
                    self.assertEqual(info.date_time, build_release.FIXED_ZIP_DATE_TIME)

    def test_explicit_preset_injection_and_unknown_preset(self):
        with TemporaryDirectory() as tmp:
            out_base = Path(tmp) / "baseline"
            out_pre = Path(tmp) / "precondition"
            m_base = build_release.build_release(preset="baseline", output_dir=out_base)
            m_pre = build_release.build_release(
                preset="precondition", output_dir=out_pre
            )

            self.assertNotEqual(
                m_base["artifacts"]["code_bundle"]["sha256"],
                m_pre["artifacts"]["code_bundle"]["sha256"],
            )
            with zipfile.ZipFile(
                out_pre / build_release.CODE_BUNDLE_FILENAME, "r"
            ) as zf:
                cfg = json.loads(zf.read("release_config.json").decode("utf-8"))
                self.assertEqual(cfg["preset"], "precondition")
                self.assertEqual(cfg["policy_kwargs"], {"preset": "precondition"})
                nb = json.loads(zf.read("smart-buildings.ipynb").decode("utf-8"))
                nb_src = "".join(nb["cells"][1]["source"])
                self.assertIn('TARGET_PRESET = "precondition"', nb_src)

            with self.assertRaisesRegex(ValueError, "Unknown preset"):
                build_release.build_release(preset="nonexistent", output_dir=Path(tmp))

    def test_submission_parquet_schema_validation_and_errors(self):
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "release"
            build_release.build_release(preset="baseline", output_dir=out_dir)
            ns = _load_notebook_namespace(out_dir / build_release.NOTEBOOK_FILENAME)
            validate_fn = ns["validate_submission_parquet"]
            contract = json.loads(
                (REPO_DIR / "submission" / "kaggle_contract.json").read_text(
                    encoding="utf-8"
                )
            )

            missing = Path(tmp) / "missing.parquet"
            with self.assertRaises(FileNotFoundError):
                validate_fn(missing, contract)

            empty_file = Path(tmp) / "empty.parquet"
            empty_file.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "empty"):
                validate_fn(empty_file, contract)

            fake_parquet = Path(tmp) / "test.parquet"
            fake_parquet.write_bytes(b"PAR1")

            def check_df(df: pd.DataFrame, expected_error: str | None):
                with (
                    patch.dict(sys.modules, {"pyarrow": None, "pyarrow.parquet": None}),
                    patch.object(pd, "read_parquet", return_value=df),
                ):
                    if expected_error is None:
                        return validate_fn(fake_parquet, contract)
                    with self.assertRaisesRegex(ValueError, expected_error):
                        validate_fn(fake_parquet, contract)
                return None

            valid_df = pd.DataFrame(
                {
                    "row_id": ["building_train_1/atlanta_2"],
                    "reward": np.array([-0.05414], dtype=np.float32),
                }
            )
            summary = check_df(valid_df, None)
            self.assertEqual(summary["rows"], 1)
            self.assertEqual(summary["columns"], ["row_id", "reward"])

            check_df(
                pd.DataFrame(
                    {
                        "reward": np.array([-0.05], dtype=np.float32),
                        "row_id": ["building_train_1/atlanta_2"],
                    }
                ),
                "columns",
            )
            check_df(
                pd.DataFrame(
                    {
                        "row_id": ["building_train_1/atlanta_2"],
                        "reward": np.array([-0.05], dtype=np.float64),
                    }
                ),
                "dtype",
            )
            check_df(
                pd.DataFrame(
                    {
                        "row_id": ["bad_row_id"],
                        "reward": np.array([-0.05], dtype=np.float32),
                    }
                ),
                "row_id format",
            )
            check_df(
                pd.DataFrame(
                    {
                        "row_id": ["a/b", "a/b"],
                        "reward": np.array([-0.05, -0.06], dtype=np.float32),
                    }
                ),
                "duplicate",
            )
            check_df(
                pd.DataFrame(
                    {
                        "row_id": ["a/b"],
                        "reward": np.array([np.nan], dtype=np.float32),
                    }
                ),
                "null|non-finite",
            )
            check_df(
                pd.DataFrame(
                    {
                        "row_id": ["a/b"],
                        "reward": np.array([0.01], dtype=np.float32),
                    }
                ),
                "positive rewards",
            )

    def test_preflight_clean_unpack_and_two_layout_parity(self):
        extra_path = None
        if importlib.util.find_spec("pyarrow") is None:
            if (DEFAULT_EXTRA_PYARROW / "pyarrow").is_dir():
                extra_path = DEFAULT_EXTRA_PYARROW
            else:
                self.skipTest(
                    "pyarrow is not available in bare venv or artifacts/setup/pyarrow"
                )

        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "pilot"
            build_release.build_release(preset="baseline", output_dir=out_dir)
            report = preflight.run_preflight(
                out_dir,
                steps=2,
                extra_python_path=extra_path,
                require_pyarrow=True,
            )
            self.assertEqual(report["status"], "ok")
            self.assertEqual(len(report["layouts"]), 2)
            shapes = {
                item["case"]: (
                    tuple(item["continuous_shape"]),
                    tuple(item["discrete_shape"]),
                )
                for item in report["layouts"]
            }
            self.assertEqual(
                shapes,
                {
                    "building_train_1/fairbanks_1": ((92,), (5,)),
                    "building_train_8/phoenix_4": ((71,), (4,)),
                },
            )
            self.assertEqual(report["parquet_validation"]["schema_backend"], "pyarrow")
            self.assertEqual(
                report["parquet_validation"]["columns"], ["row_id", "reward"]
            )
            self.assertEqual(
                report["parquet_validation"]["dtypes"],
                {"row_id": "large_string", "reward": "float"},
            )


if __name__ == "__main__":
    unittest.main()
