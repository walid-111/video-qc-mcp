import re
import subprocess
import sys

BLACK_PATTERN = r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)"


def run_filter(path, video_filter):
    # decode the file through one filter and throw the output away,
    # the results are in the ffmpeg logs (stderr)
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf", video_filter, "-an", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stderr


def detect_black(path, min_duration=0.5, pixel_threshold=0.10):
    log = run_filter(path, f"blackdetect=d={min_duration}:pix_th={pixel_threshold}")
    return [
        {"start": round(float(s), 2), "end": round(float(e), 2), "duration": round(float(d), 2)}
        for s, e, d in re.findall(BLACK_PATTERN, log)
    ]


if __name__ == "__main__":
    print(detect_black(sys.argv[1]))
