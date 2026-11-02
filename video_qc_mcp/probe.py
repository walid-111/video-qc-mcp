import json
import subprocess
import sys
from pathlib import Path


def probe(path):
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)


def parse_fps(rate):
    # ffprobe gives the frame rate as a fraction, like "30000/1001"
    num, den = rate.split("/")
    if int(den) == 0:
        return None
    return round(int(num) / int(den), 2)


def to_kbps(value):
    if value in (None, "N/A"):
        return None
    return round(int(value) / 1000)


def summarize(data):
    fmt = data["format"]
    info = {
        "duration_s": round(float(fmt["duration"]), 2) if "duration" in fmt else None,
        "total_bitrate_kbps": to_kbps(fmt.get("bit_rate")),
    }

    for stream in data["streams"]:
        if stream["codec_type"] == "video":
            info["video_codec"] = stream["codec_name"]
            info["resolution"] = f'{stream["width"]}x{stream["height"]}'
            info["fps"] = parse_fps(stream["r_frame_rate"])
            info["video_bitrate_kbps"] = to_kbps(stream.get("bit_rate"))
        elif stream["codec_type"] == "audio":
            info["audio_codec"] = stream["codec_name"]
            info["audio_bitrate_kbps"] = to_kbps(stream.get("bit_rate"))
    return info


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m video_qc_mcp.probe <video_file>")
        sys.exit(1)

    path = sys.argv[1]
    if not Path(path).exists():
        print(f"Error: the file '{path}' does not exist.")
        sys.exit(1)

    try:
        print(summarize(probe(path)))
    except FileNotFoundError:
        print("Error: ffprobe not found, install FFmpeg and check with 'ffprobe -version'")
        sys.exit(1)
    except RuntimeError as e:
        print(f"ffprobe error: {e}")
        sys.exit(1)