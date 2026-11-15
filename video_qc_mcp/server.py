from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .detect import detect_black, detect_freeze, detect_loudness, detect_silence
from .probe import probe, summarize
from .report import full_report

mcp = MCPServer("video-qc")


def check_path(path: str) -> str:
    p = Path(path).expanduser()
    if not p.is_file():
        raise ToolError(f"file not found: {path}")
    return str(p)


def safe(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except RuntimeError as e:
        raise ToolError(str(e))
    except FileNotFoundError:
        raise ToolError("ffmpeg or ffprobe not found, install FFmpeg and add it to the PATH")


@mcp.tool()
def get_video_info(path: str) -> dict:
    """Read basic technical info of a video or audio file: duration, codecs,
    resolution, frame rate and bitrates. Use this first to understand the file."""
    return safe(lambda p: summarize(probe(p)), check_path(path))


@mcp.tool()
def find_black_frames(path: str, min_duration: float = 0.5) -> list:
    """Find black sections in the video. Returns a list of segments with start,
    end and duration in seconds. An empty list means no black sections."""
    return safe(detect_black, check_path(path), min_duration=min_duration)


@mcp.tool()
def find_frozen_frames(path: str, min_duration: float = 1.0) -> list:
    """Find sections where the picture is frozen (identical frames). A black
    section also counts as frozen. 'end' is null if the freeze lasts until the end."""
    return safe(detect_freeze, check_path(path), min_duration=min_duration)


@mcp.tool()
def find_silences(path: str, min_duration: float = 1.0) -> list:
    """Find silent sections in the audio. 'end' is null if the silence lasts
    until the end of the file."""
    return safe(detect_silence, check_path(path), min_duration=min_duration)


@mcp.tool()
def measure_loudness(path: str, target_lufs: float = -23.0) -> dict:
    """Measure audio loudness (EBU R128) and check compliance. Default target is
    -23 LUFS (European TV). Use -14 for YouTube/Spotify-style streaming."""
    return safe(detect_loudness, check_path(path), target_lufs=target_lufs)


@mcp.tool()
def full_qc_report(path: str, target_lufs: float = -23.0) -> dict:
    """Run every check at once (info, black frames, freezes, silences, loudness)
    and give a list of problems with a final compliant true/false. Use this for
    a complete QC report before airing."""
    return safe(full_report, check_path(path), target_lufs=target_lufs)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
