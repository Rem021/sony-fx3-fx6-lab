"""Validate the retained Round 19 HUD replay without running its guest."""
import json
from pathlib import Path
import re

from menu_roundtrip import (
    ABORT, BIG6, DONE, KEY, LAYER1, LAYER2, LAYER3, PAINT_LOOK, SHOOTING, SLOT, START,
    ObservationError, fingerprint, runner,
)


# Archived replay.sh hud profile. The serial records the mapped InfraInput ID.
HUD_KEYS = runner.parse_key_seq(
    "0x01ac:120:1400,0x0030:120:800,0x01ac:120:4800,0x0013:120:2500,"
    "0x0024:120:2500,0x0011:1300:4500,0x01af:120:2500,0x01af:120:3500,"
    "0x0024:120:3000,0x0024:120:3000,0x718c:120:4000,0x718c:120:4000,"
    "0x0011:1300:4900,0x0024:120:3200"
)
MAPPED = {0x0013: 0x7095, 0x0024: 0x70E7, 0x0011: 0x01AB}
MAP_LINE = re.compile(r"FX3_PHY_KEY_MAP source=key_seq phy=(0x[0-9a-f]+) infra=(0x[0-9a-f]+)")
LAYER3_USER = "27f11c26566c12b83273bc14fa4126135e65773819596431c33b8e3c4efaf241"
LAYER1_USER = "c90caf7bb97087084c26450ba39ef688f8630199fade44909407033b2ddec2ae"
PAINT_REPORT = "reports/2026-11-14-round13-fx6-on-fx3-status-4lang-closure"


def require(condition, message):
    if not condition:
        raise ObservationError(message)


def read_rgba(path):
    width, height, rows = runner.decode_png_rgba_rows(path.read_bytes())
    require((width, height) == (runner.FB_W, runner.FB_H) and len(rows) == height
            and all(len(row) == width * 4 for row in rows), f"Invalid GPE0 dimensions: {path.name}")
    return b"".join(rows)


def verify_pngs(alpha_path, composited_path, expected):
    alpha = read_rgba(alpha_path)
    stats = runner.analyze_gpe0_bytes(runner.unpack_rgba8888_buffer(alpha))
    require(stats["sha256"] == expected, f"GPE0 digest mismatch: {alpha_path.name}")
    composite, _ = runner.composite_rgba(alpha)
    require(composite == read_rgba(composited_path), f"Composited pixels mismatch: {composited_path.name}")
    return {key: stats[key] for key in ("sha256", "nonzero_pixels", "unique_colors")}


def verify_serial(serial):
    count = len(HUD_KEYS)
    starts, keys, ends = [list(pattern.finditer(serial)) for pattern in (START, KEY, DONE)]
    require(not ABORT.search(serial), "Serial contains a guest abort")
    require(len(starts) == len(ends) == 1 and len(keys) == count * 2,
            "Serial lacks a complete, unique replay")
    require(starts[0].groups() == (str(count), "1500") and ends[0][1] == str(count)
            and starts[0].end() < keys[0].start() < keys[-1].end() < ends[0].start(),
            "Unexpected serial replay start/count/completion")
    require([(int(phy, 16), int(infra, 16)) for phy, infra in MAP_LINE.findall(serial)]
            == [(key, MAPPED[key]) for key, _, _ in HUD_KEYS if key in MAPPED],
            "Serial mapped input sequence differs from the archive profile")

    result = []
    for step, (key, hold, gap) in enumerate(HUD_KEYS):
        press, release = keys[2 * step:2 * step + 2]
        guest_key = MAPPED.get(key, key)
        for event, phase, timing in ((press, "press", hold), (release, "release", gap)):
            require((int(event[1]), event[2], int(event[3], 16), int(event[4]), int(event[5]))
                    == (step, phase, guest_key, timing, 0), f"Serial event mismatch at step {step} {phase}")
        next_pos = keys[2 * step + 2].start() if step + 1 < count else ends[0].start()
        slots = SLOT.findall(serial, release.end(), next_pos)
        require([int(index) for index, _, _ in slots] == list(range(7)),
                f"Incomplete or unordered presenter snapshot at step {step}")
        result.append({
            "source_key": f"{key:#06x}", "guest_key": release[3], "hold_ms": hold, "gap_ms": gap,
            "guest_rc": int(release[5]), "blit_at_release": int(release[6]),
            "presenters": [{"slot": int(index), "type": kind, "sid": sid}
                           for index, kind, sid in slots if kind != "none" and int(sid, 16)],
        })
    return result


def verify_inputs(manifest):
    asset_names = ("QEMU_BIN", "KERNEL_BIN", "GUEST_DTB", "PARENT_CPIO",
                   "FX3_UPM_KO", "FX3_SEED_BK4", "DONOR_BK4_NTSC")
    recorded = json.loads(manifest.read_text(encoding="utf-8"))
    for name in asset_names:
        path = getattr(runner, name)
        actual = {**fingerprint(path), "bytes": path.stat().st_size}
        expected = recorded[name]
        require(actual == {"file": expected["name"], "sha256": expected["sha256"], "bytes": expected["bytes"]},
                f"Original BYOF input differs: {name}")
    return {name: recorded[name] for name in asset_names}


