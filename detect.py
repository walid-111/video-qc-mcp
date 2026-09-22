import re
import subprocess
import sys

BLACK_PATTERN = r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)"


def run_filter(path, video_filter=None, audio_filter=None):
    # decode the file through one filter and throw the output away,
    # the results are in the ffmpeg logs (stderr)
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path]
    cmd += ["-vf", video_filter] if video_filter else ["-vn"]
    cmd += ["-af", audio_filter] if audio_filter else ["-an"]
    cmd += ["-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        lines = result.stderr.strip().splitlines()
        raise RuntimeError(lines[-1] if lines else "ffmpeg failed")
    return result.stderr


def pair_segments(starts, ends):
    # end is None when the problem lasts until the end of the file
    segments = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else None
        segments.append({
            "start": round(start, 2),
            "end": round(end, 2) if end is not None else None,
            "duration": round(end - start, 2) if end is not None else None,
        })
    return segments


def detect_black(path, min_duration=0.5, pixel_threshold=0.10):
    log = run_filter(path, video_filter=f"blackdetect=d={min_duration}:pix_th={pixel_threshold}")
    return [
        {"start": round(float(s), 2), "end": round(float(e), 2), "duration": round(float(d), 2)}
        for s, e, d in re.findall(BLACK_PATTERN, log)
    ]


def detect_freeze(path, min_duration=1.0, noise=0.001):
    log = run_filter(path, video_filter=f"freezedetect=n={noise}:d={min_duration}")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", log)]
    return pair_segments(starts, ends)


def detect_silence(path, min_duration=1.0, noise_db=-50):
    log = run_filter(path, audio_filter=f"silencedetect=n={noise_db}dB:d={min_duration}")
    log = run_filter(path, audio_filter=f"silencedetect=n={noise_db}dB:d={min_duration}")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return pair_segments(starts, ends)


if __name__ == "__main__":
    print("black", detect_black(sys.argv[1]))
    print("freeze", detect_freeze(sys.argv[1]))
    print("silence", detect_silence(sys.argv[1]))
