"""Observe the FX6 Paint/Look UI replay in a prepared, read-only BYOF guest."""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import build_and_run_round as runner


SHOOTING = "25procam_shooting_presenter"
BIG6 = "31procam_big6_menu_home_presenter"
LAYER1 = "31procam_menu_layer_1st_presenter"
LAYER2 = "31procam_menu_layer_2nd_presenter"
LAYER3 = "31procam_menu_layer_3rd_presenter"
# Main's r13c capture of Simplified Chinese Paint/Look > Scene File, S-Cinetone.
PAINT_LOOK = "844ebd3929b5df76b7e901690def408547b0f2057fd0c00e74c408d1f235eb29"
KEY = re.compile(
    r"FX6_KEY_INJECT step=(\d+) phase=(press|release) key=(0x[0-9a-f]+) "
    r"(?:hold|gap)_ms=(\d+) rc=(-?\d+) blit=(\d+)"
)
SLOT = re.compile(
    r"FX6_PRESENTER_SLOT idx=(\d+) tag=after_key .*? rtti=(\S+) sid=(0x[0-9a-f]+)"
)
DONE = re.compile(r"FX6_KEY_INJECT_DONE count=(\d+)")
START = re.compile(r"FX6_KEY_INJECT_START tid=\d+ count=(\d+) settle_ms=(\d+)")
ABORT = re.compile(r"APPFW_SEGV |FX6_ABORT_BT |FX6_STAGE_A_ABORT_BEFORE_LAUNCH|Kernel panic")

# InfraInput events after the existing FX3 input mapping.
# Each row gives the expected event, visible stage, and presenter when the
# corresponding slot proves a menu transition. Retained slots can be stale.
STEPS = (
    (0x01AC, "confirm startup prompt", None),
    (0x0030, "focus cancel", None),
    (0x01AC, "baseline shooting HUD", (0, SHOOTING, 0x02)),
    (0x7095, "baseline Big6", (1, BIG6, 0x0A)),
    (0x70E7, "cancel Big6 focus", None),
    (0x01AB, "open Full Menu", (2, LAYER1, 0x0F)),
    (0x0030, "Shooting category", (2, LAYER1, 0x0F)),
    (0x0030, "Project category", (2, LAYER1, 0x0F)),
    (0x0030, "Paint/Look category", (2, LAYER1, 0x0F)),
    (0x01AF, "Paint/Look second layer", (2, LAYER2, 0x10)),
    (0x01AF, "Paint/Look Scene File", (2, LAYER3, 0x11)),
    (0x0030, "move Scene File row focus", (2, LAYER3, 0x11)),
    (0x70E7, "back to second layer", (2, LAYER2, 0x10)),
    (0x70E7, "back to first layer", (2, LAYER1, 0x0F)),
    (0x718C, "return to Big6", None),
    (0x718C, "return to shooting HUD", (0, SHOOTING, 0x02)),
    (0x01AB, "reopen Full Menu", (2, LAYER1, 0x0F)),
    (0x0030, "reopen Shooting category", (2, LAYER1, 0x0F)),
    (0x0030, "reopen Project category", (2, LAYER1, 0x0F)),
    (0x0030, "reopen Paint/Look category", (2, LAYER1, 0x0F)),
    (0x01AF, "reopen Paint/Look second layer", (2, LAYER2, 0x10)),
    (0x01AF, "reread Paint/Look Scene File", (2, LAYER3, 0x11)),
)


class ObservationError(RuntimeError):
    pass


