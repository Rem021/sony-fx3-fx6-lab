#!/usr/bin/env python3
"""Generate deterministic framing controls and exercise the offline CLI."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np


PHOTO_SIZE = (1920, 1280)
FRAME_SIZE = (960, 640)
TOOL = Path(__file__).with_name("measure_coverage.py")


def texture(seed):
    rng = np.random.default_rng(seed)
    width, height = PHOTO_SIZE
    low = rng.integers(48, 210, (32, 48), dtype=np.uint8)
    middle = rng.integers(32, 225, (128, 192), dtype=np.uint8)
    image = cv2.addWeighted(cv2.resize(low, PHOTO_SIZE, interpolation=cv2.INTER_CUBIC), 0.65,
                            cv2.resize(middle, PHOTO_SIZE, interpolation=cv2.INTER_LINEAR), 0.35, 0)
    for index in range(2600):
        x, y = rng.integers([0, 0], [width, height]).tolist()
        radius = int(rng.integers(4, 30))
        value = int(rng.integers(30, 245))
        if index % 2:
            cv2.circle(image, (x, y), radius, value, int(rng.integers(2, 6)), cv2.LINE_AA)
        else:
            cv2.rectangle(image, (x, y), (x + radius * 2, y + radius), value, -1)
    return image


def store_image(path, image):
    if not cv2.imwrite(str(path), image):
        raise RuntimeError(f"could not write synthetic control {path}")


def run_controls(directory):
    photo = texture(1729)
    reference = directory / "reference.jpg"
    store_image(reference, photo)
    width, height = PHOTO_SIZE

    def resize(image, size=FRAME_SIZE):
        return cv2.resize(image, size, interpolation=cv2.INTER_AREA)

    full = resize(photo)
    full_edges = (0, 0, width, height)
    crop_edges = (0, 100, width, 1180)
    crop = photo[100:1180]
    native = resize(crop, (960, 540))
    stretch = resize(crop)
    letterbox = cv2.copyMakeBorder(native, 50, 50, 0, 0, cv2.BORDER_CONSTANT, value=16)
    pillarbox = cv2.copyMakeBorder(full, 0, 0, 88, 88, cv2.BORDER_CONSTANT, value=0)
    zoom_edges = (240, 160, 1680, 1120)
    zoom = resize(photo[160:1120, 240:1680])
    mismatch = resize(texture(1730))
    motion = full.copy()
    motion[125:335, 82:390] = full[355:565, 510:818]
    localized = np.full_like(full, 115)
    localized[180:460, 295:665] = full[180:460, 295:665]
    rotated = cv2.warpAffine(full, cv2.getRotationMatrix2D((479.5, 319.5), 2.0, 1.0), FRAME_SIZE,
                             borderMode=cv2.BORDER_REFLECT)
    corners = np.float32([[0, 0], [959, 0], [959, 639], [0, 639]])
    perspective = cv2.warpPerspective(full, cv2.getPerspectiveTransform(
        corners, corners + np.float32([[18, 1], [-25, 5], [3, -1], [-18, -4]])), FRAME_SIZE,
        borderMode=cv2.BORDER_REFLECT)
    ambiguous_photo = photo.copy()
    ambiguous_photo[100:180] = 12
    ambiguous_photo[1100:1180] = 12
    ambiguous_reference = directory / "reference-with-dark-scene-strips.jpg"
    store_image(ambiguous_reference, ambiguous_photo)
    ambiguous = resize(ambiguous_photo[100:1180], (960, 540))
    unresolved_bars = cv2.copyMakeBorder(native, 50, 50, 0, 0, cv2.BORDER_CONSTANT, value=28)

    # The first two video frames differ geometrically. Index 1 must select the crop.
    for index, plate in enumerate((full, stretch, letterbox)):
        store_image(directory / f"plate-{index}.png", plate)
    video = directory / "controls.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-framerate", "4",
                    "-i", str(directory / "plate-%d.png"), "-frames:v", "3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(video)], check=True)
    cases = [
        ("full-height-video", ["--video", str(video), "--frame-index", "0"], full_edges, (0, 0, 960, 640)),
        ("16x9-stretched-video", ["--video", str(video), "--frame-index", "1"], crop_edges, (0, 0, 960, 640)),
        ("16x9-native", native, crop_edges, (0, 0, 960, 540)),
        ("16x9-letterbox", letterbox, crop_edges, (0, 50, 960, 590)),
        ("16x9-letterbox-video", ["--video", str(video), "--frame-index", "2"], crop_edges, (0, 50, 960, 590)),
        ("full-height-pillarbox", pillarbox, full_edges, (88, 0, 1048, 640)),
        ("center-zoom", zoom, zoom_edges, (0, 0, 960, 640)),
        ("mild-tone-change", np.rint((full / 255) ** 1.4 * 221 + 20).astype(np.uint8),
         full_edges, (0, 0, 960, 640)),
        ("wrong-scene", mismatch, None, None),
        ("solid-color", np.full_like(full, 100), None, None),
        ("localized-texture", localized, None, None),
        ("off-center-crop", resize(photo[160:1120, 345:1785]), None, None),
        ("rotation", rotated, None, None),
        ("perspective", perspective, None, None),
        ("moving-region", motion, None, None),
        ("ambiguous-dark-scene-strips", ambiguous, None, None),
        ("unresolved-dark-bars", unresolved_bars, None, None),
    ]
    summary = {}
    for name, candidate, expected_edges, expected_active in cases:
        if isinstance(candidate, np.ndarray):
            path = directory / f"{name}.png"
            store_image(path, candidate)
            candidate = ["--frame-image", str(path)]
        photo_path = ambiguous_reference if name == "ambiguous-dark-scene-strips" else reference
        command = [sys.executable, "-B", str(TOOL), str(photo_path), *candidate,
                   "--reference-source", f"verify_controls.py {photo_path.name} seed=1729", "--frame-source", name]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode not in (0, 1):
            raise RuntimeError(f"{name}: {result.stderr}")
        (directory / f"{name}.json").write_text(result.stdout)
        report = json.loads(result.stdout)
        if expected_edges is None:
            assert result.returncode == 1 and report["coverage"] is None, name
            summary[name] = {"rejected": report["reason"]}
            continue
        assert result.returncode == 0, (name, report)
        assert report["active_frame_edges_px"] == list(expected_active), name
        assert len(report["inliers_px"]) == report["quality"]["inliers"], name
        if "--video" in candidate:
            index = int(candidate[-1])
            assert report["frame"]["frame_index"] == index, name
            assert float(report["frame"]["filter_pts_seconds"]) == index / 4, name
        transform = report["frame_to_photo_edge_coordinates"]
        projected = np.array(expected_active).reshape(2, 2) * transform["scale_xy"] + transform["offset_xy"]
        assert np.allclose(projected.ravel(), report["projected_photo_edges_px"], atol=1e-9, rtol=0), name
        actual = np.array([report["coverage"]["horizontal"], report["coverage"]["vertical"]])
        covered = np.clip(projected / PHOTO_SIZE, 0, 1)
        assert np.allclose(covered[1] - covered[0], actual, atol=1e-12, rtol=0), name
        expected = (np.array(expected_edges[2:]) - expected_edges[:2]) / PHOTO_SIZE
        ratio_error = np.abs(actual - expected)
        max_edge_error = np.max(np.abs(np.array(report["projected_photo_edges_px"]) - expected_edges))
        assert ratio_error.max() < 0.002 and max_edge_error < 2, (name, actual, max_edge_error)
        summary[name] = {"coverage": actual.tolist(), "absolute_error": ratio_error.tolist(),
                         "max_edge_error_photo_px": float(max_edge_error), "inliers": report["quality"]["inliers"],
                         "p95_residual_work_px": report["quality"]["residual_p95_work_px"]}
    missing = subprocess.run([sys.executable, "-B", str(TOOL), str(reference), "--video", str(video),
                              "--frame-index", "3"], capture_output=True, text=True, check=False)
    assert missing.returncode == 2 and not missing.stdout and "frame index 3" in missing.stderr, missing
    summary["out-of-range-video-index"] = {"input_error": True}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="existing empty directory for generated media and JSON")
    arguments = parser.parse_args()
    if not arguments.directory.is_dir() or any(arguments.directory.iterdir()):
        parser.error("the control output directory must exist and be empty")
    print(json.dumps(run_controls(arguments.directory), indent=2))


if __name__ == "__main__":
    main()
