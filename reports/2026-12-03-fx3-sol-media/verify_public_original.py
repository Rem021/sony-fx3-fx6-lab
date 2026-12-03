"""Verify the complete publisher ZIP members after local extraction."""

from array import array
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import correlation
import subprocess
import sys
import zlib

from verify_public_prefix import MXF_PREFIX_SHA256, MXF_PREFIX_SIZE


FRAME_RASTER = [3840, 2560]
FRAME_COUNT = 472
LUMA_FRAMES = (30, 200, 400)


def fingerprint(path, prefix_bytes=0):
    sha = hashlib.sha256()
    prefix_sha = hashlib.sha256()
    crc = 0
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
            crc = zlib.crc32(chunk, crc)
            if size < prefix_bytes:
                prefix_sha.update(chunk[:prefix_bytes - size])
            size += len(chunk)
    result = {"sha256": sha.hexdigest(), "crc32": f"{crc:08x}", "bytes": size}
    if prefix_bytes:
        assert size >= prefix_bytes
        result["prefix_sha256"] = prefix_sha.hexdigest()
    return result


def measure_luma(luma_path, raster, luma_frames):
    width, height = raster
    stride = 8
    samples = []
    with luma_path.open("rb") as source:
        for index in luma_frames:
            pixels = array("H")
            pixels.fromfile(source, width * height)
            if sys.byteorder != "little":
                pixels.byteswap()
            lower = [pixels[y * width + x] for y in range(2160, height, stride) for x in range(0, width, stride)]
            top = [pixels[y * width + x] for y in range(0, 256, stride) for x in range(0, width, stride)]
            bottom = [pixels[y * width + x] for y in range(height - 256, height, stride)
                      for x in range(0, width, stride)]
            differences = [abs(a - b) for a, b in zip(top, bottom)]
            noisy_copy = [min(1023, max(0, value + (1 if i % 2 else -1))) for i, value in enumerate(top)]
            samples.append({"frame_index": index, "luma_below_row_2159_range_10bit": [min(lower), max(lower)],
                            "top_vs_bottom_pairs": len(differences),
                            "top_vs_bottom_luma_mean_absolute_difference": round(sum(differences) / len(differences), 3),
                            "top_vs_bottom_pearson_r": round(correlation(top, bottom), 6),
                            "copy_plus_minus_one_control_pearson_r": round(correlation(top, noisy_copy), 6)})
        assert source.read(1) == b""
    return {"sampling_stride_xy": stride, "band_height": 256, "top_starts_y": 0,
            "bottom_starts_y": height - 256, "samples": samples}


def strict_decode(media, scratch, raster, luma_frames):
    luma_path = scratch / "sample-luma.gray10le"
    selection = "+".join(f"eq(n,{index})" for index in luma_frames)
    result = subprocess.run([
        "ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-err_detect", "explode",
        "-nostats", "-progress", "pipe:1", "-i", str(media),
        "-filter_complex", f"[0:v:0]split[video][sample];[sample]select='{selection}',extractplanes=y[luma]",
        "-map", "[video]", "-map", "0:a?", "-fps_mode", "passthrough", "-f", "null", "-",
        "-map", "[luma]", "-fps_mode", "passthrough", "-pix_fmt", "gray10le", "-f", "rawvideo", str(luma_path),
    ], capture_output=True, text=True)
    progress = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    assert result.returncode == 0 and not result.stderr and progress.get("progress") == "end", (
        result.returncode, result.stderr, progress,
    )
    return {"exit_code": result.returncode, "video_frames": int(progress["frame"]),
            "output_duration_us": int(progress["out_time_us"]), "luma_samples": measure_luma(luma_path, raster, luma_frames)}


def packet_cadence(media):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
        "-show_entries", "packet=pts,duration,flags", "-of", "json", str(media),
    ], capture_output=True, text=True)
    assert result.returncode == 0 and not result.stderr, (result.returncode, result.stderr)
    packets = json.loads(result.stdout)["packets"]
    pts = [packet["pts"] for packet in packets]
    return {"packets": len(packets), "key_packets": sum("K" in packet["flags"] for packet in packets),
            "first_pts": pts[0], "last_pts": pts[-1],
            "pts_steps": dict(Counter(b - a for a, b in zip(pts, pts[1:]))),
            "duration_ticks": dict(Counter(packet["duration"] for packet in packets))}


