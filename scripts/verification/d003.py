"""Run the targeted D003 synthetic development integration checks locally."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def run(label, command, environment, timeout):
    print(f"START {label}", flush=True)
    started = time.monotonic()
    try:
        result = subprocess.run(command, cwd=ROOT, env=environment, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"FAIL {label}: {type(error).__name__}", flush=True)
        return False
    elapsed = time.monotonic() - started
    status = "PASS" if result.returncode == 0 else "FAIL"
    print(f"{status} {label}: exit={result.returncode} seconds={elapsed:.2f}", flush=True)
    return result.returncode == 0


def discovery(python, directory, pattern):
    return [python, "-B", "-m", "unittest", "discover", "-s", directory, "-p", pattern, "-v"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-python", required=True, help="Audited FDEC-019 export interpreter")
    args = parser.parse_args()
    environment = {
        key: value for key, value in os.environ.items()
        if not key.upper().startswith(("FDEC_", "GIT_", "HF_", "HUGGING_FACE_", "PYTHON"))
    }
    environment.update(
        PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
        HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", CUDA_VISIBLE_DEVICES="",
    )
    python = sys.executable
    tooling = str(Path(args.export_python).resolve(strict=True))
    checks = [
        ("direct Python interactions", discovery(python, "tests/d003", "test_contract.py"), 120),
        ("stock baseline", discovery(tooling, "training/baseline/tests", "test_baseline.py"), 600),
        ("CPU trainer and checkpoint", discovery(tooling, "training/finetune/tests", "test_finetune.py"), 900),
        ("multilabel evaluation", discovery(tooling, "training/eval/tests", "test_evaluation.py"), 600),
        ("calibration and source admission", discovery(tooling, "training/calibration/tests", "test_calibration.py"), 600),
        ("Rust calibration consumer", ["cargo", "test", "--offline", "--locked", "-p",
                                      "fdemailclassifier-core", "schema::calibration::"], 600),
        ("MLX protected numerical handoff", discovery(python, "training/finetune/mlx_tests", "test_handoff.py"), 600),
        ("export containers and rights", discovery(tooling, "training/export/tests", "test_export.py"), 240),
        ("export SBOM schema input identity", [tooling, "-B", "training/export/verify-schema-inputs.py"], 60),
        ("Q5 synthetic budget controls", discovery(python,
            "Tasks/items/ai/FDEC-314-q5-three-gib-cpu-budget/scripts", "test_budget_*.py"), 60),
    ]
    failed = []
    for label, command, timeout in checks:
        if not run(label, command, environment, timeout):
            failed.append(label)
    print(f"D003 local gate groups: {len(checks) - len(failed)}/{len(checks)} passed", flush=True)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