def verify_paint_reference():
    reference = runner.REPO / PAINT_REPORT / "summary.json"
    run = json.loads(reference.read_text(encoding="utf-8"))["runs"]["r13c_menu_3layer_paintlook_schinese"]
    require(run["menu_category"] == "Paint/Look" and run["target_sid"] == "0x11"
            and run["gpe0_readback"]["sha256"] == PAINT_LOOK, "Round 13 Paint/Look reference changed")
    paths = []
    for kind in ("alpha_png", "composited_png"):
        meta = run["png_exports"][kind]
        path = runner.REPO / meta["path"]
        require(fingerprint(path)["sha256"] == meta["sha256"], f"Reference PNG digest mismatch: {kind}")
        paths.append(path)
    verify_pngs(*paths, PAINT_LOOK)
    return {"source": PAINT_REPORT, "gpe0_sha256": PAINT_LOOK,
            "visible_labels": ["绘图/风格", "场景文件", "文件名称", "S-Cinetone"]}


def verify_history(directory: Path, manifest: Path):
    summary_path, flow_path, serial_path = (directory / name for name in ("summary.json", "menu-flow.json", "serial.log"))
    summary, flow = (json.loads(path.read_text(encoding="utf-8")) for path in (summary_path, flow_path))
    serial = serial_path.read_text(encoding="utf-8", errors="replace")
    require((summary["round"], summary["lang"], summary["run_id"], summary["key_settle_ms"])
            == (19, "schinese", "hud", 1500), "Expected the archived Simplified Chinese Round 19 hud run")
    require(runner.parse_key_seq(summary["key_seq"]) == HUD_KEYS, "Archived host key sequence differs")
    require("FX6_STAGE_B_R19_VERIFY_PASS count=13 " in serial, "Missing guest Round 19 verification marker")
    events = verify_serial(serial)
    checkpoints = flow["checkpoints"]
    require(flow["input_completed"] and [point["step"] for point in checkpoints] == list(range(2, len(HUD_KEYS))),
            "Incomplete archived frame checkpoints")

    frames = {}
    for point in checkpoints:
        step = point["step"]
        fields = ("guest_key", "guest_rc", "blit_at_release", "presenters")
        require(all(point[field] == events[step][field] for field in fields),
                f"Archived checkpoint contradicts serial at step {step}")
        alpha = directory / f"step-{step:02d}-alpha.png"
        composite = directory / f"step-{step:02d}-composited.png"
        require(point["composited"] == composite.name, f"Unexpected frame name at step {step}")
        stats = verify_pngs(alpha, composite, point["frame_sha256"])
        require(stats["nonzero_pixels"] > 0 and all(stats[field] == point[field]
                for field in ("nonzero_pixels", "unique_colors")), f"Frame statistics mismatch at step {step}")
        frames[step] = {**stats, "alpha_png": fingerprint(alpha), "composited_png": fingerprint(composite)}

    for step, slot, kind, sid in (
        (2, 0, SHOOTING, "0x2"), (3, 1, BIG6, "0xa"), (5, 2, LAYER1, "0xf"),
        (6, 2, LAYER2, "0x10"), (7, 2, LAYER3, "0x11"), (8, 2, LAYER2, "0x10"),
        (9, 2, LAYER1, "0xf"), (11, 0, SHOOTING, "0x2"), (12, 2, LAYER1, "0xf"),
    ):
        require({"slot": slot, "type": kind, "sid": sid} in events[step]["presenters"],
                f"Unexpected presenter at step {step}")
    require(frames[7]["sha256"] == LAYER3_USER and frames[12]["sha256"] == LAYER1_USER,
            "Frames do not match the reviewed User category")
    pairs = [(6, 8), (3, 10), (2, 11), (5, 12), (12, 13)]
    for before, after in pairs:
        require(frames[before]["sha256"] == frames[after]["sha256"],
                f"Unexpected screen change between steps {before} and {after}")

    inputs = verify_inputs(manifest)
    require(Path(summary["cpio"]["parent_cpio"]).name == inputs["PARENT_CPIO"]["name"],
            "Archived summary does not name the manifest's parent CPIO")
    return {
        "source_directory": str(directory.resolve()),
        "source_files": [fingerprint(path) for path in (serial_path, summary_path, flow_path, manifest)],
        "historical_qemu_pid": flow["qemu_pid"],
        "original_inputs": inputs, "boot_cpio_verified": False,
        "events": events, "frames": frames, "equal_frame_pairs": pairs,
        "step_7_labels": ["用户", "基本设定", "拍摄模式", "自定义", "目标显示", "SDR(BT.709)"],
        "step_12_labels": ["用户", "基本设定"],
        "shooting_hud_owner": "FX6 procam presenter", "fx3_native_hud_observed": False,
        "paint_look_value_readback": None, "new_value_submitted": False,
        "separate_paint_look_reference": verify_paint_reference(),
    }
