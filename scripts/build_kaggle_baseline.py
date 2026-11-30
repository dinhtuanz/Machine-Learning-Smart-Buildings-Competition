"""Build an offline Kaggle notebook from the unmodified pid_water baseline."""

from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "notebooks" / "pid_water_baseline.ipynb"


def cell(kind, source, identifier):
    result = {
        "cell_type": kind,
        "id": identifier,
        "metadata": {},
        "source": source.splitlines(keepends=True),
    }
    if kind == "code":
        result.update(execution_count=None, outputs=[])
    return result


def main():
    pid_path = ROOT / "smart_buildings/baselines/pid.py"
    water_path = ROOT / "smart_buildings/baselines/pid_plus.py"
    pid = pid_path.read_text(encoding="utf-8")
    water = water_path.read_text(encoding="utf-8")
    local_import = "from smart_buildings.baselines.pid import PIDPolicy\n"
    if water.count(local_import) != 1:
        raise ValueError("Baseline import changed; review the notebook builder.")
    # Both source modules are embedded in order. Remove only their local import.
    bundled_water = water.replace(local_import, "", 1)
    setup = '''from pathlib import Path
import sys

# Add the competition through Kaggle's Input / Add Input panel.
roots = (
    Path('/kaggle/input/competitions/neurips-2026-smart-buildings'),
    Path('/kaggle/input/neurips-2026-smart-buildings'),
)
COMPETITION_DATA_FOLDER = next(
    (root for root in roots
     if (root / 'kaggle_evaluation/smart_buildings_inference_server.py').is_file()),
    None,
)
if COMPETITION_DATA_FOLDER is None:
    raise RuntimeError(
        'Add Input -> Competitions -> Smart Buildings Competition, then Run All. '
        'Accept the competition rules first if Kaggle requires it.'
    )
sys.path.insert(0, str(COMPETITION_DATA_FOLDER))
sys.path.insert(0, str(COMPETITION_DATA_FOLDER / 'kaggle_evaluation'))
from kaggle_evaluation import smart_buildings_inference_server

print('Competition input:', COMPETITION_DATA_FOLDER)
'''
    adapter = '''class TransferPolicy(smart_buildings_inference_server.Policy):
    """Official Kaggle interface wrapping the original pid_water controller."""

    def __init__(self, building_meta_data, action_spec):
        super().__init__(building_meta_data, action_spec)
        self._baseline = PIDWaterResetPolicy(building_meta_data, action_spec)

    def get_action(self, obs):
        return self._baseline.get_action(obs)


assert PIDWaterResetPolicy.RESET_FULL_K == 4.0
assert issubclass(TransferPolicy, smart_buildings_inference_server.Policy)
print('Baseline: pid_water, original RESET_FULL_K = 4.0 K')
'''
    runner = '''# Keep the official runner for both public testing and hidden evaluation.
# A manual run plays the public example; submitting re-runs on hidden scenarios.
smart_buildings_inference_server.SmartBuildingsInferenceServer(TransferPolicy).run(
    competition_data_folder=str(COMPETITION_DATA_FOLDER),
)
'''
    intro = '''# PID Water Baseline

Baseline `pid_water` from the Smart Buildings starter-kit, using the original
water-reset configuration (`RESET_FULL_K = 4.0 K`).

[Starter-kit source](https://github.com/smart-buildings-2026/starter-kit) ?
[Official inference template](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook)
'''
    manifest = {
        path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in (pid_path, water_path)
    }
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3", "language": "python", "name": "python3"
            },
            "language_info": {"name": "python", "version": "3.12"},
            "baseline": {"name": "pid_water", "source_sha256": manifest},
        },
        "cells": [
            cell("markdown", intro, "instructions"),
            cell("code", setup, "competition-input"),
            cell("code", pid, "original-pid"),
            cell("code", bundled_water, "original-water-reset"),
            cell("code", adapter, "kaggle-policy"),
            cell("code", runner, "official-runner"),
            cell("markdown", "## License and attribution\n\n```text\n"
                 + (ROOT / "NOTICE").read_text(encoding="utf-8")
                 + "\n```\n\n```text\n"
                 + (ROOT / "LICENSE").read_text(encoding="utf-8")
                 + "\n```\n", "license"),
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
                      encoding="utf-8", newline="\n")
    # Also provide valid Python for users who prefer pasting into the editor.
    paste_path = OUTPUT.with_suffix(".py")
    paste_path.write_text(
        "# Original pid_water baseline; Apache-2.0. See the notebook for license text.\n"
        + "\n\n".join((setup, pid, bundled_water, adapter, runner)),
        encoding="utf-8", newline="\n",
    )
    print(OUTPUT)
    print(paste_path)


if __name__ == "__main__":
    main()
