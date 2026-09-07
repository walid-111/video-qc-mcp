import json
import subprocess
import sys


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
    return json.loads(result.stdout)


def parse_fps(rate):
    # ffprobe gives the frame rate as a fraction, like "30000/1001"
    num, den = rate.split("/")
    if int(den) == 0:
        return None
    return round(int(num) / int(den), 2)


def summarize(data):
    fmt = data["format"]
    info = {"duration_s": round(float(fmt["duration"]), 2)}

    for stream in data["streams"]:
        if stream["codec_type"] == "video":
            info["video_codec"] = stream["codec_name"]
            info["resolution"] = f'{stream["width"]}x{stream["height"]}'
            info["fps"] = parse_fps(stream["r_frame_rate"])
        elif stream["codec_type"] == "audio":
            info["audio_codec"] = stream["codec_name"]
    return info


if __name__ == "__main__":
    print(summarize(probe(sys.argv[1])))
