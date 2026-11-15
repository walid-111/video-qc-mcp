from .detect import detect_black, detect_freeze, detect_loudness, detect_silence, has_stream
from .probe import probe, summarize


def until(end):
    return "the end" if end is None else f"{end}s"


def full_report(path, target_lufs=-23.0):
    # every check that makes sense for this file, then one verdict
    report = {"file": path, "info": summarize(probe(path))}
    problems = []

    if has_stream(path, "video"):
        report["black_frames"] = detect_black(path)
        report["frozen_frames"] = detect_freeze(path)
        for s in report["black_frames"]:
            problems.append(f"black from {s['start']}s to {until(s['end'])}")
        for s in report["frozen_frames"]:
            problems.append(f"frozen from {s['start']}s to {until(s['end'])}")
    else:
        problems.append("no video stream")

    if has_stream(path, "audio"):
        report["silences"] = detect_silence(path)
        report["loudness"] = detect_loudness(path, target_lufs=target_lufs)
        for s in report["silences"]:
            problems.append(f"silence from {s['start']}s to {until(s['end'])}")
        problems += report["loudness"]["issues"]
    else:
        problems.append("no audio stream")

    report["problems"] = problems
    report["compliant"] = not problems
    return report
