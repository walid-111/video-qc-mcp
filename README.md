# video-qc-mcp

An MCP server that gives an AI agent the tools to check a video before it goes on air. The agent can look for black frames, frozen pictures, silences and loudness problems (EBU R128), then write a timestamped compliance report.

All the analysis is done by FFmpeg. The server just runs the right filters, reads the results and sends them back to the agent as clean JSON.

```
Claude (or any MCP client)  <--- stdio --->  video-qc-mcp  ---> ffmpeg / ffprobe
```

## Tools

| Tool | What it does |
|---|---|
| `get_video_info` | Duration, codecs, resolution, frame rate and bitrates |
| `find_black_frames` | Black sections longer than 0.5 s (`blackdetect`) |
| `find_frozen_frames` | Frozen picture for more than 1 s (`freezedetect`) |
| `find_silences` | Audio below -50 dB for more than 1 s (`silencedetect`) |
| `measure_loudness` | Integrated loudness and true peak (`loudnorm`), checked against -23 LUFS ±1 and -1 dBTP. Use `target_lufs=-14` for streaming platforms |
| `full_qc_report` | Runs everything at once and gives a list of problems with a final verdict |

Each segment has a `start`, `end` and `duration` in seconds. When a problem lasts until the end of the file, `end` is `null`.

## Requirements

You need [FFmpeg](https://ffmpeg.org/download.html) (`brew install ffmpeg` on Mac) and [uv](https://docs.astral.sh/uv/getting-started/installation/).

## Install

There is nothing to clone. Add this to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json` on Mac), then restart Claude Desktop:

```json
{
  "mcpServers": {
    "video-qc": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/walid-111/video-qc-mcp", "video-qc-mcp"],
      "env": { "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin" }
    }
  }
}
```

Claude Desktop doesn't use your shell's PATH. If it says `uvx` is not found, put the full path instead (run `which uvx` to get it, often `~/.local/bin/uvx`). The `PATH` in `env` has to include the folder where FFmpeg is (`which ffmpeg`).

uvx keeps the package in cache. To get a newer version, run this once and restart Claude Desktop:

```
uvx --refresh --from git+https://github.com/walid-111/video-qc-mcp video-qc-mcp
```

It works the same way with any other MCP client (Cursor, VS Code, Claude Code...), since it's a standard stdio server.

### With Docker

If you don't want to install FFmpeg, build the image:

```
docker build -t video-qc-mcp https://github.com/walid-111/video-qc-mcp.git
```

Then use this config, replacing the left part of `-v` with your videos folder:

```json
{
  "mcpServers": {
    "video-qc": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "-v", "/Users/you/Videos:/videos", "video-qc-mcp"]
    }
  }
}
```

The server runs inside the container, so it only sees that folder, as `/videos`. Ask about `/videos/my_file.mp4`, not the path on your Mac.

## Example

> Check /Users/walid/media/defects.mp4 before we air it on TV and give me a report.

Claude calls the tools and answers something like this:

```
QC report: defects.mp4 (11 s, H.264 1280x720 25 fps, AAC)

Video
  03.0 → 05.0  black picture (2 s)
  03.0 → 05.0  frozen picture (same black section)
  07.0 → 09.0  frozen picture (2 s)

Audio
  06.0 → 08.0  silence (2 s)
  Loudness: -21.9 LUFS, target -23 ±1 → not compliant
  True peak: -17.7 dBTP → OK

Verdict: not ready for broadcast. Fix the black and frozen sections,
the silence, and lower the loudness by about 1 dB.
```

## Test videos

`defects.mp4` has one of each problem: black from 3 to 5 s, frozen from 3 to 5 s and from 7 to 9 s, silence from 6 to 8 s, and loudness a bit too high.

```
ffmpeg -f lavfi -i testsrc=duration=3:size=1280x720:rate=25 -f lavfi -i color=black:duration=2:size=1280x720:rate=25 -f lavfi -i testsrc=duration=2:size=1280x720:rate=25 -f lavfi -i color=blue:duration=2:size=1280x720:rate=25 -f lavfi -i testsrc=duration=2:size=1280x720:rate=25 -f lavfi -i sine=frequency=440:duration=6 -f lavfi -i aevalsrc=0:d=2 -f lavfi -i sine=frequency=440:duration=3 -filter_complex "[0:v][1:v][2:v][3:v][4:v]concat=n=5:v=1:a=0,format=yuv420p[v];[5:a][6:a][7:a]concat=n=3:v=0:a=1[a]" -map "[v]" -map "[a]" -c:v libx264 -c:a aac defects.mp4
```

A clean file, and an audio file way too loud:

```
ffmpeg -f lavfi -i testsrc=duration=10:size=1280x720:rate=25 -f lavfi -i sine=frequency=1000:duration=10 -c:v libx264 -c:a aac -shortest test.mp4
ffmpeg -f lavfi -i "sine=frequency=1000:duration=5,volume=8" loud.wav
```

## Development

```
uv venv && source .venv/bin/activate
uv pip install -e ".[test]"
pytest
```

The tests create their own small videos with FFmpeg, so there is nothing to download. You can also try the server without Claude using the MCP Inspector:

```
npx @modelcontextprotocol/inspector uvx --from . video-qc-mcp
```

The detectors work on their own too: `python -m video_qc_mcp.detect my_video.mp4`.