def main(media, sidecar, scratch):
    video_bytes = fingerprint(media, MXF_PREFIX_SIZE)
    xml_bytes = fingerprint(sidecar)
    assert (video_bytes["bytes"], video_bytes["crc32"], video_bytes["prefix_sha256"]) == (
        602_286_128, "a18ed79c", MXF_PREFIX_SHA256,
    )
    assert (xml_bytes["bytes"], xml_bytes["crc32"], xml_bytes["sha256"]) == (
        3415, "116d3bac", "01a2afb50af8057dc34430ef4728bae1768127111dc19b99f3bec8965e23035c",
    )

    audit = subprocess.run([
        sys.executable, "-m", "fx3_firmware_lab", "audit-recording-media", str(media),
        "--sidecar", str(sidecar), "--role", "main", "--full-scan",
    ], capture_output=True, text=True)
    assert audit.returncode == 0, (audit.returncode, audit.stdout, audit.stderr)
    result = json.loads(audit.stdout)
    assert not audit.stderr and result["probe_diagnostics"] is None
    assert result["input_sha256"] == video_bytes["sha256"]
    assert result["input_size_bytes"] == video_bytes["bytes"]
    assert result["sony_xml"]["input_sha256"] == xml_bytes["sha256"]
    assert result["sony_xml"]["input_size_bytes"] == xml_bytes["bytes"]
    scan = result["video_stream"]["decode"]
    assert scan["full_scan_status"] == "passed" and scan["frame_count_matches_stream_declaration"] is True
    assert scan["frame_rasters"] == [{"frames": FRAME_COUNT, "raster": FRAME_RASTER}]

    video = result["video_stream"]["ffprobe"]
    assert (video["codec_name"], video["pix_fmt"], Fraction(video["avg_frame_rate"])) == (
        "h264", "yuv422p10le", Fraction(24000, 1001),
    )
    assert result["container"]["ffprobe"]["format_name"] == "mxf"
    duration = video["duration_ts"] * Fraction(video["time_base"])
    assert duration == FRAME_COUNT / Fraction(video["avg_frame_rate"])

    xml = result["sony_xml"]
    assert xml["declared_frame_count"] == FRAME_COUNT
    assert xml["declared_device"]["modelName"] == "ILME-FX6V" and xml["declared_device"]["software"] == "6.02"
    assert xml["declared_raster"] == [3840, 2160] and result["raster_comparison"]["xml_matches_decoded"] is False
    assert not result["provenance"]["live_monitor_verified"]

    independent = strict_decode(media, scratch, FRAME_RASTER, LUMA_FRAMES)
    assert independent["video_frames"] == FRAME_COUNT
    for frame in independent["luma_samples"]["samples"]:
        low, high = frame["luma_below_row_2159_range_10bit"]
        assert 0 <= low < high <= 1023
        assert frame["top_vs_bottom_luma_mean_absolute_difference"] > 0
    cadence = packet_cadence(media)
    assert cadence == {"packets": 472, "key_packets": 472, "first_pts": 0, "last_pts": 471,
                       "pts_steps": {1: 471}, "duration_ticks": {1: 472}}

    audio = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name,sample_rate,channels",
        "-of", "json", str(media),
    ], text=True)
    return {"publisher_report": "https://github.com/ArcaneLantern/fx6-open-gate-test/issues/2",
            "video_member": video_bytes, "sidecar_member": xml_bytes, "video_duration_seconds_exact": str(duration),
            "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
            "ffprobe": subprocess.check_output(["ffprobe", "-version"], text=True).splitlines()[0],
            "audit_recording_media": result, "strict_ffmpeg_decode": independent,
            "video_packet_cadence": cadence, "audio_streams": json.loads(audio)["streams"]}


if __name__ == "__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])), indent=2, sort_keys=True))
