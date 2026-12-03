"""Generate and verify local synthetic video controls, with one JSON receipt on stdout."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *args], check=True)


def encode_avc(path, raster):
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=size={raster}:rate=25", "-frames:v", "4",
           "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast", "-movflags", "+faststart", str(path))


def write_sidecar(path, height, aspect_ratio):
    path.write_text(
        '<NonRealTimeMeta xmlns="urn:schemas-professionalDisc:nonRealTimeMeta:ver.2.20">'
        '<Duration value="5"/><VideoFormat><VideoRecPort port="DIRECT"/>'
        '<VideoFrame videoCodec="AVC" formatFps="25p"/>'
        f'<VideoLayout pixel="3840" numOfVerticalLine="{height}" aspectRatio="{aspect_ratio}"/>'
        '</VideoFormat><AudioFormat numOfChannel="2"/>'
        '<Device modelName="synthetic" serialNo="omit-me"><Element software="0.01"/></Device>'
        '<AcquisitionRecord><Group name="CameraUnitMetadataSet">'
        '<Item name="CaptureGammaEquation" value="s-log3"/></Group><Group name="MonitoringDescriptions">'
        '<Item name="MonitoringDescription" value="synthetic.cube"/>'
        '</Group></AcquisitionRecord></NonRealTimeMeta>\n', encoding="utf-8",
    )


def audit(path, *args, status=0):
    result = subprocess.run([sys.executable, "-m", "fx3_firmware_lab", "audit-recording-media", str(path), *args],
                            capture_output=True, text=True)
    assert result.returncode == status, (result.returncode, result.stdout, result.stderr)
    if not result.stdout:
        return result.stderr

    report = json.loads(result.stdout)
    with path.open("rb") as source:
        assert report["input_sha256"] == hashlib.file_digest(source, "sha256").hexdigest()
    assert report["input_size_bytes"] == path.stat().st_size
    return report


def main(scratch):
    root = scratch / "controls"
    root.mkdir()

    uhd = root / "synthetic-uhd.mp4"
    taller = root / "synthetic-taller.mp4"
    stale = root / "synthetic-stale.mp4"
    wrong_extension = root / "synthetic-matroska.MP4"
    raw_hevc = root / "synthetic-4224.hevc"
    mixed = root / "synthetic-mixed.h264"
    multi = root / "synthetic-two-tracks.mp4"
    invalid = root / "synthetic-invalid.MP4"
    wrong_count = root / "synthetic-wrong-count.mp4"
    truncated = root / "synthetic-truncated.mp4"

    encode_avc(uhd, "3840x2160")
    encode_avc(taller, "3840x2560")
    write_sidecar(root / "synthetic-uhdM01.XML", 2560, "3:2")
    write_sidecar(root / "synthetic-staleM01.xml", 2160, "16:9")

    # Change only the declaration fields in the generated single-track MP4.
    data = bytearray(taller.read_bytes())
    tkhd = data.index(b"tkhd")
    avc1 = data.index(b"avc1", data.index(b"stsd") + 4)
    assert data[tkhd + 4] == 0
    assert struct.unpack_from(">II", data, tkhd + 80) == (3840 << 16, 2560 << 16)
    assert struct.unpack_from(">HH", data, avc1 + 28) == (3840, 2560)
    struct.pack_into(">I", data, tkhd + 84, 2160 << 16)
    struct.pack_into(">H", data, avc1 + 30, 2160)
    stale.write_bytes(data)

    # Keep the four encoded samples while declaring five timed samples.
    data = bytearray(taller.read_bytes())
    stts = data.index(b"stts")
    assert struct.unpack_from(">II", data, stts + 8) == (1, 4)
    struct.pack_into(">I", data, stts + 12, 5)
    wrong_count.write_bytes(data)
    truncated.write_bytes(taller.read_bytes()[:-25000])

    ffmpeg("-i", str(taller), "-map", "0:v", "-c", "copy", "-f", "matroska", str(wrong_extension))
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=4224x2816:rate=24000/1001", "-frames:v", "4",
           "-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "pools=2:frame-threads=1:log-level=error",
           "-f", "hevc", str(raw_hevc))
    ffmpeg("-i", str(uhd), "-i", str(taller), "-map", "0:v", "-map", "1:v", "-c", "copy", str(multi))
    packets = []
    for clip in (uhd, taller):
        stream = clip.with_suffix(".h264")
        ffmpeg("-i", str(clip), "-map", "0:v", "-c", "copy", "-f", "h264", str(stream))
        packets.append(stream.read_bytes())
    mixed.write_bytes(b"".join(packets))
    invalid.write_text("This is a synthetic non-video file.\n", encoding="utf-8")

    negative = audit(uhd, "--role", "main", "--full-scan")
    assert negative["video_stream"]["decode"]["raster_classification"] == "other_raster"
    assert negative["raster_comparison"] == {
        "tkhd_matches_decoded": True, "stsd_matches_decoded": [True], "xml_matches_decoded": False,
    }
    assert negative["sony_xml"]["monitoring_metadata"][0]["value"] == "synthetic.cube"
    assert negative["sony_xml"]["declared_device"]["software"] == "0.01"
    assert "serialNo" not in negative["sony_xml"]["declared_device"]
    assert negative["sony_xml"]["declared_frame_count"] == 5
    assert negative["sony_xml"]["declared_video_rec_port"] == "DIRECT"
    assert negative["sony_xml"]["declared_capture_profile"] == {"CaptureGammaEquation": "s-log3"}
    assert not negative["provenance"]["live_monitor_verified"]
    with (root / "synthetic-uhdM01.XML").open("rb") as source:
        assert negative["sony_xml"]["input_sha256"] == hashlib.file_digest(source, "sha256").hexdigest()
    assert negative["video_stream"]["decode"]["full_scan_status"] == "passed"

    mismatch = audit(stale, "--role", "main", "--full-scan")
    assert mismatch["video_stream"]["decode"]["raster_classification"] == "known_open_gate_raster"
    assert mismatch["video_stream"]["decode"]["frame_rasters"] == [{"raster": [3840, 2560], "frames": 4}]
    assert mismatch["raster_comparison"] == {
        "tkhd_matches_decoded": False, "stsd_matches_decoded": [False], "xml_matches_decoded": False,
    }
    assert mismatch["provenance"]["supports_main_recording_raster"]
    assert not mismatch["provenance"]["camera_origin_verified"]
    assert not mismatch["provenance"]["sensor_coverage_verified"]

    monitor = audit(wrong_extension, "--role", "monitor")
    assert "matroska" in monitor["container"]["ffprobe"]["format_name"].split(",")
    assert monitor["container"]["bmff_video_headers"]["status"] == "not_applicable"
    assert monitor["video_stream"]["decode"]["raster_classification"] == "known_open_gate_raster"
    assert not monitor["provenance"]["supports_main_recording_raster"]
    assert not monitor["provenance"]["live_monitor_verified"]

    elementary = audit(raw_hevc, "--full-scan")
    assert elementary["container"]["ffprobe"]["format_name"] == "hevc"
    assert elementary["video_stream"]["decode"]["raster_classification"] == "known_open_gate_raster"
    assert elementary["video_stream"]["decode"]["frame_rasters"] == [{"raster": [4224, 2816], "frames": 4}]
    assert elementary["video_stream"]["decode"]["full_scan_status"] == "unconfirmed_frame_count"
    assert not elementary["provenance"]["supports_main_recording_raster"]

    mixed_report = audit(mixed, "--role", "main", "--full-scan")
    assert mixed_report["video_stream"]["decode"]["raster_classification"] == "mixed_rasters"
    assert not mixed_report["provenance"]["supports_main_recording_raster"]

    ambiguity_error = audit(multi, status=1)
    assert "available indices: [0, 1]" in ambiguity_error
    selected = audit(multi, "--stream", "1", "--role", "proxy")
    assert selected["container"]["bmff_video_headers"]["track_id"] == 2
    assert selected["raster_comparison"]["stsd_matches_decoded"] == [True]
    assert not selected["provenance"]["supports_main_recording_raster"]
    invalid_error = audit(invalid, status=1)
    assert "Invalid data found" in invalid_error or "moov atom not found" in invalid_error

    count_failure = audit(wrong_count, "--role", "main", "--full-scan", status=1)
    count_scan = count_failure["video_stream"]["decode"]
    assert count_scan["full_scan_status"] == "failed"
    assert count_scan["expected_frames"] == 5 and count_scan["decoded_frames"] == 4
    assert count_scan["frame_count_matches_stream_declaration"] is False
    assert not count_failure["provenance"]["supports_main_recording_raster"]
    assert count_failure["probe_diagnostics"] is None

    decode_failure = audit(truncated, "--role", "main", "--full-scan", status=1)
    decode_scan = decode_failure["video_stream"]["decode"]
    assert decode_scan["full_scan_status"] == "failed"
    assert decode_scan["raster_classification"] == "unverified"
    assert not decode_failure["provenance"]["supports_main_recording_raster"]
    assert decode_scan["error"]

    # A clean decode of an explicitly partial source still cannot pass as a full scan.
    prefix_failure = audit(taller, "--input-scope", "prefix", "--full-scan", status=1)
    prefix_scan = prefix_failure["video_stream"]["decode"]
    assert prefix_scan["frame_count_matches_stream_declaration"] is True
    assert prefix_scan["full_scan_status"] == "failed" and "prefix" in prefix_scan["error"]

    version = subprocess.check_output(["ffprobe", "-version"], text=True).splitlines()[0]
    return {"source": "locally generated synthetic video controls", "ffprobe": version,
            "cases": [negative, mismatch, monitor, elementary, mixed_report, selected,
                      count_failure, decode_failure, prefix_failure],
            "rejected_inputs": {"ambiguous_video_tracks": "explicit stream selection required",
                                "non_video_mp4_name": "ffprobe rejected invalid video input"}}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True))
