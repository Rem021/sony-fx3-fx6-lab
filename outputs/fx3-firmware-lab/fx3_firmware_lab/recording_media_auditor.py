"""Inspect a local recording's decoded frames, container headers and Sony sidecar."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import struct
import subprocess
from typing import BinaryIO, Iterator, NamedTuple
import xml.etree.ElementTree as ET


OPEN_GATE_RASTERS = {(3840, 2560), (4224, 2816)}
STREAM_FIELDS = (
    "index,id,codec_type,codec_name,codec_tag_string,profile,pix_fmt,width,height,"
    "coded_width,coded_height,avg_frame_rate,r_frame_rate,nb_frames,duration_ts,time_base,field_order,"
    "sample_aspect_ratio,display_aspect_ratio,color_space,color_transfer,color_primaries"
)


class Box(NamedTuple):
    kind: bytes
    payload: int
    end: int


def _file_signature(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _fingerprint(source: BinaryIO) -> dict:
    digest = hashlib.sha256()
    for chunk in iter(lambda: source.read(1024 * 1024), b""):
        digest.update(chunk)
    return {"input_sha256": digest.hexdigest(), "input_size_bytes": source.tell()}


def _boxes(source: BinaryIO, start: int, end: int) -> Iterator[Box]:
    while start < end:
        source.seek(start)
        if end - start < 8:
            raise ValueError("truncated BMFF box header")
        size, kind = struct.unpack(">I4s", source.read(8))
        header_size = 8
        if size == 1:
            if end - start < 16:
                raise ValueError("truncated BMFF extended size")
            size, = struct.unpack(">Q", source.read(8))
            header_size = 16
        elif size == 0:
            size = end - start
        if not header_size <= size <= end - start:
            raise ValueError(f"invalid size for BMFF box {kind!r}")
        yield Box(kind, start + header_size, start + size)
        start += size


def _child(source: BinaryIO, parent: Box, kind: bytes) -> Box:
    for box in _boxes(source, parent.payload, parent.end):
        if box.kind == kind:
            return box
    raise ValueError(f"BMFF box {kind!r} missing under {parent.kind!r}")


def _read_box(source: BinaryIO, box: Box, offset: int, size: int) -> bytes:
    if box.payload + offset + size > box.end:
        raise ValueError(f"truncated BMFF box {box.kind!r}")
    source.seek(box.payload + offset)
    data = source.read(size)
    if len(data) != size:
        raise ValueError(f"short read in BMFF box {box.kind!r}")
    return data


def _read_bmff_video_headers(media: Path, stream_id: str) -> dict:
    track_id = int(stream_id, 0)
    with media.open("rb") as source:
        file_box = Box(b"file", 0, source.seek(0, 2))
        movie = _child(source, file_box, b"moov")
        for track in _boxes(source, movie.payload, movie.end):
            if track.kind != b"trak":
                continue
            tkhd = _child(source, track, b"tkhd")
            version = _read_box(source, tkhd, 0, 1)[0]
            if version not in (0, 1):
                raise ValueError(f"unsupported tkhd version {version}")
            id_offset, raster_offset = (12, 76) if version == 0 else (20, 88)
            if int.from_bytes(_read_box(source, tkhd, id_offset, 4), "big") == track_id:
                break
        else:
            raise ValueError(f"BMFF track id {track_id} was not found")

        track_raster = [value / 65536 for value in struct.unpack(
            ">II", _read_box(source, tkhd, raster_offset, 8)
        )]
        stsd = track
        for kind in (b"mdia", b"minf", b"stbl", b"stsd"):
            stsd = _child(source, stsd, kind)
        entry_count = int.from_bytes(_read_box(source, stsd, 4, 4), "big")
        entries = []
        for entry in islice(_boxes(source, stsd.payload + 8, stsd.end), entry_count):
            entries.append({
                "codec_tag": entry.kind.decode("ascii", errors="replace"),
                "raster": list(struct.unpack(">HH", _read_box(source, entry, 24, 4))),
            })
        if not entries or len(entries) != entry_count:
            raise ValueError("missing BMFF visual sample entries")
    return {"status": "read", "track_id": track_id, "tkhd_display_raster": track_raster,
            "stsd_sample_entries": entries}


def _read_sony_sidecar(media: Path, sidecar: Path | None) -> dict:
    if sidecar is None:
        expected_name = f"{media.stem}M01.XML".casefold()
        matches = [path for path in media.parent.iterdir() if path.name.casefold() == expected_name]
        if len(matches) != 1:
            return {"status": "ambiguous" if matches else "missing"}
        sidecar = matches[0]
        pairing = "filename_only"
    else:
        pairing = "caller_supplied"

    evidence = {"file": sidecar.name, "pairing": pairing}
    try:
        if not sidecar.is_file():
            raise ValueError("sidecar is not a local regular file")
        with sidecar.open("rb") as source:
            baseline = _file_signature(os.fstat(source.fileno()))
            fingerprint = _fingerprint(source)
            source.seek(0)
            try:
                root = ET.parse(source).getroot()
            finally:
                if _file_signature(sidecar.stat()) != baseline:
                    raise ValueError("sidecar changed during audit")
                evidence.update(fingerprint)
        namespace, _, root_name = root.tag.rpartition("}")
        if root_name != "NonRealTimeMeta":
            raise ValueError("expected a Sony NonRealTimeMeta root element")
        prefix = f"{namespace}}}" if namespace else ""
        layout = root.find(f"{prefix}VideoFormat/{prefix}VideoLayout")
        frame = root.find(f"{prefix}VideoFormat/{prefix}VideoFrame")
        rec_port = root.find(f"{prefix}VideoFormat/{prefix}VideoRecPort")
        device = root.find(f"{prefix}Device")
        device_element = root.find(f"{prefix}Device/{prefix}Element")
        duration = root.find(f"{prefix}Duration")
        audio = root.find(f"{prefix}AudioFormat")
    except (OSError, ValueError, ET.ParseError) as exc:
        return {**evidence, "status": "unreadable", "error": str(exc)}

    layout_fields = layout.attrib if layout is not None else {}
    try:
        raster = [int(layout_fields[key]) for key in ("pixel", "numOfVerticalLine")]
        if min(raster) <= 0:
            raster = None
    except (KeyError, ValueError):
        raster = None
    groups = root.findall(f"{prefix}AcquisitionRecord/{prefix}Group")
    capture_profile = {
        item.get("name"): item.get("value")
        for group in groups if group.get("name") == "CameraUnitMetadataSet"
        for item in group.findall(f"{prefix}Item")
        if item.get("name") in {"CaptureGammaEquation", "CaptureColorPrimaries", "CodingEquations"}
    }
    monitoring = [
        {"name": item.get("name"), "value": item.get("value")}
        for group in groups if group.get("name") == "MonitoringDescriptions"
        for item in group.findall(f"{prefix}Item")
    ]
    declared_device = None
    if device is not None:
        declared_device = {key: device.get(key) for key in ("manufacturer", "modelName", "ver")}
        if device_element is not None and device_element.get("software") is not None:
            declared_device["software"] = device_element.get("software")
    declared_frames = duration.get("value", "") if duration is not None else ""
    return {**evidence, "status": "read", "declared_raster": raster,
            "declared_aspect_ratio": layout_fields.get("aspectRatio"),
            "declared_video_frame": frame.attrib if frame is not None else None,
            "declared_video_rec_port": rec_port.get("port") if rec_port is not None else None,
            "declared_frame_count": int(declared_frames) if declared_frames.isdecimal() else None,
            "declared_audio_channels": audio.get("numOfChannel") if audio is not None else None,
            "declared_device": declared_device, "declared_capture_profile": capture_profile,
            "monitoring_metadata": monitoring}


def _ffprobe(media: Path, args: list[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file", *args, "-i", str(media)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
    )


def _scan_frames(media: Path, index: int, packet_limit: int | None, timeout: float) -> dict:
    args = ["-err_detect", "explode", "-select_streams", str(index), "-show_frames", "-show_entries",
            "frame=width,height", "-of", "compact=p=1:nk=0"]
    scope = "full_video_stream" if packet_limit is None else f"first_{packet_limit}_packets"
    if packet_limit is not None:
        args.extend(["-read_intervals", f"%+#{packet_limit}"])
    counts: Counter[tuple[int, int]] = Counter()
    try:
        process = _ffprobe(media, args, timeout)
        for line in process.stdout.splitlines():
            section, _, fields = line.partition("|")
            if section == "frame":
                values = dict(field.split("=", 1) for field in fields.split("|") if "=" in field)
                raster = (int(values["width"]), int(values["height"]))
                if min(raster) <= 0:
                    raise ValueError("ffprobe emitted a non-positive frame raster")
                counts[raster] += 1
        error = process.stderr.strip()
        if not error and (process.returncode or not counts):
            error = f"ffprobe returned {process.returncode}" if process.returncode else "no decoded frames"
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        error = str(exc)

    classification = "unverified"
    if not error:
        if len(counts) > 1:
            classification = "mixed_rasters"
        else:
            classification = "known_open_gate_raster" if next(iter(counts)) in OPEN_GATE_RASTERS else "other_raster"
    return {"scope": scope, "decoded_frames": sum(counts.values()),
            "frame_rasters": [{"raster": list(raster), "frames": count} for raster, count in sorted(counts.items())],
            "raster_classification": classification, "error": error or None}


def _expected_frame_count(stream: dict, format_name: str) -> tuple[int | None, str | None]:
    frames = str(stream.get("nb_frames"))
    if frames.isdecimal() and int(frames) > 0:
        return int(frames), "ffprobe_stream_nb_frames"

    # For progressive AVC MXF, a stream tick can represent one video edit unit.
    # Use exact rationals and leave other duration-based frame counts unspecified.
    edit_units = stream.get("duration_ts")
    if (format_name == "mxf" and stream.get("codec_name") == "h264"
            and stream.get("field_order") == "progressive" and isinstance(edit_units, int) and edit_units > 0):
        try:
            frames_per_tick = Fraction(stream["time_base"]) * Fraction(stream["avg_frame_rate"])
        except (KeyError, ValueError, ZeroDivisionError):
            pass
        else:
            if frames_per_tick == 1:
                return edit_units, "ffprobe_mxf_avc_edit_units"
    return None, None


def audit_recording_media(
    media: Path, *, sidecar: Path | None = None, role: str = "unknown", stream_index: int | None = None,
    full_scan: bool = False, sample_packets: int = 64, input_scope: str = "file", timeout: float = 180,
) -> dict:
    """Return observations for one local clip. The caller supplies its provenance role."""
    media = media.absolute()
    if not media.is_file():
        raise ValueError("media input must be a local regular file")
    with media.open("rb") as source:
        baseline = _file_signature(os.fstat(source.fileno()))
        fingerprint = _fingerprint(source)
    probe = _ffprobe(media, ["-show_entries", (
        f"stream={STREAM_FIELDS}:stream_disposition=attached_pic:stream_side_data=rotation:"
        "format=format_name,duration:format_tags=major_brand,compatible_brands"
    ), "-of", "json"], timeout)
    if probe.returncode:
        raise ValueError(probe.stderr.strip() or f"ffprobe returned {probe.returncode}")
    data = json.loads(probe.stdout)
    video_streams = [stream for stream in data.get("streams", []) if stream.get("codec_type") == "video"
                     and not stream.get("disposition", {}).get("attached_pic")]
    selected = [stream for stream in video_streams if stream_index is None or stream["index"] == stream_index]
    if len(selected) != 1:
        available = [stream["index"] for stream in video_streams]
        raise ValueError(f"expected one video stream; available indices: {available}; use --stream INDEX to select one")
    stream = selected[0]
    container = data["format"]
    bmff = {"status": "not_applicable"}
    if "mov" in container["format_name"].split(","):
        try:
            bmff = _read_bmff_video_headers(media, stream.get("id", ""))
        except (OSError, ValueError, struct.error) as exc:
            bmff = {"status": "unreadable", "error": str(exc)}
    scan = _scan_frames(media, stream["index"], None if full_scan else sample_packets, timeout)
    expected_frames, expected_source = _expected_frame_count(stream, container["format_name"])
    count_matches = scan["decoded_frames"] == expected_frames if full_scan and expected_frames is not None else None
    probe_diagnostics = probe.stderr.strip() or None
    scan.update(expected_frames=expected_frames, expected_frames_source=expected_source,
                frame_count_matches_stream_declaration=count_matches, full_scan_status="not_requested")
    if full_scan:
        if not scan["error"]:
            if count_matches is False:
                scan["error"] = f"decoded {scan['decoded_frames']} video frames; declared count is {expected_frames}"
            elif probe_diagnostics:
                scan["error"] = "initial ffprobe emitted errors; see probe_diagnostics"
            elif input_scope == "prefix":
                scan["error"] = "the caller supplied only a file prefix"
        if scan["error"]:
            scan["full_scan_status"] = "failed"
        else:
            scan["full_scan_status"] = "passed" if count_matches else "unconfirmed_frame_count"
    sony_xml = _read_sony_sidecar(media, sidecar)
    comparison = {}
    if scan["raster_classification"] in {"known_open_gate_raster", "other_raster"}:
        raster = scan["frame_rasters"][0]["raster"]
        comparison = {"tkhd_matches_decoded": None, "stsd_matches_decoded": None, "xml_matches_decoded": None}
        if bmff["status"] == "read":
            comparison["tkhd_matches_decoded"] = raster == bmff["tkhd_display_raster"]
            comparison["stsd_matches_decoded"] = [raster == entry["raster"] for entry in bmff["stsd_sample_entries"]]
        if sony_xml.get("declared_raster") is not None:
            comparison["xml_matches_decoded"] = raster == sony_xml["declared_raster"]

    if _file_signature(media.stat()) != baseline:
        raise ValueError("media input changed during audit")

    return {
        "schema": "fx3_recording_media_audit_v1",
        "file": media.name,
        **fingerprint,
        "input_scope": input_scope,
        "container": {"ffprobe": container, "bmff_video_headers": bmff},
        "video_stream": {"ffprobe": stream, "decode": scan},
        "sony_xml": sony_xml,
        "raster_comparison": comparison,
        "provenance": {"declared_role": role, "camera_origin_verified": False,
                       "supports_main_recording_raster": role == "main" and bool(comparison) and not scan["error"],
                       "live_monitor_verified": False, "sensor_coverage_verified": False},
        "probe_diagnostics": probe_diagnostics,
    }
