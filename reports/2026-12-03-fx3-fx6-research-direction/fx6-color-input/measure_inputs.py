"""Read original sample code values without a look, scaling or RGB conversion."""

from array import array
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys


def ffprobe(path, selector):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", selector,
        "-of", "json", str(path),
    ], text=True)
    return json.loads(result)


def source_sha(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def raw_frame(path, pix_fmt):
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0",
        "-frames:v", "1", "-pix_fmt", pix_fmt, "-f", "rawvideo", "pipe:1",
    ])


def codes(data):
    values = array("H", data)
    if sys.byteorder != "little":
        values.byteswap()
    return values


def sps_color_fields(path):
    result = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-i", str(path), "-map", "0:v:0",
        "-frames:v", "1", "-c:v", "copy", "-bsf:v", "trace_headers", "-f", "null", "-",
    ], check=True, capture_output=True, text=True)
    names = "video_full_range_flag|colour_primaries|transfer_characteristics|matrix_coefficients"
    return {name: int(value) for name, value in re.findall(rf"\b({names})\s+[01]+\s+=\s+(\d+)", result.stderr)}


def analyze_mxf(path, scratch):
    fields = ("stream=codec_name,profile,pix_fmt,width,height,avg_frame_rate,color_range,"
              "color_space,color_primaries,color_transfer,chroma_location:format=format_name,duration,size")
    mxf = ffprobe(path, fields)
    video, = mxf["streams"]
    assert video["pix_fmt"] == "yuv422p10le"
    width, height = video["width"], video["height"]
    essence = scratch / f"{path.stem}-first-access-unit.h264"
    subprocess.run([
        "ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(path), "-map", "0:v:0",
        "-frames:v", "1", "-c:v", "copy", "-f", "h264", str(essence),
    ], check=True)
    first = raw_frame(path, "yuv422p10le")
    from_essence = raw_frame(essence, "yuv422p10le")
    assert len(first) == width * height * 4 and from_essence == first
    first_luma = codes(first[:width * height * 2])
    return {
        "file": path.name, "input_sha256": source_sha(path), "mxf_probe": mxf,
        "first_h264_access_unit_probe": ffprobe(essence, fields),
        "first_h264_sps_color_fields": sps_color_fields(essence),
        "first_native_frame_yuv422p10le_sha256": sha256(first).hexdigest(),
        "native_decoded_bytes_equal_after_essence_extraction": True,
        "first_native_luma_min_max": [min(first_luma), max(first_luma)],
    }


def analyze_tiff(path):
    fields = "stream=width,height,pix_fmt,color_space,color_transfer,color_primaries:format=format_name,size"
    probe = ffprobe(path, fields)
    video, = probe["streams"]
    width, height = video["width"], video["height"]
    assert video["pix_fmt"] == "rgb48le" and [width, height] == [4096, 2160]
    pixels = codes(raw_frame(path, "rgb48le"))

    def patch(x, y):
        # Centres were marked on a 1024x540 inspection image, then mapped to original pixels.
        cx, cy = x * 4, y * 4
        medians = []
        for channel in range(3):
            values = [pixels[(row * width + col) * 3 + channel]
                      for row in range(cy - 12, cy + 12) for col in range(cx - 12, cx + 12)]
            medians.append(median(values))
        return {"centre_xy": [cx, cy], "rgb16_median": medians}

    chart_rows = [[patch(713 + 18 * col, y + (col + 1) // 2) for col in range(6)]
                  for y in (159, 178, 197, 216)]
    return {"file": path.name, "input_sha256": source_sha(path), "tiff_probe": probe,
            "rgb16_component_count": len(pixels),
            "rgb16_components_with_nonzero_low_6_bits": sum(bool(value & 63) for value in pixels),
            "patch_window": [24, 24], "colorchecker_rows": chart_rows,
            "left_gray_card_top_to_bottom": [patch(270, y) for y in (179, 206, 233)]}


if __name__ == "__main__":
    scratch, public_mxf, project_mxf, chart = map(Path, sys.argv[1:])
    print(json.dumps({"ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
                      "recording_endpoints": [analyze_mxf(path, scratch) for path in (public_mxf, project_mxf)],
                      "published_chart_tiff": analyze_tiff(chart)}, indent=2, sort_keys=True))