class Replay:
    def __init__(self, checkpoints):
        self.checkpoints = checkpoints
        self.events = []
        self.slots = {}
        self.done = False

    def location(self):
        step = len(self.checkpoints)
        if step == len(STEPS):
            return "input completion"
        phase = ("press", "release", "presenters/frame")[len(self.events)]
        return f"step {step} ({STEPS[step][1]}) {phase}"

    def consume(self, line, capture):
        step = len(self.checkpoints)
        if ABORT.search(line):
            raise ObservationError(f"Guest abort at {self.location()}: {line.strip()}")
        if (start := START.search(line)) and int(start[1]) != len(STEPS):
            raise ObservationError(f"Prepared guest reports {start[1]} replay steps, expected {len(STEPS)}")
        if key := KEY.search(line):
            number, phase, event, duration, rc, blit = key.groups()
            expected_phase = ("press", "release", None)[len(self.events)]
            if step >= len(STEPS) or int(number) != step or phase != expected_phase:
                raise ObservationError(f"Unexpected guest event at {self.location()}: {key[0]}")
            minimum = 1000 if step in (5, 16) and phase == "press" else 1
            if int(event, 16) != STEPS[step][0] or int(rc) != 0 or int(duration) < minimum:
                raise ObservationError(f"Failed guest event at {self.location()}: {key[0]}")
            self.events.append(
                {"phase": phase, "key": event, "ms": int(duration), "rc": int(rc), "blit": int(blit)}
            )
        elif slot := SLOT.search(line):
            index, kind, sid = slot.groups()
            if len(self.events) != 2 or int(index) != len(self.slots):
                raise ObservationError(f"Unexpected presenter snapshot at {self.location()}")
            self.slots[int(index)] = (kind, int(sid, 16))
            if index == "6":
                _, name, expected = STEPS[step]
                point = {
                    "step": step, "stage": name, "events": self.events,
                    "presenters": [
                        {"slot": index, "type": kind, "sid": sid}
                        for index, (kind, sid) in self.slots.items() if sid
                    ],
                    **capture(step),
                }
                self.checkpoints.append(point)
                if point["nonzero_pixels"] <= 0:
                    raise ObservationError(f"Empty GPE0 at step {step} ({name})")
                if expected is not None:
                    index, kind, sid = expected
                    if self.slots[index] != (kind, sid):
                        raise ObservationError(f"Wrong presenter at step {step} ({name})")
                self.events = []
                self.slots = {}
                self.verify_frame(step)
        elif done := DONE.search(line):
            if int(done[1]) != len(STEPS) or step != len(STEPS):
                raise ObservationError(f"Input ended at {self.location()}: {done[0]}")
            self.done = True

    def verify_frame(self, step):
        digest = self.checkpoints[step]["frame_sha256"]
        if step in (10, 21):
            if digest != PAINT_LOOK:
                raise ObservationError(f"Step {step} differs from the reviewed Paint/Look Scene File frame")
            self.checkpoints[step]["visible_scene_file"] = "S-Cinetone"
        if step in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 21):
            if digest == self.checkpoints[step - 1]["frame_sha256"]:
                raise ObservationError(f"Step {step} ({STEPS[step][1]}) did not change the GPE0 frame")
        old = {14: 3, 15: 2, 16: 5}.get(step)
        if old is not None and digest != self.checkpoints[old]["frame_sha256"]:
            raise ObservationError(f"Step {step} did not restore the step {old} GPE0 frame")


def capture_frame(qmp, directory, step):
    raw = directory / "current.fb"
    try:
        result = qmp.cmd("pmemsave", {
            "val": runner.GPE0_PHYS, "size": runner.FB_BYTES, "filename": str(raw),
        })
        if "return" not in result or raw.stat().st_size != runner.FB_BYTES:
            raise ObservationError(f"QMP GPE0 capture failed at step {step}: {result}")
        stats = runner.analyze_gpe0_raw(raw)
        images = runner.export_gpe0_pngs(raw, directory, f"step-{step:02d}")
        return {
            "frame_sha256": stats["sha256"],
            "nonzero_pixels": stats["nonzero_pixels"],
            "frame": Path(images["composited_png"]["path"]).name,
        }
    finally:
        raw.unlink(missing_ok=True)


def observe(directory, timeout):
    receipt = {
        "schema": 1, "scope": "QEMU",
        "qemu_pid": int(os.environ["AGENT_TEST_VM_PID"]),
        "boot": {},
        "checkpoints": [], "input_completed": False, "value_readback": None,
        "fx3_native_hud_observed": False,
    }
    replay = Replay(receipt["checkpoints"])
    qmp = None
    try:
        qmp = runner.QmpClient(Path(os.environ["AGENT_TEST_QMP"]))
        status = qmp.cmd("query-status")
        if status.get("return", {}).get("running") is not True:
            raise ObservationError(f"QEMU is not running: {status}")
        deadline = time.monotonic() + timeout
        with (directory / "serial.log").open(encoding="utf-8", errors="replace") as serial:
            while not replay.done:
                if time.monotonic() >= deadline:
                    raise ObservationError(f"Timed out awaiting {replay.location()}")
                offset = serial.tell()
                line = serial.readline()
                if not line.endswith("\n"):
                    serial.seek(offset)
                    time.sleep(0.025)
                    continue
                if boot := re.search(r"Linux version (\S+)", line):
                    receipt["boot"]["kernel_release"] = boot[1]
                if app := re.search(r"FX6_NATIVE_APPFW_PID=(\d+)", line):
                    receipt["boot"]["fx6_appfw_pid"] = int(app[1])
                replay.consume(line, lambda step: capture_frame(qmp, directory, step))
        receipt.update(input_completed=True, result="pass", value_readback="S-Cinetone",
                       value_changed=False, value_readback_kind="existing_value_after_reopen",
                       shooting_hud_owner="FX6 procam presenter")
    except (OSError, EOFError, RuntimeError) as error:
        receipt.update(result="failed", error=str(error), pending_input=replay.events)
        print(f"Menu roundtrip: {error}", file=sys.stderr)
    finally:
        if qmp is not None:
            qmp.close()
        (directory / "menu-flow.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return 0 if replay.done else 1


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"file": path.name, "sha256": digest.hexdigest()}


