"""Run the coursework in a new output folder; preserve the committed evidence."""
from pathlib import Path
import argparse
import csv
import datetime
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
AUDIT = Path("audits/reliability-20261209")
SCRIPTS = ("simulate.py", "innovation.py", "plot_paper.py")
RTOL, ATOL = 1e-7, 1e-8

def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}

def compare_value(expected, actual, label):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or expected.keys() != actual.keys():
            raise AssertionError(f"{label}: JSON keys differ")
        for key in expected:
            compare_value(expected[key], actual[key], f"{label}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            raise AssertionError(f"{label}: array lengths differ")
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare_value(left, right, f"{label}[{i}]")
    elif isinstance(expected, bool) or expected is None or isinstance(expected, str):
        if type(expected) is not type(actual) or expected != actual:
            raise AssertionError(f"{label}: values differ")
    elif isinstance(expected, (float, int)):
        if isinstance(actual, bool) or not isinstance(actual, (float, int)):
            raise AssertionError(f"{label}: number expected")
        if not math.isfinite(actual) or not math.isclose(expected, actual, rel_tol=RTOL, abs_tol=ATOL):
            raise AssertionError(f"{label}: {actual!r} differs from {expected!r}")
    else:
        raise TypeError(label)

def compare_outputs(reference, generated):
    report = []
    if {p.name for p in reference.iterdir() if p.is_file()} != {p.name for p in generated.iterdir() if p.is_file()}:
        raise AssertionError("Generated data file set differs from the reference")
    for expected in sorted(reference.iterdir()):
        if not expected.is_file():
            continue
        actual = generated / expected.name
        if expected.name == "environment.json":
            report.append({"file": expected.name, "comparison": "recorded separately; platform-dependent"})
            continue
        if expected.suffix == ".json":
            compare_value(json.loads(expected.read_text(encoding="utf-8")),
                          json.loads(actual.read_text(encoding="utf-8")), expected.name)
        else:
            with expected.open(encoding="utf-8", newline="") as stream:
                left = list(csv.reader(stream))
            with actual.open(encoding="utf-8", newline="") as stream:
                right = list(csv.reader(stream))
            if not left or len(left) != len(right) or left[0] != right[0]:
                raise AssertionError(f"{expected.name}: CSV shape or headers differ")
            for index, (a, b) in enumerate(zip(left[1:], right[1:]), 2):
                if len(a) != len(b):
                    raise AssertionError(f"{expected.name}:{index}: column count differs")
                for col, (x, y) in enumerate(zip(a, b)):
                    try:
                        x, y = float(x), float(y)
                    except ValueError:
                        if x != y:
                            raise AssertionError(f"{expected.name}:{index}: labels differ")
                    else:
                        compare_value(x, y, f"{expected.name}:{index}:{col}")
        report.append({"file": expected.name, "numeric_match": True,
                       "byte_identical": expected.read_bytes() == actual.read_bytes()})
    return report

def command(output, name, *args):
    env = dict(os.environ, MPLBACKEND="Agg", PYTHONUTF8="1")
    start = time.monotonic()
    with (output / f"{name}.log").open("w", encoding="utf-8") as log:
        completed = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)],
                                   cwd=output, env=env, stdout=log, stderr=subprocess.STDOUT)
    if completed.returncode:
        tail = (output / f"{name}.log").read_text(encoding="utf-8")[-5000:]
        raise RuntimeError(f"{name} failed; see {output / (name+'.log')}\n{tail}")
    print(f"{name}: passed in {time.monotonic()-start:.1f} s", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("smoke", "full", "figures"), default="smoke")
    parser.add_argument("--output", type=Path, help="New folder; an existing path is never overwritten.")
    args = parser.parse_args()
    default = ROOT / "build" / (args.mode + "-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    output = (args.output or default).expanduser().resolve()
    if output.exists() or output == ROOT or ROOT.is_relative_to(output):
        parser.error("Choose a new output folder, not the repository or one of its parent directories.")
    if output.is_relative_to(ROOT) and not output.is_relative_to(ROOT / "build"):
        parser.error("Inside the repository, outputs must be under build/.")
    before = {folder: hashes(ROOT / folder) for folder in ("data", "figures", "figure_data")}
    output.mkdir(parents=True)
    for name in SCRIPTS:
        shutil.copy2(ROOT / name, output / name)
    shutil.copy2(ROOT / "requirements.txt", output / "requirements.txt")
    for folder in ("data", "figures", "figure_data"):
        (output / folder).mkdir()
    report = {"mode": args.mode, "status": "running", "output": str(output),
              "python": sys.version, "platform": platform.platform(),
              "numeric_tolerance": {"rtol": RTOL, "atol": ATOL}, "steps": []}
    try:
        if args.mode == "smoke":
            shutil.copytree(ROOT / "tests", output / "tests",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copytree(ROOT / "data", output / "data", dirs_exist_ok=True)
            command(output, "tests", "-m", "unittest", "discover", "-s", "tests", "-v")
            report["steps"].append("physics_and_regression_tests")
        elif args.mode == "figures":
            shutil.copytree(ROOT / "data", output / "data", dirs_exist_ok=True)
            command(output, "plot", "plot_paper.py")
            report["steps"].append("nine_figure_groups")
        else:
            command(output, "single-ring", "simulate.py")
            command(output, "dual-ring", "innovation.py")
            report["comparison"] = compare_outputs(ROOT / "data", output / "data")
            report["steps"].append("all_23_data_files_compared")
            (output / AUDIT).mkdir(parents=True)
            for name in ("prepare_audit.py", "audit_numeric.py"):
                shutil.copy2(ROOT / AUDIT / name, output / AUDIT / name)
            command(output, "audit-prepare", AUDIT / "prepare_audit.py")
            command(output, "audit-independent", AUDIT / "audit_numeric.py", "--skip-rerun")
            command(output, "plot", "plot_paper.py")
            report["steps"].extend(["independent_optical_state_metric_audit", "nine_figure_groups"])
        report["status"] = "passed"
    except Exception as error:
        report.update(status="failed", error=str(error))
        raise
    finally:
        after = {folder: hashes(ROOT / folder) for folder in before}
        report["reference_files_unchanged"] = before == after
        if before != after:
            report["status"] = "failed"
        (output / "reproduction.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Report: {output / 'reproduction.json'}", flush=True)
        if before != after:
            raise AssertionError("Tracked scientific reference files changed")

if __name__ == "__main__":
    main()
