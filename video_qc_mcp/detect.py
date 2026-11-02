import json
import math
import re
import subprocess
import sys

from .probe import probe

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


def has_stream(path, kind):
    return any(s["codec_type"] == kind for s in probe(path)["streams"])


def pair_segments(starts, ends):
    # end is None when the problem lasts until the end of the file
    segments = []
    for i, start in enumerate(starts):
        start = max(start, 0.0)
        end = ends[i] if i < len(ends) else None
        segments.append({
            "start": round(start, 2),
            "end": round(end, 2) if end is not None else None,
            "duration": round(end - start, 2) if end is not None else None,
        })
    return segments


def detect_black(path, min_duration=0.5, pixel_threshold=0.10):
    if not has_stream(path, "video"):
        raise RuntimeError("no video stream in this file")
    log = run_filter(path, video_filter=f"blackdetect=d={min_duration}:pix_th={pixel_threshold}")
    return [
        {"start": round(float(s), 2), "end": round(float(e), 2), "duration": round(float(d), 2)}
        for s, e, d in re.findall(BLACK_PATTERN, log)
    ]


def detect_freeze(path, min_duration=1.0, noise=0.001):
    if not has_stream(path, "video"):
        raise RuntimeError("no video stream in this file")
    log = run_filter(path, video_filter=f"freezedetect=n={noise}:d={min_duration}")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", log)]
    return pair_segments(starts, ends)


def detect_silence(path, min_duration=1.0, noise_db=-50):
    if not has_stream(path, "audio"):
        raise RuntimeError("no audio stream in this file")
    log = run_filter(path, audio_filter=f"silencedetect=n={noise_db}dB:d={min_duration}")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return pair_segments(starts, ends)


def detect_loudness(path, target_lufs=-23.0, max_true_peak=-1.0, tolerance=1.0):
    if not has_stream(path, "audio"):
        raise RuntimeError("no audio stream in this file")
    log = run_filter(path, audio_filter=f"loudnorm=I={target_lufs}:TP={max_true_peak}:print_format=json")

    # loudnorm prints its measures as a json block at the end of the logs
    data = json.loads(log[log.rfind("{"):log.rfind("}") + 1])
    integrated = float(data["input_i"])
    true_peak = float(data["input_tp"])
    lra = float(data["input_lra"])

    # a file that is only silence gives -inf, json can't send that
    if not math.isfinite(integrated):
        return {
            "integrated_lufs": None,
            "true_peak_dbtp": None,
            "loudness_range_lu": None,
            "compliant": False,
            "issues": ["no measurable audio, the file is silent"],
        }

    issues = []
    if abs(integrated - target_lufs) > tolerance:
        issues.append(f"integrated loudness {integrated} LUFS, target {target_lufs} ±{tolerance}")
    if true_peak > max_true_peak:
        issues.append(f"true peak {true_peak} dBTP above {max_true_peak}")

    return {
        "integrated_lufs": integrated,
        "true_peak_dbtp": true_peak,
        "loudness_range_lu": lra,
        "compliant": not issues,
        "issues": issues,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m video_qc_mcp.detect <video_file>")
        sys.exit(1)

    path = sys.argv[1]
    for name, detector in [
        ("black", detect_black),
        ("freeze", detect_freeze),
        ("silence", detect_silence),
        ("loudness", detect_loudness),
    ]:
        try:
            print(name, detector(path))
        except RuntimeError as e:
            print(name, "error:", e)