def check_replay_guest(path):
    """Check the existing native runner shim for its compiled UI replay markers."""
    with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as archive:
        members = [item for item in runner.scan_cpio(archive) if item["name"] == "usr/lib/libgrm-fbinit9.so"]
        if len(members) == 1:
            member = members[0]
            begin = member["offset"]
            end = begin + member["bytes"]
            if all(archive.find(marker, begin, end) >= 0 for marker in (
                b"FX6_KEY_INJECT_START ", b"FX6_KEY_INJECT_DONE ",
            )):
                return
    raise ObservationError("BYOF guest lacks the compiled native UI replay; a boot baseline cannot emit replay keys")


def evidence_dir(topic):
    return Path(subprocess.check_output(
        ["agent-governor", "test-dir", "--project", str(runner.REPO),
         "--topic", topic, "--unique"], text=True,
    ).strip())


def main(argv):
    parser = argparse.ArgumentParser(prog="build_and_run_round.py menu-roundtrip", description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--guest-cpio", type=Path, help="Existing boot-ready BYOF guest with native UI replay")
    mode.add_argument("--historical-session", type=Path, help="Archived Round 19 hud run directory (offline)")
    parser.add_argument("--input-manifest", type=Path, help="Original inputs.json for --historical-session")
    parser.add_argument("--timeout", type=int, choices=range(5, 181), metavar="5..180", default=125)
    args = parser.parse_args(argv)
    if args.historical_session is not None:
        if args.input_manifest is None:
            parser.error("--historical-session requires --input-manifest")
        from menu_history import verify_history

        directory = evidence_dir("fx6-menu-history")
        receipt = {"scope": "offline verification of retained QEMU history", "fresh_vm_run": False}
        try:
            receipt.update(verify_history(args.historical_session, args.input_manifest), result="pass")
        except (ObservationError, OSError, ValueError, KeyError) as error:
            receipt.update(result="failed", error=str(error))
            print(f"Historical menu verification: {error}", file=sys.stderr)
        path = directory / "history-verification.json"
        path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Historical menu verification: {path}")
        return 0 if receipt["result"] == "pass" else 1
    if args.input_manifest is not None:
        parser.error("--input-manifest requires --historical-session")
    assets = {
        "guest": args.guest_cpio.resolve(), "qemu": runner.QEMU_BIN,
        "kernel": runner.KERNEL_BIN, "dtb": runner.GUEST_DTB,
    }
    for name, path in assets.items():
        if not path.is_file():
            parser.error(f"Missing {name}: {path}")
    if not os.access(runner.QEMU_BIN, os.X_OK):
        parser.error(f"QEMU is not executable: {runner.QEMU_BIN}")
    try:
        check_replay_guest(assets["guest"])
    except (ObservationError, OSError, ValueError) as error:
        parser.error(str(error))

    directory = evidence_dir("fx6-paint-look-roundtrip")
    print(f"Menu roundtrip evidence: {directory}", flush=True)
    (directory / "inputs.json").write_text(json.dumps(
        {name: fingerprint(path) for name, path in assets.items()}, indent=2,
    ) + "\n")
    with (directory / "qemu.log").open("x") as log:
        result = subprocess.run(
            ["agent-test-device", "qemu", "--startup-timeout", "15",
             *runner.vm_arguments(directory / "serial.log", assets["guest"]),
             "--", sys.executable, "-B", str(Path(__file__).resolve()), str(directory), str(args.timeout)],
            env=runner.vm_environment(), stdout=log, stderr=subprocess.STDOUT,
        )
    if result.returncode:
        print(f"Menu roundtrip failed. See {directory / 'menu-flow.json'} and qemu.log.", file=sys.stderr)
    if not (directory / "menu-flow.json").exists():
        (directory / "menu-flow.json").write_text(json.dumps({
            "schema": 1, "scope": "QEMU", "result": "failed", "input_completed": False,
            "error": f"Managed QEMU/observer exited before checkpoint capture (status {result.returncode})",
        }, indent=2) + "\n")
        return result.returncode or 1
    return result.returncode


if __name__ == "__main__":
    sys.exit(observe(Path(sys.argv[1]), int(sys.argv[2])))
