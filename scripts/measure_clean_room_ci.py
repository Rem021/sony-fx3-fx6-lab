"""Collect numeric measurements for the two PR21 timing assertions."""

from __future__ import annotations

import argparse
from collections import defaultdict
import cProfile
import importlib
import json
import os
from pathlib import Path
import pstats
import resource
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch


PHASE52 = "test_phase52_stage_b_candidate_integrator.TestPhase52StageBCandidateIntegrator"
MILESTONE295 = "test_realhw_milestone295_master_gate.TestRealHwMilestone295MasterGate"
MILESTONE295_ARGS = ["verify-milestone-295", "--force-clean-room", "--json"]
TARGETS = {
    "phase52": (PHASE52, "test_02_fast_execution_and_candidate_ready"),
    "milestone295": (MILESTONE295, "test_75_subprocess_cli_clean_room_via_sys_executable"),
}
PREFIX = "CI_TIMING "


def usage() -> tuple[float, ...]:
    own = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.monotonic(), own.ru_utime, own.ru_stime, children.ru_utime, children.ru_stime


def delta(start: tuple[float, ...]) -> dict[str, float]:
    return dict(zip(
        ("wall_s", "self_user_s", "self_sys_s", "child_user_s", "child_sys_s"),
        (round(after - before, 6) for after, before in zip(usage(), start, strict=True)),
        strict=True,
    ))


def profile_totals(profiler: cProfile.Profile) -> dict:
    totals = defaultdict(lambda: {"calls": 0, "self_s": 0.0, "inclusive_s": 0.0})
    for (source, _, function), (_, calls, own, inclusive, _) in pstats.Stats(profiler).stats.items():
        if function in {"_stream_file_sha256_and_size", "_hash_single_file"}:
            group = "stream_digest_helpers"
        elif function in {"<method 'update' of '_hashlib.HASH' objects>", "<built-in method _hashlib.openssl_sha256>"}:
            group = "sha256_primitives"
        elif function in {"<method 'read' of '_io.BufferedReader' objects>", "<method 'write' of '_io.BufferedWriter' objects>"}:
            group = "buffered_file_reads_and_writes"
        elif function in {"<built-in method posix.open>", "<built-in method _io.open>"}:
            group = "python_file_open"
        elif source.endswith("/subprocess.py") and function == "_execute_child":
            group = "subprocess_start"
        elif source.endswith("/multiprocessing/process.py") and function == "start":
            group = "process_worker_start"
        else:
            continue
        totals[group]["calls"] += calls
        totals[group]["self_s"] += own
        totals[group]["inclusive_s"] += inclusive
    return {
        key: {"calls": val["calls"], "self_s": round(val["self_s"], 6), "inclusive_s": round(val["inclusive_s"], 6)}
        for key, val in totals.items()
    }


def emit(row: dict, *, stream=None) -> None:
    print(PREFIX + json.dumps(row, sort_keys=True), file=stream, flush=True)


def profile_cli(argv: list[str]) -> None:
    # Start before the CLI imports, with the same module and arguments as the original command.
    if argv != MILESTONE295_ARGS:
        raise SystemExit("The diagnostic child only accepts the clean-room Milestone 295 command")
    sys.argv = ["fx6_closure", *argv]
    profiler = cProfile.Profile()
    os.register_at_fork(after_in_child=profiler.disable)
    start = usage()
    try:
        profiler.runcall(runpy.run_module, "fx6_closure", run_name="__main__", alter_sys=True)
    finally:
        emit({
            "case": "milestone295", "scope": "profiled_cli_python_main",
            **delta(start), "components": profile_totals(profiler),
        }, stream=sys.stderr)


def run_target(target: str, *, details: bool) -> int:
    class_path, method = TARGETS[target]
    module_name, class_name = class_path.split(".")
    module = importlib.import_module(module_name)
    case_class = getattr(module, class_name)
    reports = []

    def measure(scope, operation, *, profiler=None):
        start = usage()
        try:
            if profiler is None:
                return operation()
            return profiler.runcall(operation)
        finally:
            row = {"case": target, "scope": scope, "profiled": details, **delta(start)}
            if profiler is not None:
                row["components"] = profile_totals(profiler)
            reports.append(row)

    if target == "phase52":
        build = module.build_stage_b_integrated_dossier

        def observed_build():
            return measure("integrated_build", build, profiler=cProfile.Profile() if details else None)

        observer = patch.object(module, "build_stage_b_integrated_dossier", new=observed_build)
    else:
        def observed_run(command, **kwargs):
            if details:
                expected = [sys.executable, "-B", "-m", "fx6_closure", *MILESTONE295_ARGS]
                if command != expected:
                    raise ValueError("Unexpected Milestone 295 command")
                command = [sys.executable, "-B", str(Path(__file__).resolve()), "--cli-profile", *command[4:]]
            proc = measure("cli_subprocess", lambda: subprocess.run(command, **kwargs))
            if details:
                for line in proc.stderr.splitlines():
                    if line.startswith(PREFIX):
                        reports.append(json.loads(line.removeprefix(PREFIX)))
            return proc

        observer = patch.object(module, "subprocess", new=SimpleNamespace(run=observed_run))

    with observer:
        test = case_class(method)
        result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([test]))
    for row in reports:
        if target == "phase52" and hasattr(case_class, "build_elapsed_s"):
            row["assertion_wall_s"] = round(case_class.build_elapsed_s, 6)
            row["recorded_open_calls"] = len(case_class.recorded_opens)
        emit(row)
    return int(not result.wasSuccessful() or result.testsRun != 1 or bool(result.skipped) or not reports)


def main() -> int:
    if os.environ.get("FX3_FX6_FORCE_CLEAN_ROOM") != "1":
        raise SystemExit("Timing diagnostics require FX3_FX6_FORCE_CLEAN_ROOM=1")
    if sys.argv[1:2] == ["--cli-profile"]:
        profile_cli(sys.argv[2:])
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    return run_target(args.target, details=args.details)


if __name__ == "__main__":
    raise SystemExit(main())
