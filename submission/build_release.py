#!/usr/bin/env python3
"""Build a deterministic offline release bundle and notebook for Kaggle."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import UTC, datetime
import hashlib
from importlib.metadata import PackageNotFoundError, version
import inspect
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tomllib
from typing import Any
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from smart_buildings.baselines.pid import PIDPolicy  # noqa: E402
from smart_buildings.baselines.transfer_policy import TransferPolicy  # noqa: E402

SCHEMA_VERSION = 1
FIXED_ZIP_DATE_TIME = (2026, 1, 1, 0, 0, 0)
CODE_BUNDLE_FILENAME = "smart-buildings-code.zip"
NOTEBOOK_FILENAME = "smart-buildings.ipynb"
RELEASE_CONFIG_FILENAME = "release_config.json"
MANIFEST_FILENAME = "release_manifest.json"
DEFAULT_CONTRACT_PATH = PROJECT_ROOT / "submission" / "kaggle_contract.json"
DEFAULT_NOTEBOOK_PATH = PROJECT_ROOT / "submission" / NOTEBOOK_FILENAME

TEXT_SUFFIXES = {".py", ".json", ".toml", ".ipynb", ".md", ".txt", ".yaml", ".yml"}
TEXT_NAMES = {"LICENSE", "NOTICE"}

BUNDLE_SOURCE_FILES: tuple[tuple[str, Path], ...] = (
    ("LICENSE", PROJECT_ROOT / "LICENSE"),
    ("NOTICE", PROJECT_ROOT / "NOTICE"),
    ("pyproject.toml", PROJECT_ROOT / "pyproject.toml"),
    ("smart_buildings/__init__.py", PROJECT_ROOT / "smart_buildings" / "__init__.py"),
    (
        "smart_buildings/baselines/pid.py",
        PROJECT_ROOT / "smart_buildings" / "baselines" / "pid.py",
    ),
    (
        "smart_buildings/baselines/pid_plus.py",
        PROJECT_ROOT / "smart_buildings" / "baselines" / "pid_plus.py",
    ),
    (
        "smart_buildings/baselines/transfer_policy.py",
        PROJECT_ROOT / "smart_buildings" / "baselines" / "transfer_policy.py",
    ),
)

CONFIG_BEGIN_MARKER = "# BEGIN SB_RELEASE_CONFIG"
CONFIG_END_MARKER = "# END SB_RELEASE_CONFIG"


def normalize_lf(data: bytes) -> bytes:
    """Normalize CRLF line endings to LF for cross-OS reproducibility."""
    return data.replace(b"\r\n", b"\n")


def read_normalized_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix in TEXT_SUFFIXES or path.name in TEXT_NAMES:
        return normalize_lf(data)
    return data


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode(
        "utf-8"
    )


def display_path(path: Path) -> str:
    resolved = path.resolve()
    if resolved.is_relative_to(PROJECT_ROOT):
        return resolved.relative_to(PROJECT_ROOT).as_posix()
    return resolved.as_posix()


def load_contract(contract_path: Path) -> tuple[dict[str, Any], bytes, str]:
    raw = read_normalized_bytes(contract_path)
    contract = json.loads(raw.decode("utf-8"))
    required = (
        "schema_version",
        "competition_slug",
        "verified_at_utc",
        "runtime",
        "assets",
        "policy_interface",
        "submission_output",
    )
    missing = [key for key in required if key not in contract]
    if missing:
        raise ValueError(f"Contract {contract_path} is missing required keys: {missing}")
    if not contract.get("assets"):
        raise ValueError(f"Contract {contract_path} must declare at least one asset")
    return contract, raw, sha256_bytes(raw)


def git_source_info() -> dict[str, Any]:
    def run_git(*args: str) -> str:
        return subprocess.check_output(
            ("git", *args), cwd=PROJECT_ROOT, text=True, encoding="utf-8"
        ).strip()

    revision = run_git("rev-parse", "HEAD")
    status = run_git("status", "--porcelain")
    return {
        "revision": revision,
        "dirty": bool(status),
        "status": status.splitlines(),
    }


def parse_dependencies() -> dict[str, Any]:
    project = tomllib.loads(
        read_normalized_bytes(PROJECT_ROOT / "pyproject.toml").decode("utf-8")
    )
    raw_pins = project["project"]["dependencies"]
    pins: dict[str, str] = {}
    installed: dict[str, str | None] = {}
    for spec in raw_pins:
        match = re.match(r"^([A-Za-z0-9_.-]+)\s*(.*)$", spec.strip())
        if not match:
            raise ValueError(f"Unable to parse dependency pin: {spec!r}")
        name, constraint = match.group(1), match.group(2).strip()
        pins[name] = constraint
        try:
            installed[name] = version(name)
        except PackageNotFoundError:
            installed[name] = None
    return {
        "python": platform.python_version(),
        "requires_python": project["project"].get("requires-python"),
        "platform": platform.platform(),
        "pins": pins,
        "installed_versions": installed,
    }


def resolve_policy_metadata(preset: str) -> dict[str, Any]:
    if preset not in TransferPolicy.PRESETS:
        raise ValueError(
            f"Unknown preset {preset!r}. Expected one of: {', '.join(TransferPolicy.PRESETS)}"
        )
    pid_defaults = {
        name: param.default
        for name, param in inspect.signature(PIDPolicy).parameters.items()
        if param.default is not inspect.Parameter.empty
    }
    class_parameters = {
        name: getattr(TransferPolicy, name)
        for name in sorted(dir(TransferPolicy))
        if name.isupper()
        and isinstance(getattr(TransferPolicy, name), (int, float, bool, str))
    }
    policy_files = {
        arcname: sha256_bytes(read_normalized_bytes(path))
        for arcname, path in BUNDLE_SOURCE_FILES
        if arcname.startswith("smart_buildings/baselines/")
    }
    policy_config = {
        "class": f"{TransferPolicy.__module__}.{TransferPolicy.__qualname__}",
        "kwargs": {"preset": preset},
        "pid_defaults": pid_defaults,
        "class_parameters": class_parameters,
    }
    policy_sha256 = sha256_bytes(
        canonical_json_bytes({"config": policy_config, "files": policy_files})
    )
    return {
        "name": preset,
        "default_preset": TransferPolicy.DEFAULT_PRESET,
        "available_presets": list(TransferPolicy.PRESETS),
        "policy_module": TransferPolicy.__module__,
        "policy_class": TransferPolicy.__qualname__,
        "policy_kwargs": {"preset": preset},
        "pid_defaults": pid_defaults,
        "class_parameters": class_parameters,
        "policy_sha256": policy_sha256,
    }


def render_notebook_bytes(
    template_path: Path,
    *,
    preset: str,
    competition_slug: str,
    source_revision: str,
    contract_sha256: str,
) -> bytes:
    nb = json.loads(read_normalized_bytes(template_path).decode("utf-8"))
    config_block = "\n".join(
        [
            CONFIG_BEGIN_MARKER,
            f'TARGET_PRESET = "{preset}"',
            f'COMPETITION_SLUG = "{competition_slug}"',
            f'EXPECTED_SOURCE_REVISION = "{source_revision}"',
            f'EXPECTED_CONTRACT_SHA256 = "{contract_sha256}"',
            f"RELEASE_SCHEMA_VERSION = {SCHEMA_VERSION}",
            CONFIG_END_MARKER,
        ]
    )
    replaced = False
    pattern = re.compile(
        rf"{re.escape(CONFIG_BEGIN_MARKER)}.*?{re.escape(CONFIG_END_MARKER)}",
        flags=re.DOTALL,
    )
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", [])
        text = "".join(source) if isinstance(source, list) else str(source)
        if CONFIG_BEGIN_MARKER in text and CONFIG_END_MARKER in text:
            updated = pattern.sub(config_block, text, count=1)
            cell["source"] = updated.splitlines(keepends=True)
            replaced = True
            break
    if not replaced:
        raise ValueError(
            f"Notebook template {template_path} is missing {CONFIG_BEGIN_MARKER!r} block"
        )
    rendered = json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
    return normalize_lf(rendered.encode("utf-8"))


def write_deterministic_zip(
    zip_path: Path, entries: dict[str, bytes]
) -> tuple[str, int]:
    """Write a reproducible zip archive with sorted paths and fixed metadata."""
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname in sorted(entries):
            info = zipfile.ZipInfo(filename=arcname, date_time=FIXED_ZIP_DATE_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            zf.writestr(info, entries[arcname])
    zip_bytes = zip_path.read_bytes()
    return sha256_bytes(zip_bytes), len(zip_bytes)


def build_release(
    *,
    preset: str,
    output_dir: Path,
    contract_path: Path = DEFAULT_CONTRACT_PATH,
    notebook_path: Path = DEFAULT_NOTEBOOK_PATH,
) -> dict[str, Any]:
    contract, contract_bytes, contract_sha256 = load_contract(contract_path)
    source_info = git_source_info()
    deps_info = parse_dependencies()
    policy_meta = resolve_policy_metadata(preset)

    release_config = {
        "schema_version": SCHEMA_VERSION,
        "competition_slug": contract["competition_slug"],
        "competition_id": contract.get("competition_id"),
        "preset": policy_meta["name"],
        "default_preset": policy_meta["default_preset"],
        "available_presets": policy_meta["available_presets"],
        "policy_module": policy_meta["policy_module"],
        "policy_class": policy_meta["policy_class"],
        "policy_kwargs": policy_meta["policy_kwargs"],
        "pid_defaults": policy_meta["pid_defaults"],
        "class_parameters": policy_meta["class_parameters"],
        "policy_sha256": policy_meta["policy_sha256"],
        "contract_sha256": contract_sha256,
        "source_revision": source_info["revision"],
        "source_dirty": source_info["dirty"],
    }
    release_config_bytes = canonical_json_bytes(release_config)

    notebook_bytes = render_notebook_bytes(
        notebook_path,
        preset=preset,
        competition_slug=contract["competition_slug"],
        source_revision=source_info["revision"],
        contract_sha256=contract_sha256,
    )

    bundle_entries: dict[str, bytes] = {}
    file_sources: dict[str, str] = {}
    for arcname, src_path in BUNDLE_SOURCE_FILES:
        if not src_path.exists():
            raise FileNotFoundError(f"Required source file missing: {src_path}")
        bundle_entries[arcname] = read_normalized_bytes(src_path)
        file_sources[arcname] = display_path(src_path)

    bundle_entries["kaggle_contract.json"] = contract_bytes
    file_sources["kaggle_contract.json"] = display_path(contract_path)
    bundle_entries[RELEASE_CONFIG_FILENAME] = release_config_bytes
    file_sources[RELEASE_CONFIG_FILENAME] = f"generated:{RELEASE_CONFIG_FILENAME}"
    bundle_entries[NOTEBOOK_FILENAME] = notebook_bytes
    file_sources[NOTEBOOK_FILENAME] = f"rendered:{display_path(notebook_path)}"

    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / CODE_BUNDLE_FILENAME
    zip_sha256, zip_size = write_deterministic_zip(zip_path, bundle_entries)

    sha_file_path = output_dir / f"{CODE_BUNDLE_FILENAME}.sha256"
    sha_file_path.write_text(
        f"{zip_sha256}  {CODE_BUNDLE_FILENAME}\n", encoding="utf-8", newline="\n"
    )

    out_notebook_path = output_dir / NOTEBOOK_FILENAME
    out_notebook_path.write_bytes(notebook_bytes)
    notebook_sha256 = sha256_bytes(notebook_bytes)

    files_manifest = {
        arcname: {
            "sha256": sha256_bytes(bundle_entries[arcname]),
            "size_bytes": len(bundle_entries[arcname]),
            "source": file_sources[arcname],
        }
        for arcname in sorted(bundle_entries)
    }

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "source": source_info,
        "preset": policy_meta,
        "artifacts": {
            "code_bundle": {
                "filename": CODE_BUNDLE_FILENAME,
                "sha256": zip_sha256,
                "size_bytes": zip_size,
            },
            "code_bundle_sha256_file": sha_file_path.name,
            "notebook": {
                "filename": NOTEBOOK_FILENAME,
                "sha256": notebook_sha256,
                "size_bytes": len(notebook_bytes),
            },
            "release_config": {
                "filename": RELEASE_CONFIG_FILENAME,
                "sha256": sha256_bytes(release_config_bytes),
            },
        },
        "files": files_manifest,
        "contract": {
            "path": display_path(contract_path),
            "sha256": contract_sha256,
            "competition_slug": contract["competition_slug"],
            "competition_id": contract.get("competition_id"),
            "verified_at_utc": contract["verified_at_utc"],
            "runtime": contract["runtime"],
            "assets": contract["assets"],
            "submission_output": contract["submission_output"],
        },
        "dependencies": deps_info,
        "kaggle_runtime": {
            "status": "pending_sb_k03",
            "measured_wall_seconds": None,
            "notebook_version": None,
            "submission_id": None,
        },
    }

    manifest_path = output_dir / MANIFEST_FILENAME
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    return manifest


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build reproducible offline Kaggle code bundle and notebook."
    )
    parser.add_argument(
        "--preset",
        required=True,
        choices=TransferPolicy.PRESETS,
        help="Explicit TransferPolicy preset to package.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="Destination directory for release artifacts.",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=DEFAULT_CONTRACT_PATH,
        help="Path to verified Kaggle contract JSON.",
    )
    parser.add_argument(
        "--notebook",
        type=Path,
        default=DEFAULT_NOTEBOOK_PATH,
        help="Path to team Kaggle notebook template.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    manifest = build_release(
        preset=args.preset,
        output_dir=args.output_dir,
        contract_path=args.contract,
        notebook_path=args.notebook,
    )
    bundle = manifest["artifacts"]["code_bundle"]
    notebook = manifest["artifacts"]["notebook"]
    print(
        f"Built release preset={manifest['preset']['name']} "
        f"zip={bundle['filename']} sha256={bundle['sha256']} "
        f"notebook_sha256={notebook['sha256']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
