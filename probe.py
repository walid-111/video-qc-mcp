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


if __name__ == "__main__":
    print(json.dumps(probe(sys.argv[1]), indent=2))
