#!/usr/bin/env python3
"""Measure active video framing against a same-position reference photo."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import cv2
import numpy as np


MAX_WORK_SIDE = 1600
MIN_ACTIVE_SIDE = 240
MIN_INLIERS = 32
MIN_INLIER_FRACTION = 0.55
MAX_OUTSIDE_FRACTION = 0.005
MAX_CENTER_OFFSET_FRACTION = 0.02


def file_sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def decode(path, source, frame_index=None):
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError(f"expected a local file: {path}")
    evidence = {"path": str(path), "source": source, "sha256": file_sha256(path)}
    if frame_index is None:
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        evidence["decoder"] = f"OpenCV {cv2.__version__} imread grayscale"
    else:
        version = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
        result = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "info",
             "-protocol_whitelist", "file", "-i", str(path), "-map", "0:V:0",
             "-vf", f"select=eq(n\\,{frame_index}),showinfo", "-frames:v", "1",
             "-c:v", "png", "-pix_fmt", "gray", "-f", "image2pipe", "pipe:1"],
            capture_output=True, check=False,
        )
        diagnostic = result.stderr.decode(errors="replace")
        if result.returncode or not result.stdout:
            last_lines = "\n".join(diagnostic.strip().splitlines()[-4:])
            raise ValueError(f"failed to decode video frame index {frame_index}: {last_lines}")
        image = cv2.imdecode(np.frombuffer(result.stdout, np.uint8), cv2.IMREAD_GRAYSCALE)
        pts = re.search(r"\bn:\s*0\s+pts:\s*\S+\s+pts_time:\s*(\S+)", diagnostic)
        evidence.update({"decoder": version, "stream": "0:V:0", "frame_index": frame_index,
                         "filter_pts_seconds": pts.group(1) if pts else None})
    if image is None:
        raise ValueError(f"failed to decode image: {path}")
    evidence["size"] = list(image.shape[::-1])
    evidence["gray8_sha256"] = hashlib.sha256(image.tobytes()).hexdigest()
    return image, evidence


def flat_black_edge_span(image):
    # Works with decoded black at both full-range 0 and video-range 16.
    row_std = image.std(axis=1, dtype=np.float32)
    panel = ((image <= 20).mean(axis=1) >= 0.998) & (row_std <= 3)
    content = np.flatnonzero(~panel)
    size = len(panel)
    if not len(content):
        return 0, 0
    first, last = int(content[0]), int(content[-1]) + 1
    # Compression can contaminate a few black lines next to the active image.
    # Only extend an established flat panel by up to four low-detail lines.
    if first < 2 and size - last < 2:
        return 0, size
    ringing = (image.mean(axis=1) <= 20) & (row_std <= 6)
    top_budget = min(4, last - first)
    bottom_budget = top_budget
    if first >= 2:
        while top_budget and ringing[first]:
            first += 1
            top_budget -= 1
    else:
        first = 0
    if size - last >= 2:
        while bottom_budget and last > first and ringing[last - 1]:
            last -= 1
            bottom_budget -= 1
    else:
        last = size
    return first, last


def active_bounds(image):
    top, bottom = flat_black_edge_span(image)
    if top == bottom:
        return np.zeros(4, dtype=int)
    left, right = flat_black_edge_span(image[top:bottom].T)
    if left == right:
        return np.zeros(4, dtype=int)
    return np.array([left, top, right, bottom])


def black_panel_matches_reference(reference, frame_bounds, frame_size, scale, offset):
    left, top, right, bottom = frame_bounds
    width, height = frame_size
    panels = ((0, top, left, bottom), (right, top, width, bottom),
              (left, 0, right, top), (left, bottom, right, height))
    for panel in panels:
        start, end = np.array(panel).reshape(2, 2)
        if np.any(end <= start):
            continue
        projected = np.clip(np.array([start, end]) * scale + offset, 0, reference.shape[::-1])
        x1, y1 = np.ceil(projected[0]).astype(int)
        x2, y2 = np.floor(projected[1]).astype(int)
        if min(x2 - x1, y2 - y1) < 3:
            continue
        corresponding = reference[y1:y2, x1:x2]
        if (corresponding <= 20).mean() >= 0.98 and corresponding.std() <= 3:
            return True
    return False


def work_image(image):
    height, width = image.shape
    scale = min(1, MAX_WORK_SIDE / max(height, width))
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA) if scale < 1 else image


def matching_points(frame, reference):
    sift = cv2.SIFT_create(nfeatures=5000)
    frame_keys, frame_descriptors = sift.detectAndCompute(frame, None)
    photo_keys, photo_descriptors = sift.detectAndCompute(reference, None)
    empty = np.empty((0, 2), dtype=np.float64)
    if min(len(frame_keys), len(photo_keys)) < MIN_INLIERS:
        return empty, empty

    matcher = cv2.BFMatcher(cv2.NORM_L2)

    def distinct_matches(first, second):
        return {best.queryIdx: best.trainIdx for best, next_best in matcher.knnMatch(first, second, k=2)
                if best.distance < 0.75 * next_best.distance}

    forward = distinct_matches(frame_descriptors, photo_descriptors)
    reverse = distinct_matches(photo_descriptors, frame_descriptors)
    frame_points, photo_points = [], []
    used_frame, used_photo = set(), set()
    for frame_idx, photo_idx in forward.items():
        if reverse.get(photo_idx) != frame_idx:
            continue
        frame_point, photo_point = frame_keys[frame_idx].pt, photo_keys[photo_idx].pt
        # SIFT may place distinct orientations at the same spatial keypoint.
        frame_pixel, photo_pixel = tuple(map(round, frame_point)), tuple(map(round, photo_point))
        if frame_pixel in used_frame or photo_pixel in used_photo:
            continue
        used_frame.add(frame_pixel)
        used_photo.add(photo_pixel)
        frame_points.append(frame_point)
        photo_points.append(photo_point)
    return np.array(frame_points).reshape(-1, 2), np.array(photo_points).reshape(-1, 2)


def axis_fit(frame_points, photo_points):
    centered = frame_points - frame_points.mean(axis=0)
    scale = (centered * photo_points).sum(axis=0) / (centered ** 2).sum(axis=0)
    return scale, (photo_points - frame_points * scale).mean(axis=0)


def tile_agreement(frame, reference, scale, offset):
    frame_width, frame_height = frame.shape[::-1]
    reduction = min(1, 640 / max(frame.shape))
    size = (round(frame_width * reduction), round(frame_height * reduction))
    inverse_resize = np.array([frame_width, frame_height]) / size
    # Anti-alias the photo before sampling its aligned view. Resize coordinates
    # have half-pixel offsets in OpenCV's pixel-center convention.
    sigma = np.maximum(0.01, 0.5 * scale * inverse_resize - 0.5)
    smoothed = cv2.GaussianBlur(reference, (0, 0), sigmaX=sigma[0], sigmaY=sigma[1])
    warp = np.column_stack((np.diag(scale * inverse_resize), offset + scale * (inverse_resize - 1) / 2))
    aligned = cv2.warpAffine(smoothed, warp, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                             borderMode=cv2.BORDER_REPLICATE)
    frame = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)

    def bandpass(image):
        pixels = image.astype(np.float32)
        return cv2.GaussianBlur(pixels, (0, 0), 0.8) - cv2.GaussianBlur(pixels, (0, 0), 4.0)

    frame, aligned = bandpass(frame), bandpass(aligned)
    x_edges = np.linspace(0, size[0], 5, dtype=int)
    y_edges = np.linspace(0, size[1], 5, dtype=int)
    scores = np.full((4, 4), np.nan)
    for row, (top, bottom) in enumerate(zip(y_edges, y_edges[1:])):
        for col, (left, right) in enumerate(zip(x_edges, x_edges[1:])):
            first = frame[top + 3:bottom - 3, left + 3:right - 3]
            second = aligned[top + 3:bottom - 3, left + 3:right - 3]
            first_std, second_std = first.std(), second.std()
            if max(first_std, second_std) < 1.25:
                continue
            scores[row, col] = 0.0
            if min(first_std, second_std) >= 1.25:
                covariance = np.mean((first - first.mean()) * (second - second.mean()))
                scores[row, col] = np.clip(covariance / (first_std * second_std), -1, 1)
    return scores


def measure(reference, frame):
    frame_bounds = active_bounds(frame)
    left, top, right, bottom = frame_bounds.tolist()
    photo_size = np.array(reference.shape[::-1])
    active_size = frame_bounds[2:] - frame_bounds[:2]
    report = {"status": "rejected", "coverage": None, "active_frame_edges_px": frame_bounds.tolist(),
              "quality": {}}
    quality = report["quality"]

    def reject(reason):
        report["reason"] = reason
        return report

    if min(active_size.min(), photo_size.min()) < MIN_ACTIVE_SIDE:
        return reject("active_image_too_small_or_black")
    if not np.array_equal(active_bounds(reference), [0, 0, *photo_size]):
        return reject("reference_has_black_edge_panel")

    frame_work = work_image(frame[top:bottom, left:right])
    photo_work = work_image(reference)
    frame_size = np.array(frame_work.shape[::-1])
    ref_size = np.array(photo_work.shape[::-1])
    if min(frame_size.min(), ref_size.min()) < MIN_ACTIVE_SIDE:
        return reject("working_image_too_narrow")
    frame_points, photo_points = matching_points(frame_work, photo_work)
    quality["mutual_matches"] = len(frame_points)
    if len(frame_points) < MIN_INLIERS:
        return reject("too_few_distinct_matches")

    cv2.setRNGSeed(0)
    tolerance = max(1.4, 0.0015 * max(ref_size))
    affine, mask = cv2.estimateAffine2D(frame_points, photo_points, method=cv2.RANSAC,
                                        ransacReprojThreshold=tolerance, maxIters=5000, confidence=0.999)
    if affine is None or int(mask.sum()) < MIN_INLIERS:
        return reject("no_consistent_affine_match")
    inliers = mask.ravel().astype(bool)
    if np.min(np.ptp(frame_points[inliers], axis=0) / frame_size) < 0.70:
        return reject("matches_concentrated_in_frame")
    scale, offset = axis_fit(frame_points[inliers], photo_points[inliers])
    corners = np.array([[0, 0], [frame_size[0], 0], frame_size, [0, frame_size[1]]]) - 0.5
    disagreement = corners @ affine[:, :2].T + affine[:, 2] - (corners * scale + offset)
    quality["affine_corner_deviation_fraction"] = float(np.max(np.abs(disagreement) / ref_size))
    if np.any(scale <= 0) or quality["affine_corner_deviation_fraction"] > 0.004:
        return reject("rotation_shear_or_non_axis_aligned_match")

    residuals = np.linalg.norm(frame_points * scale + offset - photo_points, axis=1)
    inliers = residuals <= tolerance
    if inliers.sum() >= MIN_INLIERS:
        if np.min(np.ptp(frame_points[inliers], axis=0) / frame_size) < 0.70:
            return reject("matches_concentrated_in_frame")
        scale, offset = axis_fit(frame_points[inliers], photo_points[inliers])
        residuals = np.linalg.norm(frame_points * scale + offset - photo_points, axis=1)
        inliers = residuals <= tolerance
    count = int(inliers.sum())
    quality.update({"inliers": count, "inlier_fraction": count / len(frame_points),
                    "inlier_threshold_work_px": tolerance, "reference_work_size": ref_size.tolist()})
    if count < MIN_INLIERS or count / len(frame_points) < MIN_INLIER_FRACTION:
        return reject("insufficient_axis_aligned_consensus")

    normalized = (frame_points[inliers] + 0.5) / frame_size
    tile_counts = np.zeros((3, 3), dtype=int)
    tiles = np.clip((normalized * 3).astype(int), 0, 2)
    np.add.at(tile_counts, (tiles[:, 1], tiles[:, 0]), 1)
    hull_fraction = cv2.contourArea(cv2.convexHull(normalized.astype(np.float32)))
    edge_support = [int((distances < 0.06).sum())
                    for distances in (*normalized.T, *(1 - normalized).T)]
    quality.update({"inlier_hull_frame_fraction": hull_fraction, "inlier_grid_3x3": tile_counts.tolist(),
                    "inliers_near_active_edges_ltrb": edge_support,
                    "residual_p95_work_px": float(np.percentile(residuals[inliers], 95))})
    if hull_fraction < 0.45 or np.count_nonzero(tile_counts >= 2) < 7:
        return reject("matches_concentrated_in_frame")
    if min(edge_support) < 2:
        return reject("insufficient_matches_near_active_edges")

    projected = (np.array([[-0.5, -0.5], frame_size - 0.5]) * scale + offset + 0.5) / ref_size
    center_offset = projected.mean(axis=0) - 0.5
    quality["center_offset_fraction"] = center_offset.tolist()
    if np.any(np.abs(center_offset) > MAX_CENTER_OFFSET_FRACTION):
        return reject("frame_not_centered_on_reference")
    if np.any(projected[0] < -MAX_OUTSIDE_FRACTION) or np.any(projected[1] > 1 + MAX_OUTSIDE_FRACTION):
        return reject("projected_frame_outside_reference")

    ref_to_native = photo_size / ref_size
    frame_to_native = active_size / frame_size
    native_scale = scale * ref_to_native / frame_to_native
    native_offset = (offset + (1 - scale) / 2) * ref_to_native - frame_bounds[:2] * native_scale
    if black_panel_matches_reference(reference, frame_bounds, frame.shape[::-1], native_scale, native_offset):
        return reject("black_edge_panel_may_be_part_of_scene")

    scores = tile_agreement(frame_work, photo_work, scale, offset)
    quality["detail_correlation_4x4"] = [[float(value) if np.isfinite(value) else None for value in row]
                                         for row in scores]
    agreeing = scores >= 0.55
    outer_support = [agreeing[0].sum(), agreeing[-1].sum(), agreeing[:, 0].sum(), agreeing[:, -1].sum()]
    if agreeing.sum() < 12 or np.count_nonzero(scores < 0.55) > 1 or min(outer_support) < 2:
        return reject("insufficient_distributed_image_agreement")

    clipped_span = np.clip(projected, 0, 1)
    coverage = clipped_span[1] - clipped_span[0]
    frame_inliers = (frame_points[inliers] + 0.5) * frame_to_native + frame_bounds[:2]
    photo_inliers = (photo_points[inliers] + 0.5) * ref_to_native
    report.update({"status": "measured", "coverage": dict(zip(("horizontal", "vertical"), coverage.tolist())),
                   "projected_photo_edges_px": (projected * photo_size).ravel().tolist(),
                   "frame_to_photo_edge_coordinates": {"scale_xy": native_scale.tolist(),
                                                       "offset_xy": native_offset.tolist()},
                   "inlier_columns": ["frame_x", "frame_y", "photo_x", "photo_y"],
                   "inliers_px": np.column_stack((frame_inliers, photo_inliers)).tolist()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="uncropped reference photo")
    frame = parser.add_mutually_exclusive_group(required=True)
    frame.add_argument("--video", type=Path, help="local video file")
    frame.add_argument("--frame-image", type=Path, help="local, already decoded video frame")
    parser.add_argument("--frame-index", type=int, help="zero-based FFmpeg filter frame index (default 0)")
    parser.add_argument("--reference-source", help="reference photo source or capture notes")
    parser.add_argument("--frame-source", help="video or decoded frame source or capture notes")
    arguments = parser.parse_args()
    if arguments.frame_index is not None and (arguments.video is None or arguments.frame_index < 0):
        parser.error("--frame-index requires --video and a nonnegative index")
    try:
        reference, reference_source = decode(arguments.reference, arguments.reference_source)
        index = (arguments.frame_index or 0) if arguments.video else None
        frame, frame_source = decode(arguments.video or arguments.frame_image, arguments.frame_source, index)
        report = measure(reference, frame)
    except (OSError, ValueError, cv2.error, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2
    report.update({"schema_version": 1, "implementation_sha256": file_sha256(Path(__file__)),
                   "opencv_version": cv2.__version__, "numpy_version": np.__version__,
                   "reference": reference_source, "frame": frame_source})
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["status"] == "measured" else 1


if __name__ == "__main__":
    sys.exit(main())
