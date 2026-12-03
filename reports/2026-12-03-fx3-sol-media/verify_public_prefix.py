"""Reproduce the actual CLI receipt from the first 12 MiB of the public FX6 ZIP."""

import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zlib


ZIP_PREFIX_SIZE = 12 * 1024 * 1024
ZIP_PREFIX_SHA256 = "d0dbd086cb7a1388600def104161999b7b2a41f2ca3a29d69f26ff6fad21f1f0"
MXF_PREFIX_SIZE = 14_003_122
MXF_PREFIX_SHA256 = "fffba72da452ee1393513867b71829b19f3b94c56f7aee899e2fc8a57ee3c69b"


def extract_prefix(archive):
    with archive.open("rb") as source:
        data = source.read(ZIP_PREFIX_SIZE + 1)
    assert len(data) == ZIP_PREFIX_SIZE
    assert hashlib.sha256(data).hexdigest() == ZIP_PREFIX_SHA256

    header = struct.Struct("<IHHHHHIIIHH")
    signature, _, flags, method, _, _, _, _, _, name_size, extra_size = header.unpack_from(data)
    assert signature == 0x04034B50 and method == 8 and not flags & 1
    assert data[header.size:header.size + name_size] == b"THICCFX6-0143.MXF"
    member_offset = header.size + name_size + extra_size
    decoder = zlib.decompressobj(-15)
    prefix = decoder.decompress(data[member_offset:], MXF_PREFIX_SIZE + 1)
    assert len(prefix) == MXF_PREFIX_SIZE and not decoder.eof and not decoder.unconsumed_tail
    assert hashlib.sha256(prefix).hexdigest() == MXF_PREFIX_SHA256
    path = archive.with_name("THICCFX6-0143-prefix.MXF")
    with path.open("xb") as target:
        target.write(prefix)
    return path


def run_audit(media, expected_exit, *args):
    result = subprocess.run([
        sys.executable, "-m", "fx3_firmware_lab", "audit-recording-media", str(media),
        "--input-scope", "prefix", *args,
    ], capture_output=True, text=True)
    assert result.returncode == expected_exit, (result.returncode, result.stdout, result.stderr)
    receipt = json.loads(result.stdout)
    assert receipt["input_sha256"] == MXF_PREFIX_SHA256
    assert receipt["input_size_bytes"] == MXF_PREFIX_SIZE
    assert receipt["input_scope"] == "prefix"
    assert receipt["container"]["ffprobe"]["format_name"] == "mxf"
    assert not receipt["provenance"]["camera_origin_verified"]
    for fields, key in ((receipt, "probe_diagnostics"), (receipt["video_stream"]["decode"], "error")):
        if fields[key]:
            fields[key] = re.sub(r"@ 0x[0-9a-fA-F]+", "@ <address>", fields[key])
    return {"exit_code": result.returncode, "receipt": receipt}


def main(archive):
    media = extract_prefix(archive)
    sample = run_audit(media, 0, "--sample-packets", "6")
    sample_decode = sample["receipt"]["video_stream"]["decode"]
    assert sample_decode["frame_rasters"] == [{"raster": [3840, 2560], "frames": 6}]
    assert sample_decode["error"] is None and sample_decode["full_scan_status"] == "not_requested"

    full = run_audit(media, 1, "--full-scan")
    full_decode = full["receipt"]["video_stream"]["decode"]
    assert full_decode["full_scan_status"] == "failed" and full_decode["error"]
    assert full_decode["expected_frames"] == 472
    assert full_decode["frame_count_matches_stream_declaration"] is False
    assert 0 < full_decode["decoded_frames"] < 472

    return {
        "publisher_report": "https://github.com/ArcaneLantern/fx6-open-gate-test/issues/2",
        "public_asset": "https://drive.google.com/file/d/14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk/view",
        "publisher_camera_claim": {"model": "ILME-FX6V", "firmware": "6.02", "source_member": "THICCFX6-0143.MXF"},
        "archive_range": {"first_byte": 0, "last_byte": ZIP_PREFIX_SIZE - 1, "sha256": ZIP_PREFIX_SHA256},
        "ffprobe": subprocess.check_output(["ffprobe", "-version"], text=True).splitlines()[0],
        "bounded_sample": sample, "attempt_to_scan_prefix_through_eof": full,
    }


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True))
