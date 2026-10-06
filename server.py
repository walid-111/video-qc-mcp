from mcp.server.fastmcp import FastMCP

from detect import detect_black, detect_freeze, detect_loudness, detect_silence
from probe import probe, summarize

mcp = FastMCP("video-qc")


@mcp.tool()
def get_video_info(path: str) -> dict:
    """Read basic technical info of a video or audio file: duration, codecs,
    resolution, frame rate and bitrates. Use this first to understand the file."""
    return summarize(probe(path))


@mcp.tool()
def find_black_frames(path: str, min_duration: float = 0.5) -> list:
    """Find black sections in the video. Returns a list of segments with start,
    end and duration in seconds. An empty list means no black sections."""
    return detect_black(path, min_duration=min_duration)


@mcp.tool()
def find_frozen_frames(path: str, min_duration: float = 1.0) -> list:
    """Find sections where the picture is frozen (identical frames). A black
    section also counts as frozen. 'end' is null if the freeze lasts until the end."""
    return detect_freeze(path, min_duration=min_duration)


@mcp.tool()
def find_silences(path: str, min_duration: float = 1.0) -> list:
    """Find silent sections in the audio. 'end' is null if the silence lasts
    until the end of the file."""
    return detect_silence(path, min_duration=min_duration)


@mcp.tool()
def measure_loudness(path: str, target_lufs: float = -23.0) -> dict:
    """Measure audio loudness (EBU R128) and check compliance. Default target is
    -23 LUFS (European TV). Use -14 for YouTube/Spotify-style streaming."""
    return detect_loudness(path, target_lufs=target_lufs)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
