import subprocess

import pytest

from video_qc_mcp.detect import detect_black, detect_freeze, detect_loudness, detect_silence
from video_qc_mcp.probe import probe, summarize
from video_qc_mcp.report import full_report


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


@pytest.fixture(scope="session")
def media(tmp_path_factory):
    folder = tmp_path_factory.mktemp("media")
    files = {name: str(folder / name) for name in ["clean.mp4", "defects.mp4", "loud.wav", "black.mp4"]}

    # 10 s test pattern with a beep, nothing wrong
    ffmpeg("-f", "lavfi", "-i", "testsrc=duration=10:size=640x360:rate=25",
           "-f", "lavfi", "-i", "sine=frequency=1000:duration=10,volume=0.1",
           "-c:v", "libx264", "-c:a", "aac", "-shortest", files["clean.mp4"])

    # pattern 3 s, black 2 s, pattern 2 s, blue 2 s, pattern 2 s
    # audio: beep 6 s, silence 2 s, beep 3 s
    ffmpeg("-f", "lavfi", "-i", "testsrc=duration=3:size=640x360:rate=25",
           "-f", "lavfi", "-i", "color=black:duration=2:size=640x360:rate=25",
           "-f", "lavfi", "-i", "testsrc=duration=2:size=640x360:rate=25",
           "-f", "lavfi", "-i", "color=blue:duration=2:size=640x360:rate=25",
           "-f", "lavfi", "-i", "testsrc=duration=2:size=640x360:rate=25",
           "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
           "-f", "lavfi", "-i", "aevalsrc=0:d=2",
           "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
           "-filter_complex",
           "[0:v][1:v][2:v][3:v][4:v]concat=n=5:v=1:a=0,format=yuv420p[v];"
           "[5:a][6:a][7:a]concat=n=3:v=0:a=1[a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-c:a", "aac", files["defects.mp4"])

    # way too loud sine, no video
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=1000:duration=5,volume=8", files["loud.wav"])

    # black from 3 to 5 s, no audio
    ffmpeg("-f", "lavfi", "-i", "testsrc=duration=3:size=640x360:rate=25",
           "-f", "lavfi", "-i", "color=black:duration=2:size=640x360:rate=25",
           "-f", "lavfi", "-i", "testsrc=duration=2:size=640x360:rate=25",
           "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]",
           "-map", "[v]", "-c:v", "libx264", files["black.mp4"])
    return files


def test_info(media):
    info = summarize(probe(media["clean.mp4"]))
    assert info["resolution"] == "640x360"
    assert info["fps"] == 25
    assert info["video_codec"] == "h264"
    assert info["audio_codec"] == "aac"
    assert info["duration_s"] == pytest.approx(10, abs=0.1)


def test_clean_file_has_no_problem(media):
    assert detect_black(media["clean.mp4"]) == []
    assert detect_freeze(media["clean.mp4"]) == []
    assert detect_silence(media["clean.mp4"]) == []


def test_black(media):
    segments = detect_black(media["defects.mp4"])
    assert len(segments) == 1
    assert segments[0]["start"] == pytest.approx(3, abs=0.1)
    assert segments[0]["end"] == pytest.approx(5, abs=0.1)


def test_freeze(media):
    # the black part and the blue part don't move
    segments = detect_freeze(media["defects.mp4"])
    assert [round(s["start"]) for s in segments] == [3, 7]
    assert [round(s["end"]) for s in segments] == [5, 9]


def test_silence(media):
    segments = detect_silence(media["defects.mp4"])
    assert len(segments) == 1
    assert segments[0]["start"] == pytest.approx(6, abs=0.1)
    assert segments[0]["end"] == pytest.approx(8, abs=0.1)


def test_loudness(media):
    result = detect_loudness(media["loud.wav"])
    assert not result["compliant"]
    assert result["integrated_lufs"] > -23
    assert result["true_peak_dbtp"] > -1


def test_missing_stream(media):
    with pytest.raises(RuntimeError, match="no audio"):
        detect_silence(media["black.mp4"])
    with pytest.raises(RuntimeError, match="no video"):
        detect_black(media["loud.wav"])


def test_full_report(media):
    report = full_report(media["defects.mp4"])
    assert not report["compliant"]
    assert len(report["problems"]) >= 4

    report = full_report(media["black.mp4"])
    assert "no audio stream" in report["problems"]
